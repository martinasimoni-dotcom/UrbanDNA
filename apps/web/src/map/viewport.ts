/**
 * Where the camera goes when a city opens.
 *
 * The cells with a value come first. A perimeter can include open sea (Singapore,
 * Jakarta), and framing that would leave the city small on an empty field. The
 * perimeter box is the fallback, and with neither the map stays on the label point.
 */

import type { City } from "../data/types";

export type Box = [number, number, number, number];

export function cityViewport(city: City): Box | null {
  return city.focus_bbox_wgs84 ?? city.bbox_wgs84 ?? null;
}
