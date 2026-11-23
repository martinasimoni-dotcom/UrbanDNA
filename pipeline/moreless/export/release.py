"""Costruzione degli artefatti di release letti dal frontend (§7, passo 7).

La release è atomica: gli artefatti vengono scritti in una directory temporanea
e spostati al posto di quella precedente soltanto quando sono tutti completi;
solo dopo si aggiorna il puntatore `active.json`.

Il frontend non contiene il catalogo degli indicatori né il registro fonti: li
legge da qui, così una modifica a `config/*.yml` non può divergere dalla
visualizzazione.
"""

from __future__ import annotations

import csv
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .. import config, records
from ..adapters import ADAPTERS
from ..indicators import registry
from ..paths import DOCS_DIR, RELEASES_DIR, release_dir

ARTEFACTS = (
    "manifest.json",
    "cities.json",
    "indicators.json",
    "sources.json",
    "records.json",
    "coverage.csv",
)


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _write_json(path: Path, payload: Any) -> None:
    path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def build_cities_payload() -> list[dict[str, Any]]:
    """Città per l'interfaccia, con lo stato reale del perimetro.

    `center` resta null finché il perimetro ufficiale non è acquisito: la mappa
    mondiale usa `label_point`, dichiarato come punto di etichetta proxy.
    """
    payload: list[dict[str, Any]] = []
    for city in config.cities():
        perimeter = city.get("perimeter") or {}
        payload.append(
            {
                "id": city["id"],
                "name": city["name"],
                "country": city["country"],
                "country_code": city.get("country_code"),
                "timezone": city["timezone"],
                "analysis_crs": city["analysis_crs"],
                "territorial_code": city.get("territorial_code"),
                "perimeter": {
                    "kind": perimeter.get("kind"),
                    "official_boundary": perimeter.get("official_boundary"),
                    "boundary_version": perimeter.get("boundary_version"),
                    "missing_reason": perimeter.get("missing_reason"),
                    "includes_islands": perimeter.get("includes_islands"),
                    "note": (perimeter.get("note") or "").strip() or None,
                    "candidate_source_ids": perimeter.get("candidate_source_ids") or [],
                },
                "center": city.get("center"),
                "label_point": city.get("label_point"),
                "local_source_ids": city.get("local_source_ids") or [],
            }
        )
    return payload


def build_indicators_payload() -> dict[str, Any]:
    """Catalogo per categoria, con formula, limiti e stato di implementazione."""
    implemented = set(registry.implemented())
    categories: list[dict[str, Any]] = []
    for category in config.categories():
        entries: list[dict[str, Any]] = []
        for indicator in config.indicators():
            if indicator.category_key != category["key"]:
                continue
            entries.append(
                {
                    "id": indicator.id,
                    "name": indicator.name,
                    "formula": indicator.formula,
                    "unit": indicator.unit,
                    "support": indicator.support,
                    "evidence_default": indicator.evidence_default,
                    "default_missing_reason": indicator.default_missing_reason,
                    "sources": list(indicator.sources),
                    "limits": indicator.limits,
                    "subseries": [dict(entry) for entry in indicator.subseries],
                    "compute_implemented": indicator.id in implemented,
                }
            )
        categories.append(
            {
                "id": category["id"],
                "key": category["key"],
                "name": category["name"],
                "color": category["color"],
                "indicators": entries,
            }
        )
    return {
        "method_version": config.method_version(),
        "categories": categories,
        "palette_note": (
            "Palette identitaria delle categorie, non una scala di valori. Gli "
            "indicatori quantitativi usano scale sequenziali o divergenti "
            "coerenti con unità e punto centrale."
        ),
    }


def build_sources_payload() -> dict[str, Any]:
    """Registro fonti apribile dall'interfaccia, con lo stato di verifica."""
    adapters = set(ADAPTERS)
    entries: list[dict[str, Any]] = []
    for source in config.sources():
        entries.append(
            {
                **{
                    key: value
                    for key, value in source.items()
                    if key not in {"notes", "candidate_attributes_note"}
                },
                "notes": (source.get("notes") or "").strip() or None,
                "adapter_available": source["source_id"] in adapters,
            }
        )
    return {
        "verification_date": config.sources_config()["verification_date"],
        "status_legend": {
            "V": "Pagina o scheda ufficiale aperta e leggibile; non certifica il download",
            "R": "Risorsa dati aperta dal verificatore; non equivale a QA completa",
            "L": "Collegamento al file risolto; formato non interpretato",
            "I": "Fonte individuata con accesso incompleto (403, 502, timeout)",
            "N": "Non verificato; nessuna disponibilità promessa",
        },
        "sources": entries,
    }


def build_coverage_rows(record_list: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Una riga per città × indicatore × sottoserie, con stato reale e fattibilità."""
    matrix = config.feasibility_config()["matrix"]
    city_names = {city["id"]: city["name"] for city in config.cities()}
    rows: list[dict[str, Any]] = []
    for record in record_list:
        indicator = config.indicator(record["indicator_id"])
        sub_entry = indicator.subseries_entry(record["subseries"]) or {}
        candidates = records.applicable_sources(indicator, record["city_id"])
        rows.append(
            {
                "city_id": record["city_id"],
                "city_name": city_names[record["city_id"]],
                "category_key": indicator.category_key,
                "category_name": indicator.category_name,
                "indicator_id": indicator.id,
                "indicator_name": indicator.name,
                "subseries": record["subseries"] or "",
                "unit": indicator.unit or "",
                "feasibility_code": matrix[record["city_id"]][indicator.category_key],
                "planned_evidence": sub_entry.get(
                    "evidence_default", indicator.evidence_default
                ),
                "value_state": "missing",
                "missing_reason": record["missing_reason"],
                "candidate_source_ids": " ".join(
                    entry["source_id"] for entry in candidates
                ),
                "candidate_source_status": " ".join(
                    f"{entry['source_id']}={entry.get('verification_status')}"
                    for entry in candidates
                ),
                "compute_implemented": str(
                    registry.get(indicator.id) is not None
                ).lower(),
                "method_version": record["method_version"],
            }
        )
    return rows


def _write_coverage_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        return
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def build_manifest(
    release_id: str, record_list: list[dict[str, Any]], coverage_rows: list[dict[str, Any]]
) -> dict[str, Any]:
    cities_config = config.cities_config()
    missing_by_reason: dict[str, int] = {}
    for row in coverage_rows:
        reason = row["missing_reason"] or "unknown"
        missing_by_reason[reason] = missing_by_reason.get(reason, 0) + 1

    return {
        "release_id": release_id,
        "built_at": _utcnow(),
        "method_version": config.method_version(),
        "grid": cities_config["grid"],
        "routing_defaults": cities_config["routing_defaults"],
        "city_ids": config.city_ids(),
        "counts": {
            "cities": len(config.city_ids()),
            "categories": len(config.categories()),
            "indicators": len(config.indicators()),
            "coverage_rows": len(coverage_rows),
            "records": len(record_list),
            "records_with_value": sum(
                1 for record in record_list if record["value"] is not None
            ),
            "indicators_implemented": len(registry.implemented()),
        },
        "missing_by_reason": dict(sorted(missing_by_reason.items())),
        "layers": [],
        "layers_note": (
            "Nessun layer pubblicato: nessun input è stato acquisito e validato. "
            "Il primo layer previsto è G01 copertura vegetata da WorldCover."
        ),
        "default_indicator_id": "G01",
        "attribution": [
            "© OpenStreetMap contributors (ODbL) — quando il layer OSM sarà pubblicato",
            "ESA WorldCover 2021 v200 (CC BY 4.0) — quando il layer sarà pubblicato",
        ],
        "basemap": {
            "configured": False,
            "note": (
                "MapLibre non fornisce una basemap globale di produzione: "
                "configurare VITE_BASEMAP_STYLE_URL con un servizio dalle "
                "proprie condizioni d'uso e conservarne l'attribuzione."
            ),
        },
        "artefacts": list(ARTEFACTS),
        "disclaimer": (
            "Release tracciabile di sola struttura: 11 città, 10 categorie e 70 "
            "indicatori con stati mancanti motivati. Nessun valore urbano è "
            "stato calcolato o pubblicato."
        ),
    }


def build_release(release_id: str = "draft", *, activate: bool = True) -> dict[str, Any]:
    record_list = records.initial_records(release_id)
    records.assert_unique(record_list)
    coverage_rows = build_coverage_rows(record_list)
    manifest = build_manifest(release_id, record_list, coverage_rows)

    target = release_dir(release_id)
    staging = target.with_name(f".{release_id}.staging")
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)

    _write_json(staging / "manifest.json", manifest)
    _write_json(staging / "cities.json", build_cities_payload())
    _write_json(staging / "indicators.json", build_indicators_payload())
    _write_json(staging / "sources.json", build_sources_payload())
    _write_json(staging / "records.json", record_list)
    _write_coverage_csv(staging / "coverage.csv", coverage_rows)

    missing = [name for name in ARTEFACTS if not (staging / name).exists()]
    if missing:
        shutil.rmtree(staging)
        raise RuntimeError(f"Release incompleta, nessuna pubblicazione: {missing}")

    if target.exists():
        shutil.rmtree(target)
    staging.rename(target)

    if activate:
        RELEASES_DIR.mkdir(parents=True, exist_ok=True)
        _write_json(
            RELEASES_DIR / "active.json",
            {"active_release_id": release_id, "updated_at": _utcnow()},
        )

    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    _write_coverage_csv(DOCS_DIR / "coverage.csv", coverage_rows)

    return {"release_dir": str(target), "manifest": manifest}
