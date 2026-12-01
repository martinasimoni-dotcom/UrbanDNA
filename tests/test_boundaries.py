"""Boundary export and attribution.

The fixtures here are synthetic and live only in tests. They check the rules that
make a published boundary honest: provenance travels with the file, the display
copy does not drift from the analysis geometry, and a source without a credit line
cannot be published.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from pyproj import Transformer
from shapely.geometry import Polygon, shape
from shapely.ops import transform

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "pipeline"))

from moreless import config  # noqa: E402
from moreless.export import boundaries  # noqa: E402
from moreless.geometry import aoi as aoi_module  # noqa: E402

CRS = "EPSG:28992"  # Rotterdam's analysis CRS


def _wiggly_square(x0: float, y0: float, side: float, step: float = 7.0) -> Polygon:
    """A square with a 2 m zig-zag edge, so simplification has something to remove."""
    pts = []
    n = int(side / step)
    for i in range(n):
        pts.append((x0 + i * step, y0 + (2.0 if i % 2 else 0.0)))
    for i in range(n):
        pts.append((x0 + side + (2.0 if i % 2 else 0.0), y0 + i * step))
    for i in range(n):
        pts.append((x0 + side - i * step, y0 + side + (2.0 if i % 2 else 0.0)))
    for i in range(n):
        pts.append((x0 + (2.0 if i % 2 else 0.0), y0 + side - i * step))
    return Polygon(pts).buffer(0)


def _aoi(evidence: str = "observed") -> aoi_module.Aoi:
    geometry = _wiggly_square(90_000.0, 435_000.0, 5_000.0)
    return aoi_module.build(
        city_id="rotterdam",
        source_id="src-L17-cbs-wijkbuurtkaart-2024",
        analysis_crs=CRS,
        boundary_kind="administrative_municipality_statistical_part",
        boundary_version="test",
        evidence_type=evidence,
        analysis_geometry=geometry,
        admin_geometry=geometry,
        official_areas_ha={},
        qa={},
        lineage=[],
    )


class TestAttributionTexts:
    def test_uses_the_producers_wording_not_the_source_id(self) -> None:
        texts = boundaries.attribution_texts(["src-G02-worldcover"])
        assert texts and not texts[0].startswith("src-")
        # CC BY 4.0 wording asked for by ESA for a published map.
        assert "ESA WorldCover project 2021" in texts[0]
        assert "Contains modified Copernicus Sentinel data (2021)" in texts[0]

    def test_keeps_order_and_drops_duplicates(self) -> None:
        texts = boundaries.attribution_texts(
            ["src-L17-cbs-wijkbuurtkaart-2024", "src-G02-worldcover", "src-L17-cbs-wijkbuurtkaart-2024"]
        )
        assert len(texts) == 2
        assert "CBS" in texts[0] and "ESA" in texts[1]

    def test_a_source_without_a_credit_line_stops_the_release(self) -> None:
        # ERA5-Land has no attribution_text in the registry yet: publishing it must fail.
        assert not (config.source("src-G06-era5-land").get("attribution_text") or "").strip()
        with pytest.raises(ValueError, match="attribution_text missing"):
            boundaries.attribution_texts(["src-G06-era5-land"])

    def test_every_source_already_published_has_a_credit_line(self) -> None:
        for source_id in ("src-G02-worldcover", "src-L17-cbs-wijkbuurtkaart-2024"):
            assert boundaries.attribution_texts([source_id])


class TestBoundaryFile:
    def test_provenance_travels_with_the_file(self) -> None:
        feature = boundaries.boundary_feature_collection(_aoi())["features"][0]
        props = feature["properties"]
        source = config.source("src-L17-cbs-wijkbuurtkaart-2024")
        assert props["city_id"] == "rotterdam"
        assert props["source_id"] == "src-L17-cbs-wijkbuurtkaart-2024"
        assert props["license"] == source["license"]
        assert props["attribution"] == ["Wijk- en Buurtkaart 2024 v2 © CBS en Kadaster"]
        assert props["boundary_version"] == "test"
        assert "not on this file" in props["note"]

    def test_evidence_type_is_passed_through_not_upgraded(self) -> None:
        for evidence in ("observed", "proxy"):
            feature = boundaries.boundary_feature_collection(_aoi(evidence))["features"][0]
            assert feature["properties"]["evidence_type"] == evidence

    def test_display_copy_is_valid_and_in_wgs84(self) -> None:
        geometry = shape(boundaries.boundary_feature_collection(_aoi())["features"][0]["geometry"])
        assert geometry.is_valid
        lon_min, lat_min, lon_max, lat_max = geometry.bounds
        # Rotterdam, roughly: a longitude near 4 E and a latitude near 51.9 N.
        assert 3.5 < lon_min < lon_max < 5.0
        assert 51.0 < lat_min < lat_max < 53.0

    def test_simplification_removes_vertices_but_not_area(self) -> None:
        aoi = _aoi()
        props = boundaries.boundary_feature_collection(aoi)["features"][0]["properties"]
        assert props["vertices_display"] < props["vertices_analysis"]
        geometry = shape(boundaries.boundary_feature_collection(aoi)["features"][0]["geometry"])
        to_metres = Transformer.from_crs("EPSG:4326", CRS, always_xy=True)
        display_area = transform(to_metres.transform, geometry).area
        drift = abs(display_area - aoi.analysis_area_m2) / aoi.analysis_area_m2
        assert drift < 0.005

    def test_the_file_declares_how_much_it_was_simplified(self) -> None:
        props = boundaries.boundary_feature_collection(_aoi())["features"][0]["properties"]
        assert props["display_simplification_m"] == boundaries.DISPLAY_SIMPLIFY_M

    def test_vertex_count_includes_holes(self) -> None:
        outer = [(0, 0), (10, 0), (10, 10), (0, 10)]
        hole = [(2, 2), (4, 2), (4, 4), (2, 4)]
        assert boundaries.count_vertices(Polygon(outer)) == 5
        assert boundaries.count_vertices(Polygon(outer, [hole])) == 10
