"""Daily amenities, transit stops, green and public space from OpenStreetMap, with GHS-POP residents. Proxy.

Access indicators are walking distances on the same pedestrian network as the walkability block
(networkx, multi-source Dijkstra from every mapped facility of a class), at 4.8 km/h as in config:

  G04  300 m to a public park edge            A01  1,200 m (15 min) to a school
  T01  500 m to a mapped stop                  A02    800 m (10 min) to a kindergarten or childcare
  A03  1,200 m to primary care (subseries: primary care, hospital)
  A04    800 m to a supermarket, grocery or market       A05    800 m to a pharmacy
  A06  1,200 m to sport, culture or recreation (subseries for each; the main value is "any of the three")
  A07  share of the 8 classes reached within each class's distance

Per cell the value is 1 or 0 for the cell's representative point (the network node nearest the cell centre,
within 200 m), and the city value is the share of residents (GHS-POP 2020) whose cell reaches the class. A cell
without a network node near its centre is a gap. Every value means "within reach of a MAPPED facility": an
amenity missing from OSM is not an absent amenity, and the completeness of OSM differs between cities.

City values only, from tags: G05 and R01 (public green and open public space per resident, from closed ways),
R02 (share of land), T06 (stops with wheelchair=yes among stops with the tag; the known share is the coverage),
W04 (street length with a confirmed sidewalk among street length with a sidewalk tag), W05 (crossings per km of
street), R05 (subseries: benches per km of network; lit share of network length with a `lit` tag), R06 (toilets
with wheelchair=yes per 10,000 residents), S05 (subseries: tactile paving and acoustic signals at crossings with
the tag). Multipolygon relations are not read: parks mapped only as relations are missed (flagged).
"""

from __future__ import annotations

import math
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

import networkx as nx
import numpy as np
import shapely
from shapely.geometry import Polygon

WALK_KMH = 4.8
CLASSES: dict[str, dict[str, Any]] = {
    "school": {"metres": 1200},
    "kindergarten": {"metres": 800},
    "primary_care": {"metres": 1200},
    "hospital": {"metres": 1200},
    "food": {"metres": 800},
    "pharmacy": {"metres": 800},
    "sport": {"metres": 1200},
    "culture": {"metres": 1200},
    "recreation": {"metres": 1200},
    "stop": {"metres": 500},
    "park": {"metres": 300},
}
MIX = ["school", "kindergarten", "primary_care", "food", "pharmacy", "sport", "culture", "recreation"]
STREETS = {"primary", "secondary", "tertiary", "residential", "unclassified", "living_street", "trunk",
           "primary_link", "secondary_link", "tertiary_link"}


def classify(tags: Any) -> list[str]:
    """Classes of a mapped object, from its tags (a fixed taxonomy, written here)."""
    out = []
    amenity, shop, leisure = tags.get("amenity"), tags.get("shop"), tags.get("leisure")
    healthcare, tourism = tags.get("healthcare"), tags.get("tourism")
    if amenity == "school":
        out.append("school")
    if amenity in ("kindergarten", "childcare"):
        out.append("kindergarten")
    if amenity in ("doctors", "clinic") or healthcare in ("doctor", "centre", "clinic"):
        out.append("primary_care")
    if amenity == "hospital" or healthcare == "hospital":
        out.append("hospital")
    if shop in ("supermarket", "convenience", "greengrocer", "grocery") or amenity == "marketplace":
        out.append("food")
    if amenity == "pharmacy" or healthcare == "pharmacy":
        out.append("pharmacy")
    if leisure in ("sports_centre", "pitch", "fitness_centre", "swimming_pool", "stadium"):
        out.append("sport")
    if amenity in ("library", "theatre", "arts_centre", "cinema", "community_centre") or tourism == "museum":
        out.append("culture")
    if leisure in ("park", "playground", "garden") and tags.get("access") not in ("private", "no"):
        out.append("recreation")
    if (tags.get("highway") == "bus_stop" or tags.get("public_transport") in ("platform", "stop_position")
            or tags.get("railway") in ("station", "halt", "tram_stop") or amenity == "ferry_terminal"):
        out.append("stop")
    return out


class Collector:
    """Filled by the OSM reader in network.py: points of interest, park and public-space polygons, tag counts."""

    def __init__(self) -> None:
        self.points: dict[str, list[tuple[float, float]]] = defaultdict(list)
        self.park_rings: list[list[tuple[float, float]]] = []
        self.public_rings: list[list[tuple[float, float]]] = []
        self.stops_wheelchair = {"yes": 0, "known": 0, "all": 0}
        self.toilets = {"wheelchair_yes": 0, "all": 0}
        self.benches: list[tuple[float, float]] = []
        self.crossings: list[tuple[float, float, Any, Any]] = []
        self.street_ways: list[tuple[list[tuple[float, float]], str | None]] = []
        self.lit_ways: list[tuple[list[tuple[float, float]], str | None]] = []

    def add_node(self, tags: Any, lon: float, lat: float) -> None:
        for cls in classify(tags):
            self.points[cls].append((lon, lat))
        self._extra(tags, [(lon, lat)])
        if tags.get("amenity") == "bench":
            self.benches.append((lon, lat))
        if tags.get("highway") == "crossing":
            self.crossings.append((lon, lat, tags.get("tactile_paving"), tags.get("traffic_signals:sound")))

    def add_way(self, tags: Any, coords: list[tuple[float, float]], closed: bool) -> None:
        if not coords:
            return
        lon = sum(c[0] for c in coords) / len(coords)
        lat = sum(c[1] for c in coords) / len(coords)
        for cls in classify(tags):
            if cls == "recreation" and closed:
                self.park_rings.append(coords)
            self.points[cls].append((lon, lat))
        self._extra(tags, [(lon, lat)])
        leisure, place = tags.get("leisure"), tags.get("place")
        public = (leisure in ("park", "garden", "playground") and tags.get("access") not in ("private", "no")) or place == "square" \
            or (tags.get("highway") == "pedestrian" and tags.get("area") == "yes")
        if closed and public:
            self.public_rings.append(coords)

    def _extra(self, tags: Any, pts: list[tuple[float, float]]) -> None:
        if "stop" in classify(tags):
            self.stops_wheelchair["all"] += 1
            if tags.get("wheelchair") in ("yes", "no", "limited"):
                self.stops_wheelchair["known"] += 1
                self.stops_wheelchair["yes"] += tags.get("wheelchair") == "yes"
        if tags.get("amenity") == "toilets" and tags.get("access") not in ("private", "customers", "no"):
            self.toilets["all"] += 1
            self.toilets["wheelchair_yes"] += tags.get("wheelchair") == "yes"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def compute(city_id: str, collector: Collector, graph: nx.Graph, local: dict[int, tuple[float, float]],
            inside: dict[int, bool], to_local: Any, polygon: Any, grid: dict[str, Any], land: dict[str, float],
            land_km2: float, population: dict[str, float] | None, source_id: str,
            lengths_by_highway: dict[str, float], way_tags: list[tuple[str, Any, float]]) -> dict[str, Any]:
    from scipy.spatial import cKDTree

    size = grid["size_m"]
    nodes = [n for n in graph.nodes if inside.get(n)]
    if not nodes:
        return {"series": {}, "gaps": {}, "records": [], "qa": {}}
    node_xy = np.array([local[n] for n in nodes])
    tree = cKDTree(node_xy)

    def nearest(points_lonlat: list[tuple[float, float]], max_m: float) -> list[int]:
        if not points_lonlat:
            return []
        xs, ys = to_local.transform([p[0] for p in points_lonlat], [p[1] for p in points_lonlat])
        dist, idx = tree.query(np.column_stack([xs, ys]), distance_upper_bound=max_m)
        return [nodes[i] for d, i in zip(dist, idx) if np.isfinite(d)]

    # cell representative nodes
    cells = list(land)
    centres = []
    for cell in cells:
        _, cx, cy = cell.split("-")
        centres.append(((int(cx) + 0.5) * size, (int(cy) + 0.5) * size))
    dist, idx = tree.query(np.array(centres), distance_upper_bound=200.0)
    cell_node = {cell: nodes[i] for cell, d, i in zip(cells, dist, idx) if np.isfinite(d)}

    reach: dict[str, set[int]] = {}
    for cls, spec in CLASSES.items():
        if cls == "park":
            pts = [pt for ring in collector.park_rings for pt in ring]
        else:
            pts = collector.points.get(cls, [])
        sources = set(nearest(pts, 150.0))
        if not sources:
            reach[cls] = set()
            continue
        lengths = nx.multi_source_dijkstra_path_length(graph, sources, cutoff=spec["metres"], weight="length")
        reach[cls] = set(lengths)

    pop = population or {}

    def access(cls: str) -> tuple[dict[str, dict[str, float]], dict[str, str], float | None, float]:
        series: dict[str, dict[str, float]] = {}
        gaps: dict[str, str] = {}
        reached = total = 0.0
        for cell in cells:
            node = cell_node.get(cell)
            if node is None:
                gaps[cell] = "insufficient_coverage"
                continue
            ok = node in reach[cls]
            series[cell] = {"v": 100.0 if ok else 0.0, "c": 1.0, "n": 1 if ok else 0, "d": 1, "p": 0}
            people = pop.get(cell, 0.0)
            total += people
            reached += people if ok else 0.0
        covered = sum(pop.get(c, 0.0) for c in cell_node)
        all_pop = sum(pop.values()) or 1.0
        return series, gaps, (100.0 * reached / total if total else None), covered / all_pop

    now = _now()
    year = datetime.now(timezone.utc).strftime("%Y")

    def record(indicator_id: str, subseries: str | None, value: float, unit: str, flags: list[str],
               coverage: float | None = None, n: int | None = None) -> dict[str, Any]:
        return {"city_id": city_id, "area_id": "city", "indicator_id": indicator_id, "subseries": subseries,
                "period": year, "value": value, "unit": unit, "evidence_type": "proxy", "source_ids": [source_id],
                "source_period": datetime.now(timezone.utc).strftime("%Y-%m"), "native_support": "network",
                "native_resolution_m": None, "aggregation_method": "osm_objects_and_walking_distance",
                "coverage_fraction": None if coverage is None else round(coverage, 4), "sample_n": n,
                "numerator": None, "denominator": None, "missing_reason": None, "method_version": "1.0.0",
                "computed_at": now, "release_id": "draft", "qa_flags": flags}

    series: dict[str, dict[str, dict[str, float]]] = {}
    gaps: dict[str, dict[str, str]] = {}
    records: list[dict[str, Any]] = []
    mapped = "within_reach_of_a_mapped_facility_osm_completeness_differs"
    plan = [("G04", None, "park", "park edge within 300 m"), ("T01", None, "stop", "mapped stop within 500 m"),
            ("A01", None, "school", "school within 1200 m"), ("A02", None, "kindergarten", "within 800 m"),
            ("A03", None, "primary_care", "primary care within 1200 m"), ("A04", None, "food", "within 800 m"),
            ("A05", None, "pharmacy", "within 800 m")]
    for indicator_id, sub, cls, note in plan:
        s, g, value, coverage = access(cls)
        series[indicator_id], gaps[indicator_id] = s, g
        if value is not None and pop:
            records.append(record(indicator_id, sub, value, "%", [mapped, note.replace(" ", "_")], coverage,
                                  len(collector.points.get(cls, [])) if cls != "park" else len(collector.park_rings)))
    for sub, cls in (("primary_care", "primary_care"), ("hospital", "hospital")):
        _, _, value, coverage = access(cls)
        if value is not None and pop:
            records.append(record("A03", sub, value, "%", [mapped], coverage, len(collector.points.get(cls, []))))
    # A06: subseries, and the main value is "any of the three"
    reach["any_a06"] = reach["sport"] | reach["culture"] | reach["recreation"]
    s, g, value, coverage = access("any_a06") if True else (None, None, None, None)
    series["A06"], gaps["A06"] = s, g
    if value is not None and pop:
        records.append(record("A06", None, value, "%", [mapped, "any_of_sport_culture_recreation"], coverage))
    for sub in ("sport", "culture", "recreation"):
        _, _, value, coverage = access(sub)
        if value is not None and pop:
            records.append(record("A06", sub, value, "%", [mapped], coverage, len(collector.points.get(sub, []))))
    # A07: proximity mix
    mix_series: dict[str, dict[str, float]] = {}
    mix_gaps: dict[str, str] = {}
    weighted = total = 0.0
    for cell in cells:
        node = cell_node.get(cell)
        if node is None:
            mix_gaps[cell] = "insufficient_coverage"
            continue
        k = sum(1 for cls in MIX if node in reach[cls])
        mix_series[cell] = {"v": round(100.0 * k / len(MIX), 1), "c": 1.0, "n": k, "d": len(MIX), "p": 0}
        people = pop.get(cell, 0.0)
        weighted += people * 100.0 * k / len(MIX)
        total += people
    series["A07"], gaps["A07"] = mix_series, mix_gaps
    if total:
        records.append(record("A07", None, weighted / total, "% classes", [mapped, "population_weighted_mean_of_cells"]))

    residents = sum(pop.values())

    def inside_perimeter(points: list[tuple]) -> list[tuple]:
        if not points:
            return []
        xs, ys = to_local.transform([p[0] for p in points], [p[1] for p in points])
        keep = shapely.contains_xy(polygon, np.asarray(xs), np.asarray(ys))
        return [p for p, k in zip(points, keep) if k]

    crossings = inside_perimeter(collector.crossings)
    benches = inside_perimeter(collector.benches)

    def area_m2(rings: list[list[tuple[float, float]]]) -> float:
        polys = []
        for ring in rings:
            if len(ring) < 4:
                continue
            xs, ys = to_local.transform([p[0] for p in ring], [p[1] for p in ring])
            poly = Polygon(zip(xs, ys))
            if poly.is_valid and poly.area > 0:
                polys.append(poly)
        if not polys:
            return 0.0
        return float(shapely.intersection(shapely.union_all(polys), polygon).area)

    green = area_m2(collector.park_rings)
    public = area_m2(collector.public_rings)
    if residents:
        records.append(record("G05", None, green / residents, "m²/person", ["closed_ways_only_relations_not_read", "population_ghs_pop_2020"]))
        records.append(record("R01", None, public / residents, "m²/person", ["parks_gardens_playgrounds_squares_pedestrian_areas", "closed_ways_only"]))
    if land_km2:
        records.append(record("R02", None, 100.0 * public / (land_km2 * 1e6), "%", ["public_access_from_tags_not_ownership"]))
    sw = collector.stops_wheelchair
    if sw["known"]:
        records.append(record("T06", None, 100.0 * sw["yes"] / sw["known"], "%", ["wheelchair_tag_on_stops", "unknown_is_not_no"],
                              sw["known"] / sw["all"] if sw["all"] else None, sw["known"]))
    # W04, W05, R05 from way tags (highway, tags, length)
    street_known = street_yes = street_all = 0.0
    lit_known = lit_yes = network_len = 0.0
    for highway, tags, length in way_tags:
        network_len += length
        if highway in STREETS:
            street_all += length
            side = [tags.get(k) for k in ("sidewalk", "sidewalk:both", "sidewalk:left", "sidewalk:right")]
            known = [v for v in side if v]
            if known:
                street_known += length
                if any(v in ("both", "left", "right", "yes", "separate") for v in known):
                    street_yes += length
        if tags.get("lit") in ("yes", "no", "24/7", "automatic", "limited"):
            lit_known += length
            lit_yes += length if tags.get("lit") != "no" else 0.0
    if street_known:
        records.append(record("W04", None, 100.0 * street_yes / street_known, "% and coverage", ["sidewalk_tags", "unknown_is_not_no"],
                              street_known / street_all if street_all else None))
    if street_all:
        if crossings:
            records.append(record("W05", None, len(crossings) / (street_all / 1000.0), "n/km", ["mapped_crossings_inside_the_perimeter", "partial_survey"], None, len(crossings)))
    if network_len:
        if benches:
            records.append(record("R05", "benches_per_km", len(benches) / (network_len / 1000.0), "n/km", ["mapped_benches_inside_the_perimeter"], None, len(benches)))
    if lit_known:
        records.append(record("R05", "lit_share", 100.0 * lit_yes / lit_known, "%", ["lit_tag"], lit_known / network_len if network_len else None))
    if residents and collector.toilets["wheelchair_yes"] > 0:   # a zero count is not published
        records.append(record("R06", None, collector.toilets["wheelchair_yes"] / residents * 10_000, "n/10,000", ["public_toilets_with_wheelchair_yes"],
                              None, collector.toilets["all"]))
    tactile = [c for c in crossings if c[2] in ("yes", "no", "incorrect")]
    sound = [c for c in crossings if c[3] in ("yes", "no", "locate", "walk")]
    if tactile:
        records.append(record("S05", "tactile_paving", 100.0 * sum(c[2] == "yes" for c in tactile) / len(tactile), "% and coverage",
                              ["crossings_with_the_tag"], len(tactile) / len(crossings)))
    if sound:
        records.append(record("S05", "acoustic_signals", 100.0 * sum(c[3] in ("yes", "locate", "walk") for c in sound) / len(sound), "% and coverage",
                              ["crossings_with_the_tag"], len(sound) / len(crossings)))
    qa = {cls: len(v) for cls, v in collector.points.items()}
    qa.update({"park_polygons": len(collector.park_rings), "public_space_polygons": len(collector.public_rings),
               "cells_with_a_network_node": len(cell_node), "cells": len(cells)})
    return {"series": series, "gaps": gaps, "records": records, "qa": qa}
