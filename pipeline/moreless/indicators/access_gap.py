"""S01 access gap: residents under 18 against all residents, walking access to a mapped school (A01, 1,200 m).

  S01 = share of under-18 residents in cells that reach a school  -  share of all residents in such cells
        (percentage points; negative means children are worse placed than the population as a whole)

Both populations come from ONE source, WorldPop Global2 R2025A 2020 100 m constrained (total population and
population under 18), so the two shares are consistent with each other. This is a second population source next to
GHS-POP (used for the other access indicators): the two are not mixed in any number. WorldPop's own release
statement calls R2025A an alpha version that may not capture high urban densities well. Proxy.

WorldPop's age structure is resolved by administrative unit. Where one under-18 share covers >= 80% of a city's
residents the gap is zero by construction: the record is then Missing (insufficient_coverage) with that reason
written in the flags, never a zero.
"""

from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Any

import numpy as np
import rasterio
import shapely
from pyproj import Transformer
from rasterio.windows import from_bounds

from ..adapters import worldpop
from ..geometry import aoi as aoi_module
from . import store


def _per_cell(city_id: str, path, size: int, cells: set[str]) -> dict[str, float]:
    aoi = aoi_module.load(city_id)
    west, south, east, north = aoi.bbox_wgs84
    to_local = Transformer.from_crs("EPSG:4326", aoi.analysis_crs, always_xy=True)
    polygon = aoi.analysis_geometry
    shapely.prepare(polygon)
    with rasterio.open(path) as src:
        win = from_bounds(west, south, east, north, transform=src.transform).round_offsets().round_lengths()
        data = src.read(1, window=win, boundless=True, fill_value=src.nodata if src.nodata is not None else 0).astype("float64")
        transform = src.window_transform(win)
        nodata = src.nodata
    rows, cols = data.shape
    cc, rr = np.meshgrid(np.arange(cols), np.arange(rows))
    xs, ys = rasterio.transform.xy(transform, rr.ravel(), cc.ravel(), offset="center")
    lx, ly = to_local.transform(np.asarray(xs), np.asarray(ys))
    values = data.ravel()
    ok = shapely.contains_xy(polygon, lx, ly) & (values > 0) & ((values != nodata) if nodata is not None else True)
    out: dict[str, float] = {}
    for x, y, v in zip(lx[ok], ly[ok], values[ok]):
        cell = f"g{size}-{math.floor(x / size)}-{math.floor(y / size)}"
        if cell in cells:
            out[cell] = out.get(cell, 0.0) + float(v)
    return out


UNIFORM_LIMIT = 0.8   # a single under-18 share over >= 80% of residents: the gap is ~0 by construction, not measured


def modal_age_zone_share(pop: dict[str, float], kids: dict[str, float]) -> float:
    """Share of residents living in cells with the most common under-18 share (rounded to 4 decimals).

    WorldPop distributes age structure by administrative unit; where one unit covers the city, the under-18 share is
    the same in every cell and S01 cannot differ from zero.
    """
    weight: dict[float, float] = {}
    for cell, p in pop.items():
        if p > 0 and cell in kids:
            key = round(kids[cell] / p, 4)
            weight[key] = weight.get(key, 0.0) + p
    total = sum(weight.values())
    return max(weight.values()) / total if total else 1.0


def compute(city_id: str) -> dict[str, Any] | None:
    pop_path, kid_path = worldpop.cached(city_id, "pop"), worldpop.cached(city_id, "under18")
    network = store.load(city_id, "network")
    landcover = store.load(city_id, "landcover")
    if not (pop_path and kid_path and network and "A01" in network.get("series", {})):
        return None
    size = landcover["grid"]["size_m"]
    reach = network["series"]["A01"]
    cells = set(reach)
    pop = _per_cell(city_id, pop_path, size, cells)
    kids = _per_cell(city_id, kid_path, size, cells)
    total_pop = sum(pop.values())
    total_kids = sum(kids.values())
    if not total_pop or not total_kids:
        return None
    reached_pop = sum(v for c, v in pop.items() if reach[c]["v"] > 0)
    reached_kids = sum(v for c, v in kids.items() if reach[c]["v"] > 0)
    gap = 100.0 * reached_kids / total_kids - 100.0 * reached_pop / total_pop
    modal = modal_age_zone_share(pop, kids)
    uniform = modal >= UNIFORM_LIMIT
    record = {
        "city_id": city_id, "area_id": "city", "indicator_id": "S01", "subseries": None, "period": "2020",
        "value": None if uniform else gap,
        "unit": "percentage points", "evidence_type": "missing" if uniform else "proxy",
        "source_ids": [worldpop.SOURCE_ID, "src-G05-osm"],
        "source_period": "2020", "native_support": "city", "native_resolution_m": 100.0,
        "aggregation_method": "share_of_group_in_cells_reaching_a_school_minus_share_of_all",
        "coverage_fraction": None, "sample_n": len(cells), "numerator": None, "denominator": None,
        "missing_reason": "insufficient_coverage" if uniform else None,
        "method_version": "1.0.0", "computed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "release_id": "draft",
        "qa_flags": ["group_under_18_vs_all_residents", "access_to_a_mapped_school_within_1200_m", "worldpop_global2_r2025a_alpha",
                     "one_population_source_for_both_shares", f"modal_age_zone_holds_{round(100 * modal)}_pct_of_residents"]
                    + (["worldpop_under18_share_uniform_within_city_gap_would_be_zero_by_construction"] if uniform else []),
    }
    return {"city_id": city_id, "indicator_ids": [], "city_records": [record], "series": {}, "gaps": {},
            "qa": {"under18": round(total_kids), "all": round(total_pop), "under18_reached_pct": round(100 * reached_kids / total_kids, 2),
                   "all_reached_pct": round(100 * reached_pop / total_pop, 2)},
            "lineage": [{"source_id": worldpop.SOURCE_ID}, {"source_id": "src-G05-osm"}]}


def build_all(cities: list[str]) -> list[str]:
    done = []
    for city_id in cities:
        bundle = compute(city_id)
        if bundle:
            store.save(city_id, "accessgap", bundle)
            done.append(city_id)
    return done
