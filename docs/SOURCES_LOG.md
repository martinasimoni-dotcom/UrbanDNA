# Sources log

What was actually downloaded, from where, under which licence, when, how big, and
for which city. Updated at the end of every work step; the newest step is at the
bottom of the change history.

How to read it:

- **Downloaded** means the bytes are in `data/raw/` with a SHA-256. Nothing else
  counts as a source for a published number.
- **Consulted** means a page or a metadata endpoint was read to take a decision.
  No dataset was kept.
- **Planned** means identified and costed but not downloaded, waiting for approval.
- Dates are UTC. Sizes are bytes as served, shown in MB (1 MB = 1,000,000 bytes).
- "Licence (read)" gives the wording found on the producer's page and the day it
  was read. Where the licence was only taken from the project dossier, it says so.

Last updated: 2026-11-25 · step: city perimeters from OpenStreetMap

---

## 1. Downloaded

### 1.1 CBS and Kadaster — Wijk- en Buurtkaart 2024 v2

| | |
|---|---|
| City | Rotterdam |
| Used for | Administrative boundary (`gemeenten`, code GM0599) and official areas for the land-area control |
| Exact URL | https://geodata.cbs.nl/files/Wijkenbuurtkaart/WijkBuurtkaart_2024_v2.zip |
| Resolved from | https://www.cbs.nl/nl-nl/dossier/nederland-regionaal/geografische-data/wijk-en-buurtkaart-2024 |
| Licence (read) | "Publication of digital geometry is permitted provided CBS and Kadaster are cited as sources." Read on the CBS page at download time, 2026-11-24 |
| Attribution | Wijk- en Buurtkaart 2024 v2 © CBS en Kadaster |
| Downloaded | 2026-11-24T00:07:47Z |
| Size | 108,735,177 bytes (108.7 MB) |
| SHA-256 | `9e8b668154310081616fa721af1f338e05f3b44a62bd570031e70bba66439845` |
| Stored at | `data/raw/src-L17-cbs-wijkbuurtkaart-2024/` |
| Nature | Observed (official boundary published by the producer) |

### 1.2 ESA WorldCover 2021 v200 — tile N51E003

| | |
|---|---|
| City | Rotterdam |
| Used for | G01, G02, G03, G06 (land-cover indicators) |
| Exact URL | https://esa-worldcover.s3.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N51E003_Map.tif |
| Resolved from | Bucket listing (1.3), not built from a naming convention |
| Licence (read) | "The ESA WorldCover product is provided free of charge, without restriction of use." Creative Commons Attribution 4.0 International. Read on https://esa-worldcover.org/en/data-access, 2026-11-25 |
| Attribution required | © ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium |
| Downloaded | 2026-11-24T00:15:05Z |
| Size | 54,556,617 bytes (54.6 MB) |
| SHA-256 | `33190aed23427fede8bcb6b99d70aa423ba718644cf2c07453cb6ce09ff08464` |
| Stored at | `data/raw/src-G02-worldcover/tiles/` |
| Nature | Proxy (satellite classification) |

### 1.3 ESA WorldCover — bucket listing (index of tile names)

| | |
|---|---|
| City | All (used to resolve tile URLs) |
| Exact URL | https://esa-worldcover.s3.amazonaws.com/?list-type=2&prefix=v200/2021/map/&max-keys=1000 (3 pages, followed with `continuation-token`) |
| Licence | Same product as 1.2 |
| Cached | 2026-11-24T00:14:41Z |
| Size | 206,846 bytes (0.2 MB) as cached JSON; 2,651 tiles listed |
| Stored at | `data/interim/src-G02-worldcover/tile-listing.json` |

### 1.4 OpenStreetMap administrative relations — perimeters of ten cities

| | |
|---|---|
| Cities | Barcelona, Kraków, São Paulo, Singapore, Tirana, Skopje, Zagreb, Bogotá, Nairobi, Jakarta |
| Used for | City perimeter and analysis area (Rotterdam keeps the official CBS boundary, 1.1) |
| Source | OpenStreetMap contributors, geometry served by Nominatim, version and timestamp from the OpenStreetMap API |
| Licence (read) | ODbL 1.0. On https://www.openstreetmap.org/copyright, read 2026-11-25: "You are free to copy, distribute, transmit and adapt our data, as long as you credit OpenStreetMap and its contributors. If you alter or build upon our data, you may distribute the result only under the same license." Nominatim's own response states: "Data © OpenStreetMap contributors, ODbL 1.0. http://osm.org/copyright" |
| Attribution | © OpenStreetMap contributors |
| Nature | Proxy: community-mapped, not the official producer |
| Downloaded | 2026-11-25, between 20:25:19Z and 20:25:41Z. 22 files, 1,264,292 bytes (1.26 MB) in total |
| Rate limit | At least 1.1 s between two requests to the same host, enforced in code and covered by a test. Request times were not logged, so this cannot be proved from the files |
| User-Agent | `MorelessCity/1.0 (urban-indicators thesis project; open-data lookups)`. No personal contact is included |
| Selection | Relation chosen by `admin_level` and confirmed against the relation's own `admin_level` and `wikidata` tags read from the API, not by name. Bogotá is the exception chosen by the project owner: the urban part (7426387) is the analysis perimeter and the Distrito Capital (12893646) is kept as the administrative perimeter |
| Stored at | `data/raw/src-G10-osm-admin-boundaries/boundaries/`, with SHA-256 in the `.meta.json` beside each file |
| Privacy | The API files contain the editing user's name and id. They stay in the local raw cache and are not published or copied elsewhere |

| City | Role | OSM relation | Level | Version | Last edit (UTC) | Downloaded (UTC) | Geometry KB | Version KB |
|---|---|---|---|---|---|---|---|---|
| Barcelona | analysis | 347950 | 8 | 126 | 2026-10-10T15:04:50Z | 2026-11-25T20:25:30Z | 47.5 | 8.6 |
| Kraków | analysis | 2768921 | 7 | 112 | 2025-11-23T22:06:07Z | 2026-11-25T20:25:31Z | 136.2 | 8.1 |
| São Paulo | analysis | 298285 | 8 | 148 | 2026-10-14T22:24:06Z | 2026-11-25T20:25:33Z | 198.8 | 14.8 |
| Singapore | analysis | 536780 | 2 | 78 | 2026-04-30T16:03:25Z | 2026-11-25T20:25:33Z | 6.9 | 8.2 |
| Tirana | analysis | 1250113 | 7 | 31 | 2026-10-22T18:29:34Z | 2026-11-25T20:25:34Z | 57.0 | 3.6 |
| Skopje | analysis | 2439740 | 6 | 65 | 2025-03-07T11:02:56Z | 2026-11-25T20:25:36Z | 63.8 | 5.1 |
| Zagreb | analysis | 226224 | 4 | 144 | 2026-07-17T15:25:24Z | 2026-11-25T20:25:19Z | 99.7 | 10.7 |
| Bogotá | analysis | 7426387 | 7 | 128 | 2026-10-23T20:26:29Z | 2026-11-25T20:25:37Z | 197.6 | 7.7 |
| Bogotá | administrative | 12893646 | 4 | 46 | 2026-09-01T01:51:53Z | 2026-11-25T20:25:38Z | 243.2 | 6.8 |
| Nairobi | analysis | 3492709 | 4 | 56 | 2026-08-31T04:05:47Z | 2026-11-25T20:25:39Z | 45.5 | 4.5 |
| Jakarta | analysis | 6362934 | 4 | 102 | 2026-06-26T08:01:17Z | 2026-11-25T20:25:41Z | 77.3 | 12.8 |

Exact URLs:

```
Barcelona (analysis, relation 347950, version 126)
  geometry: https://nominatim.openstreetmap.org/lookup?osm_ids=R347950&format=geojson&polygon_geojson=1&extratags=1&addressdetails=0
  version:  https://api.openstreetmap.org/api/0.6/relation/347950.json
Kraków (analysis, relation 2768921, version 112)
  geometry: https://nominatim.openstreetmap.org/lookup?osm_ids=R2768921&format=geojson&polygon_geojson=1&extratags=1&addressdetails=0
  version:  https://api.openstreetmap.org/api/0.6/relation/2768921.json
São Paulo (analysis, relation 298285, version 148)
  geometry: https://nominatim.openstreetmap.org/lookup?osm_ids=R298285&format=geojson&polygon_geojson=1&extratags=1&addressdetails=0
  version:  https://api.openstreetmap.org/api/0.6/relation/298285.json
Singapore (analysis, relation 536780, version 78)
  geometry: https://nominatim.openstreetmap.org/lookup?osm_ids=R536780&format=geojson&polygon_geojson=1&extratags=1&addressdetails=0
  version:  https://api.openstreetmap.org/api/0.6/relation/536780.json
Tirana (analysis, relation 1250113, version 31)
  geometry: https://nominatim.openstreetmap.org/lookup?osm_ids=R1250113&format=geojson&polygon_geojson=1&extratags=1&addressdetails=0
  version:  https://api.openstreetmap.org/api/0.6/relation/1250113.json
Skopje (analysis, relation 2439740, version 65)
  geometry: https://nominatim.openstreetmap.org/lookup?osm_ids=R2439740&format=geojson&polygon_geojson=1&extratags=1&addressdetails=0
  version:  https://api.openstreetmap.org/api/0.6/relation/2439740.json
Zagreb (analysis, relation 226224, version 144)
  geometry: https://nominatim.openstreetmap.org/lookup?osm_ids=R226224&format=geojson&polygon_geojson=1&extratags=1&addressdetails=0
  version:  https://api.openstreetmap.org/api/0.6/relation/226224.json
Bogotá (analysis, relation 7426387, version 128)
  geometry: https://nominatim.openstreetmap.org/lookup?osm_ids=R7426387&format=geojson&polygon_geojson=1&extratags=1&addressdetails=0
  version:  https://api.openstreetmap.org/api/0.6/relation/7426387.json
Bogotá (administrative, relation 12893646, version 46)
  geometry: https://nominatim.openstreetmap.org/lookup?osm_ids=R12893646&format=geojson&polygon_geojson=1&extratags=1&addressdetails=0
  version:  https://api.openstreetmap.org/api/0.6/relation/12893646.json
Nairobi (analysis, relation 3492709, version 56)
  geometry: https://nominatim.openstreetmap.org/lookup?osm_ids=R3492709&format=geojson&polygon_geojson=1&extratags=1&addressdetails=0
  version:  https://api.openstreetmap.org/api/0.6/relation/3492709.json
Jakarta (analysis, relation 6362934, version 102)
  geometry: https://nominatim.openstreetmap.org/lookup?osm_ids=R6362934&format=geojson&polygon_geojson=1&extratags=1&addressdetails=0
  version:  https://api.openstreetmap.org/api/0.6/relation/6362934.json
```

---

## 2. Consulted, no data kept (2026-11-25)

These were read to take the perimeter and population decisions. They are listed so
the reasoning can be checked, not because any number depends on them.

| What | URL | What it settled |
|---|---|---|
| GADM licence | https://gadm.org/license.html | "Redistribution or commercial use is not allowed without prior permission." Excluded: drawing the boundary on a public map redistributes the geometry |
| OpenStreetMap copyright | https://www.openstreetmap.org/copyright | ODbL. Credit OpenStreetMap and its contributors; "if you alter or build upon our data, you may distribute the result only under the same license" |
| geoBoundaries site and licence | https://www.geoboundaries.org/ | gbOpen under CC BY 4.0 / ODbL, attribution required, "check source and licence records" per boundary |
| geoBoundaries API (metadata only, 10 countries × ADM0–5) | https://www.geoboundaries.org/api/current/gbOpen/{ISO3}/{ADM}/ | Per-layer source and licence. Evidence is uneven (see `docs/methodology.md`) |
| GHSL dataset catalogue | https://human-settlement.emergency.copernicus.eu/datasets.php | Location of the GHS-POP product page |
| GHS-POP product page and datasheet | https://human-settlement.emergency.copernicus.eu/ghs_pop2023.php and `…/data/ghs_pop2023.json` | Epochs, resolutions, CRS, NoData −200, method |
| GHSL download wizard config | `…/script/dldWizardCfg.js` | Wizard default epoch is 2025, a projection |
| ESA WorldCover data access | https://esa-worldcover.org/en/data-access | Licence and required attribution text (see 1.2) |
| Nominatim searches (metadata only, 1 request per second) | https://nominatim.openstreetmap.org/search | Resolved the OSM relation of each city and its `admin_level` |

---

## 3. Planned, not downloaded — waiting for approval

### 3.1 ESA WorldCover 2021 v200 tiles for the other ten cities (final set)

Licence as in 1.2 (CC BY 4.0, with the required attribution text). The set was
recomputed from the real perimeters with the same function the adapter uses. Every
URL was resolved from the bucket listing and answered HTTP 200 to a HEAD request.
Rotterdam's tile N51E003 is already downloaded (1.2).

| Tile | City | Size | URL |
|---|---|---|---|
| N00E102 | Singapore | 36.5 MB | https://esa-worldcover.s3.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N00E102_Map.tif |
| N03W075 | Bogotá | 96.3 MB | https://esa-worldcover.s3.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N03W075_Map.tif |
| N39E000 | Barcelona | 54.2 MB | https://esa-worldcover.s3.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N39E000_Map.tif |
| N39E018 | Tirana | 60.1 MB | https://esa-worldcover.s3.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N39E018_Map.tif |
| N39E021 | Skopje | 87.4 MB | https://esa-worldcover.s3.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N39E021_Map.tif |
| N42E021 | Skopje | 84.6 MB | https://esa-worldcover.s3.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N42E021_Map.tif |
| N45E015 | Zagreb | 88.9 MB | https://esa-worldcover.s3.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N45E015_Map.tif |
| N48E018 | Kraków | 96.4 MB | https://esa-worldcover.s3.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N48E018_Map.tif |
| S03E036 | Nairobi | 135.2 MB | https://esa-worldcover.s3.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_S03E036_Map.tif |
| S06E105 | Jakarta | 36.0 MB | https://esa-worldcover.s3.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_S06E105_Map.tif |
| S09E105 | Jakarta | 35.6 MB | https://esa-worldcover.s3.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_S09E105_Map.tif |
| S24W048 | São Paulo | 121.4 MB | https://esa-worldcover.s3.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_S24W048_Map.tif |
| S27W048 | São Paulo | 5.6 MB | https://esa-worldcover.s3.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_S27W048_Map.tif |

Total: 13 tiles, 938.2 MB (938,238,531 bytes).

### 3.2 GHS-POP R2023A, epoch 2020, 100 m, World Mollweide (EPSG:54009)

Chosen, not yet downloaded. The file URLs are produced by the GHSL tile selector
and are not resolved yet; they will be resolved from the page's own scripts and
shown here with size and licence before any download.

---

## Change history

- 2026-11-25 — Created. Logged the two downloads made so far (Rotterdam boundary,
  Rotterdam WorldCover tile) and the bucket listing; recorded the sources read for
  the perimeter and population decisions; listed the planned perimeter and
  WorldCover downloads with sizes.
- 2026-11-25 — No new download. Map and manifest credits now come from each
  source's own `attribution_text` in `config/sources.yml` instead of internal source
  ids; added the ESA-required wording for WorldCover. The boundary file written for
  Rotterdam carries its producer, licence and attribution.
- 2026-11-25 — Downloaded the OpenStreetMap perimeters of ten cities (1.4): 22 files,
  1.26 MB. Recomputed the WorldCover tile set from the real perimeters: 13 tiles to
  download, 938.2 MB. São Paulo needs one more tile than estimated (S27W048).
- 2026-11-25 — Incident, undone. A test that assumed Nairobi had no perimeter kept
  running after Nairobi's perimeter was acquired, and downloaded tile S03E036
  (135,162,419 bytes, sha256 `89db764127e7d49d00247ae92a76e3f2d6147df41f7058653ba9882700cbf31d`)
  at 2026-11-25T20:27:39Z, before approval. The file was removed the same day. Tests can no
  longer reach the network (`tests/conftest.py`) and no longer read the real `data/` folders.
