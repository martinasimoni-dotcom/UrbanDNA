/**
 * Test dello stile della griglia e del record ricomposto per cella.
 *
 * Coprono le regole visive che la specifica tratta come requisiti: una cella
 * senza valore non entra nella scala, gli stop interpolati sono crescenti, e un
 * dato assente resta assente anche quando viene ricomposto per l'interfaccia.
 */

import { describe, expect, it } from "vitest";
import {
  colorExpression,
  hasValueFilter,
  layerIds,
  missingFilter,
  MISSING_COLOR,
  NOT_APPLICABLE_COLOR,
  notApplicableFilter,
} from "./gridLayer";
import { cellRecord } from "../data/store";
import type { CellDetails, LegendSpec } from "../data/types";

const legend: LegendSpec = {
  kind: "sequential",
  basis: "fixed_percent_breaks",
  stops: [
    { value: 0, color: "#edf7ed" },
    { value: 10, color: "#b7e3bd" },
    { value: 25, color: "#74c68c" },
    { value: 50, color: "#35a06a" },
    { value: 75, color: "#14714a" },
    { value: 100, color: "#06341f" },
  ],
  missing_color: "#5b6472",
  missing_label: "Dato non disponibile",
};

describe("espressione di colore", () => {
  it("interpola sulla proprietà del valore, in ordine crescente", () => {
    const expression = colorExpression("G01", legend) as unknown[];
    expect(expression[0]).toBe("interpolate");
    expect(expression[2]).toEqual(["get", "G01"]);
    const breaks = expression.slice(3).filter((_, index) => index % 2 === 0) as number[];
    expect(breaks).toEqual([...breaks].sort((a, b) => a - b));
  });

  it("scarta gli stop non crescenti invece di produrre una scala non monotona", () => {
    const degenerate: LegendSpec = {
      ...legend,
      stops: [
        { value: 5, color: "#aaa" },
        { value: 5, color: "#bbb" },
        { value: 9, color: "#ccc" },
      ],
    };
    const expression = colorExpression("G06", degenerate) as unknown[];
    const breaks = expression.slice(3).filter((_, index) => index % 2 === 0);
    expect(breaks).toEqual([5, 9]);
  });

  it("con un solo stop restituisce un colore fisso, non un'interpolazione", () => {
    const single: LegendSpec = { ...legend, stops: [{ value: 3, color: "#abcdef" }] };
    expect(colorExpression("G06", single)).toBe("#abcdef");
  });

  it("senza stop ricade sul colore del dato mancante", () => {
    expect(colorExpression("G06", { ...legend, stops: [] })).toBe(MISSING_COLOR);
  });
});

describe("filtri dei layer", () => {
  it("separano le celle con valore da quelle senza", () => {
    expect(hasValueFilter("G01")).toEqual(["has", "G01"]);
  });

  it("le celle non applicabili si cercano nella lista `na` della cella", () => {
    expect(notApplicableFilter("G01")).toEqual(["in", "G01", ["coalesce", ["get", "na"], ""]]);
  });

  it("il dato mancante esclude sia le celle con valore sia quelle non applicabili", () => {
    // Not applicable is not missing data: the hatched layer must not draw it.
    expect(missingFilter("G01")).toEqual([
      "all",
      ["!", ["has", "G01"]],
      ["!", ["in", "G01", ["coalesce", ["get", "na"], ""]]],
    ]);
  });

  it("una cella senza la lista `na` non fa fallire il filtro", () => {
    // coalesce turns a missing property into an empty string, so `in` never sees null.
    const filter = notApplicableFilter("G03") as unknown[];
    expect(JSON.stringify(filter)).toContain('"coalesce"');
  });
});

describe("colori e id dei layer", () => {
  it("non applicabile ha un colore proprio, diverso dal mancante", () => {
    expect(NOT_APPLICABLE_COLOR).not.toBe(MISSING_COLOR);
  });

  it("ogni tipo di cella ha il suo layer, con id distinti", () => {
    const ids = layerIds({
      id: "x", indicator_id: "G01", city_id: "rotterdam", kind: "geojson", url: "x",
      native_support: "grid_250m",
    });
    const values = Object.values(ids);
    expect(new Set(values).size).toBe(values.length);
    expect(ids.notApplicable).toContain("-na");
    expect(ids.missingDash).toContain("-missing-dash");
  });
});

describe("record ricomposto per cella", () => {
  const details: CellDetails = {
    city_id: "rotterdam",
    indicator_id: "G01",
    unit: "%",
    period: "2021",
    source_period: "2021",
    evidence_type: "proxy",
    source_ids: ["src-G02-worldcover"],
    native_support: "grid_250m",
    native_resolution_m: 10,
    aggregation_method: "pixel_count_ratio_over_valid_land",
    coverage_threshold: 0.8,
    method_version: "1.0.0",
    release_id: "draft",
    fields: {},
    cells: { "g250-230-1715": { v: 44.4, c: 1, n: 27700, d: 62500, p: 0 } },
    gaps: { "g250-230-1716": "insufficient_coverage" },
  };

  it("porta valore, copertura e provenienza della cella pubblicata", () => {
    const record = cellRecord(details, "g250-230-1715");
    expect(record?.value).toBe(44.4);
    expect(record?.evidence_type).toBe("proxy");
    expect(record?.period).toBe("2021");
    expect(record?.coverage_fraction).toBe(1);
    expect(record?.source_ids).toEqual(["src-G02-worldcover"]);
    expect(record?.missing_reason).toBeNull();
  });

  it("una cella in lacuna resta mancante con il suo motivo", () => {
    const record = cellRecord(details, "g250-230-1716");
    expect(record?.value).toBeNull();
    expect(record?.evidence_type).toBe("missing");
    expect(record?.missing_reason).toBe("insufficient_coverage");
    // Un record mancante non dichiara un periodo che non ha.
    expect(record?.period).toBeNull();
  });

  it("una cella sconosciuta non produce un record inventato", () => {
    expect(cellRecord(details, "g250-999-999")).toBeNull();
  });

  it("senza dettagli caricati non produce nulla", () => {
    expect(cellRecord(undefined, "g250-230-1715")).toBeNull();
  });
});
