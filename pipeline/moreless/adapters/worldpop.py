"""Adapter G07 — WorldPop Global2 R2025A, 2020, 100 m, constrained: total population and population under 18.

One country file each, names read from the open directory listings of data.worldpop.org (the server does not
answer range requests, so whole files are downloaded). Licence: CC BY 4.0 ("WorldPop datasets are licensed under
the Creative Commons Attribution 4.0 International License"). The release statement calls R2025A an alpha version.
"""

from __future__ import annotations

import hashlib
import re
import urllib.request
from pathlib import Path
from typing import Any, Callable

from ..paths import raw_dir
from .base import USER_AGENT, GapError, http_get

SOURCE_ID = "src-G07-worldpop"
COUNTRY = {"rotterdam": "NLD", "barcelona": "ESP", "krakow": "POL", "sao-paulo": "BRA", "singapore": "SGP", "tirana": "ALB",
           "skopje": "MKD", "zagreb": "HRV", "bogota": "COL", "nairobi": "KEN", "jakarta": "IDN"}
FOLDERS = {
    "pop": "https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2020/{iso}/v1/100m/constrained/",
    "under18": "https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/2020/{iso}/v1/100m/constrained_U18/",
}
PATTERNS = {"pop": r"{iso3}_pop_2020_CN_100m_R2025A_v1\.tif", "under18": r"{iso3}_T_Under_18_2020_CN_100m_R2025A_v1\.tif"}


def resolve(city_id: str, kind: str) -> str:
    iso = COUNTRY[city_id]
    folder = FOLDERS[kind].format(iso=iso)
    page, _ = http_get(folder, source_id=SOURCE_ID)
    found = re.search(r'href="(' + PATTERNS[kind].format(iso3=iso.lower()) + ')"', page.decode("utf-8", "replace"))
    if not found:
        raise GapError(SOURCE_ID, "not_sourced", f"no {kind} file in {folder}")
    return folder + found.group(1)


def cached(city_id: str, kind: str) -> Path | None:
    iso = COUNTRY[city_id].lower()
    name = re.sub(r"\\", "", PATTERNS[kind].format(iso3=iso))
    path = raw_dir(SOURCE_ID) / name
    return path if path.exists() else None


def acquire(city_id: str, progress: Callable[[str], None] | None = None) -> list[dict[str, Any]]:
    out = []
    for kind in FOLDERS:
        if cached(city_id, kind):
            out.append({"city": city_id, "kind": kind, "from_cache": True})
            continue
        url = resolve(city_id, kind)
        target = raw_dir(SOURCE_ID) / url.rsplit("/", 1)[1]
        target.parent.mkdir(parents=True, exist_ok=True)
        sha, size = hashlib.sha256(), 0
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(request, timeout=300) as response, target.open("wb") as handle:
            expected = int(response.headers.get("Content-Length") or 0)
            while chunk := response.read(4 * 1024 * 1024):
                handle.write(chunk)
                sha.update(chunk)
                size += len(chunk)
        if expected and size != expected:
            target.unlink(missing_ok=True)
            raise GapError(SOURCE_ID, "download_failed", f"{url}: {size} bytes, the server said {expected}")
        out.append({"city": city_id, "kind": kind, "url": url, "bytes": size, "sha256": sha.hexdigest()})
        if progress:
            progress(f"{city_id} {kind} {size:,} B {sha.hexdigest()[:12]}")
    return out
