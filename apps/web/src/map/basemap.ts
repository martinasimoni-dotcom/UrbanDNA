/**
 * Risoluzione dello style della mappa.
 *
 * MapLibre non fornisce una basemap globale di produzione: lo style arriva da
 * `VITE_BASEMAP_STYLE_URL`, di cui vanno accettate le condizioni d'uso e
 * conservata l'attribuzione. Senza quella variabile la mappa usa uno stile
 * vuoto, dichiarato nell'interfaccia: una mappa senza basemap è un limite
 * visibile, non un errore da nascondere.
 */

import type { StyleSpecification } from "maplibre-gl";

export const BASEMAP_STYLE_URL: string | null =
  import.meta.env.VITE_BASEMAP_STYLE_URL?.trim() || null;

export const BASEMAP_ATTRIBUTION: string | null =
  import.meta.env.VITE_BASEMAP_ATTRIBUTION?.trim() || null;

/** Stile vuoto: fondo scuro coerente con l'interfaccia, nessuna tile remota. */
export const BLANK_STYLE: StyleSpecification = {
  version: 8,
  name: "Moreless — nessuna basemap configurata",
  sources: {},
  layers: [
    {
      id: "background",
      type: "background",
      paint: { "background-color": "#0b0d11" },
    },
  ],
  glyphs: undefined,
};

export function resolveStyle(): string | StyleSpecification {
  return BASEMAP_STYLE_URL ?? BLANK_STYLE;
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
