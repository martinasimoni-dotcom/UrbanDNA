"""Progress of the project, built from the release and from two configuration files.

Nothing here is typed by hand into the interface. The numbers come from the records of the release;
the states of the sources from the pipeline's own files; the reasons and scopes from
`config/plan_status.yml`; the dates from `config/timeline.yml`. The Progress tab and `docs/STATUS.md`
are two renderings of the same block.
"""

from __future__ import annotations

from typing import Any

from .. import config


def _indicator_state(published_cities: int, plan: dict[str, Any]) -> str:
    if published_cities > 0:
        return "published"
    return "planned" if plan["status"] == "planned" else "not_available"


def dimensions(record_list: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Per dimension: how many indicators are published, planned and not available, each with its reason.

    An indicator is *published* when at least one city has a value for it (`published_cities` says how
    many). Without a value it is *planned* only if `config/plan_status.yml` says so in writing.
    """
    cities_with_value: dict[str, set[str]] = {}
    for record in record_list:
        if record["value"] is not None:
            cities_with_value.setdefault(record["indicator_id"], set()).add(record["city_id"])

    result: list[dict[str, Any]] = []
    for category in config.categories():
        items: list[dict[str, Any]] = []
        counts = {"published": 0, "planned": 0, "not_available": 0}
        for indicator in config.indicators():
            if indicator.category_key != category["key"]:
                continue
            plan = config.plan_status(indicator.id)
            cities = len(cities_with_value.get(indicator.id, ()))
            state = _indicator_state(cities, plan)
            counts[state] += 1
            items.append(
                {
                    "id": indicator.id,
                    "name": indicator.name,
                    "state": state,
                    "published_cities": cities,
                    "scope": plan.get("scope") if state == "planned" else None,
                    "source": plan.get("source") if state == "planned" else None,
                    "reason": plan.get("reason") if state == "not_available" else None,
                }
            )
        result.append(
            {
                "id": category["id"],
                "key": category["key"],
                "name": category["name"],
                "color": category["color"],
                "total": len(items),
                **counts,
                "indicators": items,
            }
        )
    return result


def sources(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The four states of each source, as the release attests them."""
    return [
        {
            "source_id": entry["source_id"],
            "ref": entry.get("ref"),
            "producer": entry["producer"],
            "scope": entry["scope"],
            "license": entry.get("license"),
            "acquisition": entry["acquisition"],
        }
        for entry in entries
    ]


def timeline() -> dict[str, Any]:
    raw = config.timeline_config()
    return {
        "updated": raw["updated"],
        "tiers": {str(key): value for key, value in raw["tiers"].items()},
        "milestones": [dict(item) for item in raw["milestones"]],
    }


def build(record_list: list[dict[str, Any]], source_entries: list[dict[str, Any]]) -> dict[str, Any]:
    dims = dimensions(record_list)
    return {
        "dimensions": dims,
        "totals": {
            "indicators": sum(d["total"] for d in dims),
            "published": sum(d["published"] for d in dims),
            "planned": sum(d["planned"] for d in dims),
            "not_available": sum(d["not_available"] for d in dims),
        },
        "sources": sources(source_entries),
        "timeline": timeline(),
    }
