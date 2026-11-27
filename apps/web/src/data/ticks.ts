import type { EvidenceType, Indicator, IndicatorRecord } from "./types";

/** What a tick says: how the value is known, or why there is none. Neither of the last two is coverage. */
export type TickState = EvidenceType | "planned" | "not_available";

/** A tick is Observed or Proxy only when there is a value. Without one it is Planned only if the plan
 *  says so in writing, and Not available otherwise. A missing plan entry never reads as "planned". */
export function tickState(record: IndicatorRecord | null, indicator?: Pick<Indicator, "plan_status">): TickState {
  if (record && record.value !== null) return record.evidence_type === "observed" ? "observed" : "proxy";
  return indicator?.plan_status?.status === "planned" ? "planned" : "not_available";
}

export const STATE_TEXT: Record<TickState, string> = {
  observed: "Observed",
  proxy: "Proxy",
  missing: "Missing",
  planned: "Planned",
  not_available: "Not available",
};

/** Plain-language sentence for a state, for tooltips and screen readers. */
export function stateSentence(state: TickState, indicator: Pick<Indicator, "plan_status">): string {
  if (state === "planned") {
    const where = indicator.plan_status?.scope ? ` (${indicator.plan_status.scope})` : "";
    return `Planned${where}: a source is identified and the indicator is in the work plan. Nothing is computed yet and no date is promised.`;
  }
  if (state === "not_available") {
    return `Not available: ${indicator.plan_status?.reason ?? "no open data source covers it in the planned work."}`;
  }
  return STATE_TEXT[state];
}
