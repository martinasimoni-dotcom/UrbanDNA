"""The rule for cells without land, in both modes, and the counts that report it.

The raster here is synthetic and tiny (3 x 2 cells of 5 x 5 pixels), laid out so that each cell
tests one branch of the rule and the expected result is known by hand. `compute` is run on it
end to end, so the test checks what is actually published, not only the helpers.
"""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "pipeline"))

from moreless import config  # noqa: E402
from moreless.export import release  # noqa: E402
from moreless.export.rules import CELL_RULES  # noqa: E402
from moreless.geometry import aoi as aoi_module  # noqa: E402
from moreless.geometry import grid  # noqa: E402
from moreless.indicators import landcover  # noqa: E402

WATER, TREES, BUILT, NODATA = 80, 10, 50, 0


def stats(**overrides: int) -> landcover.CellStats:
    base = dict(aoi_pixels=100, valid_pixels=100, water_pixels=0, land_pixels=100,
                vegetation_pixels=0, tree_pixels=0, built_up_pixels=0)
    base.update(overrides)
    return landcover.CellStats(**base)


ALL_WATER = dict(water_pixels=100, land_pixels=0)


class TestClassificationExclude:
    def test_an_all_water_cell_is_excluded_as_not_applicable(self) -> None:
        assert landcover.classify_cell(stats(**ALL_WATER), "exclude") == ("excluded", "not_applicable")

    def test_a_tiny_all_water_sliver_is_excluded_not_a_gap(self) -> None:
        # The edge of a sea perimeter is full of these; calling them gaps would inflate the gap count.
        sliver = stats(aoi_pixels=3, valid_pixels=3, water_pixels=3, land_pixels=0)
        assert landcover.classify_cell(sliver, "exclude") == ("excluded", "not_applicable")

    def test_one_land_pixel_is_enough_to_stay_published(self) -> None:
        one_land = stats(aoi_pixels=625, valid_pixels=625, water_pixels=624, land_pixels=1)
        assert landcover.classify_cell(one_land, "exclude") == ("published", None)

    def test_no_land_only_counts_when_the_pixels_were_classified(self) -> None:
        unclassified = stats(aoi_pixels=100, valid_pixels=50, water_pixels=50, land_pixels=0)
        assert landcover.classify_cell(unclassified, "exclude") == ("gap", "insufficient_coverage")

    def test_a_sliver_of_land_is_a_gap(self) -> None:
        sliver = stats(aoi_pixels=10, valid_pixels=10, land_pixels=10)
        assert landcover.classify_cell(sliver, "exclude") == ("gap", "insufficient_coverage")


class TestClassificationKeep:
    def test_an_all_water_cell_stays_as_water_only_with_a_reason_that_is_not_a_gap(self) -> None:
        assert landcover.classify_cell(stats(**ALL_WATER), "keep") == ("water_only", "not_applicable")

    def test_an_all_water_sliver_is_a_gap_like_any_other_sliver(self) -> None:
        sliver = stats(aoi_pixels=3, valid_pixels=3, water_pixels=3, land_pixels=0)
        assert landcover.classify_cell(sliver, "keep") == ("gap", "insufficient_coverage")

    def test_a_cell_with_land_is_published(self) -> None:
        assert landcover.classify_cell(stats(), "keep") == ("published", None)

    def test_missing_classification_is_a_gap_in_both_modes(self) -> None:
        unclassified = stats(aoi_pixels=100, valid_pixels=0, land_pixels=0)
        for mode in ("keep", "exclude"):
            assert landcover.classify_cell(unclassified, mode) == ("gap", "insufficient_coverage")

    def test_a_cell_without_any_perimeter_pixel_is_a_gap(self) -> None:
        empty = stats(aoi_pixels=0, valid_pixels=0, land_pixels=0)
        for mode in ("keep", "exclude"):
            assert landcover.classify_cell(empty, mode) == ("gap", "insufficient_coverage")

    def test_the_default_wrapper_means_has_land_and_a_value(self) -> None:
        assert landcover._publishable(stats()) == (True, None)
        assert landcover._publishable(stats(**ALL_WATER))[0] is False


@pytest.fixture
def block(monkeypatch: pytest.MonkeyPatch) -> landcover.RasterBlock:
    monkeypatch.setattr(landcover, "MIN_AOI_PIXELS", 5)  # a full test cell has only 25 pixels
    spec = grid.spec_for_bounds((0.0, 0.0, 150.0, 100.0), 50, 10)  # 3 x 2 cells, 5 x 5 px each
    assert (spec.cols, spec.rows, spec.pixels_per_cell) == (3, 2, 5)
    classes = np.zeros((10, 15), dtype=np.uint8)
    inside = np.ones((10, 15), dtype=bool)
    # Block row 0 is the north row; columns 0..2 left to right.
    classes[0:5, 0:5] = WATER                          # A (0,0) all water
    classes[0:5, 5:10] = WATER; classes[2, 7] = BUILT  # B (0,1) water + 1 land pixel
    #                                                  # C (0,2) all NoData
    classes[5:10, 0:5] = TREES                         # D (1,0) all trees
    classes[5:10, 5:10] = WATER; inside[5:10, 5:10] = False; inside[5, 5:8] = True   # E (1,1) 3 px of sea
    classes[5:10, 10:15] = TREES; inside[5:10, 10:15] = False; inside[5, 10:14] = True  # F (1,2) 4 px land
    return landcover.RasterBlock(classes=classes, inside_aoi=inside, spec=spec, tiles=[])


def cid(block, col, grid_row) -> str:
    return block.spec.cell_id(col, grid_row)


class TestCellTable:
    def test_exclude_leaves_out_the_no_land_cells(self, block) -> None:
        cells, mask, excluded = landcover.cell_table(block, "exclude")
        assert excluded == 2  # A and E
        ids = {c["cell_id"] for c in cells}
        assert cid(block, 0, 1) not in ids and cid(block, 1, 0) not in ids
        assert len(cells) == 4
        assert mask[0:5, 0:5].all() and mask[5:10, 5:10].all() and int(mask.sum()) == 2 * 25

    def test_keep_leaves_out_nothing(self, block) -> None:
        cells, mask, excluded = landcover.cell_table(block, "keep")
        assert excluded == 0 and not mask.any()
        assert len(cells) == 6

    def test_an_unknown_mode_is_refused(self, block) -> None:
        with pytest.raises(ValueError):
            landcover.cell_table(block, "drop")

    def test_a_cell_with_a_little_land_is_measured_on_its_own_land(self, block) -> None:
        cells, _, _ = landcover.cell_table(block, "keep")
        cell = next(c for c in cells if c["cell_id"] == cid(block, 1, 1))
        assert cell["stats"].land_pixels == 1
        values = landcover.indicator_values(cell["stats"], cell["patches"])
        # G01 denominator is the cell's land: 1 pixel of 100 m2. G03 keeps the valid area: 25 pixels.
        assert values["G01"]["denominator"] == pytest.approx(100.0)
        assert values["G03"]["denominator"] == pytest.approx(2500.0)
        assert values["G01"]["value"] == pytest.approx(0.0)    # the one land pixel is built-up
        assert values["G03"]["value"] == pytest.approx(96.0)   # 24 of 25 pixels are water

    def test_city_totals_leave_out_the_excluded_cells(self, block) -> None:
        _, mask, _ = landcover.cell_table(block, "exclude")
        analysed = landcover.city_stats(block, block.inside_aoi & ~mask)
        whole = landcover.city_stats(block)
        assert whole.water_pixels - analysed.water_pixels == 28   # 25 + 3 water pixels removed
        assert whole.land_pixels == analysed.land_pixels          # no land is ever excluded
        assert (
            landcover.indicator_values(analysed, 0)["G03"]["value"]
            < landcover.indicator_values(whole, 0)["G03"]["value"]
        )


def fake_aoi() -> SimpleNamespace:
    return SimpleNamespace(
        analysis_crs="EPSG:28992", analysis_area_m2=7_500.0, official_areas_ha={}, lineage=[]
    )


@pytest.fixture
def run_compute(block, monkeypatch: pytest.MonkeyPatch):
    """`compute` on the synthetic block, for a given mode."""
    monkeypatch.setattr(landcover.aoi_module, "load", lambda city_id: fake_aoi())
    monkeypatch.setattr(landcover, "load_raster", lambda city_id, size_m=250: block)
    monkeypatch.setattr(landcover, "_unclassified_extent", lambda *a, **k: (0.0, None))

    def run(mode: str) -> dict:
        monkeypatch.setattr(landcover, "cells_without_land_mode", lambda city_id: mode)
        return landcover.compute("rotterdam")

    return run


class TestComputeKeep:
    def test_counts_and_buckets(self, run_compute, block) -> None:
        out = run_compute("keep")
        qa = out["qa"]
        assert qa["cells_without_land_mode"] == "keep"
        assert (qa["cells_published"], qa["cells_water_only"], qa["cells_excluded_no_land"], qa["cells_gap"]) == (2, 1, 0, 3)
        assert qa["cells_with_aoi"] == 6
        assert len(out["grid"]["cells"]) == 6

    def test_a_water_only_cell_is_water_cover_100_and_not_applicable_for_land_indicators(
        self, run_compute, block
    ) -> None:
        out = run_compute("keep")
        water = cid(block, 0, 1)
        assert out["series"]["G03"][water]["v"] == pytest.approx(100.0)
        for indicator in ("G01", "G02", "G06"):
            assert water not in out["series"][indicator]
            assert out["gaps"][indicator][water] == "not_applicable"   # not "insufficient_coverage"

    def test_real_gaps_keep_their_own_reason(self, run_compute, block) -> None:
        out = run_compute("keep")
        nodata_cell = cid(block, 2, 1)
        for indicator in ("G01", "G02", "G03", "G06"):
            assert out["gaps"][indicator][nodata_cell] == "insufficient_coverage"

    def test_city_totals_count_the_whole_perimeter(self, run_compute) -> None:
        out = run_compute("keep")
        g03 = next(r for r in out["city_records"] if r["indicator_id"] == "G03")["value"]
        assert g03 == pytest.approx(out["qa"]["city_g03_without_exclusion_percent"])
        assert "cells_without_land_excluded_from_totals" not in out["city_records"][0]["qa_flags"]


class TestComputeExclude:
    def test_counts_and_buckets(self, run_compute) -> None:
        out = run_compute("exclude")
        qa = out["qa"]
        assert qa["cells_without_land_mode"] == "exclude"
        assert (qa["cells_published"], qa["cells_water_only"], qa["cells_excluded_no_land"], qa["cells_gap"]) == (2, 0, 2, 2)
        assert qa["cells_with_aoi"] == 6
        assert len(out["grid"]["cells"]) == 4   # excluded cells are not listed

    def test_excluded_cells_appear_nowhere(self, run_compute, block) -> None:
        out = run_compute("exclude")
        for indicator in ("G01", "G02", "G03", "G06"):
            assert cid(block, 0, 1) not in out["series"][indicator]
            assert cid(block, 0, 1) not in out["gaps"][indicator]

    def test_city_water_cover_drops_because_the_sea_leaves_the_totals(self, run_compute) -> None:
        out = run_compute("exclude")
        g03 = next(r for r in out["city_records"] if r["indicator_id"] == "G03")["value"]
        assert g03 < out["qa"]["city_g03_without_exclusion_percent"]
        assert "cells_without_land_excluded_from_totals" in out["city_records"][0]["qa_flags"]


class TestUnclassifiedExtent:
    def test_area_and_latitude_of_the_unclassified_block(self) -> None:
        # Near Rotterdam, in the Dutch grid, so the latitude is meaningful.
        spec = grid.spec_for_bounds((90_000.0, 435_000.0, 90_500.0, 435_500.0), 250, 10)
        classes = np.full((spec.height_px, spec.width_px), TREES, dtype=np.uint8)
        classes[0:10, 0:20] = NODATA   # 200 pixels at the north-west corner
        inside = np.ones(classes.shape, dtype=bool)
        block = landcover.RasterBlock(classes=classes, inside_aoi=inside, spec=spec, tiles=[])
        km2, lat = landcover._unclassified_extent(block, inside, "EPSG:28992")
        assert km2 == pytest.approx(200 * 100 / 1e6)
        assert lat is not None and 51.0 < lat[0] < lat[1] < 53.0

    def test_nothing_unclassified_gives_no_extent(self) -> None:
        spec = grid.spec_for_bounds((90_000.0, 435_000.0, 90_500.0, 435_500.0), 250, 10)
        classes = np.full((spec.height_px, spec.width_px), TREES, dtype=np.uint8)
        inside = np.ones(classes.shape, dtype=bool)
        block = landcover.RasterBlock(classes=classes, inside_aoi=inside, spec=spec, tiles=[])
        assert landcover._unclassified_extent(block, inside, "EPSG:28992") == (0.0, None)


class TestCityConfig:
    def test_every_city_declares_a_valid_mode(self) -> None:
        for city in config.cities():
            assert city.get("cells_without_land") in landcover.CELLS_WITHOUT_LAND, city["id"]

    def test_only_the_two_sea_perimeters_exclude(self) -> None:
        excluding = {c["id"] for c in config.cities() if c["cells_without_land"] == "exclude"}
        assert excluding == {"singapore", "jakarta"}

    def test_an_excluding_city_says_why(self) -> None:
        for city in config.cities():
            if city["cells_without_land"] == "exclude":
                assert "sea" in city["cells_without_land_reason"].lower()

    def test_an_invalid_mode_is_refused(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(config, "city", lambda city_id: {"cells_without_land": "drop"})
        with pytest.raises(ValueError, match="cells_without_land"):
            landcover.cells_without_land_mode("rotterdam")


class TestPatchCounting:
    @pytest.mark.parametrize("seed", range(6))
    @pytest.mark.parametrize("min_pixels", [1, 3])
    def test_the_fast_path_matches_the_reference_one(self, seed: int, min_pixels: int) -> None:
        mask = np.random.default_rng(seed).random((40, 40)) < 0.4
        assert landcover.count_patches_fast(mask, min_pixels) == landcover.count_patches(mask, min_pixels)

    def test_diagonal_pixels_join_in_both(self) -> None:
        mask = np.array([[True, False], [False, True]])
        assert landcover.count_patches_fast(mask) == landcover.count_patches(mask) == 1

    def test_an_empty_mask_has_zero_patches(self) -> None:
        assert landcover.count_patches_fast(np.zeros((5, 5), dtype=bool)) == 0


class TestPublishedRule:
    def test_rules_are_in_english_and_state_the_three_decisions(self) -> None:
        text = " ".join(rule["text"] for rule in CELL_RULES).lower()
        assert [rule["id"] for rule in CELL_RULES] == [
            "cells-without-land", "cells-with-some-land", "cells-in-gap",
        ]
        assert "singapore" in text and "jakarta" in text      # where the cells are left out
        assert "not applicable" in text and "not drawn" in text
        assert "water cover is 100%" in text                  # what happens everywhere else
        assert "any land" in CELL_RULES[1]["title"].lower()
        assert "gap" in text
        for rule in CELL_RULES:
            assert rule["title"] and rule["text"]

    def test_the_manifest_carries_the_rules_and_the_per_city_policy(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(aoi_module, "acquired_city_ids", lambda: [])
        manifest = release.build_manifest("draft", [], [], [], [])
        assert manifest["cell_rules"] == CELL_RULES
        policy = manifest["cells_without_land"]
        assert policy["singapore"] == "exclude" and policy["jakarta"] == "exclude"
        assert policy["rotterdam"] == "keep" and policy["sao-paulo"] == "keep"
        assert len(policy) == 11

    def test_a_bundle_whose_counts_do_not_add_up_is_reported_and_published_as_a_draft(self, tmp_path: Path) -> None:
        bundle = {
            "city_id": "rotterdam",
            "indicator_ids": ["G01"],
            "grid": {"size_m": 250, "analysis_crs": "EPSG:28992",
                     "cells": [{"id": "c1", "bounds": [0, 0, 250, 250]}]},
            "series": {"G01": {}, "G02": {}, "G03": {}, "G06": {}},
            "gaps": {"G01": {}, "G02": {}, "G03": {}, "G06": {}},
            # 1 cell drawn, but the counts claim 2 + 1 + 0 = 3 drawn and 5 in total
            "qa": {"cells_published": 2, "cells_water_only": 1, "cells_gap": 0,
                   "cells_excluded_no_land": 3, "cells_with_aoi": 5, "coverage_threshold": 0.8},
            "lineage": [],
            "city_records": [],
        }
        # The owner's rule: a failed check never stops publication. It is written into the release instead.
        issues: list[str] = []
        release.write_bundle_artefacts(tmp_path, [bundle], "draft", issues)
        assert any("do not add up" in issue for issue in issues)


class TestFocusBox:
    GRID = {
        "analysis_crs": "EPSG:28992",
        "cells": [
            {"id": "a", "bounds": [90_000, 435_000, 90_250, 435_250]},
            {"id": "b", "bounds": [91_000, 436_000, 91_250, 436_250]},
            {"id": "far_gap", "bounds": [99_000, 445_000, 99_250, 445_250]},  # a gap, far away
        ],
    }

    def test_frames_only_the_published_cells(self) -> None:
        from moreless.export.layers import focus_bbox_wgs84

        box = focus_bbox_wgs84(self.GRID, {"a", "b"})
        wide = focus_bbox_wgs84(self.GRID, {"a", "b", "far_gap"})
        assert box is not None and wide is not None
        assert box[2] < wide[2] and box[3] < wide[3]
        # The tight box sits inside the wide one. It cannot be asserted that they share a
        # west edge: the Dutch grid is rotated against the meridians, so a corner that is
        # further north also lies a little further west.
        assert wide[0] <= box[0] and wide[1] <= box[1]

    def test_is_in_wgs84_and_in_the_right_place(self) -> None:
        from moreless.export.layers import focus_bbox_wgs84

        west, south, east, north = focus_bbox_wgs84(self.GRID, {"a"})
        assert 3.5 < west < east < 5.0 and 51.0 < south < north < 53.0  # Rotterdam

    def test_no_published_cell_means_no_box(self) -> None:
        from moreless.export.layers import focus_bbox_wgs84

        assert focus_bbox_wgs84(self.GRID, set()) is None

    def test_the_city_payload_carries_the_box(self, monkeypatch: pytest.MonkeyPatch) -> None:
        from shapely.geometry import box as shapely_box

        geometry = shapely_box(90_000.0, 435_000.0, 95_000.0, 440_000.0)
        aoi = aoi_module.build(
            city_id="rotterdam", source_id="src-L17-cbs-wijkbuurtkaart-2024", analysis_crs="EPSG:28992",
            boundary_kind="test", boundary_version="test", evidence_type="observed",
            analysis_geometry=geometry, admin_geometry=geometry, official_areas_ha={}, qa={}, lineage=[],
        )
        monkeypatch.setattr(aoi_module, "load", lambda city_id: aoi if city_id == "rotterdam" else None)
        payload = {c["id"]: c for c in release.build_cities_payload(None, {"rotterdam": [4.1, 51.9, 4.2, 52.0]})}
        assert payload["rotterdam"]["focus_bbox_wgs84"] == [4.1, 51.9, 4.2, 52.0]
        assert "focus_bbox_wgs84" not in payload["zagreb"]
