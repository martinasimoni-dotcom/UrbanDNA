/**
 * Blocks layer: the active indicator drawn by urban block, from the city's blocks PMTiles.
 *
 * Display support only. The values have the same definition as the 250 m grid (computed by the pipeline from the
 * native raster); DNA, Compare and every statistic stay on the 250 m grid. Same colour scale as the grid layer
 * (the manifest legend of the 250 m layer), same states: property absent = missing (hatch, never a colour of
 * the scale), `na` lists the indicators that are not applicable. No outline on any shape.
 */

import type { FilterSpecification, Map as MapLibreMap } from "maplibre-gl";
import type { LegendSpec } from "../data/types";
import { colorExpression, ensureHatch, HATCH_IMAGE, NOT_APPLICABLE_COLOR } from "./gridLayer";

export interface BlocksCityEntry {
  url: string;
  source_layer: string;
  indicators: string[];
  blocks: number;
  min_zoom: number;
  max_zoom: number;
  states?: Record<string, { value: number; missing: number; not_applicable: number }>;
  /** Resolution of the source raster behind each indicator, in metres (10 for WorldCover). */
  native_resolution_m?: Record<string, number>;
  /** Where the block value has another unit or scale than the 250 m layer: its own legend. */
  overrides?: Record<string, { unit: string; stops: Array<{ value: number; color: string; label?: string }> }>;
}

export interface BlocksIndex {
  cities: Record<string, BlocksCityEntry>;
  note?: string;
}

export const BLOCKS_SOURCE = "blocks";
export const BLOCK_LAYER_IDS = { fill: "blocks-fill", missing: "blocks-missing", notApplicable: "blocks-na" } as const;

export async function loadBlocksIndex(): Promise<BlocksIndex | null> {
  try {
    const root = new URL(import.meta.env.BASE_URL, window.location.origin);
    const response = await fetch(new URL("blocks/index.json", root));
    if (!response.ok) return null;
    return (await response.json()) as BlocksIndex;
  } catch {
    return null;
  }
}

export function blocksFor(index: BlocksIndex | null, cityId: string, indicatorId: string | null): BlocksCityEntry | null {
  const entry = index?.cities?.[cityId];
  return entry && indicatorId && entry.indicators.includes(indicatorId) ? entry : null;
}

function notApplicable(indicatorId: string): FilterSpecification {
  return ["in", indicatorId, ["coalesce", ["get", "na"], ""]] as FilterSpecification;
}

export function applyBlocksLayer(
  map: MapLibreMap,
  entry: BlocksCityEntry,
  indicatorId: string,
  legend: LegendSpec,
  beforeId?: string,
): void {
  if (!map.getSource(BLOCKS_SOURCE)) {
    const root = new URL(import.meta.env.BASE_URL, window.location.origin);
    map.addSource(BLOCKS_SOURCE, {
      type: "vector",
      url: `pmtiles://${new URL(entry.url, root).href}`,
      promoteId: "id",
      attribution: "Blocks: © OpenStreetMap contributors",
    });
  }
  const common = { source: BLOCKS_SOURCE, "source-layer": entry.source_layer, minzoom: entry.min_zoom } as const;
  const valued = ["has", indicatorId] as FilterSpecification;
  const missing = ["all", ["!", ["has", indicatorId]], ["!", notApplicable(indicatorId)]] as FilterSpecification;
  ensureHatch(map, legend.missing_color);
  if (!map.getLayer(BLOCK_LAYER_IDS.notApplicable)) {
    map.addLayer({ id: BLOCK_LAYER_IDS.notApplicable, type: "fill", ...common, filter: notApplicable(indicatorId),
      paint: { "fill-color": legend.not_applicable_color ?? NOT_APPLICABLE_COLOR, "fill-antialias": true } }, beforeId);
    map.addLayer({ id: BLOCK_LAYER_IDS.missing, type: "fill", ...common, filter: missing,
      paint: { "fill-pattern": HATCH_IMAGE } }, beforeId);
    map.addLayer({ id: BLOCK_LAYER_IDS.fill, type: "fill", ...common, filter: valued,
      paint: { "fill-color": colorExpression(indicatorId, legend), "fill-antialias": true } }, beforeId);
  } else {
    map.setFilter(BLOCK_LAYER_IDS.notApplicable, notApplicable(indicatorId));
    map.setFilter(BLOCK_LAYER_IDS.missing, missing);
    map.setFilter(BLOCK_LAYER_IDS.fill, valued);
    map.setPaintProperty(BLOCK_LAYER_IDS.fill, "fill-color", colorExpression(indicatorId, legend));
  }
}

export function removeBlocksLayer(map: MapLibreMap): void {
  for (const id of Object.values(BLOCK_LAYER_IDS)) if (map.getLayer(id)) map.removeLayer(id);
  if (map.getSource(BLOCKS_SOURCE)) map.removeSource(BLOCKS_SOURCE);
}
