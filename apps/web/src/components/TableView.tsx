/**
 * Vista tabellare, alternativa alla mappa.
 *
 * Contiene i campi del contratto dati, così la lettura non dipende da WebGL né
 * dalla capacità di interpretare una scala di colori. Un valore assente appare
 * come testo, non come cella vuota ambigua.
 */

import { MISSING_REASON_LABELS, formatValue } from "../data/format";
import type { Release } from "../data/types";

interface Props {
  release: Release;
  cityId: string;
  areaId: string;
}

export function TableView({ release, cityId, areaId }: Props) {
  const rows = release.records.filter(
    (record) => record.city_id === cityId && record.area_id === areaId,
  );

  return (
    <div className="table-scroll">
      <table className="data-table">
        <caption>
          {rows.length} record per questa città e questa area, con natura del
          valore, copertura e motivo della lacuna.
        </caption>
        <thead>
          <tr>
            <th scope="col">Indicatore</th>
            <th scope="col">Sottoserie</th>
            <th scope="col">Valore</th>
            <th scope="col">Unità</th>
            <th scope="col">Natura</th>
            <th scope="col">Copertura</th>
            <th scope="col">Periodo</th>
            <th scope="col">Motivo della lacuna</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((record) => (
            <tr key={`${record.indicator_id}-${record.subseries ?? "main"}`}>
              <th scope="row">{record.indicator_id}</th>
              <td>{record.subseries ?? "—"}</td>
              <td>
                {record.value === null ? (
                  <span className="missing">Dato non disponibile</span>
                ) : (
                  formatValue(record)
                )}
              </td>
              <td>{record.unit ?? "—"}</td>
              <td>{record.evidence_type}</td>
              <td>
                {record.coverage_fraction === null
                  ? "sconosciuta"
                  : `${Math.round(record.coverage_fraction * 100)}%`}
              </td>
              <td>{record.period ?? "non definito"}</td>
              <td>
                {record.missing_reason
                  ? MISSING_REASON_LABELS[record.missing_reason]
                  : ""}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
