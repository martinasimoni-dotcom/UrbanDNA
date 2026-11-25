"""Adapter G10 — city perimeters from OpenStreetMap administrative relations.

Used for the nine cities whose official boundary was not acquired from the
producer. Every perimeter it writes is Proxy: community-mapped, not published by
the official authority. The Rotterdam boundary stays Observed (CBS and Kadaster).

Two requests per relation, both rate-limited to one per second per host and sent
with a User-Agent that identifies the application:

  1. Nominatim `lookup`, which returns the assembled polygon;
  2. the OpenStreetMap API, which returns the relation's tags, version and
     timestamp, so that every perimeter can be traced to an exact edit.

The relation id is not trusted. It was resolved from OpenStreetMap by search and is
confirmed here against the relation's own `admin_level` and `wikidata` tags, read
from the API. A mismatch stops the city instead of drawing the wrong unit.

Bogotá is the one city with two relations: the analysis perimeter is the urban part
(relation 7426387) and the Distrito Capital (12893646) is kept as the administrative
perimeter, so the rural localidad of Sumapaz does not enter the denominators.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pyproj import Transformer
from shapely.geometry import shape
from shapely.geometry.base import BaseGeometry
from shapely.ops import transform as shapely_transform

from .. import config
from ..export.boundaries import count_vertices
from ..geometry import aoi as aoi_module
from .base import GapError, fetch_url

SOURCE_ID = "src-G10-osm-admin-boundaries"
NOMINATIM_LOOKUP = "https://nominatim.openstreetmap.org/lookup"
OSM_API_RELATION = "https://api.openstreetmap.org/api/0.6/relation/{relation_id}.json"
WGS84 = "EPSG:4326"


def nominatim_url(relation_id: int) -> str:
    """Deterministic lookup URL. The relation id comes from the config, not from a guess."""
    return (
        f"{NOMINATIM_LOOKUP}?osm_ids=R{relation_id}&format=geojson"
        "&polygon_geojson=1&extratags=1&addressdetails=0"
    )


def osm_api_url(relation_id: int) -> str:
    return OSM_API_RELATION.format(relation_id=relation_id)


def osm_config(city_id: str) -> dict[str, Any]:
    """The `perimeter.osm` block of a city, or a gap when the city has none."""
    block = (config.city(city_id).get("perimeter") or {}).get("osm")
    if not block:
        raise GapError(
            SOURCE_ID,
            "not_sourced",
            f"{city_id} has no OSM relation configured in config/cities.yml",
        )
    return block


def verify_identity(
    *,
    relation_id: int,
    api_element: dict[str, Any],
    expected_admin_level: str,
    expected_wikidata: str,
) -> dict[str, str | None]:
    """Checks the relation is the unit the config says it is, from its own tags."""
    tags = api_element.get("tags") or {}
    problems: list[str] = []
    if api_element.get("type") != "relation" or api_element.get("id") != relation_id:
        problems.append(f"API returned {api_element.get('type')}/{api_element.get('id')}")
    if tags.get("boundary") != "administrative":
        problems.append(f"boundary={tags.get('boundary')!r}, expected 'administrative'")
    if tags.get("admin_level") != expected_admin_level:
        problems.append(
            f"admin_level={tags.get('admin_level')!r}, expected {expected_admin_level!r}"
        )
    if tags.get("wikidata") != expected_wikidata:
        problems.append(f"wikidata={tags.get('wikidata')!r}, expected {expected_wikidata!r}")
    if problems:
        raise GapError(
            SOURCE_ID,
            "incompatible_geography",
            f"relation {relation_id} is not the configured unit: " + "; ".join(problems),
        )
    return {
        "name": tags.get("name"),
        "admin_level": tags.get("admin_level"),
        "wikidata": tags.get("wikidata"),
        "population_tag": tags.get("population"),
    }


def extract_polygon(payload: dict[str, Any], relation_id: int) -> tuple[BaseGeometry, str]:
    """The polygon from a Nominatim FeatureCollection, refusing anything else."""
    features = payload.get("features") or []
    if len(features) != 1:
        raise GapError(
            SOURCE_ID,
            "download_failed",
            f"expected one feature for R{relation_id}, got {len(features)}",
        )
    properties = features[0].get("properties") or {}
    if properties.get("osm_type") != "relation" or properties.get("osm_id") != relation_id:
        raise GapError(
            SOURCE_ID,
            "incompatible_geography",
            f"Nominatim returned {properties.get('osm_type')}/{properties.get('osm_id')} "
            f"for R{relation_id}",
        )
    geometry = features[0].get("geometry")
    if not geometry or geometry.get("type") not in {"Polygon", "MultiPolygon"}:
        raise GapError(
            SOURCE_ID,
            "incompatible_geography",
            f"R{relation_id} has no polygon geometry ({(geometry or {}).get('type')})",
        )
    polygon = shape(geometry)
    if not polygon.is_valid:
        # Not repaired silently: a repaired outline is a different outline.
        raise GapError(
            SOURCE_ID,
            "download_failed",
            f"R{relation_id} geometry is not valid; it is not repaired automatically",
        )
    return polygon, str(payload.get("licence") or "")


def fetch_relation(
    relation_id: int, *, expected_admin_level: str, expected_wikidata: str
) -> dict[str, Any]:
    """Downloads, caches and checks one relation. Returns geometry and provenance."""
    nominatim = fetch_url(
        nominatim_url(relation_id),
        source_id=SOURCE_ID,
        subdir="boundaries",
        filename=f"nominatim-R{relation_id}.geojson",
    )
    api = fetch_url(
        osm_api_url(relation_id),
        source_id=SOURCE_ID,
        subdir="boundaries",
        filename=f"osm-api-R{relation_id}.json",
    )

    api_payload = json.loads(Path(api.path).read_text(encoding="utf-8"))
    elements = api_payload.get("elements") or []
    if len(elements) != 1:
        raise GapError(
            SOURCE_ID, "download_failed", f"OSM API returned {len(elements)} elements for R{relation_id}"
        )
    element = elements[0]
    identity = verify_identity(
        relation_id=relation_id,
        api_element=element,
        expected_admin_level=expected_admin_level,
        expected_wikidata=expected_wikidata,
    )

    polygon, licence_text = extract_polygon(
        json.loads(Path(nominatim.path).read_text(encoding="utf-8")), relation_id
    )

    return {
        "relation_id": relation_id,
        "geometry_wgs84": polygon,
        "identity": identity,
        # The mapper's user name and id are in the raw API file and are not kept here.
        "osm_version": element.get("version"),
        "osm_timestamp": element.get("timestamp"),
        "osm_changeset": element.get("changeset"),
        "nominatim_licence": licence_text,
        "lineage": [
            {
                "source_id": SOURCE_ID,
                "evidence_type": "proxy",
                "role": "geometry",
                "resource_url": nominatim.resource_url,
                "sha256": nominatim.sha256,
                "bytes": nominatim.bytes,
                "downloaded_at": nominatim.downloaded_at,
            },
            {
                "source_id": SOURCE_ID,
                "evidence_type": "proxy",
                "role": "relation_version",
                "resource_url": api.resource_url,
                "sha256": api.sha256,
                "bytes": api.bytes,
                "downloaded_at": api.downloaded_at,
            },
        ],
    }


def _project(geometry: BaseGeometry, analysis_crs: str) -> BaseGeometry:
    to_analysis = Transformer.from_crs(WGS84, analysis_crs, always_xy=True)
    return shapely_transform(to_analysis.transform, geometry)


def acquire(city_id: str) -> dict[str, Any]:
    """Acquires, checks and saves the perimeter of one city."""
    city = config.city(city_id)
    cfg = osm_config(city_id)
    analysis_crs = city["analysis_crs"]

    analysis = fetch_relation(
        int(cfg["analysis_relation"]),
        expected_admin_level=str(cfg["expected_admin_level"]),
        expected_wikidata=str(cfg["expected_wikidata"]),
    )
    analysis_geometry = _project(analysis["geometry_wgs84"], analysis_crs)

    admin = None
    admin_geometry = analysis_geometry
    if cfg.get("admin_relation"):
        admin = fetch_relation(
            int(cfg["admin_relation"]),
            expected_admin_level=str(cfg["admin_expected_admin_level"]),
            expected_wikidata=str(cfg["admin_expected_wikidata"]),
        )
        admin_geometry = _project(admin["geometry_wgs84"], analysis_crs)

    # How much of the analysis perimeter lies inside the administrative one. It is
    # 1.0 for a city with a single relation, and a real check for Bogotá.
    inside_fraction = (
        analysis_geometry.intersection(admin_geometry).area / analysis_geometry.area
        if analysis_geometry.area > 0
        else None
    )

    level = analysis["identity"]["admin_level"]
    kind = f"osm_admin_level_{level}"
    if admin is not None:
        kind += "_urban_part_of_district"
    version = f"osm:relation/{analysis['relation_id']}@v{analysis['osm_version']}"

    qa: dict[str, Any] = {
        "perimeter_source": "OpenStreetMap administrative relation",
        "evidence_note": "Proxy: community-mapped, not the official producer.",
        "analysis_relation": {
            "id": analysis["relation_id"],
            "version": analysis["osm_version"],
            "timestamp": analysis["osm_timestamp"],
            "changeset": analysis["osm_changeset"],
            **analysis["identity"],
        },
        "analysis_area_km2": analysis_geometry.area / 1e6,
        "analysis_parts": len(getattr(analysis_geometry, "geoms", [analysis_geometry])),
        "analysis_vertices": count_vertices(analysis_geometry),
        "admin_area_km2": admin_geometry.area / 1e6,
        "analysis_inside_admin_fraction": inside_fraction,
        "analysis_perimeter_rule": (
            "the urban part of the Distrito Capital; the district stays the administrative perimeter"
            if admin is not None
            else "the OSM administrative relation, whole"
        ),
        "a_land_note": (
            "Total area of the perimeter is not land area. A_land is derived from the land "
            "cover classification, as for Rotterdam; it is filled once the raster is acquired."
        ),
        "nominatim_licence": analysis["nominatim_licence"],
    }
    if admin is not None:
        qa["admin_relation"] = {
            "id": admin["relation_id"],
            "version": admin["osm_version"],
            "timestamp": admin["osm_timestamp"],
            "changeset": admin["osm_changeset"],
            **admin["identity"],
        }

    aoi = aoi_module.build(
        city_id=city_id,
        source_id=SOURCE_ID,
        analysis_crs=analysis_crs,
        boundary_kind=kind,
        boundary_version=version,
        evidence_type="proxy",
        analysis_geometry=analysis_geometry,
        admin_geometry=admin_geometry,
        official_areas_ha={},
        qa=qa,
        lineage=analysis["lineage"] + (admin["lineage"] if admin else []),
    )
    saved = aoi_module.save(aoi)

    return {
        "source_id": SOURCE_ID,
        "city_id": city_id,
        "aoi_path": str(saved),
        "relation": analysis["relation_id"],
        "version": analysis["osm_version"],
        "timestamp": analysis["osm_timestamp"],
        "admin_level": level,
        "area_km2": round(analysis_geometry.area / 1e6, 2),
        "admin_area_km2": round(admin_geometry.area / 1e6, 2),
        "parts": qa["analysis_parts"],
        "vertices": qa["analysis_vertices"],
        "center_wgs84": [round(v, 5) for v in aoi.center_wgs84],
        "bbox_wgs84": [round(v, 5) for v in aoi.bbox_wgs84],
        "analysis_inside_admin_fraction": (
            None if inside_fraction is None else round(inside_fraction, 4)
        ),
    }


def configured_city_ids() -> list[str]:
    return [
        city["id"]
        for city in config.cities()
        if (city.get("perimeter") or {}).get("osm")
    ]


def acquire_all() -> dict[str, Any]:
    """Every configured city in one process, so the rate limit holds across cities."""
    done: list[dict[str, Any]] = []
    failed: list[dict[str, str]] = []
    for city_id in configured_city_ids():
        try:
            done.append(acquire(city_id))
        except GapError as error:
            failed.append(
                {"city_id": city_id, "missing_reason": error.reason, "detail": error.detail}
            )
    return {"source_id": SOURCE_ID, "acquired": done, "failed": failed}
