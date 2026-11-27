"""config/plan_status.yml: every entry is a real indicator and a plan has to be written down."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "pipeline"))

from moreless import config  # noqa: E402


def test_every_entry_is_a_known_indicator() -> None:
    known = {indicator.id for indicator in config.indicators()}
    assert set(config.plan_status_config()["indicators"]) <= known


def test_statuses_are_planned_or_not_available() -> None:
    for entry in config.plan_status_config()["indicators"].values():
        assert entry["status"] in {"planned", "not_available"}


def test_not_available_always_says_why() -> None:
    for indicator_id, entry in config.plan_status_config()["indicators"].items():
        if entry["status"] == "not_available":
            assert entry.get("reason"), indicator_id


def test_planned_names_a_scope_and_a_source() -> None:
    for indicator_id, entry in config.plan_status_config()["indicators"].items():
        if entry["status"] == "planned":
            assert entry.get("scope") and entry.get("source"), indicator_id


def test_an_unlisted_indicator_is_not_available_never_planned() -> None:
    assert config.plan_status("NOT-AN-ID")["status"] == "not_available"


def test_tier_three_waits_for_the_owner() -> None:
    # ERA5-Land and the 3D comfort service need accounts and a permission the owner has not given yet.
    for indicator_id in ("C03", "C05", "C06", "C07", "R04"):
        assert config.plan_status(indicator_id)["status"] == "not_available"
