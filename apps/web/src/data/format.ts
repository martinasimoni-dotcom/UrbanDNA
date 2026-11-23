/**
 * Formattazione dei valori e degli stati per l'interfaccia.
 *
 * Regola non negoziabile: un valore assente non diventa mai 0, "—" senza
 * spiegazione, o una barra piena. Produce il testo "Dato non disponibile" più il
 * motivo registrato.
 */

import type {
  EvidenceCode,
  EvidenceType,
  IndicatorRecord,
  MissingReason,
  VerificationStatus,
} from "./types";

export const MISSING_LABEL = "Dato non disponibile";

export const MISSING_REASON_LABELS: Record<MissingReason, string> = {
  not_sourced: "Fonte non ancora acquisita",
  access_blocked: "Accesso alla fonte bloccato (403, 502 o timeout)",
  license_pending: "Licenza o condizioni di riuso da accertare",
  insufficient_coverage: "Copertura insufficiente per pubblicare il valore",
  not_applicable: "Non applicabile a questo territorio o periodo",
  suppressed: "Valore soppresso dal produttore",
  incompatible_period: "Periodi incompatibili fra gli input",
  incompatible_geography: "Geografie incompatibili fra gli input",
  download_failed: "Download non riuscito o file non interpretabile",
};

export const EVIDENCE_TYPE_LABELS: Record<EvidenceType, string> = {
  observed: "Osservato o amministrativo",
  proxy: "Proxy o modello",
  missing: "Mancante",
};

export const EVIDENCE_CODE_LABELS: Record<EvidenceCode, string> = {
  O: "Osservato o amministrativo",
  P: "Proxy o modello",
  M: "Mancante",
  "O/P": "Osservato o proxy, secondo la provenienza",
};

export const VERIFICATION_LABELS: Record<VerificationStatus, string> = {
  V: "Documentazione o scheda letta",
  R: "Risorsa dati leggibile",
  L: "Collegamento al file identificato",
  I: "Fonte individuata, accesso incompleto",
  N: "Non verificato",
};

export const ACQUISITION_LABELS: Record<string, string> = {
  identified: "Fonte individuata",
  resolved: "Risorsa risolta",
  downloaded: "Scaricata",
  validated: "Validata",
  publishable: "Pubblicabile",
};

const numberFormat = new Intl.NumberFormat("it-IT", { maximumFractionDigits: 2 });

/** Testo del valore. Non inventa precisione e non converte le unità. */
export function formatValue(record: IndicatorRecord): string {
  if (record.value === null) return MISSING_LABEL;
  if (typeof record.value === "string") return record.value;
  return numberFormat.format(record.value);
}

export function formatUnit(unit: string | null): string {
  return unit ?? "";
}

export function formatPercentShare(fraction: number | null): string {
  if (fraction === null) return "copertura sconosciuta";
  return `${numberFormat.format(fraction * 100)}% dell'area o degli oggetti con stato noto`;
}

export function missingExplanation(record: IndicatorRecord): string {
  if (record.evidence_type !== "missing") return "";
  const reason = record.missing_reason;
  if (!reason) return MISSING_LABEL;
  return `${MISSING_LABEL} — ${MISSING_REASON_LABELS[reason]}`;
}

/**
 * Periodi del dato, tenuti distinti: il fenomeno, la fonte e il calcolo non
 * sono lo stesso anno e non vanno fusi in un'etichetta sola.
 */
export function formatPeriods(record: IndicatorRecord): Array<[string, string]> {
  return [
    ["Periodo del fenomeno", record.period ?? "non definito"],
    ["Periodo della fonte", record.source_period ?? "non definito"],
    ["Calcolato il", record.computed_at ?? "non calcolato"],
  ];
}

export function subseriesLabel(subseries: string | null): string {
  if (!subseries) return "Serie principale";
  return subseries.replace(/_/g, " ");
}
