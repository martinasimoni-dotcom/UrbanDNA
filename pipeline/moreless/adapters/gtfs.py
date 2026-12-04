"""Adapter G09 — GTFS Schedule feeds, city by city.

Feed URLs come from the catalogue entries read on 2026-11-26 (Mobility Database, Transitous, the World Bank
catalogue) or from the operator's own page or directory listing; none is built by convention. Each feed carries
its status: official, unofficial (a third party's feed, with its licence), historical (calendar expired), or
needs a key (an account the project owner has to create; the adapter is ready and reads the key from the
environment, never from a file in git).
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from ..paths import raw_dir
from .base import USER_AGENT, GapError

SOURCE_ID = "src-G09-gtfs-standard"

FEEDS: dict[str, list[dict[str, Any]]] = {
    "rotterdam": [{"name": "OVapi national feed (includes RET)", "url": "https://gtfs.ovapi.nl/nl/gtfs-nl.zip",
                   "catalogue": "https://gtfs.ovapi.nl/", "status": "official",
                   "licence": "OVapi README: 'You are free to use this data, but there is no service level agreement (best-effort)'; no licence name"}],
    "barcelona": [
        {"name": "TMB metro and bus", "url": "https://api.tmb.cat/v1/static/datasets/gtfs.zip", "catalogue": "https://mobilitydatabase.org/feeds/gtfs/mdb-2359",
         "status": "needs_key", "key_env": ("TMB_APP_ID", "TMB_APP_KEY"), "licence": "not stated (developer.tmb.cat)"},
        {"name": "FGC (partial network)", "url": "https://www.fgc.cat/google/google_transit.zip", "catalogue": "https://mobilitydatabase.org/feeds/gtfs/mdb-1856",
         "status": "official_partial", "licence": "FGC open data portal (dadesobertes.fgc.cat), licence not named on the catalogue"},
        {"name": "Renfe Cercanias/Rodalies (partial network)", "url": "https://ssl.renfe.com/ftransit/Fichero_CER_FOMENTO/fomento_transit.zip",
         "catalogue": "https://mobilitydatabase.org/feeds/gtfs/mdb-2653", "status": "official_partial", "licence": "Renfe data portal, licence not read"},
    ],
    "krakow": [{"name": "ZTP buses", "url": "https://gtfs.ztp.krakow.pl/GTFS_KRK_A.zip", "catalogue": "https://gtfs.ztp.krakow.pl/", "status": "official", "licence": "not stated"},
               {"name": "ZTP trams", "url": "https://gtfs.ztp.krakow.pl/GTFS_KRK_T.zip", "catalogue": "https://gtfs.ztp.krakow.pl/", "status": "official", "licence": "not stated"},
               {"name": "ZTP mobile (M)", "url": "https://gtfs.ztp.krakow.pl/GTFS_KRK_M.zip", "catalogue": "https://gtfs.ztp.krakow.pl/", "status": "official", "licence": "not stated"}],
    "sao-paulo": [{"name": "SPTrans buses", "url": "https://www.sptrans.com.br/umbraco/Surface/PerfilDesenvolvedor/BaixarGTFS?memberName=sptrans",
                   "catalogue": "https://www.sptrans.com.br/desenvolvedores/", "status": "needs_key", "key_env": ("SPTRANS_LOGIN", "SPTRANS_PASSWORD"),
                   "licence": "CC BY 4.0 according to the Transitous aggregator, not stated by SPTrans"}],
    "singapore": [{"name": "Singapore GTFS 2026 (third party, from LTA DataMall)", "url": "https://github.com/thecrapone/singapore-gtfs-2026/raw/main/singapore-gtfs.zip",
                   "catalogue": "https://mobilitydatabase.org/feeds/gtfs/mdb-3051", "status": "unofficial",
                   "licence": "README: 'Data is derived from LTA DataMall under the Singapore Open Data Licence'",
                   "note": "MRT timetables are synthetic in this feed (the README: 'typical frequencies are used'); only bus services, derived from LTA DataMall, are used",
                   "route_types": [3], "replaced_by": "LTA DataMall buses (derived GTFS)"},
                  {"name": "LTA DataMall buses (derived GTFS)", "url": "https://datamall2.mytransport.sg/ltaodataservice/", "catalogue": "https://datamall.lta.gov.sg/",
                   "status": "official", "derived": "lta_datamall", "key_env": ("LTA_ACCOUNT_KEY",),
                   "licence": "Singapore Open Data Licence version 1.0",
                   "flags": ["derived_gtfs_from_lta_datamall", "headway_midpoint_of_lta_dispatch_range", "lta_snapshot_week", "buses_only_no_mrt"]}],
    "tirana": [{"name": "Municipality of Tirana", "url": "https://pt.tirana.al/gtfs/gtfs.zip", "catalogue": "https://transitous.org/sources", "status": "official",
                "licence": "CC BY-SA 4.0 according to Transitous"}],
    "skopje": [{"name": "JSP Skopje", "url": "https://www.modeshift.app/api/v1/9814b106-2afe-47c8-919b-bdec6a5e521e/transport/gtfs/gtfs.zip",
                "catalogue": "https://mobilitydatabase.org/feeds/gtfs/mdb-3045", "status": "official", "licence": "not stated"}],
    "zagreb": [{"name": "ZET trams and buses", "url": "https://zet.hr/gtfs-scheduled/latest", "catalogue": "https://www.zet.hr/odredbe/datoteke-u-gtfs-formatu/669",
                "status": "official", "licence": "Otvorena dozvola / Open Licence – The Republic of Croatia (ZET page)"}],
    "bogota": [{"name": "TransMilenio and SITP", "url": "https://storage.googleapis.com/gtfs-estaticos/GTFS_20260929.zip", "catalogue": "https://transitous.org/sources",
                "status": "official", "licence": "CC BY 4.0 according to the World Bank catalogue"}],
    "nairobi": [{"name": "Digital Matatus (historical)", "url": "https://gitlab.com/digitaltransport/data/africa/nairobi/-/raw/master/Data/GTFS.zip?inline=false",
                 "catalogue": "https://mobilitydatabase.org/feeds/gtfs/mdb-1815", "status": "historical", "licence": "not stated"}],
    "jakarta": [{"name": "TransJakarta", "url": "https://gtfs.transjakarta.co.id/files/file_gtfs.zip", "catalogue": "https://mobilitydatabase.org/feeds/gtfs/mdb-1909",
                 "status": "official", "licence": "not stated; an OSM community thread says to check permission"}],
}


def _target(city_id: str, feed: dict[str, Any]) -> Path:
    slug = feed["name"].lower().replace(" ", "-").replace("/", "-").replace("(", "").replace(")", "")[:40]
    return raw_dir(SOURCE_ID) / city_id / f"{slug}.zip"


def cached(city_id: str) -> list[tuple[dict[str, Any], Path]]:
    out = []
    for feed in FEEDS.get(city_id, []):
        path = _target(city_id, feed)
        if path.exists():
            out.append((feed, path))
    return out


def _download(url: str, target: Path, headers: dict[str, str] | None = None) -> dict[str, Any]:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **(headers or {})})
    sha, size = hashlib.sha256(), 0
    target.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(request, timeout=300) as response, target.open("wb") as handle:
        while chunk := response.read(4 * 1024 * 1024):
            handle.write(chunk)
            sha.update(chunk)
            size += len(chunk)
    with target.open("rb") as handle:
        if handle.read(2) != b"PK":
            target.unlink(missing_ok=True)
            raise GapError(SOURCE_ID, "download_failed", f"{url} did not return a zip file")
    return {"bytes": size, "sha256": sha.hexdigest()}


def usable(city_id: str) -> list[tuple[dict[str, Any], Path]]:
    """Cached feeds the indicators may read: no keyed placeholder, and no feed replaced by another cached one."""
    feeds = [(f, p) for f, p in cached(city_id) if f["status"] != "needs_key"]
    names = {f["name"] for f, _ in feeds}
    return [(f, p) for f, p in feeds if f.get("replaced_by") not in names]


def import_manual(city_id: str, zip_path: str | Path) -> dict[str, Any]:
    """Copy a feed downloaded by hand (SPTrans: only after logging in on the developer site) into the cache."""
    feed = next((f for f in FEEDS.get(city_id, []) if f["status"] == "needs_key"), None)
    if feed is None:
        raise GapError(SOURCE_ID, "not_sourced", f"{city_id}: no feed that needs an account")
    data = Path(zip_path).read_bytes()
    if data[:2] != b"PK":
        raise GapError(SOURCE_ID, "download_failed", f"{zip_path} is not a zip file")
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        names = {n.split("/")[-1] for n in archive.namelist()}
    lacking = {"stops.txt", "trips.txt", "stop_times.txt", "routes.txt"} - names
    if lacking:
        raise GapError(SOURCE_ID, "download_failed", f"{zip_path} lacks {sorted(lacking)}: not a GTFS feed")
    target = _target(city_id, feed)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    entry = {"city": city_id, "name": feed["name"], "url": feed["url"], "imported_from": str(zip_path), "bytes": len(data),
             "sha256": hashlib.sha256(data).hexdigest(), "downloaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "result": "ok (manual download)", "licence": feed["licence"]}
    (target.parent / "manual_import.json").write_text(json.dumps(entry, indent=1), encoding="utf-8")
    return entry


def key_url(feed: dict[str, Any]) -> tuple[str, dict[str, str]] | None:
    """URL and headers for a feed that needs an account, with the keys read from the environment, or None."""
    names = feed.get("key_env", ())
    values = [os.environ.get(name) for name in names]
    if not names or not all(values):
        return None
    if names == ("TMB_APP_ID", "TMB_APP_KEY"):
        return f"{feed['url']}?app_id={values[0]}&app_key={values[1]}", {}
    if names == ("LTA_ACCOUNT_KEY",):
        return feed["url"], {"AccountKey": values[0]}
    return None   # SPTrans: a login session on the developer site; see docs/ACCOUNTS.md


def acquire(city_id: str, progress: Callable[[str], None] | None = None, only: str | None = None) -> list[dict[str, Any]]:
    """Download the city's feeds; `only` limits the run to the feeds whose name starts with it (the keyed ones)."""
    done = []
    for feed in FEEDS.get(city_id, []):
        if only and not feed["name"].startswith(only):
            continue
        target = _target(city_id, feed)
        entry = {"city": city_id, **{k: v for k, v in feed.items() if k != "key_env"}, "path": str(target)}
        if feed.get("derived") == "lta_datamall":
            from . import lta_datamall
            if not os.environ.get("LTA_ACCOUNT_KEY"):
                entry["result"] = "skipped: needs an account key (LTA_ACCOUNT_KEY)"
                done.append(entry)
                continue
            try:
                lta_datamall.acquire(progress)
                entry.update(lta_datamall.build_feed(target), result="ok")
            except Exception as error:
                entry["result"] = f"failed: {str(error)[:200]}"
            done.append(entry)
            continue
        if feed["status"] == "needs_key":
            resolved = key_url(feed)
            if resolved is None or feed["url"].endswith("ltaodataservice/"):
                entry["result"] = "skipped: needs an account key (" + ", ".join(feed.get("key_env", ())) + ")"
                done.append(entry)
                if progress:
                    progress(f"{city_id}: {feed['name']}: needs a key, skipped")
                continue
            url, headers = resolved
        else:
            url, headers = feed["url"], {}
        try:
            info = _download(url, target, headers)
            entry.update(info, downloaded_at=datetime.now(timezone.utc).isoformat(timespec="seconds"), result="ok")
            if progress:
                progress(f"{city_id}: {feed['name']}  {info['bytes']:,} B  {info['sha256'][:12]}")
        except Exception as error:  # a feed that does not answer is recorded and the others go on
            entry["result"] = f"failed: {str(error)[:200]}"
            if progress:
                progress(f"{city_id}: {feed['name']} FAILED {str(error)[:100]}")
        done.append(entry)
    report = raw_dir(SOURCE_ID) / city_id / ("download_report.json" if not only else f"download_report_{only.split()[0].lower()}.json")
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps(done, indent=1), encoding="utf-8")
    return done
