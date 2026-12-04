"""Adapters for the sources that need the owner's account: TMB, SPTrans, LTA DataMall, ERA5-Land, Infrared.city.

No network (conftest blocks urlopen) and no real data folders: fake openers and clients, temporary folders. The
small tables below are test inputs for the code paths, not data of any city.
"""

from __future__ import annotations

import io
import json
import zipfile
from datetime import date
from pathlib import Path

import pytest

from moreless.adapters import era5, gtfs, infrared, lta_datamall
from moreless.adapters.base import GapError


class _Response(io.BytesIO):
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


# ---------- LTA DataMall ----------

def test_headway_midpoint_and_no_service():
    assert lta_datamall.headway_minutes("14-17") == 15.5
    assert lta_datamall.headway_minutes("8") == 8.0
    assert lta_datamall.headway_minutes("-") is None
    assert lta_datamall.headway_minutes("") is None
    assert lta_datamall.headway_minutes("0") is None


def test_fetch_pages_with_skip_and_account_key():
    calls = []

    def opener(request, timeout):
        calls.append((request.full_url, request.get_header("Accountkey")))
        skip = int(request.full_url.split("$skip=")[1]) if "$skip=" in request.full_url else 0
        count = 500 if skip == 0 else 3
        return _Response(json.dumps({"value": [{"i": skip + k} for k in range(count)]}).encode())

    rows = lta_datamall._fetch("BusStops", "secret", opener)
    assert len(rows) == 503
    assert calls[0] == ("https://datamall2.mytransport.sg/ltaodataservice/BusStops", "secret")
    assert calls[1][0].endswith("BusStops?$skip=500")


def test_fetch_refuses_an_answer_without_value():
    opener = lambda request, timeout: _Response(b'{"odata.metadata": "x"}')  # noqa: E731
    with pytest.raises(GapError):
        lta_datamall._fetch("BusStops", "k", opener)


def test_acquire_without_key_is_blocked(monkeypatch):
    monkeypatch.delenv("LTA_ACCOUNT_KEY", raising=False)
    with pytest.raises(GapError) as error:
        lta_datamall.acquire()
    assert "access_blocked" in str(error.value)


def test_to_gtfs_uses_first_bus_offsets_and_bands():
    stops = [{"BusStopCode": "A", "Latitude": 1.30, "Longitude": 103.80}, {"BusStopCode": "B", "Latitude": 1.31, "Longitude": 103.81}]
    services = [{"ServiceNo": "1", "Direction": 1, "AM_Peak_Freq": "10-12", "AM_Offpeak_Freq": "15", "PM_Peak_Freq": "-", "PM_Offpeak_Freq": ""}]
    routes = [{"ServiceNo": "1", "Direction": 1, "StopSequence": 1, "BusStopCode": "A", "WD_FirstBus": "0600", "WD_LastBus": "2330"},
              {"ServiceNo": "1", "Direction": 1, "StopSequence": 2, "BusStopCode": "B", "WD_FirstBus": "0607", "WD_LastBus": "2337"}]
    data, counts = lta_datamall.to_gtfs(stops, services, routes, date(2026, 12, 3))
    assert counts["trips"] == 1 and counts["stops"] == 2
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        st = z.read("stop_times.txt").decode().splitlines()
        fr = z.read("frequencies.txt").decode().splitlines()
        cal = z.read("calendar.txt").decode().splitlines()
    assert st[1].startswith("1-1,06:00:00") and st[2].startswith("1-1,06:07:00")
    assert fr[1] == "1-1,06:30:00,08:31:00,660"      # midpoint 11 min
    assert fr[2] == "1-1,08:31:00,17:00:00,900"
    assert len(fr) == 3                               # bands without service are not invented
    assert cal[1].endswith("20261203,20261209")


# ---------- GTFS: TMB key, SPTrans manual import, replaced feeds ----------

def test_tmb_url_from_environment(monkeypatch):
    feed = next(f for f in gtfs.FEEDS["barcelona"] if f["name"].startswith("TMB"))
    monkeypatch.delenv("TMB_APP_ID", raising=False)
    assert gtfs.key_url(feed) is None
    monkeypatch.setenv("TMB_APP_ID", "id1")
    monkeypatch.setenv("TMB_APP_KEY", "key1")
    url, headers = gtfs.key_url(feed)
    assert url == "https://api.tmb.cat/v1/static/datasets/gtfs.zip?app_id=id1&app_key=key1" and headers == {}


def _zip(names):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        for n in names:
            z.writestr(n, "x\n")
    return buffer.getvalue()


def test_sptrans_manual_import(tmp_path, monkeypatch):
    monkeypatch.setattr(gtfs, "raw_dir", lambda source: tmp_path / source)
    bad = tmp_path / "bad.zip"
    bad.write_bytes(b"not a zip")
    with pytest.raises(GapError):
        gtfs.import_manual("sao-paulo", bad)
    partial = tmp_path / "partial.zip"
    partial.write_bytes(_zip(["stops.txt"]))
    with pytest.raises(GapError):
        gtfs.import_manual("sao-paulo", partial)
    good = tmp_path / "good.zip"
    good.write_bytes(_zip(["stops.txt", "trips.txt", "stop_times.txt", "routes.txt"]))
    entry = gtfs.import_manual("sao-paulo", good)
    assert entry["result"].startswith("ok") and len(gtfs.cached("sao-paulo")) == 1


def test_unofficial_singapore_feed_is_replaced_by_lta(tmp_path, monkeypatch):
    monkeypatch.setattr(gtfs, "raw_dir", lambda source: tmp_path / source)
    third, lta = gtfs.FEEDS["singapore"]
    for feed in (third,):
        path = gtfs._target("singapore", feed)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"PK")
    assert [f["name"] for f, _ in gtfs.usable("singapore")] == [third["name"]]
    gtfs._target("singapore", lta).write_bytes(b"PK")
    assert [f["name"] for f, _ in gtfs.usable("singapore")] == [lta["name"]]


# ---------- ERA5-Land ----------

def test_era5_requests_are_small_and_complete():
    reqs = era5.requests_for("x", box=[52.1, 4.2, 51.8, 4.7])
    assert len(reqs) == 3 * 4 + 3 + 1
    t2m = [r for n, r in reqs if "-t2m-" in n]
    assert all(len(r["month"]) == 3 and len(r["time"]) == 24 for r in t2m)
    tp = [r for n, r in reqs if "-tp-" in n]
    assert all(r["time"] == ["00:00"] for r in tp)
    assert reqs[0][1]["area"] == [52.1, 4.2, 51.8, 4.7]     # North, West, South, East


def test_era5_without_credentials_is_blocked(tmp_path, monkeypatch):
    monkeypatch.setenv("CDSAPI_RC", str(tmp_path / "missing"))
    monkeypatch.delenv("CDSAPI_URL", raising=False)
    monkeypatch.delenv("CDSAPI_KEY", raising=False)
    assert not era5.has_credentials()
    with pytest.raises(GapError):
        era5.acquire("rotterdam")
    rc = tmp_path / "rc"
    rc.write_text("url: https://cds.climate.copernicus.eu/api\nkey: abc\n")
    monkeypatch.setenv("CDSAPI_RC", str(rc))
    assert era5.has_credentials()


def test_era5_fake_client_downloads_once(tmp_path, monkeypatch):
    monkeypatch.setattr(era5, "raw_dir", lambda source: tmp_path / source)
    monkeypatch.setattr(era5, "area", lambda city: [1.0, 2.0, 0.0, 3.0])
    asked = []

    class Client:
        def retrieve(self, dataset, request, target):
            asked.append((dataset, request["variable"][0]))
            Path(target).write_bytes(b"\x89HDF")

    era5.acquire("x", client=Client())
    assert len(asked) == 16 and asked[0][0] == "reanalysis-era5-land"
    assert len(era5.cached("x")) == 16
    era5.acquire("x", client=Client())
    assert len(asked) == 16                                 # cached files are not asked again


# ---------- Infrared.city ----------

def test_infrared_preflight_without_anything(tmp_path, monkeypatch):
    monkeypatch.delenv("INFRARED_API_KEY", raising=False)
    steps = infrared.preflight(permission_path=tmp_path / "p.yml", areas_path=tmp_path / "a.geojson")
    assert [s[0] for s in steps] == ["api key", "written permission", "sample areas", "simulation"]
    assert not any(ok for _, ok, _ in steps)


def test_infrared_health_and_permission(tmp_path, monkeypatch):
    monkeypatch.setenv("INFRARED_API_KEY", "k")
    seen = []

    def opener(request, timeout):
        seen.append((request.full_url, request.get_header("X-api-key")))
        return _Response(b"{}")

    perm = tmp_path / "p.yml"
    perm.write_text("granted: true\ndate: 2026-12-10\nreference: email from the company\n")
    steps = dict((s, ok) for s, ok, _ in infrared.preflight(opener=opener, permission_path=perm, areas_path=tmp_path / "a.geojson"))
    assert seen == [("https://api.infrared.city/v2/health", "k")]
    assert steps["health"] and steps["written permission"] and not steps["sample areas"] and not steps["simulation"]
    perm.write_text("granted: true\n")
    assert not infrared.permission_granted(perm)[0]
