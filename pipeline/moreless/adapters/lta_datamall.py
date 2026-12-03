"""Adapter — LTA DataMall (Singapore), official bus data, turned into a GTFS-shaped file for the transit indicators.

Read from the LTA DataMall API User Guide, version 6.11 (30 Oct 2026):
  URL https://datamall2.mytransport.sg/ltaodataservice/BusStops     (BusStopCode, Latitude, Longitude, ...)
      https://datamall2.mytransport.sg/ltaodataservice/BusServices  (ServiceNo, Direction, OriginCode,
          AM_Peak_Freq 0630H-0830H, AM_Offpeak_Freq 0831H-1659H, PM_Peak_Freq 1700H-1900H, PM_Offpeak_Freq after
          1900H, each a "range in minutes" such as "14-17")
      https://datamall2.mytransport.sg/ltaodataservice/BusRoutes    (ServiceNo, Direction, StopSequence,
          BusStopCode, WD_FirstBus, WD_LastBus as HHMM)
  "Enter your AccountKey under Headers"; "each URL call returns only a max of 500 records", next pages with $skip.
Licence: Singapore Open Data Licence version 1.0 (attribution notice with a link to the licence).

The key is read from the environment variable LTA_ACCOUNT_KEY, never from a file in git.

What the derived feed contains, and what it does not:
  - stops, services and the order of stops are LTA's own;
  - each stop's time on the trip is LTA's weekday FIRST-BUS time at that stop (WD_FirstBus), so the offsets
    between stops are real scheduled offsets of the first trip;
  - departures are generated from the dispatch frequency bands with the MIDPOINT of each published range
    (e.g. 14-17 min -> 15.5 min): a Proxy, flagged `headway_midpoint_of_lta_dispatch_range`;
  - the service runs from the first bus to the last bus at the origin (WD_FirstBus, WD_LastBus);
  - the calendar is the week of the download (LTA publishes no calendar): flagged `lta_snapshot_week`;
  - no wheelchair field (T07 is not computed from it); MRT/LRT are not in these datasets.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import urllib.request
import zipfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

from ..paths import raw_dir
from .base import USER_AGENT, GapError

SOURCE_ID = "src-G09-gtfs-standard"
BASE = "https://datamall2.mytransport.sg/ltaodataservice/"
DATASETS = ("BusStops", "BusServices", "BusRoutes")
PAGE = 500
KEY_ENV = "LTA_ACCOUNT_KEY"
LICENCE = "Singapore Open Data Licence version 1.0 (https://datamall.lta.gov.sg/content/datamall/en/SingaporeOpenDataLicence.html)"
# frequency bands of BusServices, from the guide: (field, start, end); the last band ends at the last bus
BANDS = (("AM_Peak_Freq", "06:30", "08:31"), ("AM_Offpeak_Freq", "08:31", "17:00"),
         ("PM_Peak_Freq", "17:00", "19:00"), ("PM_Offpeak_Freq", "19:00", None))


def folder() -> Path:
    return raw_dir(SOURCE_ID) / "singapore" / "lta-datamall"


def _fetch(dataset: str, key: str, opener: Callable[..., Any] = urllib.request.urlopen) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    skip = 0
    while True:
        url = BASE + dataset + (f"?$skip={skip}" if skip else "")
        request = urllib.request.Request(url, headers={"AccountKey": key, "accept": "application/json", "User-Agent": USER_AGENT})
        with opener(request, timeout=120) as response:
            payload = json.loads(response.read().decode("utf-8"))
        page = payload.get("value")
        if not isinstance(page, list):
            raise GapError(SOURCE_ID, "download_failed", f"{dataset}: no 'value' list in the answer")
        rows.extend(page)
        if len(page) < PAGE:
            return rows
        skip += PAGE


def acquire(progress: Callable[[str], None] | None = None, opener: Callable[..., Any] = urllib.request.urlopen) -> dict[str, Any]:
    key = os.environ.get(KEY_ENV)
    if not key:
        raise GapError(SOURCE_ID, "access_blocked", f"LTA DataMall needs an account key in the environment variable {KEY_ENV} (docs/ACCOUNTS.md)")
    target = folder()
    target.mkdir(parents=True, exist_ok=True)
    report: dict[str, Any] = {"downloaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "licence": LICENCE, "files": {}}
    for dataset in DATASETS:
        rows = _fetch(dataset, key, opener)
        data = json.dumps(rows, ensure_ascii=False).encode("utf-8")
        (target / f"{dataset}.json").write_bytes(data)
        report["files"][dataset] = {"url": BASE + dataset, "records": len(rows), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        if progress:
            progress(f"LTA {dataset}: {len(rows):,} records")
    (target / "download_report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    return report


def headway_minutes(text: Any) -> float | None:
    """Midpoint of a published range ("14-17" -> 15.5); a single number as it is; "-", "" or 0 -> no service."""
    value = str(text or "").strip()
    if not value or value == "-":
        return None
    parts = [p for p in value.replace("–", "-").split("-") if p.strip()]
    try:
        numbers = [float(p) for p in parts]
    except ValueError:
        return None
    if not numbers or max(numbers) <= 0:
        return None
    return sum(numbers) / len(numbers)


def _hhmm(text: Any) -> int | None:
    value = str(text or "").strip()
    if len(value) != 4 or not value.isdigit():
        return None
    return int(value[:2]) * 3600 + int(value[2:]) * 60


def _clock(seconds: int) -> str:
    return f"{seconds // 3600:02d}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}"


def to_gtfs(stops: list[dict], services: list[dict], routes: list[dict], snapshot: date) -> tuple[bytes, dict[str, Any]]:
    """Build the GTFS-shaped zip described in the module docstring. Returns (zip bytes, counts)."""
    by_trip: dict[str, list[dict]] = {}
    for r in routes:
        by_trip.setdefault(f"{r['ServiceNo']}-{r['Direction']}", []).append(r)
    service_of = {f"{s['ServiceNo']}-{s['Direction']}": s for s in services}
    out_stops = [(str(s["BusStopCode"]), float(s["Latitude"]), float(s["Longitude"])) for s in stops
                 if s.get("Latitude") not in (None, "") and s.get("Longitude") not in (None, "")]
    known = {s[0] for s in out_stops}
    trips, stop_times, frequencies = [], [], []
    skipped = 0
    for trip_id, rows in sorted(by_trip.items()):
        service = service_of.get(trip_id)
        rows = sorted(rows, key=lambda r: int(r["StopSequence"]))
        timed = []
        previous = None
        for r in rows:
            t = _hhmm(r.get("WD_FirstBus"))
            if t is None or str(r["BusStopCode"]) not in known:
                continue
            while previous is not None and t < previous:     # past midnight
                t += 24 * 3600
            timed.append((str(r["BusStopCode"]), t))
            previous = t
        if service is None or len(timed) < 2:
            skipped += 1
            continue
        start = timed[0][1]
        last = _hhmm(rows[0].get("WD_LastBus"))
        if last is None:
            skipped += 1
            continue
        while last < start:
            last += 24 * 3600
        bands = []
        for field, s, e in BANDS:
            h = headway_minutes(service.get(field))
            if h is None:
                continue
            bs = max(_seconds_of(s), start)
            be = min(_seconds_of(e), last + 1) if e else last + 1
            if be > bs:
                bands.append((bs, be, int(round(h * 60))))
        if not bands:
            skipped += 1
            continue
        trips.append((str(service["ServiceNo"]), trip_id))
        for k, (stop, t) in enumerate(timed, start=1):
            stop_times.append((trip_id, _clock(t), _clock(t), stop, k))
        frequencies.extend((trip_id, _clock(bs), _clock(be), h) for bs, be, h in bands)

    def table(header: list[str], rows: list[tuple]) -> str:
        buffer = io.StringIO()
        writer = csv.writer(buffer, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)
        return buffer.getvalue()

    end = snapshot + timedelta(days=6)
    files = {
        "agency.txt": table(["agency_id", "agency_name", "agency_url", "agency_timezone"],
                            [("LTA", "Land Transport Authority (DataMall, derived)", "https://datamall.lta.gov.sg/", "Asia/Singapore")]),
        "stops.txt": table(["stop_id", "stop_name", "stop_lat", "stop_lon"], [(c, c, lat, lon) for c, lat, lon in out_stops]),
        "routes.txt": table(["route_id", "agency_id", "route_short_name", "route_type"], sorted({(no, "LTA", no, 3) for no, _ in trips})),
        "trips.txt": table(["route_id", "service_id", "trip_id"], [(no, "WD", trip) for no, trip in trips]),
        "calendar.txt": table(["service_id", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "start_date", "end_date"],
                              [("WD", 1, 1, 1, 1, 1, 0, 0, f"{snapshot:%Y%m%d}", f"{end:%Y%m%d}")]),
        "stop_times.txt": table(["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence"], stop_times),
        "frequencies.txt": table(["trip_id", "start_time", "end_time", "headway_secs"], frequencies),
    }
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, text in files.items():
            archive.writestr(name, text)
    return buffer.getvalue(), {"stops": len(out_stops), "trips": len(trips), "skipped_trips": skipped, "frequency_rows": len(frequencies)}


def _seconds_of(clock: str) -> int:
    h, m = clock.split(":")
    return int(h) * 3600 + int(m) * 60


def build_feed(target: Path) -> dict[str, Any]:
    """Turn the cached LTA JSON files into the derived zip at `target` (the GTFS adapter's path for the feed)."""
    src = folder()
    missing = [d for d in DATASETS if not (src / f"{d}.json").exists()]
    if missing:
        raise GapError(SOURCE_ID, "not_sourced", f"LTA files not downloaded: {', '.join(missing)}")
    report = json.loads((src / "download_report.json").read_text(encoding="utf-8"))
    snapshot = datetime.fromisoformat(report["downloaded_at"]).date()
    load = lambda name: json.loads((src / f"{name}.json").read_text(encoding="utf-8"))
    data, counts = to_gtfs(load("BusStops"), load("BusServices"), load("BusRoutes"), snapshot)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return {**counts, "snapshot": f"{snapshot}", "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
