import { describe, expect, it } from "vitest";
import { gradientCss, formatShapeValue, stateOf } from "./mapInfo";
import { placeLabels } from "./labels";
import { hatchImage } from "./gridLayer";
import { blocksFor } from "./blocksLayer";
import { QUIET_LAYER_IDS, quietLayers } from "./basemap";
import type { Indicator, LegendSpec } from "../data/types";

const legend = {
  kind: "sequential",
  stops: [
    { value: 0, color: "#440154" },
    { value: 25, color: "#2a788e" },
    { value: 100, color: "#fde725" },
  ],
} as unknown as LegendSpec;

describe("legend bar", () => {
  it("places each colour at its value, as MapLibre interpolates", () => {
    expect(gradientCss(legend)).toBe("linear-gradient(to right, #440154 0.0%, #2a788e 25.0%, #fde725 100.0%)");
  });
});

describe("state of a value", () => {
  const indicator = { evidence_default: "P" } as Indicator;
  it("follows the record, then the indicator default", () => {
    expect(stateOf(indicator, null)).toBe("Proxy");
    expect(stateOf(indicator, { evidence_type: "observed" } as never)).toBe("Observed");
    expect(stateOf(indicator, { evidence_type: "missing" } as never)).toBe("Missing");
  });
  it("formats a value with its unit", () => {
    expect(formatShapeValue(3.534, "%")).toBe("3.53%");
    expect(formatShapeValue(1234.5, "people/km²")).toBe("1,235 people/km²");
  });
});

describe("labels", () => {
  const project = ([x, y]: [number, number]) => ({ x, y });
  it("never overlap and appear once per name", () => {
    const placed = placeLabels(
      [
        { name: "Nieuwe Maas", kind: "water", lngLat: [200, 200], priority: 40 },
        { name: "Nieuwe Maas", kind: "water", lngLat: [600, 400], priority: 40 },
        { name: "Centrum", kind: "neighbourhood", lngLat: [205, 202], priority: 10 },
        { name: "Delfshaven", kind: "district", lngLat: [400, 300], priority: 20 },
      ],
      project, 1000, 800,
    );
    expect(placed.map((p) => p.name)).toEqual(["Nieuwe Maas", "Delfshaven"]);
  });
});

describe("missing hatch", () => {
  it("is grey lines on a transparent ground", () => {
    const image = hatchImage("#5b6472", 8);
    const alphas = new Set(Array.from({ length: 64 }, (_, i) => image.data[i * 4 + 3]));
    expect([...alphas].sort()).toEqual([0, 200]);
    expect(image.data[0]).toBe(0x5b);
  });
});

describe("quiet basemap", () => {
  it("keeps only land and water", () => {
    const ids = quietLayers("p").map((l) => l.id);
    expect(ids.every((id) => (QUIET_LAYER_IDS as readonly string[]).includes(id))).toBe(true);
    expect(ids.some((id) => id.startsWith("roads"))).toBe(false);
  });
});

describe("blocks index", () => {
  it("is used only for the indicators it lists", () => {
    const index = { cities: { rotterdam: { url: "x", source_layer: "blocks", indicators: ["G01"], blocks: 1, min_zoom: 11, max_zoom: 15 } } };
    expect(blocksFor(index, "rotterdam", "G01")).not.toBeNull();
    expect(blocksFor(index, "rotterdam", "C01")).toBeNull();
    expect(blocksFor(index, "barcelona", "G01")).toBeNull();
  });
});
