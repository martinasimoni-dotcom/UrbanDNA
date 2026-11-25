/**
 * Formatting of values and states for the interface.
 *
 * Non-negotiable rule: an absent value never becomes 0, a bare "—" or a full
 * bar. It produces the text "Data not available" plus the recorded reason.
 */

import type {
  EvidenceCode,
  EvidenceType,
  IndicatorRecord,
  MissingReason,
  VerificationStatus,
} from "./types";

export const MISSING_LABEL = "Data not available";

export const MISSING_REASON_LABELS: Record<MissingReason, string> = {
  not_sourced: "Source not acquired yet",
  access_blocked: "Access to the source blocked (403, 502 or timeout)",
  license_pending: "Licence or reuse terms still to be established",
  insufficient_coverage: "Insufficient coverage to publish the value",
  not_applicable: "Not applicable to this territory or period",
  suppressed: "Value suppressed by the producer",
  incompatible_period: "Inputs have incompatible periods",
  incompatible_geography: "Inputs have incompatible geographies",
  download_failed: "Download failed or file not readable",
};

export const EVIDENCE_TYPE_LABELS: Record<EvidenceType, string> = {
  observed: "Observed or administrative",
  proxy: "Proxy or model",
  missing: "Missing",
};

export const EVIDENCE_CODE_LABELS: Record<EvidenceCode, string> = {
  O: "Observed or administrative",
  P: "Proxy or model",
  M: "Missing",
  "O/P": "Observed or proxy, depending on origin",
};

export const VERIFICATION_LABELS: Record<VerificationStatus, string> = {
  V: "Documentation or datasheet read",
  R: "Data resource readable",
  L: "Link to the file identified",
  I: "Source identified, access incomplete",
  N: "Not verified",
};

export const ACQUISITION_LABELS: Record<string, string> = {
  identified: "Source identified",
  resolved: "Resource resolved",
  downloaded: "Downloaded",
  validated: "Validated",
  publishable: "Publishable",
};

const numberFormat = new Intl.NumberFormat("en-GB", { maximumFractionDigits: 2 });

/** Text of the value. It invents no precision and converts no units. */
export function formatValue(record: IndicatorRecord): string {
  if (record.value === null) return MISSING_LABEL;
  if (typeof record.value === "string") return record.value;
  return numberFormat.format(record.value);
}

export function formatUnit(unit: string | null): string {
  return unit ?? "";
}

export function formatPercentShare(fraction: number | null): string {
  if (fraction === null) return "coverage unknown";
  return `${numberFormat.format(fraction * 100)}% of the area or of the objects with a known status`;
}

export function missingExplanation(record: IndicatorRecord): string {
  if (record.evidence_type !== "missing") return "";
  const reason = record.missing_reason;
  if (!reason) return MISSING_LABEL;
  return `${MISSING_LABEL} — ${MISSING_REASON_LABELS[reason]}`;
}

/**
 * Periods of the data, kept apart: the phenomenon, the source and the
 * computation are not the same year and must not be merged into one label.
 */
export function formatPeriods(record: IndicatorRecord): Array<[string, string]> {
  return [
    ["Phenomenon period", record.period ?? "not defined"],
    ["Source period", record.source_period ?? "not defined"],
    ["Calculated on", record.computed_at ?? "not calculated"],
  ];
}

export function subseriesLabel(subseries: string | null): string {
  if (!subseries) return "Main series";
  return subseries.replace(/_/g, " ");
}
