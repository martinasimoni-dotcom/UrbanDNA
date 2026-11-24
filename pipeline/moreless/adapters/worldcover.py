"""Adapter G02 — ESA WorldCover 2021 v200 (COG a 10 m, CC BY 4.0).

La fonte è distribuita come prefisso S3. I nomi delle tile NON vengono costruiti
per convenzione: si leggono dal listing del bucket, che è pubblico, e il listing
viene messo in cache. Se una tile richiesta dall'AOI non compare nel listing,
l'adapter dichiara una lacuna invece di tentare un URL plausibile.

L'AOI è obbligatorio: senza perimetro acquisito non si sa quali tile servono, e
una bounding box non è la città.
"""

from __future__ import annotations

import json
import math
import re
from typing import Any

from ..geometry import aoi as aoi_module
from ..paths import DATA_INTERIM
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


def _parse_listing(xml: str) -> tuple[dict[str, str], str | None]:
    """Estrae tile e chiave dal listing S3, più il token di continuazione."""
    found: dict[str, str] = {}
    for match in re.finditer(r"<Key>(.*?)</Key>", xml):
        key = match.group(1)
        parsed = TILE_KEY_PATTERN.search(key)
        if parsed:
            found[parsed.group("tile")] = key
    token = re.search(r"<NextContinuationToken>(.*?)</NextContinuationToken>", xml)
    truncated = re.search(r"<IsTruncated>(.*?)</IsTruncated>", xml)
    is_truncated = bool(truncated and truncated.group(1).strip() == "true")
    return found, (token.group(1) if token and is_truncated else None)


def tile_listing(*, refresh: bool = False) -> dict[str, str]:
    """Mappa tile -> chiave S3, letta dal bucket e messa in cache.

    Il listing è l'unico modo onesto di risolvere i nomi dei file: la
    convenzione potrebbe cambiare fra release, e indovinarla produrrebbe 404
    silenziosi o, peggio, il file di un'altra epoca.
    """
    if LISTING_CACHE.exists() and not refresh:
        return json.loads(LISTING_CACHE.read_text(encoding="utf-8"))["tiles"]

    tiles: dict[str, str] = {}
    token: str | None = None
    pages = 0
    while True:
        url = f"{BUCKET_URL}/?list-type=2&prefix={KEY_PREFIX}&max-keys=1000"
        if token:
            from urllib.parse import quote

            url += f"&continuation-token={quote(token, safe='')}"
        payload, _ = http_get(url, source_id=SOURCE_ID)
        page_tiles, token = _parse_listing(payload.decode("utf-8", errors="replace"))
        tiles.update(page_tiles)
        pages += 1
        if not token or pages > 50:
            break

    if not tiles:
        raise GapError(SOURCE_ID, "download_failed", "listing del bucket senza tile")

    LISTING_CACHE.parent.mkdir(parents=True, exist_ok=True)
    LISTING_CACHE.write_text(
        json.dumps({"prefix": KEY_PREFIX, "pages": pages, "tiles": tiles}, indent=2),
        encoding="utf-8",
    )
    return tiles


def tile_url(tile: str) -> str:
    """URL della tile, risolto dal listing. Mai costruito per convenzione."""
    listing = tile_listing()
    key = listing.get(tile)
    if key is None:
        raise GapError(
            SOURCE_ID,
            "insufficient_coverage",
            f"la tile {tile} non compare nel listing del bucket: nessun URL supposto",
        )
    return f"{BUCKET_URL}/{key}"


def acquire(city_id: str) -> dict[str, Any]:
    """Scarica le tile che intersecano l'AOI della città, con cache e hash."""
    aoi = aoi_module.load(city_id)
    if aoi is None:
        raise GapError(
            SOURCE_ID,
            "incompatible_geography",
            (
                f"nessun AOI per {city_id}: acquisire prima il perimetro ufficiale. "
                "Una bounding box non è la città."
            ),
        )

    tiles = tiles_for_bbox(aoi.bbox_wgs84)
    downloaded: list[dict[str, Any]] = []
    for tile in tiles:
        url = tile_url(tile)
        result = fetch_url(url, source_id=SOURCE_ID, subdir="tiles")
        downloaded.append(
            {
                "tile": tile,
                "url": url,
                "path": result.path,
                "sha256": result.sha256,
                "bytes": result.bytes,
                "downloaded_at": result.downloaded_at,
                "from_cache": result.from_cache,
            }
        )

    return {
        "source_id": SOURCE_ID,
        "city_id": city_id,
        "release": RELEASE,
        "reference_year": REFERENCE_YEAR,
        "native_resolution_m": NATIVE_RESOLUTION_M,
        "s3_prefix": S3_PREFIX,
        "bbox_wgs84": list(aoi.bbox_wgs84),
        "tiles": downloaded,
        "note": (
            "Il ritaglio avviene sull'AOI reale, non sul bbox. Il ricampionamento "
            "di un raster categorico usa nearest neighbour."
        ),
    }
