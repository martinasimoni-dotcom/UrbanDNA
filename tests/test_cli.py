"""The `regenerate` command: the one command that rebuilds everything that is not in git.

The steps are replaced by recorders, so nothing here downloads or computes. What is tested
is the order, that it stops at the first failure, and that `build` reports a blocked
indicator as a failure instead of silently succeeding.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "pipeline"))

from moreless import __main__ as cli  # noqa: E402
from moreless import config  # noqa: E402


@pytest.fixture
def calls(monkeypatch: pytest.MonkeyPatch) -> list[tuple]:
    recorded: list[tuple] = []

    def make(name: str, code: int = 0):
        def run(args: argparse.Namespace) -> int:
            recorded.append((name, getattr(args, "source", None), getattr(args, "city", None)))
            return code if code and name == "fail" else 0

        return run

    for name in ("fetch", "basemap", "build", "support", "export", "validate", "status"):
        monkeypatch.setattr(cli, f"cmd_{name}", make(name))
    return recorded


def args(**extra) -> argparse.Namespace:
    base = {"release": "draft", "no_fetch": False}
    base.update(extra)
    return argparse.Namespace(**base)


class TestRegenerate:
    def test_runs_perimeters_then_tiles_then_every_city_then_export_and_validate(self, calls) -> None:
        assert cli.cmd_regenerate(args()) == 0
        names = [c[0] for c in calls]
        fetches = [c for c in calls if c[0] == "fetch"]
        assert [(c[1], c[2]) for c in fetches] == [
            ("src-L17-cbs-wijkbuurtkaart-2024", None),
            ("src-G10-osm-admin-boundaries", "all"),
            ("src-G02-worldcover", "all"),
        ]
        # Perimeters before the tiles, because the tiles are chosen from the perimeters.
        assert names.index("fetch") < names.index("build")
        # The basemap is cut from the perimeters too, and before any city is built.
        assert names.index("basemap") > max(i for i, n in enumerate(names) if n == "fetch")
        assert names.index("basemap") < names.index("build")
        assert [c[2] for c in calls if c[0] == "build"] == config.city_ids()
        assert names[-4:] == ["support", "export", "validate", "status"]

    def test_no_fetch_skips_every_download(self, calls) -> None:
        assert cli.cmd_regenerate(args(no_fetch=True)) == 0
        assert not [c for c in calls if c[0] == "fetch"]
        assert len([c for c in calls if c[0] == "build"]) == 11

    def test_stops_at_the_first_failed_download(self, monkeypatch: pytest.MonkeyPatch) -> None:
        recorded: list[str] = []

        def fetch(namespace: argparse.Namespace) -> int:
            recorded.append(namespace.source)
            return 1 if namespace.source == "src-G10-osm-admin-boundaries" else 0

        monkeypatch.setattr(cli, "cmd_fetch", fetch)
        monkeypatch.setattr(cli, "cmd_basemap", lambda a: 0)
        monkeypatch.setattr(cli, "cmd_status", lambda a: 0)
        monkeypatch.setattr(cli, "cmd_support", lambda a: 0)
        for name in ("build", "export", "validate"):
            monkeypatch.setattr(cli, f"cmd_{name}", lambda a, n=name: recorded.append(n) or 0)
        assert cli.cmd_regenerate(args()) == 1
        # The tiles, the builds and the export never ran.
        assert recorded == ["src-L17-cbs-wijkbuurtkaart-2024", "src-G10-osm-admin-boundaries"]

    def test_stops_at_the_first_failed_city_build(self, monkeypatch: pytest.MonkeyPatch) -> None:
        built: list[str] = []

        def build(namespace: argparse.Namespace) -> int:
            built.append(namespace.city)
            return 1 if namespace.city == "barcelona" else 0

        monkeypatch.setattr(cli, "cmd_fetch", lambda a: 0)
        monkeypatch.setattr(cli, "cmd_basemap", lambda a: 0)
        monkeypatch.setattr(cli, "cmd_status", lambda a: 0)
        monkeypatch.setattr(cli, "cmd_support", lambda a: 0)
        monkeypatch.setattr(cli, "cmd_build", build)
        exported: list[str] = []
        monkeypatch.setattr(cli, "cmd_export", lambda a: exported.append("export") or 0)
        monkeypatch.setattr(cli, "cmd_validate", lambda a: exported.append("validate") or 0)
        assert cli.cmd_regenerate(args()) == 1
        assert built == ["rotterdam", "barcelona"]
        assert exported == []   # nothing is exported from a half-built set

    def test_a_failed_validation_is_reported_and_does_not_stop_the_release(self, monkeypatch: pytest.MonkeyPatch) -> None:
        for name in ("fetch", "basemap", "build", "support", "export", "status"):
            monkeypatch.setattr(cli, f"cmd_{name}", lambda a: 0)
        monkeypatch.setattr(cli, "cmd_validate", lambda a: 1)
        # The owner's rule: a failed check never blocks publication; the release stays a draft.
        assert cli.cmd_regenerate(args()) == 0

    def test_builds_every_declared_indicator(self, monkeypatch: pytest.MonkeyPatch) -> None:
        seen: list[str] = []
        monkeypatch.setattr(cli, "cmd_fetch", lambda a: 0)
        monkeypatch.setattr(cli, "cmd_basemap", lambda a: 0)
        monkeypatch.setattr(cli, "cmd_status", lambda a: 0)
        monkeypatch.setattr(cli, "cmd_support", lambda a: 0)
        monkeypatch.setattr(cli, "cmd_build", lambda a: seen.append(a.indicators) or 0)
        monkeypatch.setattr(cli, "cmd_export", lambda a: 0)
        monkeypatch.setattr(cli, "cmd_validate", lambda a: 0)
        cli.cmd_regenerate(args())
        assert set(seen) == {"G01,G02,G03,G06"}


class TestParser:
    def test_regenerate_is_a_command_with_release_and_no_fetch(self) -> None:
        parsed = cli.build_parser().parse_args(["regenerate", "--release", "draft", "--no-fetch"])
        assert parsed.func is cli.cmd_regenerate and parsed.no_fetch is True and parsed.release == "draft"

    def test_the_release_defaults_to_draft(self) -> None:
        assert cli.build_parser().parse_args(["regenerate"]).release == "draft"


class TestBuildExitCode:
    def test_a_declared_indicator_that_cannot_run_is_a_failure(self, monkeypatch: pytest.MonkeyPatch) -> None:
        from moreless.adapters.base import GapError
        from moreless.indicators import registry

        def blocked(city_id, release_id="draft"):
            raise GapError("src-G02-worldcover", "not_sourced", "tile N51E003 is not downloaded")

        monkeypatch.setattr(registry, "get", lambda indicator_id: blocked)
        code = cli.cmd_build(argparse.Namespace(city="rotterdam", indicators="G01", release="draft"))
        assert code == 1

    def test_an_indicator_that_is_simply_not_implemented_is_not(self, capsys) -> None:
        # M01 has no compute function: it stays a missing record and is not a failure of the build.
        code = cli.cmd_build(argparse.Namespace(city="rotterdam", indicators="M01", release="draft"))
        assert code == 0
