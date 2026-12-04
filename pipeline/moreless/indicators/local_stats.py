"""City values from local statistical sources: Rotterdam (CBS), Barcelona (Ajuntament open data, ICAEN), Zagreb (DZS)
and the EU Quality of Life survey (R07).

Rotterdam, CBS StatLine 85984NED, row GM0599 (the municipality), OData v4 API, CC BY 4.0:
  F05  M000222 average standardised household income (x 1,000 EUR). A MEAN, not the median of the catalogue
  F06  M008349 persons below the national poverty line (%). Not 60% of the median: Proxy
  H04  subseries: built in the last ten years (M008210, %), multi-family dwellings (ZW10340, %); main value: the
       share built in the last ten years
Rotterdam, CBS Wijk- en Buurtkaart 2024 (already in the cache):
  S02  dissimilarity between residents of Dutch origin and of non-European origin over the buurten,
       D = 0.5 * sum |a_i/A - b_i/B|, counts = inhabitants x percentage

Barcelona, Ajuntament open data (CC BY 4.0) and ICAEN (Llicencia oberta d'us d'informacio - Catalunya):
  F05  median of the census-section medians of income per consumption unit, INE atlas, latest year
       (the median of medians is not the city median: flagged)
  H02  average cadastral surface of dwellings (m2), dwelling-weighted mean over neighbourhoods; per DWELLING,
       not per person (catalogue: per person): flagged, Proxy
  H04  average age of dwellings (years), dwelling-weighted mean over neighbourhoods
  H06  share of certified dwellings by energy class (A-G); main value: share in classes A-B. Certified
       dwellings are a self-selected sample: Proxy
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import sqlite3
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from statistics import median
from typing import Any

from ..adapters.base import USER_AGENT
from ..paths import DATA_INTERIM, raw_dir
from . import store

CBS = "https://datasets.cbs.nl/odata/v1/CBS/85984NED/Observations"
BCN = "https://opendata-ajuntament.barcelona.cat/data/api/3/action/package_show?id="
ICAEN = "https://analisi.transparenciacatalunya.cat/resource/j6ii-t3w2.json"


def _get(url: str, source_id: str, name: str) -> bytes:
    folder = raw_dir(source_id)
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / name
    if not target.exists():
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        data = urllib.request.urlopen(request, timeout=180).read()
        target.write_bytes(data)
        meta = {"url": url, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                "downloaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        (folder / (name + ".meta.json")).write_text(json.dumps(meta, indent=1), encoding="utf-8")
    return target.read_bytes()


def _record(city: str, indicator: str, sub: str | None, value: float, unit: str, evidence: str, source: str,
            period: str, flags: list[str], n: int | None = None, coverage: float | None = None, support: str = "city") -> dict[str, Any]:
    return {"city_id": city, "area_id": "city", "indicator_id": indicator, "subseries": sub, "period": period, "value": value,
            "unit": unit, "evidence_type": evidence, "source_ids": [source], "source_period": period, "native_support": support,
            "native_resolution_m": None, "aggregation_method": "local_statistics", "coverage_fraction": coverage, "sample_n": n,
            "numerator": None, "denominator": None, "missing_reason": None, "method_version": "1.0.0",
            "computed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "release_id": "draft", "qa_flags": flags}


def rotterdam() -> list[dict[str, Any]]:
    source = "src-L01-cbs-wijk-buurt"
    url = CBS + "?" + urllib.parse.urlencode({"$filter": "WijkenEnBuurten eq 'GM0599'", "$top": "500"})
    rows = json.loads(_get(url, source, "85984NED_GM0599.json"))["value"]
    m = {r["Measure"]: r.get("Value") for r in rows}
    out = []
    if m.get("M000222") is not None:
        out.append(_record("rotterdam", "F05", None, float(m["M000222"]), "x 1,000 EUR per household (standardised)", "observed", source, "2022",
                           ["mean_standardised_income_not_the_median", "cbs_85984NED_M000222"]))
    if m.get("M008349") is not None:
        out.append(_record("rotterdam", "F06", None, float(m["M008349"]), "%", "proxy", source, "2022",
                           ["national_poverty_line_not_60_percent_of_median", "cbs_85984NED_M008349"]))
    if m.get("M008210") is not None:
        out.append(_record("rotterdam", "H04", None, float(m["M008210"]), "% built in the last ten years", "observed", source, "2024",
                           ["main_value_is_the_recent_stock_share"]))
        out.append(_record("rotterdam", "H04", "period_class", float(m["M008210"]), "% built in the last ten years", "observed", source, "2024", []))
    if m.get("ZW10340") is not None:
        out.append(_record("rotterdam", "H04", "dwelling_type", float(m["ZW10340"]), "% multi-family", "observed", source, "2024", []))
    # S02 from the buurten of the Wijk- en Buurtkaart
    gpkg = DATA_INTERIM / "src-L17-cbs-wijkbuurtkaart-2024" / "wijkenbuurten_2024_v2.gpkg"
    if gpkg.exists():
        con = sqlite3.connect(str(gpkg))
        data = con.execute("select aantal_inwoners, percentage_met_herkomstland_nederland, percentage_met_herkomstland_buiten_europa "
                           "from buurten where gemeentecode='GM0599'").fetchall()
        con.close()
        rows2 = [(n * a / 100.0, n * b / 100.0) for n, a, b in data
                 if all(isinstance(v, (int, float)) and v >= 0 for v in (n, a, b))]
        A, B = sum(r[0] for r in rows2), sum(r[1] for r in rows2)
        if A and B:
            d = 0.5 * sum(abs(a / A - b / B) for a, b in rows2)
            out.append(_record("rotterdam", "S02", None, d, "0–1", "observed", "src-L17-cbs-wijkbuurtkaart-2024", "2024",
                               ["dutch_origin_vs_non_european_origin", "over_buurten", "sensitive_to_boundaries_and_scale"], len(rows2), support="statistical_unit"))
    return out


def _bcn_csv(dataset: str, source: str) -> tuple[list[dict[str, str]], str]:
    meta = json.loads(_get(BCN + dataset, source, f"{dataset}.package.json"))["result"]
    resources = sorted((r for r in meta["resources"] if (r.get("format") or "").upper() == "CSV"), key=lambda r: r.get("name", ""))
    latest = resources[-1]
    raw = _get(latest["url"], source, latest["name"])
    text = raw.decode("utf-8-sig", "replace")
    return list(csv.DictReader(io.StringIO(text))), latest["name"][:4]


def _num(value: str) -> float | None:
    try:
        return float(str(value).replace(",", "."))
    except ValueError:
        return None


def barcelona() -> list[dict[str, Any]]:
    source = "src-L18-bcn-opendata"
    out = []
    rows, year = _bcn_csv("atles-renda-mediana", source)
    col = next((c for c in rows[0] if "renda" in c.lower() or c.lower().startswith("import")), None) if rows else None
    values = [v for v in (_num(r[col]) for r in rows) if v is not None] if col else []
    if values:
        out.append(_record("barcelona", "F05", None, float(median(values)), "EUR per consumption unit", "observed", source, year,
                           ["median_of_census_section_medians_not_city_median", "ine_atlas_via_ajuntament"], len(values), support="statistical_unit"))
    for dataset, indicator, unit, flags in (
        ("est-cadastre-habitatges-superficie-mitjana", "H02", "m² per dwelling", ["per_dwelling_not_per_person", "cadastral_surface_not_usable_area"]),
        ("est-cadastre-habitatges-edat-mitjana", "H04", "years (average age)", ["average_age_of_dwellings_cadastre"]),
    ):
        rows, year = _bcn_csv(dataset, source)
        if not rows:
            continue
        value_col = next((c for c in rows[0] if c.lower() in ("valor", "value") or c.lower().startswith("sup") or c.lower().startswith("edat")), None)
        values = [v for v in (_num(r[value_col]) for r in rows) if v is not None] if value_col else []
        if values:
            out.append(_record("barcelona", indicator, None, sum(values) / len(values), unit, "proxy" if indicator == "H02" else "observed",
                               source, year, flags + ["unweighted_mean_over_census_sections"], len(values), support="statistical_unit"))
    # H06 from ICAEN
    icaen = "src-L19-icaen-epc"
    query = {"$select": "qualificaci_de_consum_d, count(*) as n", "$where": "poblacio='Barcelona' AND us_edifici not in ('Terciari','Terciario')",
             "$group": "qualificaci_de_consum_d"}
    rows = json.loads(_get(ICAEN + "?" + urllib.parse.urlencode(query), icaen, "barcelona_epc_classes.json"))
    counts = {r.get("qualificaci_de_consum_d"): int(r["n"]) for r in rows if r.get("qualificaci_de_consum_d") in tuple("ABCDEFG")}
    total = sum(counts.values())
    if total:
        out.append(_record("barcelona", "H06", None, 100.0 * (counts.get("A", 0) + counts.get("B", 0)) / total, "% in classes A–B", "proxy", icaen,
                           datetime.now(timezone.utc).strftime("%Y"), ["certified_dwellings_are_a_self_selected_sample", "energy_consumption_class"], total))
        out.append(_record("barcelona", "H06", "epc_class_share", 100.0 * (counts.get("A", 0) + counts.get("B", 0)) / total, "% in classes A–B", "proxy",
                           icaen, datetime.now(timezone.utc).strftime("%Y"), [f"classes_{json.dumps(counts)}"], total))
    return out


DZS_URL = "https://podaci.dzs.hr/media/ryynjuzk/popis-2021-stambene-jedinice-po-gradovima-i-opcinama.xlsx"
DZS_FILE = "stambene_jedinice_gradovi.xlsx"


def zagreb() -> list[dict[str, Any]]:
    """Zagreb, DZS Census 2021, housing units by town/municipality, the "Grad Zagreb" total row (the City of Zagreb,
    the same unit as the perimeter, OSM relation 226224). Observed, city level.

      H01  all dwellings / land area of the perimeter (land from WorldCover, as everywhere else)
      H02  floor area of occupied dwellings / members of the households living in them
      H03  persons / rooms of occupied dwellings, the class "9 and more rooms" counted as 9 (so the ratio is an upper
           bound); the share of households above 1 person per room is not in the table
      H05  vacancy: unoccupied dwellings / all dwellings (sheet 1); conditions are not in the table
    """
    import openpyxl

    source = "src-L21-dzs-census-2021"
    path = raw_dir(source) / DZS_FILE
    if not path.exists():
        _get(DZS_URL, source, DZS_FILE)
    book = openpyxl.load_workbook(path, read_only=True, data_only=True)

    def total_rows(sheet: str) -> list[tuple]:
        return [r for r in book[sheet].iter_rows(values_only=True) if r[0] == "Grad Zagreb" and r[1] is None]

    s1, s2, s3 = total_rows("1."), total_rows("2."), total_rows("3.")
    count1 = next(r for r in s1 if r[5] != "m2")
    dwellings, unoccupied = int(count1[6]), int(count1[9])
    members = int(s2[0][10])            # members of households in occupied dwellings
    rooms_row = next(r for r in s3 if r[5] != "m2")
    area_row = next(r for r in s3 if r[5] == "m2")
    occupied = int(rooms_row[6])
    rooms = sum(k * int(rooms_row[6 + k]) for k in range(1, 10))
    floor = float(area_row[6])
    out = []
    landcover = store.load("zagreb", "landcover")
    if landcover:
        land_ha = float(landcover["qa"]["derived_land_km2"]) * 100.0
        out.append(_record("zagreb", "H01", None, dwellings / land_ha, "dwellings/ha", "observed", source, "2021",
                           ["census_dwellings_over_worldcover_land_of_the_perimeter", "all_dwellings_incl_seasonal"], dwellings))
    out.append(_record("zagreb", "H02", None, floor / members, "m²/person", "observed", source, "2021",
                       ["occupied_dwellings_floor_area_over_household_members"], occupied))
    out.append(_record("zagreb", "H03", None, members / rooms, "persons/room", "observed", source, "2021",
                       ["rooms_9_and_more_counted_as_9_ratio_is_an_upper_bound", "share_of_households_above_1_per_room_not_published"], occupied))
    out.append(_record("zagreb", "H05", None, 100.0 * unoccupied / dwellings, "% unoccupied", "observed", source, "2021",
                       ["unoccupied_over_all_dwellings", "conditions_not_published"], dwellings))
    out.append(_record("zagreb", "H05", "vacancy", 100.0 * unoccupied / dwellings, "% unoccupied", "observed", source, "2021", []))
    return out


QOL_FILE = "qol2023_aggregated.xlsx"
QOL_URL = "https://ec.europa.eu/regional_policy/sources/reports/qol2023/quality_of_life_european_cities_2023_aggregated_data.xlsx"
QOL_CITIES = {"Rotterdam": "rotterdam", "Barcelona": "barcelona", "Krak": "krakow", "Zagreb": "zagreb", "Tirana": "tirana", "Skopje": "skopje"}


def eu_survey() -> dict[str, list[dict[str, Any]]]:
    """R07 from the EU Survey on the Quality of Life in European Cities 2023 (aggregated file, revised 18/09/2024).

    Value: share of respondents who strongly or somewhat agree with "I feel safe walking alone at night in my
    neighbourhood" (Top-2 box), with "don't know" counted in the base as published. Observed by survey; a city value.
    The five cities outside the survey (Sao Paulo, Singapore, Bogota, Nairobi, Jakarta) get no value.
    """
    import openpyxl

    source = "src-L20-eu-qol-2023"
    path = raw_dir(source) / QOL_FILE
    if not path.exists():
        _get(QOL_URL, source, QOL_FILE)
    sheet = openpyxl.load_workbook(path, read_only=True, data_only=True)["QoL in European cities 2023_V2"]
    rows = list(sheet.iter_rows(values_only=True))
    header = rows[1]
    columns = {city: i for i, c in enumerate(header) for key, city in QOL_CITIES.items() if c and key in str(c)}
    out: dict[str, list[dict[str, Any]]] = {}
    for k, row in enumerate(rows):
        label = str(row[0] or "")
        if not label.startswith("TB_Q2_4 "):
            continue
        top2 = next(r for r in rows[k:k + 5] if str(r[1]).endswith("Top2"))
        count = next(r for r in rows[k:k + 6] if str(r[2]) == "Unweighted Count")
        for city, col in columns.items():
            value, n = top2[col], count[col]
            if isinstance(value, (int, float)):
                out[city] = [_record(city, "R07", None, 100.0 * float(value), "% feel safe at night in the neighbourhood", "observed", source, "2023",
                                     ["eu_quality_of_life_in_european_cities_2023", "top2_agree_walking_alone_at_night_in_my_neighbourhood"],
                                     int(n) if isinstance(n, (int, float)) else None)]
        break
    return out


def build() -> None:
    survey = eu_survey()
    local = {"rotterdam": rotterdam, "barcelona": barcelona, "zagreb": zagreb}
    for city in sorted(set(local) | set(survey)):
        records = (local[city]() if city in local else []) + survey.get(city, [])
        store.save(city, "local", {"city_id": city, "indicator_ids": [], "city_records": records, "series": {}, "gaps": {},
                                   "qa": {}, "lineage": [{"source_id": s} for s in sorted({s for r in records for s in r["source_ids"]})]})

