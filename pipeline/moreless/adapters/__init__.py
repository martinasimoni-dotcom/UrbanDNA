"""Adapter per fonte. Un adapter che non può acquisire solleva `GapError`.

Priorità iniziale dichiarata nella specifica: WorldCover COG, GHSL raster,
Overture/OSM snapshot, CBS CSV, Generalitat XLSX, Zagreb GeoJSON/CSV. Le fonti
con stato `I` nel registro richiedono verifica manuale prima di un adapter.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from . import cbs_boundary, worldcover, zagreb_zet
from .base import FetchResult, GapError, fetch, fetch_url, http_get, read_cached

ADAPTERS: dict[str, Callable[..., dict[str, Any]]] = {
    cbs_boundary.SOURCE_ID: cbs_boundary.acquire,
    zagreb_zet.SOURCE_ID: zagreb_zet.acquire,
    worldcover.SOURCE_ID: worldcover.acquire,
}

# Adapter che richiedono il `city_id`, perche dipendono dall'AOI della citta.
CITY_SCOPED_ADAPTERS = {worldcover.SOURCE_ID}

__all__ = [
    "ADAPTERS",
    "CITY_SCOPED_ADAPTERS",
    "cbs_boundary",
    "fetch_url",
    "http_get",
    "FetchResult",
    "GapError",
    "fetch",
    "read_cached",
    "worldcover",
    "zagreb_zet",
]
