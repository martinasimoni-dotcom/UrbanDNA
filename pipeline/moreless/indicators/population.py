"""Population per cell: a SUPPORT layer from GHS-POP R2023A (epoch 2020, 100 m), not an indicator.

It is the denominator the access indicators will need, and it is published with its own label:
"Support layer — modelled population, not an indicator". GHS-POP is a model (census counts
disaggregated on built-up layers); the epoch is 2020, whatever the year of the other layers.

Method. Each 100 m pixel of GHS-POP (people per pixel, Mollweide equal-area) is assigned by its
centre to the 250 m cell of the city's analysis grid and kept only if the centre lies inside the
analysis perimeter. Sums per cell and per city come from the pixels, never from a mean of cells.
Pixels without a value (nodata) are not counted as zero: they are reported.
"""

from __future__ import annotations

import json
import zipfile
from pathlib import Path
from typing import Any

import numpy as np
import rasterio
import shapely
from pyproj import Transformer
from rasterio.windows import Window, from_bounds

from ..adapters import ghspop
from ..geometry import aoi as aoi_module
from ..paths import DATA_PROCESSED

SUPPORT_DIR = DATA_PROCESSED / "support"
MOLLWEIDE = ghspop.MOLLWEIDE


def path_for(city_id: str) -> Path:
    return SUPPORT_DIR / f"{city_id}-population.json"


def load(city_id: str) -> dict[str, Any] | None:
    """The computed population of a city, or None: absent means absent, never zero."""
    target = path_for(city_id)
    if not target.exists():
        return None
    return json.loads(target.read_text(encoding="utf-8"))


def compute(city_id: str, bundle: dict[str, Any]) -> dict[str, Any]:
    aoi = aoi_module.load(city_id)
    if aoi is None:
        raise ValueError(f"no perimeter for {city_id}")
    grid = bundle["grid"]
    size = grid["size_m"]
    cells = {cell["id"] for cell in grid["cells"]}

    west, south, east, north = aoi.bbox_wgs84
    to_moll = Transformer.from_crs("EPSG:4326", MOLLWEIDE, always_xy=True)
    corners = [to_moll.transform(lon, lat) for lon in (west, east) for lat in (south, north)]
    box = (min(x for x, _ in corners) - 500, min(y for _, y in corners) - 500, max(x for x, _ in corners) + 500, max(y for _, y in corners) + 500)
    to_local = Transformer.from_crs(MOLLWEIDE, aoi.analysis_crs, always_xy=True)
    polygon = aoi.analysis_geometry
    shapely.prepare(polygon)

    totals: dict[str, float] = {}
    inside_total = 0.0
    nodata_pixels = 0
    pixels_in_perimeter = 0
    cells_outside_grid = 0.0
    tiles_used: list[str] = []
    seen_tiles = [t for t in ghspop.tiles_for_bbox(list(aoi.bbox_wgs84)) if ghspop.cached_tile(*t)]
    if not seen_tiles:
        raise ValueError(f"no GHS-POP tile in the cache for {city_id}")

    for tile in seen_tiles:
        path = ghspop.cached_tile(*tile)
        assert path is not None
        with zipfile.ZipFile(path) as archive:
            tif = next(n for n in archive.namelist() if n.lower().endswith(".tif"))
        with rasterio.open(f"zip://{path}!{tif}") as src:
            left, bottom, right, top = src.bounds
            if box[0] > right or box[2] < left or box[1] > top or box[3] < bottom:
                continue
            clipped = (max(box[0], left), max(box[1], bottom), min(box[2], right), min(box[3], top))
            window = from_bounds(*clipped, transform=src.transform).round_offsets().round_lengths()
            data = src.read(1, window=window).astype("float64")
            win_transform = src.window_transform(window)
            nodata = src.nodata
        tiles_used.append(path.name)
        rows, cols = data.shape
        col_idx, row_idx = np.meshgrid(np.arange(cols), np.arange(rows))
        xs, ys = rasterio.transform.xy(win_transform, row_idx.ravel(), col_idx.ravel(), offset="center")
        lx, ly = to_local.transform(np.asarray(xs), np.asarray(ys))
        values = data.ravel()
        inside = shapely.contains_xy(polygon, lx, ly)
        invalid = np.zeros_like(inside) if nodata is None else (values == nodata) | (values < 0)
        nodata_pixels += int((inside & invalid).sum())
        pixels_in_perimeter += int(inside.sum())
        keep = inside & ~invalid
        ix = np.floor(lx[keep] / size).astype(int)
        iy = np.floor(ly[keep] / size).astype(int)
        for cx, cy, v in zip(ix, iy, values[keep]):
            cell_id = f"g{size}-{cx}-{cy}"
            if cell_id in cells:
                totals[cell_id] = totals.get(cell_id, 0.0) + float(v)
            else:
                cells_outside_grid += float(v)
            inside_total += float(v)

    return {
        "city_id": city_id,
        "layer_id": "POP",
        "kind": "support_layer",
        "label": "Population (modelled)",
        "unit": "people per cell",
        "product": "GHS-POP R2023A",
        "epoch": ghspop.EPOCH,
        "resolution_m": ghspop.RESOLUTION_M,
        "licence": ghspop.LICENCE,
        "evidence_type": "proxy",
        "note": "Support layer, not an indicator: modelled population, census counts disaggregated on built-up layers.",
        "analysis_crs": aoi.analysis_crs,
        "grid_size_m": size,
        "cells": {cell: round(value, 2) for cell, value in totals.items()},
        "city_total": round(inside_total, 1),
        "qa": {
            "tiles": tiles_used,
            "pixels_in_perimeter": pixels_in_perimeter,
            "nodata_pixels_in_perimeter": nodata_pixels,
            "population_in_cells_of_the_grid": round(sum(totals.values()), 1),
            "population_in_perimeter_outside_the_grid": round(cells_outside_grid, 1),
            "cells_with_population": sum(1 for v in totals.values() if v > 0),
            "cells_in_grid": len(cells),
        },
    }


def save(city_id: str, payload: dict[str, Any]) -> Path:
    SUPPORT_DIR.mkdir(parents=True, exist_ok=True)
    target = path_for(city_id)
    target.write_text(json.dumps(payload, ensure_ascii=False) + "\n", encoding="utf-8")
    return target
