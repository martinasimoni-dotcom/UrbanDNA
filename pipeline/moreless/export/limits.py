"""Area checks and known limits, built from data and published in the manifest.

Every number in a limit comes from the computed bundles or from `config/official_areas.yml`,
so the text a reader sees cannot drift from the calculation. A limit is only written when
the data says it applies: a difference above the configured threshold, a city with no
official figure, a block of pixels WorldCover left unclassified.
"""

from __future__ import annotations

import re
from typing import Any

from .. import config
from ..geometry import aoi as aoi_module

NUMBER_WORDS = {
    1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six",
    7: "Seven", 8: "Eight", 9: "Nine", 10: "Ten", 11: "Eleven",
}

# An unclassified block smaller than this many square kilometres is not worth a limit.
UNCLASSIFIED_FLAG_KM2 = 1.0


def _names() -> dict[str, str]:
    return {city["id"]: city["name"] for city in config.cities()}


def _squash(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def area_checks(bundles: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """For each city, the derived areas and the comparison with the official one, if read.

    A `total` official area is compared with the area of the perimeter; a `land` one with the
    land derived from the classification. They are never mixed.
    """
    checks = config.official_areas_config()["checks"]
    # only the grid bundle of a city carries the perimeter; city-only bundles (local statistics, S01) do not
    qa_by_city = {bundle["city_id"]: bundle["qa"] for bundle in bundles if "aoi_area_km2" in (bundle.get("qa") or {})}
    result: dict[str, dict[str, Any]] = {}
    for city in config.cities():
        city_id = city["id"]
        if city_id not in checks:
            raise KeyError(f"config/official_areas.yml has no entry for {city_id}")
        entry = checks[city_id]
        qa = qa_by_city.get(city_id)
        record: dict[str, Any] = {
            "status": entry["status"],
            "perimeter_km2": None if qa is None else round(qa["aoi_area_km2"], 2),
            "derived_land_km2": None if qa is None else round(qa["derived_land_km2"], 2),
        }
        if entry["status"] == "found":
            compared_with = "perimeter" if entry["kind"] == "total" else "derived_land"
            derived = None
            if qa is not None:
                derived = qa["aoi_area_km2"] if compared_with == "perimeter" else qa["derived_land_km2"]
            official = float(entry["official_km2"])
            record.update(
                {
                    "kind": entry["kind"],
                    "official_km2": official,
                    "year": entry.get("year"),
                    "label": entry.get("label"),
                    "where": entry.get("where"),
                    "compared_with": compared_with,
                    "derived_km2": None if derived is None else round(derived, 2),
                    "delta_percent": (
                        None if derived is None else round(100.0 * (derived - official) / official, 2)
                    ),
                }
            )
        else:
            record["tried"] = entry.get("tried")
        result[city_id] = record
    return result


def _latitude(value: float) -> str:
    return f"{abs(value):.2f}° {'N' if value >= 0 else 'S'}"


def known_limits(
    checks: dict[str, dict[str, Any]], bundles: list[dict[str, Any]]
) -> list[dict[str, str]]:
    """Limits a reader should know about, each backed by the data that triggered it."""
    cfg = config.official_areas_config()
    threshold = float(cfg["flag_above_percent"])
    names = _names()
    limits: list[dict[str, str]] = []

    # 1. A derived area that differs from the official figure by more than the threshold.
    for city_id, record in checks.items():
        delta = record.get("delta_percent")
        if record["status"] != "found" or delta is None or abs(delta) <= threshold:
            continue
        what = "land" if record["compared_with"] == "derived_land" else "perimeter"
        direction = "below" if delta < 0 else "above"
        official_label = record.get("label") or "the official source"
        text = (
            f"The {what} area derived here is {abs(delta):.1f}% {direction} the official figure: "
            f"{record['derived_km2']:,.1f} km² against {record['official_km2']:,.1f} km² "
            f"({official_label}). The cause has not been verified."
        )
        causes = _squash(cfg["checks"][city_id].get("unverified_causes", ""))
        if causes:
            text += " " + causes
        limits.append(
            {
                "id": f"{city_id}-area-difference",
                "title": f"{names[city_id]}: derived area differs from the official figure",
                "text": text,
            }
        )

    # 2. Cities for which no official area could be read.
    unchecked = [names[c] for c, record in checks.items() if record["status"] == "not_found"]
    if unchecked:
        listed = ", ".join(unchecked[:-1]) + f" and {unchecked[-1]}" if len(unchecked) > 1 else unchecked[0]
        limits.append(
            {
                "id": "no-external-area-check",
                "title": "Some areas have no external check",
                "text": (
                    f"{NUMBER_WORDS.get(len(unchecked), str(len(unchecked)))} cities have no external "
                    f"check of their area: {listed}. No official figure could be read for them, so "
                    "their perimeter and land areas are unchecked."
                ),
            }
        )

    # 3. Pixels inside the analysed support that WorldCover did not classify.
    for bundle in bundles:
        qa = bundle["qa"]
        if qa.get("unclassified_km2", 0.0) < UNCLASSIFIED_FLAG_KM2 or qa["cells_gap"] == 0:
            continue
        city_id = bundle["city_id"]
        lat = qa.get("unclassified_lat_range")
        where = f" between {_latitude(lat[0])} and {_latitude(lat[1])}" if lat else ""
        aoi = aoi_module.load(city_id)
        if lat and aoi is not None and abs(lat[1] - aoi.bbox_wgs84[3]) < 0.02:
            where += ", at the northern edge of the perimeter"
        limits.append(
            {
                "id": f"{city_id}-unclassified-block",
                "title": f"{names[city_id]}: cells WorldCover does not classify",
                "text": (
                    f"WorldCover classifies nothing in a {qa['unclassified_km2']:.1f} km² block{where}, "
                    f"most likely open sea. The {qa['cells_gap']:,} gap cells in {names[city_id]} "
                    "keep the reason insufficient coverage. They are not treated as cells without "
                    "land, because that rule applies only where pixels were classified."
                ),
            }
        )
    return limits
