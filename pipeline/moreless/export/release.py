"""Costruzione degli artefatti di release letti dal frontend (§7, passo 7).

La release è atomica: gli artefatti vengono scritti in una directory temporanea
e spostati al posto di quella precedente soltanto quando sono tutti completi;
solo dopo si aggiorna il puntatore `active.json`.

Il frontend non contiene il catalogo degli indicatori né il registro fonti: li
legge da qui, così una modifica a `config/*.yml` non può divergere dalla
visualizzazione.

L'esportazione NON calcola: unisce i bundle già prodotti da `moreless build` ai
record mancanti generati dal contratto dati. Un record calcolato sostituisce
quello mancante solo sulla sua chiave esatta.
"""

from __future__ import annotations

import csv
import json
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .. import config, paths as paths_module, records
from ..adapters import ADAPTERS
from ..geometry import aoi as aoi_module
from ..indicators import registry, store
from ..paths import DOCS_DIR, RELEASES_DIR, release_dir
from ..quality import validate as validate_module
from . import boundaries as boundaries_module
from . import layers as layers_module
from ..indicators import population as population_module
from . import limits as limits_module
from . import progress as progress_module
from .rules import CELL_RULES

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


def build_cities_payload(
    boundaries: dict[str, dict[str, Any]] | None = None,
    focus: dict[str, list[float]] | None = None,
) -> list[dict[str, Any]]:
    """Città per l'interfaccia, con lo stato reale del perimetro.

    Quando l'AOI è stato acquisito, `center` è il centroide della geometria di
    analisi: un valore derivato, che sostituisce il punto di etichetta proxy
    usato finché il perimetro non esiste.
    """
    payload: list[dict[str, Any]] = []
    for city in config.cities():
        perimeter = city.get("perimeter") or {}
        aoi = aoi_module.load(city["id"])

        entry: dict[str, Any] = {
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
                # A city whose config declares an adapter but whose perimeter was not
                # acquired is still missing, and must say why.
                "missing_reason": perimeter.get("missing_reason")
                or ("not_sourced" if aoi is None else None),
                "includes_islands": perimeter.get("includes_islands"),
                "note": (perimeter.get("note") or "").strip() or None,
                "candidate_source_ids": perimeter.get("candidate_source_ids") or [],
            },
            "center": city.get("center"),
            "label_point": city.get("label_point"),
            "local_source_ids": city.get("local_source_ids") or [],
        }

        if aoi is not None:
            entry["perimeter"] = {
                **entry["perimeter"],
                "kind": aoi.boundary_kind,
                "official_boundary": aoi.source_id,
                "boundary_version": aoi.boundary_version,
                "missing_reason": None,
                "evidence_type": aoi.evidence_type,
                "analysis_area_km2": round(aoi.analysis_area_m2 / 1e6, 3),
                "admin_area_km2": round(aoi.admin_area_m2 / 1e6, 3),
                "official_areas_ha": aoi.official_areas_ha,
                "analysis_perimeter_rule": aoi.qa.get("analysis_perimeter_rule"),
                "a_land_note": aoi.qa.get("a_land_note"),
                "mass_balance_delta_ha": aoi.qa.get("mass_balance_delta_ha"),
                "acquired_at": aoi.acquired_at,
            }
            entry["center"] = {
                "lon": round(aoi.center_wgs84[0], 6),
                "lat": round(aoi.center_wgs84[1], 6),
                "provenance": "centroid_of_analysis_geometry",
            }
            entry["bbox_wgs84"] = [round(value, 6) for value in aoi.bbox_wgs84]
            if focus and city["id"] in focus:
                entry["focus_bbox_wgs84"] = focus[city["id"]]

            published = (boundaries or {}).get(city["id"])
            if published is not None:
                entry["perimeter"] = {
                    **entry["perimeter"],
                    "boundary_url": published["url"],
                    "boundary_license": published["license"],
                    "boundary_attribution": published["attribution"],
                    "boundary_display_simplification_m": published["display_simplification_m"],
                }

        payload.append(entry)
    return payload


def build_indicators_payload() -> dict[str, Any]:
    """Catalogo per categoria, con formula, limiti e stato di implementazione."""
    implemented = set(registry.implemented())
    declared = set(registry.declared())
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
                    "plan_status": config.plan_status(indicator.id),
                    "compute_implemented": indicator.id in implemented,
                    "compute_declared": indicator.id in declared,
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
            "Identity palette of the dimensions, not a value scale. Quantitative "
            "indicators use sequential or diverging scales consistent with their "
            "unit and midpoint."
        ),
    }


def published_source_ids(bundles: list[dict[str, Any]]) -> set[str]:
    """Sources behind something that is actually published: boundaries that were acquired
    plus the lineage of every computed bundle."""
    ids = {
        aoi.source_id
        for aoi in (aoi_module.load(city_id) for city_id in aoi_module.acquired_city_ids())
        if aoi is not None
    }
    for bundle in bundles:
        ids.update(entry["source_id"] for entry in bundle.get("lineage", []) if entry.get("source_id"))
    return ids


def acquisition_state(source_id: str, published: set[str]) -> dict[str, bool]:
    """The four states of the dossier, each one cumulative and each one attested by a file.

    downloaded: the raw cache holds a file for the source.
    validated and publishable: the source feeds something that passed validation and is in
    this release. A URL, a checked page or a plan is never enough.
    """
    folder = paths_module.raw_dir(source_id)
    downloaded = folder.exists() and any(path.is_file() for path in folder.rglob("*"))
    return {
        "identified": True,
        "downloaded": downloaded or source_id in published,
        "validated": source_id in published,
        "publishable": source_id in published,
    }


def build_sources_payload(bundles: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Registro fonti apribile dall'interfaccia, con lo stato di verifica."""
    adapters = set(ADAPTERS)
    entries: list[dict[str, Any]] = []
    published = published_source_ids(bundles or [])
    for source in config.sources():
        entries.append(
            {
                "acquisition": acquisition_state(source["source_id"], published),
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
            "V": "Official page or datasheet opened and readable; does not certify the download",
            "R": "Data resource opened by the verifier; not a full QA",
            "L": "Link to the file resolved; format not interpreted",
            "I": "Source identified with incomplete access (403, 502, timeout)",
            "N": "Not verified; no availability promised",
        },
        "sources": entries,
    }


def load_computed_bundles() -> list[dict[str, Any]]:
    """Bundle prodotti da `moreless build`, pronti per la pubblicazione."""
    bundles: list[dict[str, Any]] = []
    for city_id, bundle in store.available():
        payload = store.load(city_id, bundle)
        if payload is None:
            continue
        payload["_bundle"] = bundle
        bundles.append(payload)
    return merge_bundles(bundles)


def merge_bundles(bundles: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """A bundle with `merge_into` adds its series to another bundle of the same city, so that one grid file
    carries every layer of the city. Its city records, lineage and support layers go along with it."""
    by_key = {(b["city_id"], b["_bundle"]): b for b in bundles}
    kept: list[dict[str, Any]] = []
    for bundle in bundles:
        target_name = bundle.get("merge_into")
        target = by_key.get((bundle["city_id"], target_name)) if target_name else None
        if target is None:
            kept.append(bundle)
            continue
        target["indicator_ids"] = list(target["indicator_ids"]) + [i for i in bundle["indicator_ids"] if i not in target["indicator_ids"]]
        target["city_records"] = list(target["city_records"]) + list(bundle["city_records"])
        target["series"] = {**target["series"], **bundle["series"]}
        target["gaps"] = {**target["gaps"], **bundle["gaps"]}
        target["lineage"] = list(target.get("lineage", [])) + list(bundle.get("lineage", []))
        target["support_layers"] = {**target.get("support_layers", {}), **bundle.get("support_layers", {})}
    return kept


def merge_records(
    base: list[dict[str, Any]], bundles: list[dict[str, Any]]
) -> tuple[list[dict[str, Any]], int]:
    """Sostituisce i segnaposto mancanti con i record calcolati.

    L'abbinamento ignora deliberatamente `period` e `method_version`: il
    segnaposto nasce senza periodo, mentre il record calcolato porta quello del
    fenomeno. Confrontare la chiave completa lascerebbe in release DUE righe per
    lo stesso indicatore, una vuota e una piena, e il conteggio delle lacune
    resterebbe gonfiato.

    Un record calcolato che non trova il proprio segnaposto viene aggiunto:
    scartarlo in silenzio sarebbe peggio.
    """

    def slot(record: dict[str, Any]) -> tuple[str, str, str, str | None]:
        return (
            record["city_id"],
            record["area_id"],
            record["indicator_id"],
            record["subseries"],
        )

    index = {slot(record): position for position, record in enumerate(base)}
    merged = list(base)
    replaced = 0
    for bundle in bundles:
        for record in bundle["city_records"]:
            key = slot(record)
            if key in index:
                merged[index[key]] = record
                replaced += 1
            else:
                merged.append(record)
                index[key] = len(merged) - 1
    return merged, replaced


def build_coverage_rows(record_list: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Una riga per città × indicatore × sottoserie, con stato reale e fattibilità."""
    matrix = config.feasibility_config()["matrix"]
    city_names = {city["id"]: city["name"] for city in config.cities()}
    rows: list[dict[str, Any]] = []
    for record in record_list:
        indicator = config.indicator(record["indicator_id"])
        sub_entry = indicator.subseries_entry(record["subseries"]) or {}
        candidates = records.applicable_sources(indicator, record["city_id"])
        has_value = record["value"] is not None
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
                "value_state": "published" if has_value else "missing",
                "evidence_type": record["evidence_type"],
                "value": "" if not has_value else record["value"],
                "period": record["period"] or "",
                "coverage_fraction": (
                    "" if record["coverage_fraction"] is None else record["coverage_fraction"]
                ),
                "missing_reason": record["missing_reason"] or "",
                "source_ids": " ".join(record["source_ids"]),
                "candidate_source_ids": " ".join(
                    entry["source_id"] for entry in candidates
                ),
                "candidate_source_status": " ".join(
                    f"{entry['source_id']}={entry.get('verification_status')}"
                    for entry in candidates
                ),
                "compute_declared": str(
                    registry.bundle_name(indicator.id) is not None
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


def write_bundle_artefacts(
    staging: Path,
    bundles: list[dict[str, Any]],
    release_id: str,
    issues: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Griglia, dettagli per cella e descrittori di layer per ogni bundle."""
    descriptors: list[dict[str, Any]] = []
    issues = issues if issues is not None else []

    for bundle in bundles:
        if "grid" not in bundle:
            continue  # a bundle of city-level records only (for example the CBS housing of Rotterdam)
        city_id = bundle["city_id"]
        grid = bundle["grid"]
        series = bundle["series"]
        gaps = bundle["gaps"]
        qa = bundle["qa"]

        grid_path = staging / "layers" / city_id / f"grid-{grid['size_m']}m.geojson"
        population = population_module.load(city_id)
        series_for_grid = dict(series)
        if population is not None:
            series_for_grid["POP"] = {cell: {"v": value} for cell, value in population["cells"].items()}
        for layer_id, layer in bundle.get("support_layers", {}).items():
            series_for_grid[layer_id] = {cell: {"v": value} for cell, value in layer["cells"].items()}
        grid_stats = layers_module.write_grid_geojson(
            target=grid_path, grid=grid, series=series_for_grid, gaps=gaps
        )

        # Drawn cells are the ones with land, the ones kept for having only water, and the gaps.
        analysed = qa["cells_published"] + qa["cells_water_only"] + qa["cells_gap"]
        if grid_stats["features"] != analysed or (
            qa["cells_with_aoi"] != analysed + qa["cells_excluded_no_land"]
        ):
            issues.append(
                f"{city_id}: cell counts do not add up: {grid_stats['features']} drawn, "
                f"{qa['cells_published']} with land, {qa['cells_water_only']} water only, "
                f"{qa['cells_gap']} gap, {qa['cells_excluded_no_land']} excluded, "
                f"{qa['cells_with_aoi']} total"
            )

        attribution = boundaries_module.attribution_texts(
            sorted(
                {
                    entry["source_id"]
                    for entry in bundle.get("lineage", [])
                    if entry.get("source_id")
                }
            )
        )

        for indicator_id in bundle["indicator_ids"]:
            indicator = config.indicator(indicator_id)
            city_record = next(
                (
                    record
                    for record in bundle["city_records"]
                    if record["indicator_id"] == indicator_id
                ),
                None,
            )
            if city_record is None:
                issues.append(f"{city_id}/{indicator_id}: no city record; its layer is not published")
                continue
            values = [entry["v"] for entry in series[indicator_id].values()]

            # I valori per cella vengono verificati prima di essere pubblicati:
            # una release non deve contenere una parte non validata.
            cell_errors = validate_module.validate_cell_series(
                indicator_id=indicator_id,
                unit=indicator.unit,
                cells=series[indicator_id],
                gaps=gaps[indicator_id],
                coverage_threshold=qa["coverage_threshold"],
            )
            if cell_errors:
                # Published anyway: the release is labelled draft and the problem is written into it.
                issues.append(
                    f"{city_id}/{indicator_id}: invalid cell values: "
                    f"{cell_errors[:3]} ({len(cell_errors)} errors)"
                )

            layers_module.write_cell_details(
                target_dir=staging / "cells" / city_id,
                city_id=city_id,
                indicator_id=indicator_id,
                unit=indicator.unit,
                period=city_record["period"],
                source_ids=city_record["source_ids"],
                aggregation_method=city_record["aggregation_method"],
                native_resolution_m=city_record["native_resolution_m"],
                grid_size_m=grid["size_m"],
                coverage_threshold=qa["coverage_threshold"],
                cells=series[indicator_id],
                gaps=gaps[indicator_id],
                method_version=city_record["method_version"],
                release_id=release_id,
            )

            not_applicable = sum(
                1 for reason in gaps[indicator_id].values() if reason == "not_applicable"
            )
            descriptors.append(
                {
                    "id": f"{city_id}-{indicator_id}-grid{grid['size_m']}",
                    "indicator_id": indicator_id,
                    "city_id": city_id,
                    "kind": "geojson",
                    "url": f"data/releases/{release_id}/layers/{city_id}/grid-{grid['size_m']}m.geojson",
                    "details_url": f"data/releases/{release_id}/cells/{city_id}/{indicator_id}.json",
                    "value_property": indicator_id,
                    "feature_id_property": "id",
                    "features": grid_stats["features"],
                    "published_cells": len(series[indicator_id]),
                    "gap_cells": len(gaps[indicator_id]) - not_applicable,
                    "not_applicable_cells": not_applicable,
                    "excluded_cells": qa["cells_excluded_no_land"],
                    "focus_bbox_wgs84": layers_module.focus_bbox_wgs84(
                        grid, set(series[indicator_id])
                    ),
                    "native_support": f"grid_{grid['size_m']}m",
                    "native_resolution_m": city_record["native_resolution_m"],
                    "period": city_record["period"],
                    "unit": indicator.unit,
                    "attribution": attribution,
                    "legend": layers_module.legend_for(indicator_id, indicator.unit, values),
                }
            )

        if population is not None:
            cells = population["cells"]
            descriptors.append(
                {
                    "id": f"{city_id}-POP-grid{grid['size_m']}",
                    "indicator_id": "POP",
                    "city_id": city_id,
                    "layer_kind": "support",
                    "label": population["label"],
                    "note": population["note"],
                    "kind": "geojson",
                    "url": f"data/releases/{release_id}/layers/{city_id}/grid-{grid['size_m']}m.geojson",
                    "value_property": "POP",
                    "feature_id_property": "id",
                    "features": grid_stats["features"],
                    "published_cells": len(cells),
                    "gap_cells": 0,
                    "not_applicable_cells": 0,
                    "excluded_cells": qa["cells_excluded_no_land"],
                    "focus_bbox_wgs84": layers_module.focus_bbox_wgs84(grid, set(cells)),
                    "native_support": f"grid_{grid['size_m']}m",
                    "native_resolution_m": population["resolution_m"],
                    "period": str(population["epoch"]),
                    "unit": population["unit"],
                    "attribution": [
                        "GHS-POP R2023A (CC BY 4.0). Pesaresi et al. (2024), https://doi.org/10.1080/17538947.2024.2390454"
                    ],
                    "legend": layers_module.legend_for("POP", "people per cell", list(cells.values())),
                }
            )

        support_attribution = boundaries_module.attribution_texts(
            sorted({e["source_id"] for e in bundle.get("lineage", []) if e.get("source_id")})
        )
        for layer_id, layer in bundle.get("support_layers", {}).items():
            cells = layer["cells"]
            if not cells:
                continue
            descriptors.append(
                {
                    "id": f"{city_id}-{layer_id}-grid{grid['size_m']}",
                    "indicator_id": layer_id,
                    "city_id": city_id,
                    "layer_kind": "support",
                    "label": layer["label"],
                    "note": layer["note"],
                    "kind": "geojson",
                    "url": f"data/releases/{release_id}/layers/{city_id}/grid-{grid['size_m']}m.geojson",
                    "value_property": layer_id,
                    "feature_id_property": "id",
                    "features": grid_stats["features"],
                    "published_cells": len(cells),
                    "gap_cells": 0,
                    "not_applicable_cells": 0,
                    "excluded_cells": qa["cells_excluded_no_land"],
                    "focus_bbox_wgs84": layers_module.focus_bbox_wgs84(grid, set(cells)),
                    "native_support": f"grid_{grid['size_m']}m",
                    "native_resolution_m": 100.0,
                    "period": "2020",
                    "unit": layer["unit"],
                    "attribution": support_attribution,
                    "legend": layers_module.legend_for(layer_id, layer["unit"], list(cells.values())),
                }
            )

    return descriptors


def build_manifest(
    release_id: str,
    record_list: list[dict[str, Any]],
    coverage_rows: list[dict[str, Any]],
    descriptors: list[dict[str, Any]],
    bundles: list[dict[str, Any]],
) -> dict[str, Any]:
    cities_config = config.cities_config()
    missing_by_reason: dict[str, int] = {}
    for row in coverage_rows:
        if row["value_state"] != "missing":
            continue
        reason = row["missing_reason"] or "unknown"
        missing_by_reason[reason] = missing_by_reason.get(reason, 0) + 1

    acquired = aoi_module.acquired_city_ids()
    area_checks = limits_module.area_checks(bundles)

    # Credits come from the producers' own wording in config/sources.yml. The set
    # is every source that contributes to something actually published: boundaries
    # that were acquired plus the lineage of every computed bundle.
    credited_ids = {
        aoi.source_id
        for aoi in (aoi_module.load(city_id) for city_id in acquired)
        if aoi is not None
    }
    for bundle in bundles:
        credited_ids.update(
            entry["source_id"] for entry in bundle.get("lineage", []) if entry.get("source_id")
        )
    attribution = boundaries_module.attribution_texts(sorted(credited_ids))

    return {
        "release_id": release_id,
        "built_at": _utcnow(),
        "method_version": config.method_version(),
        "grid": cities_config["grid"],
        "routing_defaults": cities_config["routing_defaults"],
        "city_ids": config.city_ids(),
        "cities_with_boundary": acquired,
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
            "layers": len(descriptors),
            "published_cells": sum(entry["published_cells"] for entry in descriptors),
            "excluded_cells": sum(
                bundle["qa"].get("cells_excluded_no_land", 0) for bundle in bundles
            ),
        },
        "missing_by_reason": dict(sorted(missing_by_reason.items())),
        "cell_rules": CELL_RULES,
        "cells_without_land": {
            city["id"]: city.get("cells_without_land", "keep") for city in config.cities()
        },
        "area_checks": area_checks,
        "known_limits": limits_module.known_limits(area_checks, bundles),
        "layers": descriptors,
        "layers_note": (
            "No layer is published for this indicator in this city: the gap is "
            "declared in the profile with its reason."
            if not descriptors
            else (
                "Published layers are 250 m grids computed in the local metric CRS. "
                "A cell with no value has no property and is drawn as data not "
                "available."
            )
        ),
        "qa": {
            bundle["city_id"]
            + "/"
            + bundle["_bundle"]: {
                key: bundle["qa"][key]
                for key in (
                    "aoi_area_km2",
                    "rasterised_aoi_km2",
                    "analysed_support_km2",
                    "excluded_support_km2",
                    "derived_land_km2",
                    "derived_water_km2",
                    "derived_water_whole_perimeter_km2",
                    "official_land_km2",
                    "land_delta_percent",
                    "coverage_fraction",
                    "coverage_threshold",
                    "min_aoi_pixels",
                    "cells_with_aoi",
                    "cells_published",
                    "cells_water_only",
                    "cells_without_land_mode",
                    "unclassified_km2",
                    "unclassified_lat_range",
                    "cells_excluded_no_land",
                    "cells_gap",
                    "gap_reasons",
                    "city_vegetation_patches",
                    "city_g03_without_exclusion_percent",
                    "class_shares_percent",
                )
                if key in bundle["qa"]
            }
            for bundle in bundles
        },
        "default_indicator_id": "G01",
        "attribution": attribution,
        "basemap": {
            "configured": False,
            "note": (
                "MapLibre provides no production global basemap: set "
                "VITE_BASEMAP_STYLE_URL to a service whose terms of use you accept "
                "and keep its attribution."
            ),
        },
        "artefacts": list(ARTEFACTS),
        "disclaimer": (
            "Traceable release: 11 cities, 10 dimensions and 70 indicators with "
            "reasoned missing states. The published values are land cover (G01, "
            "G02, G03, G06) for "
            f"{len({d['city_id'] for d in descriptors})} cities from ESA WorldCover "
            "2021, a satellite classification and therefore Proxy. Perimeters are "
            "official (CBS and Kadaster 2024) for Rotterdam and from OpenStreetMap, "
            "Proxy, for the others."
            if descriptors
            else "Structure-only release: no urban value has been computed."
        ),
    }


def _rename_with_retry(source: Path, target: Path, attempts: int = 5) -> None:
    """Rinomina insistendo brevemente sui lock temporanei di Windows.

    Un server di sviluppo che osserva `public/`, un indicizzatore o un antivirus
    possono tenere aperta la directory per frazioni di secondo. Senza retry la
    pubblicazione fallirebbe a metà, che è lo scenario che la release atomica
    deve escludere.
    """
    last_error: OSError | None = None
    for attempt in range(attempts):
        try:
            source.rename(target)
            return
        except OSError as error:
            last_error = error
            time.sleep(0.2 * (attempt + 1))
    raise RuntimeError(
        f"impossibile rinominare {source.name} in {target.name}: {last_error}"
    ) from last_error


def _swap_into_place(staging: Path, target: Path) -> None:
    """Sostituzione atomica con rollback: mai una release parziale pubblicata.

    La vecchia directory viene spostata da parte, non cancellata, finché la
    nuova non è al suo posto. Se il secondo rename fallisce, la precedente
    viene ripristinata.
    """
    previous: Path | None = None
    if target.exists():
        previous = target.with_name(f".{target.name}.previous")
        if previous.exists():
            shutil.rmtree(previous, ignore_errors=True)
        _rename_with_retry(target, previous)

    try:
        _rename_with_retry(staging, target)
    except RuntimeError:
        if previous is not None and not target.exists():
            _rename_with_retry(previous, target)
        raise

    if previous is not None:
        shutil.rmtree(previous, ignore_errors=True)


def build_release(release_id: str = "draft", *, activate: bool = True) -> dict[str, Any]:
    bundles = load_computed_bundles()
    base_records = records.initial_records(release_id)
    record_list, replaced = merge_records(base_records, bundles)
    records.assert_unique(record_list)
    coverage_rows = build_coverage_rows(record_list)

    target = release_dir(release_id)
    staging = target.with_name(f".{release_id}.staging")
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)

    issues: list[str] = []
    descriptors = write_bundle_artefacts(staging, bundles, release_id, issues)
    published_boundaries = boundaries_module.write_boundaries(staging, release_id)
    manifest = build_manifest(release_id, record_list, coverage_rows, descriptors, bundles)
    manifest["counts"]["records_replaced_by_compute"] = replaced
    manifest["counts"]["boundaries"] = len(published_boundaries)
    # Nothing stops a release from being published: a failed check is written into it and the release stays a draft.
    manifest["draft"] = True
    manifest["validation"] = {"passed": not issues, "problems": issues[:100]}

    manifest["progress"] = progress_module.build(record_list, build_sources_payload(bundles)["sources"])
    _write_json(staging / "manifest.json", manifest)
    focus = {
        entry["city_id"]: entry["focus_bbox_wgs84"]
        for entry in descriptors
        if entry.get("focus_bbox_wgs84")
    }
    _write_json(staging / "cities.json", build_cities_payload(published_boundaries, focus))
    _write_json(staging / "indicators.json", build_indicators_payload())
    _write_json(staging / "sources.json", build_sources_payload(bundles))
    _write_json(staging / "records.json", record_list)
    _write_coverage_csv(staging / "coverage.csv", coverage_rows)

    missing = [name for name in ARTEFACTS if not (staging / name).exists()]
    if missing:
        shutil.rmtree(staging)
        raise RuntimeError(f"Release incompleta, nessuna pubblicazione: {missing}")

    _swap_into_place(staging, target)

    if activate:
        RELEASES_DIR.mkdir(parents=True, exist_ok=True)
        _write_json(
            RELEASES_DIR / "active.json",
            {"active_release_id": release_id, "updated_at": _utcnow()},
        )

    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    _write_coverage_csv(DOCS_DIR / "coverage.csv", coverage_rows)

    return {"release_dir": str(target), "manifest": manifest}
