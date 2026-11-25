"""The rule for cells without land, and the counts that report it.

The raster here is synthetic and tiny (3 x 2 cells of 5 x 5 pixels), laid out so that
each cell tests one branch of the rule and the expected result is known by hand.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "pipeline"))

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


class TestClassification:
    def test_an_all_water_cell_is_not_applicable(self) -> None:
        assert landcover.classify_cell(stats(water_pixels=100, land_pixels=0)) == (
            "excluded",
            "not_applicable",
        )

    def test_a_tiny_all_water_sliver_is_still_not_applicable_not_a_gap(self) -> None:
        # The edge of a sea perimeter is full of these; calling them gaps would inflate the gap count.
        sliver = stats(aoi_pixels=3, valid_pixels=3, water_pixels=3, land_pixels=0)
        assert landcover.classify_cell(sliver) == ("excluded", "not_applicable")

    def test_one_land_pixel_is_enough_to_stay_published(self) -> None:
        one_land = stats(aoi_pixels=625, valid_pixels=625, water_pixels=624, land_pixels=1)
        assert landcover.classify_cell(one_land) == ("published", None)

    def test_no_land_only_counts_when_the_pixels_were_classified(self) -> None:
        # Half of the cell is NoData: we do not know it has no land, so it is a gap.
        unclassified = stats(aoi_pixels=100, valid_pixels=50, water_pixels=50, land_pixels=0)
        assert landcover.classify_cell(unclassified) == ("gap", "insufficient_coverage")

    def test_a_cell_without_any_perimeter_pixel_is_a_gap_not_an_exclusion(self) -> None:
        assert landcover.classify_cell(stats(aoi_pixels=0, valid_pixels=0, land_pixels=0)) == (
            "gap",
            "insufficient_coverage",
        )

    def test_a_sliver_of_land_is_a_gap(self) -> None:
        sliver = stats(aoi_pixels=10, valid_pixels=10, land_pixels=10)
        assert landcover.classify_cell(sliver) == ("gap", "insufficient_coverage")


@pytest.fixture
def block(monkeypatch: pytest.MonkeyPatch) -> landcover.RasterBlock:
    monkeypatch.setattr(landcover, "MIN_AOI_PIXELS", 5)  # a full test cell has only 25 pixels
    spec = grid.spec_for_bounds((0.0, 0.0, 150.0, 100.0), 50, 10)  # 3 x 2 cells, 5 x 5 px each
    assert (spec.cols, spec.rows, spec.pixels_per_cell) == (3, 2, 5)
    classes = np.zeros((10, 15), dtype=np.uint8)
    inside = np.ones((10, 15), dtype=bool)
    # Block row 0 is the north row; columns 0..2 left to right.
    classes[0:5, 0:5] = WATER                       # (0,0) all water               -> excluded
    classes[0:5, 5:10] = WATER; classes[2, 7] = BUILT  # (0,1) water + 1 land pixel -> published
    #                                               # (0,2) all NoData              -> gap
    classes[5:10, 0:5] = TREES                      # (1,0) all trees               -> published
    classes[5:10, 5:10] = WATER; inside[5:10, 5:10] = False; inside[5, 5:8] = True   # (1,1) 3 px of sea -> excluded
    classes[5:10, 10:15] = TREES; inside[5:10, 10:15] = False; inside[5, 10:14] = True  # (1,2) 4 px land -> gap (sliver)
    return landcover.RasterBlock(classes=classes, inside_aoi=inside, spec=spec, tiles=[])


class TestCellTable:
    def test_each_cell_lands_in_the_right_bucket(self, block) -> None:
        cells, mask, excluded = landcover.cell_table(block)
        assert excluded == 2
        status = {c["cell_id"]: landcover.classify_cell(c["stats"]) for c in cells}
        spec = block.spec
        assert status[spec.cell_id(1, 1)] == ("published", None)                 # block row 0 -> grid row 1
        assert status[spec.cell_id(2, 1)] == ("gap", "insufficient_coverage")    # all NoData
        assert status[spec.cell_id(0, 0)] == ("published", None)                 # trees
        assert status[spec.cell_id(2, 0)] == ("gap", "insufficient_coverage")    # sliver of land
        assert len(cells) == 4                                                   # excluded cells are not listed

    def test_excluded_cells_are_not_in_the_cell_list_and_leave_a_mask(self, block) -> None:
        cells, mask, _ = landcover.cell_table(block)
        ids = {c["cell_id"] for c in cells}
        spec = block.spec
        assert spec.cell_id(0, 1) not in ids and spec.cell_id(1, 0) not in ids
        assert mask.shape == block.classes.shape
        assert mask[0:5, 0:5].all() and mask[5:10, 5:10].all()   # the two excluded cells
        assert int(mask.sum()) == 2 * 25

    def test_counts_add_up(self, block) -> None:
        cells, _, excluded = landcover.cell_table(block)
        statuses = [landcover.classify_cell(c["stats"])[0] for c in cells]
        assert statuses.count("published") + statuses.count("gap") + excluded == 6

    def test_a_cell_with_a_little_land_is_measured_on_its_own_land(self, block) -> None:
        cells, _, _ = landcover.cell_table(block)
        cell = next(c for c in cells if c["cell_id"] == block.spec.cell_id(1, 1))
        assert cell["stats"].land_pixels == 1
        values = landcover.indicator_values(cell["stats"], cell["patches"])
        # G01 denominator is the cell's land: 1 pixel of 100 m2. G03 keeps the valid area: 25 pixels.
        assert values["G01"]["denominator"] == pytest.approx(100.0)
        assert values["G03"]["denominator"] == pytest.approx(2500.0)
        assert values["G01"]["value"] == pytest.approx(0.0)    # the one land pixel is built-up
        assert values["G03"]["value"] == pytest.approx(96.0)   # 24 of 25 pixels are water

    def test_city_totals_leave_out_the_excluded_cells(self, block) -> None:
        _, mask, _ = landcover.cell_table(block)
        support = block.inside_aoi & ~mask
        analysed = landcover.city_stats(block, support)
        whole = landcover.city_stats(block)
        # The excluded cells hold 25 + 3 = 28 water pixels, all removed from the totals.
        assert whole.water_pixels - analysed.water_pixels == 28
        assert whole.land_pixels == analysed.land_pixels   # no land is ever excluded
        g03_analysed = landcover.indicator_values(analysed, 0)["G03"]["value"]
        g03_whole = landcover.indicator_values(whole, 0)["G03"]["value"]
        assert g03_analysed < g03_whole   # leaving out sea lowers water cover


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
        assert "not_applicable" in text and "not drawn" in text
        assert "any land" in CELL_RULES[1]["title"].lower() or "a little land" in text
        assert "gap" in text and "excluded" in text
        for rule in CELL_RULES:
            assert rule["title"] and rule["text"]

    def test_the_manifest_carries_the_rules(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(aoi_module, "acquired_city_ids", lambda: [])
        manifest = release.build_manifest("draft", [], [], [], [])
        assert manifest["cell_rules"] == CELL_RULES

    def test_a_bundle_whose_counts_do_not_add_up_is_not_published(self, tmp_path: Path) -> None:
        bundle = {
            "city_id": "rotterdam",
            "indicator_ids": ["G01"],
            "grid": {"size_m": 250, "analysis_crs": "EPSG:28992",
                     "cells": [{"id": "c1", "bounds": [0, 0, 250, 250]}]},
            "series": {"G01": {}, "G02": {}, "G03": {}, "G06": {}},
            "gaps": {"G01": {}, "G02": {}, "G03": {}, "G06": {}},
            # 1 cell drawn, but the counts claim 2 published + 3 excluded = 5 in total
            "qa": {"cells_published": 2, "cells_gap": 0, "cells_excluded_no_land": 3, "cells_with_aoi": 5,
                   "coverage_threshold": 0.8},
            "lineage": [],
            "city_records": [],
        }
        with pytest.raises(RuntimeError, match="do not add up"):
            release.write_bundle_artefacts(tmp_path, [bundle], "draft")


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
        # Leaving the far gap cell out keeps the box tight around the published ones.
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
