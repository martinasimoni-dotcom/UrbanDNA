import { describe, expect, it } from "vitest";
import { STATE_TEXT, stateSentence, tickState } from "./DNAProfile";
import type { IndicatorRecord, PlanStatus } from "../data/types";

const base = { evidence_type: "proxy", value: 3 } as unknown as IndicatorRecord;
const planned = { plan_status: { status: "planned", scope: "Rotterdam" } as PlanStatus };
const notAvailable = { plan_status: { status: "not_available", reason: "No open data." } as PlanStatus };

describe("DNA ticks", () => {
  it("is Observed or Proxy only when there is a value", () => {
    expect(tickState({ ...base, evidence_type: "observed" })).toBe("observed");
    expect(tickState(base)).toBe("proxy");
  });

  it("a zero is still a value", () => {
    expect(tickState({ ...base, value: 0 })).toBe("proxy");
  });

  it("without a value it is Planned only when the plan says so in writing", () => {
    expect(tickState(null, planned)).toBe("planned");
    expect(tickState({ ...base, value: null, evidence_type: "missing" }, planned)).toBe("planned");
    expect(tickState(null, notAvailable)).toBe("not_available");
    // No plan entry at all never reads as "planned".
    expect(tickState(null)).toBe("not_available");
    expect(tickState(null, {})).toBe("not_available");
  });

  it("a value always wins over the plan", () => {
    expect(tickState(base, planned)).toBe("proxy");
  });

  it("has a distinct text for each state", () => {
    expect(new Set(Object.values(STATE_TEXT)).size).toBe(Object.keys(STATE_TEXT).length);
  });

  it("promises nothing: a planned sentence says nothing is computed and no date is promised", () => {
    const text = stateSentence("planned", planned);
    expect(text).toContain("Nothing is computed yet");
    expect(text).toContain("no date is promised");
    expect(text).toContain("Rotterdam");
  });

  it("a not-available sentence carries its reason", () => {
    expect(stateSentence("not_available", notAvailable)).toContain("No open data.");
  });
});
