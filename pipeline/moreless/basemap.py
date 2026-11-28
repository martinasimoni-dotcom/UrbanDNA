"""City basemaps: one PMTiles file per city, cut from a pinned Protomaps daily build.

The basemap is OpenStreetMap data (ODbL) packaged by Protomaps as a Produced Work: the app shows
"Protomaps © OpenStreetMap". The files live in `apps/web/public/basemap/`, are not in git and are
rebuilt by `python -m moreless basemap` (and by `regenerate`).

`pmtiles extract` reads the 140 GB build over HTTP and transfers only the byte ranges of the box, so
a city costs 10 to 110 MB. The build is pinned, not "latest": the daily builds are kept for a week,
so the exact build used is recorded with each file's hash in `data/raw/basemap-extracts.json`.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

from . import config
from .adapters.base import GapError
from .geometry import aoi as aoi_module
from .paths import DATA_RAW, REPO_ROOT, WEB_PUBLIC

SOURCE_ID = "src-basemap-protomaps"
BUILD_KEY = "20261127.pmtiles"
BUILD_URL = f"https://build.protomaps.com/{BUILD_KEY}"
BUILD_VERSION = "4.15.2"
MAXZOOM = 15
WORLD_MAXZOOM = 6
WORLD_FILE = "world.pmtiles"
CONTEXT_MAXZOOM = 12
CONTEXT_FACTOR = 1.3
CONTEXT_PAD_DEG = 0.06
MARGIN_DEG = 0.03
OUTPUT_DIR = WEB_PUBLIC / "basemap"
REPORT = DATA_RAW / "basemap-extracts.json"


def binary() -> Path:
    """The pmtiles command: the project's own copy, else the PATH. Never downloaded here."""
    local = REPO_ROOT / "tools" / "pmtiles" / "pmtiles.exe"
    for candidate in (local, local.with_suffix("")):
        if candidate.exists():
            return candidate
    found = shutil.which("pmtiles")
    if found:
        return Path(found)
    raise GapError(
        SOURCE_ID,
        "not_sourced",
        "the `pmtiles` command is not installed: get it from the go-pmtiles releases "
        "(https://github.com/protomaps/go-pmtiles/releases) and put it in tools/pmtiles/",
    )


def city_bbox(city_id: str) -> tuple[float, float, float, float]:
    aoi = aoi_module.load(city_id)
    if aoi is None:
        raise GapError(SOURCE_ID, "not_sourced", f"no perimeter for {city_id}: the box comes from it")
    west, south, east, north = aoi.bbox_wgs84
    return (west - MARGIN_DEG, south - MARGIN_DEG, east + MARGIN_DEG, north + MARGIN_DEG)


def output_path(city_id: str) -> Path:
    return OUTPUT_DIR / f"{city_id}.pmtiles"


def context_path(city_id: str) -> Path:
    return OUTPUT_DIR / f"{city_id}-context.pmtiles"


def context_bbox(city_id: str) -> tuple[float, float, float, float]:
    """A square around the city, large enough that any window of the map shows basemap, never a bare edge.

    The detailed city file is cut tight (zoom 15, the perimeter plus a margin). Around it the map used to show a
    flat background wherever the window was taller or wider than the city. This square, cut only to zoom 12,
    fills that ground cheaply: about 80 MB for all eleven cities.
    """
    aoi = aoi_module.load(city_id)
    if aoi is None:
        raise GapError(SOURCE_ID, "not_sourced", f"no perimeter for {city_id}: the box comes from it")
    west, south, east, north = aoi.bbox_wgs84
    side = max(east - west, north - south) * CONTEXT_FACTOR + CONTEXT_PAD_DEG
    cx, cy = (west + east) / 2, (south + north) / 2
    return (cx - side / 2, cy - side / 2, cx + side / 2, cy + side / 2)


def extract_city(city_id: str) -> dict[str, Any]:
    """Cuts one city. A file already there is kept: the cache is immutable, and the build is pinned."""
    target = output_path(city_id)
    bbox = city_bbox(city_id)
    box = ",".join(f"{value:.4f}" for value in bbox)
    started = time.time()
    from_cache = target.exists() and target.stat().st_size > 0
    if not from_cache:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        result = subprocess.run(
            [str(binary()), "extract", BUILD_URL, str(target), f"--bbox={box}", f"--maxzoom={MAXZOOM}", "--quiet"],
            capture_output=True,
            text=True,
            timeout=1800,
        )
        if result.returncode != 0 or not target.exists():
            target.unlink(missing_ok=True)
            raise GapError(SOURCE_ID, "download_failed", f"{city_id}: pmtiles extract failed: {result.stderr[-300:]}")
    return {
        "city": city_id,
        "bbox": box,
        "bytes": target.stat().st_size,
        "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
        "from_cache": from_cache,
        "seconds": round(time.time() - started),
    }


def extract_context(city_id: str) -> dict[str, Any]:
    target = context_path(city_id)
    box = ",".join(f"{value:.3f}" for value in context_bbox(city_id))
    started = time.time()
    from_cache = target.exists() and target.stat().st_size > 0
    if not from_cache:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        result = subprocess.run(
            [str(binary()), "extract", BUILD_URL, str(target), f"--bbox={box}", f"--maxzoom={CONTEXT_MAXZOOM}", "--quiet"],
            capture_output=True,
            text=True,
            timeout=1800,
        )
        if result.returncode != 0 or not target.exists():
            target.unlink(missing_ok=True)
            raise GapError(SOURCE_ID, "download_failed", f"{city_id} context: pmtiles extract failed: {result.stderr[-300:]}")
    return {
        "city": f"{city_id}-context",
        "bbox": box,
        "bytes": target.stat().st_size,
        "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
        "from_cache": from_cache,
        "seconds": round(time.time() - started),
    }


def extract_world() -> dict[str, Any]:
    """The whole world at zoom 0 to 6, about 45 MB: it fills the world view before a city is opened."""
    target = OUTPUT_DIR / WORLD_FILE
    from_cache = target.exists() and target.stat().st_size > 0
    started = time.time()
    if not from_cache:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        result = subprocess.run(
            [str(binary()), "extract", BUILD_URL, str(target), f"--maxzoom={WORLD_MAXZOOM}", "--quiet"],
            capture_output=True,
            text=True,
            timeout=1800,
        )
        if result.returncode != 0 or not target.exists():
            target.unlink(missing_ok=True)
            raise GapError(SOURCE_ID, "download_failed", f"world: pmtiles extract failed: {result.stderr[-300:]}")
    return {
        "city": "world",
        "bbox": "-180,-90,180,90",
        "bytes": target.stat().st_size,
        "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
        "from_cache": from_cache,
        "seconds": round(time.time() - started),
    }


def extract_all(progress: Any = None) -> list[dict[str, Any]]:
    done: list[dict[str, Any]] = []
    for city_id in config.city_ids():
        entry = extract_city(city_id)
        done.append(entry)
        if progress:
            progress(f"{city_id:10s} {entry['bytes']:>12,d} B  {'cache' if entry['from_cache'] else 'cut'}  {entry['sha256'][:12]}")
        context = extract_context(city_id)
        done.append(context)
        if progress:
            progress(f"{city_id + '-ctx':10s} {context['bytes']:>12,d} B  {'cache' if context['from_cache'] else 'cut'}  {context['sha256'][:12]}")
    world = extract_world()
    done.append(world)
    if progress:
        progress(f"{'world':10s} {world['bytes']:>12,d} B  {'cache' if world['from_cache'] else 'cut'}  {world['sha256'][:12]}")
    REPORT.write_text(
        json.dumps(
            {"source": BUILD_URL, "build": BUILD_KEY, "version": BUILD_VERSION, "maxzoom": MAXZOOM, "world_maxzoom": WORLD_MAXZOOM, "files": done},
            indent=1,
        ),
        encoding="utf-8",
    )
    return done
