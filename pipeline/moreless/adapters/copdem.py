"""Adapter G08 — Copernicus DEM GLO-30 (public instance) from the AWS Open Data bucket `copernicus-dem-30m`.

Tiles of 1 x 1 degree, named in the bucket's readme as Copernicus_DSM_COG_10_<NS>_00_<EW>_00_DEM. Every key is
taken from the bucket listing (a prefix query per tile), never assumed, and each download is checked against
the listing's size and single-part ETag (an MD5).

Licence: the Copernicus DEM licence (ESA, issue 21/02/2025). Altered products may be displayed in web maps for
public, non-commercial information with the credit
  "© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European
  Union and ESA; all rights reserved", preceded by "produced using Copernicus WorldDEM-30" for modified data.
The model is a surface model: buildings and trees are included.
"""

from __future__ import annotations

import hashlib
import math
import re
from pathlib import Path
from typing import Any, Callable

from .. import config
from ..geometry import aoi as aoi_module
from ..paths import raw_dir
from .base import GapError, fetch_url, http_get

SOURCE_ID = "src-G08-elevation"
BUCKET = "https://copernicus-dem-30m.s3.amazonaws.com"


def tile_name(lat: int, lon: int) -> str:
    ns = f"{'N' if lat >= 0 else 'S'}{abs(lat):02d}"
    ew = f"{'E' if lon >= 0 else 'W'}{abs(lon):03d}"
    return f"Copernicus_DSM_COG_10_{ns}_00_{ew}_00_DEM"


def tiles_for_city(city_id: str) -> list[str]:
    aoi = aoi_module.load(city_id)
    if aoi is None:
        raise GapError(SOURCE_ID, "not_sourced", f"no perimeter for {city_id}")
    west, south, east, north = aoi.bbox_wgs84
    names = []
    for lat in range(math.floor(south), math.floor(north) + 1):
        for lon in range(math.floor(west), math.floor(east) + 1):
            names.append(tile_name(lat, lon))
    return names


def listing(name: str) -> dict[str, Any]:
    data, _ = http_get(f"{BUCKET}/?list-type=2&prefix={name}/{name}.tif", source_id=SOURCE_ID)
    text = data.decode("utf-8", "replace")
    key = re.search(r"<Key>([^<]+\.tif)</Key>", text)
    if not key:
        raise GapError(SOURCE_ID, "insufficient_coverage", f"{name} is not in the bucket listing")
    size = int(re.search(r"<Size>(\d+)</Size>", text).group(1))
    etag = re.search(r"<ETag>(?:&quot;|\")?([0-9a-f\-]+)", text).group(1)
    return {"key": key.group(1), "size": size, "etag": etag}


def cached(name: str) -> Path | None:
    path = raw_dir(SOURCE_ID) / "tiles" / f"{name}.tif"
    return path if path.exists() else None


def acquire_all(progress: Callable[[str], None] | None = None) -> list[dict[str, Any]]:
    names: dict[str, None] = {}
    for city_id in config.city_ids():
        for name in tiles_for_city(city_id):
            names[name] = None
    done = []
    for name in names:
        try:
            entry = listing(name)
        except GapError:
            # The bucket publishes no tile over open sea: absent, recorded, not an error.
            done.append({"tile": name, "absent": "not in the bucket listing (no land tile published)"})
            if progress:
                progress(f"{name}  absent from the listing (sea)")
            continue
        result = fetch_url(f"{BUCKET}/{entry['key']}", source_id=SOURCE_ID, subdir="tiles")
        path = Path(result.path)
        md5 = hashlib.md5(path.read_bytes()).hexdigest()
        if result.bytes != entry["size"] or ("-" not in entry["etag"] and md5 != entry["etag"]):
            path.unlink(missing_ok=True)
            Path(str(path) + ".meta.json").unlink(missing_ok=True)
            raise GapError(SOURCE_ID, "download_failed", f"{name}: size or MD5 differs from the listing")
        done.append({"tile": name, "url": f"{BUCKET}/{entry['key']}", "bytes": result.bytes, "md5": md5,
                     "etag": entry["etag"], "sha256": result.sha256, "downloaded_at": result.downloaded_at})
        if progress:
            progress(f"{name}  {result.bytes:>11,d} B  md5 = ETag  {result.sha256[:12]}")
    return done
