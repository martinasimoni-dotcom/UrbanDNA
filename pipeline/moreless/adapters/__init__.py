"""Adapter per fonte. Un adapter che non può acquisire solleva `GapError`.

Priorità iniziale dichiarata nella specifica: WorldCover COG, GHSL raster,
Overture/OSM snapshot, CBS CSV, Generalitat XLSX, Zagreb GeoJSON/CSV. Le fonti
con stato `I` nel registro richiedono verifica manuale prima di un adapter.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from . import worldcover, zagreb_zet
from .base import FetchResult, GapError, fetch, read_cached

ADAPTERS: dict[str, Callable[..., dict[str, Any]]] = {
    zagreb_zet.SOURCE_ID: zagreb_zet.acquire,
    worldcover.SOURCE_ID: worldcover.acquire,
}

__all__ = [
    "ADAPTERS",
    "FetchResult",
    "GapError",
    "fetch",
    "read_cached",
    "worldcover",
    "zagreb_zet",
]
