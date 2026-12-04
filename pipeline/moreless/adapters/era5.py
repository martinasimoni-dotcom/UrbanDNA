"""Adapter G06 — ERA5-Land hourly (Copernicus Climate Data Store), 2 m temperature and total precipitation.

Read on the CDS pages (https://cds.climate.copernicus.eu/how-to-api, the dataset page reanalysis-era5-land):
  - "copy the code displayed below to the file $HOME/.cdsapirc": two lines, `url: https://cds.climate.copernicus.eu/api`
    and `key: <PERSONAL-ACCESS-TOKEN>`; on Windows the file is %USERPROFILE%\\.cdsapirc; `pip install "cdsapi>=0.7.7"`;
  - "One must agree to the Terms of Use of a dataset before downloading any data out of it. This step must be done
    manually from the dataset page (at the bottom of the download form)";
  - requests go through `client.retrieve(dataset, request, target)`; the request keys used below (variable, year,
    month, day, time, data_format) are the ones of the page's example. `area` (North, West, South, East) and
    `download_format` are the keys of the CDS form; the CDS rejects a request it does not understand, so a wrong
    key fails loudly and nothing is published;
  - licence "CC-BY licence", DOI 10.24381/cds.e2161bac.

Requests are kept small (the CDS has a cost limit per request): temperature one quarter at a time (all hours),
precipitation one year at a time at 00:00 only. In ERA5-Land precipitation is accumulated from 00 UTC, so the
00 UTC value of day D+1 is the total of day D (ECMWF ERA5-Land documentation,
https://confluence.ecmwf.int/display/CKB/ERA5-Land%3A+data+documentation): one value a day, never overlapping
accumulations summed.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from ..geometry import aoi as aoi_module
from ..paths import raw_dir
from .base import GapError

SOURCE_ID = "src-G06-era5-land"
DATASET = "reanalysis-era5-land"
YEARS = (2023, 2024, 2025)
QUARTERS = (("01", "02", "03"), ("04", "05", "06"), ("07", "08", "09"), ("10", "11", "12"))
DAYS = [f"{d:02d}" for d in range(1, 32)]
HOURS = [f"{h:02d}:00" for h in range(24)]
PAD_DEG = 0.1


def rc_file() -> Path:
    return Path(os.environ.get("CDSAPI_RC") or Path.home() / ".cdsapirc")


def has_credentials() -> bool:
    if os.environ.get("CDSAPI_URL") and os.environ.get("CDSAPI_KEY"):
        return True
    path = rc_file()
    if not path.exists():
        return False
    text = path.read_text(encoding="utf-8", errors="replace")
    return "url:" in text and "key:" in text


def area(city_id: str) -> list[float]:
    west, south, east, north = aoi_module.load(city_id).bbox_wgs84
    return [round(north + PAD_DEG, 2), round(west - PAD_DEG, 2), round(south - PAD_DEG, 2), round(east + PAD_DEG, 2)]


def requests_for(city_id: str, box: list[float] | None = None) -> list[tuple[str, dict[str, Any]]]:
    """(file name, request) pairs for one city: 12 temperature quarters and 3 precipitation years."""
    box = box or area(city_id)
    out = []
    for year in YEARS:
        for q, months in enumerate(QUARTERS, start=1):
            out.append((f"{city_id}-t2m-{year}-q{q}.nc", {
                "variable": ["2m_temperature"], "year": [str(year)], "month": list(months), "day": DAYS, "time": HOURS,
                "data_format": "netcdf", "download_format": "unarchived", "area": box}))
        # 00 UTC of 2 Jan .. 1 Jan next year = daily totals of the year; the next year's 1 January is asked separately
        out.append((f"{city_id}-tp-{year}.nc", {
            "variable": ["total_precipitation"], "year": [str(year)], "month": [f"{m:02d}" for m in range(1, 13)], "day": DAYS,
            "time": ["00:00"], "data_format": "netcdf", "download_format": "unarchived", "area": box}))
    out.append((f"{city_id}-tp-{YEARS[-1] + 1}-01-01.nc", {
        "variable": ["total_precipitation"], "year": [str(YEARS[-1] + 1)], "month": ["01"], "day": ["01"], "time": ["00:00"],
        "data_format": "netcdf", "download_format": "unarchived", "area": box}))
    return out


def folder(city_id: str) -> Path:
    return raw_dir(SOURCE_ID) / city_id


def acquire(city_id: str, progress: Callable[[str], None] | None = None, client: Any = None) -> list[dict[str, Any]]:
    if client is None:
        if not has_credentials():
            raise GapError(SOURCE_ID, "access_blocked", f"no CDS credentials: {rc_file()} is missing (docs/ACCOUNTS.md)")
        try:
            import cdsapi
        except ImportError as error:
            raise GapError(SOURCE_ID, "access_blocked", 'cdsapi is not installed: pip install "cdsapi>=0.7.7" h5py') from error
        client = cdsapi.Client()
    target = folder(city_id)
    target.mkdir(parents=True, exist_ok=True)
    done = []
    for name, request in requests_for(city_id):
        path = target / name
        if path.exists() and path.stat().st_size > 0:
            done.append({"file": name, "from_cache": True})
            continue
        client.retrieve(DATASET, request, str(path))
        entry = {"file": name, "bytes": path.stat().st_size, "request": request,
                 "downloaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        done.append(entry)
        if progress:
            progress(f"ERA5-Land {city_id} {name} {entry['bytes']:,} B")
    (target / "download_report.json").write_text(json.dumps(done, indent=1), encoding="utf-8")
    return done


def cached(city_id: str) -> list[Path]:
    """The files of a complete download, or [] when any is missing."""
    paths = [folder(city_id) / name for name, _ in requests_for(city_id, box=[0, 0, 0, 0])]
    return paths if all(p.exists() and p.stat().st_size > 0 for p in paths) else []
