/**
 * Small pure helpers shared by the compact legend and the click card: the continuous colour bar, the state
 * of a value (Observed / Proxy / Missing), the short source names, the formatting of a value read from a shape.
 */

import type { Indicator, IndicatorRecord, LegendSpec, Release } from "../data/types";

/**
 * CSS gradient of the legend. MapLibre interpolates linearly in the value between the manifest stops, so each
 * colour is placed at its value's position on the bar: what the bar shows is what the map draws.
 */
export function gradientCss(legend: LegendSpec): string {
  const stops = legend.stops.filter((s, i, all) => i === 0 || s.value > all[i - 1].value);
  if (stops.length === 0) return "transparent";
  if (stops.length === 1) return stops[0].color;
  const lo = stops[0].value;
  const span = stops[stops.length - 1].value - lo || 1;
  const parts = stops.map((s) => `${s.color} ${(((s.value - lo) / span) * 100).toFixed(1)}%`);
  return `linear-gradient(to right, ${parts.join(", ")})`;
}

export type StateLabel = "Observed" | "Proxy" | "Missing";

/** State of the published value: the city record's evidence when there is one, else the indicator default. */
export function stateOf(indicator: Indicator, record: IndicatorRecord | null): StateLabel {
  const evidence = record?.evidence_type;
  if (evidence === "observed") return "Observed";
  if (evidence === "proxy") return "Proxy";
  if (evidence === "missing") return "Missing";
  return indicator.evidence_default === "O" ? "Observed" : indicator.evidence_default === "M" ? "Missing" : "Proxy";
}

/** Producer names of the indicator's sources, as registered (never typed in the front end). */
export function sourceNames(release: Release, indicator: Indicator, record: IndicatorRecord | null): string[] {
  const ids = record?.source_ids?.length ? record.source_ids : indicator.sources;
  return ids.map((id) => release.sources.sources.find((s) => s.source_id === id)?.producer ?? id);
}

/** Source line of a layer: the registered producers of the indicator, or, for a support layer (no indicator
 *  sources), the producers behind the layer's own credit lines. */
export function layerSourceText(release: Release, indicator: Indicator, record: IndicatorRecord | null, credits: string[] | undefined): string {
  const names = sourceNames(release, indicator, record);
  if (names.length > 0) return names.join("; ");
  return (credits ?? []).map((c) => c.split(/[,(;]/)[0].trim()).filter(Boolean).slice(0, 3).join("; ") || "not recorded";
}

/** A value read from a shape: up to three significant decimals, with the unit. */
export function formatShapeValue(value: number, unit: string | null | undefined): string {
  const abs = Math.abs(value);
  const digits = abs >= 100 ? 0 : abs >= 10 ? 1 : 2;
  const text = new Intl.NumberFormat("en-US", { maximumFractionDigits: digits }).format(value);
  if (!unit) return text;
  return unit === "%" ? `${text}%` : `${text} ${unit}`;
}

/** First four characters that look like a year in a period string ("2021", "2023-2025" -> "2023-2025"). */
export function yearOf(period: string | null | undefined): string {
  if (!period) return "not defined";
  return period.length > 24 ? period.slice(0, 24) + "…" : period;
}
