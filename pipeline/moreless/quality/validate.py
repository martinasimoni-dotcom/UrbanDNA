"""Validazione dei record rispetto al contratto dati.

Usa `jsonschema` se disponibile; altrimenti applica i controlli invarianti in
puro Python, così la validazione non diventa opzionale per mancanza di una
dipendenza. I controlli invarianti sono quelli che la specifica tratta come
errori di sostanza, non di formato.
"""

from __future__ import annotations

import json
from typing import Any

from ..paths import SCHEMAS_DIR
from ..records import MISSING_REASONS, record_key

SCHEMA_PATH = SCHEMAS_DIR / "indicator-record.schema.json"

PERCENT_UNITS = {"%", "% residenti; anche min", "% e min", "% popolazione", "% famiglie", "% classi"}


class ValidationError(Exception):
    pass


def load_schema() -> dict[str, Any]:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def invariant_errors(record: dict[str, Any]) -> list[str]:
    """Controlli che non dipendono dallo schema JSON."""
    errors: list[str] = []

    evidence = record.get("evidence_type")
    value = record.get("value")
    reason = record.get("missing_reason")

    if evidence == "missing":
        if value is not None:
            errors.append("evidence_type=missing con un valore non nullo")
        if reason not in MISSING_REASONS:
            errors.append(f"missing_reason assente o non ammesso: {reason!r}")
    else:
        if reason is not None:
            errors.append("missing_reason presente su un record con valore")
        if value is None:
            errors.append("valore nullo senza evidence_type=missing: usare missing")

    # Zero non è un sostituto di null: è ammesso solo con copertura dichiarata.
    if value == 0 and record.get("coverage_fraction") is None:
        errors.append("valore zero senza coverage_fraction: zero richiede completezza accertata")

    coverage = record.get("coverage_fraction")
    if coverage is not None and not 0.0 <= coverage <= 1.0:
        errors.append(f"coverage_fraction fuori da [0,1]: {coverage}")

    if isinstance(value, (int, float)) and record.get("unit") in PERCENT_UNITS:
        if not 0.0 <= float(value) <= 100.0:
            errors.append(f"percentuale fuori da [0,100]: {value}")

    denominator = record.get("denominator")
    if denominator == 0 and value is not None:
        errors.append("denominatore zero con un valore calcolato: deve produrre null")

    if evidence == "observed":
        method = (record.get("aggregation_method") or "").lower()
        if any(token in method for token in ("routing", "disaggregat", "model")):
            errors.append(
                "evidence_type=observed su un routing o una disaggregazione modellata"
            )

    return errors


def validate_records(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Valida schema, invarianti e unicità delle chiavi. Non corregge nulla."""
    problems: list[dict[str, Any]] = []

    try:
        import jsonschema  # type: ignore

        validator = jsonschema.Draft202012Validator(load_schema())
        schema_available = True
    except ImportError:
        validator = None
        schema_available = False

    seen: dict[tuple, int] = {}
    for index, record in enumerate(records):
        errors = invariant_errors(record)
        if validator is not None:
            errors.extend(
                f"schema: {error.message}" for error in validator.iter_errors(record)
            )
        key = record_key(record)
        if key in seen:
            errors.append(f"chiave duplicata, già vista alla riga {seen[key]}")
        else:
            seen[key] = index
        if errors:
            problems.append({"index": index, "key": list(key), "errors": errors})

    return {
        "records": len(records),
        "schema_validated": schema_available,
        "invalid_records": len(problems),
        "problems": problems,
    }


def validate_cell_series(
    *,
    indicator_id: str,
    unit: str | None,
    cells: dict[str, Any],
    gaps: dict[str, Any],
    coverage_threshold: float,
) -> list[str]:
    """Controlli sui valori per cella, che non passano dallo schema dei record.

    Le celle pubblicate non finiscono in `records.json` (sarebbero decine di
    migliaia di righe): senza questi controlli resterebbero l'unica parte della
    release non verificata.
    """
    errors: list[str] = []

    overlap = set(cells) & set(gaps)
    if overlap:
        errors.append(
            f"{indicator_id}: {len(overlap)} celle sono insieme pubblicate e in lacuna"
        )

    for cell_id, entry in cells.items():
        value = entry.get("v")
        coverage = entry.get("c")
        if value is None:
            errors.append(f"{indicator_id}/{cell_id}: pubblicata senza valore")
            continue
        if coverage is None:
            errors.append(f"{indicator_id}/{cell_id}: valore senza coverage_fraction")
        elif coverage < coverage_threshold:
            errors.append(
                f"{indicator_id}/{cell_id}: copertura {coverage} sotto la soglia "
                f"{coverage_threshold}"
            )
        if unit == "%" and not 0.0 <= float(value) <= 100.0:
            errors.append(f"{indicator_id}/{cell_id}: percentuale fuori da [0,100]: {value}")
        if entry.get("d") in (0, 0.0):
            errors.append(f"{indicator_id}/{cell_id}: denominatore zero con un valore")

    for cell_id, reason in gaps.items():
        if reason not in MISSING_REASONS:
            errors.append(f"{indicator_id}/{cell_id}: motivo di lacuna non ammesso: {reason}")

    return errors
