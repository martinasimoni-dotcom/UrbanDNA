"""GHS-POP adapter and population-per-cell: no network, no real data folders."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "pipeline"))

from moreless.adapters import ghspop  # noqa: E402

LISTING = (
    '<tr><td><a href="GHS_POP_E2020_GLOBE_R2023A_54009_100_V1_0_R3_C19.zip">x</a></td>'
    '<td align="right">2024-09-24 14:33  </td><td align="right">40M</td><td>&nbsp;</td></tr>'
    '<tr><td><a href="copyright.txt">c</a></td><td align="right">2026</td><td align="right">540</td></tr>'
)


class TestListing:
    def test_reads_tile_names_from_the_listing_only(self) -> None:
        tiles = ghspop.parse_listing(LISTING)
        assert list(tiles) == [(3, 19)]
        assert tiles[(3, 19)]["name"].endswith("_R3_C19.zip")

    def test_ignores_files_that_are_not_tiles(self) -> None:
        assert (0, 0) not in ghspop.parse_listing(LISTING)


class TestGrid:
    def test_rotterdam_is_in_r3_c19(self) -> None:
        assert ghspop.tiles_for_bbox([3.97, 51.84, 4.60, 52.01]) == [(3, 19)]

    def test_a_box_across_a_tile_edge_gives_two_tiles(self) -> None:
        # The tile edge between C19 and C20 is at x = 959,000 m; the equator crossing is near lon 0 + 8.6 deg here.
        tiles = ghspop.tiles_for_bbox([8.0, 51.0, 9.5, 52.0])
        assert len(tiles) >= 2

    def test_singapore_and_jakarta_are_in_different_tiles(self) -> None:
        assert ghspop.tiles_for_bbox([103.6, 1.1, 104.6, 1.5]) == [(9, 29)]
        assert ghspop.tiles_for_bbox([106.3, -6.4, 107.0, -5.0]) == [(10, 29)]
