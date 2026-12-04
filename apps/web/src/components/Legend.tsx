/**
 * Small legend of the active layer: title, unit, year, state (Observed / Proxy), one continuous colour bar,
 * and "Data not available" / "Not applicable" only when the layer has such shapes. Sources and the details of
 * a shape are in the card that opens on click, and the credits behind the "i" of the map.
 */

import { missingExplanation } from "../data/format";
import type { Category, Indicator, IndicatorRecord, MapLayerDescriptor } from "../data/types";
import { gradientCss, stateOf, yearOf } from "../map/mapInfo";

interface Props {
  category: Category;
  indicator: Indicator;
  record: IndicatorRecord | null;
  layer: MapLayerDescriptor | null;
  /** Shapes drawn: "cells" (250 m grid) or "blocks". */
  support?: "cells" | "blocks";
  /** Resolution of the source raster, shown when it is coarser than the blocks themselves. */
  nativeResolutionM?: number;
}

export function Legend({ indicator, record, layer, support = "cells", nativeResolutionM }: Props) {
  const legend = layer?.legend;
  const state = stateOf(indicator, record);
  const stops = legend?.stops ?? [];
  const lo = stops[0];
  const hi = stops[stops.length - 1];
  const mid = stops.length > 2 ? stops[Math.floor((stops.length - 1) / 2)] : null;
  const span = hi && lo ? hi.value - lo.value || 1 : 1;
  return (
    <section className="legend legend--small" aria-labelledby="legend-title">
      <h3 id="legend-title" className="legend__title">
        {indicator.name}
      </h3>
      <p className="legend__meta">
        {[layer?.unit ?? indicator.unit, yearOf(layer?.period ?? record?.period ?? null)].filter(Boolean).join(" · ")}
        <span className={`legend__state legend__state--${state.toLowerCase()}`}>{state}</span>
      </p>

      {legend ? (
        <>
          <div className="legend__ramp" style={{ background: gradientCss(legend) }} role="img"
            aria-label={`Continuous colour scale from ${lo?.label ?? lo?.value} to ${hi?.label ?? hi?.value}`} />
          <div className="legend__ticks" aria-hidden="true">
            {lo ? <span style={{ left: "0%" }}>{lo.label ?? lo.value}</span> : null}
            {mid ? <span style={{ left: `${((mid.value - lo.value) / span) * 100}%` }}>{mid.label ?? mid.value}</span> : null}
            {hi ? <span style={{ left: "100%" }}>{hi.label ?? hi.value}</span> : null}
          </div>
          <ul className="legend__flags">
            {(layer?.gap_cells ?? 0) > 0 || support === "blocks" ? (
              <li>
                <span className="legend__swatch legend__swatch--hatch" aria-hidden="true" />
                {legend.missing_label ?? "Data not available"}
              </li>
            ) : null}
            {(layer?.not_applicable_cells ?? 0) > 0 && support === "cells" ? (
              <li>
                <span className="legend__swatch" style={{ backgroundColor: legend.not_applicable_color }} aria-hidden="true" />
                {legend.not_applicable_label ?? "Not applicable (no land)"}
              </li>
            ) : null}
          </ul>
          <p className="legend__support">
            {support === "blocks"
              ? `Drawn by block${nativeResolutionM && nativeResolutionM > 10 ? ` · ${nativeResolutionM} m source` : ""} · statistics on the 250 m grid`
              : "250 m grid"}
          </p>
        </>
      ) : (
        <p className="legend__empty">
          <span className="legend__swatch legend__swatch--hatch" aria-hidden="true" />
          {record ? missingExplanation(record) : "Data not available"}
        </p>
      )}
    </section>
  );
}
