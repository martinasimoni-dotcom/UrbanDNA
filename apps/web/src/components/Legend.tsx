/**
 * Legend of the active indicator.
 *
 * Unit, period and legend change with the indicator. The categorical palette identifies
 * the dimension and is not a low-to-high scale: quantitative values use a sequential
 * scale declared in the layer descriptor. Periods and the calculation date are folded
 * away, and "Data not available" appears only when the layer has gap cells.
 */

import { cellCountsSentence } from "../data/cells";
import { formatPeriods, missingExplanation } from "../data/format";
import type { Category, Indicator, IndicatorRecord, MapLayerDescriptor } from "../data/types";

interface Props {
  category: Category;
  indicator: Indicator;
  record: IndicatorRecord | null;
  layer: MapLayerDescriptor | null;
}

export function Legend({ category, indicator, record, layer }: Props) {
  return (
    <section className="legend" aria-labelledby="legend-title">
      <h3 id="legend-title" className="legend__title">
        <span
          className="legend__chip"
          style={{ backgroundColor: category.color }}
          aria-hidden="true"
        />
        {indicator.id} · {indicator.name}
      </h3>
      <p className="legend__meta">
        {category.id} {category.name}
        {indicator.unit ? ` · unit: ${indicator.unit}` : ""}
        {indicator.support ? ` · support: ${indicator.support}` : ""}
      </p>

      {layer?.legend ? (
        <>
          <ol className="legend__bar" aria-label="Colour scale, low to high">
            {layer.legend.stops.map((stop) => (
              <li key={stop.value} style={{ backgroundColor: stop.color }}>
                <span className="legend__tick">{stop.label ?? stop.value}</span>
              </li>
            ))}
          </ol>
          <ul className="legend__flags">
            {(layer.gap_cells ?? 0) > 0 ? (
              <li>
                <span className="legend__swatch legend__swatch--missing" aria-hidden="true" />
                {layer.legend.missing_label ?? "Data not available"}
              </li>
            ) : null}
            {(layer.not_applicable_cells ?? 0) > 0 ? (
              <li>
                <span
                  className="legend__swatch legend__swatch--na"
                  style={{ backgroundColor: layer.legend.not_applicable_color }}
                  aria-hidden="true"
                />
                {layer.legend.not_applicable_label ?? "Not applicable (no land)"}
              </li>
            ) : null}
          </ul>
          <p className="muted legend__basis">{cellCountsSentence(layer)}</p>
          <details className="legend__more">
            <summary>Scale, periods and sources</summary>
            <p className="muted">
              Sequential scale
              {layer.legend.basis === "fixed_percent_breaks"
                ? " with fixed percentage breaks"
                : layer.legend.basis
                  ? " with quantile breaks over the cells published in this release"
                  : ""}
              .{layer.attribution?.length ? ` Sources: ${layer.attribution.join(", ")}.` : ""}
            </p>
            {record ? (
              <dl className="legend__periods">
                {formatPeriods(record).map(([label, value]) => (
                  <div key={label}>
                    <dt>{label}</dt>
                    <dd>{value}</dd>
                  </div>
                ))}
              </dl>
            ) : null}
          </details>
        </>
      ) : (
        <>
          <div className="legend__scale">
            <p className="legend__empty">
              <span className="legend__swatch legend__swatch--missing" aria-hidden="true" />
              {record ? missingExplanation(record) : "Data not available"}
            </p>
            <p className="muted">
              No layer published for this indicator. Hatched grey marks missing data, which is
              not a zero.
            </p>
          </div>
          {record ? (
            <details className="legend__more">
              <summary>Periods</summary>
              <dl className="legend__periods">
                {formatPeriods(record).map(([label, value]) => (
                  <div key={label}>
                    <dt>{label}</dt>
                    <dd>{value}</dd>
                  </div>
                ))}
              </dl>
            </details>
          ) : null}
        </>
      )}
    </section>
  );
}
