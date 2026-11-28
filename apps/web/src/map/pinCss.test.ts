/**
 * City points on the world map are MapLibre markers. MapLibre places a marker with
 * `position: absolute; top: 0; left: 0; transform: translate(...)`. A style rule that sets
 * `position: relative` on the marker element overrides it, and the points land in the wrong places
 * (Singapore ended up in the Indian Ocean). This test keeps that rule from coming back.
 */
import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";

// Comments are removed first: a selector must not swallow the comment above it.
const rawCss = readFileSync(new URL("../theme.css", import.meta.url), "utf-8");
const css = rawCss.replace(/\/\*[\s\S]*?\*\//g, "");

function rules(selector: string): string[] {
  const found: string[] = [];
  const pattern = /([^{}]+)\{([^{}]*)\}/g;
  for (const match of css.matchAll(pattern)) {
    const selectors = match[1].split(",").map((entry: string) => entry.trim());
    if (selectors.includes(selector)) found.push(match[2]);
  }
  return found;
}

describe("world map points", () => {
  it("no rule makes the bare .pin element position: relative", () => {
    for (const body of rules(".pin")) {
      expect(body).not.toMatch(/position\s*:\s*relative/);
    }
  });

  it("the marker keeps position: absolute, set on .maplibregl-marker.pin", () => {
    const bodies = rules(".maplibregl-marker.pin");
    expect(bodies.length).toBeGreaterThan(0);
    expect(bodies.join(" ")).toMatch(/position\s*:\s*absolute/);
  });

  it("the point's own parts are positioned against the marker", () => {
    expect(rules(".pin__core").join(" ")).toMatch(/position\s*:\s*absolute/);
    expect(rules(".pin__ring").join(" ")).toMatch(/position\s*:\s*absolute/);
  });
});
