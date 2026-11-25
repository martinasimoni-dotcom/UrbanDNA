"""WorldCover download: verification against the listing, stop on first failure, and
the guarantee that computing indicators never downloads.

Synthetic files only; nothing here touches the network (conftest blocks it) or the real
`data/` folders.
"""

from __future__ import annotations

import hashlib
import json
import random
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "pipeline"))

from moreless.adapters import base, worldcover  # noqa: E402
from moreless.geometry import aoi as aoi_module  # noqa: E402

MIB = worldcover.MIB


def make_file(path: Path, size: int, seed: int = 1) -> bytes:
    data = random.Random(seed).randbytes(size)
    path.write_bytes(data)
    return data


class TestListingParsing:
    XML = (
        "<ListBucketResult><Contents><Key>v200/2021/map/ESA_WorldCover_10m_2021_v200_N51E003_Map.tif"
        "</Key><LastModified>2022-10-26T12:52:54.000Z</LastModified>"
        "<ETag>&quot;cc4e40cf1c18a535c2708844c35f5da6-7&quot;</ETag><Size>54556617</Size></Contents>"
        "<IsTruncated>false</IsTruncated></ListBucketResult>"
    )

    def test_reads_size_etag_and_date(self) -> None:
        found, token = worldcover._parse_listing(self.XML)
        entry = found["N51E003"]
        assert entry["size"] == 54556617
        assert entry["etag"] == "cc4e40cf1c18a535c2708844c35f5da6-7"  # quotes unescaped and stripped
        assert entry["last_modified"] == "2022-10-26T12:52:54.000Z"
        assert token is None

    def test_a_listing_without_size_gives_none_not_zero(self) -> None:
        xml = (
            "<Contents><Key>v200/2021/map/ESA_WorldCover_10m_2021_v200_N51E003_Map.tif</Key></Contents>"
        )
        entry = worldcover._parse_listing(xml)[0]["N51E003"]
        assert entry["size"] is None and entry["etag"] is None


class TestVerification:
    def test_single_part_md5_match(self, tmp_path: Path) -> None:
        path = tmp_path / "a.tif"
        data = make_file(path, 1000)
        entry = {"size": 1000, "etag": hashlib.md5(data).hexdigest()}
        result = worldcover.verify_against_listing(path, entry)
        assert result["size_ok"] and result["etag_ok"] is True and result["etag_kind"] == "single"

    def test_single_part_md5_mismatch_is_a_failure(self, tmp_path: Path) -> None:
        path = tmp_path / "a.tif"
        make_file(path, 1000)
        entry = {"size": 1000, "etag": "0" * 32}
        assert worldcover.verify_against_listing(path, entry)["etag_ok"] is False

    def test_multipart_etag_is_reproduced_with_8_mib_parts(self, tmp_path: Path) -> None:
        path = tmp_path / "a.tif"
        make_file(path, 9 * MIB + 123)  # two parts of 8 MiB
        entry = {"size": path.stat().st_size, "etag": worldcover.multipart_etag(path, 8 * MIB)}
        assert entry["etag"].endswith("-2")
        result = worldcover.verify_against_listing(path, entry)
        assert result["etag_ok"] is True
        assert "8 MiB" in result["etag_method"]

    def test_a_corrupted_multipart_file_is_not_reproduced(self, tmp_path: Path) -> None:
        path = tmp_path / "a.tif"
        data = make_file(path, 9 * MIB + 123)
        entry = {"size": len(data), "etag": worldcover.multipart_etag(path, 8 * MIB)}
        flipped = bytearray(data)
        flipped[100] ^= 0xFF  # same size, one byte different
        path.write_bytes(bytes(flipped))
        result = worldcover.verify_against_listing(path, entry)
        assert result["size_ok"] is True
        assert result["etag_ok"] is None  # inconclusive for multipart, never reported as verified

    def test_size_mismatch_is_a_failure_and_skips_the_hash(self, tmp_path: Path) -> None:
        path = tmp_path / "a.tif"
        make_file(path, 1000)
        result = worldcover.verify_against_listing(path, {"size": 1001, "etag": "x" * 32})
        assert result["size_ok"] is False and result["etag_ok"] is None


class FakeTiles:
    """Stands in for `fetch_url`, serving the bytes configured for each tile name."""

    def __init__(self, folder: Path, payloads: dict[str, bytes]) -> None:
        self.folder, self.payloads, self.requested = folder, payloads, []

    def __call__(self, url: str, *, source_id: str, subdir: str | None = None, **_):
        name = url.rsplit("/", 1)[-1]
        self.requested.append(name)
        target = self.folder / name
        data = self.payloads[name]
        target.write_bytes(data)
        meta = target.with_suffix(".tif.meta.json")
        meta.write_text(json.dumps({"bytes": len(data)}), encoding="utf-8")
        return base.FetchResult(
            source_id=source_id, resource_url=url, path=str(target),
            sha256=hashlib.sha256(data).hexdigest(), bytes=len(data), content_type=None,
            downloaded_at="2026-11-25T21:00:00+00:00", from_cache=False,
        )


def tile_entries(payloads: dict[str, bytes]) -> dict[str, dict]:
    return {
        tile: {
            "key": f"v200/2021/map/ESA_WorldCover_10m_2021_v200_{tile}_Map.tif",
            "size": len(data),
            "etag": hashlib.md5(data).hexdigest(),
            "last_modified": "2022-01-01T00:00:00.000Z",
        }
        for tile, data in payloads.items()
    }


@pytest.fixture
def three_tiles(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    payloads = {
        f"ESA_WorldCover_10m_2021_v200_{t}_Map.tif": random.Random(i).randbytes(2000 + i)
        for i, t in enumerate(("N00E000", "N00E003", "N00E006"))
    }
    by_tile = {name.split("_")[-2]: data for name, data in payloads.items()}
    entries = tile_entries(by_tile)
    monkeypatch.setattr(worldcover, "tile_index", lambda **_: entries)
    return tmp_path, payloads, entries


class TestDownloadTiles:
    def test_downloads_in_order_and_writes_a_verification_next_to_each_file(
        self, three_tiles, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        folder, payloads, _ = three_tiles
        fake = FakeTiles(folder, payloads)
        monkeypatch.setattr(worldcover, "fetch_url", fake)
        log: list[str] = []
        done = worldcover.download_tiles(["N00E000", "N00E003", "N00E006"], progress=log.append)
        assert [d["tile"] for d in done] == ["N00E000", "N00E003", "N00E006"]
        assert len(log) == 3
        side = json.loads((folder / "ESA_WorldCover_10m_2021_v200_N00E000_Map.tif.verify.json").read_text())
        assert side["size_ok"] and side["etag_ok"] is True and "verified_at" in side

    def test_stops_at_the_first_failure_and_never_requests_the_next_tile(
        self, three_tiles, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        folder, payloads, _ = three_tiles
        second = "ESA_WorldCover_10m_2021_v200_N00E003_Map.tif"
        payloads = {**payloads, second: payloads[second][:-1]}  # served one byte short
        fake = FakeTiles(folder, payloads)
        monkeypatch.setattr(worldcover, "fetch_url", fake)

        with pytest.raises(base.GapError) as error:
            worldcover.download_tiles(["N00E000", "N00E003", "N00E006"])

        assert error.value.reason == "download_failed"
        assert "N00E003" in error.value.detail and "differs from the listing" in error.value.detail
        assert "['N00E000']" in error.value.detail  # what had been verified before the stop
        assert fake.requested == [
            "ESA_WorldCover_10m_2021_v200_N00E000_Map.tif",
            second,
        ]  # the third tile was never requested

    def test_a_bad_file_is_removed_so_the_cache_cannot_serve_it_again(
        self, three_tiles, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        folder, payloads, _ = three_tiles
        first = "ESA_WorldCover_10m_2021_v200_N00E000_Map.tif"
        payloads = {**payloads, first: bytes(len(payloads[first]))}  # right size, wrong content
        monkeypatch.setattr(worldcover, "fetch_url", FakeTiles(folder, payloads))
        with pytest.raises(base.GapError, match="MD5 does not match"):
            worldcover.download_tiles(["N00E000", "N00E003"])
        assert not (folder / first).exists()
        assert not (folder / (first.replace(".tif", ".tif.meta.json"))).exists()

    def test_an_unreproducible_multipart_hash_stops_without_deleting_the_file(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        data = random.Random(9).randbytes(9 * MIB + 5)
        name = "ESA_WorldCover_10m_2021_v200_N00E000_Map.tif"
        entries = {"N00E000": {"key": f"v200/2021/map/{name}", "size": len(data), "etag": "ab" * 16 + "-2"}}
        monkeypatch.setattr(worldcover, "tile_index", lambda **_: entries)
        monkeypatch.setattr(worldcover, "fetch_url", FakeTiles(tmp_path, {name: data}))
        with pytest.raises(base.GapError, match="could not be reproduced"):
            worldcover.download_tiles(["N00E000"])
        assert (tmp_path / name).exists()  # inconclusive is not proof of corruption

    def test_a_tile_missing_from_the_listing_is_a_gap_not_a_guessed_url(
        self, three_tiles, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        folder, payloads, _ = three_tiles
        fake = FakeTiles(folder, payloads)
        monkeypatch.setattr(worldcover, "fetch_url", fake)
        with pytest.raises(base.GapError, match="not in the bucket listing"):
            worldcover.download_tiles(["N90E000"])
        assert fake.requested == []


def synthetic_perimeter(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from shapely.geometry import box

    monkeypatch.setattr(aoi_module, "AOI_DIR", tmp_path / "aoi")
    geometry = box(90_000.0, 435_000.0, 95_000.0, 440_000.0)  # Rotterdam, tile N51E003
    aoi_module.save(
        aoi_module.build(
            city_id="rotterdam", source_id="src-L17-cbs-wijkbuurtkaart-2024",
            analysis_crs="EPSG:28992", boundary_kind="test", boundary_version="test",
            evidence_type="observed", analysis_geometry=geometry, admin_geometry=geometry,
            official_areas_ha={}, qa={}, lineage=[],
        )
    )


class TestCachedTiles:
    def test_never_downloads_and_says_what_is_missing(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        synthetic_perimeter(tmp_path, monkeypatch)
        monkeypatch.setattr(worldcover, "raw_dir", lambda source_id: tmp_path / "raw")

        def boom(*args, **kwargs):
            raise AssertionError("cached_tiles tried to download")

        monkeypatch.setattr(worldcover, "fetch_url", boom)
        monkeypatch.setattr(worldcover, "http_get", boom)
        with pytest.raises(base.GapError) as error:
            worldcover.cached_tiles("rotterdam")
        assert error.value.reason == "not_sourced" and "N51E003" in error.value.detail

    def test_returns_the_cached_tile_with_its_provenance(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        synthetic_perimeter(tmp_path, monkeypatch)
        raw = tmp_path / "raw"
        (raw / "tiles").mkdir(parents=True)
        tif = raw / "tiles" / "ESA_WorldCover_10m_2021_v200_N51E003_Map.tif"
        tif.write_bytes(b"x")
        tif.with_suffix(".tif.meta.json").write_text(
            json.dumps({"resource_url": "https://example/x.tif", "sha256": "ab", "bytes": 1,
                        "downloaded_at": "2026-11-24T00:15:05+00:00"}),
            encoding="utf-8",
        )
        monkeypatch.setattr(worldcover, "raw_dir", lambda source_id: raw)
        found = worldcover.cached_tiles("rotterdam")
        assert [t["tile"] for t in found] == ["N51E003"]
        assert found[0]["sha256"] == "ab" and found[0]["path"] == str(tif)

    def test_build_reads_rasters_without_any_download_path(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from moreless.indicators import landcover

        synthetic_perimeter(tmp_path, monkeypatch)
        monkeypatch.setattr(worldcover, "raw_dir", lambda source_id: tmp_path / "raw")
        monkeypatch.setattr(worldcover, "acquire", lambda *a, **k: (_ for _ in ()).throw(AssertionError("acquire called")))
        with pytest.raises(base.GapError, match="build never downloads"):
            landcover.load_raster("rotterdam")


class TestAcquireAll:
    def test_each_tile_once_in_city_order(self, monkeypatch: pytest.MonkeyPatch) -> None:
        class FakeAoi:
            def __init__(self, bbox):
                self.bbox_wgs84 = bbox

        boxes = {
            "rotterdam": (3.97, 51.84, 4.60, 52.01),   # N51E003
            "barcelona": (2.05, 41.32, 2.23, 41.47),   # N39E000
            "skopje": (21.15, 41.89, 21.59, 42.16),    # N39E021 + N42E021
            "zagreb": (15.77, 45.61, 16.24, 45.97),    # N45E015
        }
        monkeypatch.setattr(aoi_module, "load", lambda cid: FakeAoi(boxes[cid]) if cid in boxes else None)
        seen: list[str] = []

        def fake_download(tiles, progress=None):
            seen.extend(tiles)
            return [{"tile": t, "bytes": 1} for t in tiles]

        monkeypatch.setattr(worldcover, "download_tiles", fake_download)
        result = worldcover.acquire_all()
        # config order is rotterdam, barcelona, ..., skopje, zagreb
        assert seen == ["N51E003", "N39E000", "N39E021", "N42E021", "N45E015"]
        assert len(seen) == len(set(seen))
        assert result["tiles_by_city"]["skopje"] == ["N39E021", "N42E021"]
