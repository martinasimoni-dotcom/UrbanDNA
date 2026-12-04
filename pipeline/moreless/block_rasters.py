"""Native rasters (GHS 100 m, Landsat 30 m, Copernicus DEM 30 m) read onto the 10 m grid of the blocks.

Each native pixel is repeated, never interpolated (nearest neighbour), onto the 10 m pixels of the city's analysis
grid (the WorldCover grid of `landcover.load_raster`). A block's value is then the mean or sum over its 10 m pixels:
the area-weighted combination of the native pixels it overlaps, with 10 m accuracy. A block smaller than a native
pixel takes that pixel's value: that is the data's resolution, and the card says so (`native_resolution_m`).

Definitions follow the 250 m indicators exactly:
  POP   people per km2 of land      = sum(GHS-POP, people per pixel / 100 m px) / land area
  M04   m3/m2                       = sum(V) / land area
  M03   m                           = sum(V) / sum(S), not applicable without built surface
  M02S  m2/m2 (height/3 m scenario) = sum(V) / 3 / land area
  G07P  %                           = 100 x sum(S) / land area, capped at 100
  C01   deg C                       = mean LST of the land pixels with a valid median (>= 3 valid passes)
  C02   deg C                       = C01 - median LST of the peri-urban ring (the landsat module's reference)
  ELEV  m                           = mean Copernicus DEM GLO-30 height of the land pixels (a surface model)
A block needs at least MIN_VALID_SHARE of its land pixels valid (the grid's 80% rule), otherwise it is Missing
(`insufficient_coverage`), never 0. Land = WorldCover pixels that are not water.
"""

from __future__ import annotations

import zipfile
from typing import Any

import numpy as np
import rasterio
import shapely
from pyproj import Transformer
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.warp import reproject

from .adapters import copdem, ghsbuilt, ghspop, worldcover
from .indicators import landcover, landsat

GHS_PIXEL_M2 = 10_000.0
PIXELS_PER_GHS = 100.0          # 10 m pixels in a 100 m pixel
MIN_VALID_SHARE = landcover.MIN_COVERAGE_FRACTION
EXTRA_INDICATORS = ("M03", "M04", "M02S", "G07P", "POP", "C01", "C02", "ELEV")
NATIVE_RESOLUTION_M = {"M03": 100, "M04": 100, "M02S": 100, "G07P": 100, "POP": 100, "C01": 30, "C02": 30, "ELEV": 30}
FLOOR_HEIGHT_M = 3.0


def _dst(raster: Any) -> tuple[Any, tuple[int, int]]:
    spec = raster.spec
    return from_origin(spec.min_x, spec.max_y, spec.pixel_m, spec.pixel_m), raster.classes.shape


def _blank(shape: tuple[int, int]) -> np.ndarray:
    return np.full(shape, np.nan, dtype=np.float32)


def _warp_into(out: np.ndarray, source: Any, src_transform: Any, src_crs: Any, dst_transform: Any, dst_crs: str,
               nodata: float | None) -> None:
    reproject(source=source, destination=out, src_transform=src_transform, src_crs=src_crs, dst_transform=dst_transform,
              dst_crs=dst_crs, resampling=Resampling.nearest, src_nodata=nodata, dst_nodata=np.nan, init_dest_nodata=False)


def ghs_grid(city_id: str, raster: Any, kind: str) -> np.ndarray | None:
    """GHS-BUILT S or V (kind 'S'/'V', per 100 m pixel) or GHS-POP ('POP'), on the 10 m grid; NaN where no data."""
    from .geometry import aoi as aoi_module

    aoi = aoi_module.load(city_id)
    transform, shape = _dst(raster)
    out = _blank(shape)
    found = False
    for tile in ghspop.tiles_for_bbox(list(aoi.bbox_wgs84)):
        if kind == "POP":
            path = ghspop.cached_tile(*tile)
            if path is None:
                continue
            with zipfile.ZipFile(path) as archive:
                tif = next(n for n in archive.namelist() if n.lower().endswith(".tif"))
            uri = f"zip://{path}!{tif}"
        else:
            path = ghsbuilt.cached_tile(kind, *tile)
            if path is None:
                continue
            uri = ghsbuilt.open_tif(path)
        with rasterio.open(uri) as src:
            tmp = _blank(shape)
            _warp_into(tmp, rasterio.band(src, 1), src.transform, src.crs, transform, aoi.analysis_crs, src.nodata)
            tmp[tmp < 0] = np.nan                                    # nodata is never a zero
            np.copyto(out, tmp, where=np.isnan(out))
            found = True
    return out if found else None


def dem_grid(city_id: str, raster: Any) -> np.ndarray | None:
    from .geometry import aoi as aoi_module

    aoi = aoi_module.load(city_id)
    transform, shape = _dst(raster)
    out = _blank(shape)
    found = False
    for name in copdem.tiles_for_city(city_id):
        path = copdem.cached(name)
        if path is None:
            continue
        with rasterio.open(path) as src:
            _warp_into(out, rasterio.band(src, 1), src.transform, src.crs, transform, aoi.analysis_crs, src.nodata)
            found = True
    return out if found else None


def lst_grid(city_id: str, raster: Any) -> tuple[np.ndarray, float | None] | None:
    """Landsat median LST (deg C) on the 10 m grid, water excluded, and the peri-urban reference of C02."""
    from .geometry import aoi as aoi_module

    if not (landsat.STACK_DIR / f"{city_id}.npz").exists():
        return None
    stack = landsat.read_stack(city_id)
    med = np.where(stack["water"], np.nan, stack["median"]).astype(np.float32)
    aoi = aoi_module.load(city_id)
    transform, shape = _dst(raster)
    out = _blank(shape)
    src_transform = rasterio.Affine(*np.asarray(stack["transform"]).ravel()[:6])
    _warp_into(out, med, src_transform, stack["crs"], transform, aoi.analysis_crs, np.nan)
    # reference: median of the valid land pixels of the ring around the perimeter, as in landsat.compute
    to_local = Transformer.from_crs(stack["crs"], aoi.analysis_crs, always_xy=True)
    rows, cols = med.shape
    cc, rr = np.meshgrid(np.arange(cols), np.arange(rows))
    xs, ys = rasterio.transform.xy(src_transform, rr.ravel(), cc.ravel(), offset="center")
    lx, ly = to_local.transform(np.asarray(xs), np.asarray(ys))
    polygon = aoi.analysis_geometry
    ring = shapely.difference(polygon.buffer(landsat.RING_OUTER_M), polygon.buffer(landsat.RING_INNER_M))
    shapely.prepare(ring)
    ok = shapely.contains_xy(ring, lx, ly) & ~np.isnan(med.ravel())
    reference = float(np.median(med.ravel()[ok])) if ok.any() else None
    return out, reference


def _sum_and_count(labels: np.ndarray, n: int, values: np.ndarray, mask: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    valid = mask & np.isfinite(values)
    idx = labels[valid]
    return (np.bincount(idx, weights=values[valid].astype(np.float64), minlength=n),
            np.bincount(idx, minlength=n).astype(np.int64))


def extra_values(city_id: str, raster: Any, labels: np.ndarray, n: int, land_px: np.ndarray, aoi_px: np.ndarray) -> dict[str, dict[str, Any]]:
    """{indicator: {"value": array[n], "state": array[n] of 0 valued / 1 missing / 2 not applicable}} for the rasters
    that exist for this city. Index 0 of every array is the background and is ignored."""
    classes = raster.classes
    land_mask = (classes != worldcover.NODATA) & (classes != worldcover.WATER_CLASS) & (labels > 0)
    flat = labels.ravel()
    lmask = land_mask.ravel()
    land_area = land_px.astype(np.float64) * 100.0           # m2 of land per block (10 m pixels)
    out: dict[str, dict[str, Any]] = {}

    def finish(name: str, value: np.ndarray, valid_n: np.ndarray, applicable: np.ndarray | None = None) -> None:
        share = np.divide(valid_n, np.maximum(land_px, 1))
        state = np.zeros(n, dtype=np.int8)
        state[(land_px == 0)] = 2                             # no land: not applicable
        state[(land_px > 0) & (share < MIN_VALID_SHARE)] = 1  # too little readable data: missing, not zero
        if applicable is not None:
            state[(state == 0) & ~applicable] = 2
        out[name] = {"value": value, "state": state}

    s = ghs_grid(city_id, raster, "S")
    v = ghs_grid(city_id, raster, "V")
    if s is not None and v is not None:
        s_sum, s_n = _sum_and_count(flat, n, s.ravel() / PIXELS_PER_GHS, lmask)
        v_sum, v_n = _sum_and_count(flat, n, v.ravel() / PIXELS_PER_GHS, lmask)
        with np.errstate(divide="ignore", invalid="ignore"):
            finish("M04", v_sum / land_area, v_n)
            finish("M02S", v_sum / FLOOR_HEIGHT_M / land_area, v_n)
            finish("G07P", np.minimum(100.0, 100.0 * s_sum / land_area), s_n)
            finish("M03", v_sum / s_sum, np.minimum(s_n, v_n), applicable=s_sum > 0)   # no built surface, no height
        del s, v
    pop = ghs_grid(city_id, raster, "POP")
    if pop is not None:
        p_sum, p_n = _sum_and_count(flat, n, pop.ravel() / PIXELS_PER_GHS, lmask)
        with np.errstate(divide="ignore", invalid="ignore"):
            finish("POP", p_sum / land_area * 1e6, p_n)      # people per km2 of land
        del pop
    lst = lst_grid(city_id, raster)
    if lst is not None:
        grid, reference = lst
        l_sum, l_n = _sum_and_count(flat, n, grid.ravel(), lmask)
        with np.errstate(divide="ignore", invalid="ignore"):
            mean = l_sum / np.maximum(l_n, 1)
        finish("C01", mean, l_n)
        if reference is not None:
            finish("C02", mean - reference, l_n)
        del grid
    dem = dem_grid(city_id, raster)
    if dem is not None:
        e_sum, e_n = _sum_and_count(flat, n, dem.ravel(), lmask)
        with np.errstate(divide="ignore", invalid="ignore"):
            finish("ELEV", e_sum / np.maximum(e_n, 1), e_n)
        del dem
    return out


def cell_elevation(city_id: str, raster: Any, size_m: int, cells: set[str]) -> dict[str, float]:
    """Mean DEM height per 250 m cell (same rule: land pixels, >= 80% valid), for the ELEV support layer."""
    dem = dem_grid(city_id, raster)
    if dem is None:
        return {}
    spec = raster.spec
    rows, cols = dem.shape
    xs = spec.min_x + (np.arange(cols) + 0.5) * spec.pixel_m
    ys = spec.max_y - (np.arange(rows) + 0.5) * spec.pixel_m
    ix = np.floor(xs / size_m).astype(np.int64)
    iy = np.floor(ys / size_m).astype(np.int64)
    ix0, iy0 = ix.min(), iy.min()
    cell_index = (iy[:, None] - iy0) * (ix.max() - ix0 + 1) + (ix[None, :] - ix0)
    classes = raster.classes
    land = (classes != worldcover.NODATA) & (classes != worldcover.WATER_CLASS) & raster.inside_aoi
    total = int((iy.max() - iy0 + 1) * (ix.max() - ix0 + 1))
    valid = land & np.isfinite(dem)
    sums = np.bincount(cell_index[valid], weights=dem[valid].astype(np.float64), minlength=total)
    n_ok = np.bincount(cell_index[valid], minlength=total)
    n_land = np.bincount(cell_index[land], minlength=total)
    out: dict[str, float] = {}
    width = ix.max() - ix0 + 1
    for k in np.nonzero(n_land)[0]:
        if n_ok[k] / n_land[k] < MIN_VALID_SHARE:
            continue
        cell = f"g{size_m}-{ix0 + k % width}-{iy0 + k // width}"
        if cell in cells:
            out[cell] = round(float(sums[k] / n_ok[k]), 1)
    return out
