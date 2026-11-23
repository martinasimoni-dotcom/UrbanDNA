"""Audit delle fonti: `docs/source-audit.csv`.

L'audit riporta ciò che il registro dichiara di avere accertato e lo confronta
con lo stato degli adapter. Non apre le pagine: una verifica di rete va
rieseguita esplicitamente e la sua data va scritta in `config/sources.yml`,
perché un risultato indicizzato non garantisce la disponibilità futura (§9).
"""

from __future__ import annotations

import csv
from typing import Any

from . import config
from .adapters import ADAPTERS
from .paths import DOCS_DIR

FIELDS = (
    "source_id",
    "ref",
    "scope",
    "city_ids",
    "producer",
    "verification_status",
    "access_error",
    "landing_url",
    "resource_url",
    "resource_resolved",
    "auth_required",
    "license",
    "license_status",
    "format",
    "native_support",
    "feeds_indicators",
    "adapter_available",
    "acquisition_status",
)


def acquisition_status(source: dict[str, Any]) -> str:
    """Stato di acquisizione, distinto dalla natura del valore (§1).

    Il Data Gap Explorer usa questi quattro stati per non confondere "fonte
    individuata" con "dato pubblicabile".
    """
    if not source.get("resource_url"):
        return "identified_not_resolved"
    if source.get("verification_status") == "I":
        return "identified_access_blocked"
    if source.get("resource_kind") == "s3_prefix":
        return "resolved_requires_client"
    if source.get("license_status") == "N":
        return "resolved_license_pending"
    if source["source_id"] in ADAPTERS:
        return "resolved_adapter_ready"
    return "resolved_no_adapter"


def rows() -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for source in config.sources():
        result.append(
            {
                "source_id": source["source_id"],
                "ref": source.get("ref", ""),
                "scope": source.get("scope", ""),
                "city_ids": " ".join(source.get("city_ids") or []),
                "producer": source.get("producer", ""),
                "verification_status": source.get("verification_status", ""),
                "access_error": source.get("access_error", ""),
                "landing_url": source.get("landing_url", ""),
                "resource_url": source.get("resource_url") or "",
                "resource_resolved": str(bool(source.get("resource_url"))).lower(),
                "auth_required": "" if source.get("auth_required") is None else str(
                    source["auth_required"]
                ).lower(),
                "license": source.get("license", ""),
                "license_status": source.get("license_status", ""),
                "format": source.get("format", ""),
                "native_support": source.get("native_support", ""),
                "feeds_indicators": " ".join(source.get("feeds_indicators") or []),
                "adapter_available": str(source["source_id"] in ADAPTERS).lower(),
                "acquisition_status": acquisition_status(source),
            }
        )
    return result


def write_csv() -> str:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    path = DOCS_DIR / "source-audit.csv"
    data = rows()
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(FIELDS))
        writer.writeheader()
        writer.writerows(data)
    return str(path)


def summary() -> dict[str, Any]:
    data = rows()
    by_status: dict[str, int] = {}
    for row in data:
        by_status[row["acquisition_status"]] = by_status.get(row["acquisition_status"], 0) + 1
    return {
        "sources": len(data),
        "verification_date": config.sources_config()["verification_date"],
        "by_acquisition_status": dict(sorted(by_status.items())),
        "adapters_available": sorted(ADAPTERS),
    }
