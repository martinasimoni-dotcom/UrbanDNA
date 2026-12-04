/**
 * Water and neighbourhood names over the city map, drawn as HTML in the app's own font.
 *
 * MapLibre text needs glyph files from a server, which the app does not ship (it must work offline). The
 * names come from the city's own basemap tiles (Protomaps, OpenStreetMap data): `places` points of kind
 * macrohood / neighbourhood, `pois` points of kind water, and named river and canal lines. Nothing is typed
 * by hand. A simple collision test keeps the labels from overlapping; each name appears once.
 */

import type { Map as MapLibreMap } from "maplibre-gl";

type GeoJSONFeature = GeoJSON.Feature;

export interface LabelCandidate {
  name: string;
  kind: "water" | "district" | "neighbourhood";
  lngLat: [number, number];
  priority: number;
}

const MAX_LABELS = 36;

function midpoint(feature: GeoJSONFeature): [number, number] | null {
  const g = feature.geometry;
  if (g.type === "Point") return g.coordinates as [number, number];
  const lines = g.type === "LineString" ? [g.coordinates] : g.type === "MultiLineString" ? g.coordinates : [];
  let best: number[][] | null = null;
  for (const line of lines) if (!best || line.length > best.length) best = line;
  if (!best || best.length === 0) return null;
  return best[Math.floor(best.length / 2)] as [number, number];
}

/** Candidates from the loaded tiles of `source`, filtered by the zoom each feature declares. */
export function collectCandidates(map: MapLibreMap, source: string): LabelCandidate[] {
  const zoom = map.getZoom();
  const out: LabelCandidate[] = [];
  const read = (sourceLayer: string) => {
    try {
      return map.querySourceFeatures(source, { sourceLayer });
    } catch {
      return [];
    }
  };
  for (const f of read("places")) {
    const p = f.properties ?? {};
    const kind = p.kind === "macrohood" ? "district" : p.kind === "neighbourhood" ? "neighbourhood" : null;
    if (!kind || !p.name || (typeof p.min_zoom === "number" && p.min_zoom > zoom + 0.5)) continue;
    const at = midpoint(f);
    if (at) out.push({ name: String(p.name), kind, lngLat: at, priority: (kind === "district" ? 20 : 10) + Number(p.population_rank ?? 0) });
  }
  for (const f of read("pois")) {
    const p = f.properties ?? {};
    if (p.kind !== "water" || !p.name || (typeof p.min_zoom === "number" && p.min_zoom > zoom + 0.5)) continue;
    const at = midpoint(f);
    if (at) out.push({ name: String(p.name), kind: "water", lngLat: at, priority: 30 });
  }
  for (const f of read("water")) {
    const p = f.properties ?? {};
    if ((p.kind !== "river" && p.kind !== "canal") || !p.name) continue;
    if (typeof p.min_zoom === "number" && p.min_zoom > zoom + 0.5) continue;
    const at = midpoint(f);
    if (at) out.push({ name: String(p.name), kind: "water", lngLat: at, priority: p.kind === "river" ? 40 : 15 });
  }
  return out;
}

interface Box { x0: number; y0: number; x1: number; y1: number }

/** Keep the highest-priority names that fit on screen without overlapping; one label per name. */
export function placeLabels(
  candidates: LabelCandidate[],
  project: (lngLat: [number, number]) => { x: number; y: number },
  width: number,
  height: number,
  charWidth = 6.6,
  lineHeight = 14,
): Array<LabelCandidate & { x: number; y: number }> {
  const seen = new Set<string>();
  const boxes: Box[] = [];
  const placed: Array<LabelCandidate & { x: number; y: number }> = [];
  for (const c of [...candidates].sort((a, b) => b.priority - a.priority)) {
    if (placed.length >= MAX_LABELS || seen.has(c.name)) continue;
    const { x, y } = project(c.lngLat);
    const w = c.name.length * charWidth + 8;
    const box = { x0: x - w / 2, y0: y - lineHeight / 2 - 2, x1: x + w / 2, y1: y + lineHeight / 2 + 2 };
    if (box.x0 < 4 || box.y0 < 4 || box.x1 > width - 4 || box.y1 > height - 4) continue;
    if (boxes.some((b) => !(box.x1 < b.x0 || box.x0 > b.x1 || box.y1 < b.y0 || box.y0 > b.y1))) continue;
    seen.add(c.name);
    boxes.push(box);
    placed.push({ ...c, x, y });
  }
  return placed;
}

/** Attach the overlay to a map; returns a function that removes it. */
export function attachLabels(map: MapLibreMap, source: string): () => void {
  const layer = document.createElement("div");
  layer.className = "map-labels";
  layer.setAttribute("aria-hidden", "true");
  map.getContainer().appendChild(layer);
  let current: Array<{ el: HTMLSpanElement; lngLat: [number, number] }> = [];

  const redraw = () => {
    const canvas = map.getCanvas();
    const placed = placeLabels(collectCandidates(map, source), (ll) => map.project(ll), canvas.clientWidth, canvas.clientHeight);
    layer.replaceChildren();
    current = placed.map((label) => {
      const el = document.createElement("span");
      el.className = `map-label map-label--${label.kind}`;
      el.textContent = label.name;
      el.style.transform = `translate(${label.x}px, ${label.y}px) translate(-50%, -50%)`;
      layer.appendChild(el);
      return { el, lngLat: label.lngLat };
    });
  };
  const follow = () => {
    for (const { el, lngLat } of current) {
      const { x, y } = map.project(lngLat);
      el.style.transform = `translate(${x}px, ${y}px) translate(-50%, -50%)`;
    }
  };
  let timer: number | undefined;
  const later = () => {
    window.clearTimeout(timer);
    timer = window.setTimeout(redraw, 120);
  };
  map.on("move", follow);
  map.on("moveend", redraw);
  map.on("idle", later);
  return () => {
    window.clearTimeout(timer);
    map.off("move", follow);
    map.off("moveend", redraw);
    map.off("idle", later);
    layer.remove();
  };
}
