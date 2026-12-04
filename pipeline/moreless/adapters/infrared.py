"""Adapter — Infrared.city (C05 radiation and shade, C06 wind and UTCI, R04 shade in public space). Preflight only.

Read on https://infrared.city/docs/sdk/ (3 December 2026):
  - base URL https://api.infrared.city/v2; the key goes in the header `x-api-key` (SDK: environment variable
    INFRARED_API_KEY); "GET https://api.infrared.city/v2/health (with your x-api-key) tells you if simulations run
    normally" and "starts no simulation and costs no tokens"; "401: the key is missing or not valid";
  - analyses are submitted through the SDK (Python or TypeScript: run_area_and_wait and similar). The page "documents
    SDK methods, not raw HTTP endpoints", so this adapter calls no simulation endpoint by itself: guessing one is
    not allowed by the project rules;
  - one GeoJSON polygon in WGS84 per area; buildings as closed meshes in metres; weather from an EPW file or the
    public station catalogue; ground cells of 1 m; at most 100 non-empty tiles of 512 m per run.
  - Terms: no statement on publishing results was found. Results are published ONLY with the company's written
    permission, recorded in config/infrared_permission.yml (granted: true, date, reference).

What `preflight` checks, in order, and reports (nothing is invented, nothing runs without all of them):
  1. INFRARED_API_KEY in the environment;
  2. GET /v2/health answers 200 with the key;
  3. the written permission file;
  4. the sample areas file config/infrared_areas.geojson (one polygon per city, drawn by the project owner;
     the neighbourhoods proposed in docs/INDICATOR_PLAN.md §6.3 are names, not geometries).
Building heights inside each area must still be checked before a run (Overture height coverage is not published).
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable

from ..paths import REPO_ROOT
from .base import USER_AGENT

SOURCE_ID = "src-X01-infrared-city"
BASE = "https://api.infrared.city/v2"
KEY_ENV = "INFRARED_API_KEY"
PERMISSION_FILE = REPO_ROOT / "config" / "infrared_permission.yml"
AREAS_FILE = REPO_ROOT / "config" / "infrared_areas.geojson"


def health(key: str, opener: Callable[..., Any] = urllib.request.urlopen) -> tuple[bool, str]:
    request = urllib.request.Request(BASE + "/health", headers={"x-api-key": key, "User-Agent": USER_AGENT})
    try:
        with opener(request, timeout=30) as response:
            return response.status == 200, f"HTTP {response.status}"
    except urllib.error.HTTPError as error:
        return False, f"HTTP {error.code}"
    except OSError as error:
        return False, f"no answer: {str(error)[:120]}"


def permission_granted(path: Path = PERMISSION_FILE) -> tuple[bool, str]:
    if not path.exists():
        return False, f"{path.name} missing: written permission to publish results is required (info@infrared.city)"
    import yaml

    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if data.get("granted") is True and data.get("date") and data.get("reference"):
        return True, f"granted on {data['date']} ({data['reference']})"
    return False, f"{path.name} does not record granted: true with a date and a reference"


def areas(path: Path = AREAS_FILE) -> dict[str, Any]:
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return {f["properties"]["city_id"]: f for f in data.get("features", []) if f.get("properties", {}).get("city_id")}


def preflight(opener: Callable[..., Any] = urllib.request.urlopen, permission_path: Path = PERMISSION_FILE,
              areas_path: Path = AREAS_FILE) -> list[tuple[str, bool, str]]:
    steps: list[tuple[str, bool, str]] = []
    key = os.environ.get(KEY_ENV)
    steps.append(("api key", bool(key), f"{KEY_ENV} set" if key else f"{KEY_ENV} not set (docs/ACCOUNTS.md)"))
    if key:
        ok, detail = health(key, opener)
        steps.append(("health", ok, detail))
    ok, detail = permission_granted(permission_path)
    steps.append(("written permission", ok, detail))
    found = areas(areas_path)
    steps.append(("sample areas", bool(found), f"{len(found)} areas in {areas_path.name}" if found else f"{areas_path.name} missing"))
    steps.append(("simulation", False, "submitted through the official SDK (https://infrared.city/docs/sdk/); not run by this adapter"))
    return steps
