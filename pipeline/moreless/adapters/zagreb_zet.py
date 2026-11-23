"""Adapter L10 — fermate autobus ZET di Zagabria (GeoJSON, licenza OD).

È la prima fonte locale del registro con una `resource_url` risolta e una
licenza accertata, quindi è l'adapter su cui verificare la catena fetch →
validate prima di estendere alle altre città.

Alimenta T01 solo in combinazione con una rete pedonale e una popolazione:
le fermate da sole non producono né frequenza (T02) né accessibilità (T06).
"""

from __future__ import annotations

import json
from typing import Any

from .base import GapError, fetch

SOURCE_ID = "src-L10-zagreb-zet-stops"
CITY_ID = "zagreb"
FILENAME = "data.geojson"


def acquire() -> dict[str, Any]:
    """Scarica e valida le fermate. Nessuna geometria viene corretta in silenzio."""
    result = fetch(SOURCE_ID, filename=FILENAME)
    with open(result.path, "r", encoding="utf-8") as handle:
        payload = json.load(handle)
    report = validate(payload)
    return {
        "source_id": SOURCE_ID,
        "city_id": CITY_ID,
        "sha256": result.sha256,
        "downloaded_at": result.downloaded_at,
        "resource_url": result.resource_url,
        "from_cache": result.from_cache,
        **report,
    }


def validate(payload: dict[str, Any]) -> dict[str, Any]:
    """Controlli minimi di schema e coordinate, con esiti registrati, non corretti."""
    if payload.get("type") != "FeatureCollection":
        raise GapError(SOURCE_ID, "download_failed", "il file non è una FeatureCollection")

    features = payload.get("features") or []
    if not features:
        raise GapError(SOURCE_ID, "insufficient_coverage", "FeatureCollection vuota")

    points = 0
    out_of_range = 0
    missing_geometry = 0
    for feature in features:
        geometry = feature.get("geometry") or {}
        coordinates = geometry.get("coordinates")
        if geometry.get("type") != "Point" or not coordinates:
            missing_geometry += 1
            continue
        lon, lat = coordinates[0], coordinates[1]
        points += 1
        # Finestra geografica larga su Zagabria: serve a intercettare inversioni
        # lon/lat o un CRS inatteso, non a validare la posizione di ogni fermata.
        if not (15.5 <= lon <= 16.4 and 45.6 <= lat <= 46.1):
            out_of_range += 1

    return {
        "features_total": len(features),
        "points_valid": points,
        "features_without_point_geometry": missing_geometry,
        "points_outside_expected_window": out_of_range,
        "known_fraction_geometry": (points / len(features)) if features else None,
        "feeds_indicators": ["T01"],
        "note": (
            "Fermate come dato osservato. Frequenza e accessibilità non sono "
            "deducibili da questo file: restano M."
        ),
    }
