"""Morphology from GHS-BUILT-S and GHS-BUILT-V R2023A (epoch 2020, 100 m): a Proxy, from raster estimates.

Per 250 m cell of the city's grid (the grid of the land-cover bundle, so the cells are the same):

  M03   weighted mean height   = sum(V) / sum(S)                      m   (volume over built surface: the
                                                                          footprint-weighted mean height)
  M04   volumetric intensity   = sum(V) / land area                   m3/m2
  M02-S floor-area ratio, height/3 m scenario = sum(V) / 3 / land area   m2/m2   (support layer, not M02)
  G07-P built-up surface share = 100 x sum(S) / land area              %       (support layer, not G07)

Each 100 m pixel goes to the 250 m cell that holds its centre, and only if the centre is inside the
perimeter. Because a cell then holds 6 or 7 pixels, the pixel sums are divided by the area of the pixels
assigned (n x 10,000 m2) and scaled to land by the cell's land share from WorldCover: built over land, not
over a nominal 62,500 m2. A cell with no built surface has no height: M03 is not applicable there.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import numpy as np
import rasterio
import shapely
from pyproj import Transformer
from rasterio.windows import from_bounds

from .. import config
from ..adapters import ghsbuilt, ghspop
from ..geometry import aoi as aoi_module
from . import store

BUNDLE = "built"
METHOD_VERSION = "1.0.0"
PIXEL_M2 = 10_000.0
FLOOR_HEIGHT_M = 3.0


def _sums(city_id: str, product: str, cells: set[str], size: int) -> tuple[dict[str, float], dict[str, int], float, list[str]]:
    aoi = aoi_module.load(city_id)
    assert aoi is not None
    to_moll = Transformer.from_crs("EPSG:4326", ghspop.MOLLWEIDE, always_xy=True)
    west, south, east, north = aoi.bbox_wgs84
    corners = [to_moll.transform(lon, lat) for lon in (west, east) for lat in (south, north)]
    box = (min(x for x, _ in corners) - 500, min(y for _, y in corners) - 500,
           max(x for x, _ in corners) + 500, max(y for _, y in corners) + 500)
    to_local = Transformer.from_crs(ghspop.MOLLWEIDE, aoi.analysis_crs, always_xy=True)
    polygon = aoi.analysis_geometry
    shapely.prepare(polygon)
    sums: dict[str, float] = {}
    counts: dict[str, int] = {}
    total = 0.0
    files: list[str] = []
    for tile in ghspop.tiles_for_bbox(list(aoi.bbox_wgs84)):
        path = ghsbuilt.cached_tile(product, *tile)
        if path is None:
            raise FileNotFoundError(f"GHS-BUILT-{product} tile R{tile[0]}_C{tile[1]} is not in the cache")
        with rasterio.open(ghsbuilt.open_tif(path)) as src:
            left, bottom, right, top = src.bounds
            if box[0] > right or box[2] < left or box[1] > top or box[3] < bottom:
                continue
            clipped = (max(box[0], left), max(box[1], bottom), min(box[2], right), min(box[3], top))
            window = from_bounds(*clipped, transform=src.transform).round_offsets().round_lengths()
            data = src.read(1, window=window).astype("float64")
            transform = src.window_transform(window)
            nodata = src.nodata
        files.append(path.name)
        rows, cols = data.shape
        col_idx, row_idx = np.meshgrid(np.arange(cols), np.arange(rows))
        xs, ys = rasterio.transform.xy(transform, row_idx.ravel(), col_idx.ravel(), offset="center")
        lx, ly = to_local.transform(np.asarray(xs), np.asarray(ys))
        values = data.ravel()
        inside = shapely.contains_xy(polygon, lx, ly)
        valid = inside & (values >= 0) & ((values != nodata) if nodata is not None else True)
        ix = np.floor(lx[valid] / size).astype(int)
        iy = np.floor(ly[valid] / size).astype(int)
        for cx, cy, v in zip(ix, iy, values[valid]):
            cell = f"g{size}-{cx}-{cy}"
            if cell in cells:
                sums[cell] = sums.get(cell, 0.0) + float(v)
                counts[cell] = counts.get(cell, 0) + 1
            total += float(v)
    return sums, counts, total, files


def _record(indicator_id: str, value: float, unit: str, numerator: float, denominator: float, n: int, flags: list[str]) -> dict[str, Any]:
    return {
        "city_id": None, "area_id": "city", "indicator_id": indicator_id, "subseries": None,
        "period": "2020", "value": value, "unit": unit, "evidence_type": "proxy",
        "source_ids": [ghsbuilt.SOURCE_ID], "source_period": "2020", "native_support": "raster",
        "native_resolution_m": 100.0, "aggregation_method": "sum_of_pixels_inside_the_perimeter",
        "coverage_fraction": 1.0, "sample_n": n, "numerator": numerator, "denominator": denominator,
        "missing_reason": None, "method_version": METHOD_VERSION,
        "computed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "release_id": "draft",
        "qa_flags": flags,
    }


def compute(city_id: str) -> dict[str, Any]:
    landcover = store.load(city_id, "landcover")
    if landcover is None:
        raise FileNotFoundError(f"no land-cover bundle for {city_id}: build it first")
    grid = landcover["grid"]
    size = grid["size_m"]
    land_cells = landcover["series"]["G01"]          # cells with land: value and land area d (m2)
    water_only = {c for c, r in landcover["gaps"]["G01"].items() if r == "not_applicable"}
    cells = set(land_cells) | water_only
    s_sum, s_n, s_total, s_files = _sums(city_id, "S", cells, size)
    v_sum, v_n, v_total, v_files = _sums(city_id, "V", cells, size)

    series: dict[str, dict[str, dict[str, float]]] = {"M03": {}, "M04": {}}
    gaps: dict[str, dict[str, str]] = {"M03": {}, "M04": {}}
    support = {"M02S": {}, "G07P": {}}
    for cell, entry in land_cells.items():
        n = s_n.get(cell, 0)
        if n == 0:
            gaps["M03"][cell] = gaps["M04"][cell] = "insufficient_coverage"
            continue
        land = float(entry.get("d") or 0.0)
        land_share = min(1.0, land / (size * size)) if land > 0 else 0.0
        if land_share <= 0:
            gaps["M03"][cell] = gaps["M04"][cell] = "not_applicable"
            continue
        area = n * PIXEL_M2 * land_share                     # land area represented by the assigned pixels
        s = s_sum.get(cell, 0.0)
        v = v_sum.get(cell, 0.0)
        series["M04"][cell] = {"v": round(v / area, 4), "c": 1.0, "n": round(v, 1), "d": round(area, 1), "p": 0}
        support["M02S"][cell] = round(v / FLOOR_HEIGHT_M / area, 4)
        support["G07P"][cell] = round(min(100.0, 100.0 * s / area), 2)
        if s > 0:
            series["M03"][cell] = {"v": round(v / s, 2), "c": 1.0, "n": round(v, 1), "d": round(s, 1), "p": 0}
        else:
            gaps["M03"][cell] = "not_applicable"          # no built surface, so no height
    for cell in water_only:
        for key in ("M03", "M04"):
            gaps[key][cell] = "not_applicable"

    land_m2 = float(landcover["qa"]["derived_land_km2"]) * 1e6
    records = [
        _record("M03", v_total / s_total, "m", v_total, s_total, sum(s_n.values()),
                ["volume_over_built_surface", "raster_estimate_not_observed_heights"]),
        _record("M04", v_total / land_m2, "m3/m2", v_total, land_m2, sum(v_n.values()),
                ["land_area_from_worldcover_derived_land"]),
    ]
    for record in records:
        record["city_id"] = city_id
    return {
        "city_id": city_id,
        "merge_into": "landcover",
        "indicator_ids": ["M03", "M04"],
        "city_records": records,
        "series": series,
        "gaps": gaps,
        "support_layers": {
            "M02S": {
                "label": "Floor-area ratio, height/3 m scenario (not M02)",
                "unit": "m2/m2",
                "note": "Scenario, Proxy: GHS-BUILT-V volume divided by 3 m per floor and by land area. M02 itself stays Missing: floor counts are not mapped.",
                "cells": support["M02S"],
            },
            "G07P": {
                "label": "Built-up surface share, GHS-BUILT-S (not G07)",
                "unit": "%",
                "note": "Proxy: built-up surface over land. It is not imperviousness; G07 itself stays Missing.",
                "cells": support["G07P"],
            },
        },
        "qa": {"tiles_s": s_files, "tiles_v": v_files, "built_surface_m2": s_total, "built_volume_m3": v_total},
        "lineage": [{"source_id": ghsbuilt.SOURCE_ID, "evidence_type": "proxy",
                     "resource_url": ghsbuilt.listing_url("S"), "product": "GHS-BUILT-S and -V R2023A E2020 100 m"}],
    }


def build_all() -> list[str]:
    done = []
    for city_id in config.city_ids():
        store.save(city_id, BUNDLE, compute(city_id))
        done.append(city_id)
    return done
