"""Basemap extraction: command construction and failure handling, with no network."""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "pipeline"))

from moreless import basemap  # noqa: E402
from moreless.adapters.base import GapError  # noqa: E402


@pytest.fixture
def sandbox(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(basemap, "OUTPUT_DIR", tmp_path / "basemap")
    monkeypatch.setattr(basemap, "REPORT", tmp_path / "report.json")
    monkeypatch.setattr(basemap, "city_bbox", lambda city: (1.0, 2.0, 3.0, 4.0))
    monkeypatch.setattr(basemap, "binary", lambda: Path("pmtiles"))
    return tmp_path


def test_cuts_the_pinned_build_with_the_box_and_maxzoom(sandbox: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[list[str]] = []

    def fake_run(cmd, **kwargs):
        seen.append(cmd)
        Path(cmd[3]).write_bytes(b"pmtiles")
        return SimpleNamespace(returncode=0, stderr="")

    monkeypatch.setattr(basemap.subprocess, "run", fake_run)
    entry = basemap.extract_city("rotterdam")
    assert seen[0][1:3] == ["extract", basemap.BUILD_URL]
    assert "--bbox=1.0000,2.0000,3.0000,4.0000" in seen[0] and f"--maxzoom={basemap.MAXZOOM}" in seen[0]
    assert entry["bytes"] == 7 and entry["from_cache"] is False


def test_an_existing_file_is_kept_not_cut_again(sandbox: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (sandbox / "basemap").mkdir()
    (sandbox / "basemap" / "rotterdam.pmtiles").write_bytes(b"x")
    monkeypatch.setattr(basemap.subprocess, "run", lambda *a, **k: pytest.fail("must not run"))
    assert basemap.extract_city("rotterdam")["from_cache"] is True


def test_a_failed_cut_leaves_no_file_and_says_why(sandbox: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(basemap.subprocess, "run", lambda *a, **k: SimpleNamespace(returncode=1, stderr="boom"))
    with pytest.raises(GapError):
        basemap.extract_city("rotterdam")
    assert not (sandbox / "basemap" / "rotterdam.pmtiles").exists()
