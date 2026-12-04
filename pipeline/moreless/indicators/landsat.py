"""Land surface temperature from Landsat 8/9 Collection 2 Level-2 (ST_B10), via Microsoft Planetary Computer.

Window reads only: for each scene the city's box is read from the cloud-optimised ST_B10 and QA_PIXEL files
(anonymous SAS token), never the whole scene. Per scene, per 30 m pixel:

  ST (deg C) = DN x 0.00341802 + 149 - 273.15            (USGS Collection 2 scale and offset)
  masked when QA_PIXEL flags fill, dilated cloud, cirrus, cloud, cloud shadow or snow, or DN = 0

Per pixel the median of the valid passes is kept only with at least 3 valid observations (the dossier's rule);
otherwise the pixel is missing. Water pixels (QA_PIXEL water bit) never enter a land indicator.

  C01  LST (deg C)              mean of the land pixels of the cell; city value: median of land pixels
  C02  surface anomaly (deg C)  C01 minus the median LST of a peri-urban reference: land pixels between 2 and
                                5 km outside the perimeter (saved in the bundle's qa)
  C04  population exposure (%)  share of residents (GHS-POP) in cells whose LST is above T, T = P90 of the
                                city's land pixels in this window (the frozen local baseline)

A cell with fewer than 80% of its land pixels valid (the project's coverage threshold) is a gap (`insufficient_coverage`). All values are Proxy.
"""

from __future__ import annotations

import json
import math
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import numpy as np
import rasterio
import shapely
from pyproj import Transformer
from rasterio.windows import Window, from_bounds

from .. import config
from ..adapters.base import USER_AGENT
from ..geometry import aoi as aoi_module
from ..paths import DATA_INTERIM, raw_dir
from . import population as population_module
from . import store

SOURCE_ID = "src-G03-landsat-st"
BUNDLE = "landsat"
METHOD_VERSION = "1.0.0"
SIGN = "https://planetarycomputer.microsoft.com/api/sas/v1/sign?href="
SCALE, OFFSET = 0.00341802, 149.0
MIN_OBS = 3
MIN_VALID_SHARE = 0.8
RING_INNER_M, RING_OUTER_M = 2_000.0, 5_000.0
QA_MASK = (1 << 0) | (1 << 1) | (1 << 2) | (1 << 3) | (1 << 4) | (1 << 5)   # fill, dilated, cirrus, cloud, shadow, snow
QA_WATER = 1 << 7
STACK_DIR = DATA_INTERIM / SOURCE_ID


_TOKENS: dict[str, tuple[str, float]] = {}


def _sign(href: str) -> str:
    """Appends a collection SAS token, requested once per storage container and reused (the per-href signing
    endpoint answers 429 when called for every file)."""
    import time

    parts = urllib.parse.urlparse(href)
    account = parts.netloc.split(".")[0]
    container = parts.path.lstrip("/").split("/")[0]
    key = f"{account}/{container}"
    token, expiry = _TOKENS.get(key, ("", 0.0))
    if not token or time.time() > expiry:
        url = f"https://planetarycomputer.microsoft.com/api/sas/v1/token/{account}/{container}"
        for attempt in range(6):
            try:
                request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
                token = json.load(urllib.request.urlopen(request, timeout=60))["token"]
                break
            except urllib.error.HTTPError as error:
                if error.code != 429:
                    raise
                time.sleep(10 * (attempt + 1))
        _TOKENS[key] = (token, time.time() + 30 * 60)
    return f"{href}?{token}"


def plan_for(city_id: str) -> list[dict[str, Any]]:
    path = raw_dir(SOURCE_ID) / "scene_plan.json"
    plan = json.loads(path.read_text(encoding="utf-8"))
    return plan[city_id]["scenes"]


def _reference_grid(city_id: str, scene_crs: Any) -> tuple[Any, tuple[float, float, float, float], Any]:
    aoi = aoi_module.load(city_id)
    assert aoi is not None
    to_scene = Transformer.from_crs(aoi.analysis_crs, scene_crs, always_xy=True)
    outer = aoi.analysis_geometry.buffer(RING_OUTER_M)
    poly = shapely.transform(outer, lambda c: np.column_stack(to_scene.transform(c[:, 0], c[:, 1])))
    return aoi, poly.bounds, to_scene


def read_stack(city_id: str, progress: Callable[[str], None] | None = None) -> dict[str, Any]:
    """Reads every planned scene's window, groups them by UTM zone of the first scene, returns the per-pixel
    median LST (deg C) and the number of valid passes, on a 30 m grid in that CRS."""
    scenes = plan_for(city_id)
    STACK_DIR.mkdir(parents=True, exist_ok=True)
    cache = STACK_DIR / f"{city_id}.npz"
    if cache.exists():
        data = np.load(cache, allow_pickle=True)
        loaded = {k: data[k] for k in data.files}
        loaded["scenes"] = list(loaded["scenes"])
        loaded["crs"] = str(loaded["crs"])
        return loaded
    target_crs = None
    bounds = None
    stack: list[np.ndarray] = []
    water_votes = None
    transform = None
    used: list[dict[str, Any]] = []
    for scene in scenes:
        try:
            st_url, qa_url = _sign(scene["lwir"]), _sign(scene["qa"])
            with rasterio.open(st_url) as st, rasterio.open(qa_url) as qa:
                if target_crs is None:
                    target_crs = st.crs
                    aoi, bounds, _ = _reference_grid(city_id, st.crs)
                    left, bottom, right, top = bounds
                    left, top = math.floor(left / 30) * 30, math.ceil(top / 30) * 30
                    right, bottom = math.ceil(right / 30) * 30, math.floor(bottom / 30) * 30
                    bounds = (left, bottom, right, top)
                    width, height = int((right - left) / 30), int((top - bottom) / 30)
                    transform = rasterio.transform.from_origin(left, top, 30, 30)
                    water_votes = np.zeros((height, width), dtype="int16")
                if st.crs != target_crs:
                    # a scene in another UTM zone: warp its window to the target grid
                    from rasterio.vrt import WarpedVRT
                    opts = dict(crs=target_crs, transform=transform, width=water_votes.shape[1], height=water_votes.shape[0], resampling=rasterio.enums.Resampling.nearest)
                    with WarpedVRT(st, **opts) as vst, WarpedVRT(qa, **opts) as vqa:
                        dn = vst.read(1)
                        q = vqa.read(1)
                else:
                    win = from_bounds(*bounds, transform=st.transform).round_offsets().round_lengths()
                    dn = st.read(1, window=win, boundless=True, fill_value=0)
                    q = qa.read(1, window=win, boundless=True, fill_value=1)
                    dn = dn[: water_votes.shape[0], : water_votes.shape[1]]
                    q = q[: water_votes.shape[0], : water_votes.shape[1]]
            valid = (dn > 0) & ((q & QA_MASK) == 0)
            lst = np.where(valid, dn.astype("float32") * SCALE + OFFSET - 273.15, np.nan)
            stack.append(lst)
            water_votes += ((q & QA_WATER) > 0) & valid
            used.append({"id": scene["id"], "date": scene["date"], "path_row": scene["pr"], "cloud": scene["cc"],
                         "valid_share": round(float(valid.mean()), 3), "st_href": scene["lwir"], "qa_href": scene["qa"]})
            if progress:
                progress(f"{city_id} {scene['id']} valid {valid.mean():.0%}")
        except Exception as error:  # a scene that cannot be read is skipped and recorded
            used.append({"id": scene["id"], "date": scene["date"], "error": str(error)[:200]})
            if progress:
                progress(f"{city_id} {scene['id']} skipped: {str(error)[:80]}")
    cube = np.stack(stack)
    count = np.sum(~np.isnan(cube), axis=0).astype("int16")
    with np.errstate(all="ignore"):
        med = np.nanmedian(cube, axis=0).astype("float32")
    med[count < MIN_OBS] = np.nan
    water = water_votes > (count / 2)
    result = {"median": med, "count": count, "water": water, "transform": np.array(transform), "crs": str(target_crs),
              "scenes": np.array(used, dtype=object)}
    np.savez_compressed(cache, **result)
    return {**result, "scenes": used}


def compute(city_id: str, progress: Callable[[str], None] | None = None) -> dict[str, Any]:
    landcover = store.load(city_id, "landcover")
    if landcover is None:
        raise FileNotFoundError(f"no land-cover bundle for {city_id}")
    stack = read_stack(city_id, progress)
    med, count, water = stack["median"], stack["count"], stack["water"]
    transform = rasterio.Affine(*np.asarray(stack["transform"]).ravel()[:6])
    aoi = aoi_module.load(city_id)
    grid = landcover["grid"]
    size = grid["size_m"]
    to_local = Transformer.from_crs(stack["crs"], aoi.analysis_crs, always_xy=True)
    rows, cols = med.shape
    cc, rr = np.meshgrid(np.arange(cols), np.arange(rows))
    xs, ys = rasterio.transform.xy(transform, rr.ravel(), cc.ravel(), offset="center")
    lx, ly = to_local.transform(np.asarray(xs), np.asarray(ys))
    polygon = aoi.analysis_geometry
    shapely.prepare(polygon)
    inside = shapely.contains_xy(polygon, lx, ly)
    ring = shapely.difference(polygon.buffer(RING_OUTER_M), polygon.buffer(RING_INNER_M))
    shapely.prepare(ring)
    in_ring = shapely.contains_xy(ring, lx, ly)
    values = med.ravel()
    is_water = water.ravel()
    land_valid = ~np.isnan(values) & ~is_water
    reference = float(np.nanmedian(values[in_ring & land_valid])) if np.any(in_ring & land_valid) else None
    city_land = values[inside & land_valid]
    threshold = float(np.percentile(city_land, 90)) if city_land.size else None

    cells = set(landcover["series"]["G01"])
    sums: dict[str, float] = {}
    nvalid: dict[str, int] = {}
    nland: dict[str, int] = {}
    ix = np.floor(lx / size).astype(int)
    iy = np.floor(ly / size).astype(int)
    for k in np.nonzero(inside & ~is_water)[0]:
        cell = f"g{size}-{ix[k]}-{iy[k]}"
        if cell not in cells:
            continue
        nland[cell] = nland.get(cell, 0) + 1
        if not math.isnan(values[k]):
            sums[cell] = sums.get(cell, 0.0) + float(values[k])
            nvalid[cell] = nvalid.get(cell, 0) + 1

    series: dict[str, dict[str, dict[str, float]]] = {"C01": {}, "C02": {}}
    gaps: dict[str, dict[str, str]] = {"C01": {}, "C02": {}}
    for cell in cells:
        n_land = nland.get(cell, 0)
        n_ok = nvalid.get(cell, 0)
        if n_land == 0 or n_ok / n_land < MIN_VALID_SHARE:
            gaps["C01"][cell] = gaps["C02"][cell] = "insufficient_coverage"
            continue
        mean = sums[cell] / n_ok
        series["C01"][cell] = {"v": round(mean, 2), "c": round(n_ok / n_land, 3), "n": n_ok, "d": n_land, "p": 0}
        if reference is not None:
            series["C02"][cell] = {"v": round(mean - reference, 2), "c": round(n_ok / n_land, 3), "n": n_ok, "d": n_land, "p": 0}
        else:
            gaps["C02"][cell] = "insufficient_coverage"
    for cell, reason in landcover["gaps"]["G01"].items():
        for k in series:
            gaps[k].setdefault(cell, reason)

    pop = population_module.load(city_id)
    exposed = total_pop = 0.0
    if pop and threshold is not None:
        for cell, people in pop["cells"].items():
            entry = series["C01"].get(cell)
            if entry is None:
                continue
            total_pop += people
            if entry["v"] > threshold:
                exposed += people

    scenes = list(stack["scenes"])
    dates = sorted(s["date"] for s in scenes if "error" not in s)
    period = f"{dates[0][:7]}/{dates[-1][:7]}" if dates else None
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")

    def record(indicator_id: str, value: float, unit: str, n: int, flags: list[str], coverage: float | None = None) -> dict[str, Any]:
        return {"city_id": city_id, "area_id": "city", "indicator_id": indicator_id, "subseries": None, "period": period,
                "value": value, "unit": unit, "evidence_type": "proxy", "source_ids": [SOURCE_ID], "source_period": period,
                "native_support": "raster", "native_resolution_m": 30.0, "aggregation_method": "median_of_valid_passes_then_land_pixels",
                "coverage_fraction": coverage, "sample_n": n, "numerator": None, "denominator": None, "missing_reason": None,
                "method_version": METHOD_VERSION, "computed_at": now, "release_id": "draft", "qa_flags": flags}

    land_in = int(np.sum(inside & ~is_water))
    coverage = round(float(city_land.size) / land_in, 3) if land_in else None
    records = []
    if city_land.size:
        records.append(record("C01", float(np.median(city_land)), "°C", int(city_land.size),
                              ["lst_is_not_air_temperature", "min_3_valid_passes_per_pixel", "water_pixels_left_out"], coverage))
        if reference is not None:
            records.append(record("C02", float(np.median(city_land)) - reference, "°C", int(city_land.size),
                                  ["reference_land_pixels_2_to_5_km_outside_the_perimeter"], coverage))
        if total_pop > 0:
            records.append(record("C04", 100.0 * exposed / total_pop, "% population", len(pop["cells"]),
                                  [f"threshold_p90_of_city_land_lst_{threshold:.2f}_C", "population_ghs_pop_2020"], coverage))
    return {
        "city_id": city_id,
        "merge_into": "landcover",
        "indicator_ids": ["C01", "C02"],
        "city_records": records,
        "series": series,
        "gaps": gaps,
        "qa": {"scenes": scenes, "reference_lst_c": reference, "threshold_p90_c": threshold,
               "land_pixels_in_perimeter": land_in, "land_pixels_with_3_passes": int(city_land.size)},
        "lineage": [{"source_id": SOURCE_ID, "evidence_type": "proxy", "resource_url": "https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2"}],
    }


def build_all(progress: Callable[[str], None] | None = None, cities: list[str] | None = None) -> list[str]:
    done = []
    for city_id in cities or config.city_ids():
        store.save(city_id, BUNDLE, compute(city_id, progress))
        done.append(city_id)
    return done
