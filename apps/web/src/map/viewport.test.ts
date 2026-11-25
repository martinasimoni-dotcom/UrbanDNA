/**
 * Camera target of a city. The cells with a value win over the perimeter, so a
 * perimeter that includes open sea does not decide where the map looks.
 */

import { describe, expect, it } from "vitest";
import { cityViewport } from "./viewport";
import type { City } from "../data/types";

function city(extra: Partial<City>): City {
  return {
    id: "singapore",
    name: "Singapore",
    country: "Singapore",
    country_code: "SG",
    timezone: "Asia/Singapore",
    analysis_crs: "EPSG:3414",
    territorial_code: null,
    perimeter: {
      kind: null, official_boundary: null, boundary_version: null,
      missing_reason: null, note: null, candidate_source_ids: [],
    },
    center: null,
    label_point: { lon: 103.8, lat: 1.35, evidence_type: "proxy", provenance: "approximate_label_point" },
    local_source_ids: [],
    ...extra,
  };
}

describe("city viewport", () => {
  it("prefers the box of the cells with a value over the perimeter box", () => {
    const focus: [number, number, number, number] = [103.6, 1.2, 104.1, 1.5];
    const whole: [number, number, number, number] = [103.5, 1.1, 104.6, 1.5];
    expect(cityViewport(city({ focus_bbox_wgs84: focus, bbox_wgs84: whole }))).toEqual(focus);
  });

  it("falls back to the perimeter box", () => {
    const whole: [number, number, number, number] = [103.5, 1.1, 104.6, 1.5];
    expect(cityViewport(city({ bbox_wgs84: whole }))).toEqual(whole);
  });

  it("has no viewport when the city has neither, instead of inventing a box", () => {
    expect(cityViewport(city({}))).toBeNull();
  });
});
