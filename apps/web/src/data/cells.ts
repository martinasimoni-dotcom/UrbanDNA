/**
 * How the cells of a layer are reported.
 *
 * Three different things are counted and never merged: cells with a value
 * (published), cells that are missing data (gaps) and cells that have no land and are
 * therefore not applicable (excluded, not drawn). A gap is missing data; an excluded
 * cell is not a missing value at all.
 */

import type { MapLayerDescriptor } from "./types";

const count = new Intl.NumberFormat("en-GB");

export interface CellCounts {
  published: number;
  gap: number;
  excluded: number;
}

export function cellCounts(layer: MapLayerDescriptor): CellCounts {
  return {
    published: layer.published_cells ?? 0,
    gap: layer.gap_cells ?? 0,
    excluded: layer.excluded_cells ?? 0,
  };
}

function plural(n: number, one: string, many: string): string {
  return `${count.format(n)} ${n === 1 ? one : many}`;
}

/** One sentence for the legend. Excluded cells are mentioned only when there are any. */
export function cellCountsSentence(layer: MapLayerDescriptor): string {
  const { published, gap, excluded } = cellCounts(layer);
  const parts = [
    `${plural(published, "cell", "cells")} with a value`,
    `${plural(gap, "cell", "cells")} with no data`,
  ];
  if (excluded > 0) {
    parts.push(`${plural(excluded, "cell", "cells")} without land, not applicable and not shown`);
  }
  return `${parts.join(", ")}.`;
}
