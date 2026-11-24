"""Area di analisi (AOI) di una città: perimetro acquisito e versionato.

Distinzione che la specifica impone e che questo modulo tiene separata:

  - `admin_geometry` è il perimetro amministrativo completo come pubblicato;
  - `analysis_geometry` è ciò su cui si calcola, che può essere un sottoinsieme
    motivato del primo (per Rotterdam: senza il poligono di acqua esterna, che
    ha ogni statistica soppressa dal produttore);
  - `A_land` NON è l'area dell'una né dell'altra: è la superficie terrestre, che
    si deriva dalla classificazione del suolo e si confronta con l'area ufficiale
    come controllo di massa.

Il centro di una città è il centroide della geometria di analisi: un valore
derivato, non una coordinata inserita a mano.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pyproj import Transformer
from shapely import wkt as shapely_wkt
from shapely.geometry.base import BaseGeometry

from ..paths import DATA_PROCESSED

AOI_DIR = DATA_PROCESSED / "aoi"
WGS84 = "EPSG:4326"


@dataclass
class Aoi:
    """AOI serializzabile. Le geometrie viaggiano in WKT nel CRS di analisi."""

    city_id: str
    source_id: str
    analysis_crs: str
    boundary_kind: str
    boundary_version: str
    evidence_type: str
    analysis_geometry_wkt: str
    admin_geometry_wkt: str
    analysis_area_m2: float
    admin_area_m2: float
    bbox_crs: tuple[float, float, float, float]
    bbox_wgs84: tuple[float, float, float, float]
    center_wgs84: tuple[float, float]
    parts: int
    official_areas_ha: dict[str, float | None] = field(default_factory=dict)
    qa: dict[str, Any] = field(default_factory=dict)
    acquired_at: str = ""
    lineage: list[dict[str, Any]] = field(default_factory=list)

    @property
    def analysis_geometry(self) -> BaseGeometry:
        return shapely_wkt.loads(self.analysis_geometry_wkt)

    @property
    def admin_geometry(self) -> BaseGeometry:
        return shapely_wkt.loads(self.admin_geometry_wkt)


def build(
    *,
    city_id: str,
    source_id: str,
    analysis_crs: str,
    boundary_kind: str,
    boundary_version: str,
    evidence_type: str,
    analysis_geometry: BaseGeometry,
    admin_geometry: BaseGeometry,
    official_areas_ha: dict[str, float | None],
    qa: dict[str, Any],
    lineage: list[dict[str, Any]],
) -> Aoi:
    to_wgs84 = Transformer.from_crs(analysis_crs, WGS84, always_xy=True)
    min_x, min_y, max_x, max_y = analysis_geometry.bounds
    lon_min, lat_min = to_wgs84.transform(min_x, min_y)
    lon_max, lat_max = to_wgs84.transform(max_x, max_y)
    centroid = analysis_geometry.centroid
    center_lon, center_lat = to_wgs84.transform(centroid.x, centroid.y)

    return Aoi(
        city_id=city_id,
        source_id=source_id,
        analysis_crs=analysis_crs,
        boundary_kind=boundary_kind,
        boundary_version=boundary_version,
        evidence_type=evidence_type,
        analysis_geometry_wkt=analysis_geometry.wkt,
        admin_geometry_wkt=admin_geometry.wkt,
        analysis_area_m2=float(analysis_geometry.area),
        admin_area_m2=float(admin_geometry.area),
        bbox_crs=(min_x, min_y, max_x, max_y),
        bbox_wgs84=(lon_min, lat_min, lon_max, lat_max),
        center_wgs84=(center_lon, center_lat),
        parts=len(getattr(analysis_geometry, "geoms", [analysis_geometry])),
        official_areas_ha=official_areas_ha,
        qa=qa,
        acquired_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        lineage=lineage,
    )


def path_for(city_id: str) -> Path:
    return AOI_DIR / f"{city_id}.json"


def save(aoi: Aoi) -> Path:
    AOI_DIR.mkdir(parents=True, exist_ok=True)
    target = path_for(aoi.city_id)
    target.write_text(
        json.dumps(asdict(aoi), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return target


def load(city_id: str) -> Aoi | None:
    """Carica l'AOI se è stato acquisito. Assente significa assente."""
    target = path_for(city_id)
    if not target.exists():
        return None
    payload = json.loads(target.read_text(encoding="utf-8"))
    payload["bbox_crs"] = tuple(payload["bbox_crs"])
    payload["bbox_wgs84"] = tuple(payload["bbox_wgs84"])
    payload["center_wgs84"] = tuple(payload["center_wgs84"])
    return Aoi(**payload)


def acquired_city_ids() -> list[str]:
    if not AOI_DIR.exists():
        return []
    return sorted(path.stem for path in AOI_DIR.glob("*.json"))
