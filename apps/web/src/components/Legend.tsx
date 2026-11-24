/**
 * Legenda dell'indicatore attivo.
 *
 * Unità, periodo e legenda cambiano insieme all'indicatore. La palette
 * categorica identifica la dimensione e non è una scala basso–alto: i valori
 * quantitativi usano una scala sequenziale o divergente, dichiarata nel
 * descrittore del layer.
 */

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
        {indicator.unit ? ` · unità: ${indicator.unit}` : ""}
        {indicator.support ? ` · supporto: ${indicator.support}` : ""}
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
              {layer.legend.missing_label ?? "Dato non disponibile"}
            </li>
          </ul>
          <p className="muted legend__basis">
            Scala sequenziale
            {layer.legend.basis === "fixed_percent_breaks"
              ? " con break fissi di percentuale"
              : layer.legend.basis
                ? " con break sui quantili delle celle pubblicate in questa release"
                : ""}
            . {layer.published_cells} celle con valore, {layer.gap_cells} senza.
            {layer.attribution?.length ? ` Fonti: ${layer.attribution.join(", ")}.` : ""}
          </p>
        </>
      ) : (
        <div className="legend__scale">
          <p className="legend__empty">
            <span className="legend__swatch legend__swatch--missing" aria-hidden="true" />
            {record ? missingExplanation(record) : "Dato non disponibile"}
          </p>
          <p className="muted">
            Nessun layer pubblicato per questo indicatore: il grigio tratteggiato
            indica un dato assente, che non è uno zero.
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
