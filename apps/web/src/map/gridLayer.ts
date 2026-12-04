/**
 * Grid layer for the active indicator.
 *
 * Visual rules:
 *
 *  - values use one continuous sequential scale (viridis, from the manifest stops), never the categorical
 *    palette of the dimensions, which identifies and does not order;
 *  - no outline on any shape: the colour carries the reading, and the gaps between cells, blocks or
 *    buildings come from the geometry itself;
 *  - a cell with no value has no property for the indicator. It is filled with a grey hatch and takes no
 *    part in the scale, because missing data is not a zero;
 *  - a cell that is not applicable (no land, so a land-based indicator has nothing to measure) is a
 *    different thing from missing data: flat, very dark, never hatched;
 *  - selection uses `feature-state` and is the only line drawn, so changing the indicator keeps it.
 */

import type {
  ExpressionSpecification,
  FilterSpecification,
  Map as MapLibreMap,
} from "maplibre-gl";
import type { LegendSpec, MapLayerDescriptor } from "../data/types";

export const MISSING_COLOR = "#5b6472";
export const NOT_APPLICABLE_COLOR = "#1b2026";
export const HATCH_IMAGE = "moreless-hatch";

/**
 * Diagonal hatch for missing data, built in code (RGBA pixels), so it needs no sprite file and works offline.
 * Grey lines on a transparent ground: the basemap shows through, and the cell never looks like a value.
 */
export function hatchImage(color: string = MISSING_COLOR, size = 8): { width: number; height: number; data: Uint8Array } {
  const hex = color.replace("#", "");
  const [r, g, b] = [0, 2, 4].map((i) => parseInt(hex.slice(i, i + 2), 16));
  const data = new Uint8Array(size * size * 4);
  for (let y = 0; y < size; y += 1) {
    for (let x = 0; x < size; x += 1) {
      const on = (x + y) % size === 0 || (x + y + 1) % size === 0;
      const i = (y * size + x) * 4;
      data[i] = r;
      data[i + 1] = g;
      data[i + 2] = b;
      data[i + 3] = on ? 200 : 0;
    }
  }
  return { width: size, height: size, data };
}

export function ensureHatch(map: MapLibreMap, color?: string): void {
  if (!map.hasImage(HATCH_IMAGE)) map.addImage(HATCH_IMAGE, hatchImage(color), { pixelRatio: 2 });
}

export function sourceId(descriptor: MapLayerDescriptor): string {
  return `grid-${descriptor.city_id}-${descriptor.native_support ?? "cells"}`;
}

export interface GridLayerIds {
  fill: string;
  outline: string;
  missing: string;
  missingDash: string;
  notApplicable: string;
  notApplicableLine: string;
  selected: string;
}

export function layerIds(descriptor: MapLayerDescriptor): GridLayerIds {
  const base = sourceId(descriptor);
  return {
    fill: `${base}-fill`,
    outline: `${base}-outline`,
    missing: `${base}-missing`,
    missingDash: `${base}-missing-dash`,
    notApplicable: `${base}-na`,
    notApplicableLine: `${base}-na-line`,
    selected: `${base}-selected`,
  };
}

/** Interpolation over the manifest stops. Needs at least two increasing stops. */
export function colorExpression(
  valueProperty: string,
  legend: LegendSpec,
): ExpressionSpecification | string {
  const stops = legend.stops.filter(
    (stop, index, all) => index === 0 || stop.value > all[index - 1].value,
  );
  if (stops.length < 2) return stops[0]?.color ?? MISSING_COLOR;

  const interpolation: unknown[] = ["interpolate", ["linear"], ["get", valueProperty]];
  for (const stop of stops) {
    interpolation.push(stop.value, stop.color);
  }
  return interpolation as ExpressionSpecification;
}

export function hasValueFilter(valueProperty: string): FilterSpecification {
  return ["has", valueProperty] as FilterSpecification;
}

/**
 * Cells for which the indicator is not applicable. The grid carries a `na` property, a
 * comma separated list of indicator ids, only on those cells. The value property is the
 * indicator id, so the same string finds the cell in that list.
 */
export function notApplicableFilter(indicatorId: string): FilterSpecification {
  return ["in", indicatorId, ["coalesce", ["get", "na"], ""]] as FilterSpecification;
}

/** Cells with no value that are missing data: neither valued nor not applicable. */
export function missingFilter(valueProperty: string): FilterSpecification {
  return [
    "all",
    ["!", ["has", valueProperty]],
    ["!", notApplicableFilter(valueProperty)],
  ] as FilterSpecification;
}

export interface ApplyOptions {
  descriptor: MapLayerDescriptor;
  /** URL already resolved by the manifest, never built by the front end. */
  url: string;
  selectedAreaId: string;
}

/**
 * Adds or updates source and layers on the existing instance.
 *
 * It does not recreate the map and does not reload the geometry when only the indicator
 * changes: there is one source per city, and what changes are the filters and colour
 * expressions.
 */
export function applyGridLayer(map: MapLibreMap, options: ApplyOptions): void {
  const { descriptor, url, selectedAreaId } = options;
  const valueProperty = descriptor.value_property ?? descriptor.indicator_id;
  const legend = descriptor.legend;
  if (!legend) return;

  const source = sourceId(descriptor);
  const ids = layerIds(descriptor);
  const missingColor = legend.missing_color ?? MISSING_COLOR;
  const naColor = legend.not_applicable_color ?? NOT_APPLICABLE_COLOR;

  if (!map.getSource(source)) {
    map.addSource(source, {
      type: "geojson",
      data: url,
      // Stable ids between tiles and detail: needed by feature-state and by the join.
      promoteId: descriptor.feature_id_property ?? "id",
      attribution: (descriptor.attribution ?? []).join(" · "),
    });
  }

  // Not applicable: flat and very dark. No outline, never hatched, because it is not missing.
  if (!map.getLayer(ids.notApplicable)) {
    map.addLayer({
      id: ids.notApplicable,
      type: "fill",
      source,
      filter: notApplicableFilter(valueProperty),
      paint: { "fill-color": naColor, "fill-opacity": 1, "fill-antialias": false },
    });
  } else {
    map.setFilter(ids.notApplicable, notApplicableFilter(valueProperty));
    map.setPaintProperty(ids.notApplicable, "fill-color", naColor);
  }

  // Missing data: a grey hatch, never a colour of the scale, and no outline.
  ensureHatch(map, missingColor);
  if (!map.getLayer(ids.missing)) {
    map.addLayer({
      id: ids.missing,
      type: "fill",
      source,
      filter: missingFilter(valueProperty),
      paint: { "fill-pattern": HATCH_IMAGE, "fill-antialias": false },
    });
  } else {
    map.setFilter(ids.missing, missingFilter(valueProperty));
  }

  if (!map.getLayer(ids.fill)) {
    map.addLayer({
      id: ids.fill,
      type: "fill",
      source,
      filter: hasValueFilter(valueProperty),
      paint: {
        "fill-color": colorExpression(valueProperty, legend),
        "fill-opacity": 1,
        // No anti-aliased edges: neighbouring cells would show seams and moiré.
        "fill-antialias": false,
      },
    });
  } else {
    map.setFilter(ids.fill, hasValueFilter(valueProperty));
    map.setPaintProperty(ids.fill, "fill-color", colorExpression(valueProperty, legend));
  }

  if (!map.getLayer(ids.selected)) {
    map.addLayer({
      id: ids.selected,
      type: "line",
      source,
      paint: {
        "line-color": "#ffffff",
        "line-width": ["case", ["boolean", ["feature-state", "selected"], false], 2.2, 0],
      },
    });
  }

  // The selected cell comes from the shared state, even from a URL opened in a new tab:
  // it has to be applied again after every change of source.
  map.removeFeatureState({ source });
  if (selectedAreaId && selectedAreaId !== "city") {
    map.setFeatureState({ source, id: selectedAreaId }, { selected: true });
  }
}

export function removeGridLayer(map: MapLibreMap, descriptor: MapLayerDescriptor): void {
  const ids = layerIds(descriptor);
  for (const id of [
    ids.selected,
    ids.outline,
    ids.fill,
    ids.missingDash,
    ids.missing,
    ids.notApplicableLine,
    ids.notApplicable,
  ]) {
    if (map.getLayer(id)) map.removeLayer(id);
  }
  const source = sourceId(descriptor);
  if (map.getSource(source)) map.removeSource(source);
}
