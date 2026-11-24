"""Deposito dei bundle calcolati, fra la fase Compute e la fase Publish.

`moreless build` scrive qui; `moreless export` legge da qui. La separazione è
quella della pipeline della specifica: l'esportazione non ricalcola nulla, così
una release è riproducibile dagli artefatti intermedi e il calcolo pesante non
si ripete a ogni pubblicazione.

I file in `data/processed/` sono rigenerabili e non versionati.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..paths import DATA_PROCESSED

INDICATORS_DIR = DATA_PROCESSED / "indicators"


def path_for(city_id: str, bundle: str) -> Path:
    return INDICATORS_DIR / f"{city_id}-{bundle}.json"


def save(city_id: str, bundle: str, payload: dict[str, Any]) -> Path:
    INDICATORS_DIR.mkdir(parents=True, exist_ok=True)
    target = path_for(city_id, bundle)
    target.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return target


def load(city_id: str, bundle: str) -> dict[str, Any] | None:
    target = path_for(city_id, bundle)
    if not target.exists():
        return None
    return json.loads(target.read_text(encoding="utf-8"))


def available() -> list[tuple[str, str]]:
    """Coppie (city_id, bundle) già calcolate e disponibili per la pubblicazione."""
    if not INDICATORS_DIR.exists():
        return []
    found: list[tuple[str, str]] = []
    for path in sorted(INDICATORS_DIR.glob("*-*.json")):
        city_id, _, bundle = path.stem.rpartition("-")
        if city_id and bundle:
            found.append((city_id, bundle))
    return found
