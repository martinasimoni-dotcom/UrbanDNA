# The Moreless City — Urban DNA

A tool for reading the spatial structure of eleven cities through ten dimensions and seventy indicators.
A React and MapLibre web app on top of a reproducible Python pipeline. Every value carries its
evidence (Observed, Proxy or Missing) and every gap carries its reason: **missing is never zero**.

Cities: Rotterdam, Barcelona, Kraków, São Paulo, Singapore, Tirana, Skopje, Zagreb, Bogotá, Nairobi, Jakarta.
Dimensions: Morphology, Green and Blue, Urban Climate, Walkability, Transit Access, Daily Amenities, Housing,
Affordability, Social Inclusion, Public Realm.

A thesis project (architecture, deadline 14 December 2026). The full specification is [`DOSSIER.md`](DOSSIER.md)
(in Italian); the method is in [`docs/methodology.md`](docs/methodology.md).

## What the app shows

Landing → **World** (eleven clickable points) → **City** (map at the centre, the DNA panel opens only on request) →
**Data** view (coverage, sources, progress, compare, export) and a **Method** dialog.

- **Observed / Proxy / Missing** are always told apart. Satellite classifications are Proxy.
- The **DNA profile** is one row per dimension with one tick per indicator: filled = Observed, hatched = Proxy,
  open ring over a broken line = Planned, broken line = Not available. *Planned* means a source is identified and the
  indicator is in the work plan; nothing is computed and no date is promised.
- The drawing on the landing page is decorative and labelled "Illustrative scheme".

## Status

See [`docs/STATUS.md`](docs/STATUS.md) for the current numbers, and [`docs/INDICATOR_PLAN.md`](docs/INDICATOR_PLAN.md)
for what the open sources can and cannot give. In short: four indicators (G01, G02, G03, G06, from ESA WorldCover 2021) are computed
for all eleven cities on a 250 m grid; everything else is Planned or Not available, with the reason written.

## Run it

Requirements: Node 20+, Python 3.12+ (3.14 tested).

```bash
# 1. Python side
pip install -e ".[dev]"
pip install rasterio scipy            # rasterio is needed by `build`; scipy is optional and faster

# 2. Data and basemaps (about 1.6 GB of downloads the first time, see below)
cd pipeline
python -m moreless regenerate --release draft

# 3. The app
cd ../apps/web
npm install
npm run dev                            # http://localhost:5173
```

The app reads the release as static files: without step 2 it shows a loading error, kept distinct from "no data".

### Regenerating the data

The generated data and the basemaps are **not in git** and not in Git LFS. One command rebuilds them
(from `pipeline/`): `python -m moreless regenerate --release draft`. In order, stopping at the first failure:

1. the official perimeter of Rotterdam (CBS and Kadaster, 108.7 MB);
2. the OpenStreetMap perimeters of the other ten cities (about 1.3 MB, one request per second);
3. the WorldCover tiles (14 tiles, 992.8 MB), one at a time, each checked against the bucket listing;
4. the basemaps (see below);
5. G01, G02, G03 and G06 for every city;
6. the atomic export to `apps/web/public/data/releases/`, and validation.

Downloaded files stay in `data/raw/` as an immutable cache with hashes, so a second run downloads nothing it already has.
`--no-fetch` skips steps 1–4. On Windows, stop the dev server before exporting: it holds `apps/web/public/` open.

### Regenerating the basemaps

One PMTiles file per city (481 MB in all) and one world file at zoom 0–6 (45 MB) are cut from a **pinned** Protomaps daily build
with `pmtiles extract`, which transfers only the byte ranges it needs:

```bash
cd pipeline
python -m moreless basemap
```

The `pmtiles` tool (go-pmtiles) is not downloaded by the pipeline: put the Windows, macOS or Linux binary from
<https://github.com/protomaps/go-pmtiles/releases> in `tools/pmtiles/` (or on the PATH). The files land in `apps/web/public/basemap/`.
The build used, with each file's hash, is recorded in `data/raw/basemap-extracts.json` and in [`docs/SOURCES_LOG.md`](docs/SOURCES_LOG.md).

### Deploying

The site is <https://morelessdna.netlify.app> (Netlify, team `martina-simoni`). It is published **from the command line, from the built
folder**, because the generated data and the basemaps are not in git and a build started by Netlify from the repository would not have them.
`netlify.toml` makes every Git-triggered build exit as "nothing to build" (it shows as a cancelled build in the deploy list: that is expected).

One command, from the repository root:

```bash
node scripts/deploy.mjs              # same as `npm run deploy` inside apps/web
```

It checks that the release data exists (`apps/web/public/data/releases/active.json`), that the Netlify CLI is installed and logged in,
then runs the typecheck, the tests and the build, and publishes `apps/web/dist` to production on the site `morelessdna`
(`netlify deploy --prod --dir apps/web/dist --no-build`). It stops at the first failure and never touches a token.

Steps to launch it:

1. If the data is missing or stale: `cd pipeline && python -m moreless export --release draft`. **Stop the dev server first**: on Windows it
   holds `apps/web/public/` open and blocks the export.
2. Once, if you are not logged in: `netlify login` and authorise in the browser (no token is pasted or committed).
3. `node scripts/deploy.mjs --dry-run` prints every step and runs only the read-only checks: nothing is built or published.
4. `node scripts/deploy.mjs` deploys. `node scripts/deploy.mjs --draft` publishes a preview URL instead of production.

To use another Netlify site, set `NETLIFY_SITE_ID` for that command.

`netlify sites:list` shows the site id (it is written in `scripts/deploy.mjs`). The `dist` folder is about 573 MB; the largest file is the São Paulo basemap (107 MB), and
Netlify serves it with HTTP Range requests (`206 Partial Content`), which PMTiles needs. The Free plan has a monthly credit allowance
(bandwidth 20 credits per GB, 15 credits per production deploy): check <https://www.netlify.com/pricing/> before deploying often.

### Checks

```bash
python -m pytest tests                                   # pipeline, from the repository root
cd apps/web && npx tsc --noEmit && npm run build && npx vitest run
```

## Repository layout

| Path | What |
|---|---|
| `apps/web/` | the web app (React, TypeScript, Vite, MapLibre) |
| `pipeline/moreless/` | acquisition, computation, export and validation |
| `config/` | cities, indicators, sources, plan status, official areas (all the data the app and the pipeline are driven by) |
| `schemas/` | JSON Schema of the data contract |
| `docs/` | method, source log, status, indicator plan, hand-off |
| `data/` | downloads and intermediate files (not in git) |

## Licences and attribution

The app credits its sources on the map and in the Method dialog. Each source, with the exact URL, date, size and hash, is in
[`docs/SOURCES_LOG.md`](docs/SOURCES_LOG.md).

| Source | Licence | Credit shown |
|---|---|---|
| ESA WorldCover 2021 v200 | CC BY 4.0 | © ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium |
| CBS and Kadaster, Wijk- en Buurtkaart 2024 v2 | publication allowed citing CBS and Kadaster | Wijk- en Buurtkaart 2024 v2 © CBS en Kadaster |
| OpenStreetMap (perimeters of ten cities, and the basemap) | ODbL 1.0, share-alike | © OpenStreetMap contributors |
| Protomaps basemap (OpenStreetMap data as an ODbL Produced Work) | BSD and ODbL | Protomaps © OpenStreetMap |
| GHS-POP R2023A (population, downloaded, not yet in the release) | CC BY 4.0 | cite Pesaresi et al. (2024), https://doi.org/10.1080/17538947.2024.2390454 |

Whether a published grid derived from ODbL data is a derivative database is an open question with the project's supervisor.
**Code licence: not chosen yet.** No licence file is present, so all rights are reserved until one is added.

## Working rules

[`CLAUDE.md`](CLAUDE.md) holds the working rules of the project (English interface, never invent data, show every download
first, no push to `main` without asking). [`docs/HANDOFF.md`](docs/HANDOFF.md) is the hand-off note.
