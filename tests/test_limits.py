"""Area checks and known limits.

The limits in the manifest are written from data, so these tests feed synthetic bundles and
check that each limit appears when, and only when, its data says it should, and that the
numbers in the text are the numbers computed.
"""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "pipeline"))

from moreless import config  # noqa: E402
from moreless.export import limits  # noqa: E402
from moreless.geometry import aoi as aoi_module  # noqa: E402


def bundle(city_id: str, **qa) -> dict:
    base = {
        "aoi_area_km2": 100.0, "derived_land_km2": 90.0, "unclassified_km2": 0.0,
        "unclassified_lat_range": None, "cells_gap": 0,
    }
    base.update(qa)
    return {"city_id": city_id, "qa": base}


class TestConfig:
    def test_every_city_has_a_check_entry_with_a_valid_status(self) -> None:
        checks = config.official_areas_config()["checks"]
        assert set(checks) == {c["id"] for c in config.cities()}
        for city_id, entry in checks.items():
            assert entry["status"] in {"found", "not_found"}, city_id

    def test_a_found_check_names_its_kind_value_and_source(self) -> None:
        for city_id, entry in config.official_areas_config()["checks"].items():
            if entry["status"] == "found":
                assert entry["kind"] in {"total", "land"}, city_id
                assert entry["official_km2"] > 0 and entry["where"] and entry["label"], city_id

    def test_a_check_that_was_not_found_says_what_was_tried(self) -> None:
        for city_id, entry in config.official_areas_config()["checks"].items():
            if entry["status"] == "not_found":
                assert entry["tried"], city_id

    def test_exactly_six_cities_have_no_check(self) -> None:
        missing = {c for c, e in config.official_areas_config()["checks"].items() if e["status"] == "not_found"}
        assert missing == {"krakow", "tirana", "skopje", "bogota", "nairobi", "jakarta"}


class TestAreaChecks:
    def test_a_total_figure_is_compared_with_the_perimeter_not_the_land(self) -> None:
        # Barcelona's official 101.35 is a total area.
        out = limits.area_checks([bundle("barcelona", aoi_area_km2=101.27, derived_land_km2=100.92)])
        record = out["barcelona"]
        assert record["compared_with"] == "perimeter"
        assert record["derived_km2"] == pytest.approx(101.27)
        assert record["delta_percent"] == pytest.approx(-0.08, abs=0.01)

    def test_a_land_figure_is_compared_with_the_derived_land_not_the_perimeter(self) -> None:
        # Singapore's official 744.3 is land only.
        out = limits.area_checks([bundle("singapore", aoi_area_km2=1662.45, derived_land_km2=704.16)])
        record = out["singapore"]
        assert record["compared_with"] == "derived_land"
        assert record["derived_km2"] == pytest.approx(704.16)
        assert record["delta_percent"] == pytest.approx(-5.39, abs=0.01)

    def test_a_city_with_no_official_figure_has_no_delta(self) -> None:
        out = limits.area_checks([bundle("nairobi")])
        assert out["nairobi"]["status"] == "not_found"
        assert "delta_percent" not in out["nairobi"] and out["nairobi"]["tried"]

    def test_a_city_without_a_bundle_still_appears(self) -> None:
        out = limits.area_checks([])
        assert set(out) == {c["id"] for c in config.cities()}
        assert out["zagreb"]["delta_percent"] is None and out["zagreb"]["perimeter_km2"] is None


class TestKnownLimits:
    def checks(self, *bundles: dict) -> dict:
        return limits.area_checks(list(bundles))

    def test_singapore_is_reported_with_its_numbers_and_an_unverified_cause(self) -> None:
        b = bundle("singapore", aoi_area_km2=1662.45, derived_land_km2=704.16)
        text = {l["id"]: l["text"] for l in limits.known_limits(self.checks(b), [b])}["singapore-area-difference"]
        assert "5.4% below" in text
        assert "704.2 km²" in text and "744.3 km²" in text
        assert "SingStat, December 2025" in text
        assert "has not been verified" in text
        assert "reservoirs" in text and "reclaimed" in text   # candidate causes, flagged as unchecked

    def test_a_small_difference_is_not_a_limit(self) -> None:
        # Rotterdam: +0.65%, under the 2% threshold.
        b = bundle("rotterdam", aoi_area_km2=294.03, derived_land_km2=219.83)
        ids = {l["id"] for l in limits.known_limits(self.checks(b), [b])}
        assert "rotterdam-area-difference" not in ids

    def test_the_six_cities_without_a_check_are_named(self) -> None:
        item = {l["id"]: l for l in limits.known_limits(self.checks(), [])}["no-external-area-check"]
        assert item["text"].startswith("Six cities have no external check")
        for name in ("Kraków", "Tirana", "Skopje", "Bogotá", "Nairobi", "Jakarta"):
            assert name in item["text"]
        assert "Zagreb" not in item["text"]

    def test_the_unclassified_block_limit_uses_the_computed_numbers(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(aoi_module, "load", lambda city_id: SimpleNamespace(bbox_wgs84=(106.3, -6.4, 107.0, -4.999)))
        b = bundle("jakarta", unclassified_km2=28.63, unclassified_lat_range=[-5.068, -4.999], cells_gap=569)
        text = {l["id"]: l["text"] for l in limits.known_limits(self.checks(b), [b])}["jakarta-unclassified-block"]
        assert "28.6 km²" in text
        assert "5.07° S and 5.00° S" in text
        assert "northern edge" in text
        assert "569" in text
        assert "insufficient coverage" in text
        assert "most likely open sea" in text

    def test_no_unclassified_limit_when_the_block_is_negligible(self) -> None:
        b = bundle("zagreb", unclassified_km2=0.2, cells_gap=88)
        ids = {l["id"] for l in limits.known_limits(self.checks(b), [b])}
        assert "zagreb-unclassified-block" not in ids

    def test_latitudes_are_written_with_hemisphere(self) -> None:
        assert limits._latitude(-5.068) == "5.07° S"
        assert limits._latitude(41.3) == "41.30° N"


class TestManifestCarriesTheLimits:
    def test_known_limits_and_area_checks_are_in_the_manifest(self, monkeypatch: pytest.MonkeyPatch) -> None:
        from moreless.export import release

        monkeypatch.setattr(aoi_module, "acquired_city_ids", lambda: [])
        manifest = release.build_manifest("draft", [], [], [], [])
        assert {l["id"] for l in manifest["known_limits"]} >= {"no-external-area-check"}
        assert manifest["area_checks"]["singapore"]["status"] == "found"
        assert manifest["area_checks"]["jakarta"]["status"] == "not_found"
