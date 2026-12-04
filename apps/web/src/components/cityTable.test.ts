import { describe, expect, it } from "vitest";
import { boundaryType } from "./CityTable";
import type { City } from "../data/types";

const city = (perimeter: Partial<City["perimeter"]>) => ({ perimeter }) as City;

describe("boundaryType", () => {
  it("is Official only for an observed boundary from an official source", () => {
    expect(boundaryType(city({ official_boundary: "src-L17", evidence_type: "observed" }))).toBe("Official");
  });
  it("is OSM proxy for a proxy boundary", () => {
    expect(boundaryType(city({ official_boundary: "src-G10-osm-admin-boundaries", evidence_type: "proxy" }))).toBe("OSM proxy");
  });
  it("is Not acquired when there is no boundary, never guessed", () => {
    expect(boundaryType(city({ official_boundary: null }))).toBe("Not acquired");
  });
});
