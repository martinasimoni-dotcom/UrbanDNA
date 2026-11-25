# Handoff for Claude Code — branch `ui-v2`

Deadline: 14 Dec. Decisions taken: Landing A → clickable World → City with the map at the centre; the DNA panel opens only when the user asks.

## Already done (this branch)
- Black theme (`src/theme.css`), Hanken Grotesk fallback for TWK Everett, app bar, Method dialog, Data view (Coverage / Compare / Export).
- Landing A (`LandingDNA.tsx`), World (`WorldSelector.tsx`: coloured points, flyTo, "Open the city" card, no labels at world scale).
- City (`CityMap.tsx`): full-bleed map, "Change layer" popover, "Open DNA profile" (`dnaOpen` in store, URL `dna=1`).
- Basemap bug fixed: built-in black style + bundled Natural Earth coastlines (`map/basemap.ts`). No network needed.
- tsc and `vite build` pass. Tests NOT re-run after the changes.

## To do, in this order
1. **English everywhere.** Still Italian: AreaInspector, DNAProfile, IndicatorDetail, SourceDrawer, TableView, ComparePanel, DataGapExplorer, ExportPanel, data/format.ts (use en-GB number format), data/release.ts, map/gridLayer.ts, and the JSON texts (manifest disclaimer, indicator names/units in config, legend labels). Update tests.
2. **DNA rows as in the mock-up**: one row per dimension, ticks per indicator (Observed = filled, Proxy = hatched, Missing = dashed), expandable to indicator details. Keep the rule: missing is not zero. Keep the "Illustrative scheme" label on decorative DNA only.
3. **Real data for all 11 cities** (run locally; the sandbox cannot reach Overture/WorldCover/Overpass/Protomaps):
   - `python -m moreless audit`, then `fetch`, `build`, `validate`, `export` per city (check `--help` for the city option).
   - Building footprints → PMTiles (tippecanoe) so the city map can colour footprints by attribute, as in the references.
   - Optional Protomaps basemap: set `VITE_BASEMAP_STYLE_URL`.
   - Never invent values or availability: if a source is missing, publish it as Missing.
4. World→City zoom: tune `flyTo` zoom per city (Rotterdam currently lands on a bare coastline).
5. Screenshots at 1440×900, 1280×800, 768×1024, 390×844.
6. ~~Rename the dossier file~~ Done: the dossier is `DOSSIER.md` in the repo root (was `.md`).
7. Fonts: if the TWK Everett licence files exist, add them via @font-face; the stack already tries it first.
