/**
 * Map style resolution.
 *
 * MapLibre ships no production basemap. By default the app draws its own
 * minimal base: pure black background plus Natural Earth coastlines bundled with
 * the app (public domain, no network, no API key). A richer vector basemap can
 * be supplied with `VITE_BASEMAP_STYLE_URL`; its terms of use and attribution
 * then become the deployer's responsibility.
 */

import type { StyleSpecification } from "maplibre-gl";
import { feature } from "topojson-client";
import type { FeatureCollection, MultiPolygon, Polygon } from "geojson";
import landTopology from "world-atlas/land-110m.json";

export const BASEMAP_STYLE_URL: string | null =
  import.meta.env.VITE_BASEMAP_STYLE_URL?.trim() || null;

export const BASEMAP_ATTRIBUTION: string | null =
  import.meta.env.VITE_BASEMAP_ATTRIBUTION?.trim() || null;

/** Land polygons, converted once from the bundled TopoJSON. */
// eslint-disable-next-line @typescript-eslint/no-explicit-any
const land = feature(landTopology as any, (landTopology as any).objects.land) as unknown as
  | FeatureCollection<Polygon | MultiPolygon>
  | never;

/** Built-in base: black, with coastlines. No glyphs: the base draws no text. */
export const BUILTIN_STYLE: StyleSpecification = {
  version: 8,
  name: "Moreless — built-in coastlines",
  sources: {
    land: { type: "geojson", data: land as unknown as GeoJSON.GeoJSON },
  },
  layers: [
    { id: "background", type: "background", paint: { "background-color": "#000000" } },
    {
      id: "land-fill",
      type: "fill",
      source: "land",
      // The 110 m coastline is only meaningful at world scale. At city zoom its long
      // straight segments read as a boundary, so it fades out between zoom 5 and 8.
      paint: {
        "fill-color": "#05080a",
        "fill-opacity": ["interpolate", ["linear"], ["zoom"], 5, 1, 8, 0],
      },
    },
    {
      id: "land-line",
      type: "line",
      source: "land",
      paint: {
        "line-color": "#56636a",
        "line-width": ["interpolate", ["linear"], ["zoom"], 0, 0.6, 8, 1.2],
        "line-opacity": ["interpolate", ["linear"], ["zoom"], 5, 1, 8, 0],
      },
    },
  ],
};

export function resolveStyle(): string | StyleSpecification {
  return BASEMAP_STYLE_URL ?? BUILTIN_STYLE;
}

export function webglAvailable(): boolean {
  if (typeof document === "undefined") return false;
  try {
    const canvas = document.createElement("canvas");
    const context =
      canvas.getContext("webgl2") ??
      canvas.getContext("webgl") ??
      canvas.getContext("experimental-webgl");
    return Boolean(context);
  } catch {
    return false;
  }
}
