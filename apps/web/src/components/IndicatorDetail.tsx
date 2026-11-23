/**
 * Dettaglio di un indicatore dentro la banda.
 *
 * Mostra sempre: valore grezzo, unità, natura del dato, formula, limiti, fonti e
 * periodi. Il valore atteso dalla fonte (`evidence_default`) è tenuto distinto
 * dalla natura del valore effettivo: la prima è un'intenzione metodologica, la
 * seconda un fatto sul record.
 */

import {
  EVIDENCE_CODE_LABELS,
  EVIDENCE_TYPE_LABELS,
  MISSING_REASON_LABELS,
  formatValue,
  missingExplanation,
  subseriesLabel,
} from "../data/format";
import { useStore } from "../data/store";
import type {
  Category,
  Indicator,
  IndicatorRecord,
  Release,
  Subseries,
} from "../data/types";

interface Props {
  release: Release;
  category: Category;
  indicator: Indicator;
  record: IndicatorRecord | null;
  subseriesRecords: Array<{ subseries: Subseries; record: IndicatorRecord | null }>;
}

export function IndicatorDetail({
  release,
  category,
  indicator,
  record,
  subseriesRecords,
}: Props) {
  const selectIndicator = useStore((state) => state.selectIndicator);
  const openSource = useStore((state) => state.openSource);
  const activeId = useStore((state) => state.indicatorId);
  const active = activeId === indicator.id;

  return (
    <li className={active ? "indicator indicator--active" : "indicator"}>
      <div className="indicator__head">
        <button
          type="button"
          className="indicator__select"
          aria-current={active ? "true" : undefined}
          onClick={() => selectIndicator(indicator.id)}
          title="Mostra questo indicatore in mappa"
        >
          <span className="indicator__id" style={{ borderColor: category.color }}>
            {indicator.id}
          </span>
          <span className="indicator__name">{indicator.name}</span>
        </button>

        <span className="indicator__value">
          {record && record.value !== null ? (
            <>
              <strong>{formatValue(record)}</strong>
              {indicator.unit ? <span className="indicator__unit">{indicator.unit}</span> : null}
            </>
          ) : (
            <span className="missing missing--dashed">
              {record ? missingExplanation(record) : "Dato non disponibile"}
            </span>
          )}
        </span>
      </div>

      <dl className="indicator__meta">
        <div>
          <dt>Natura del valore</dt>
          <dd>
            {record ? EVIDENCE_TYPE_LABELS[record.evidence_type] : "—"}
            {" · attesa dalla fonte: "}
            {EVIDENCE_CODE_LABELS[indicator.evidence_default]}
          </dd>
        </div>
        <div>
          <dt>Formula</dt>
          <dd>
            <code>{indicator.formula}</code>
          </dd>
        </div>
        <div>
          <dt>Unità e supporto</dt>
          <dd>
            {indicator.unit ?? "—"}
            {indicator.support ? ` · ${indicator.support}` : ""}
          </dd>
        </div>
        <div>
          <dt>Periodo</dt>
          <dd>{record?.period ?? "non definito"}</dd>
        </div>
        <div>
          <dt>Copertura</dt>
          <dd>
            {record?.coverage_fraction === null || record?.coverage_fraction === undefined
              ? "sconosciuta"
              : `${Math.round(record.coverage_fraction * 100)}%`}
          </dd>
        </div>
        {record?.missing_reason ? (
          <div>
            <dt>Motivo della lacuna</dt>
            <dd>{MISSING_REASON_LABELS[record.missing_reason]}</dd>
          </div>
        ) : null}
        <div>
          <dt>Calcolo</dt>
          <dd>
            {indicator.compute_implemented
              ? "funzione implementata"
              : "funzione non ancora implementata"}
          </dd>
        </div>
      </dl>

      <p className="indicator__limits">{indicator.limits}</p>

      {indicator.sources.length ? (
        <p className="indicator__sources">
          Fonti candidate:{" "}
          {indicator.sources.map((sourceId, index) => {
            const source = release.sources.sources.find(
              (entry) => entry.source_id === sourceId,
            );
            return (
              <span key={sourceId}>
                {index > 0 ? ", " : ""}
                <button type="button" className="link" onClick={() => openSource(sourceId)}>
                  {source?.ref ?? sourceId}
                </button>
              </span>
            );
          })}
        </p>
      ) : (
        <p className="indicator__sources muted">
          Nessuna fonte individuata per questo indicatore in questo audit.
        </p>
      )}

      {subseriesRecords.length ? (
        <ul className="subseries">
          {subseriesRecords.map(({ subseries, record: subRecord }) => (
            <li key={subseries.id}>
              <span className="subseries__name">{subseriesLabel(subseries.id)}</span>
              <button
                type="button"
                className="link"
                onClick={() => selectIndicator(indicator.id, subseries.id)}
              >
                mostra
              </button>
              <span className="subseries__value">
                {subRecord && subRecord.value !== null ? (
                  formatValue(subRecord)
                ) : (
                  <span className="missing missing--dashed">
                    {subRecord ? missingExplanation(subRecord) : "Dato non disponibile"}
                  </span>
                )}
              </span>
            </li>
          ))}
        </ul>
      ) : null}
    </li>
  );
}
