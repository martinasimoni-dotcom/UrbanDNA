# Hand-off — branch `ui-v2`

Deadline: **14 December 2026**; data close on **9 December**. Read this after `CLAUDE.md`, then `DOSSIER.md`.

## Where things are
- **App** (`apps/web`): black theme; Landing → World (11 points, zoom to the city's own extent, "Open the city") → City (vector basemap per
  city, grid of 250 m cells, boundary with a halo, compact legend) → DNA profile on request (one row per dimension, one tick per
  indicator: Observed filled, Proxy hatched, Planned ring over a broken line, Not available broken line) → Data view → Method dialog.
  Everything is in English.
- **Pipeline** (`pipeline/moreless`): `python -m moreless regenerate --release draft` rebuilds everything that is not in git.
  `python -m moreless basemap` cuts the PMTiles basemaps from a pinned Protomaps build.
- **Data computed**: G01, G02, G03, G06 for the 11 cities (ESA WorldCover 2021, Proxy). Population (GHS-POP 2020) is computed per cell in
  `data/processed/support/` but not yet exported to the release.
- **Plan**: `docs/INDICATOR_PLAN.md` (what open sources can give, tiers 1–3), `config/plan_status.yml` (Planned / Not available per indicator).
- **Sources**: every download is in `docs/SOURCES_LOG.md` with URL, date, size and hash. Show URL, size and licence and get approval
  before any download.

## Next, in order
1. Landsat surface temperature by window reads, starting from Singapore (plan in `docs/INDICATOR_PLAN.md` §6.2).
2. Copernicus DEM (read the full licence first), then OpenStreetMap extracts and the street-network indicators.
3. Export the population layer to the release and the Data view, labelled as a support layer.
4. GHS-BUILT (M03, M04 and the two scenarios with their own names), then tier 2 if there is time.
5. ERA5-Land and Infrared.city wait for the owner's accounts and, for Infrared.city, written permission to publish.

## Things to know
- Missing is not zero. Satellite classifications are Proxy. The decorative DNA is labelled "Illustrative scheme"; the rows are real data.
- The dev server blocks `export` on Windows: stop it first.
- Fonts: if the TWK Everett licence files exist, add them with `@font-face`; the stack already tries it first, with Hanken Grotesk as fallback.
