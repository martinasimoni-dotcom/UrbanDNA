"""Blocks: the map drawn by urban block instead of by 250 m cell. Display and click only.

The 250 m values stay what they are and keep feeding the DNA, Compare and every statistic. Blocks are a second,
finer support for the map, computed with the SAME definition as the 250 m indicator.

1. Blocks (`build_blocks`). From the OSM extract already downloaded (Geofabrik, ODbL): streets from motorways
   down to residential streets (no service roads, footways, tracks), railways (rail, light rail, narrow gauge),
   rivers and canals as lines, and water areas (natural=water, waterway=riverbank, landuse=reservoir/basin).
   Tunnels and covered ways are left out: they do not cut the ground. Lines are buffered by a half-width that
   depends on their class, so blocks are separated by the street space; everything is subtracted from the
   city's analysis perimeter. Pieces under MIN_BLOCK_M2 are dropped. Each block gets a stable id from its
   centroid in the local metric CRS: `b<size>-<x>-<y>` in metres.

2. Values (`block_values`). WorldCover 10 m, reprojected exactly as for the grid (`landcover.load_raster`),
   pixel counts per block, then `landcover.indicator_values`: G01 and G02 over the block's valid land pixels,
   G06 patches (8 neighbours, min 1 pixel) per land km2, cut at the block's edge. States as on the grid:
   fewer than MIN_PIXELS pixels or valid classification under 80% -> Missing (`insufficient_coverage`, no
   value, never 0); no land pixel -> not applicable. G03 (water share) is NOT computed by block: blocks are
   built by removing mapped water, so the share would be near zero by construction. G03 stays at 250 m.

3. Tiles (`write_pmtiles`). Mapbox Vector Tiles, zoom MIN_ZOOM-MAX_ZOOM, one layer `blocks` with `id`, one
   number property per indicator (absent when missing) and `na` (comma list of not-applicable indicators),
   gzip, packed in one PMTiles file per city: apps/web/public/blocks/<city>-blocks.pmtiles.
"""

from __future__ import annotations

import gzip
import json
import math
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import numpy as np
import shapely
from pyproj import Transformer
from rasterio.features import rasterize
from rasterio.transform import from_origin

from . import block_rasters
from .adapters import geofabrik, worldcover
from .geometry import aoi as aoi_module
from .indicators import landcover
from .paths import DATA_PROCESSED, WEB_PUBLIC

HALF_WIDTH_M: dict[str, float] = {
    "motorway": 11.0, "trunk": 9.0, "primary": 7.5, "secondary": 6.5, "tertiary": 5.5,
    "motorway_link": 5.0, "trunk_link": 5.0, "primary_link": 4.5, "secondary_link": 4.5, "tertiary_link": 4.0,
    "unclassified": 4.0, "residential": 3.5, "living_street": 3.0, "pedestrian": 3.0,
}
RAIL_HALF_WIDTH_M = {"rail": 4.5, "light_rail": 3.5, "narrow_gauge": 3.0}
WATERWAY_HALF_WIDTH_M = {"river": 8.0, "canal": 5.0}
MIN_BLOCK_M2 = 1000.0
MIN_PIXELS = 5
MIN_LAND_SHARE = 0.2     # a block that is mostly water (sea inside the perimeter) is not applicable, whatever its few land pixels say
BLOCK_INDICATORS = ("G01", "G02", "G06")                # from WorldCover 10 m
EXTRA_INDICATORS = block_rasters.EXTRA_INDICATORS        # from the native rasters, 100 m and 30 m
ALL_INDICATORS = BLOCK_INDICATORS + EXTRA_INDICATORS
EXTRA_DECIMALS = {"M03": 2, "M04": 3, "M02S": 3, "G07P": 2, "POP": 1, "C01": 2, "C02": 2, "ELEV": 1}
MIN_ZOOM, MAX_ZOOM = 8, 15      # the camera opens at zoom 8.5 to 11.6 depending on city and screen: blocks from zoom 8


def px_mercator_m(z: int) -> float:
    """Metres (Web Mercator) of one screen pixel at zoom z, 512 px tiles as MapLibre draws them."""
    return 2 * math.pi * 6378137.0 / (512 * 2 ** z)


def min_area_m2(z: int, lat_rad: float) -> float:
    """Smallest block kept at zoom z, in real m2: two screen pixels squared, never below MIN_BLOCK_M2.
    About 4,400 m2 at zoom 10 and 18,000 m2 at zoom 9 at 52 degrees north; 1,000 m2 from zoom 11 up."""
    px_real = px_mercator_m(z) * math.cos(lat_rad)
    return max(MIN_BLOCK_M2, 2.0 * px_real * px_real)


def closing_m(z: int) -> float:
    """Outward growth (Web Mercator metres) closing the gaps narrower than a screen pixel: 0.3 px up to zoom 11,
    0.15 px at zoom 12, nothing from zoom 13, where streets are wider than a pixel."""
    return 0.3 * px_mercator_m(z) if z <= 11 else 0.15 * px_mercator_m(z) if z == 12 else 0.0
EXTENT = 4096


def out_dir() -> Path:
    return DATA_PROCESSED / "blocks"


def tiles_path(city_id: str) -> Path:
    return WEB_PUBLIC / "blocks" / f"{city_id}-blocks.pmtiles"


# ---------- 1. blocks ----------

def _read_osm(city_id: str, bbox: tuple[float, float, float, float]) -> tuple[list[tuple[str, list[tuple[float, float]]]], list[bytes]]:
    import osmium
    from osmium.filter import KeyFilter

    path = geofabrik.cached(city_id)
    if path is None:
        raise FileNotFoundError(f"{city_id}: OSM extract not downloaded")
    west, south, east, north = bbox
    lines: list[tuple[str, list[tuple[float, float]]]] = []
    water: list[bytes] = []
    factory = osmium.geom.WKBFactory()
    processor = (osmium.FileProcessor(str(path))
                 .with_locations()
                 .with_areas(KeyFilter("natural", "waterway", "landuse"))
                 .with_filter(KeyFilter("highway", "railway", "waterway", "natural", "landuse")))
    for obj in processor:
        tags = obj.tags
        if obj.is_way():
            if tags.get("tunnel") not in (None, "no") or tags.get("covered") == "yes" or tags.get("layer", "0").startswith("-"):
                continue
            kind = None
            if tags.get("highway") in HALF_WIDTH_M:
                kind = "highway:" + tags["highway"]
            elif tags.get("railway") in RAIL_HALF_WIDTH_M:
                kind = "railway:" + tags["railway"]
            elif tags.get("waterway") in WATERWAY_HALF_WIDTH_M:
                kind = "waterway:" + tags["waterway"]
            if kind is None:
                continue
            try:
                coords = [(n.lon, n.lat) for n in obj.nodes]
            except osmium.InvalidLocationError:
                continue
            if len(coords) >= 2 and any(west <= x <= east and south <= y <= north for x, y in coords):
                lines.append((kind, coords))
        elif obj.is_area():
            is_water = (tags.get("natural") == "water" or tags.get("waterway") == "riverbank"
                        or tags.get("landuse") in ("reservoir", "basin"))
            if not is_water:
                continue
            try:
                wkb = factory.create_multipolygon(obj)
            except Exception:  # noqa: BLE001 - a broken multipolygon in OSM is skipped, the others go on
                continue
            raw = bytes.fromhex(wkb)
            minx, miny, maxx, maxy = shapely.from_wkb(raw).bounds
            if maxx >= west and minx <= east and maxy >= south and miny <= north:   # only water near the city
                water.append(raw)
    return lines, water


def build_blocks(city_id: str, progress: Callable[[str], None] | None = None) -> dict[str, Any]:
    aoi = aoi_module.load(city_id)
    west, south, east, north = aoi.bbox_wgs84
    lines, water = _read_osm(city_id, (west - 0.005, south - 0.005, east + 0.005, north + 0.005))
    if progress:
        progress(f"{city_id}: {len(lines):,} line ways, {len(water):,} water areas")
    to_local = Transformer.from_crs("EPSG:4326", aoi.analysis_crs, always_xy=True)
    perimeter = aoi.analysis_geometry
    barriers = []
    for kind, coords in lines:
        family, value = kind.split(":", 1)
        half = {"highway": HALF_WIDTH_M, "railway": RAIL_HALF_WIDTH_M, "waterway": WATERWAY_HALF_WIDTH_M}[family][value]
        xs, ys = to_local.transform([c[0] for c in coords], [c[1] for c in coords])
        barriers.append(shapely.buffer(shapely.linestrings(np.column_stack([xs, ys])), half, quad_segs=2, cap_style="flat"))
    for wkb in water:
        geom = shapely.from_wkb(wkb)
        barriers.append(shapely.transform(geom, lambda xy: np.column_stack(to_local.transform(xy[:, 0], xy[:, 1]))))
    cut = shapely.union_all(shapely.make_valid(np.array(barriers, dtype=object)), grid_size=0.5)
    remainder = shapely.difference(perimeter, cut, grid_size=0.5)
    parts = [g for g in shapely.get_parts(remainder) if g.geom_type == "Polygon" and g.area >= MIN_BLOCK_M2]
    blocks: dict[str, Any] = {}
    for geom in parts:
        c = geom.centroid
        key = f"b-{round(c.x)}-{round(c.y)}"
        while key in blocks:
            key += "x"
        blocks[key] = geom
    if progress:
        progress(f"{city_id}: {len(blocks):,} blocks (pieces under {MIN_BLOCK_M2:g} m2 dropped)")
    target = out_dir() / f"{city_id}-blocks.wkb.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps({"city_id": city_id, "analysis_crs": aoi.analysis_crs,
                                  "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                  "rule": {"half_width_m": HALF_WIDTH_M, "rail_half_width_m": RAIL_HALF_WIDTH_M,
                                           "waterway_half_width_m": WATERWAY_HALF_WIDTH_M, "min_block_m2": MIN_BLOCK_M2},
                                  "blocks": {k: shapely.to_wkb(g, hex=True) for k, g in blocks.items()}}), encoding="utf-8")
    return blocks


def load_blocks(city_id: str) -> dict[str, Any]:
    data = json.loads((out_dir() / f"{city_id}-blocks.wkb.json").read_text(encoding="utf-8"))
    return {k: shapely.from_wkb(v) for k, v in data["blocks"].items()}


# ---------- 2. values ----------

def block_values(city_id: str, blocks: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """{block id: {"values": {G01: v, ...}, "na": [...], "missing": {G01: reason, ...}}} with the grid's definition."""
    from scipy import ndimage

    raster = landcover.load_raster(city_id)
    spec = raster.spec
    transform = from_origin(spec.min_x, spec.max_y, spec.pixel_m, spec.pixel_m)
    keys = list(blocks)
    labels = rasterize(((blocks[k], i + 1) for i, k in enumerate(keys)), out_shape=raster.classes.shape,
                       transform=transform, fill=0, all_touched=False, dtype="int32")
    classes = raster.classes
    n = len(keys) + 1
    aoi_px = np.bincount(labels.ravel(), minlength=n)
    counts_by_class = {code: np.bincount(labels.ravel(), weights=(classes.ravel() == code), minlength=n).astype(np.int64)
                       for code in np.unique(classes) if code != worldcover.NODATA}
    vegetation = np.isin(classes, worldcover.VEGETATION_CLASSES) & (labels > 0)
    components, _ = ndimage.label(vegetation, structure=np.ones((3, 3), dtype=int))
    pairs = components.astype(np.int64) * n + labels
    pair_ids, pair_px = np.unique(pairs[vegetation], return_counts=True)
    patches = np.bincount((pair_ids % n)[pair_px >= landcover.MIN_PATCH_PIXELS], minlength=n)

    land_px = sum((arr for code, arr in counts_by_class.items() if code != worldcover.WATER_CLASS), np.zeros(n, dtype=np.int64))
    extras = block_rasters.extra_values(city_id, raster, labels, n, land_px, aoi_px)
    out: dict[str, dict[str, Any]] = {}
    for i, key in enumerate(keys, start=1):
        counts = {int(code): int(arr[i]) for code, arr in counts_by_class.items() if arr[i]}
        stats = landcover._stats_from_counts(counts, int(aoi_px[i]))
        entry: dict[str, Any] = {"values": {}, "na": [], "missing": {}}
        if stats.aoi_pixels < MIN_PIXELS or (stats.coverage_fraction or 0) < landcover.MIN_COVERAGE_FRACTION:
            entry["missing"] = {k: "insufficient_coverage" for k in BLOCK_INDICATORS}
        elif stats.land_pixels <= 0:
            entry["na"] = list(BLOCK_INDICATORS)
        else:
            payload = landcover.indicator_values(stats, int(patches[i]))
            for k in BLOCK_INDICATORS:
                value = payload[k]["value"]
                if value is None:
                    entry["missing"][k] = "insufficient_coverage"
                else:
                    entry["values"][k] = round(float(value), 2)
        for name, extra in extras.items():
            state = int(extra["state"][i])
            if state == 2:
                entry["na"].append(name)
            elif state == 1 or not math.isfinite(float(extra["value"][i])):
                entry["missing"][name] = "insufficient_coverage"
            else:
                entry["values"][name] = round(float(extra["value"][i]), EXTRA_DECIMALS[name])
        if aoi_px[i] > 0 and land_px[i] / aoi_px[i] < MIN_LAND_SHARE:
            entry = {"values": {}, "na": list(BLOCK_INDICATORS) + list(extras), "missing": {}}
        out[key] = entry
    return out


# ---------- 3. tiles ----------

def _merc(lon: np.ndarray, lat: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    r = 6378137.0
    return r * np.radians(lon), r * np.log(np.tan(np.pi / 4 + np.radians(np.clip(lat, -85, 85)) / 2))


def generalize(z: int, merc: np.ndarray, props: list[dict[str, Any]], real_area: np.ndarray, lat0: float, unit: float) -> tuple[np.ndarray, list[dict[str, Any]]]:
    """The blocks as drawn at zoom z: (geometries in Web Mercator, properties).

    From zoom 11 up every block is kept as it is. Below that the blocks under `min_area_m2` are FUSED, not dropped
    (dropping them leaves black holes in a dense city, where almost every block is small): the small blocks that fall
    in the same patch of the threshold's size are dissolved into one shape, with the id of their largest member and,
    for each property, the area-weighted mean of the members that have it. A block that stays keeps its id, its
    geometry (simplified) and its values untouched. A property no member has stays absent (missing, never 0); `na`
    stays only for the indicators on which every member is not applicable.
    """
    threshold = min_area_m2(z, lat0)
    grow = closing_m(z)
    keep = real_area >= threshold
    small = np.nonzero(~keep)[0]
    out_geoms: list[Any] = []
    out_props: list[dict[str, Any]] = []
    kept = np.nonzero(keep)[0]
    base = merc[kept]
    if grow > 0:          # below the street scale, close the hairline gaps: no seams between blocks
        base = shapely.buffer(base, grow, quad_segs=1)
    for g, i in zip(shapely.simplify(base, unit, preserve_topology=True), kept):
        if g is not None and not g.is_empty:
            out_geoms.append(g)
            out_props.append(props[i])
    if len(small):
        patch = math.sqrt(threshold) / max(math.cos(lat0), 0.2) * 1.5          # Web Mercator metres
        centroids = shapely.get_coordinates(shapely.centroid(merc[small]))
        groups: dict[tuple[int, int], list[int]] = defaultdict(list)
        for i, (x, y) in zip(small, centroids):
            groups[(int(x // patch), int(y // patch))].append(i)
        for members in groups.values():
            geom = shapely.union_all(shapely.buffer(merc[members], max(grow, unit), quad_segs=1))
            geom = shapely.simplify(geom, unit, preserve_topology=True)
            if geom.is_empty:
                continue
            weights = real_area[members]
            lead = members[int(np.argmax(weights))]
            fused: dict[str, Any] = {"id": props[lead]["id"]}
            names = {k for m in members for k in props[m] if k not in ("id", "na")}
            for name in names:
                have = [(props[m][name], real_area[m]) for m in members if name in props[m]]
                fused[name] = round(sum(v * w for v, w in have) / sum(w for _, w in have), 3)
            na_sets = [set(props[m].get("na", "").split(",")) - {""} for m in members]
            na = set.intersection(*na_sets) if na_sets else set()
            if na:
                fused["na"] = ",".join(sorted(na))
            out_geoms.append(geom)
            out_props.append(fused)
    return np.array(out_geoms, dtype=object), out_props


def write_pmtiles(city_id: str, blocks: dict[str, Any], values: dict[str, dict[str, Any]]) -> dict[str, Any]:
    import mapbox_vector_tile
    from pmtiles.tile import Compression, TileType, zxy_to_tileid
    from pmtiles.writer import Writer

    aoi = aoi_module.load(city_id)
    to_wgs = Transformer.from_crs(aoi.analysis_crs, "EPSG:4326", always_xy=True)
    keys = list(blocks)
    geoms = np.array([blocks[k] for k in keys], dtype=object)

    def to_merc(xy: np.ndarray) -> np.ndarray:
        lon, lat = to_wgs.transform(xy[:, 0], xy[:, 1])
        mx, my = _merc(np.asarray(lon), np.asarray(lat))
        return np.column_stack([mx, my])

    merc = shapely.transform(geoms, to_merc)
    props = []
    for k in keys:
        v = values[k]
        p: dict[str, Any] = {"id": k, **v["values"]}
        if v["na"]:
            p["na"] = ",".join(v["na"])
        props.append(p)
    world = 2 * math.pi * 6378137.0
    origin = world / 2
    tiles: dict[int, bytes] = {}
    per_zoom: dict[int, int] = defaultdict(int)
    real_area = shapely.area(geoms)                       # m2 in the local metric CRS: the threshold is in real m2
    lat0 = math.radians((aoi.bbox_wgs84[1] + aoi.bbox_wgs84[3]) / 2)
    for z in range(MIN_ZOOM, MAX_ZOOM + 1):
        size = world / (2 ** z)
        unit = size / EXTENT
        zgeoms, zprops = generalize(z, merc, props, real_area, lat0, unit)
        simplified = zgeoms
        keep = np.ones(len(zgeoms), dtype=bool)
        tree = shapely.STRtree(zgeoms)
        kept_idx = np.arange(len(zgeoms))
        bounds = shapely.total_bounds(zgeoms)
        x0 = int((bounds[0] + origin) // size)
        x1 = int((bounds[2] + origin) // size)
        y0 = int((origin - bounds[3]) // size)
        y1 = int((origin - bounds[1]) // size)
        for tx in range(x0, x1 + 1):
            for ty in range(y0, y1 + 1):
                minx = tx * size - origin
                maxy = origin - ty * size
                box = (minx, maxy - size, minx + size, maxy)
                hits = tree.query(shapely.box(*box))
                if len(hits) == 0:
                    continue
                pad = unit * 8
                clip = shapely.clip_by_rect(simplified[kept_idx[hits]], box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad)
                features = [{"geometry": g, "properties": zprops[kept_idx[h]]} for g, h in zip(clip, hits) if not g.is_empty]
                if not features:
                    continue
                data = mapbox_vector_tile.encode([{"name": "blocks", "features": features}],
                                                 default_options={"quantize_bounds": box, "extents": EXTENT, "y_coord_down": False})
                tiles[zxy_to_tileid(z, tx, ty)] = gzip.compress(data, compresslevel=9)
                per_zoom[z] += 1
    target = tiles_path(city_id)
    target.parent.mkdir(parents=True, exist_ok=True)
    west, south, east, north = aoi.bbox_wgs84
    with target.open("wb") as f:
        writer = Writer(f)
        for tile_id in sorted(tiles):
            writer.write_tile(tile_id, tiles[tile_id])
        writer.finalize(
            {"tile_type": TileType.MVT, "tile_compression": Compression.GZIP, "min_zoom": MIN_ZOOM, "max_zoom": MAX_ZOOM,
             "min_lon_e7": int(west * 1e7), "min_lat_e7": int(south * 1e7), "max_lon_e7": int(east * 1e7), "max_lat_e7": int(north * 1e7),
             "center_zoom": 12, "center_lon_e7": int((west + east) / 2 * 1e7), "center_lat_e7": int((south + north) / 2 * 1e7)},
            {"name": f"{city_id} blocks", "vector_layers": [{"id": "blocks", "fields": {"id": "String", **{k: "Number" for k in ALL_INDICATORS}, "na": "String"},
                                                              "minzoom": MIN_ZOOM, "maxzoom": MAX_ZOOM}],
             "attribution": "© OpenStreetMap contributors (blocks) · © ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021)"},
        )
    return {"bytes": target.stat().st_size, "tiles": len(tiles), "per_zoom": dict(per_zoom)}


def write_index(entries: dict[str, dict[str, Any]]) -> Path:
    """apps/web/public/blocks/index.json: which cities have blocks, for which indicators, and how they were made."""
    path = WEB_PUBLIC / "blocks" / "index.json"
    current = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"cities": {}}
    current["cities"].update(entries)
    current["note"] = ("Display support only: blocks from OSM streets, railways and water; values with the 250 m definition "
                       "from WorldCover 10 m. DNA, Compare and statistics use the 250 m grid.")
    path.write_text(json.dumps(current, indent=1), encoding="utf-8")
    return path


def build(city_id: str, progress: Callable[[str], None] | None = None, reuse: bool = True) -> dict[str, Any]:
    """Blocks, values, tiles. `reuse`: keep the blocks already cut from OSM (the slow step) and redo values and tiles."""
    cached = out_dir() / f"{city_id}-blocks.wkb.json"
    blocks = load_blocks(city_id) if reuse and cached.exists() else build_blocks(city_id, progress)
    values = block_values(city_id, blocks)
    info = write_pmtiles(city_id, blocks, values)
    present = [k for k in ALL_INDICATORS if any(k in v["values"] for v in values.values())]
    states = {k: {"value": sum(1 for v in values.values() if k in v["values"]),
                  "missing": sum(1 for v in values.values() if k in v["missing"]),
                  "not_applicable": sum(1 for v in values.values() if k in v["na"])} for k in present}
    # POP is a density here (people per km2 of land), not people per 250 m cell: its own legend, from the block values.
    overrides: dict[str, Any] = {}
    pop = np.array([v["values"]["POP"] for v in values.values() if "POP" in v["values"]])
    if pop.size:
        qs = [float(round(float(x))) for x in np.quantile(pop, [0.0, 0.1, 0.25, 0.5, 0.75, 0.9])]
        stops = [q for i, q in enumerate(qs) if i == 0 or q > qs[i - 1]]
        colors = ["#440154", "#414487", "#2a788e", "#22a884", "#7ad151", "#fde725"]
        overrides["POP"] = {"unit": "people/km² of land",
                            "stops": [{"value": q, "color": colors[i], "label": f"{q:,.0f}"} for i, q in enumerate(stops)]}
    entry = {"url": f"blocks/{city_id}-blocks.pmtiles", "source_layer": "blocks", "indicators": present,
             "native_resolution_m": {k: block_rasters.NATIVE_RESOLUTION_M.get(k, 10) for k in present},
             "overrides": overrides,
             "blocks": len(blocks), "states": states, "min_zoom": MIN_ZOOM, "max_zoom": MAX_ZOOM,
             "bytes": info["bytes"], "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    write_index({city_id: entry})
    if progress:
        progress(f"{city_id}: {info['tiles']:,} tiles, {info['bytes'] / 1e6:.1f} MB, per zoom {info['per_zoom']}; states {states}")
    return entry
