"""Adapter G02 — ESA WorldCover 2021 v200 (COG a 10 m, CC BY 4.0).

La fonte è distribuita come prefisso S3. I nomi delle tile NON vengono costruiti
per convenzione: si leggono dal listing del bucket, che è pubblico, e il listing
viene messo in cache. Se una tile richiesta dall'AOI non compare nel listing,
l'adapter dichiara una lacuna invece di tentare un URL plausibile.

L'AOI è obbligatorio: senza perimetro acquisito non si sa quali tile servono, e
una bounding box non è la città.
"""

from __future__ import annotations

import hashlib
import html
import json
import math
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from urllib.parse import quote

from ..geometry import aoi as aoi_module
from ..paths import DATA_INTERIM, raw_dir
from .base import GapError, fetch_url, http_get

SOURCE_ID = "src-G02-worldcover"
S3_PREFIX = "s3://esa-worldcover/v200/2021/map/"
BUCKET_URL = "https://esa-worldcover.s3.amazonaws.com"
KEY_PREFIX = "v200/2021/map/"
TILE_DEG = 3
REFERENCE_YEAR = 2021
RELEASE = "v200"
NATIVE_RESOLUTION_M = 10

# Classi WorldCover v200. I codici sono quelli del produttore: il colore
# mostrato da un servizio WMS/WMTS non è il codice di classe.
CLASSES: dict[int, str] = {
    10: "Tree cover",
    20: "Shrubland",
    30: "Grassland",
    40: "Cropland",
    50: "Built-up",
    60: "Bare / sparse vegetation",
    70: "Snow and ice",
    80: "Permanent water bodies",
    90: "Herbaceous wetland",
    95: "Mangroves",
    100: "Moss and lichen",
}

# G01 Copertura vegetata: include i coltivi, e va dichiarato nell'interfaccia.
VEGETATION_CLASSES = (10, 20, 30, 40, 90, 95, 100)
TREE_CLASS = 10
WATER_CLASS = 80
BUILT_UP_CLASS = 50  # proxy distinto, non una misura di impermeabilità (G07)
NODATA = 0

LISTING_CACHE = DATA_INTERIM / SOURCE_ID / "tile-listing.json"
TILE_KEY_PATTERN = re.compile(
    r"ESA_WorldCover_10m_(?P<year>\d{4})_(?P<release>v\d+)_(?P<tile>[NS]\d{2}[EW]\d{3})_Map\.tif$"
)


def tile_name(lon: float, lat: float) -> str:
    """Nome della tile 3x3 gradi che contiene il punto, secondo la griglia del produttore."""
    lat_floor = int(math.floor(lat / TILE_DEG) * TILE_DEG)
    lon_floor = int(math.floor(lon / TILE_DEG) * TILE_DEG)
    ns = "N" if lat_floor >= 0 else "S"
    ew = "E" if lon_floor >= 0 else "W"
    return f"{ns}{abs(lat_floor):02d}{ew}{abs(lon_floor):03d}"


def tiles_for_bbox(bbox: tuple[float, float, float, float]) -> list[str]:
    """Tile che intersecano il bbox (min_lon, min_lat, max_lon, max_lat)."""
    min_lon, min_lat, max_lon, max_lat = bbox
    if min_lon > max_lon or min_lat > max_lat:
        raise ValueError("bbox non valido")
    names: list[str] = []
    lat = math.floor(min_lat / TILE_DEG) * TILE_DEG
    while lat <= max_lat:
        lon = math.floor(min_lon / TILE_DEG) * TILE_DEG
        while lon <= max_lon:
            names.append(tile_name(lon + 0.5, lat + 0.5))
            lon += TILE_DEG
        lat += TILE_DEG
    return sorted(set(names))


MIB = 1024 * 1024
# Part sizes the common S3 upload tools use. The ETag of a multipart upload is
# md5(concatenated md5 of each part) + "-" + number of parts, so it can be reproduced
# only by guessing the part size; these are the sizes worth trying.
CANDIDATE_PART_SIZES = tuple(m * MIB for m in (8, 5, 10, 16, 15, 25, 32, 50, 64, 100, 128))

LISTING_FORMAT = 2


def _parse_listing(xml: str) -> tuple[dict[str, dict[str, Any]], str | None]:
    """Tile entries (key, size, ETag, last modified) from an S3 listing page, plus the
    continuation token. Size and ETag are what a downloaded file is checked against."""
    found: dict[str, dict[str, Any]] = {}
    for block in re.findall(r"<Contents>(.*?)</Contents>", xml, re.S):
        key = re.search(r"<Key>(.*?)</Key>", block)
        parsed = TILE_KEY_PATTERN.search(key.group(1)) if key else None
        if not parsed:
            continue
        size = re.search(r"<Size>(\d+)</Size>", block)
        etag = re.search(r"<ETag>(.*?)</ETag>", block)
        modified = re.search(r"<LastModified>(.*?)</LastModified>", block)
        found[parsed.group("tile")] = {
            "key": key.group(1),
            "size": int(size.group(1)) if size else None,
            "etag": html.unescape(etag.group(1)).strip('"') if etag else None,
            "last_modified": modified.group(1) if modified else None,
        }
    token = re.search(r"<NextContinuationToken>(.*?)</NextContinuationToken>", xml)
    truncated = re.search(r"<IsTruncated>(.*?)</IsTruncated>", xml)
    is_truncated = bool(truncated and truncated.group(1).strip() == "true")
    return found, (token.group(1) if token and is_truncated else None)


def tile_index(*, refresh: bool = False) -> dict[str, dict[str, Any]]:
    """tile -> {key, size, etag, last_modified}, read from the bucket and cached.

    The listing is the only honest way to resolve file names (a convention could
    change between releases and guessing it gives silent 404s or the wrong epoch), and
    it is also the reference a download is verified against.
    """
    if LISTING_CACHE.exists() and not refresh:
        cached = json.loads(LISTING_CACHE.read_text(encoding="utf-8"))
        if cached.get("format") == LISTING_FORMAT:
            return cached["tiles"]

    tiles: dict[str, dict[str, Any]] = {}
    token: str | None = None
    pages = 0
    while True:
        url = f"{BUCKET_URL}/?list-type=2&prefix={KEY_PREFIX}&max-keys=1000"
        if token:
            url += f"&continuation-token={quote(token, safe='')}"
        payload, _ = http_get(url, source_id=SOURCE_ID)
        page_tiles, token = _parse_listing(payload.decode("utf-8", errors="replace"))
        tiles.update(page_tiles)
        pages += 1
        if not token or pages > 50:
            break

    if not tiles:
        raise GapError(SOURCE_ID, "download_failed", "the bucket listing has no tiles")

    LISTING_CACHE.parent.mkdir(parents=True, exist_ok=True)
    LISTING_CACHE.write_text(
        json.dumps(
            {
                "format": LISTING_FORMAT,
                "prefix": KEY_PREFIX,
                "pages": pages,
                "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "tiles": tiles,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return tiles


def tile_listing(*, refresh: bool = False) -> dict[str, str]:
    """tile -> S3 key. Kept for callers that only need the name."""
    return {tile: entry["key"] for tile, entry in tile_index(refresh=refresh).items()}


def tile_url(tile: str) -> str:
    """Tile URL, resolved from the listing. Never built from a naming convention."""
    entry = tile_index().get(tile)
    if entry is None:
        raise GapError(
            SOURCE_ID,
            "insufficient_coverage",
            f"tile {tile} is not in the bucket listing: no URL is guessed",
        )
    return f"{BUCKET_URL}/{entry['key']}"


# ------------------------------------------------------------------- verification ---


def md5_hex(path: Path) -> str:
    digest = hashlib.md5()  # noqa: S324 - S3 ETags are MD5; a checksum, not security
    with path.open("rb") as handle:
        while chunk := handle.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def multipart_etag(path: Path, part_size: int) -> str:
    """The ETag S3 gives to a file uploaded in parts of `part_size` bytes."""
    digests = bytearray()
    parts = 0
    with path.open("rb") as handle:
        while chunk := handle.read(part_size):
            digests += hashlib.md5(chunk).digest()  # noqa: S324
            parts += 1
    return f"{hashlib.md5(bytes(digests)).hexdigest()}-{parts}"  # noqa: S324


def verify_against_listing(path: Path, entry: dict[str, Any]) -> dict[str, Any]:
    """Compares a downloaded file with the size and ETag the bucket listing reports.

    `etag_ok` is True (reproduced), False (a single-part ETag that does not match) or
    None (a multipart ETag that none of the usual part sizes reproduces: inconclusive,
    not a proof of corruption). A size mismatch is always a failure.
    """
    actual = path.stat().st_size
    etag = entry.get("etag") or ""
    result: dict[str, Any] = {
        "listing_size": entry.get("size"),
        "actual_size": actual,
        "size_ok": actual == entry.get("size"),
        "listing_etag": etag,
        "etag_kind": "multipart" if "-" in etag else "single",
        "etag_ok": None,
        "etag_method": None,
    }
    if not result["size_ok"] or not etag:
        return result

    if "-" not in etag:
        result["etag_ok"] = md5_hex(path) == etag
        result["etag_method"] = "md5"
        return result

    parts = int(etag.rsplit("-", 1)[1])
    for part_size in CANDIDATE_PART_SIZES:
        if math.ceil(actual / part_size) != parts:
            continue
        if multipart_etag(path, part_size) == etag:
            result["etag_ok"] = True
            result["etag_method"] = f"multipart md5, {part_size // MIB} MiB parts"
            return result
    return result


def _write_verification(path: Path, report: dict[str, Any]) -> None:
    """Kept beside the tile, not inside its .meta.json, which `fetch_url` reads back
    with a fixed set of fields."""
    side = path.with_suffix(path.suffix + ".verify.json")
    side.write_text(json.dumps(report, indent=2), encoding="utf-8")


def _discard(path: Path) -> None:
    """Remove a bad download and its metadata so the cache cannot hand it out again."""
    for candidate in (path, path.with_suffix(path.suffix + ".meta.json")):
        if candidate.exists():
            candidate.unlink()


def download_tiles(
    tiles: list[str], *, progress: Callable[[str], None] | None = None
) -> list[dict[str, Any]]:
    """Downloads tiles one at a time, checking each against the listing, and stops at
    the first one that fails. Nothing after a failure is downloaded.

    A file already in the cache is checked again instead of being trusted.
    """
    index = tile_index()
    done: list[dict[str, Any]] = []
    for tile in tiles:
        entry = index.get(tile)
        if entry is None:
            raise GapError(SOURCE_ID, "insufficient_coverage", f"{tile} is not in the bucket listing")
        url = f"{BUCKET_URL}/{entry['key']}"
        result = fetch_url(url, source_id=SOURCE_ID, subdir="tiles")
        path = Path(result.path)
        check = verify_against_listing(path, entry)

        failed = None
        if not check["size_ok"]:
            failed = f"size {check['actual_size']} differs from the listing's {check['listing_size']}"
            _discard(path)
        elif check["etag_ok"] is False:
            failed = f"MD5 does not match the listing's ETag {check['listing_etag']}"
            _discard(path)
        elif check["etag_ok"] is None:
            failed = (
                f"the listing's multipart ETag {check['listing_etag']} could not be reproduced; "
                "the size matches but the hash cannot be confirmed"
            )

        if failed:
            raise GapError(
                SOURCE_ID,
                "download_failed",
                f"{tile}: {failed}. Stopped; verified so far: {[d['tile'] for d in done]}",
            )

        report = {
            "tile": tile,
            "url": url,
            "path": result.path,
            "bytes": result.bytes,
            "sha256": result.sha256,
            "downloaded_at": result.downloaded_at,
            "from_cache": result.from_cache,
            **check,
        }
        _write_verification(
            path,
            {**report, "verified_at": datetime.now(timezone.utc).isoformat(timespec="seconds")},
        )
        done.append(report)
        if progress:
            progress(
                f"{tile}  {result.bytes / 1e6:7.1f} MB  size ok  "
                f"ETag {check['etag_method']} ok  "
                f"{'(from cache, re-checked)' if result.from_cache else 'downloaded'}"
            )
    return done


def _needs_aoi(city_id: str):
    aoi = aoi_module.load(city_id)
    if aoi is None:
        raise GapError(
            SOURCE_ID,
            "incompatible_geography",
            f"no perimeter for {city_id}: acquire it first. A bounding box is not the city.",
        )
    return aoi


def cached_tiles(city_id: str) -> list[dict[str, Any]]:
    """The tiles a city needs, from the cache only. Never touches the network.

    `build` reads rasters through this, so computing indicators can never download
    anything by accident.
    """
    aoi = _needs_aoi(city_id)
    folder = raw_dir(SOURCE_ID) / "tiles"
    found: list[dict[str, Any]] = []
    for tile in tiles_for_bbox(aoi.bbox_wgs84):
        matches = sorted(folder.glob(f"*_{tile}_Map.tif")) if folder.exists() else []
        meta_path = matches[0].with_suffix(".tif.meta.json") if matches else None
        if not matches or not meta_path.exists():
            raise GapError(
                SOURCE_ID,
                "not_sourced",
                f"tile {tile} for {city_id} is not downloaded; run fetch, build never downloads",
            )
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        found.append(
            {
                "tile": tile,
                "url": meta["resource_url"],
                "path": str(matches[0]),
                "sha256": meta["sha256"],
                "bytes": meta["bytes"],
                "downloaded_at": meta["downloaded_at"],
            }
        )
    return found


def _progress_to_stderr(message: str) -> None:
    print(message, file=sys.stderr, flush=True)


def acquire(city_id: str) -> dict[str, Any]:
    """Downloads, one by one and verified, the tiles that cover a city's perimeter."""
    aoi = _needs_aoi(city_id)
    tiles = download_tiles(tiles_for_bbox(aoi.bbox_wgs84), progress=_progress_to_stderr)
    return {
        "source_id": SOURCE_ID,
        "city_id": city_id,
        "release": RELEASE,
        "reference_year": REFERENCE_YEAR,
        "native_resolution_m": NATIVE_RESOLUTION_M,
        "s3_prefix": S3_PREFIX,
        "bbox_wgs84": list(aoi.bbox_wgs84),
        "tiles": tiles,
        "note": (
            "Clipping uses the real perimeter, not the bounding box. Resampling a "
            "categorical raster uses nearest neighbour."
        ),
    }


def acquire_all() -> dict[str, Any]:
    """Every tile any acquired perimeter needs, once each, in city order, stopping at
    the first failure."""
    from .. import config

    order: list[str] = []
    by_city: dict[str, list[str]] = {}
    for city in config.cities():
        aoi = aoi_module.load(city["id"])
        if aoi is None:
            continue
        needed = tiles_for_bbox(aoi.bbox_wgs84)
        by_city[city["id"]] = needed
        order.extend(tile for tile in needed if tile not in order)
    tiles = download_tiles(order, progress=_progress_to_stderr)
    return {
        "source_id": SOURCE_ID,
        "tiles_by_city": by_city,
        "tiles": tiles,
        "total_bytes": sum(t["bytes"] for t in tiles),
    }
