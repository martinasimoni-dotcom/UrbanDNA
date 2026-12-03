"""Transit service from GTFS Schedule feeds. Scheduled service is a Proxy of the service actually run.

Service day: a Tuesday inside the feed's calendar (the first Tuesday on or after today for a current feed; the
first Tuesday of the calendar for an expired, historical one). Times after 24:00 are kept as such.

  T02  service frequency      departures per hour at a stop between 07:00 and 09:00; cell: the best stop of the
                              cell; city: median over the stops with service in the band
  T03  service span (hours)   last departure minus first departure of the service day; cell: the longest at a stop
                              of the cell; city: median over stops
  T04  access to the frequent residents (GHS-POP) of cells whose centre is within 500 m of a stop with at least
       network (%)            4 departures per hour 07-09. Straight-line distance, not network distance: it
                              overstates access (flagged)
  T07  accessible trips (%)   trips with wheelchair_accessible = 1 among trips with the field set (1 or 2) on the
                              service day; the known share is the coverage

A historical feed is published with its calendar as the period and the flag `historical_feed`: the comparison
refuses to compare it with current feeds (different periods). An unofficial feed is flagged `unofficial_feed`.
T05 (opportunities reachable by transit) needs multimodal routing with waits and transfers and is not computed.
"""

from __future__ import annotations

import csv
import io
import math
import zipfile
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from statistics import median
from typing import Any

import numpy as np
import shapely
from pyproj import Transformer

from ..adapters import gtfs
from ..geometry import aoi as aoi_module
from . import population as population_module
from . import store

BUNDLE = "transit"
BAND = (7 * 3600, 9 * 3600)
FREQUENT_PER_HOUR = 4.0
ACCESS_M = 500.0


def _rows(archive: zipfile.ZipFile, name: str):
    names = {n.split("/")[-1]: n for n in archive.namelist()}
    if name not in names:
        return
    with archive.open(names[name]) as raw:
        text = io.TextIOWrapper(raw, encoding="utf-8-sig", newline="")
        reader = csv.reader(text)
        header = [h.strip().strip('"').lstrip("﻿") for h in next(reader, [])]
        for row in reader:
            yield {k: (v.strip() if isinstance(v, str) else v) for k, v in zip(header, row)}


def _seconds(value: str) -> int | None:
    try:
        h, m, s = value.strip().split(":")
        return int(h) * 3600 + int(m) * 60 + int(s)
    except (ValueError, AttributeError):
        return None


def _day(text: str) -> date:
    return datetime.strptime(text.strip(), "%Y%m%d").date()


def _service_day(archive: zipfile.ZipFile) -> tuple[date, set[str], tuple[date, date] | None]:
    calendar = list(_rows(archive, "calendar.txt"))
    exceptions = list(_rows(archive, "calendar_dates.txt"))
    starts = [_day(r["start_date"]) for r in calendar] + [_day(r["date"]) for r in exceptions]
    ends = [_day(r["end_date"]) for r in calendar] + [_day(r["date"]) for r in exceptions]
    if not starts:
        raise ValueError("no calendar")
    span = (min(starts), max(ends))
    today = datetime.now(timezone.utc).date()
    current = span[0] <= today <= span[1]
    start = today if current else span[0]
    best: tuple[date, set[str]] | None = None
    for k in range(0, 42):
        day = start + timedelta(days=k)
        if day.weekday() != 1 or day > span[1]:
            continue
        services = {r["service_id"] for r in calendar if r.get("tuesday") == "1" and _day(r["start_date"]) <= day <= _day(r["end_date"])}
        for r in exceptions:
            if _day(r["date"]) == day:
                (services.add if r["exception_type"] == "1" else services.discard)(r["service_id"])
        if services and (best is None or len(services) > len(best[1])):
            best = (day, services)
            break
    if best is None:
        raise ValueError("no Tuesday with service in the calendar")
    return best[0], best[1], span


def compute(city_id: str) -> dict[str, Any] | None:
    feeds = [(f, p) for f, p in gtfs.cached(city_id) if f["status"] != "needs_key"]
    if not feeds:
        return None
    landcover = store.load(city_id, "landcover")
    aoi = aoi_module.load(city_id)
    size = landcover["grid"]["size_m"]
    cells = set(landcover["series"]["G01"])
    to_local = Transformer.from_crs("EPSG:4326", aoi.analysis_crs, always_xy=True)
    polygon = aoi.analysis_geometry
    shapely.prepare(polygon)
    west, south, east, north = aoi.bbox_wgs84

    stop_xy: dict[str, tuple[float, float]] = {}
    band: dict[str, int] = defaultdict(int)
    first: dict[str, int] = {}
    last: dict[str, int] = {}
    trips_known = trips_yes = trips_all = 0
    periods, flags, used = [], set(), []
    for feed, path in feeds:
        with zipfile.ZipFile(path) as archive:
            try:
                day, services, span = _service_day(archive)
            except ValueError as error:
                used.append({"feed": feed["name"], "skipped": str(error)})
                continue
            if feed["status"] == "historical":
                flags.add("historical_feed")
            if feed["status"] == "unofficial":
                flags.add("unofficial_feed")
            if feed["status"] == "official_partial":
                flags.add("partial_network_feeds_only")
            allowed_types = set(feed.get("route_types", [])) or None
            routes = {r["route_id"]: int(r.get("route_type") or 3) for r in _rows(archive, "routes.txt")}
            prefix = f"{len(used)}:"
            local_stops: dict[str, tuple[float, float]] = {}
            for r in _rows(archive, "stops.txt"):
                try:
                    lon, lat = float(r["stop_lon"]), float(r["stop_lat"])
                except (KeyError, ValueError):
                    continue
                if west - 0.01 <= lon <= east + 0.01 and south - 0.01 <= lat <= north + 0.01:
                    local_stops[r["stop_id"]] = to_local.transform(lon, lat)
            trips: dict[str, str] = {}
            for r in _rows(archive, "trips.txt"):
                if r["service_id"] not in services:
                    continue
                if allowed_types and routes.get(r["route_id"], 3) not in allowed_types:
                    continue
                trips[r["trip_id"]] = r.get("wheelchair_accessible", "")
            headways: dict[str, list[tuple[int, int, int]]] = defaultdict(list)
            for r in _rows(archive, "frequencies.txt"):
                if r["trip_id"] in trips:
                    s, e = _seconds(r["start_time"]), _seconds(r["end_time"])
                    if s is not None and e is not None and int(r["headway_secs"]) > 0:
                        headways[r["trip_id"]].append((s, e, int(r["headway_secs"])))
            serving: set[str] = set()
            trip_first: dict[str, int] = {}
            for r in _rows(archive, "stop_times.txt"):
                trip = r["trip_id"]
                stop = r["stop_id"]
                if trip not in trips or stop not in local_stops:
                    continue
                t = _seconds(r.get("departure_time") or r.get("arrival_time") or "")
                if t is None:
                    continue
                serving.add(trip)
                key = prefix + stop
                stop_xy[key] = local_stops[stop]
                times = [t]
                if trip in headways:   # a frequency-based trip: the stop's offset from the trip's first stop, every headway
                    offset = t - trip_first.setdefault(trip, t)
                    times = []
                    for s, e, h in headways[trip]:
                        times.extend(range(s + offset, e + offset, h))
                for tt in times:
                    if BAND[0] <= tt < BAND[1]:
                        band[key] += 1
                    first[key] = min(first.get(key, tt), tt)
                    last[key] = max(last.get(key, tt), tt)
            for trip in serving:
                trips_all += 1
                value = trips[trip]
                if value in ("1", "2"):
                    trips_known += 1
                    trips_yes += value == "1"
            periods.append(f"{span[0]:%Y-%m-%d}/{span[1]:%Y-%m-%d}")
            used.append({"feed": feed["name"], "status": feed["status"], "service_day": f"{day:%Y-%m-%d}",
                         "calendar": periods[-1], "trips_on_day": len(serving), "licence": feed["licence"]})

    if not stop_xy:
        return None
    keys = list(stop_xy)
    xy = np.array([stop_xy[k] for k in keys])
    inside = shapely.contains_xy(polygon, xy[:, 0], xy[:, 1])
    keys = [k for k, ok in zip(keys, inside) if ok]
    per_hour = {k: band.get(k, 0) / 2.0 for k in keys}
    span_h = {k: (last[k] - first[k]) / 3600.0 for k in keys if k in first}

    series = {"T02": {}, "T03": {}, "T04": {}}
    gaps = {"T02": {}, "T03": {}, "T04": {}}
    best_freq: dict[str, float] = {}
    best_span: dict[str, float] = {}
    for k in keys:
        x, y = stop_xy[k]
        cell = f"g{size}-{math.floor(x / size)}-{math.floor(y / size)}"
        best_freq[cell] = max(best_freq.get(cell, 0.0), per_hour[k])
        if k in span_h:
            best_span[cell] = max(best_span.get(cell, 0.0), span_h[k])
    frequent = np.array([stop_xy[k] for k in keys if per_hour[k] >= FREQUENT_PER_HOUR]) if keys else np.empty((0, 2))
    from scipy.spatial import cKDTree

    tree = cKDTree(frequent) if len(frequent) else None
    population = population_module.load(city_id)
    pop = population["cells"] if population else {}
    reached = total = 0.0
    for cell in cells:
        if cell in best_freq:
            series["T02"][cell] = {"v": round(best_freq[cell], 2), "c": 1.0, "n": 1, "d": 1, "p": 0}
            series["T03"][cell] = {"v": round(best_span.get(cell, 0.0), 2), "c": 1.0, "n": 1, "d": 1, "p": 0}
        else:
            gaps["T02"][cell] = gaps["T03"][cell] = "not_applicable"     # no mapped stop in the cell
        _, cx, cy = cell.split("-")
        centre = ((int(cx) + 0.5) * size, (int(cy) + 0.5) * size)
        ok = bool(tree is not None and tree.query(centre, distance_upper_bound=ACCESS_M)[0] <= ACCESS_M)
        series["T04"][cell] = {"v": 100.0 if ok else 0.0, "c": 1.0, "n": int(ok), "d": 1, "p": 0}
        people = pop.get(cell, 0.0)
        total += people
        reached += people if ok else 0.0
    for cell, reason in landcover["gaps"]["G01"].items():
        for key in series:
            gaps[key].setdefault(cell, reason)

    period = periods[0] if len(set(periods)) == 1 else " + ".join(sorted(set(periods)))
    if "historical_feed" not in flags:
        period = used[0]["service_day"][:4] if used and "service_day" in used[0] else period
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    base_flags = sorted(flags)

    def record(indicator_id: str, value: float, unit: str, extra: list[str], evidence: str = "proxy", coverage: float | None = None) -> dict[str, Any]:
        return {"city_id": city_id, "area_id": "city", "indicator_id": indicator_id, "subseries": None, "period": period,
                "value": value, "unit": unit, "evidence_type": evidence, "source_ids": [gtfs.SOURCE_ID],
                "source_period": " + ".join(sorted(set(periods))), "native_support": "point", "native_resolution_m": None,
                "aggregation_method": "gtfs_schedule_service_day", "coverage_fraction": coverage, "sample_n": len(keys),
                "numerator": None, "denominator": None, "missing_reason": None, "method_version": "1.0.0",
                "computed_at": now, "release_id": "draft", "qa_flags": base_flags + extra}

    served = [v for v in per_hour.values() if v > 0]
    records = []
    if served:
        records.append(record("T02", float(median(served)), "departures/h", ["median_over_stops_served_07_09"]))
    if span_h:
        records.append(record("T03", float(median(span_h.values())), "hours", ["median_span_over_stops"]))
    if total:
        records.append(record("T04", 100.0 * reached / total, "%", ["straight_line_500_m_not_network_distance", "frequent_is_4_departures_per_hour_07_09"]))
    if trips_known:
        records.append(record("T07", 100.0 * trips_yes / trips_known, "% and coverage", ["wheelchair_accessible_field", "unknown_is_not_no"], "observed",
                              round(trips_known / trips_all, 4) if trips_all else None))
    return {"city_id": city_id, "merge_into": "landcover", "indicator_ids": ["T02", "T03", "T04"], "city_records": records,
            "series": series, "gaps": gaps, "qa": {"feeds": used, "stops_in_perimeter": len(keys)},
            "lineage": [{"source_id": gtfs.SOURCE_ID, "evidence_type": "proxy", "resource_url": f["url"]} for f, _ in feeds]}


def build_all(cities: list[str]) -> list[str]:
    done = []
    for city_id in cities:
        bundle = compute(city_id)
        if bundle is not None:
            store.save(city_id, BUNDLE, bundle)
            done.append(city_id)
    return done
