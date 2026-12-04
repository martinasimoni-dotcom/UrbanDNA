"""C03 air temperature and C07 precipitation (rainfall branch) from ERA5-Land, city level. Proxy.

  C03  mean of hourly 2 m temperature 2023-2025 over the ERA5-Land grid points inside the perimeter (°C);
       subseries p95 = 95th percentile of the same hourly values
  C07  precipitation: mean yearly total 2023-2025 (mm/year), from the daily totals (00 UTC values, see the adapter);
       flood exposure stays Missing (no hazard map)

The grid is about 0.1° (some 9-11 km): a regional climate value, never a street or block value. When no grid point
falls inside the perimeter, the nearest point to the perimeter's centre is used and flagged.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import shapely
from pyproj import Transformer

from ..adapters import era5
from ..geometry import aoi as aoi_module
from . import store

BUNDLE = "era5"


def read_variable(path: Path, name: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(values [time, lat, lon] as float64 with fill as NaN, latitudes, longitudes) from a CDS NetCDF-4 file."""
    import h5py

    with h5py.File(path, "r") as f:
        if name not in f:
            raise KeyError(f"{path.name}: no variable {name!r} (found {sorted(f.keys())})")
        var = f[name]
        data = var[...].astype("float64")
        attrs = {k: var.attrs[k] for k in var.attrs}
        fill = attrs.get("_FillValue")
        if fill is not None:
            data[data == float(np.asarray(fill).ravel()[0])] = np.nan
        scale = float(np.asarray(attrs.get("scale_factor", 1.0)).ravel()[0])
        offset = float(np.asarray(attrs.get("add_offset", 0.0)).ravel()[0])
        data = data * scale + offset
        lats = f["latitude"][...].astype("float64")
        lons = f["longitude"][...].astype("float64")
    if data.ndim == 2:
        data = data[np.newaxis, ...]
    return data, lats, lons


def grid_mask(city_id: str, lats: np.ndarray, lons: np.ndarray) -> tuple[np.ndarray, bool]:
    aoi = aoi_module.load(city_id)
    to_local = Transformer.from_crs("EPSG:4326", aoi.analysis_crs, always_xy=True)
    lon2, lat2 = np.meshgrid(lons, lats)
    x, y = to_local.transform(lon2.ravel(), lat2.ravel())
    polygon = aoi.analysis_geometry
    inside = shapely.contains_xy(polygon, np.asarray(x), np.asarray(y)).reshape(lat2.shape)
    if inside.any():
        return inside, False
    centre = polygon.centroid
    d = (np.asarray(x) - centre.x) ** 2 + (np.asarray(y) - centre.y) ** 2
    mask = np.zeros(lat2.size, dtype=bool)
    mask[int(np.argmin(d))] = True
    return mask.reshape(lat2.shape), True


def city_values(city_id: str, t2m_files: list[Path], tp_files: list[Path]) -> dict[str, Any]:
    temps, mask, nearest = [], None, False
    for path in t2m_files:
        data, lats, lons = read_variable(path, "t2m")
        if mask is None:
            mask, nearest = grid_mask(city_id, lats, lons)
        temps.append(data[:, mask] - 273.15)
    t = np.concatenate([a.ravel() for a in temps])
    t = t[np.isfinite(t)]
    daily = []
    for path in tp_files:
        data, lats, lons = read_variable(path, "tp")
        m, _ = grid_mask(city_id, lats, lons)
        daily.append(np.nanmean(data[:, m], axis=1) * 1000.0)     # m -> mm, mean over the grid points, one value a day
    series = np.concatenate(daily) if daily else np.array([])
    # the first 00 UTC value (1 January of the first year) closes the previous year: dropped
    series = series[1:]
    years = len(era5.YEARS)
    return {"t_mean": float(t.mean()) if t.size else None, "t_p95": float(np.percentile(t, 95)) if t.size else None,
            "hours": int(t.size), "grid_points": int(mask.sum()) if mask is not None else 0, "nearest": nearest,
            "p_year": float(np.nansum(series) / years) if series.size else None, "days": int(np.isfinite(series).sum())}


def compute(city_id: str) -> dict[str, Any] | None:
    paths = era5.cached(city_id)
    if not paths:
        return None
    t2m = [p for p in paths if "-t2m-" in p.name]
    tp = sorted([p for p in paths if "-tp-" in p.name])
    v = city_values(city_id, t2m, tp)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    flags = ["era5_land_0_1_degree_not_microclimate", f"grid_points_{v['grid_points']}"] + (["nearest_grid_point_none_inside"] if v["nearest"] else [])
    period = f"{era5.YEARS[0]}-{era5.YEARS[-1]}"

    def record(indicator: str, sub: str | None, value: float, unit: str, extra: list[str], n: int) -> dict[str, Any]:
        return {"city_id": city_id, "area_id": "city", "indicator_id": indicator, "subseries": sub, "period": period, "value": value,
                "unit": unit, "evidence_type": "proxy", "source_ids": [era5.SOURCE_ID], "source_period": period, "native_support": "grid",
                "native_resolution_m": 9000.0, "aggregation_method": "mean_over_era5_land_grid_points_in_perimeter", "coverage_fraction": None,
                "sample_n": n, "numerator": None, "denominator": None, "missing_reason": None, "method_version": "1.0.0",
                "computed_at": now, "release_id": "draft", "qa_flags": flags + extra}

    records = []
    if v["t_mean"] is not None:
        records += [record("C03", None, v["t_mean"], "°C", ["mean_of_hourly_2m_temperature"], v["hours"]),
                    record("C03", "mean", v["t_mean"], "°C", [], v["hours"]),
                    record("C03", "p95", v["t_p95"], "°C", ["p95_of_hourly_2m_temperature"], v["hours"])]
    if v["p_year"] is not None:
        records += [record("C07", None, v["p_year"], "mm/year", ["rainfall_branch_only_flood_exposure_missing", "daily_totals_from_00_utc_values"], v["days"]),
                    record("C07", "precipitation", v["p_year"], "mm/year", [], v["days"])]
    return {"city_id": city_id, "indicator_ids": [], "city_records": records, "series": {}, "gaps": {}, "qa": v,
            "lineage": [{"source_id": era5.SOURCE_ID, "evidence_type": "proxy", "resource_url": "https://cds.climate.copernicus.eu/datasets/reanalysis-era5-land"}]}


def build_all(cities: list[str]) -> list[str]:
    done = []
    for city_id in cities:
        bundle = compute(city_id)
        if bundle:
            store.save(city_id, BUNDLE, bundle)
            done.append(city_id)
    return done
