/**
 * Map style resolution.
 *
 * MapLibre ships no production basemap. By default the app draws its own
 * minimal base: pure black background plus Natural Earth coastlines bundled with
 * the app (public domain, no network, no API key). A richer vector basemap can
 * be supplied with `VITE_BASEMAP_STYLE_URL`; its terms of use and attribution
 * then become the deployer's responsibility.
 */

import type { LayerSpecification, StyleSpecification } from "maplibre-gl";
import { layers as protomapsLayers, namedFlavor } from "@protomaps/basemaps";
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

/** OSM attribution is required by the ODbL and always shown on the city map. */
export const CITY_BASEMAP_ATTRIBUTION =
  '<a href="https://protomaps.com" target="_blank" rel="noreferrer noopener">Protomaps</a> © <a href="https://openstreetmap.org/copyright" target="_blank" rel="noreferrer noopener">OpenStreetMap</a>';

/** One PMTiles file per city, served from the app's own static folder: it works offline. */
export function cityBasemapUrl(cityId: string): string {
  const root = new URL(import.meta.env.BASE_URL, window.location.origin);
  return `pmtiles://${new URL(`basemap/${cityId}.pmtiles`, root).href}`;
}

/**
 * Dark vector basemap for a city: roads, water, buildings and land use from the Protomaps
 * "black" flavour (the flavour made for data visualisation).
 *
 * Text and icons are left out on purpose. Labels need glyph and sprite files from a remote
 * server, which would break the offline demo, and the data layers carry the information.
 */
export function cityStyle(cityId: string): StyleSpecification {
  const base = protomapsLayers("protomaps", namedFlavor("black")).filter(
    (layer: LayerSpecification) => layer.type !== "symbol",
  );
  return {
    version: 8,
    name: `Moreless - ${cityId} basemap`,
    sources: {
      protomaps: {
        type: "vector",
        url: cityBasemapUrl(cityId),
        attribution: CITY_BASEMAP_ATTRIBUTION,
      },
    },
    layers: base,
  };
}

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
