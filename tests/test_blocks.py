"""Blocks: values with the grid's definition, states, tiles. No network, no real data folders."""

from __future__ import annotations

import io

import numpy as np
import shapely

from moreless import blocks
from moreless.adapters import worldcover


class _Spec:
    min_x, max_y, pixel_m = 0.0, 100.0, 10.0


class _Raster:
    def __init__(self, classes):
        self.classes = classes
        self.spec = _Spec()


def test_block_values_follow_the_grid_definition(monkeypatch):
    # 10 x 10 pixels of 10 m. Left block: 30 pixels, 12 vegetation (two patches), 3 water. Right block: all water.
    classes = np.full((10, 10), 50, dtype=np.uint8)            # built-up
    classes[0:2, 0:3] = 10                                        # trees, patch 1 (6 px)
    classes[5:8, 0:2] = 30                                        # grass, patch 2 (6 px)
    classes[9, 0:3] = worldcover.WATER_CLASS
    classes[:, 6:] = worldcover.WATER_CLASS
    monkeypatch.setattr(blocks.landcover, "load_raster", lambda city: _Raster(classes))
    monkeypatch.setattr(blocks.block_rasters, "extra_values", lambda *a, **k: {})   # the native rasters have their own test
    left = shapely.box(0, 0, 30, 100)          # columns 0-2: 30 pixels
    right = shapely.box(60, 0, 100, 100)       # columns 6-9: water only
    tiny = shapely.box(40, 90, 50, 100)        # one pixel: too small to read
    out = blocks.block_values("x", {"L": left, "R": right, "T": tiny})
    # G01 = vegetation / land pixels = 12 / (30 - 3); G02 = trees / land = 6 / 27
    assert abs(out["L"]["values"]["G01"] - round(100 * 12 / 27, 2)) < 1e-9
    assert abs(out["L"]["values"]["G02"] - round(100 * 6 / 27, 2)) < 1e-9
    # G06 = patches per land km2: 2 / (27 * 100 m2)
    assert abs(out["L"]["values"]["G06"] - round(2 / (27 * 100 / 1e6), 2)) < 1e-6
    assert out["R"]["na"] == list(blocks.BLOCK_INDICATORS) and not out["R"]["values"]
    assert out["T"]["missing"] == {k: "insufficient_coverage" for k in blocks.BLOCK_INDICATORS}
    assert "G01" not in out["T"]["values"]                     # missing is never 0


def test_mercator_origin_and_scale():
    x, y = blocks._merc(np.array([0.0, 180.0]), np.array([0.0, 0.0]))
    assert abs(x[0]) < 1e-6 and abs(y[0]) < 1e-6 and abs(x[1] - 20037508.34) < 1


def test_tiles_round_trip(tmp_path, monkeypatch):
    import mapbox_vector_tile
    from pmtiles.reader import MmapSource, Reader
    import gzip

    class _Aoi:
        analysis_crs = "EPSG:3857"
        bbox_wgs84 = (4.0, 51.0, 4.02, 51.02)

    monkeypatch.setattr(blocks.aoi_module, "load", lambda city: _Aoi())
    monkeypatch.setattr(blocks, "tiles_path", lambda city: tmp_path / f"{city}.pmtiles")
    x0, y0 = blocks._merc(np.array([4.005]), np.array([51.005]))
    geom = shapely.box(x0[0], y0[0], x0[0] + 300, y0[0] + 300)
    info = blocks.write_pmtiles("x", {"b-1-1": geom}, {"b-1-1": {"values": {"G01": 42.5}, "na": [], "missing": {}}})
    assert info["tiles"] >= blocks.MAX_ZOOM - blocks.MIN_ZOOM + 1
    with open(tmp_path / "x.pmtiles", "rb") as f:
        reader = Reader(MmapSource(f))
        header = reader.header()
        assert header["max_zoom"] == blocks.MAX_ZOOM
        n = 2 ** 15
        import math
        tx = int((4.006 + 180) / 360 * n)
        ty = int((1 - math.asinh(math.tan(math.radians(51.006))) / math.pi) / 2 * n)
        data = gzip.decompress(reader.get(15, tx, ty))
    feature = mapbox_vector_tile.decode(data)["blocks"]["features"][0]
    assert feature["properties"] == {"id": "b-1-1", "G01": 42.5}


def test_native_raster_values_follow_the_250_m_definitions(monkeypatch):
    from moreless import block_rasters

    classes = np.full((10, 10), 50, dtype=np.uint8)
    classes[:, 5:] = worldcover.WATER_CLASS                     # right half is water: no land there
    raster = _Raster(classes)
    labels = np.zeros((10, 10), dtype=np.int32)
    labels[:, :5] = 1                                           # block 1 = the 50 land pixels (5000 m2)
    labels[:, 5:] = 2                                           # block 2 = water only
    n = 3
    land_px = np.array([0, 50, 0])
    aoi_px = np.array([0, 50, 50])
    s = np.full((10, 10), np.nan, dtype=np.float32); s[:, :5] = 1000.0     # m2 built per 100 m pixel
    v = np.full((10, 10), np.nan, dtype=np.float32); v[:, :5] = 5000.0     # m3 per 100 m pixel
    pop = np.full((10, 10), np.nan, dtype=np.float32); pop[:, :5] = 50.0   # people per 100 m pixel
    grids = {"S": s, "V": v, "POP": pop}
    monkeypatch.setattr(block_rasters, "ghs_grid", lambda city, r, kind: grids[kind])
    lst = np.full((10, 10), np.nan, dtype=np.float32); lst[:, :5] = 30.0; lst[:, 4] = np.nan   # 10% of the land unreadable
    monkeypatch.setattr(block_rasters, "lst_grid", lambda city, r: (lst, 25.0))
    monkeypatch.setattr(block_rasters, "dem_grid", lambda city, r: None)
    out = block_rasters.extra_values("x", raster, labels, n, land_px, aoi_px)
    # 50 pixels of 100 m2 = 5000 m2 of land. Each 10 m pixel carries 1/100 of its 100 m pixel.
    assert abs(out["M04"]["value"][1] - (5000 / 100 * 50) / 5000) < 1e-9          # sum(V) / land = 2500 / 5000 = 0.5
    assert abs(out["M03"]["value"][1] - 5.0) < 1e-9                                # sum(V) / sum(S)
    assert abs(out["G07P"]["value"][1] - 100.0 * (1000 / 100 * 50) / 5000) < 1e-9  # 10 %
    assert abs(out["M02S"]["value"][1] - 0.5 / 3) < 1e-9
    assert abs(out["POP"]["value"][1] - (50 / 100 * 50) / 5000 * 1e6) < 1e-6        # people per km2 of land
    assert abs(out["C01"]["value"][1] - 30.0) < 1e-9 and abs((out["C01"]["value"][1] - 25.0) - 5.0) < 1e-9
    assert out["C02"]["state"][1] == 0
    # the all-water block is not applicable, never 0, never missing
    assert all(out[k]["state"][2] == 2 for k in out)
    assert "ELEV" not in out                                                       # no DEM: no value, no layer


def test_a_block_with_too_little_readable_land_is_missing(monkeypatch):
    from moreless import block_rasters

    classes = np.full((10, 10), 50, dtype=np.uint8)
    labels = np.ones((10, 10), dtype=np.int32)
    land_px = np.array([0, 100])
    lst = np.full((10, 10), np.nan, dtype=np.float32); lst[:5] = 30.0                # only 50% readable
    monkeypatch.setattr(block_rasters, "ghs_grid", lambda *a: None)
    monkeypatch.setattr(block_rasters, "lst_grid", lambda city, r: (lst, 25.0))
    monkeypatch.setattr(block_rasters, "dem_grid", lambda city, r: None)
    out = block_rasters.extra_values("x", _Raster(classes), labels, 2, land_px, np.array([0, 100]))
    assert out["C01"]["state"][1] == 1                                              # Missing: insufficient coverage


def test_low_zoom_threshold_grows_and_streets_close():
    import math

    lat = math.radians(52)
    areas = [blocks.min_area_m2(z, lat) for z in range(blocks.MIN_ZOOM, 16)]
    assert areas == sorted(areas, reverse=True)                 # the threshold grows as the zoom decreases
    assert areas[-1] == blocks.MIN_BLOCK_M2 and 4000 < blocks.min_area_m2(10, lat) < 5000
    assert blocks.closing_m(13) == 0 and blocks.closing_m(9) > blocks.closing_m(11) > blocks.closing_m(12) > 0


def test_low_zoom_fuses_small_blocks_instead_of_dropping_them():
    import math

    lat = math.radians(52)
    # a dense patch: 12 small blocks of 2,000 m2 (all under the zoom 10 threshold) and one big block far away
    small = [shapely.box(i * 60.0, j * 40.0, i * 60.0 + 50, j * 40.0 + 40) for i in range(4) for j in range(3)]
    big = shapely.box(5000, 0, 5000 + 400, 400)
    geoms = np.array(small + [big], dtype=object)
    areas = shapely.area(geoms)
    props = [{"id": f"s{k}", "G01": float(10 * (k % 3)), "na": "G06"} for k in range(12)] + [{"id": "big", "G01": 80.0}]
    assert blocks.min_area_m2(10, lat) > areas[0]                  # the small blocks are under the threshold at zoom 10
    z_geoms, z_props = blocks.generalize(10, geoms, props, areas, lat, unit=5.0)
    ids = [p["id"] for p in z_props]
    assert "big" in ids and next(p for p in z_props if p["id"] == "big")["G01"] == 80.0   # a block that stays is untouched
    fused = [p for p in z_props if p["id"] != "big"]
    assert fused and len(fused) < 12                               # covered, not dropped; fewer shapes
    covered = sum(shapely.area(g) for g, p in zip(z_geoms, z_props) if p["id"] != "big")
    assert covered >= 0.95 * float(sum(areas[:12]))                # no hole: the area of the small blocks is still drawn
    # the fused value is the area-weighted mean of its members, equal areas here: the mean of 0, 10, 20
    assert all(0.0 <= p["G01"] <= 20.0 for p in fused)
    assert all(p.get("na") == "G06" for p in fused)                # not applicable only where every member is
    # from zoom 11 up nothing is fused
    z_geoms, z_props = blocks.generalize(11, geoms, props, areas, lat, unit=2.0)
    assert [p["id"] for p in z_props] == [p["id"] for p in props]
