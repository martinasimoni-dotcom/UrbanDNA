/**
 * Confronto fra città su un indicatore.
 *
 * Il confronto viene RIFIUTATO quando periodi o versioni di metodo sono
 * incompatibili: è un test di accettazione, non un avviso cosmetico. Non esiste
 * nessuna classifica delle undici città prima dell'armonizzazione, e questo
 * pannello non la produce.
 */

import { findIndicator, findRecord, useStore } from "../data/store";
import { formatValue, missingExplanation } from "../data/format";
import type { IndicatorRecord, Release } from "../data/types";

interface CompatibilityVerdict {
  comparable: boolean;
  reasons: string[];
}

export function compatibility(records: IndicatorRecord[]): CompatibilityVerdict {
  const reasons: string[] = [];
  const withValue = records.filter((record) => record.value !== null);

  const methods = new Set(records.map((record) => record.method_version));
  if (methods.size > 1) {
    reasons.push(`versioni di metodo diverse: ${[...methods].join(", ")}`);
  }

  const periods = new Set(withValue.map((record) => record.period ?? "non definito"));
  if (periods.size > 1) {
    reasons.push(`periodi del fenomeno diversi: ${[...periods].join(", ")}`);
  }

  const units = new Set(withValue.map((record) => record.unit ?? "senza unità"));
  if (units.size > 1) {
    reasons.push(`unità diverse: ${[...units].join(", ")}`);
  }

  const supports = new Set(withValue.map((record) => record.native_support ?? "non dichiarato"));
  if (supports.size > 1) {
    reasons.push(`supporti nativi diversi: ${[...supports].join(", ")}`);
  }

  if (withValue.length < 2) {
    reasons.push("meno di due città con un valore pubblicato");
  }

  return { comparable: reasons.length === 0, reasons };
}

export function ComparePanel({ release }: { release: Release }) {
  const compareCityIds = useStore((state) => state.compareCityIds);
  const toggleCompareCity = useStore((state) => state.toggleCompareCity);
  const indicatorId = useStore((state) => state.indicatorId);
  const subseries = useStore((state) => state.subseries);
  const found = findIndicator(release, indicatorId);

  const records = compareCityIds
    .map((cityId) => findRecord(release, cityId, indicatorId ?? "", subseries))
    .filter((record): record is IndicatorRecord => record !== null);

  const verdict = compatibility(records);

  return (
    <section className="compare" aria-labelledby="compare-title">
      <h2 id="compare-title">Confronto</h2>
      <p className="muted">
        Il confronto internazionale richiede definizioni omogenee, non celle
        geometricamente identiche. Nessuna classifica delle undici città è
        prevista prima dell'armonizzazione.
      </p>

      <fieldset className="compare__cities">
        <legend>Città da confrontare</legend>
        {release.cities.map((city) => (
          <label key={city.id} className="toggle">
            <input
              type="checkbox"
              checked={compareCityIds.includes(city.id)}
              onChange={() => toggleCompareCity(city.id)}
            />
            {city.name}
          </label>
        ))}
      </fieldset>

      {found ? (
        <p>
          Indicatore: <strong>{found.indicator.id}</strong> {found.indicator.name}
          {subseries ? ` · sottoserie ${subseries}` : ""}
        </p>
      ) : (
        <p className="missing">Nessun indicatore selezionato.</p>
      )}

      {!verdict.comparable ? (
        <div className="notice notice--warning" role="status">
          <strong>Confronto rifiutato.</strong>
          <ul>
            {verdict.reasons.map((reason) => (
              <li key={reason}>{reason}</li>
            ))}
          </ul>
        </div>
      ) : null}

      <div className="table-scroll">
        <table className="data-table">
          <thead>
            <tr>
              <th scope="col">Città</th>
              <th scope="col">Valore</th>
              <th scope="col">Unità</th>
              <th scope="col">Natura</th>
              <th scope="col">Periodo</th>
              <th scope="col">Metodo</th>
            </tr>
          </thead>
          <tbody>
            {records.length === 0 ? (
              <tr>
                <td colSpan={6} className="muted">
                  Selezionare almeno una città e un indicatore.
                </td>
              </tr>
            ) : (
              records.map((record) => {
                const city = release.cities.find((entry) => entry.id === record.city_id);
                return (
                  <tr key={record.city_id}>
                    <th scope="row">{city?.name ?? record.city_id}</th>
                    <td>
                      {record.value === null ? (
                        <span className="missing missing--dashed">
                          {missingExplanation(record)}
                        </span>
                      ) : (
                        formatValue(record)
                      )}
                    </td>
                    <td>{record.unit ?? "—"}</td>
                    <td>{record.evidence_type}</td>
                    <td>{record.period ?? "non definito"}</td>
                    <td>{record.method_version}</td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
