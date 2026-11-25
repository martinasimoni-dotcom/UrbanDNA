"""OSM perimeter adapter: identity, geometry checks, rate limit, and the Bogotá split.

All fixtures are synthetic and live only here. Nothing in this file touches the
network or the real `data/` folders: downloads are replaced by a fake that writes
into a temporary directory, and the AOI folder is redirected there too.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from shapely.geometry import Polygon, mapping

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "pipeline"))

from moreless import config  # noqa: E402
from moreless.adapters import base, osm_boundary  # noqa: E402
from moreless.export import release  # noqa: E402
from moreless.geometry import aoi as aoi_module  # noqa: E402


def square(lon: float, lat: float, side: float = 0.05) -> Polygon:
    return Polygon(
        [(lon, lat), (lon + side, lat), (lon + side, lat + side), (lon, lat + side), (lon, lat)]
    )


def api_element(relation_id: int, **tags: str) -> dict:
    base_tags = {"boundary": "administrative", "admin_level": "4", "wikidata": "Q1435", "name": "X"}
    base_tags.update(tags)
    return {
        "type": "relation",
        "id": relation_id,
        "version": 7,
        "timestamp": "2026-01-02T03:04:05Z",
        "changeset": 99,
        "user": "someone",  # present in the raw file; must never reach the AOI
        "uid": 123,
        "tags": base_tags,
    }


def nominatim_payload(relation_id: int, geometry) -> dict:
    return {
        "type": "FeatureCollection",
        "licence": "Data © OpenStreetMap contributors, ODbL 1.0. http://osm.org/copyright",
        "features": [
            {
                "type": "Feature",
                "properties": {"osm_type": "relation", "osm_id": relation_id},
                "geometry": mapping(geometry),
            }
        ],
    }


class TestEndpoints:
    def test_lookup_url_asks_for_the_polygon_of_one_relation(self) -> None:
        url = osm_boundary.nominatim_url(226224)
        assert url.startswith("https://nominatim.openstreetmap.org/lookup?")
        assert "osm_ids=R226224" in url
        assert "polygon_geojson=1" in url and "format=geojson" in url

    def test_api_url_points_at_the_relation_not_its_full_geometry(self) -> None:
        assert osm_boundary.osm_api_url(226224) == "https://api.openstreetmap.org/api/0.6/relation/226224.json"


class TestIdentity:
    GOOD = dict(expected_admin_level="4", expected_wikidata="Q1435")

    def test_accepts_the_configured_unit(self) -> None:
        out = osm_boundary.verify_identity(relation_id=226224, api_element=api_element(226224), **self.GOOD)
        assert out["admin_level"] == "4" and out["wikidata"] == "Q1435"

    @pytest.mark.parametrize(
        "tags, fragment",
        [
            ({"admin_level": "8"}, "admin_level"),
            ({"wikidata": "Q999"}, "wikidata"),
            ({"boundary": "protected_area"}, "boundary"),
        ],
    )
    def test_refuses_a_relation_that_is_not_the_configured_unit(self, tags: dict, fragment: str) -> None:
        # The settlement "Zagreb" (level 8) must never be drawn as the city "Grad Zagreb" (level 4).
        with pytest.raises(base.GapError) as error:
            osm_boundary.verify_identity(
                relation_id=226224, api_element=api_element(226224, **tags), **self.GOOD
            )
        assert error.value.reason == "incompatible_geography"
        assert fragment in error.value.detail

    def test_refuses_when_the_api_returns_another_relation(self) -> None:
        with pytest.raises(base.GapError):
            osm_boundary.verify_identity(relation_id=226224, api_element=api_element(1), **self.GOOD)


class TestPolygon:
    def test_returns_the_polygon_and_the_licence_text(self) -> None:
        polygon, licence = osm_boundary.extract_polygon(nominatim_payload(5, square(16, 45.8)), 5)
        assert polygon.is_valid and "ODbL" in licence

    def test_refuses_a_point_instead_of_inventing_a_polygon(self) -> None:
        from shapely.geometry import Point

        with pytest.raises(base.GapError, match="no polygon"):
            osm_boundary.extract_polygon(nominatim_payload(5, Point(16, 45.8)), 5)

    def test_refuses_the_wrong_relation(self) -> None:
        with pytest.raises(base.GapError, match="returned"):
            osm_boundary.extract_polygon(nominatim_payload(6, square(16, 45.8)), 5)

    def test_refuses_two_features(self) -> None:
        payload = nominatim_payload(5, square(16, 45.8))
        payload["features"].append(payload["features"][0])
        with pytest.raises(base.GapError, match="expected one feature"):
            osm_boundary.extract_polygon(payload, 5)

    def test_does_not_repair_an_invalid_outline(self) -> None:
        bow_tie = Polygon([(0, 0), (1, 1), (1, 0), (0, 1), (0, 0)])
        assert not bow_tie.is_valid
        with pytest.raises(base.GapError, match="not repaired"):
            osm_boundary.extract_polygon(nominatim_payload(5, bow_tie), 5)


class TestRateLimit:
    def test_user_agent_identifies_the_app_and_carries_no_personal_contact(self) -> None:
        assert "MorelessCity" in base.USER_AGENT
        assert "@" not in base.USER_AGENT

    def test_nominatim_requests_are_spaced_by_at_least_a_second(self, monkeypatch: pytest.MonkeyPatch) -> None:
        now = {"t": 1000.0}
        slept: list[float] = []

        def fake_sleep(seconds: float) -> None:
            slept.append(seconds)
            now["t"] += seconds

        monkeypatch.setattr(base, "_clock", lambda: now["t"])
        monkeypatch.setattr(base, "_sleep", fake_sleep)
        monkeypatch.setattr(base, "_last_request_at", {})

        url = "https://nominatim.openstreetmap.org/lookup?osm_ids=R1"
        base._throttle(url)  # first request: no wait
        base._throttle(url)  # immediately again: must wait
        assert slept and slept[0] >= 1.0
        now["t"] += 5.0
        before = len(slept)
        base._throttle(url)  # five seconds later: no wait
        assert len(slept) == before

    def test_other_hosts_are_not_slowed_down(self, monkeypatch: pytest.MonkeyPatch) -> None:
        slept: list[float] = []
        monkeypatch.setattr(base, "_sleep", slept.append)
        monkeypatch.setattr(base, "_last_request_at", {})
        for _ in range(3):
            base._throttle("https://esa-worldcover.s3.amazonaws.com/x.tif")
        assert slept == []

    def test_the_policy_limit_is_never_below_one_second(self) -> None:
        assert base.MIN_INTERVAL_S["nominatim.openstreetmap.org"] >= 1.0


class TestConfig:
    def _osm_cities(self) -> list[dict]:
        return [c for c in config.cities() if (c.get("perimeter") or {}).get("osm")]

    def test_nine_cities_use_osm_and_rotterdam_does_not(self) -> None:
        ids = {c["id"] for c in self._osm_cities()}
        assert len(ids) == 10 and "rotterdam" not in ids

    def test_every_relation_has_an_identity_check(self) -> None:
        for city in self._osm_cities():
            osm = city["perimeter"]["osm"]
            assert osm["expected_admin_level"] and osm["expected_wikidata"], city["id"]

    def test_relation_ids_are_unique(self) -> None:
        ids = []
        for city in self._osm_cities():
            osm = city["perimeter"]["osm"]
            ids.append(osm["analysis_relation"])
            if osm.get("admin_relation"):
                ids.append(osm["admin_relation"])
        assert len(ids) == len(set(ids))

    def test_bogota_analyses_the_urban_part_and_keeps_the_district_as_administrative(self) -> None:
        osm = config.city("bogota")["perimeter"]["osm"]
        assert osm["analysis_relation"] == 7426387
        assert osm["admin_relation"] == 12893646
        assert osm["analysis_choice"] == "urban_part_of_the_district"

    def test_the_source_is_registered_with_the_odbl_credit(self) -> None:
        source = config.source(osm_boundary.SOURCE_ID)
        assert source["license"] == "ODbL 1.0"
        assert source["attribution_text"] == "© OpenStreetMap contributors"


class FakeFetch:
    """Stands in for `fetch_url`: serves synthetic files, written to a temp folder."""

    def __init__(self, tmp: Path, relations: dict[int, tuple]) -> None:
        self.tmp, self.relations, self.calls = tmp, relations, []

    def __call__(self, url: str, *, source_id: str, subdir: str | None = None, filename: str | None = None, **_):
        self.calls.append(url)
        relation_id = int(url.split("R")[-1].split("&")[0]) if "lookup" in url else int(url.rsplit("/", 1)[-1].split(".")[0])
        element, geometry = self.relations[relation_id]
        payload = nominatim_payload(relation_id, geometry) if "lookup" in url else {"elements": [element]}
        path = self.tmp / (filename or "x.json")
        path.write_text(json.dumps(payload), encoding="utf-8")
        return base.FetchResult(
            source_id=source_id, resource_url=url, path=str(path), sha256="0" * 64,
            bytes=path.stat().st_size, content_type="application/json",
            downloaded_at="2026-11-25T10:00:00+00:00", from_cache=False,
        )


@pytest.fixture
def sandbox(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(aoi_module, "AOI_DIR", tmp_path / "aoi")
    return tmp_path


class TestAcquire:
    def test_a_city_gets_a_proxy_perimeter_with_a_traceable_version(self, sandbox, monkeypatch) -> None:
        osm = config.city("zagreb")["perimeter"]["osm"]
        rid = int(osm["analysis_relation"])
        fake = FakeFetch(sandbox, {rid: (api_element(rid, admin_level=osm["expected_admin_level"], wikidata=osm["expected_wikidata"]), square(15.9, 45.75))})
        monkeypatch.setattr(osm_boundary, "fetch_url", fake)

        summary = osm_boundary.acquire("zagreb")
        saved = aoi_module.load("zagreb")

        assert saved.evidence_type == "proxy"          # community-mapped, never Observed
        assert saved.source_id == osm_boundary.SOURCE_ID
        assert saved.boundary_version == f"osm:relation/{rid}@v7"
        assert summary["version"] == 7 and summary["timestamp"] == "2026-01-02T03:04:05Z"
        assert len(saved.lineage) == 2                  # geometry + version records
        assert {e["role"] for e in saved.lineage} == {"geometry", "relation_version"}
        assert saved.analysis_area_m2 > 0 and saved.analysis_area_m2 == saved.admin_area_m2

    def test_the_mappers_name_never_reaches_the_perimeter_record(self, sandbox, monkeypatch) -> None:
        osm = config.city("zagreb")["perimeter"]["osm"]
        rid = int(osm["analysis_relation"])
        fake = FakeFetch(sandbox, {rid: (api_element(rid, admin_level=osm["expected_admin_level"], wikidata=osm["expected_wikidata"]), square(15.9, 45.75))})
        monkeypatch.setattr(osm_boundary, "fetch_url", fake)
        osm_boundary.acquire("zagreb")
        text = (sandbox / "aoi" / "zagreb.json").read_text(encoding="utf-8")
        assert "someone" not in text and '"uid"' not in text

    def test_a_wrong_unit_stops_the_city_and_saves_nothing(self, sandbox, monkeypatch) -> None:
        osm = config.city("zagreb")["perimeter"]["osm"]
        rid = int(osm["analysis_relation"])
        fake = FakeFetch(sandbox, {rid: (api_element(rid, admin_level="8", wikidata=osm["expected_wikidata"]), square(15.9, 45.75))})
        monkeypatch.setattr(osm_boundary, "fetch_url", fake)
        with pytest.raises(base.GapError):
            osm_boundary.acquire("zagreb")
        assert aoi_module.load("zagreb") is None

    def test_bogota_separates_analysis_from_administrative_perimeter(self, sandbox, monkeypatch) -> None:
        osm = config.city("bogota")["perimeter"]["osm"]
        urban_id, district_id = int(osm["analysis_relation"]), int(osm["admin_relation"])
        fake = FakeFetch(sandbox, {
            urban_id: (api_element(urban_id, admin_level=osm["expected_admin_level"], wikidata=osm["expected_wikidata"]), square(-74.15, 4.60, 0.05)),
            district_id: (api_element(district_id, admin_level=osm["admin_expected_admin_level"], wikidata=osm["admin_expected_wikidata"]), square(-74.30, 4.40, 0.40)),
        })
        monkeypatch.setattr(osm_boundary, "fetch_url", fake)

        summary = osm_boundary.acquire("bogota")
        saved = aoi_module.load("bogota")

        assert saved.admin_area_m2 > 10 * saved.analysis_area_m2   # district much larger than the urban part
        assert summary["analysis_inside_admin_fraction"] == pytest.approx(1.0, abs=1e-3)
        assert saved.boundary_kind.endswith("_urban_part_of_district")
        assert saved.qa["admin_relation"]["id"] == district_id
        assert len(saved.lineage) == 4                  # two files for each of the two relations
        assert saved.boundary_version.startswith(f"osm:relation/{urban_id}@")

    def test_a_city_without_an_osm_block_is_a_declared_gap(self) -> None:
        with pytest.raises(base.GapError) as error:
            osm_boundary.acquire("rotterdam")           # Rotterdam keeps the official CBS boundary
        assert error.value.reason == "not_sourced"


class TestPayload:
    def test_a_city_with_an_adapter_but_no_perimeter_says_not_sourced(self, monkeypatch) -> None:
        monkeypatch.setattr(aoi_module, "load", lambda city_id: None)
        payload = {c["id"]: c for c in release.build_cities_payload()}
        zagreb = payload["zagreb"]["perimeter"]
        assert zagreb["official_boundary"] is None
        assert zagreb["missing_reason"] == "not_sourced"
