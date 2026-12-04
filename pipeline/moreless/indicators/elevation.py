"""ELEV: mean Copernicus DEM GLO-30 height per 250 m cell. A SUPPORT layer, not an indicator (W06 is the gradient of
routes; this is the surface height). It is a surface model: buildings and canopy are in it. Proxy.

Same rule as the other land layers: land pixels of WorldCover only, and a cell needs 80% of its land pixels with a
DEM value, otherwise it has no value (never 0). The 10 m pixels repeat the 30 m DEM pixel they fall in.
"""

from __future__ import annotations

from typing import Any

from .. import block_rasters
from ..adapters import copdem
from . import landcover, store

BUNDLE = "elevation"


def compute(city_id: str) -> dict[str, Any] | None:
    bundle = store.load(city_id, "landcover")
    if bundle is None:
        return None
    raster = landcover.load_raster(city_id)
    cells = block_rasters.cell_elevation(city_id, raster, bundle["grid"]["size_m"], set(bundle["series"]["G01"]))
    if not cells:
        return None
    return {
        "city_id": city_id, "merge_into": "landcover", "indicator_ids": [], "city_records": [], "series": {}, "gaps": {},
        "support_layers": {"ELEV": {
            "label": "Elevation, Copernicus DEM GLO-30 (not an indicator)",
            "unit": "m",
            "note": "Support layer, Proxy: mean height of a surface model (buildings and tree canopy included) over land pixels.",
            "cells": cells}},
        "qa": {"cells_with_elevation": len(cells)},
        "lineage": [{"source_id": copdem.SOURCE_ID, "evidence_type": "proxy",
                     "resource_url": "https://copernicus-dem-30m.s3.amazonaws.com/"}],
    }


def build_all(cities: list[str]) -> list[str]:
    done = []
    for city_id in cities:
        bundle = compute(city_id)
        if bundle:
            store.save(city_id, BUNDLE, bundle)
            done.append(city_id)
    return done
