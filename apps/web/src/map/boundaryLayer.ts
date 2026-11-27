/**
 * City boundary on the map.
 *
 * The line carries the same evidence language as the DNA ticks: a solid line is an
 * Observed boundary (published by the official producer), a dashed line is a Proxy
 * boundary (a community or secondary compilation). A reader can therefore tell how
 * far to trust the perimeter without opening a panel.
 *
 * No bounding box is ever drawn in place of a missing boundary: a bounding box is
 * not the city. A city with no acquired perimeter gets an explicit notice instead.
 */

import type { Map as MapLibreMap } from "maplibre-gl";
import type { City, EvidenceType } from "../data/types";

export const BOUNDARY_COLOR = "#f2f4f3";

export interface BoundaryIds {
  source: string;
  glow: string;
  casing: string;
  line: string;
}

export function boundaryIds(cityId: string): BoundaryIds {
  return {
    source: `boundary-${cityId}`,
    glow: `boundary-${cityId}-glow`,
    casing: `boundary-${cityId}-casing`,
    line: `boundary-${cityId}-line`,
  };
}

export type BoundaryState =
  | {
      drawn: true;
      url: string;
      evidence: EvidenceType;
      attribution: string[];
      simplificationM: number | null;
    }
  | { drawn: false; reason: string };

/** What can honestly be said about a city's boundary. Pure, so it is testable. */
export function boundaryState(city: City): BoundaryState {
  const perimeter = city.perimeter;
  if (perimeter.boundary_url) {
    return {
      drawn: true,
      url: perimeter.boundary_url,
      evidence: perimeter.evidence_type ?? "proxy",
      attribution: perimeter.boundary_attribution ?? [],
      simplificationM: perimeter.boundary_display_simplification_m ?? null,
    };
  }
  return { drawn: false, reason: perimeter.missing_reason ?? "not_sourced" };
}

/** Dash pattern for the line: undefined means solid. Only Observed is solid. */
export function boundaryDash(evidence: EvidenceType): number[] | undefined {
  return evidence === "observed" ? undefined : [2, 1.5];
}

export function boundaryCaption(state: BoundaryState): string {
  if (!state.drawn) {
    return `Boundary not drawn: the perimeter is not acquired (${state.reason}). A bounding box is not the city, so none is shown.`;
  }
  const kind = state.evidence === "observed" ? "Observed" : "Proxy";
  const simplified =
    state.simplificationM !== null
      ? ` Drawn simplified to ${state.simplificationM} m; statistics use the full-resolution geometry.`
      : "";
  return `Boundary: ${kind}${state.evidence === "observed" ? ", official producer" : ", secondary compilation"}.${simplified}`;
}

/** Adds the boundary source and layers. Safe to call again for the same city. */
export function addBoundary(map: MapLibreMap, city: City): void {
  const state = boundaryState(city);
  if (!state.drawn) return;
  const ids = boundaryIds(city.id);

  if (!map.getSource(ids.source)) {
    map.addSource(ids.source, {
      type: "geojson",
      data: state.url,
      attribution: state.attribution.join(" · "),
    });
  }
  if (!map.getLayer(ids.glow)) {
    // A soft halo makes the perimeter the first thing the eye finds on a busy basemap.
    map.addLayer({
      id: ids.glow,
      type: "line",
      source: ids.source,
      layout: { "line-join": "round", "line-cap": "round" },
      paint: { "line-color": BOUNDARY_COLOR, "line-width": 10, "line-blur": 8, "line-opacity": 0.28 },
    });
  }
  if (!map.getLayer(ids.casing)) {
    // A dark casing keeps the line legible over both bright cells and black.
    map.addLayer({
      id: ids.casing,
      type: "line",
      source: ids.source,
      layout: { "line-join": "round", "line-cap": "round" },
      paint: { "line-color": "#000000", "line-width": 4, "line-opacity": 0.7 },
    });
  }
  if (!map.getLayer(ids.line)) {
    const dash = boundaryDash(state.evidence);
    map.addLayer({
      id: ids.line,
      type: "line",
      source: ids.source,
      layout: { "line-join": "round", "line-cap": dash ? "butt" : "round" },
      paint: {
        "line-color": BOUNDARY_COLOR,
        "line-width": 2,
        ...(dash ? { "line-dasharray": dash } : {}),
      },
    });
  }
}

/** Puts the boundary above whatever was drawn after it, such as the cell grid. */
export function raiseBoundary(map: MapLibreMap, cityId: string): void {
  const ids = boundaryIds(cityId);
  for (const id of [ids.glow, ids.casing, ids.line]) {
    if (map.getLayer(id)) map.moveLayer(id);
  }
}

export function removeBoundary(map: MapLibreMap, cityId: string): void {
  if (!map.getStyle()) return;
  const ids = boundaryIds(cityId);
  for (const id of [ids.line, ids.casing, ids.glow]) {
    if (map.getLayer(id)) map.removeLayer(id);
  }
  if (map.getSource(ids.source)) map.removeSource(ids.source);
}
