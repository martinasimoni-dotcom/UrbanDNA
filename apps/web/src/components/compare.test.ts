/**
 * Test del confronto e dell'esportazione.
 *
 * Il confronto deve RIFIUTARE periodi, unità, supporti e versioni di metodo
 * incompatibili: è un test di accettazione della specifica. Il CSV deve portare
 * i metadati di tracciabilità, altrimenti il valore esportato non risale alla
 * release che lo ha prodotto.
 */

import { describe, expect, it } from "vitest";
import { compatibility } from "./ComparePanel";
import { buildCsv } from "./ExportPanel";
import { missingExplanation } from "../data/format";
import type { IndicatorRecord, Release } from "../data/types";

function record(overrides: Partial<IndicatorRecord>): IndicatorRecord {
  return {
    city_id: "rotterdam",
    area_id: "city",
    indicator_id: "G01",
    subseries: null,
    period: "2021",
    value: 31.4,
    unit: "%",
    evidence_type: "proxy",
    source_ids: ["src-G02-worldcover"],
    source_period: "2021",
    native_support: "grid_250m",
    native_resolution_m: 10,
    aggregation_method: "area_weighted",
    coverage_fraction: 0.97,
    sample_n: null,
    numerator: null,
    denominator: null,
    missing_reason: null,
    method_version: "1.0.0",
    computed_at: "2026-11-24T10:00:00+00:00",
    release_id: "draft",
    ...overrides,
  };
}

describe("compatibilità del confronto", () => {
  it("accetta due città con periodo, unità, supporto e metodo identici", () => {
    const verdict = compatibility([record({}), record({ city_id: "barcelona" })]);
    expect(verdict.comparable).toBe(true);
    expect(verdict.reasons).toEqual([]);
  });

  it("rifiuta periodi del fenomeno diversi", () => {
    const verdict = compatibility([
      record({}),
      record({ city_id: "barcelona", period: "2018" }),
    ]);
    expect(verdict.comparable).toBe(false);
    expect(verdict.reasons.join(" ")).toContain("periodi del fenomeno diversi");
  });

  it("rifiuta versioni di metodo diverse", () => {
    const verdict = compatibility([
      record({}),
      record({ city_id: "barcelona", method_version: "1.1.0" }),
    ]);
    expect(verdict.comparable).toBe(false);
    expect(verdict.reasons.join(" ")).toContain("versioni di metodo diverse");
  });

  it("rifiuta supporti nativi diversi, anche con la stessa unità", () => {
    const verdict = compatibility([
      record({}),
      record({ city_id: "barcelona", native_support: "statistical_unit" }),
    ]);
    expect(verdict.comparable).toBe(false);
    expect(verdict.reasons.join(" ")).toContain("supporti nativi diversi");
  });

  it("rifiuta il confronto con meno di due valori pubblicati", () => {
    const verdict = compatibility([
      record({}),
      record({
        city_id: "barcelona",
        value: null,
        evidence_type: "missing",
        missing_reason: "not_sourced",
        period: null,
      }),
    ]);
    expect(verdict.comparable).toBe(false);
    expect(verdict.reasons.join(" ")).toContain("meno di due città");
  });
});

describe("esportazione CSV", () => {
  const release = {
    manifest: {
      release_id: "draft",
      method_version: "1.0.0",
      built_at: "2026-11-24T09:00:00+00:00",
      grid: { size_m: 250, version: "grid-1.0.0" },
      attribution: ["© OpenStreetMap contributors (ODbL)"],
    },
  } as unknown as Release;

  it("include release, metodo e attribuzioni nell'intestazione", () => {
    const csv = buildCsv(release, [record({})]);
    expect(csv).toContain("# release_id: draft");
    expect(csv).toContain("# method_version: 1.0.0");
    expect(csv).toContain("© OpenStreetMap contributors (ODbL)");
    expect(csv).toContain("null significa dato mancante, non zero");
  });

  it("esporta il mancante come cella vuota con il motivo, non come zero", () => {
    const csv = buildCsv(release, [
      record({
        value: null,
        evidence_type: "missing",
        missing_reason: "access_blocked",
        coverage_fraction: null,
      }),
    ]);
    const dataRow = csv.trim().split("\n").at(-1)!;
    expect(dataRow).toContain("access_blocked");
    expect(dataRow).not.toContain(",0,");
  });
});

describe("spiegazione del dato mancante", () => {
  it("nomina il motivo registrato", () => {
    const text = missingExplanation(
      record({ value: null, evidence_type: "missing", missing_reason: "license_pending" }),
    );
    expect(text).toContain("Dato non disponibile");
    expect(text).toContain("Licenza");
  });

  it("resta vuota per un record con valore", () => {
    expect(missingExplanation(record({}))).toBe("");
  });
});
