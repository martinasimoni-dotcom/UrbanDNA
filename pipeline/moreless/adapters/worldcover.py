"""Adapter G02 — ESA WorldCover 2021 v200 (COG a 10 m, CC BY 4.0).

La fonte è distribuita come prefisso S3 (`s3://esa-worldcover/v200/2021/map/`):
i nomi delle tile non si indovinano. L'adapter espone la tassonomia delle classi
e il calcolo della lista di tile richieste dall'AOI, ma rifiuta di scaricare
finché l'AOI della città non esiste — e gli AOI non esistono perché nessun
perimetro ufficiale è stato acquisito (vedi `config/cities.yml`).
"""

from __future__ import annotations

import math
from typing import Any

from .base import GapError

SOURCE_ID = "src-G02-worldcover"
S3_PREFIX = "s3://esa-worldcover/v200/2021/map/"
TILE_DEG = 3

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


def tile_name(lon: float, lat: float) -> str:
    """Nome della tile 3°×3° che contiene il punto, secondo la griglia del produttore."""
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


def acquire(city_id: str, aoi_bbox: tuple[float, float, float, float] | None = None) -> dict[str, Any]:
    """Prepara l'acquisizione. Senza AOI non scarica e dichiara la lacuna."""
    if aoi_bbox is None:
        raise GapError(
            SOURCE_ID,
            "incompatible_geography",
            (
                f"nessun AOI per {city_id}: il perimetro ufficiale non è acquisito, "
                "e una bounding box non è la città (§1)"
            ),
        )
    return {
        "source_id": SOURCE_ID,
        "city_id": city_id,
        "s3_prefix": S3_PREFIX,
        "tiles_required": tiles_for_bbox(aoi_bbox),
        "note": (
            "Scaricare solo le tile che intersecano l'AOI con un client S3, poi "
            "ritagliare sull'AOI reale. Il ricampionamento di un raster "
            "categorico usa nearest neighbour."
        ),
    }
