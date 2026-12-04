"""Adapter G01 (GHS-POP) — GHS-POP R2023A, epoch 2020, 100 m, Mollweide (ESRI:54009), V1-0.

Licence: CC BY 4.0 (the folder's `copyright.txt`). Citation required: Pesaresi et al. (2024),
International Journal of Digital Earth 17(1), https://doi.org/10.1080/17538947.2024.2390454.

File names are read from the publisher's open directory listing, never built by convention. The
tile for a city is chosen from the perimeter and then CHECKED against the raster's own bounds
after the download: the tile grid is not documented on the pages read, so a wrong guess must fail
loudly instead of producing a population of zero.
"""

from __future__ import annotations

import html
import json
import re
import zipfile
from pathlib import Path
from typing import Any, Callable

from pyproj import Transformer

from ..geometry import aoi as aoi_module
from ..paths import raw_dir
from .base import GapError, fetch_url, http_get

SOURCE_ID = "src-G01-ghsl"
SUBDIR = "ghs-pop-e2020-100m"
LISTING_URL = (
    "https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_POP_GLOBE_R2023A/"
    "GHS_POP_E2020_GLOBE_R2023A_54009_100/V1-0/tiles/"
)
TILE_RE = re.compile(r"GHS_POP_E2020_GLOBE_R2023A_54009_100_V1_0_R(\d+)_C(\d+)\.zip")
# Tile grid: 1,000 km tiles. The origin is the one confirmed by the bounds of the nine tiles
# downloaded (for example R3_C19 spans x -41,000..959,000 and y 6,000,000..7,000,000). It is
# still checked against the raster bounds after each download, never trusted on its own.
GRID_ORIGIN_X = -18_041_000.0
GRID_ORIGIN_Y = 9_000_000.0
GRID_TILE_M = 1_000_000.0
MOLLWEIDE = "ESRI:54009"
RELEASE = "R2023A"
EPOCH = 2020
RESOLUTION_M = 100
LICENCE = "CC BY 4.0"


def parse_listing(page: str) -> dict[tuple[int, int], dict[str, str]]:
    """Tiles of the directory listing: (row, column) -> file name and the size as printed."""
    tiles: dict[tuple[int, int], dict[str, str]] = {}
    for match in re.finditer(r'<a href="([^"]+\.zip)">[^<]*</a></td><td[^>]*>([^<]*)</td><td[^>]*>([^<]*)</td>', page):
        name = html.unescape(match.group(1))
        found = TILE_RE.fullmatch(name)
        if found:
            tiles[(int(found.group(1)), int(found.group(2)))] = {
                "name": name,
                "modified": match.group(2).strip(),
                "size_printed": match.group(3).strip(),
            }
    return tiles


def tile_index() -> dict[tuple[int, int], dict[str, str]]:
    data, _ = http_get(LISTING_URL, source_id=SOURCE_ID)
    tiles = parse_listing(data.decode("utf-8", "replace"))
    if not tiles:
        raise GapError(SOURCE_ID, "download_failed", "the tile listing has no tiles: the page layout changed")
    return tiles


def tiles_for_bbox(bbox_wgs84: list[float]) -> list[tuple[int, int]]:
    """Tiles (row, column) that the box touches, sampled on a 3 x 3 lattice of the box."""
    west, south, east, north = bbox_wgs84
    transformer = Transformer.from_crs("EPSG:4326", MOLLWEIDE, always_xy=True)
    xs: list[float] = []
    ys: list[float] = []
    for lon in (west, (west + east) / 2, east):
        for lat in (south, (south + north) / 2, north):
            x, y = transformer.transform(lon, lat)
            xs.append(x)
            ys.append(y)
    c0 = int((min(xs) - GRID_ORIGIN_X) // GRID_TILE_M) + 1
    c1 = int((max(xs) - GRID_ORIGIN_X) // GRID_TILE_M) + 1
    r0 = int((GRID_ORIGIN_Y - max(ys)) // GRID_TILE_M) + 1
    r1 = int((GRID_ORIGIN_Y - min(ys)) // GRID_TILE_M) + 1
    return [(r, c) for r in range(r0, r1 + 1) for c in range(c0, c1 + 1)]


def tiles_for_city(city_id: str) -> list[tuple[int, int]]:
    aoi = aoi_module.load(city_id)
    if aoi is None:
        raise GapError(SOURCE_ID, "not_sourced", f"no perimeter for {city_id}")
    return tiles_for_bbox(list(aoi.bbox_wgs84))


def cached_tile(row: int, column: int) -> Path | None:
    path = raw_dir(SOURCE_ID) / SUBDIR / f"GHS_POP_E2020_GLOBE_R2023A_54009_100_V1_0_R{row}_C{column}.zip"
    return path if path.exists() else None


def verify_bounds(path: Path, bbox_wgs84: list[float]) -> dict[str, Any]:
    """The tile's own georeference must contain the box: the check that catches a wrong grid guess."""
    import rasterio

    with zipfile.ZipFile(path) as archive:
        tifs = [n for n in archive.namelist() if n.lower().endswith(".tif")]
        if len(tifs) != 1:
            raise GapError(SOURCE_ID, "download_failed", f"{path.name}: expected one .tif, found {tifs}")
        with rasterio.open(f"zip://{path}!{tifs[0]}") as dataset:
            left, bottom, right, top = dataset.bounds
            crs = dataset.crs.to_string() if dataset.crs else None
            res = dataset.res
    transformer = Transformer.from_crs("EPSG:4326", MOLLWEIDE, always_xy=True)
    west, south, east, north = bbox_wgs84
    corners = [transformer.transform(lon, lat) for lon in (west, east) for lat in (south, north)]
    inside = all(left <= x <= right and bottom <= y <= top for x, y in corners)
    return {"tif": tifs[0], "bounds": [left, bottom, right, top], "crs": crs, "resolution": list(res), "contains_box": inside}


def download_tiles(
    tiles: list[tuple[int, int]],
    sizes: dict[tuple[int, int], int],
    *,
    progress: Callable[[str], None] | None = None,
) -> list[dict[str, Any]]:
    """One tile at a time. `sizes` are the exact byte counts shown to the user (HTTP HEAD);
    a file of another size is deleted and stops the run."""
    index = tile_index()
    done: list[dict[str, Any]] = []
    for tile in tiles:
        entry = index.get(tile)
        if entry is None:
            raise GapError(SOURCE_ID, "insufficient_coverage", f"tile R{tile[0]}_C{tile[1]} is not in the listing")
        result = fetch_url(LISTING_URL + entry["name"], source_id=SOURCE_ID, subdir=SUBDIR)
        path = Path(result.path)
        expected = sizes.get(tile)
        if expected is not None and result.bytes != expected:
            path.unlink(missing_ok=True)
            Path(str(path) + ".meta.json").unlink(missing_ok=True)
            raise GapError(
                SOURCE_ID,
                "download_failed",
                f"{entry['name']}: {result.bytes} bytes, expected {expected}. Stopped; done so far: {[d['file'] for d in done]}",
            )
        report = {
            "file": entry["name"],
            "url": LISTING_URL + entry["name"],
            "bytes": result.bytes,
            "sha256": result.sha256,
            "downloaded_at": result.downloaded_at,
            "from_cache": result.from_cache,
            "modified_on_server": entry["modified"],
        }
        done.append(report)
        if progress:
            progress(f"R{tile[0]}_C{tile[1]}  {result.bytes:>11,d} B  {'cache' if result.from_cache else 'downloaded'}  {result.sha256[:12]}")
    return done


def write_report(done: list[dict[str, Any]], path: Path) -> None:
    path.write_text(json.dumps(done, indent=2, ensure_ascii=False), encoding="utf-8")


def acquire_all(progress: Callable[[str], None] | None = None) -> list[dict[str, Any]]:
    """Every tile the eleven perimeters need, one at a time, each checked against the server's own size.

    The size comes from an HTTP HEAD on the same URL, so a truncated or a changed file is caught.
    """
    import urllib.request

    from .. import config
    from .base import USER_AGENT

    needed: dict[tuple[int, int], None] = {}
    for city_id in config.city_ids():
        for tile in tiles_for_city(city_id):
            needed[tile] = None
    index = tile_index()
    sizes: dict[tuple[int, int], int] = {}
    for tile in needed:
        entry = index.get(tile)
        if entry is None:
            raise GapError(SOURCE_ID, "insufficient_coverage", f"tile R{tile[0]}_C{tile[1]} is not in the listing")
        request = urllib.request.Request(LISTING_URL + entry["name"], method="HEAD", headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(request, timeout=60) as response:
            sizes[tile] = int(response.headers["Content-Length"])
    return download_tiles(sorted(needed), sizes, progress=progress)
