"""Indicatori di copertura del suolo da ESA WorldCover: G01, G02, G03, G06.

Regole della specifica applicate qui, in modo verificabile:

  - il ricampionamento di un raster categorico usa nearest neighbour;
  - le aree non si calcolano in gradi: il raster viene riproiettato nel CRS
    metrico locale della città prima di contare qualunque pixel;
  - il ritaglio avviene sull'AOI reale, non sul bbox;
  - le percentuali si ottengono aggregando numeratore e denominatore, mai come
    media delle percentuali delle celle;
  - NoData non è zero: i pixel non classificati escono da numeratore e
    denominatore e finiscono in `coverage_fraction`;
  - una cella viene pubblicata solo oltre la soglia di copertura documentata.

`A_land` è la superficie terrestre derivata dalla classificazione, cioè l'area
valida meno la classe acqua. Non è l'area del perimetro, che comprende le acque
interne, e il confronto fra le due è un controllo di qualità, non una
correzione.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.features import rasterize
from rasterio.transform import from_bounds, from_origin
from rasterio.warp import reproject
from rasterio.windows import from_bounds as window_from_bounds

from .. import config
from ..adapters import worldcover
from ..adapters.base import GapError
from ..geometry import aoi as aoi_module
from ..geometry import grid as grid_module

SOURCE_ID = worldcover.SOURCE_ID
PERIOD = str(worldcover.REFERENCE_YEAR)

# Soglia progettuale: si pubblica una cella solo se almeno l'80% della sua parte
# interna all'AOI ha una classificazione valida. Da validare con analisi di
# sensibilità, non è una prescrizione del produttore.
MIN_COVERAGE_FRACTION = 0.80

# Una cella con una scheggia di AOI produce un valore rumoroso: sotto questa
# soglia la cella resta non pubblicata e il motivo è la copertura insufficiente.
MIN_AOI_PIXELS = 25  # 2500 m² su 62500, cioè il 4% della cella

# G06: area minima della patch vegetale, 100 m², che a 10 m è un pixel.
MIN_PATCH_PIXELS = 1

INDICATOR_IDS = ("G01", "G02", "G03", "G06")


@dataclass
class RasterBlock:
    """Raster di lavoro: classi WorldCover e maschera dell'AOI, stessa griglia."""

    classes: np.ndarray
    inside_aoi: np.ndarray
    spec: grid_module.GridSpec
    tiles: list[dict[str, Any]]


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_raster(city_id: str, *, size_m: int = 250) -> RasterBlock:
    """Riproietta le tile nel CRS di analisi e rasterizza l'AOI sulla stessa griglia."""
    aoi = aoi_module.load(city_id)
    if aoi is None:
        raise GapError(
            SOURCE_ID,
            "incompatible_geography",
            f"nessun AOI per {city_id}: acquisire prima il perimetro ufficiale",
        )

    acquisition = worldcover.acquire(city_id)
    tiles = acquisition["tiles"]
    if not tiles:
        raise GapError(SOURCE_ID, "not_sourced", "nessuna tile disponibile per l'AOI")

    spec = grid_module.spec_for_bounds(
        aoi.analysis_geometry.bounds, size_m, worldcover.NATIVE_RESOLUTION_M
    )
    dst_transform = from_origin(
        spec.min_x, spec.max_y, spec.pixel_m, spec.pixel_m
    )
    classes = np.zeros((spec.height_px, spec.width_px), dtype=np.uint8)

    for tile in tiles:
        with rasterio.open(tile["path"]) as src:
            if src.crs is None:
                raise GapError(SOURCE_ID, "incompatible_geography", "tile senza CRS")
            # Finestra di lettura sul bbox dell'AOI con un margine di sicurezza,
            # per non caricare in memoria una tile di 3 gradi per lato.
            lon_min, lat_min, lon_max, lat_max = aoi.bbox_wgs84
            margin = 0.02
            window = window_from_bounds(
                lon_min - margin,
                lat_min - margin,
                lon_max + margin,
                lat_max + margin,
                src.transform,
            )
            window = window.intersection(
                rasterio.windows.Window(0, 0, src.width, src.height)
            )
            source = src.read(1, window=window)
            source_transform = src.window_transform(window)

            patch = np.zeros_like(classes)
            reproject(
                source=source,
                destination=patch,
                src_transform=source_transform,
                src_crs=src.crs,
                dst_transform=dst_transform,
                dst_crs=aoi.analysis_crs,
                # Raster categorico: nearest neighbour, mai una media di codici.
                resampling=Resampling.nearest,
                src_nodata=worldcover.NODATA,
                dst_nodata=worldcover.NODATA,
            )
            # Mosaico fra tile: si scrive solo dove non c'è ancora un valore.
            classes = np.where(classes == worldcover.NODATA, patch, classes)

    inside_aoi = (
        rasterize(
            [(aoi.analysis_geometry, 1)],
            out_shape=classes.shape,
            transform=dst_transform,
            fill=0,
            all_touched=False,
            dtype="uint8",
        )
        == 1
    )

    return RasterBlock(classes=classes, inside_aoi=inside_aoi, spec=spec, tiles=tiles)


def _blocks(array: np.ndarray, factor: int) -> np.ndarray:
    """Riorganizza il raster in blocchi cella per cella: (righe, colonne, pixel)."""
    rows = array.shape[0] // factor
    cols = array.shape[1] // factor
    return (
        array[: rows * factor, : cols * factor]
        .reshape(rows, factor, cols, factor)
        .swapaxes(1, 2)
        .reshape(rows, cols, factor * factor)
    )


def count_patches(mask: np.ndarray, min_pixels: int = MIN_PATCH_PIXELS) -> int:
    """Patch con connettività a 8 vicini, senza SciPy.

    Scansione iterativa con stack esplicito: evita la ricorsione e tiene il
    conteggio deterministico, che è quello che serve a G06.
    """
    if not mask.any():
        return 0
    visited = np.zeros_like(mask, dtype=bool)
    height, width = mask.shape
    patches = 0
    neighbours = (
        (-1, -1), (-1, 0), (-1, 1),
        (0, -1), (0, 1),
        (1, -1), (1, 0), (1, 1),
    )
    for start_y, start_x in zip(*np.nonzero(mask)):
        if visited[start_y, start_x]:
            continue
        stack = [(int(start_y), int(start_x))]
        visited[start_y, start_x] = True
        size = 0
        while stack:
            y, x = stack.pop()
            size += 1
            for dy, dx in neighbours:
                ny, nx = y + dy, x + dx
                if 0 <= ny < height and 0 <= nx < width:
                    if mask[ny, nx] and not visited[ny, nx]:
                        visited[ny, nx] = True
                        stack.append((ny, nx))
        if size >= min_pixels:
            patches += 1
    return patches


@dataclass
class CellStats:
    """Conteggi di pixel per una cella o per la città. Mai percentuali grezze."""

    aoi_pixels: int
    valid_pixels: int
    water_pixels: int
    land_pixels: int
    vegetation_pixels: int
    tree_pixels: int
    built_up_pixels: int

    @property
    def coverage_fraction(self) -> float | None:
        if self.aoi_pixels == 0:
            return None
        return self.valid_pixels / self.aoi_pixels


def _stats_from_counts(counts: dict[int, int], aoi_pixels: int) -> CellStats:
    valid = sum(counts.values())
    water = counts.get(worldcover.WATER_CLASS, 0)
    vegetation = sum(counts.get(code, 0) for code in worldcover.VEGETATION_CLASSES)
    return CellStats(
        aoi_pixels=aoi_pixels,
        valid_pixels=valid,
        water_pixels=water,
        land_pixels=valid - water,
        vegetation_pixels=vegetation,
        tree_pixels=counts.get(worldcover.TREE_CLASS, 0),
        built_up_pixels=counts.get(worldcover.BUILT_UP_CLASS, 0),
    )


def city_stats(block: RasterBlock) -> CellStats:
    """Conteggi su tutto l'AOI. Aggrega i pixel, non le percentuali delle celle."""
    inside = block.classes[block.inside_aoi]
    codes, counts = np.unique(inside, return_counts=True)
    tally = {
        int(code): int(count)
        for code, count in zip(codes.tolist(), counts.tolist())
        if int(code) != worldcover.NODATA
    }
    return _stats_from_counts(tally, aoi_pixels=int(block.inside_aoi.sum()))


def cell_table(block: RasterBlock) -> list[dict[str, Any]]:
    """Statistiche per cella, con conteggio delle patch vegetali."""
    factor = block.spec.pixels_per_cell
    class_blocks = _blocks(block.classes, factor)
    aoi_blocks = _blocks(block.inside_aoi.astype(np.uint8), factor)

    rows, cols, _ = class_blocks.shape
    result: list[dict[str, Any]] = []
    for row in range(rows):
        for col in range(cols):
            aoi_pixels = int(aoi_blocks[row, col].sum())
            if aoi_pixels == 0:
                continue
            values = class_blocks[row, col]
            mask = aoi_blocks[row, col].astype(bool)
            inside = values[mask]
            codes, counts = np.unique(inside, return_counts=True)
            tally = {
                int(code): int(count)
                for code, count in zip(codes.tolist(), counts.tolist())
                if int(code) != worldcover.NODATA
            }
            stats = _stats_from_counts(tally, aoi_pixels=aoi_pixels)

            # Le patch si contano sulla matrice 2D della cella, non sul vettore.
            square = values.reshape(factor, factor)
            square_mask = mask.reshape(factor, factor)
            vegetation = np.isin(square, worldcover.VEGETATION_CLASSES) & square_mask
            patches = count_patches(vegetation)

            # La riga 0 dei blocchi è in alto (nord): la griglia conta da sud.
            grid_row = rows - 1 - row
            result.append(
                {
                    "cell_id": block.spec.cell_id(col, grid_row),
                    "col": col,
                    "row": grid_row,
                    "bounds": block.spec.cell_bounds(col, grid_row),
                    "stats": stats,
                    "patches": patches,
                    "partial": aoi_pixels < factor * factor,
                }
            )
    return result


def _pixel_area_m2() -> float:
    return float(worldcover.NATIVE_RESOLUTION_M**2)


def round_significant(value: float, digits: int = 6) -> float:
    """Arrotonda a cifre significative, non a decimali fissi.

    Serve perche numeratori e denominatori dei quattro indicatori vivono su
    scale molto diverse: l'area in metri quadrati di una cella e dell'ordine di
    10^4, mentre la stessa area in chilometri quadrati (denominatore di G06) e
    dell'ordine di 10^-2. Un arrotondamento a un decimale azzererebbe il
    secondo, pubblicando un denominatore zero accanto a un valore valido.
    """
    if value == 0:
        return 0.0
    magnitude = math.floor(math.log10(abs(value)))
    return round(value, max(0, digits - 1 - magnitude))


def indicator_values(stats: CellStats, patches: int) -> dict[str, dict[str, Any]]:
    """Valori dei quattro indicatori per un supporto, con numeratore e denominatore.

    Denominatori distinti e dichiarati: G01 e G02 usano la superficie terrestre
    valida, G03 l'area valida totale. Confonderli cambierebbe il significato.
    """
    pixel_area = _pixel_area_m2()
    land_m2 = stats.land_pixels * pixel_area
    valid_m2 = stats.valid_pixels * pixel_area

    def ratio(numerator_px: int, denominator_px: int) -> float | None:
        if denominator_px <= 0:
            return None
        return 100.0 * numerator_px / denominator_px

    return {
        "G01": {
            "value": ratio(stats.vegetation_pixels, stats.land_pixels),
            "unit": "%",
            "numerator": stats.vegetation_pixels * pixel_area,
            "denominator": land_m2,
            "aggregation_method": "pixel_count_ratio_over_valid_land",
        },
        "G02": {
            "value": ratio(stats.tree_pixels, stats.land_pixels),
            "unit": "%",
            "numerator": stats.tree_pixels * pixel_area,
            "denominator": land_m2,
            "aggregation_method": "pixel_count_ratio_over_valid_land",
        },
        "G03": {
            "value": ratio(stats.water_pixels, stats.valid_pixels),
            "unit": "%",
            "numerator": stats.water_pixels * pixel_area,
            "denominator": valid_m2,
            "aggregation_method": "pixel_count_ratio_over_total_valid",
        },
        "G06": {
            "value": (
                None if land_m2 <= 0 else patches / (land_m2 / 1_000_000.0)
            ),
            "unit": "patch/km²",
            "numerator": float(patches),
            "denominator": land_m2 / 1_000_000.0,
            "aggregation_method": "connected_components_8_neighbours_min_100m2",
        },
    }


def _value_record(
    *,
    city_id: str,
    area_id: str,
    indicator_id: str,
    payload: dict[str, Any],
    stats: CellStats,
    native_support: str,
    release_id: str,
    qa_flags: list[str],
) -> dict[str, Any]:
    """Record con valore. `evidence_type` è proxy: è una classificazione satellitare."""
    return {
        "city_id": city_id,
        "area_id": area_id,
        "indicator_id": indicator_id,
        "subseries": None,
        "period": PERIOD,
        "value": payload["value"],
        "unit": payload["unit"],
        # Classificazione satellitare: proxy, mai osservato.
        "evidence_type": "proxy",
        "source_ids": [SOURCE_ID],
        "source_period": PERIOD,
        "native_support": native_support,
        "native_resolution_m": float(worldcover.NATIVE_RESOLUTION_M),
        "aggregation_method": payload["aggregation_method"],
        "coverage_fraction": stats.coverage_fraction,
        "sample_n": stats.valid_pixels,
        "numerator": payload["numerator"],
        "denominator": payload["denominator"],
        "missing_reason": None,
        "method_version": config.method_version(),
        "computed_at": _utcnow(),
        "release_id": release_id,
        "qa_flags": qa_flags,
    }


def _publishable(stats: CellStats) -> tuple[bool, str | None]:
    """Decide se una cella è pubblicabile e, se non lo è, perché."""
    if stats.aoi_pixels < MIN_AOI_PIXELS:
        return False, "insufficient_coverage"
    coverage = stats.coverage_fraction
    if coverage is None or coverage < MIN_COVERAGE_FRACTION:
        return False, "insufficient_coverage"
    return True, None


def compute(city_id: str, *, release_id: str = "draft", size_m: int = 250) -> dict[str, Any]:
    """Calcola G01, G02, G03 e G06 per la città e per ogni cella della griglia."""
    aoi = aoi_module.load(city_id)
    if aoi is None:
        raise GapError(
            SOURCE_ID,
            "incompatible_geography",
            f"nessun AOI per {city_id}: acquisire prima il perimetro ufficiale",
        )

    block = load_raster(city_id, size_m=size_m)
    totals = city_stats(block)
    city_patches = count_patches(
        np.isin(block.classes, worldcover.VEGETATION_CLASSES) & block.inside_aoi
    )
    city_values = indicator_values(totals, city_patches)

    city_records = [
        _value_record(
            city_id=city_id,
            area_id="city",
            indicator_id=indicator_id,
            payload=city_values[indicator_id],
            stats=totals,
            native_support="city",
            release_id=release_id,
            qa_flags=["aggregated_from_pixels_not_from_cell_percentages"],
        )
        for indicator_id in INDICATOR_IDS
    ]

    cells = cell_table(block)
    series: dict[str, dict[str, Any]] = {key: {} for key in INDICATOR_IDS}
    gaps: dict[str, dict[str, str]] = {key: {} for key in INDICATOR_IDS}
    published_cells = 0

    for cell in cells:
        stats: CellStats = cell["stats"]
        ok, reason = _publishable(stats)
        values = indicator_values(stats, cell["patches"])
        if ok:
            published_cells += 1
        for indicator_id in INDICATOR_IDS:
            payload = values[indicator_id]
            if not ok or payload["value"] is None:
                gaps[indicator_id][cell["cell_id"]] = reason or "insufficient_coverage"
                continue
            series[indicator_id][cell["cell_id"]] = {
                "v": round(float(payload["value"]), 3),
                "c": round(float(stats.coverage_fraction or 0.0), 4),
                "n": round_significant(float(payload["numerator"])),
                "d": round_significant(float(payload["denominator"])),
                "p": 1 if cell["partial"] else 0,
            }

    pixel_area_km2 = _pixel_area_m2() / 1_000_000.0
    official_land_ha = aoi.official_areas_ha.get("oppervlakte_land_in_ha")
    derived_land_km2 = totals.land_pixels * pixel_area_km2
    qa = {
        "aoi_area_km2": aoi.analysis_area_m2 / 1e6,
        "rasterised_aoi_km2": totals.aoi_pixels * pixel_area_km2,
        "valid_km2": totals.valid_pixels * pixel_area_km2,
        "derived_land_km2": derived_land_km2,
        "derived_water_km2": totals.water_pixels * pixel_area_km2,
        "official_land_km2": None if official_land_ha is None else official_land_ha / 100.0,
        "land_delta_percent": (
            None
            if official_land_ha is None or official_land_ha == 0
            else 100.0 * (derived_land_km2 - official_land_ha / 100.0) / (official_land_ha / 100.0)
        ),
        "coverage_fraction": totals.coverage_fraction,
        "coverage_threshold": MIN_COVERAGE_FRACTION,
        "min_aoi_pixels": MIN_AOI_PIXELS,
        "cells_with_aoi": len(cells),
        "cells_published": published_cells,
        "city_vegetation_patches": city_patches,
        "class_shares_percent": {
            str(code): round(
                100.0
                * int(np.count_nonzero(block.classes[block.inside_aoi] == code))
                / max(1, totals.valid_pixels),
                3,
            )
            for code in sorted(worldcover.CLASSES)
            if int(np.count_nonzero(block.classes[block.inside_aoi] == code)) > 0
        },
        "notes": [
            "Riproiezione nel CRS di analisi con nearest neighbour prima di ogni conteggio.",
            "A_land deriva dalla classificazione, non dall'area del perimetro.",
            "G06 conta le patch con connettivita a 8 vicini, tagliate al bordo della cella.",
        ],
    }

    grid = {
        "size_m": size_m,
        "pixel_m": block.spec.pixel_m,
        "cols": block.spec.cols,
        "rows": block.spec.rows,
        "origin": [block.spec.min_x, block.spec.min_y],
        "analysis_crs": aoi.analysis_crs,
        "cells": [
            {"id": cell["cell_id"], "bounds": list(cell["bounds"])} for cell in cells
        ],
    }

    return {
        "city_id": city_id,
        "indicator_ids": list(INDICATOR_IDS),
        "city_records": city_records,
        "series": series,
        "gaps": gaps,
        "grid": grid,
        "qa": qa,
        "lineage": [
            {
                "source_id": SOURCE_ID,
                "evidence_type": "proxy",
                "resource_url": tile["url"],
                "sha256": tile["sha256"],
                "downloaded_at": tile["downloaded_at"],
            }
            for tile in block.tiles
        ]
        + aoi.lineage,
    }
