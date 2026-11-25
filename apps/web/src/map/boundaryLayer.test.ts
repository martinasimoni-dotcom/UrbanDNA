/**
 * Boundary state and styling.
 *
 * The rules under test: a missing perimeter is declared, never replaced by a
 * bounding box; only an Observed boundary is drawn solid; and an unspecified
 * evidence type falls back to the cautious reading (Proxy), not the flattering one.
 */

import { describe, expect, it } from "vitest";
import { boundaryCaption, boundaryDash, boundaryIds, boundaryState } from "./boundaryLayer";
import type { City } from "../data/types";

function city(perimeter: Partial<City["perimeter"]>): City {
  return {
    id: "rotterdam",
    name: "Rotterdam",
    country: "Netherlands",
    country_code: "NL",
    timezone: "Europe/Amsterdam",
    analysis_crs: "EPSG:28992",
    territorial_code: null,
    perimeter: {
      kind: "administrative_municipality",
      official_boundary: null,
      boundary_version: null,
      missing_reason: "not_sourced",
      note: null,
      candidate_source_ids: [],
      ...perimeter,
    },
    center: null,
    label_point: { lon: 4.47, lat: 51.92, evidence_type: "proxy", provenance: "approximate_label_point" },
    local_source_ids: [],
  };
}

describe("boundary state", () => {
  it("is drawn when the release published a boundary file", () => {
    const state = boundaryState(
      city({
        boundary_url: "data/releases/draft/boundaries/rotterdam.geojson",
        evidence_type: "observed",
        boundary_attribution: ["Wijk- en Buurtkaart 2024 v2 © CBS en Kadaster"],
        boundary_display_simplification_m: 10,
      }),
    );
    expect(state.drawn).toBe(true);
    if (state.drawn) {
      expect(state.url).toBe("data/releases/draft/boundaries/rotterdam.geojson");
      expect(state.evidence).toBe("observed");
      expect(state.attribution).toHaveLength(1);
      expect(state.simplificationM).toBe(10);
    }
  });

  it("is not drawn without a file, and keeps the recorded reason", () => {
    const state = boundaryState(city({ missing_reason: "access_blocked" }));
    expect(state).toEqual({ drawn: false, reason: "access_blocked" });
  });

  it("never invents a boundary from a perimeter that only has an area", () => {
    const state = boundaryState(city({ analysis_area_km2: 294, official_boundary: "src-L17" }));
    expect(state.drawn).toBe(false);
  });

  it("reads an unspecified evidence type as Proxy", () => {
    const state = boundaryState(city({ boundary_url: "x.geojson" }));
    expect(state.drawn && state.evidence).toBe("proxy");
  });
});

describe("boundary styling", () => {
  it("draws only an Observed boundary as a solid line", () => {
    expect(boundaryDash("observed")).toBeUndefined();
    expect(boundaryDash("proxy")).toEqual([2, 1.5]);
    expect(boundaryDash("missing")).toEqual([2, 1.5]);
  });

  it("gives every city its own source and layers", () => {
    const a = boundaryIds("rotterdam");
    const b = boundaryIds("zagreb");
    expect(new Set([a.source, a.casing, a.line, b.source, b.casing, b.line]).size).toBe(6);
  });
});

describe("boundary caption", () => {
  it("says a bounding box is not shown when the perimeter is missing", () => {
    const text = boundaryCaption({ drawn: false, reason: "not_sourced" });
    expect(text).toContain("not drawn");
    expect(text).toContain("not_sourced");
    expect(text).toContain("bounding box");
  });

  it("states the evidence and the simplification when drawn", () => {
    const text = boundaryCaption({
      drawn: true,
      url: "x",
      evidence: "observed",
      attribution: [],
      simplificationM: 10,
    });
    expect(text).toContain("Observed");
    expect(text).toContain("simplified to 10 m");
    expect(text).toContain("full-resolution");
  });

  it("calls a non-official boundary a secondary compilation", () => {
    const text = boundaryCaption({
      drawn: true,
      url: "x",
      evidence: "proxy",
      attribution: [],
      simplificationM: null,
    });
    expect(text).toContain("Proxy");
    expect(text).toContain("secondary compilation");
  });
});
