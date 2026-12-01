"""Walkability and block indicators from the OpenStreetMap street network (Geofabrik extracts). Proxy.

Network: ways with a `highway` tag that a pedestrian can use (motorways, construction, proposed and
`foot=no` / `access=private` are left out), clipped to the analysis perimeter, in the city's metric CRS.

  W01  intersections per km2 of land  : physical nodes shared by 3 or more network edges (distinct
                                        neighbours), per cell and per city (land from WorldCover)
  W02  median segment length (m)      : lengths of the chains between two nodes that are not plain
                                        pass-through nodes (intersections and dead ends)
  W03  continuity (%)                 : share of network length in the largest connected component
  M05  median block area (m2)         : polygons enclosed by the street network (footways and paths left
                                        out), smaller than 0.5 km2 and not touching the perimeter edge
  W07  detour ratio                   : city value only, from sampled node pairs 400-1,600 m apart in the
                                        largest component: network distance over straight distance

A cell with no mapped network is a gap (`insufficient_coverage`), never a zero: no way in OSM means no
mapped way, not no street. A cell with network and no intersection is a 0 for W01, because the network
there is mapped.
"""

from __future__ import annotations

import math
import random
from collections import defaultdict
from datetime import datetime, timezone
from statistics import median
from typing import Any

import networkx as nx
import numpy as np
import osmium
import shapely
from pyproj import Transformer
from shapely.geometry import LineString

from .. import config
from ..adapters import geofabrik
from ..geometry import aoi as aoi_module
from . import poi as poi_module
from . import population as population_module
from . import store

BUNDLE = "network"
METHOD_VERSION = "1.0.0"
EXCLUDED_HIGHWAYS = {"motorway", "motorway_link", "construction", "proposed", "abandoned", "platform", "raceway", "bus_guideway", "elevator", "corridor"}
BLOCK_EXCLUDED = {"footway", "path", "steps", "cycleway", "pedestrian", "bridleway", "track", "service"}
MAX_BLOCK_M2 = 500_000.0
DETOUR_PAIRS = 1500
STEEP_PERCENT = 5.0


def _dem_sampler(aoi: Any):
    """Returns a function that reads Copernicus DEM heights at points in the city's CRS, or None without tiles."""
    import rasterio
    from ..adapters import copdem

    names = copdem.tiles_for_city(aoi.city_id)
    paths = [p for p in (copdem.cached(n) for n in names) if p is not None]
    if not paths:
        return None
    datasets = [rasterio.open(p) for p in paths]
    to_wgs = Transformer.from_crs(aoi.analysis_crs, "EPSG:4326", always_xy=True)

    def sample(points: list[tuple[float, float]]) -> list[float | None]:
        lon, lat = to_wgs.transform([p[0] for p in points], [p[1] for p in points])
        out: list[float | None] = [None] * len(points)
        for ds in datasets:
            left, bottom, right, top = ds.bounds
            idx = [i for i, (x, y) in enumerate(zip(lon, lat)) if out[i] is None and left <= x < right and bottom < y <= top]
            if not idx:
                continue
            for i, v in zip(idx, ds.sample([(lon[i], lat[i]) for i in idx])):
                value = float(v[0])
                out[i] = None if (ds.nodata is not None and value == ds.nodata) else value
        return out

    return sample


WAY_TAGS = ("sidewalk", "sidewalk:both", "sidewalk:left", "sidewalk:right", "lit")


class _Ways(osmium.SimpleHandler):
    def __init__(self, bbox: tuple[float, float, float, float]) -> None:
        super().__init__()
        self.bbox = bbox
        self.ways: list[tuple[str, list[tuple[int, float, float]], dict[str, str]]] = []
        self.pois = poi_module.Collector()

    def _in(self, lon: float, lat: float) -> bool:
        west, south, east, north = self.bbox
        return west <= lon <= east and south <= lat <= north

    def node(self, n: Any) -> None:
        if len(n.tags) == 0 or not n.location.valid():
            return
        lon, lat = n.location.lon, n.location.lat
        if self._in(lon, lat):
            self.pois.add_node(n.tags, lon, lat)

    def way(self, w: Any) -> None:
        tags = w.tags
        highway = tags.get("highway")
        nodes = []
        inside = False
        try:
            for n in w.nodes:
                lon, lat = n.location.lon, n.location.lat
                nodes.append((n.ref, lon, lat))
                if self._in(lon, lat):
                    inside = True
        except osmium.InvalidLocationError:
            return
        if not inside or len(nodes) < 2:
            return
        closed = nodes[0][0] == nodes[-1][0]
        self.pois.add_way(tags, [(lon, lat) for _, lon, lat in nodes], closed)
        if not highway or highway in EXCLUDED_HIGHWAYS:
            return
        if tags.get("foot") == "no" or tags.get("access") in ("private", "no"):
            return
        self.ways.append((highway, nodes, {k: tags.get(k) for k in WAY_TAGS if tags.get(k)}))


def _read(city_id: str) -> tuple[Any, list[tuple[str, list[tuple[int, float, float]]]]]:
    aoi = aoi_module.load(city_id)
    path = geofabrik.cached(city_id)
    if aoi is None or path is None:
        raise FileNotFoundError(f"{city_id}: perimeter or OSM extract missing")
    west, south, east, north = aoi.bbox_wgs84
    handler = _Ways((west - 0.01, south - 0.01, east + 0.01, north + 0.01))
    handler.apply_file(str(path), locations=True, idx="flex_mem")
    return aoi, handler


def _record(city_id: str, indicator_id: str, value: float, unit: str, n: int, flags: list[str]) -> dict[str, Any]:
    return {
        "city_id": city_id, "area_id": "city", "indicator_id": indicator_id, "subseries": None,
        "period": datetime.now(timezone.utc).strftime("%Y"), "value": value, "unit": unit, "evidence_type": "proxy",
        "source_ids": [geofabrik.SOURCE_ID], "source_period": datetime.now(timezone.utc).strftime("%Y-%m"),
        "native_support": "network", "native_resolution_m": None, "aggregation_method": "osm_network_inside_perimeter",
        "coverage_fraction": None, "sample_n": n, "numerator": None, "denominator": None, "missing_reason": None,
        "method_version": METHOD_VERSION, "computed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "release_id": "draft", "qa_flags": flags,
    }


def compute(city_id: str) -> dict[str, Any]:
    landcover = store.load(city_id, "landcover")
    if landcover is None:
        raise FileNotFoundError(f"no land-cover bundle for {city_id}")
    grid = landcover["grid"]
    size = grid["size_m"]
    land = {c: float(e.get("d") or 0.0) for c, e in landcover["series"]["G01"].items()}
    aoi, handler = _read(city_id)
    ways = handler.ways
    to_local = Transformer.from_crs("EPSG:4326", aoi.analysis_crs, always_xy=True)
    polygon = aoi.analysis_geometry
    shapely.prepare(polygon)

    # nodes in the local CRS
    coords: dict[int, tuple[float, float]] = {}
    for _, nodes, _ in ways:
        for ref, lon, lat in nodes:
            if ref not in coords:
                coords[ref] = (lon, lat)
    refs = list(coords)
    xs, ys = to_local.transform([coords[r][0] for r in refs], [coords[r][1] for r in refs])
    local = {r: (x, y) for r, x, y in zip(refs, xs, ys)}
    inside = dict(zip(refs, shapely.contains_xy(polygon, np.asarray(xs), np.asarray(ys))))

    graph = nx.Graph()
    block_lines: list[LineString] = []
    way_tags: list[tuple[str, dict[str, str], float]] = []
    for highway, nodes, tagset in ways:
        chain = [r for r, _, _ in nodes]
        for a, b in zip(chain, chain[1:]):
            if a == b or not (inside[a] or inside[b]):
                continue
            (x1, y1), (x2, y2) = local[a], local[b]
            graph.add_edge(a, b, length=math.hypot(x2 - x1, y2 - y1))
        way_len = sum(math.dist(local[a], local[b]) for a, b in zip(chain, chain[1:]) if inside[a] and inside[b])
        if way_len > 0:
            way_tags.append((highway, tagset, way_len))
        if highway not in BLOCK_EXCLUDED:
            pts = [local[r] for r in chain if inside[r]]
            if len(pts) >= 2:
                block_lines.append(LineString(pts))

    def cell_of(x: float, y: float) -> str:
        return f"g{size}-{math.floor(x / size)}-{math.floor(y / size)}"

    # W01
    intersections = [n for n in graph.nodes if graph.degree(n) >= 3 and inside[n]]
    per_cell_int: dict[str, int] = defaultdict(int)
    for n in intersections:
        per_cell_int[cell_of(*local[n])] += 1
    per_cell_len: dict[str, float] = defaultdict(float)
    for a, b, data in graph.edges(data=True):
        mx, my = (local[a][0] + local[b][0]) / 2, (local[a][1] + local[b][1]) / 2
        per_cell_len[cell_of(mx, my)] += data["length"]

    # W03: the largest component
    components = sorted(nx.connected_components(graph), key=lambda c: -sum(graph.edges[e]["length"] for e in graph.subgraph(c).edges))
    largest = components[0] if components else set()
    per_cell_largest: dict[str, float] = defaultdict(float)
    for a, b, data in graph.edges(data=True):
        if a in largest:
            mx, my = (local[a][0] + local[b][0]) / 2, (local[a][1] + local[b][1]) / 2
            per_cell_largest[cell_of(mx, my)] += data["length"]

    # W02: chains between non pass-through nodes
    segments: list[tuple[float, str]] = []
    chain_ends: list[tuple[int, int]] = []
    seen: set[tuple[int, int]] = set()
    for start in graph.nodes:
        if graph.degree(start) == 2:
            continue
        for nxt in graph.neighbors(start):
            if (start, nxt) in seen:
                continue
            length, prev, cur = graph.edges[start, nxt]["length"], start, nxt
            path = [start, nxt]
            while graph.degree(cur) == 2 and cur != start:
                a, b = list(graph.neighbors(cur))
                step = b if a == prev else a
                length += graph.edges[cur, step]["length"]
                prev, cur = cur, step
                path.append(cur)
                if len(path) > 100_000:
                    break
            seen.add((start, path[1]))
            seen.add((cur, path[-2]))
            mid = path[len(path) // 2]
            segments.append((length, cell_of(*local[mid])))
            chain_ends.append((start, cur))
    per_cell_seg: dict[str, list[float]] = defaultdict(list)
    for length, cell in segments:
        per_cell_seg[cell].append(length)

    # W06: gradient of each chain from the DEM at its two ends (a surface model: bridges and trees add noise)
    steep_len: dict[str, float] = defaultdict(float)
    graded_len: dict[str, float] = defaultdict(float)
    dem = _dem_sampler(aoi)
    if dem is not None and chain_ends:
        heights = dem([local[a] for a, _ in chain_ends] + [local[b] for _, b in chain_ends])
        half = len(chain_ends)
        for k, ((a, b), (length, cell)) in enumerate(zip(chain_ends, segments)):
            ha, hb = heights[k], heights[half + k]
            if length < 20 or ha is None or hb is None:
                continue
            graded_len[cell] += length
            if 100.0 * abs(hb - ha) / length > STEEP_PERCENT:
                steep_len[cell] += length

    # M05: blocks
    blocks_area: list[tuple[float, str]] = []
    if block_lines:
        merged = shapely.union_all(block_lines)
        edge = polygon.boundary
        for poly in shapely.get_parts(shapely.polygonize(shapely.get_parts(merged))):
            area = poly.area
            if area <= 0 or area > MAX_BLOCK_M2 or poly.intersects(edge) or not polygon.contains(poly.representative_point()):
                continue
            c = poly.centroid
            blocks_area.append((area, cell_of(c.x, c.y)))
    per_cell_blocks: dict[str, list[float]] = defaultdict(list)
    for area, cell in blocks_area:
        per_cell_blocks[cell].append(area)

    # W07: sampled detour ratio, city value
    rng = random.Random(42)
    nodes_largest = [n for n in largest if inside[n]]
    ratios: list[float] = []
    if len(nodes_largest) > 50:
        sub = graph.subgraph(largest)
        tries = 0
        while len(ratios) < DETOUR_PAIRS and tries < DETOUR_PAIRS * 20:
            tries += 1
            a, b = rng.sample(nodes_largest, 2)
            straight = math.dist(local[a], local[b])
            if not 400 <= straight <= 1600:
                continue
            try:
                d = nx.shortest_path_length(sub, a, b, weight="length")
            except nx.NetworkXNoPath:
                continue
            ratios.append(d / straight)

    keys = ("W01", "W02", "W03", "M05") + (("W06",) if graded_len else ())
    series: dict[str, dict[str, dict[str, float]]] = {k: {} for k in keys}
    gaps: dict[str, dict[str, str]] = {k: {} for k in keys}
    for cell, land_m2 in land.items():
        length = per_cell_len.get(cell, 0.0)
        if length <= 0 or land_m2 <= 0:
            for k in series:
                gaps[k][cell] = "insufficient_coverage"
            continue
        n = per_cell_int.get(cell, 0)
        series["W01"][cell] = {"v": round(n / (land_m2 / 1e6), 2), "c": 1.0, "n": n, "d": round(land_m2, 1), "p": 0}
        series["W03"][cell] = {"v": round(100.0 * per_cell_largest.get(cell, 0.0) / length, 2), "c": 1.0,
                               "n": round(per_cell_largest.get(cell, 0.0), 1), "d": round(length, 1), "p": 0}
        segs = per_cell_seg.get(cell)
        if segs:
            series["W02"][cell] = {"v": round(median(segs), 1), "c": 1.0, "n": len(segs), "d": len(segs), "p": 0}
        else:
            gaps["W02"][cell] = "insufficient_coverage"
        if "W06" in series:
            graded = graded_len.get(cell, 0.0)
            if graded > 0:
                series["W06"][cell] = {"v": round(100.0 * steep_len.get(cell, 0.0) / graded, 2), "c": 1.0,
                                       "n": round(steep_len.get(cell, 0.0), 1), "d": round(graded, 1), "p": 0}
            else:
                gaps["W06"][cell] = "insufficient_coverage"
        blocks = per_cell_blocks.get(cell)
        if blocks:
            series["M05"][cell] = {"v": round(median(blocks), 0), "c": 1.0, "n": len(blocks), "d": len(blocks), "p": 0}
        else:
            gaps["M05"][cell] = "insufficient_coverage"
    for cell, reason in landcover["gaps"]["G01"].items():
        for k in series:
            gaps[k].setdefault(cell, reason)

    land_km2 = float(landcover["qa"]["derived_land_km2"])
    population = population_module.load(city_id)
    amenities = poi_module.compute(
        city_id, handler.pois, graph, local, inside, to_local, polygon, grid, land, land_km2,
        population["cells"] if population else None, geofabrik.SOURCE_ID, {}, way_tags,
    )
    series.update(amenities["series"])
    gaps.update(amenities["gaps"])
    total_len = sum(d["length"] for _, _, d in graph.edges(data=True))
    largest_len = sum(graph.edges[e]["length"] for e in graph.subgraph(largest).edges) if largest else 0.0
    records = [
        _record(city_id, "W01", len(intersections) / land_km2, "n/km²", len(intersections), ["nodes_with_three_or_more_distinct_neighbours"]),
        _record(city_id, "W02", median([s for s, _ in segments]), "m", len(segments), ["chains_between_intersections_and_dead_ends"]),
        _record(city_id, "W03", 100.0 * largest_len / total_len if total_len else 0.0, "%", graph.number_of_edges(), ["largest_connected_component_by_length"]),
    ]
    if blocks_area:
        records.append(_record(city_id, "M05", median([a for a, _ in blocks_area]), "m²", len(blocks_area),
                               ["polygons_enclosed_by_streets_footways_left_out", "edge_polygons_and_over_0_5_km2_left_out"]))
    if graded_len:
        records.append(_record(city_id, "W06", 100.0 * sum(steep_len.values()) / sum(graded_len.values()), "%",
                               len(segments), [f"share_of_length_steeper_than_{STEEP_PERCENT:g}_percent",
                                               "copernicus_dem_glo30_is_a_surface_model"]))
    if ratios:
        records.append(_record(city_id, "W07", median(ratios), "ratio ≥1", len(ratios),
                               [f"median_of_{len(ratios)}_sampled_pairs_400_to_1600_m", "city_value_only"]))
    info = geofabrik.cached(city_id)
    return {
        "city_id": city_id,
        "merge_into": "landcover",
        "indicator_ids": list(keys) + list(amenities["series"]),
        "city_records": records + amenities["records"],
        "series": series,
        "gaps": gaps,
        "qa": {"edges": graph.number_of_edges(), "intersections": len(intersections), "segments": len(segments),
               "blocks": len(blocks_area), "detour_pairs": len(ratios), "network_length_km": round(total_len / 1000, 1),
               "amenities": amenities["qa"]},
        "lineage": [{"source_id": geofabrik.SOURCE_ID, "evidence_type": "proxy", "resource_url": str(info) if info else None}],
    }


def build(city_id: str) -> None:
    store.save(city_id, BUNDLE, compute(city_id))


def build_all() -> list[str]:
    done = []
    for city_id in config.city_ids():
        if geofabrik.cached(city_id) is None:
            continue
        build(city_id)
        done.append(city_id)
    return done
