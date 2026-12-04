"""Rotterdam housing from the CBS Wijk- en Buurtkaart 2024 v2 already in the raw cache.

The GeoPackage of the Wijk- en Buurtkaart carries the statistics of the buurten as attributes, so
no new download is needed. City values are built from the buurten of the municipality GM0599:

  H01  dwelling density   = sum(woningvoorraad) / sum(oppervlakte_land_in_ha)        dwellings per hectare of land
  H05  vacancy (proxy)    = sum(percentage_onbewoond x woningvoorraad) / sum(woningvoorraad)
                           "onbewoond" is uninhabited, which is not the same as vacant: Proxy
  H07  energy, subseries  = mean of the buurt averages weighted by woningvoorraad
                           electricity (kWh per dwelling per year) and gas (m3 per dwelling per year).
                           The catalogue unit is kWh/m2/year; CBS publishes per dwelling, and the
                           catalogue says to keep the original unit and invent no conversion.

CBS marks suppressed values with codes at or below -99995 and some buurten have no value: those
buurten are left out of the sums and the share of the housing stock they represent is the coverage.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .. import config
from ..adapters import cbs_boundary
from ..paths import DATA_INTERIM
from . import store

SOURCE_ID = cbs_boundary.SOURCE_ID
GEMEENTE_CODE = "GM0599"
GPKG = DATA_INTERIM / SOURCE_ID / "wijkenbuurten_2024_v2.gpkg"
BUNDLE = "housing"
METHOD_VERSION = "1.0.0"
SUPPRESSED_THRESHOLD = -99_995.0

COLUMNS = (
    "buurtcode",
    "woningvoorraad",
    "oppervlakte_land_in_ha",
    "percentage_onbewoond",
    "gemiddeld_aardgasverbruik",
    "gemiddelde_elektriciteitslevering",
)


def _valid(value: Any) -> bool:
    return isinstance(value, (int, float)) and value > SUPPRESSED_THRESHOLD and value >= 0


def _rows(path: Path) -> list[dict[str, Any]]:
    connection = sqlite3.connect(str(path))
    try:
        query = f"select {', '.join(COLUMNS)} from buurten where gemeentecode = ?"
        return [dict(zip(COLUMNS, row)) for row in connection.execute(query, (GEMEENTE_CODE,))]
    finally:
        connection.close()


def _record(indicator_id: str, subseries: str | None, value: float, unit: str, *, evidence: str,
            numerator: float | None, denominator: float | None, coverage: float, n: int,
            aggregation: str, flags: list[str], source_entry: dict[str, Any]) -> dict[str, Any]:
    return {
        "city_id": "rotterdam",
        "area_id": "city",
        "indicator_id": indicator_id,
        "subseries": subseries,
        "period": "2024",
        "value": value,
        "unit": unit,
        "evidence_type": evidence,
        "source_ids": [SOURCE_ID],
        "source_period": "2024",
        "native_support": "statistical_unit",
        "native_resolution_m": None,
        "aggregation_method": aggregation,
        "coverage_fraction": round(coverage, 4),
        "sample_n": n,
        "numerator": numerator,
        "denominator": denominator,
        "missing_reason": None,
        "method_version": METHOD_VERSION,
        "computed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "release_id": "draft",
        "qa_flags": flags,
    }


def compute(gpkg: Path = GPKG) -> dict[str, Any]:
    if not gpkg.exists():
        raise FileNotFoundError(f"{gpkg} is not there: run `moreless fetch --source {SOURCE_ID}` first")
    rows = _rows(gpkg)
    with_stock = [r for r in rows if _valid(r["woningvoorraad"]) and r["woningvoorraad"] > 0]
    total_stock = sum(r["woningvoorraad"] for r in with_stock)
    source_entry = {"source_id": SOURCE_ID}
    records: list[dict[str, Any]] = []

    # H01: dwellings per hectare of land.
    h01 = [r for r in with_stock if _valid(r["oppervlakte_land_in_ha"]) and r["oppervlakte_land_in_ha"] > 0]
    stock = sum(r["woningvoorraad"] for r in h01)
    land = sum(r["oppervlakte_land_in_ha"] for r in h01)
    records.append(_record("H01", None, stock / land, "dwellings/ha", evidence="observed", numerator=stock,
                           denominator=land, coverage=stock / total_stock, n=len(h01),
                           aggregation="sum_dwellings_over_sum_land_area_of_buurten",
                           flags=["dwellings_counted_directly_from_the_register"],
                           source_entry=source_entry))

    # H05: share of uninhabited dwellings (a proxy for vacancy), weighted by the housing stock.
    h05 = [r for r in with_stock if _valid(r["percentage_onbewoond"])]
    stock = sum(r["woningvoorraad"] for r in h05)
    uninhabited = sum(r["woningvoorraad"] * r["percentage_onbewoond"] / 100.0 for r in h05)
    records.append(_record("H05", "vacancy", 100.0 * uninhabited / stock, "%", evidence="proxy", numerator=uninhabited,
                           denominator=stock, coverage=stock / total_stock, n=len(h05),
                           aggregation="stock_weighted_share_of_uninhabited_dwellings",
                           flags=["uninhabited_is_not_the_same_as_vacant", "numerator_derived_from_buurt_percentages"],
                           source_entry=source_entry))

    # H07: average annual consumption per dwelling, kept in the producer's unit.
    for subseries, column, unit in (
        ("electricity", "gemiddelde_elektriciteitslevering", "kWh per dwelling per year"),
        ("gas", "gemiddeld_aardgasverbruik", "m3 per dwelling per year"),
    ):
        usable = [r for r in with_stock if _valid(r[column])]
        stock = sum(r["woningvoorraad"] for r in usable)
        weighted = sum(r["woningvoorraad"] * r[column] for r in usable) / stock
        records.append(_record("H07", subseries, weighted, unit, evidence="observed", numerator=None, denominator=stock,
                               coverage=stock / total_stock, n=len(usable),
                               aggregation="stock_weighted_mean_of_buurt_averages",
                               flags=["unit_is_per_dwelling_not_per_m2", "catalogue_unit_differs_no_conversion_applied"],
                               source_entry=source_entry))

    lineage = [{"source_id": SOURCE_ID, "evidence_type": "observed", "resource_url": config.source(SOURCE_ID).get("resource_url")}]
    return {
        "city_id": "rotterdam",
        "indicator_ids": ["H01", "H05", "H07"],
        "city_records": records,
        "series": {},
        "gaps": {},
        "qa": {
            "buurten_in_municipality": len(rows),
            "buurten_with_housing_stock": len(with_stock),
            "housing_stock_total": total_stock,
        },
        "excluded": {},
        "lineage": lineage,
    }


def build() -> Path:
    return store.save("rotterdam", BUNDLE, compute())
