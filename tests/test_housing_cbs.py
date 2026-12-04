"""CBS housing for Rotterdam, from a small GeoPackage-like table: no network, no real data folders."""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "pipeline"))

from moreless.indicators import housing_cbs  # noqa: E402


def make_gpkg(path: Path, rows: list[tuple]) -> Path:
    connection = sqlite3.connect(str(path))
    connection.execute(
        "create table buurten (buurtcode text, gemeentecode text, woningvoorraad real, oppervlakte_land_in_ha real, "
        "percentage_onbewoond real, gemiddeld_aardgasverbruik real, gemiddelde_elektriciteitslevering real)"
    )
    connection.executemany("insert into buurten values (?,?,?,?,?,?,?)", rows)
    connection.commit()
    connection.close()
    return path


def test_city_values_are_built_from_the_buurten_of_the_municipality(tmp_path: Path) -> None:
    gpkg = make_gpkg(tmp_path / "x.gpkg", [
        ("B1", "GM0599", 1000, 50, 2.0, 600, 2000),
        ("B2", "GM0599", 3000, 100, 4.0, 700, 2500),
        ("OTHER", "GM0363", 9999, 1, 99.0, 1, 1),   # another municipality: ignored
    ])
    records = {(r["indicator_id"], r["subseries"]): r for r in housing_cbs.compute(gpkg)["city_records"]}
    assert records[("H01", None)]["value"] == 4000 / 150
    # Weighted by the housing stock: (1000*2 + 3000*4) / 4000 = 3.5
    assert records[("H05", "vacancy")]["value"] == 3.5
    assert records[("H07", "electricity")]["value"] == (1000 * 2000 + 3000 * 2500) / 4000


def test_suppressed_values_are_left_out_not_read_as_numbers(tmp_path: Path) -> None:
    gpkg = make_gpkg(tmp_path / "x.gpkg", [
        ("B1", "GM0599", 1000, 50, -99997, 600, 2000),   # suppressed vacancy
        ("B2", "GM0599", 3000, 100, 4.0, 700, 2500),
    ])
    records = {(r["indicator_id"], r["subseries"]): r for r in housing_cbs.compute(gpkg)["city_records"]}
    vacancy = records[("H05", "vacancy")]
    assert vacancy["value"] == 4.0
    assert vacancy["coverage_fraction"] == 0.75   # the share of the stock that has a value


def test_the_unit_stays_the_producer_s_and_the_evidence_is_declared(tmp_path: Path) -> None:
    gpkg = make_gpkg(tmp_path / "x.gpkg", [("B1", "GM0599", 1000, 50, 2.0, 600, 2000)])
    records = {(r["indicator_id"], r["subseries"]): r for r in housing_cbs.compute(gpkg)["city_records"]}
    assert records[("H07", "gas")]["unit"] == "m3 per dwelling per year"
    assert "catalogue_unit_differs_no_conversion_applied" in records[("H07", "gas")]["qa_flags"]
    assert records[("H05", "vacancy")]["evidence_type"] == "proxy"
    assert records[("H01", None)]["evidence_type"] == "observed"
