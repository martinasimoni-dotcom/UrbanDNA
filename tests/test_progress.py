"""The Progress block and STATUS.md: counts come from the records, reasons from the config."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "pipeline"))

from moreless import config  # noqa: E402
from moreless.export import progress, status  # noqa: E402


def record(indicator_id: str, city: str, value):
    return {"indicator_id": indicator_id, "city_id": city, "value": value, "subseries": None}


def test_published_needs_a_value_in_at_least_one_city() -> None:
    dims = progress.dimensions([record("G01", "rotterdam", 12.5), record("G01", "zagreb", None)])
    items = {i["id"]: i for d in dims for i in d["indicators"]}
    assert items["G01"]["state"] == "published" and items["G01"]["published_cities"] == 1


def test_a_zero_is_a_value() -> None:
    dims = progress.dimensions([record("G03", "rotterdam", 0)])
    assert {i["id"]: i for d in dims for i in d["indicators"]}["G03"]["state"] == "published"


def test_without_a_value_the_plan_file_decides() -> None:
    dims = progress.dimensions([])
    items = {i["id"]: i for d in dims for i in d["indicators"]}
    assert items["W01"]["state"] == "planned" and items["W01"]["scope"]
    assert items["G07"]["state"] == "not_available" and items["G07"]["reason"]
    # A planned indicator carries no reason and a not-available one carries no scope.
    assert items["W01"]["reason"] is None and items["G07"]["scope"] is None


def test_counts_add_up_to_the_seven_indicators_of_each_dimension() -> None:
    for dim in progress.dimensions([]):
        assert dim["published"] + dim["planned"] + dim["not_available"] == dim["total"] == 7


def test_the_timeline_comes_from_the_config() -> None:
    timeline = progress.timeline()
    dates = {m["date"] for m in timeline["milestones"]}
    assert "2026-12-09" in dates and "2026-12-14" in dates
    assert {str(m["tier"]) for m in timeline["milestones"] if m.get("tier")} == {"1", "2", "3"}
    # The tier waiting on accounts is conditional, never "planned".
    assert [m["state"] for m in timeline["milestones"] if m.get("tier") == 3] == ["conditional"]


def test_status_renders_from_the_block_alone() -> None:
    entries = [{"source_id": "s", "ref": "G02", "producer": "ESA WorldCover", "scope": "global", "license": "CC BY 4.0",
                "acquisition": {"identified": True, "downloaded": True, "validated": True, "publishable": True}}]
    manifest = {
        "release_id": "draft", "built_at": "2026-11-28T10:00:00Z",
        "counts": {"cities": 11, "categories": 10, "records": 1177, "records_with_value": 44},
        "known_limits": [{"title": "A limit", "text": "Said plainly."}],
        "progress": progress.build([record("G01", "rotterdam", 1.0)], entries),
    }
    text = status.render(manifest)
    assert "ESA WorldCover" in text and "A limit" in text and "2026-12-09" in text
    assert "Indicators: 1 published" in text
