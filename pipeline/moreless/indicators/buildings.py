"""Building footprints from Overture Maps (release 2026-11-18.0, theme buildings, ODbL), all eleven cities.

Per 250 m cell (footprints assigned by their representative point, the share of the cell's land from WorldCover):

  M01  building coverage (%)       100 x footprint area of the cell / land area of the cell
  M06  compactness (0-1)           median of 4 pi a / p^2 over the footprints of the cell
  M07  morphological diversity     normalised Shannon entropy of footprint-area classes (heights are too sparse
       (0-1)                       in Overture to add a height class: 13% of Rotterdam's buildings have one)

Footprints are mostly OpenStreetMap, merged by Overture with other sources; parts (building_part) are not read,
so overlapping parts cannot double count. All values are Proxy. A cell with fewer than 3 footprints has no
M06/M07 value (a gap), never a zero.
"""

from __future__ import annotations

import math
from collections import defaultdict
from datetime import datetime, timezone
from statistics import median
from typing import Any

import numpy as np
import pyarrow.parquet as pq
import shapely
from pyproj import Transformer

from ..geometry import aoi as aoi_module
from ..paths import raw_dir
from . import store

SOURCE_ID = "src-G04-overture"
RELEASE = "2026-11-18.0"
CITIES = ("rotterdam", "barcelona", "krakow", "sao-paulo", "singapore", "tirana", "skopje", "zagreb", "bogota", "nairobi", "jakarta")
AREA_CLASSES = [0, 50, 100, 200, 500, 1000, 5000, math.inf]   # m2


def path_for(city_id: str):
    return raw_dir(SOURCE_ID) / f"{city_id}-buildings-{RELEASE}.parquet"


def compute(city_id: str) -> dict[str, Any]:
    landcover = store.load(city_id, "landcover")
    aoi = aoi_module.load(city_id)
    size = landcover["grid"]["size_m"]
    land = {c: float(e.get("d") or 0.0) for c, e in landcover["series"]["G01"].items()}
    table = pq.read_table(path_for(city_id), columns=["geometry", "is_underground"])
    geoms = shapely.from_wkb(table.column("geometry").to_numpy(zero_copy_only=False))
    under = table.column("is_underground").to_pylist()
    keep = np.array([not u for u in under])
    geoms = geoms[keep]
    to_local = Transformer.from_crs("EPSG:4326", aoi.analysis_crs, always_xy=True)
    geoms = shapely.transform(geoms, lambda xy: np.column_stack(to_local.transform(xy[:, 0], xy[:, 1])))
    points = shapely.point_on_surface(geoms)
    polygon = aoi.analysis_geometry
    shapely.prepare(polygon)
    inside = shapely.contains(polygon, points)
    geoms, points = geoms[inside], points[inside]
    areas = shapely.area(geoms)
    perims = shapely.length(geoms)
    xs, ys = shapely.get_x(points), shapely.get_y(points)

    area_sum: dict[str, float] = defaultdict(float)
    compact: dict[str, list[float]] = defaultdict(list)
    classes: dict[str, list[int]] = defaultdict(list)
    for x, y, a, p in zip(xs, ys, areas, perims):
        cell = f"g{size}-{math.floor(x / size)}-{math.floor(y / size)}"
        area_sum[cell] += a
        if p > 0:
            compact[cell].append(4 * math.pi * a / (p * p))
        classes[cell].append(next(i for i, edge in enumerate(AREA_CLASSES[1:]) if a < edge))

    k = len(AREA_CLASSES) - 1
    series = {"M01": {}, "M06": {}, "M07": {}}
    gaps = {"M01": {}, "M06": {}, "M07": {}}
    for cell, land_m2 in land.items():
        if land_m2 <= 0:
            for key in series:
                gaps[key][cell] = "not_applicable"
            continue
        a = area_sum.get(cell, 0.0)
        series["M01"][cell] = {"v": round(min(100.0, 100.0 * a / land_m2), 2), "c": 1.0, "n": round(a, 1), "d": round(land_m2, 1), "p": 0}
        values = compact.get(cell, [])
        if len(values) >= 3:
            series["M06"][cell] = {"v": round(median(values), 3), "c": 1.0, "n": len(values), "d": len(values), "p": 0}
            counts = np.bincount(classes[cell], minlength=k)
            shares = counts[counts > 0] / counts.sum()
            entropy = float(-(shares * np.log(shares)).sum() / math.log(k))
            series["M07"][cell] = {"v": round(entropy, 3), "c": 1.0, "n": len(values), "d": k, "p": 0}
        else:
            gaps["M06"][cell] = gaps["M07"][cell] = "insufficient_coverage"
    for cell, reason in landcover["gaps"]["G01"].items():
        for key in series:
            gaps[key].setdefault(cell, reason)

    land_total = float(landcover["qa"]["derived_land_km2"]) * 1e6
    all_classes = np.bincount([c for v in classes.values() for c in v], minlength=k)
    shares = all_classes[all_classes > 0] / all_classes.sum()
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")

    def record(indicator_id: str, value: float, unit: str, flags: list[str]) -> dict[str, Any]:
        return {"city_id": city_id, "area_id": "city", "indicator_id": indicator_id, "subseries": None, "period": "2026",
                "value": value, "unit": unit, "evidence_type": "proxy", "source_ids": [SOURCE_ID], "source_period": RELEASE,
                "native_support": "point", "native_resolution_m": None, "aggregation_method": "overture_footprints_inside_perimeter",
                "coverage_fraction": None, "sample_n": int(len(areas)), "numerator": None, "denominator": None,
                "missing_reason": None, "method_version": "1.0.0", "computed_at": now, "release_id": "draft", "qa_flags": flags}

    records = [
        record("M01", 100.0 * float(areas.sum()) / land_total, "%", ["overture_buildings_release_2026_11_18", "no_union_parts_not_read"]),
        record("M06", float(median(4 * math.pi * a / (p * p) for a, p in zip(areas, perims) if p > 0)), "0–1", ["median_isoperimetric_quotient"]),
        record("M07", float(-(shares * np.log(shares)).sum() / math.log(k)), "0–1", ["area_classes_only_heights_too_sparse", f"classes_m2_{AREA_CLASSES[1:-1]}"]),
    ]
    return {"city_id": city_id, "merge_into": "landcover", "indicator_ids": ["M01", "M06", "M07"], "city_records": records,
            "series": series, "gaps": gaps, "qa": {"footprints": int(len(areas))},
            "lineage": [{"source_id": SOURCE_ID, "evidence_type": "proxy", "resource_url": f"s3://overturemaps-us-west-2/release/{RELEASE}/theme=buildings/type=building/"}]}


def build_all() -> list[str]:
    done = []
    for city_id in CITIES:
        if path_for(city_id).exists():
            store.save(city_id, "buildings", compute(city_id))
            done.append(city_id)
    return done
