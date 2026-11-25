"""Adapter L17 — confine amministrativo di Rotterdam (CBS e Kadaster, 2024 v2).

Il file nazionale contiene `gemeenten`, `wijken` e `buurten` in EPSG:28992, lo
stesso CRS metrico già dichiarato per Rotterdam in `config/cities.yml`.

Due osservazioni sul dato, verificate sul file e non assunte:

1. Ogni comune compare in DUE righe. Quella con water uguale a NEE è l'unità
   statistica e porta attributi reali; quella con water uguale a JA è il
   poligono di acqua esterna e ha OGNI attributo a -99997, il codice di
   soppressione del produttore. La somma delle due aree geometriche riproduce
   `oppervlakte_totaal_in_ha` all'ettaro: è il controllo di massa di questo
   adapter.
2. Il valore -99997 non è un numero: va letto come null. Trattarlo come numero
   produrrebbe aree e popolazioni negative.

Il perimetro di ANALISI è la sola parte statistica: includere l'acqua esterna
gonfierebbe i denominatori con una superficie priva di popolazione e di
statistiche. La scelta cambia i denominatori, quindi è registrata in
`docs/methodology.md` e nel campo `qa` dell'AOI.
"""

from __future__ import annotations

import zipfile
from pathlib import Path
from typing import Any

from shapely.ops import unary_union

from .. import config
from ..geometry import aoi as aoi_module
from ..geometry import gpkg
from ..paths import DATA_INTERIM
from .base import GapError, fetch

SOURCE_ID = "src-L17-cbs-wijkbuurtkaart-2024"
CITY_ID = "rotterdam"
GEMEENTECODE = "GM0599"
GPKG_MEMBER = "WijkBuurtkaart_2024_v2/wijkenbuurten_2024_v2.gpkg"
MUNICIPALITY_LAYER = "gemeenten"

STATISTICAL_FLAG = "NEE"
OUTER_WATER_FLAG = "JA"

# Codici di soppressione del produttore: non sono numeri.
SUPPRESSED_THRESHOLD = -99990

AREA_COLUMNS = (
    "oppervlakte_totaal_in_ha",
    "oppervlakte_land_in_ha",
    "oppervlakte_water_in_ha",
)

# Tolleranza del controllo di massa: un ettaro su 32414, cioè l'arrotondamento
# dell'attributo pubblicato. Una differenza maggiore va indagata, non assorbita.
MASS_BALANCE_TOLERANCE_HA = 1.0


def read_suppressed(value: Any) -> float | None:
    """Converte i codici di soppressione CBS in null."""
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if number <= SUPPRESSED_THRESHOLD:
        return None
    return number


def _extract_gpkg(zip_path: Path) -> Path:
    """Estrae il GeoPackage in data/interim, rigenerabile e non versionato."""
    target_dir = DATA_INTERIM / SOURCE_ID
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / Path(GPKG_MEMBER).name
    if target.exists():
        return target
    with zipfile.ZipFile(zip_path) as archive:
        if GPKG_MEMBER not in archive.namelist():
            raise GapError(
                SOURCE_ID,
                "download_failed",
                f"membro {GPKG_MEMBER} assente dall'archivio",
            )
        with archive.open(GPKG_MEMBER) as source, target.open("wb") as handle:
            while chunk := source.read(1 << 20):
                handle.write(chunk)
    return target


def acquire() -> dict[str, Any]:
    """Scarica, valida e salva l'AOI. Nessuna geometria corretta in silenzio."""
    result = fetch(SOURCE_ID)
    gpkg_path = _extract_gpkg(Path(result.path))

    layer_info = gpkg.layer(gpkg_path, MUNICIPALITY_LAYER)
    declared_crs = gpkg.srs_authority(gpkg_path, layer_info.srs_id)
    expected_crs = config.city(CITY_ID)["analysis_crs"]
    if declared_crs != expected_crs:
        raise GapError(
            SOURCE_ID,
            "incompatible_geography",
            f"CRS del file {declared_crs} diverso dal CRS di analisi {expected_crs}",
        )

    features = list(
        gpkg.read_features(
            gpkg_path,
            MUNICIPALITY_LAYER,
            columns=["gemeentecode", "gemeentenaam", "water", "jaar", *AREA_COLUMNS],
            where="gemeentecode = ?",
            params=(GEMEENTECODE,),
        )
    )
    if not features:
        raise GapError(
            SOURCE_ID,
            "incompatible_geography",
            f"codice territoriale {GEMEENTECODE} assente dal layer {MUNICIPALITY_LAYER}",
        )

    land_parts = [geom for geom, attrs in features if attrs["water"] == STATISTICAL_FLAG]
    water_parts = [geom for geom, attrs in features if attrs["water"] == OUTER_WATER_FLAG]
    if not land_parts:
        raise GapError(
            SOURCE_ID,
            "incompatible_geography",
            "nessuna geometria statistica: il perimetro non è identificabile",
        )

    invalid = [geom for geom in land_parts + water_parts if not geom.is_valid]
    if invalid:
        raise GapError(
            SOURCE_ID,
            "download_failed",
            f"{len(invalid)} geometrie non valide: non vengono riparate automaticamente",
        )

    analysis_geometry = unary_union(land_parts)
    admin_geometry = unary_union(land_parts + water_parts)

    statistical = next(
        attrs for _, attrs in features if attrs["water"] == STATISTICAL_FLAG
    )
    official = {
        column: read_suppressed(statistical.get(column)) for column in AREA_COLUMNS
    }

    # Controllo di massa: l'area geometrica complessiva deve riprodurre l'area
    # totale pubblicata. È il confronto campione/fonte richiesto dal QA.
    admin_area_ha = admin_geometry.area / 10_000.0
    declared_total_ha = official["oppervlakte_totaal_in_ha"]
    delta_ha = None if declared_total_ha is None else admin_area_ha - declared_total_ha
    mass_balance_ok = delta_ha is not None and abs(delta_ha) <= MASS_BALANCE_TOLERANCE_HA
    if delta_ha is not None and not mass_balance_ok:
        raise GapError(
            SOURCE_ID,
            "incompatible_geography",
            (
                f"controllo di massa fallito: geometria {admin_area_ha:.1f} ha "
                f"contro {declared_total_ha:.1f} ha dichiarati "
                f"(delta {delta_ha:.1f} ha)"
            ),
        )

    outer_water_ha = water_parts[0].area / 10_000.0 if water_parts else None
    inland_water_ha = (
        None
        if official["oppervlakte_water_in_ha"] is None or outer_water_ha is None
        else official["oppervlakte_water_in_ha"] - outer_water_ha
    )

    boundary_version = f"2024v2+sha256:{result.sha256[:12]}"
    aoi = aoi_module.build(
        city_id=CITY_ID,
        source_id=SOURCE_ID,
        analysis_crs=declared_crs,
        boundary_kind="administrative_municipality_statistical_part",
        boundary_version=boundary_version,
        # Confine amministrativo ufficiale pubblicato dal produttore.
        evidence_type="observed",
        analysis_geometry=analysis_geometry,
        admin_geometry=admin_geometry,
        official_areas_ha=official,
        qa={
            "territorial_code": GEMEENTECODE,
            "phenomenon_year": statistical.get("jaar"),
            "statistical_parts": len(land_parts),
            "outer_water_parts": len(water_parts),
            "analysis_area_ha": analysis_geometry.area / 10_000.0,
            "admin_area_ha": admin_area_ha,
            "outer_water_ha": outer_water_ha,
            "inland_water_ha": inland_water_ha,
            "mass_balance_delta_ha": delta_ha,
            "mass_balance_ok": mass_balance_ok,
            "mass_balance_tolerance_ha": MASS_BALANCE_TOLERANCE_HA,
            "analysis_perimeter_rule": (
                "statistical parts only; outer water has every attribute suppressed "
                "by the producer and does not enter the denominators"
            ),
            "a_land_note": (
                "oppervlakte_land_in_ha is the official land area and does NOT "
                "coincide with the area of the analysis perimeter, which includes "
                "inland water. A_land of the indicators is derived from the land "
                "cover classification and compared with this value."
            ),
            "suppression_code_note": (
                f"values less than or equal to {SUPPRESSED_THRESHOLD} are read as null"
            ),
        },
        lineage=[
            {
                "source_id": SOURCE_ID,
                "evidence_type": "observed",
                "resource_url": result.resource_url,
                "sha256": result.sha256,
                "downloaded_at": result.downloaded_at,
            }
        ],
    )
    saved = aoi_module.save(aoi)

    return {
        "source_id": SOURCE_ID,
        "city_id": CITY_ID,
        "aoi_path": str(saved),
        "boundary_version": boundary_version,
        "analysis_crs": declared_crs,
        "analysis_area_km2": round(aoi.analysis_area_m2 / 1e6, 2),
        "admin_area_km2": round(aoi.admin_area_m2 / 1e6, 2),
        "official_land_km2": (
            None
            if official["oppervlakte_land_in_ha"] is None
            else round(official["oppervlakte_land_in_ha"] / 100.0, 2)
        ),
        "mass_balance_delta_ha": delta_ha,
        "mass_balance_ok": mass_balance_ok,
        "center_wgs84": [round(value, 5) for value in aoi.center_wgs84],
        "bbox_wgs84": [round(value, 5) for value in aoi.bbox_wgs84],
        "from_cache": result.from_cache,
    }
