"""Lettura dei config canonici in `config/`.

I file YAML sono l'unica fonte di verità per città, indicatori, fonti e matrice
di fattibilità. Il frontend non duplica questi contenuti: li riceve dagli
artefatti di release prodotti da `moreless export`.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Any

import yaml

from .paths import CONFIG_DIR


def _load(name: str) -> dict[str, Any]:
    path = CONFIG_DIR / name
    if not path.exists():
        raise FileNotFoundError(f"Config mancante: {path}")
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


@lru_cache(maxsize=1)
def cities_config() -> dict[str, Any]:
    return _load("cities.yml")


@lru_cache(maxsize=1)
def indicators_config() -> dict[str, Any]:
    return _load("indicators.yml")


@lru_cache(maxsize=1)
def sources_config() -> dict[str, Any]:
    return _load("sources.yml")


@lru_cache(maxsize=1)
def feasibility_config() -> dict[str, Any]:
    return _load("feasibility_matrix.yml")


@lru_cache(maxsize=1)
def official_areas_config() -> dict[str, Any]:
    return _load("official_areas.yml")


@lru_cache(maxsize=1)
def plan_status_config() -> dict[str, Any]:
    return _load("plan_status.yml")


@lru_cache(maxsize=1)
def timeline_config() -> dict[str, Any]:
    return _load("timeline.yml")


def plan_status(indicator_id: str) -> dict[str, Any]:
    """Plan status of an indicator: `planned` or `not_available`, with scope or reason.

    An indicator the file does not list gets the file's default (not available), never "planned":
    a plan has to be written down to exist.
    """
    config = plan_status_config()
    entry = config.get("indicators", {}).get(indicator_id)
    if entry is None:
        entry = dict(config["default"])
    return {
        "status": entry["status"],
        "scope": entry.get("scope"),
        "source": entry.get("source"),
        "reason": entry.get("reason"),
    }


@lru_cache(maxsize=1)
def accessibility_config() -> dict[str, Any]:
    return _load("accessibility_profiles.yml")


def cities() -> list[dict[str, Any]]:
    return cities_config()["cities"]


def city_ids() -> list[str]:
    return [city["id"] for city in cities()]


def city(city_id: str) -> dict[str, Any]:
    for entry in cities():
        if entry["id"] == city_id:
            return entry
    raise KeyError(f"Città non registrata in cities.yml: {city_id}")


def categories() -> list[dict[str, Any]]:
    return indicators_config()["categories"]


@dataclass(frozen=True)
class Indicator:
    """Definizione di un indicatore di primo livello."""

    id: str
    name: str
    formula: str
    unit: str | None
    support: str | None
    evidence_default: str
    default_missing_reason: str | None
    sources: tuple[str, ...]
    limits: str
    category_id: str
    category_key: str
    category_name: str
    category_color: str
    subseries: tuple[dict[str, Any], ...]

    @property
    def subseries_ids(self) -> tuple[str | None, ...]:
        """Riga di primo livello (`None`) più una riga aggiuntiva per sottoserie.

        La specifica chiede 770 righe città × indicatore e righe AGGIUNTIVE per
        le sottoserie: la riga di primo livello resta sempre presente, anche
        quando le sottoserie la scompongono.
        """
        return (None, *(entry["id"] for entry in self.subseries))

    def subseries_entry(self, subseries_id: str | None) -> dict[str, Any] | None:
        for entry in self.subseries:
            if entry["id"] == subseries_id:
                return entry
        return None


def _normalise_subseries(raw: Any) -> tuple[dict[str, Any], ...]:
    """Le sottoserie accettano una forma breve (lista di stringhe) o estesa."""
    if not raw:
        return ()
    normalised: list[dict[str, Any]] = []
    for entry in raw:
        if isinstance(entry, str):
            normalised.append({"id": entry})
        else:
            normalised.append(dict(entry))
    return tuple(normalised)


@lru_cache(maxsize=1)
def indicators() -> tuple[Indicator, ...]:
    result: list[Indicator] = []
    for category in categories():
        for raw in category["indicators"]:
            result.append(
                Indicator(
                    id=raw["id"],
                    name=raw["name"],
                    formula=raw["formula"],
                    unit=raw.get("unit"),
                    support=raw.get("support"),
                    evidence_default=raw.get("evidence_default", "M"),
                    default_missing_reason=raw.get("default_missing_reason"),
                    sources=tuple(raw.get("sources") or ()),
                    limits=(raw.get("limits") or "").strip(),
                    category_id=category["id"],
                    category_key=category["key"],
                    category_name=category["name"],
                    category_color=category["color"],
                    subseries=_normalise_subseries(raw.get("subseries")),
                )
            )
    return tuple(result)


def indicator(indicator_id: str) -> Indicator:
    for entry in indicators():
        if entry.id == indicator_id:
            return entry
    raise KeyError(f"Indicatore non registrato in indicators.yml: {indicator_id}")


def sources() -> list[dict[str, Any]]:
    return sources_config()["sources"]


def source(source_id: str) -> dict[str, Any]:
    for entry in sources():
        if entry["source_id"] == source_id:
            return entry
    raise KeyError(f"Fonte non registrata in sources.yml: {source_id}")


def method_version() -> str:
    return indicators_config()["method_version"]
