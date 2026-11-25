/**
 * Legenda dell'indicatore attivo.
 *
 * Unità, periodo e legenda cambiano insieme all'indicatore. La palette
 * categorica identifica la dimensione e non è una scala basso–alto: i valori
 * quantitativi usano una scala sequenziale o divergente, dichiarata nel
 * descrittore del layer.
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
          <ul className="legend__scale legend__scale--ramp">
            {layer.legend.stops.map((stop) => (
              <li key={stop.value}>
                <span
                  className="legend__swatch"
                  style={{ backgroundColor: stop.color }}
                  aria-hidden="true"
                />
                {stop.label ?? stop.value}
              </li>
            ))}
            <li>
              <span
                className="legend__swatch legend__swatch--missing"
                aria-hidden="true"
              />
              {layer.legend.missing_label ?? "Data not available"}
            </li>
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
          <p className="muted legend__basis">
            Sequential scale
            {layer.legend.basis === "fixed_percent_breaks"
              ? " with fixed percentage breaks"
              : layer.legend.basis
                ? " with quantile breaks over the cells published in this release"
                : ""}
            . {cellCountsSentence(layer)}
            {layer.attribution?.length ? ` Sources: ${layer.attribution.join(", ")}.` : ""}
          </p>
        </>
      ) : (
        <div className="legend__scale">
          <p className="legend__empty">
            <span className="legend__swatch legend__swatch--missing" aria-hidden="true" />
            {record ? missingExplanation(record) : "Data not available"}
          </p>
          <p className="muted">
            No layer published for this indicator. Hatched grey marks missing data,
            which is not a zero.
          </p>
        </div>
      )}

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
    </section>
  );
}
