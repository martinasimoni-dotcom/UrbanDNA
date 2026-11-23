"""Percorsi del repository, risolti dalla posizione del package."""

from __future__ import annotations

from pathlib import Path

PIPELINE_DIR = Path(__file__).resolve().parent
REPO_ROOT = PIPELINE_DIR.parent.parent

CONFIG_DIR = REPO_ROOT / "config"
SCHEMAS_DIR = REPO_ROOT / "schemas"
DOCS_DIR = REPO_ROOT / "docs"

DATA_RAW = REPO_ROOT / "data" / "raw"
DATA_INTERIM = REPO_ROOT / "data" / "interim"
DATA_PROCESSED = REPO_ROOT / "data" / "processed"

WEB_PUBLIC = REPO_ROOT / "apps" / "web" / "public"
RELEASES_DIR = WEB_PUBLIC / "data" / "releases"


def release_dir(release_id: str) -> Path:
    return RELEASES_DIR / release_id


def raw_dir(source_id: str) -> Path:
    return DATA_RAW / source_id
