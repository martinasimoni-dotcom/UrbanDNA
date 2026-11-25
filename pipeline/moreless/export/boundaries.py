"""City boundaries for the map, and the attribution text that must travel with them.

Two things live here because both are licence obligations, not cosmetics:

  - the boundary drawn on the city map is published geometry, so each file carries
    the producer, the licence and the attribution it was acquired under;
  - an attribution shown to the reader must be the producer's own wording, read
    from `config/sources.yml`, never an internal source id.

The boundary used for calculation is the full-resolution analysis geometry. The
file published here is a display copy, simplified, and says so. The statistics
never read it back.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pyproj import Transformer
from shapely.geometry import mapping
from shapely.ops import transform as shapely_transform

from .. import config
from ..geometry import aoi as aoi_module

# Display simplification in metres of the city's analysis CRS. Far below one pixel
# at city zoom, and about ten times the 1 m the boundary file's own precision
# deserves. Recorded in each file so nobody mistakes it for the analysis geometry.
DISPLAY_SIMPLIFY_M = 10.0

DISPLAY_CRS = "EPSG:4326"


def attribution_texts(source_ids: list[str]) -> list[str]:
    """The producers' own attribution wording, in order, without duplicates.

    Raises when a source that is about to be published has no attribution text:
    a missing credit must stop the release, not slip through as an empty string.
    """
    texts: list[str] = []
    missing: list[str] = []
    for source_id in source_ids:
        text = (config.source(source_id).get("attribution_text") or "").strip()
        if not text:
            missing.append(source_id)
        elif text not in texts:
            texts.append(text)
    if missing:
        raise ValueError(
            "attribution_text missing in config/sources.yml for: " + ", ".join(missing)
        )
    return texts


def count_vertices(geometry: Any) -> int:
    """Number of coordinate pairs in a (Multi)Polygon."""
    polygons = getattr(geometry, "geoms", [geometry])
    total = 0
    for polygon in polygons:
        total += len(polygon.exterior.coords)
        total += sum(len(ring.coords) for ring in polygon.interiors)
    return total


def boundary_feature_collection(aoi: aoi_module.Aoi) -> dict[str, Any]:
    """Display GeoJSON of the analysis boundary, in WGS 84, with provenance."""
    to_display = Transformer.from_crs(aoi.analysis_crs, DISPLAY_CRS, always_xy=True)
    analysis = aoi.analysis_geometry
    simplified = analysis.simplify(DISPLAY_SIMPLIFY_M, preserve_topology=True)
    display = shapely_transform(to_display.transform, simplified)

    source = config.source(aoi.source_id)
    attribution = attribution_texts([aoi.source_id])

    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "id": aoi.city_id,
                "geometry": mapping(display),
                "properties": {
                    "city_id": aoi.city_id,
                    "boundary_kind": aoi.boundary_kind,
                    "boundary_version": aoi.boundary_version,
                    "evidence_type": aoi.evidence_type,
                    "source_id": aoi.source_id,
                    "producer": source.get("producer"),
                    "license": source.get("license"),
                    "attribution": attribution,
                    "display_simplification_m": DISPLAY_SIMPLIFY_M,
                    "analysis_area_km2": round(aoi.analysis_area_m2 / 1e6, 3),
                    "vertices_analysis": count_vertices(analysis),
                    "vertices_display": count_vertices(simplified),
                    "note": (
                        "Display copy, simplified for drawing. Statistics are computed "
                        "on the full-resolution analysis geometry, not on this file."
                    ),
                },
            }
        ],
    }


def write_boundaries(staging: Path, release_id: str) -> dict[str, dict[str, Any]]:
    """One boundary file per city whose perimeter has been acquired."""
    written: dict[str, dict[str, Any]] = {}
    for city_id in aoi_module.acquired_city_ids():
        aoi = aoi_module.load(city_id)
        if aoi is None:
            continue
        collection = boundary_feature_collection(aoi)
        target = staging / "boundaries" / f"{city_id}.geojson"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(collection, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )
        properties = collection["features"][0]["properties"]
        written[city_id] = {
            "url": f"data/releases/{release_id}/boundaries/{city_id}.geojson",
            "bytes": target.stat().st_size,
            "license": properties["license"],
            "attribution": properties["attribution"],
            "evidence_type": properties["evidence_type"],
            "display_simplification_m": DISPLAY_SIMPLIFY_M,
        }
    return written
