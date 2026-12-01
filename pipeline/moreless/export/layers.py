"""Artefatti di mappa: griglia GeoJSON e descrittori di layer.

Scelte di pubblicazione, tutte dichiarate:

  - una sola geometria per città, riusata da tutti gli indicatori della griglia:
    scaricare quattro volte le stesse celle per quattro indicatori sarebbe uno
    spreco e renderebbe incoerenti le selezioni;
  - nelle proprietà di ogni cella viaggiano l'ID e i valori pubblicati, non i
    metadati ripetuti (unità, fonte, periodo, licenza), che stanno una volta
    sola nel manifest e nei file di dettaglio;
  - una cella senza valore NON riceve la proprietà: l'assenza è assenza, e il
    layer di mappa la disegna con il bordo tratteggiato grigio invece di un
    colore della scala;
  - le celle sono riproiettate in WGS84 solo per la visualizzazione; ogni
    conteggio è avvenuto nel CRS metrico locale.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pyproj import Transformer

# Sequential scales for a black background: the lowest value is a very dark tone of the
# dimension's hue, still distinguishable from the black background and from
# the flat grey of not-applicable cells, and the scale climbs to vivid colours. A light start
# would turn a whole city into a pale block. Not the categorical palette of the
# dimensions, which identifies and does not order.
RAMPS: dict[str, list[str]] = {
    "vegetation": ["#0f2e1c", "#17572f", "#23913f", "#46c855", "#92e854", "#d9ff5e"],
    "water": ["#11385c", "#0f5a96", "#1678c2", "#2eaef0", "#6fdcff", "#c2f6ff"],
    "walk": ["#0f1806", "#26400d", "#467515", "#74ad22", "#a8dc46", "#e3ff8f"],
    "transit": ["#06101f", "#0c2850", "#134a8f", "#1f78d1", "#5aaaff", "#bfe0ff"],
    "access": ["#120a1f", "#2c1652", "#4f2894", "#7e45d6", "#b78cff", "#e7d6ff"],
    "heat": ["#1c0a05", "#4d1408", "#8f220b", "#d1400f", "#ff7a1a", "#ffd166"],
    "morphology": ["#1f0d1c", "#4a1640", "#82206e", "#c22f9c", "#f070d0", "#ffc2f0"],
    "builtup": ["#1a1408", "#4a3510", "#8a5c16", "#c98a24", "#f2b84b", "#ffe39a"],
    "population": ["#1c0f16", "#4a1a30", "#8a2b4c", "#d1475c", "#ff8c4a", "#ffd56b"],
    "fragmentation": ["#2a1850", "#47267f", "#6e38b8", "#a255f0", "#dc8dff", "#f7cdff"],
}

# Fallback by the first letter of the indicator id (its dimension), then a neutral access ramp.
RAMP_BY_DIMENSION: dict[str, str] = {"W": "walk", "T": "transit", "A": "access", "R": "access", "M": "morphology", "C": "heat", "S": "access"}

RAMP_BY_INDICATOR: dict[str, str] = {
    "POP": "population",
    "M03": "morphology",
    "C01": "heat",
    "C02": "heat",
    "M04": "morphology",
    "M02S": "morphology",
    "G07P": "builtup",
    "G01": "vegetation",
    "G02": "vegetation",
    "G03": "water",
    "G06": "fragmentation",
}

PERCENT_BREAKS = [0.0, 10.0, 25.0, 50.0, 75.0, 100.0]


def _quantile(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = (len(ordered) - 1) * q
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    weight = position - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def legend_for(indicator_id: str, unit: str | None, values: list[float]) -> dict[str, Any]:
    """Stop della legenda: fissi per le percentuali, su quantili altrimenti.

    I break su quantili vengono registrati nel manifest, perché dipendono dai
    dati di questa release e cambierebbero con un'altra popolazione di
    riferimento.
    """
    ramp = RAMPS[RAMP_BY_INDICATOR.get(indicator_id, RAMP_BY_DIMENSION.get(indicator_id[:1], "access"))]
    if unit == "%":
        breaks = PERCENT_BREAKS
        basis = "fixed_percent_breaks"
    else:
        quantiles = [0.0, 0.1, 0.25, 0.5, 0.75, 0.9]
        breaks = [round(_quantile(values, q), 2) for q in quantiles]
        # Break ripetuti renderebbero la scala non monotona: si deduplicano.
        deduped: list[float] = []
        for value in breaks:
            if not deduped or value > deduped[-1]:
                deduped.append(value)
        breaks = deduped
        basis = "quantiles_of_published_cells_in_this_release"

    stops = [
        {
            "value": break_value,
            "color": ramp[min(index, len(ramp) - 1)],
            "label": f"{break_value:g}{'%' if unit == '%' else ''}",
        }
        for index, break_value in enumerate(breaks)
    ]
    return {
        "kind": "sequential",
        "basis": basis,
        "stops": stops,
        "missing_color": "#5b6472",
        "missing_label": "Data not available",
        # A cell with no land is not missing data: it is drawn flat, not hatched.
        "not_applicable_color": "#4a4f56",
        "not_applicable_label": "Not applicable (no land)",
    }


def write_grid_geojson(
    *,
    target: Path,
    grid: dict[str, Any],
    series: dict[str, dict[str, Any]],
    gaps: dict[str, dict[str, str]] | None = None,
) -> dict[str, Any]:
    """Scrive la griglia in WGS84 con i soli valori pubblicati per cella.

    `gaps` lets a cell say which indicators are not applicable to it (`na`, a comma
    separated list of indicator ids). It is how the map tells a cell with no land, which
    is not applicable, from a cell with missing data, which is hatched.
    """
    transformer = Transformer.from_crs(grid["analysis_crs"], "EPSG:4326", always_xy=True)
    features: list[dict[str, Any]] = []

    for cell in grid["cells"]:
        min_x, min_y, max_x, max_y = cell["bounds"]
        xs = [min_x, max_x, max_x, min_x, min_x]
        ys = [min_y, min_y, max_y, max_y, min_y]
        lons, lats = transformer.transform(xs, ys)
        ring = [[round(lon, 6), round(lat, 6)] for lon, lat in zip(lons, lats)]

        properties: dict[str, Any] = {"id": cell["id"]}
        for indicator_id, cells in series.items():
            entry = cells.get(cell["id"])
            if entry is not None:
                properties[indicator_id] = entry["v"]
        if gaps:
            not_applicable = [
                indicator_id
                for indicator_id, reasons in gaps.items()
                if reasons.get(cell["id"]) == "not_applicable"
            ]
            if not_applicable:
                properties["na"] = ",".join(not_applicable)

        features.append(
            {
                "type": "Feature",
                "id": cell["id"],
                "geometry": {"type": "Polygon", "coordinates": [ring]},
                "properties": properties,
            }
        )

    payload = {
        "type": "FeatureCollection",
        "metadata": {
            "grid_size_m": grid["size_m"],
            "analysis_crs": grid["analysis_crs"],
            "display_crs": "EPSG:4326",
            "note": (
                "Geometries reprojected for display only. A cell without the property of an "
                "indicator has no published value. The `na` property lists the indicators for "
                "which the cell is not applicable, which is different from missing data."
            ),
        },
        "features": features,
    }
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return {"features": len(features), "bytes": target.stat().st_size}


def write_cell_details(
    *,
    target_dir: Path,
    city_id: str,
    indicator_id: str,
    unit: str | None,
    period: str,
    source_ids: list[str],
    aggregation_method: str,
    native_resolution_m: float,
    grid_size_m: int,
    coverage_threshold: float,
    cells: dict[str, Any],
    gaps: dict[str, str],
    method_version: str,
    release_id: str,
) -> dict[str, Any]:
    """Dettaglio per cella: i metadati stanno una volta sola, in testa al file."""
    payload = {
        "city_id": city_id,
        "indicator_id": indicator_id,
        "unit": unit,
        "period": period,
        "source_period": period,
        "evidence_type": "proxy",
        "source_ids": source_ids,
        "native_support": f"grid_{grid_size_m}m",
        "native_resolution_m": native_resolution_m,
        "aggregation_method": aggregation_method,
        "coverage_threshold": coverage_threshold,
        "method_version": method_version,
        "release_id": release_id,
        "fields": {
            "v": "value",
            "c": "coverage_fraction",
            "n": "numerator, in the units of the indicator",
            "d": "denominator, in the units of the indicator",
            "p": "1 if the cell lies only partly inside the perimeter",
        },
        "cells": cells,
        "gaps": gaps,
    }
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / f"{indicator_id}.json"
    target.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return {"cells": len(cells), "gaps": len(gaps), "bytes": target.stat().st_size}


def focus_bbox_wgs84(grid: dict[str, Any], published_ids: set[str]) -> list[float] | None:
    """Bounding box, in WGS 84, of the cells that have a published value.

    The map frames the city on this box, not on the perimeter: a perimeter that
    includes open sea would otherwise leave the city small and off-centre on an empty
    field. Gap cells are left out too, so a stray block of unclassified sea cannot
    stretch the view. None when no cell is published.
    """
    xs: list[float] = []
    ys: list[float] = []
    for cell in grid["cells"]:
        if cell["id"] in published_ids:
            min_x, min_y, max_x, max_y = cell["bounds"]
            xs += [min_x, max_x]
            ys += [min_y, max_y]
    if not xs:
        return None
    transformer = Transformer.from_crs(grid["analysis_crs"], "EPSG:4326", always_xy=True)
    corners = [
        transformer.transform(x, y)
        for x in (min(xs), max(xs))
        for y in (min(ys), max(ys))
    ]
    lons = [lon for lon, _ in corners]
    lats = [lat for _, lat in corners]
    return [round(min(lons), 6), round(min(lats), 6), round(max(lons), 6), round(max(lats), 6)]
