/**
 * Grid layer for the active indicator.
 *
 * Visual rules taken from the specification:
 *
 *  - values use a sequential scale built from the manifest stops, not the categorical
 *    palette of the dimensions, which identifies and does not order;
 *  - a cell with no value has no property for the indicator. It is drawn in grey with a
 *    dashed outline and takes no part in the scale, because missing data is not a zero;
 *  - a cell that is not applicable (it has no land, so a land-based indicator has nothing
 *    to measure) is a different thing from missing data. It is drawn flat and dark, with a
 *    plain outline, never hatched;
 *  - selection uses `feature-state`, not a recolouring of the source, so changing the
 *    indicator does not lose the selected cell.
 */

import type {
  ExpressionSpecification,
  FilterSpecification,
  Map as MapLibreMap,
} from "maplibre-gl";
import type { LegendSpec, MapLayerDescriptor } from "../data/types";

export const MISSING_COLOR = "#5b6472";
export const NOT_APPLICABLE_COLOR = "#262d34";
export const NOT_APPLICABLE_OUTLINE = "#3b444d";

/**
 * Outlines are drawn only when a cell is big enough on screen to have one. At low zoom
 * thousands of 250 m cells are a few pixels wide, and their outlines and anti-aliased
 * edges interfere (moiré). The ramp is the same fade for every outline.
 */

function fadedOpacity(max: number): ExpressionSpecification {
  return [
    "interpolate", ["linear"], ["zoom"], 11, 0, 13.5, max,
  ] as unknown as ExpressionSpecification;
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

  // Not applicable: flat and dark with a plain outline. Not hatched, because it is not missing.
  if (!map.getLayer(ids.notApplicable)) {
    map.addLayer({
      id: ids.notApplicable,
      type: "fill",
      source,
      filter: notApplicableFilter(valueProperty),
      paint: { "fill-color": naColor, "fill-opacity": 0.95, "fill-antialias": false },
    });
    map.addLayer({
      id: ids.notApplicableLine,
      type: "line",
      source,
      filter: notApplicableFilter(valueProperty),
      paint: {
        "line-color": NOT_APPLICABLE_OUTLINE,
        "line-width": 0.5,
        "line-opacity": fadedOpacity(1),
      },
    });
  } else {
    map.setFilter(ids.notApplicable, notApplicableFilter(valueProperty));
    map.setFilter(ids.notApplicableLine, notApplicableFilter(valueProperty));
    map.setPaintProperty(ids.notApplicable, "fill-color", naColor);
  }

  // Missing data: grey and hatched-looking dashed outline, never a colour of the scale.
  if (!map.getLayer(ids.missing)) {
    map.addLayer({
      id: ids.missing,
      type: "fill",
      source,
      filter: missingFilter(valueProperty),
      paint: { "fill-color": missingColor, "fill-opacity": 0.22, "fill-antialias": false },
    });
    map.addLayer({
      id: ids.missingDash,
      type: "line",
      source,
      filter: missingFilter(valueProperty),
      paint: {
        "line-color": missingColor,
        "line-width": 0.6,
        "line-dasharray": [2, 2],
        "line-opacity": fadedOpacity(0.8),
      },
    });
  } else {
    map.setFilter(ids.missing, missingFilter(valueProperty));
    map.setFilter(ids.missingDash, missingFilter(valueProperty));
    map.setPaintProperty(ids.missing, "fill-color", missingColor);
  }

  if (!map.getLayer(ids.fill)) {
    map.addLayer({
      id: ids.fill,
      type: "fill",
      source,
      filter: hasValueFilter(valueProperty),
      paint: {
        "fill-color": colorExpression(valueProperty, legend),
        "fill-opacity": 0.92,
        // No anti-aliased edges: neighbouring cells would show seams and moiré.
        "fill-antialias": false,
      },
    });
  } else {
    map.setFilter(ids.fill, hasValueFilter(valueProperty));
    map.setPaintProperty(ids.fill, "fill-color", colorExpression(valueProperty, legend));
  }

  // A thin outline on valued cells, so a cell at 0% reads as a cell and not as background.
  // It fades in with zoom for the same reason as the other outlines.
  if (!map.getLayer(ids.outline)) {
    map.addLayer({
      id: ids.outline,
      type: "line",
      source,
      filter: hasValueFilter(valueProperty),
      paint: {
        "line-color": "#ffffff",
        "line-width": 0.4,
        "line-opacity": fadedOpacity(0.16),
      },
    });
  } else {
    map.setFilter(ids.outline, hasValueFilter(valueProperty));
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
