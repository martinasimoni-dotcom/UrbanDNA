/**
 * Test dello stato e dei selettori.
 *
 * Coprono i comportamenti che la specifica tratta come requisiti: la selezione
 * condivisa via URL deve ripristinare anche la release, una dimensione senza
 * dati non deve produrre una quota piena, e un record assente non deve diventare
 * zero.
 */

import { describe, expect, it } from "vitest";
import {
  categoryStatus,
  cityStatus,
  findIndicator,
  findRecord,
  readUrlSelection,
  writeUrlSelection,
  type Selection,
} from "./store";
import type { Category, IndicatorRecord, Release } from "./types";

const category: Category = {
  id: "02",
  key: "green_blue",
  name: "Green and Blue",
  color: "#46D6B3",
  indicators: [
    {
      id: "G01",
      name: "Copertura vegetata",
      formula: "100 × area classi vegetali / area terrestre valida",
      unit: "%",
      support: "cella",
      evidence_default: "P",
      default_missing_reason: null,
      sources: ["src-G02-worldcover"],
      limits: "",
      subseries: [],
      compute_implemented: false,
    },
    {
      id: "G07",
      name: "Superficie impermeabile",
      formula: "100 × area impermeabile / A_land",
      unit: "%",
      support: "cella",
      evidence_default: "M",
      default_missing_reason: "not_sourced",
      sources: [],
      limits: "",
      subseries: [],
      compute_implemented: false,
    },
  ],
};

function record(overrides: Partial<IndicatorRecord>): IndicatorRecord {
  return {
    city_id: "zagreb",
    area_id: "city",
    indicator_id: "G01",
    subseries: null,
    period: null,
    value: null,
    unit: "%",
    evidence_type: "missing",
    source_ids: [],
    source_period: null,
    native_support: null,
    native_resolution_m: null,
    aggregation_method: null,
    coverage_fraction: null,
    sample_n: null,
    numerator: null,
    denominator: null,
    missing_reason: "not_sourced",
    method_version: "1.0.0",
    computed_at: null,
    release_id: "draft",
    ...overrides,
  };
}

const release = {
  manifest: { release_id: "draft", method_version: "1.0.0" },
  cities: [],
  catalogue: { method_version: "1.0.0", categories: [category], palette_note: "" },
  sources: { verification_date: "2026-11-23", status_legend: {}, sources: [] },
  records: [
    record({ indicator_id: "G01" }),
    record({ indicator_id: "G07", missing_reason: "not_sourced" }),
  ],
} as unknown as Release;

describe("selezione nella URL", () => {
  it("fa un round-trip completo di città, indicatore, area e release", () => {
    const selection: Selection = {
      view: "city",
      cityId: "zagreb",
      indicatorId: "T01",
      subseries: "strict",
      areaId: "grid-250-00123",
      expandedCategory: "transit",
      releaseId: "2026-11-24",
      tableMode: true,
      dnaOpen: true,
      compareCityIds: ["zagreb", "rotterdam"],
    };
    expect(readUrlSelection(writeUrlSelection(selection))).toEqual(selection);
  });

  it("ignora una vista non riconosciuta invece di accettarla", () => {
    expect(readUrlSelection("?view=classifica").view).toBeUndefined();
  });

  it("non scrive l'area quando è il totale cittadino", () => {
    const search = writeUrlSelection({
      view: "city",
      cityId: "zagreb",
      indicatorId: null,
      subseries: null,
      areaId: "city",
      expandedCategory: null,
      releaseId: null,
      tableMode: false,
      dnaOpen: false,
      compareCityIds: [],
    });
    expect(search).not.toContain("area=");
    expect(search).not.toContain("dna=");
  });
});

describe("stato di una dimensione", () => {
  it("non produce una quota piena quando nessun indicatore ha un valore", () => {
    const status = categoryStatus(release, "zagreb", category);
    expect(status.withValue).toBe(0);
    expect(status.share).toBe(0);
    expect(status.missing).toBe(status.total);
  });

  it("conta solo le serie principali, non le sottoserie", () => {
    const withSubseries = {
      ...release,
      records: [...release.records, record({ indicator_id: "G01", subseries: "p90" })],
    } as Release;
    expect(categoryStatus(withSubseries, "zagreb", category).total).toBe(2);
  });

  it("dichiara la città in attesa di dati quando non c'è alcun valore", () => {
    expect(cityStatus(release, "zagreb").awaiting).toBe(true);
    expect(cityStatus(release, "zagreb").label).toBe("Awaiting data");
  });
});

describe("ricerca dei record", () => {
  it("restituisce null per una combinazione assente, non uno zero", () => {
    expect(findRecord(release, "zagreb", "M01")).toBeNull();
    expect(findRecord(release, "nairobi", "G01")).toBeNull();
  });

  it("distingue la serie principale dalla sottoserie", () => {
    expect(findRecord(release, "zagreb", "G01", "p90")).toBeNull();
    expect(findRecord(release, "zagreb", "G01", null)?.indicator_id).toBe("G01");
  });

  it("trova l'indicatore con la sua categoria", () => {
    expect(findIndicator(release, "G07")?.category.key).toBe("green_blue");
    expect(findIndicator(release, "XXX")).toBeNull();
  });
});
