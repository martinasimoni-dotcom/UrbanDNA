"""Costruzione dei record indicatore secondo il contratto dati (§7).

Invariante del primo rilascio: ogni combinazione città × indicatore × sottoserie
nasce come record mancante con `value: null` e un `missing_reason` motivato. Un
record viene promosso a `observed` o `proxy` soltanto da un calcolo eseguito su
input eleggibili e passato per il QA. Nessuna funzione di questo modulo inventa
valori, periodi o coperture.
"""

from __future__ import annotations

from typing import Any, Iterable

from . import config

EVIDENCE_CODE_TO_TYPE = {"O": "observed", "P": "proxy", "M": "missing"}

MISSING_REASONS = {
    "not_sourced",
    "access_blocked",
    "license_pending",
    "insufficient_coverage",
    "not_applicable",
    "suppressed",
    "incompatible_period",
    "incompatible_geography",
    "download_failed",
}


def applicable_sources(indicator: config.Indicator, city_id: str) -> list[dict[str, Any]]:
    """Fonti del registro citate dall'indicatore e pertinenti alla città.

    Una fonte locale di un'altra città non è pertinente: citarla gonfierebbe la
    fattibilità apparente.
    """
    result: list[dict[str, Any]] = []
    for source_id in indicator.sources:
        try:
            entry = config.source(source_id)
        except KeyError:
            continue
        city_ids = entry.get("city_ids")
        if city_ids and city_id not in city_ids:
            continue
        result.append(entry)
    return result


def infer_missing_reason(indicator: config.Indicator, city_id: str) -> str:
    """Motivo del dato mancante, dedotto solo da fatti registrati.

    L'ordine è deliberato: un limite metodologico dichiarato
    (`default_missing_reason`) prevale su qualunque stato di accesso, perché
    quell'indicatore resterebbe M anche con la fonte scaricata.
    """
    if indicator.default_missing_reason:
        return indicator.default_missing_reason

    candidates = applicable_sources(indicator, city_id)
    if not candidates:
        return "not_sourced"

    statuses = {entry.get("verification_status") for entry in candidates}
    if statuses and statuses <= {"I"}:
        return "access_blocked"

    licenses = {entry.get("license_status") for entry in candidates}
    if licenses and licenses <= {"N"}:
        return "license_pending"

    # Fonte individuata e leggibile, ma nulla è ancora stato scaricato e validato.
    return "not_sourced"


def missing_record(
    *,
    city_id: str,
    indicator: config.Indicator,
    subseries: str | None,
    area_id: str = "city",
    release_id: str = "draft",
    missing_reason: str | None = None,
) -> dict[str, Any]:
    """Record mancante valido: non è un risultato urbano, è una lacuna dichiarata."""
    sub_entry = indicator.subseries_entry(subseries) or {}
    reason = (
        missing_reason
        or sub_entry.get("default_missing_reason")
        or infer_missing_reason(indicator, city_id)
    )
    if reason not in MISSING_REASONS:
        raise ValueError(f"missing_reason non ammesso: {reason}")

    return {
        "city_id": city_id,
        "area_id": area_id,
        "indicator_id": indicator.id,
        "subseries": subseries,
        "period": None,
        "value": None,
        "unit": indicator.unit,
        "evidence_type": "missing",
        "source_ids": [],
        "source_period": None,
        "native_support": None,
        "native_resolution_m": None,
        "aggregation_method": None,
        "coverage_fraction": None,
        "sample_n": None,
        "numerator": None,
        "denominator": None,
        "missing_reason": reason,
        "method_version": config.method_version(),
        "computed_at": None,
        "release_id": release_id,
    }


def initial_records(release_id: str = "draft") -> list[dict[str, Any]]:
    """Le 770 righe città × indicatore, più una riga per ogni sottoserie."""
    records: list[dict[str, Any]] = []
    for city_id in config.city_ids():
        for indicator in config.indicators():
            for subseries in indicator.subseries_ids:
                records.append(
                    missing_record(
                        city_id=city_id,
                        indicator=indicator,
                        subseries=subseries,
                        release_id=release_id,
                    )
                )
    return records


def record_key(record: dict[str, Any]) -> tuple:
    """Chiave del contratto dati: una riga per questa combinazione."""
    return (
        record["city_id"],
        record["area_id"],
        record["indicator_id"],
        record["subseries"],
        record["period"],
        record["method_version"],
    )


def assert_unique(records: Iterable[dict[str, Any]]) -> None:
    seen: set[tuple] = set()
    for record in records:
        key = record_key(record)
        if key in seen:
            raise ValueError(f"Chiave duplicata nel contratto dati: {key}")
        seen.add(key)
