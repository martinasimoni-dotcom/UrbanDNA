/**
 * The card that opens on a click on a shape (a 250 m cell or a block): value, unit, year, source, state.
 * Built with text nodes only (no HTML strings), in a MapLibre popup without a tip.
 */

import maplibregl, { type Map as MapLibreMap } from "maplibre-gl";

export interface ShapeCardContent {
  title: string;
  value: string;
  missing: boolean;
  rows: Array<[string, string]>;
}

export function shapeCardElement(content: ShapeCardContent): HTMLElement {
  const root = document.createElement("div");
  root.className = "shape-card";
  const title = document.createElement("p");
  title.className = "shape-card__title";
  title.textContent = content.title;
  const value = document.createElement("p");
  value.className = content.missing ? "shape-card__value shape-card__value--missing" : "shape-card__value";
  value.textContent = content.value;
  const list = document.createElement("dl");
  list.className = "shape-card__rows";
  for (const [label, text] of content.rows) {
    const row = document.createElement("div");
    const dt = document.createElement("dt");
    dt.textContent = label;
    const dd = document.createElement("dd");
    dd.textContent = text;
    row.append(dt, dd);
    list.appendChild(row);
  }
  root.append(title, value, list);
  return root;
}

let popup: maplibregl.Popup | null = null;

export function showShapeCard(map: MapLibreMap, lngLat: maplibregl.LngLatLike, content: ShapeCardContent): void {
  popup?.remove();
  popup = new maplibregl.Popup({ closeButton: true, closeOnClick: false, maxWidth: "260px", className: "shape-popup", offset: 10 })
    .setLngLat(lngLat)
    .setDOMContent(shapeCardElement(content))
    .addTo(map);
}

export function closeShapeCard(): void {
  popup?.remove();
  popup = null;
}
