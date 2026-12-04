"""Adapter G05 — OpenStreetMap regional extracts from Geofabrik (ODbL 1.0).

The file of each city is read from the region's own Geofabrik page, never built by convention: the page
lists `<region>-latest.osm.pbf` and its `.md5`. The MD5 published by Geofabrik is checked after the
download. Files are large (up to about 860 MB), so they are downloaded one at a time, streamed to disk.
"""

from __future__ import annotations

import hashlib
import json
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from ..paths import raw_dir
from .base import USER_AGENT, GapError, http_get

SOURCE_ID = "src-G05-osm"
LICENCE = "ODbL 1.0"

# City -> the Geofabrik page of the smallest region that holds it (pages read on 2026-11-25).
REGION_PAGES: dict[str, str] = {
    "rotterdam": "https://download.geofabrik.de/europe/netherlands/zuid-holland.html",
    "barcelona": "https://download.geofabrik.de/europe/spain/cataluna.html",
    "krakow": "https://download.geofabrik.de/europe/poland/malopolskie.html",
    "sao-paulo": "https://download.geofabrik.de/south-america/brazil/sudeste.html",
    "singapore": "https://download.geofabrik.de/asia/malaysia-singapore-brunei.html",
    "tirana": "https://download.geofabrik.de/europe/albania.html",
    "skopje": "https://download.geofabrik.de/europe/macedonia.html",
    "zagreb": "https://download.geofabrik.de/europe/croatia.html",
    "bogota": "https://download.geofabrik.de/south-america/colombia.html",
    "nairobi": "https://download.geofabrik.de/africa/kenya.html",
    "jakarta": "https://download.geofabrik.de/asia/indonesia/java.html",
}


def resolve(city_id: str) -> dict[str, str]:
    """The `-latest.osm.pbf` link and its `.md5` link, as written on the region page."""
    page = REGION_PAGES[city_id]
    html, _ = http_get(page, source_id=SOURCE_ID)
    text = html.decode("utf-8", "replace")
    found = re.search(r'href="([^"]*-latest\.osm\.pbf)"', text)
    if not found:
        raise GapError(SOURCE_ID, "download_failed", f"no -latest.osm.pbf link on {page}")
    url = urllib.request.urljoin(page, found.group(1))
    md5 = re.search(r'href="([^"]*-latest\.osm\.pbf\.md5)"', text)
    return {"page": page, "url": url, "md5_url": urllib.request.urljoin(page, md5.group(1)) if md5 else ""}


def cached(city_id: str) -> Path | None:
    folder = raw_dir(SOURCE_ID) / "extracts"
    meta = folder / f"{city_id}.json"
    if not meta.exists():
        return None
    info = json.loads(meta.read_text(encoding="utf-8"))
    path = Path(info["path"])
    return path if path.exists() and path.stat().st_size == info["bytes"] else None


def acquire(city_id: str, progress: Callable[[str], None] | None = None) -> dict[str, Any]:
    folder = raw_dir(SOURCE_ID) / "extracts"
    folder.mkdir(parents=True, exist_ok=True)
    meta = folder / f"{city_id}.json"
    if cached(city_id):
        return {**json.loads(meta.read_text(encoding="utf-8")), "from_cache": True}
    links = resolve(city_id)
    target = folder / links["url"].rsplit("/", 1)[1]
    expected = ""
    if links["md5_url"]:
        data, _ = http_get(links["md5_url"], source_id=SOURCE_ID)
        expected = data.decode().split()[0]
    md5, sha = hashlib.md5(), hashlib.sha256()
    size = 0
    request = urllib.request.Request(links["url"], headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=120) as response, target.open("wb") as handle:
        modified = response.headers.get("Last-Modified")
        while True:
            chunk = response.read(4 * 1024 * 1024)
            if not chunk:
                break
            handle.write(chunk)
            md5.update(chunk)
            sha.update(chunk)
            size += len(chunk)
    if expected and md5.hexdigest() != expected:
        target.unlink(missing_ok=True)
        raise GapError(SOURCE_ID, "download_failed", f"{city_id}: MD5 {md5.hexdigest()} differs from Geofabrik's {expected}")
    info = {
        "city": city_id, "page": links["page"], "url": links["url"], "md5_url": links["md5_url"],
        "path": str(target), "bytes": size, "md5": md5.hexdigest(), "md5_checked": bool(expected),
        "sha256": sha.hexdigest(), "server_last_modified": modified,
        "downloaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "licence": LICENCE,
    }
    meta.write_text(json.dumps(info, indent=1), encoding="utf-8")
    if progress:
        progress(f"{city_id:10s} {size:>13,d} B  md5 {'ok' if expected else 'not published'}  {info['sha256'][:12]}")
    return {**info, "from_cache": False}
