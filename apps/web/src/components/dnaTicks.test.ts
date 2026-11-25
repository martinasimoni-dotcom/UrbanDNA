import { describe, expect, it } from "vitest";
import { STATE_TEXT, tickState } from "./DNAProfile";
import type { IndicatorRecord } from "../data/types";

const base = { evidence_type: "proxy", value: 3 } as unknown as IndicatorRecord;

describe("DNA ticks", () => {
  it("is Observed or Proxy only when there is a value", () => {
    expect(tickState({ ...base, evidence_type: "observed" })).toBe("observed");
    expect(tickState(base)).toBe("proxy");
  });

  it("is Missing without a record or without a value, never a zero", () => {
    expect(tickState(null)).toBe("missing");
    expect(tickState({ ...base, value: null, evidence_type: "missing" })).toBe("missing");
    expect(tickState({ ...base, value: 0 })).toBe("proxy");
  });

  it("has a distinct text alternative for each state", () => {
    expect(new Set(Object.values(STATE_TEXT)).size).toBe(3);
  });
});
