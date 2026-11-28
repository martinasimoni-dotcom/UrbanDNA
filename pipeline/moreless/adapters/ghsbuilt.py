"""Adapter G01 (GHS-BUILT) — GHS-BUILT-S and GHS-BUILT-V R2023A, epoch 2020, 100 m, Mollweide.

GHS-BUILT-S is the built-up surface of each 100 m pixel (m2), GHS-BUILT-V the built-up volume (m3). Both are
CC BY 4.0 (the GHSL terms) and both use the same tile grid as GHS-POP. File names are read from the open
directory listing, never built by convention; each file's size is the server's own (HTTP HEAD).
"""

from __future__ import annotations

import re
import urllib.request
import zipfile
from pathlib import Path
from typing import Any, Callable

from .. import config
from ..paths import raw_dir
from . import ghspop
from .base import USER_AGENT, GapError, fetch_url, http_get

SOURCE_ID = ghspop.SOURCE_ID
ROOT = "https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/"
PRODUCTS = {
    "S": "GHS_BUILT_S_E2020_GLOBE_R2023A_54009_100",
    "V": "GHS_BUILT_V_E2020_GLOBE_R2023A_54009_100",
}
RELEASE = "R2023A"
EPOCH = 2020
LICENCE = "CC BY 4.0"


def _folder(product: str) -> str:
    return f"{PRODUCTS[product]}"


def listing_url(product: str) -> str:
    name = PRODUCTS[product]
    family = name.split("_E2020")[0] + "_GLOBE_R2023A"
    return f"{ROOT}{family}/{name}/V1-0/tiles/"


def tile_index(product: str) -> dict[tuple[int, int], dict[str, str]]:
    data, _ = http_get(listing_url(product), source_id=SOURCE_ID)
    pattern = re.compile(rf"{re.escape(PRODUCTS[product])}_V1_0_R(\d+)_C(\d+)\.zip")
    tiles: dict[tuple[int, int], dict[str, str]] = {}
    for match in re.finditer(r'<a href="([^"]+\.zip)">[^<]*</a></td><td[^>]*>([^<]*)</td><td[^>]*>([^<]*)</td>', data.decode("utf-8", "replace")):
        found = pattern.fullmatch(match.group(1))
        if found:
            tiles[(int(found.group(1)), int(found.group(2)))] = {"name": match.group(1), "modified": match.group(2).strip()}
    if not tiles:
        raise GapError(SOURCE_ID, "download_failed", f"no tiles in the listing {listing_url(product)}")
    return tiles


def cached_tile(product: str, row: int, column: int) -> Path | None:
    path = raw_dir(SOURCE_ID) / f"ghs-built-{product.lower()}-e2020-100m" / f"{PRODUCTS[product]}_V1_0_R{row}_C{column}.zip"
    return path if path.exists() else None


def head_size(url: str) -> int:
    request = urllib.request.Request(url, method="HEAD", headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:
        return int(response.headers["Content-Length"])


def needed_tiles() -> list[tuple[int, int]]:
    tiles: dict[tuple[int, int], None] = {}
    for city_id in config.city_ids():
        for tile in ghspop.tiles_for_city(city_id):
            tiles[tile] = None
    return sorted(tiles)


def plan() -> list[dict[str, Any]]:
    """What would be downloaded: product, tile, URL and the server's exact size. Downloads nothing."""
    rows: list[dict[str, Any]] = []
    for product in PRODUCTS:
        index = tile_index(product)
        for tile in needed_tiles():
            entry = index.get(tile)
            if entry is None:
                raise GapError(SOURCE_ID, "insufficient_coverage", f"{product} tile R{tile[0]}_C{tile[1]} is not in the listing")
            url = listing_url(product) + entry["name"]
            rows.append({"product": product, "tile": tile, "url": url, "bytes": head_size(url)})
    return rows


def acquire_all(progress: Callable[[str], None] | None = None) -> list[dict[str, Any]]:
    done: list[dict[str, Any]] = []
    for row in plan():
        product, tile = row["product"], row["tile"]
        result = fetch_url(row["url"], source_id=SOURCE_ID, subdir=f"ghs-built-{product.lower()}-e2020-100m")
        if result.bytes != row["bytes"]:
            Path(result.path).unlink(missing_ok=True)
            Path(str(result.path) + ".meta.json").unlink(missing_ok=True)
            raise GapError(SOURCE_ID, "download_failed", f"{row['url']}: {result.bytes} bytes, the server said {row['bytes']}")
        done.append({**row, "path": result.path, "sha256": result.sha256, "downloaded_at": result.downloaded_at, "from_cache": result.from_cache})
        if progress:
            progress(f"{product} R{tile[0]}_C{tile[1]}  {result.bytes:>11,d} B  {'cache' if result.from_cache else 'downloaded'}  {result.sha256[:12]}")
    return done


def open_tif(path: Path) -> str:
    """GDAL path of the single .tif in a tile zip."""
    with zipfile.ZipFile(path) as archive:
        tifs = [name for name in archive.namelist() if name.lower().endswith(".tif")]
    if len(tifs) != 1:
        raise GapError(SOURCE_ID, "download_failed", f"{path.name}: expected one .tif, found {tifs}")
    return f"zip://{path}!{tifs[0]}"
