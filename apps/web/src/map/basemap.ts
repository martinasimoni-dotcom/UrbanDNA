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
export function cityContextUrl(cityId: string): string {
  const root = new URL(import.meta.env.BASE_URL, window.location.origin);
  return `pmtiles://${new URL(`basemap/${cityId}-context.pmtiles`, root).href}`;
}

export function cityBasemapUrl(cityId: string): string {
  const root = new URL(import.meta.env.BASE_URL, window.location.origin);
  return `pmtiles://${new URL(`basemap/${cityId}.pmtiles`, root).href}`;
}

/**
 * The basemap flavour: the Protomaps "black" flavour with lifted tones. In the stock flavour the
 * roads and buildings sit a few grey levels above the background and disappear. Here land stays
 * near-black with a cold tint, water is a clear deep navy, roads and buildings are mid greys, and
 * every tone stays well below the data colours, which remain the most vivid thing on the map.
 */
const EARTH = "#0b0e12";
const WATER = "#08131d";
const ROAD_MINOR = "#4a5058";
const ROAD_MAJOR = "#69707a";
const ROAD_HIGHWAY = "#838b96";
const CASING = "#0b0e12";

export const BASEMAP_TONES = { earth: EARTH, water: WATER, road: ROAD_MAJOR } as const;

const flavour = {
  ...namedFlavor("black"),
  background: EARTH,
  earth: EARTH,
  water: WATER,
  park_a: "#0d1411",
  park_b: "#0d1411",
  wood_a: "#0d1411",
  wood_b: "#0d1411",
  scrub_a: "#0d1411",
  scrub_b: "#0d1411",
  industrial: "#0e1216",
  hospital: "#12171c",
  school: "#12171c",
  pedestrian: "#12161b",
  sand: "#10141a",
  beach: "#10141a",
  buildings: "#2b3138",
  railway: "#3a4048",
  other: ROAD_MINOR,
  minor_service: "#3a4048",
  minor_a: ROAD_MINOR,
  minor_b: "#3a4048",
  link: ROAD_MINOR,
  major: ROAD_MAJOR,
  highway: ROAD_HIGHWAY,
  minor_service_casing: CASING,
  minor_casing: CASING,
  link_casing: CASING,
  major_casing_early: CASING,
  major_casing_late: CASING,
  highway_casing_early: CASING,
  highway_casing_late: CASING,
  bridges_other: ROAD_MINOR,
  bridges_minor: ROAD_MINOR,
  bridges_link: ROAD_MINOR,
  bridges_major: ROAD_MAJOR,
  bridges_highway: ROAD_HIGHWAY,
  tunnel_other: "#2b3138",
  tunnel_minor: "#2b3138",
  tunnel_link: "#2b3138",
  tunnel_major: "#2b3138",
  tunnel_highway: "#2b3138",
  boundaries: "#3d444c",
};

/** The basemap layers for a given source name, without text and icons. */
export function basemapLayers(sourceName: string): LayerSpecification[] {
  return protomapsLayers(sourceName, flavour).filter(
    (layer: LayerSpecification) => layer.type !== "symbol",
  );
}

/** URL of the PMTiles file of one city, for the world view to lay over its own coarse basemap. */
export { cityBasemapUrl as cityBasemapSourceUrl };

function protomapsStyle(name: string, url: string): StyleSpecification {
  const base = basemapLayers("protomaps");
  return {
    version: 8,
    name,
    sources: { protomaps: { type: "vector", url, attribution: CITY_BASEMAP_ATTRIBUTION } },
    layers: base,
  };
}

/**
 * The quiet base under the data: near-black land, dark water (sea, rivers, canals), nothing else.
 * No roads, buildings, land use or boundaries: on the city map the blocks and buildings draw the street
 * pattern themselves, and the perimeter is its own layer. Names of water and neighbourhoods are drawn by
 * `labels.ts` from the same tiles.
 */
export const QUIET_LAYER_IDS = ["background", "earth", "water", "water_stream", "water_river"] as const;
const QUIET_EARTH = "#050607";
const QUIET_WATER = "#0b1a26";

export function quietLayers(sourceName: string): LayerSpecification[] {
  const quiet = { ...flavour, background: QUIET_EARTH, earth: QUIET_EARTH, water: QUIET_WATER };
  return protomapsLayers(sourceName, quiet).filter((layer: LayerSpecification) =>
    (QUIET_LAYER_IDS as readonly string[]).includes(layer.id),
  );
}

export function cityStyle(cityId: string): StyleSpecification {
  // Two files of the same basemap: a wide square at zoom 0-12 under the detailed city file (zoom 0-15), so the
  // window never shows a bare edge where the detailed file ends. Same colours: no seam.
  const context = quietLayers("context").map((layer) => ({ ...layer, id: `ctx-${layer.id}` }) as LayerSpecification);
  const detail = quietLayers("protomaps").filter((layer: LayerSpecification) => layer.type !== "background");
  return {
    version: 8,
    name: `Moreless - ${cityId} basemap`,
    sources: {
      context: { type: "vector", url: cityContextUrl(cityId), attribution: CITY_BASEMAP_ATTRIBUTION },
      protomaps: { type: "vector", url: cityBasemapUrl(cityId) },
    },
    layers: [...context, ...detail],
  };
}

/** The world at zoom 0 to 6 (about 45 MB), for the world view. No city names: the pins carry them. */
export function worldStyle(): StyleSpecification {
  const root = new URL(import.meta.env.BASE_URL, window.location.origin);
  return protomapsStyle("Moreless - world basemap", `pmtiles://${new URL("basemap/world.pmtiles", root).href}`);
}

export function resolveStyle(): string | StyleSpecification {
  return BASEMAP_STYLE_URL ?? worldStyle();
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
