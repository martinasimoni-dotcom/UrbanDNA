/**
 * Cell counts in the legend.
 *
 * Gaps (missing data) and excluded cells (no land, not applicable) are different
 * things and must never be added together or worded alike.
 */

import { describe, expect, it } from "vitest";
import { cellCounts, cellCountsSentence } from "./cells";
import type { MapLayerDescriptor } from "./types";

function layer(extra: Partial<MapLayerDescriptor>): MapLayerDescriptor {
  return {
    id: "x",
    indicator_id: "G01",
    city_id: "singapore",
    kind: "geojson",
    url: "x.geojson",
    ...extra,
  };
}

describe("cell counts", () => {
  it("keeps published, gap and excluded apart", () => {
    expect(cellCounts(layer({ published_cells: 12968, gap_cells: 0, excluded_cells: 14226 }))).toEqual({
      published: 12968,
      gap: 0,
      notApplicable: 0,
      excluded: 14226,
    });
  });

  it("treats a missing count as zero, not as unknown text", () => {
    expect(cellCounts(layer({}))).toEqual({ published: 0, gap: 0, notApplicable: 0, excluded: 0 });
  });
});

describe("legend sentence", () => {
  it("names the excluded cells as not applicable and not shown", () => {
    const text = cellCountsSentence(layer({ published_cells: 12968, gap_cells: 0, excluded_cells: 14226 }));
    expect(text).toBe(
      "12,968 cells with a value, 0 cells with no data, 14,226 cells without land, not applicable and not shown.",
    );
  });

  it("does not mention excluded cells when there are none", () => {
    const text = cellCountsSentence(layer({ published_cells: 1806, gap_cells: 41, excluded_cells: 0 }));
    expect(text).toBe("1,806 cells with a value, 41 cells with no data.");
    expect(text).not.toContain("land");
  });

  it("never words an exclusion as missing data", () => {
    const text = cellCountsSentence(layer({ published_cells: 10, gap_cells: 2, excluded_cells: 7 }));
    expect(text).toContain("2 cells with no data");
    expect(text).toContain("7 cells without land");
  });

  it("uses the singular for one cell", () => {
    expect(cellCountsSentence(layer({ published_cells: 1, gap_cells: 1, excluded_cells: 1 }))).toBe(
      "1 cell with a value, 1 cell with no data, 1 cell without land, not applicable and not shown.",
    );
  });
});

describe("cells that are not applicable", () => {
  it("are drawn and worded differently from the ones that are left out", () => {
    const text = cellCountsSentence(layer({ published_cells: 4518, gap_cells: 73, not_applicable_cells: 490 }));
    expect(text).toBe(
      "4,518 cells with a value, 73 cells with no data, 490 cells without land, not applicable.",
    );
    expect(text).not.toContain("not shown");
  });

  it("are never counted as missing data", () => {
    const text = cellCountsSentence(layer({ published_cells: 10, gap_cells: 2, not_applicable_cells: 7 }));
    expect(text).toContain("2 cells with no data");
    expect(text).toContain("7 cells without land, not applicable");
  });

  it("can be reported together with excluded ones without merging them", () => {
    const text = cellCountsSentence(
      layer({ published_cells: 1, gap_cells: 1, not_applicable_cells: 2, excluded_cells: 3 }),
    );
    expect(text).toContain("2 cells without land, not applicable,");
    expect(text).toContain("3 cells without land, not applicable and not shown");
  });
});
