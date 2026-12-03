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

Last updated: 2026-11-25 · step: per-city cell rule, known limits, data out of git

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

### 1.3 ESA WorldCover — bucket listing (index of tile names, sizes and ETags)

| | |
|---|---|
| City | All (used to resolve tile URLs and to verify downloads) |
| Exact URL | https://esa-worldcover.s3.amazonaws.com/?list-type=2&prefix=v200/2021/map/&max-keys=1000 (3 pages, followed with `continuation-token`) |
| Licence | Same product as 1.2 |
| Fetched | 2026-11-24T00:14:41Z (names only), and again 2026-11-25T20:39:19Z with size and ETag per tile |
| Size | 611,428 bytes (0.6 MB) as cached JSON; 2,651 tiles listed |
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

### 1.5 ESA WorldCover 2021 v200 — tiles for all eleven cities (verified against the listing)

| | |
|---|---|
| Cities | All eleven (tile to city mapping in the table) |
| Used for | G01, G02, G03, G06 (land-cover indicators) |
| Licence (read) | "The ESA WorldCover product is provided free of charge, without restriction of use." Creative Commons Attribution 4.0 International. Read on https://esa-worldcover.org/en/data-access, 2026-11-25 |
| Attribution required | © ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium |
| How | One tile at a time, in city order, stopping at the first failure. Each file was compared with the size and ETag in the bucket listing. 13 of the 14 files were downloaded on 2026-11-25; N51E003 was already in the cache from 2026-11-24 and was checked again. All 14 passed |
| ETag check | The listing's ETags are multipart. They were reproduced from the downloaded bytes as the MD5 of the MD5 of each 8 MiB part, which matches the listing exactly. S27W048 is a single-part file and matched by plain MD5 |
| Stored at | `data/raw/src-G02-worldcover/tiles/`, each with a `.meta.json` and a `.verify.json` beside it |
| Nature | Proxy (satellite classification) |
| Total | 14 tiles, 992,795,148 bytes (992.8 MB) |

| Tile | City | Downloaded (UTC) | Size (bytes) | MB | ETag check | SHA-256 |
|---|---|---|---|---|---|---|
| N51E003 | Rotterdam | 2026-11-24T00:15:05Z | 54,556,617 | 54.6 | ok, multipart md5, 8 MiB parts | `33190aed23427fede8bcb6b99d70aa423ba718644cf2c07453cb6ce09ff08464` |
| N39E000 | Barcelona | 2026-11-25T20:39:57Z | 54,214,296 | 54.2 | ok, multipart md5, 8 MiB parts | `6e30666f95174faebf25815f76634300eeb53c805ac1f300a31f58bee871dca3` |
| N48E018 | Kraków | 2026-11-25T20:40:00Z | 96,378,981 | 96.4 | ok, multipart md5, 8 MiB parts | `505f9390aa5a21ea47aa5cfa101fe0578407535355628fa8ce05c959d87191e7` |
| S24W048 | São Paulo | 2026-11-25T20:40:05Z | 121,365,788 | 121.4 | ok, multipart md5, 8 MiB parts | `6ae0e5a620216c30dab28ffd1f4b35321b5ce0462cc72e1056174e0460c6a7d2` |
| S27W048 | São Paulo | 2026-11-25T20:40:06Z | 5,579,591 | 5.6 | ok, md5 | `01428e8b5b1207d6f33f31cc794124a277ec97e3e6eb98542271f7e358904a90` |
| N00E102 | Singapore | 2026-11-25T20:40:08Z | 36,505,930 | 36.5 | ok, multipart md5, 8 MiB parts | `24f5c220bc195e2d9e136666901cafad26b8e16790ac19a9a6d7016199c1bfdf` |
| N39E018 | Tirana | 2026-11-25T20:40:10Z | 60,148,624 | 60.1 | ok, multipart md5, 8 MiB parts | `221cd99d48e0066bae1df97c3221f2fa6e02fc3e38122d8aedb9726dc20915cf` |
| N39E021 | Skopje | 2026-11-25T20:40:13Z | 87,399,010 | 87.4 | ok, multipart md5, 8 MiB parts | `ab3f8cd2b984deb530e53100ab97ec7e4801e3a3b96ebb3bb764332bb64fcf30` |
| N42E021 | Skopje | 2026-11-25T20:40:16Z | 84,628,979 | 84.6 | ok, multipart md5, 8 MiB parts | `abd79b6b7ded84268d43cf5fcd320e391397415c5983a677db64578efa76aa6b` |
| N45E015 | Zagreb | 2026-11-25T20:40:21Z | 88,855,733 | 88.9 | ok, multipart md5, 8 MiB parts | `f4284dd04d616aafa0f33ac33c5e7220f174a9a48fcf859ec44570c8fc630155` |
| N03W075 | Bogotá | 2026-11-25T20:40:25Z | 96,344,211 | 96.3 | ok, multipart md5, 8 MiB parts | `4d3c47c38880aec393cd9a994458f408ce48e5c6a7280d7dba731791dbf0eeb7` |
| S03E036 | Nairobi | 2026-11-25T20:40:30Z | 135,162,419 | 135.2 | ok, multipart md5, 8 MiB parts | `89db764127e7d49d00247ae92a76e3f2d6147df41f7058653ba9882700cbf31d` |
| S06E105 | Jakarta | 2026-11-25T20:40:32Z | 36,008,558 | 36.0 | ok, multipart md5, 8 MiB parts | `1e4ed09caa49f02b6888292b41e21cbf73cccaf8df77109062921c6f91de012a` |
| S09E105 | Jakarta | 2026-11-25T20:40:35Z | 35,646,411 | 35.6 | ok, multipart md5, 8 MiB parts | `2578bd221a6817c939222c5e1cc1727f994f675483d3579c057d1e4ccb642f39` |

Exact URLs:

```
N51E003 (Rotterdam), 54,556,617 bytes
  https://esa-worldcover.s3.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N51E003_Map.tif
N39E000 (Barcelona), 54,214,296 bytes
  https://esa-worldcover.s3.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N39E000_Map.tif
N48E018 (Kraków), 96,378,981 bytes
  https://esa-worldcover.s3.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N48E018_Map.tif
S24W048 (São Paulo), 121,365,788 bytes
  https://esa-worldcover.s3.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_S24W048_Map.tif
S27W048 (São Paulo), 5,579,591 bytes
  https://esa-worldcover.s3.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_S27W048_Map.tif
N00E102 (Singapore), 36,505,930 bytes
  https://esa-worldcover.s3.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N00E102_Map.tif
N39E018 (Tirana), 60,148,624 bytes
  https://esa-worldcover.s3.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N39E018_Map.tif
N39E021 (Skopje), 87,399,010 bytes
  https://esa-worldcover.s3.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N39E021_Map.tif
N42E021 (Skopje), 84,628,979 bytes
  https://esa-worldcover.s3.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N42E021_Map.tif
N45E015 (Zagreb), 88,855,733 bytes
  https://esa-worldcover.s3.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N45E015_Map.tif
N03W075 (Bogotá), 96,344,211 bytes
  https://esa-worldcover.s3.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N03W075_Map.tif
S03E036 (Nairobi), 135,162,419 bytes
  https://esa-worldcover.s3.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_S03E036_Map.tif
S06E105 (Jakarta), 36,008,558 bytes
  https://esa-worldcover.s3.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_S06E105_Map.tif
S09E105 (Jakarta), 35,646,411 bytes
  https://esa-worldcover.s3.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_S09E105_Map.tif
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

### 2.1 Official areas read for the comparison with the derived areas

Only figures read on an official page are listed. A dash means nothing usable was found.

| City | Value | Where it was read | What it says |
|---|---|---|---|
| Rotterdam | land 218.42 km², total 324.14 km² | CBS Wijk- en Buurtkaart 2024 v2 (1.1) | `oppervlakte_land_in_ha` 21842 and `oppervlakte_totaal_in_ha` 32414 |
| Barcelona | 101.35 km² | Idescat, "El municipi en xifres", `https://api.idescat.cat/emex/v1/dades.json?id=080193&lang=en` | "Surface area", km², value `101.35,145.75,32107.98` for the municipality, its comarca and Catalonia. The response names municipality 080193 as Barcelona. No reference year in the field |
| São Paulo | total 1,523.3 km² | IBGE SIDRA, `https://apisidra.ibge.gov.br/values/t/1301/n6/3550308/v/615/p/all` | "Área total das unidades territoriais", 1523.3, Quilômetros quadrados, year 2010 |
| Singapore | land 744.3 km² (Dec 2025) | SingStat Table Builder, `https://tablebuilder.singstat.gov.sg/api/table/tabledata/M890151` | "Total Land Area", square kilometre: 735.2 (2023), 735.7 (2024), 744.3 (2025), as at December. Footnote: "From 2002 onwards, data are based on land owned parcels" |
| Zagreb | 641.22 km² (2025) | City of Zagreb, one-page "Ključni podaci o Gradu Zagrebu" sheet (October 2026), listed on https://www.zagreb.hr/statistika/30 | "POVRŠINA, km2 641,22 2025." The PDF was saved by the fetch tool during a read; its URL is as reported by that read |

Tried, nothing usable:

- Kraków: Statistics Poland (GUS) Local Data Bank resolved the units (powiat m. Kraków
  `011212161000`, Kraków `011212161011`) but the area variable was not identified; the city
  pages carry no area.
- Tirana: tirana.al and instat.gov.al pages read, no area figure.
- Skopje: the City of Skopje site says "Скопје е распространет на 1818 км2" without naming the
  unit or a year. The perimeter used here measures 571.78 km², so the figure belongs to a
  different unit and is not used.
- Bogotá: sdp.gov.co refused the connection, datosabiertos.bogota.gov.co returned HTTP 500,
  dane.gov.co carries no area figure.
- Nairobi: knbs.or.ke and nairobi.go.ke fail the TLS certificate check, opendata.go.ke refuses
  the connection.
- Jakarta: BPS pages return HTTP 403, jakarta.go.id shows no province total.

---

## 3. Support layers

### 3.1 GHS-POP R2023A, epoch 2020, 100 m (downloaded 2026-11-26)

- **Product:** GHS-POP R2023A, epoch 2020, 100 m, Mollweide (ESRI:54009), V1-0. Support layer, not an indicator.
- **Licence:** CC BY 4.0 (`copyright.txt` in the publisher's folder: "Any copyright and/or sui generis right on the dataset is licensed under the Creative Commons Attribution 4.0 International (CC BY 4.0) licence"). Citation required: Pesaresi et al. (2024), *International Journal of Digital Earth* 17(1), https://doi.org/10.1080/17538947.2024.2390454. The product's own DOI was not obtained (the JRC catalogue rejected the request).
- **Folder:** https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_POP_GLOBE_R2023A/GHS_POP_E2020_GLOBE_R2023A_54009_100/V1-0/tiles/ (file names read from the open listing, not built)
- **Verification:** each file's byte count equals the HTTP `Content-Length` shown to the project owner before the download; the tile grid (1,000 km tiles) was checked against each raster's own bounds, which contain every city's perimeter.
- **Total:** 329,421,882 bytes (329.4 MB), 9 files, downloaded one at a time.

| File | Bytes | SHA-256 | Date | Cities |
|---|---|---|---|---|
| GHS_POP_E2020_GLOBE_R2023A_54009_100_V1_0_R3_C19.zip | 41,019,822 | `785a294a48d12f9dc12057d0a3544bdec55b4d89be893720636caa8531ae34a9` | 2026-11-25 | Rotterdam |
| GHS_POP_E2020_GLOBE_R2023A_54009_100_V1_0_R4_C20.zip | 71,238,402 | `200057fa8efc334e633a94971192c97b2318996b35a84cfe8fe652cdb170ba7a` | 2026-11-25 | Kraków, Zagreb, Skopje |
| GHS_POP_E2020_GLOBE_R2023A_54009_100_V1_0_R5_C19.zip | 29,748,642 | `5786c04b5788c595f20495215998699237820846b0b2aeba7ab601aa23d24f46` | 2026-11-25 | Barcelona |
| GHS_POP_E2020_GLOBE_R2023A_54009_100_V1_0_R5_C20.zip | 22,617,338 | `32eda4eb1496f6ca1df33347a77ac5f673595f33075a488dba050fd22dd32347` | 2026-11-25 | Tirana |
| GHS_POP_E2020_GLOBE_R2023A_54009_100_V1_0_R9_C11.zip | 14,937,983 | `413e24ab2d774facb95df021f7ec6084a991aecfca55ec2055430e6833cf9f2b` | 2026-11-25 | Bogotá |
| GHS_POP_E2020_GLOBE_R2023A_54009_100_V1_0_R9_C29.zip | 16,395,127 | `3987aa996270c348a1de60650f87e3fa232f89f996520736cfc2b0a16b9d8613` | 2026-11-25 | Singapore |
| GHS_POP_E2020_GLOBE_R2023A_54009_100_V1_0_R10_C22.zip | 71,112,934 | `e15dbf1dfabadf1f7b17f65aaee9e894e3ab17847ce826c4de90436476ba578c` | 2026-11-25 | Nairobi |
| GHS_POP_E2020_GLOBE_R2023A_54009_100_V1_0_R10_C29.zip | 22,109,985 | `3f655bd75691ba4fa743c13a98050a7b4eeb6baa61a6bfa08e3515538f2ed731` | 2026-11-25 | Jakarta |
| GHS_POP_E2020_GLOBE_R2023A_54009_100_V1_0_R12_C14.zip | 40,241,649 | `303cf4a611dbefbd8872a00023aab28ae1c143f0d14553e75d2abeca7877cffd` | 2026-11-25 | São Paulo |

Population per cell is computed from these tiles (`pipeline/moreless/indicators/population.py`): each 100 m pixel
goes to the 250 m cell that holds its centre, and only if the centre is inside the analysis perimeter.


### 3.2 Basemap: Protomaps build 20261127 (downloaded 2026-11-27)

- **What:** the OpenStreetMap basemap packaged by Protomaps (vector tiles, PMTiles). One file per city, cut with `pmtiles extract` from the pinned daily build, zoom 0–15, a box of the perimeter plus 0.03°. Style: the Protomaps `black` flavour, without labels (no remote glyph files, so the city map works offline).
- **Build:** https://build.protomaps.com/20261127.pmtiles — 139,845,132,696 bytes, version 4.15.2, uploaded 2026-11-27T09:04:43Z (from https://build-metadata.protomaps.dev/builds.json, read from the builds page's own script). Only the byte ranges of the eleven boxes were transferred; the build itself was not downloaded.
- **Licence and credit:** the docs say the basemap is "distributed as an Open Database License Produced Work (OpenStreetMap attribution required)"; the project is "released under the BSD and ODbL licenses" (https://docs.protomaps.com/basemaps/downloads, https://docs.protomaps.com/). Credit shown on the city map: "Protomaps © OpenStreetMap".
- **Tool:** go-pmtiles v1.31.2, Windows x86_64 zip, 17,842,310 bytes, SHA-256 `a658baa4d7e55020aef6ca17bd9ff9faa1582671266b36f58c52db0ac8e785a1`, from https://github.com/protomaps/go-pmtiles/releases/download/v1.31.2/go-pmtiles_1.31.2_Windows_x86_64.zip (kept in `tools/`, not in git).
- **Context files (2026-11-28):** one more file per city, `<city>-context.pmtiles`, cut from the same build with a square box around the city (side = 1.3 x the larger side of the perimeter plus 0.06 degrees) to zoom 12 only. Total 80,654,890 bytes (80.7 MB). The city map lays the detailed file (zoom 15) over it, so the window never shows a bare edge where the detailed file ends. Hashes are in `data/raw/basemap-extracts.json`.
- **Files** (`apps/web/public/basemap/`, not in git; rebuilt by `python -m moreless basemap`). Total 481,077,397 bytes (481.1 MB):

| City | Box (W,S,E,N) | Bytes | SHA-256 |
|---|---|---|---|
| rotterdam | `3.9361,51.8078,4.6312,52.0358` | 67,522,021 | `c46f614d9dd6e38e7b2f77370455dd3428d98215095deff845388dc32f162818` |
| barcelona | `2.0241,41.2861,2.2576,41.4982` | 30,320,729 | `c1438a02734d080a18fff2094307391916105a5d447d7cd03b2151aa4687d7bb` |
| krakow | `19.7615,49.9389,20.2491,50.1532` | 43,322,160 | `fd786c79dc77cb5733650528e07afe653bf0bef52474d7928a3b232cfc331568` |
| sao-paulo | `-46.8646,-24.0371,-46.3336,-23.3295` | 106,579,105 | `18328417fa95efd334638e65773b1a08f37ffba632acf817dab32b57f268b775` |
| singapore | `103.5356,1.0966,104.6013,1.5443` | 36,452,050 | `e01a8f19d34db76d0b12f81f5c37a0b08326a56c451beae82094911a148bd451` |
| tirana | `19.5594,41.0839,20.2680,41.5479` | 17,884,307 | `e96452a22f834bf5f8c8a7a1ea9e61fcae623564986151082d4b339a89bc10ed` |
| skopje | `21.1196,41.8643,21.6221,42.1872` | 10,222,983 | `af53cd6bea0dfdb111726852514241393f3d40c487303bccefd9618482ac9376` |
| zagreb | `15.7444,45.5832,16.2689,45.9995` | 37,065,839 | `d24a50ee4b4f7d7fafcb71c393a19d1609e3e0176e082f42d66890a74f0c8775` |
| bogota | `-74.2537,4.4357,-73.9799,4.8632` | 19,937,821 | `15bbccf1022f89ab7b55455556c3bfdc932e966ea6e63947d2aa1e14a026138e` |
| nairobi | `36.6346,-1.4746,37.1349,-1.1308` | 23,688,429 | `32d5f8e9f60130bf3cb637d21e843060297b2b4887a6ce64d68449cad88dcfc1` |
| jakarta | `106.2868,-6.4063,107.0000,-4.9690` | 88,081,953 | `4e5429d2f22717519ae9fc3117293e351bbf7d92a9711a5e7183c2918500024a` |

- **World file:** `world.pmtiles`, the whole world at zoom 0 to 6, **45,140,271 bytes**, SHA-256 `911188cf5d72f13f3b6199cc9ba035c423904c4412216d98beadbe94736302e2` (cut on 2026-11-27 after the owner approved the 45 MB measured by dry run; zoom 0–5 would be about 15 MB and 0–7 about 190 MB). The world view lays the focused city's own file over it.


### 3.3 Landsat Collection 2 Level-2 surface temperature: a probe of two scenes (2026-11-27)

- **Source:** Microsoft Planetary Computer, collection `landsat-c2-l2` (STAC search and anonymous SAS token), reading only the window of each city's perimeter from the cloud-optimised files.
- **Licence:** USGS: "There are no restrictions on the use of Landsat products." Citation: EROS Center (2020), Landsat 8-9 OLI/TIRS Level-2, Collection 2, USGS, https://doi.org/10.5066/P9OGBGM6. Planetary Computer's own collection metadata says "proprietary" with no licence link; the USGS statement is the one used.
- **Read, nothing stored:** `LC09_L2SP_125059_20250706_02_T1` (Singapore, 2025-07-06, scene cloud 5.59%), window 3,730 × 1,428 px (about 21 MB uncompressed for ST_B10 and QA_PIXEL); `LC09_L2SP_122064_20240831_02_T1` (Jakarta, 2024-08-31, scene cloud 0.25%), window 2,426 × 5,070 px (about 49 MB uncompressed). Window reads transfer less than that, since the files are compressed.
- **What it shows:** surface temperature is produced over water as well as land; the missing pixels are fill (outside the scene) and cloud. See `docs/INDICATOR_PLAN.md` §6.2 for the numbers.
- **The rest of the plan (128 scenes) is not read yet.**


### 3.4 GHS-BUILT-S and GHS-BUILT-V R2023A, epoch 2020, 100 m (downloaded 2026-12-01)

- **Licence:** CC BY 4.0 (the GHSL `copyright.txt`); citation Pesaresi et al. (2024), https://doi.org/10.1080/17538947.2024.2390454. Pre-approved by the owner on 2026-12-01.
- **Listings:** https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_BUILT_S_GLOBE_R2023A/GHS_BUILT_S_E2020_GLOBE_R2023A_54009_100/V1-0/tiles/ and the same path for `GHS_BUILT_V`. File names read from the listings; each size checked against the server's `Content-Length`.
- **Total:** 314,996,423 bytes (315.0 MB), 18 files, same tile grid as GHS-POP; cities as for GHS-POP (R4_C20 covers Kraków, Zagreb and Skopje).
- **Used for:** M03 and M04 for the eleven cities, and two support layers with their own names (floor-area ratio, height/3 m scenario; built-up surface share). All Proxy.

| Product | Tile | Bytes | SHA-256 | URL |
|---|---|---|---|---|
| GHS-BUILT-S | R3_C19 | 17,382,451 | `c0253465a6740b233d0d99655a17d8ab1a70a30d8f519c02f3178bf0c0239154` | https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_BUILT_S_GLOBE_R2023A/GHS_BUILT_S_E2020_GLOBE_R2023A_54009_100/V1-0/tiles/GHS_BUILT_S_E2020_GLOBE_R2023A_54009_100_V1_0_R3_C19.zip |
| GHS-BUILT-S | R4_C20 | 29,827,066 | `be8b88ffb1547118750bad7b441ba7c50ddc5634cb60b4854d807e104bb19570` | https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_BUILT_S_GLOBE_R2023A/GHS_BUILT_S_E2020_GLOBE_R2023A_54009_100/V1-0/tiles/GHS_BUILT_S_E2020_GLOBE_R2023A_54009_100_V1_0_R4_C20.zip |
| GHS-BUILT-S | R5_C19 | 13,123,770 | `ae0ad4f88c08f85a3f311d5527c4af23a1732abad86fd6252ee22aa228985d0b` | https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_BUILT_S_GLOBE_R2023A/GHS_BUILT_S_E2020_GLOBE_R2023A_54009_100/V1-0/tiles/GHS_BUILT_S_E2020_GLOBE_R2023A_54009_100_V1_0_R5_C19.zip |
| GHS-BUILT-S | R5_C20 | 9,866,105 | `11aff3296bcfdaba79eb234613e24db879596ee55e1fe8adace3f47a3061b266` | https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_BUILT_S_GLOBE_R2023A/GHS_BUILT_S_E2020_GLOBE_R2023A_54009_100/V1-0/tiles/GHS_BUILT_S_E2020_GLOBE_R2023A_54009_100_V1_0_R5_C20.zip |
| GHS-BUILT-S | R9_C11 | 6,909,386 | `d1112b36402a4fcf4e42bade73e969ef0e90b2cdc3d7db44c4b571e42a984507` | https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_BUILT_S_GLOBE_R2023A/GHS_BUILT_S_E2020_GLOBE_R2023A_54009_100/V1-0/tiles/GHS_BUILT_S_E2020_GLOBE_R2023A_54009_100_V1_0_R9_C11.zip |
| GHS-BUILT-S | R9_C29 | 7,215,640 | `414749f7dc310c42e95e9cb18f6b199ce23d778b11543b36a6404610c91c77b2` | https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_BUILT_S_GLOBE_R2023A/GHS_BUILT_S_E2020_GLOBE_R2023A_54009_100/V1-0/tiles/GHS_BUILT_S_E2020_GLOBE_R2023A_54009_100_V1_0_R9_C29.zip |
| GHS-BUILT-S | R10_C22 | 29,935,080 | `ca01eca64583eb947545efb38de2dec12c63d102f25b9b08e3f6667cfed69a1c` | https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_BUILT_S_GLOBE_R2023A/GHS_BUILT_S_E2020_GLOBE_R2023A_54009_100/V1-0/tiles/GHS_BUILT_S_E2020_GLOBE_R2023A_54009_100_V1_0_R10_C22.zip |
| GHS-BUILT-S | R10_C29 | 9,783,923 | `99b4afbace679ec12bf4f54de30dead3a720c6f7b9cf00a558a1d385383e441f` | https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_BUILT_S_GLOBE_R2023A/GHS_BUILT_S_E2020_GLOBE_R2023A_54009_100/V1-0/tiles/GHS_BUILT_S_E2020_GLOBE_R2023A_54009_100_V1_0_R10_C29.zip |
| GHS-BUILT-S | R12_C14 | 16,979,179 | `e9bd17f638f14f11b9748fb6627a9a3133378fa20ab7e9846207624e41164d70` | https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_BUILT_S_GLOBE_R2023A/GHS_BUILT_S_E2020_GLOBE_R2023A_54009_100/V1-0/tiles/GHS_BUILT_S_E2020_GLOBE_R2023A_54009_100_V1_0_R12_C14.zip |
| GHS-BUILT-V | R3_C19 | 21,848,805 | `a9d267922c781747a058950967ccbafe3d86564b195ca25f7889cbb874d4b009` | https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_BUILT_V_GLOBE_R2023A/GHS_BUILT_V_E2020_GLOBE_R2023A_54009_100/V1-0/tiles/GHS_BUILT_V_E2020_GLOBE_R2023A_54009_100_V1_0_R3_C19.zip |
| GHS-BUILT-V | R4_C20 | 37,294,327 | `55b92b36bc6506749490cdb9c8523f64cd5544c81c0a9a733799344b5a39de18` | https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_BUILT_V_GLOBE_R2023A/GHS_BUILT_V_E2020_GLOBE_R2023A_54009_100/V1-0/tiles/GHS_BUILT_V_E2020_GLOBE_R2023A_54009_100_V1_0_R4_C20.zip |
| GHS-BUILT-V | R5_C19 | 16,010,996 | `6585ca5beb1d734a6c2b76ffe1ce637764b7cf55e2abff3eaa68a55f10086598` | https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_BUILT_V_GLOBE_R2023A/GHS_BUILT_V_E2020_GLOBE_R2023A_54009_100/V1-0/tiles/GHS_BUILT_V_E2020_GLOBE_R2023A_54009_100_V1_0_R5_C19.zip |
| GHS-BUILT-V | R5_C20 | 12,112,566 | `bfdd61f5ed861a157ed60c264e6e871962e20050c8da2102c9228a016d80f6cf` | https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_BUILT_V_GLOBE_R2023A/GHS_BUILT_V_E2020_GLOBE_R2023A_54009_100/V1-0/tiles/GHS_BUILT_V_E2020_GLOBE_R2023A_54009_100_V1_0_R5_C20.zip |
| GHS-BUILT-V | R9_C11 | 8,268,161 | `f1c841f681a0e8534dc2e681d2d8c87748ebfdb062f0a3542c902d2684e30c89` | https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_BUILT_V_GLOBE_R2023A/GHS_BUILT_V_E2020_GLOBE_R2023A_54009_100/V1-0/tiles/GHS_BUILT_V_E2020_GLOBE_R2023A_54009_100_V1_0_R9_C11.zip |
| GHS-BUILT-V | R9_C29 | 8,836,815 | `48986ab3f337f70ef5b5ae6986c0160057c99f76a0537366f13b831d499fd89a` | https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_BUILT_V_GLOBE_R2023A/GHS_BUILT_V_E2020_GLOBE_R2023A_54009_100/V1-0/tiles/GHS_BUILT_V_E2020_GLOBE_R2023A_54009_100_V1_0_R9_C29.zip |
| GHS-BUILT-V | R10_C22 | 36,527,729 | `04d15e3c24605a58cf07f41dfdca2c40f17e8661e552478ba1d8f2918325085e` | https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_BUILT_V_GLOBE_R2023A/GHS_BUILT_V_E2020_GLOBE_R2023A_54009_100/V1-0/tiles/GHS_BUILT_V_E2020_GLOBE_R2023A_54009_100_V1_0_R10_C22.zip |
| GHS-BUILT-V | R10_C29 | 12,061,546 | `2887ad8606639ff4d35cbdee23c3fe9e57d286b15c197139276184f8aa367606` | https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_BUILT_V_GLOBE_R2023A/GHS_BUILT_V_E2020_GLOBE_R2023A_54009_100/V1-0/tiles/GHS_BUILT_V_E2020_GLOBE_R2023A_54009_100_V1_0_R10_C29.zip |
| GHS-BUILT-V | R12_C14 | 21,012,878 | `0e37db9fd5cf56aa03b4a5d98dd0068ebd80c78ca84f4036dbc9e86f4abbdd2d` | https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_BUILT_V_GLOBE_R2023A/GHS_BUILT_V_E2020_GLOBE_R2023A_54009_100/V1-0/tiles/GHS_BUILT_V_E2020_GLOBE_R2023A_54009_100_V1_0_R12_C14.zip |


### 3.5 Landsat 8/9 Collection 2 Level-2 surface temperature (read 2026-12-01)

- **Source:** Microsoft Planetary Computer, collection `landsat-c2-l2`, STAC https://planetarycomputer.microsoft.com/api/stac/v1/collections/landsat-c2-l2; files on `landsateuwest.blob.core.windows.net/landsat-c2/`, read with a collection SAS token from https://planetarycomputer.microsoft.com/api/sas/v1/token/landsateuwest/landsat-c2. Pre-approved by the owner on 2026-12-01.
- **Licence:** USGS: "There are no restrictions on the use of Landsat products." Citation: EROS Center (2020), Landsat 8-9 OLI/TIRS Level-2, Collection 2, USGS, https://doi.org/10.5066/P9OGBGM6.
- **What was read:** windows of ST_B10 and QA_PIXEL over each city's perimeter plus 5 km, never whole scenes; 128 scenes. Nothing of the scenes is stored except the per-pixel median and count (`data/interim/src-G03-landsat-st/<city>.npz`). Window reads have no file hash: each scene is identified by its USGS product id below, which is unique and versioned.
- **Rules:** ST = DN × 0.00341802 + 149 − 273.15; QA_PIXEL fill, dilated cloud, cirrus, cloud, shadow and snow masked; at least 3 valid passes per pixel; water pixels left out; a cell needs 80% of its land pixels valid.

- **rotterdam** (16 scenes, 2023-06-05 to 2025-06-18; reference LST 30.61 °C; P90 38.06 °C): `LC08_L2SP_198024_20230708_02_T1`, `LC09_L2SP_198024_20230614_02_T1`, `LC08_L2SP_198024_20230606_02_T1`, `LC08_L2SP_198024_20240811_02_T1`, `LC09_L2SP_198024_20240819_02_T1`, `LC08_L2SP_198024_20240827_02_T1`, `LC08_L2SP_198024_20240624_02_T1`, `LC09_L2SP_198024_20240718_02_T1`, `LC08_L2SP_199024_20230613_02_T1`, `LC09_L2SP_199024_20230707_02_T1`, `LC08_L2SP_199024_20250618_02_T1`, `LC09_L2SP_199024_20240623_02_T1`, `LC08_L2SP_199024_20230816_02_T1`, `LC09_L2SP_199024_20230605_02_T1`, `LC09_L2SP_199024_20240607_02_T1`, `LC09_L2SP_199024_20230621_02_T1`
- **barcelona** (16 scenes, 2023-07-08 to 2025-08-15; reference LST 42.37 °C; P90 44.60 °C): `LC09_L2SP_197031_20240727_02_T1`, `LC09_L2SP_197031_20250815_02_T1`, `LC09_L2SP_197031_20250628_02_T1`, `LC09_L2SP_197031_20240711_02_T1`, `LC08_L2SP_197031_20240820_02_T1`, `LC08_L2SP_197031_20250620_02_T1`, `LC09_L2SP_197031_20250714_02_T1`, `LC08_L2SP_197031_20240804_02_T1`, `LC08_L2SP_198031_20240811_02_T1`, `LC09_L2SP_198031_20240718_02_T1`, `LC08_L2SP_198031_20250627_02_T1`, `LC08_L2SP_198031_20240710_02_T1`, `LC08_L2SP_198031_20230825_02_T1`, `LC09_L2SP_198031_20240803_02_T1`, `LC08_L2SP_198031_20230708_02_T1`, `LC09_L2SP_198031_20230817_02_T1`
- **krakow** (8 scenes, 2023-07-18 to 2025-08-16; reference LST 29.75 °C; P90 35.32 °C): `LC09_L2SP_188025_20240813_02_T1`, `LC08_L2SP_188025_20250621_02_T1`, `LC08_L2SP_188025_20230819_02_T1`, `LC09_L2SP_188025_20250816_02_T1`, `LC08_L2SP_188025_20230718_02_T1`, `LC08_L2SP_188025_20250605_02_T1`, `LC09_L2SP_188025_20230811_02_T1`, `LC08_L2SP_188025_20240618_02_T1`
- **sao-paulo** (16 scenes, 2023-12-02 to 2026-03-21; reference LST 33.20 °C; P90 44.66 °C): `LC08_L2SP_219076_20231218_02_T1`, `LC09_L2SP_219076_20240315_02_T1`, `LC08_L2SP_219076_20231202_02_T1`, `LC08_L2SP_219076_20250206_02_T1`, `LC08_L2SP_219076_20250310_02_T1`, `LC08_L2SP_219076_20260108_02_T1`, `LC09_L2SP_219076_20250302_02_T1`, `LC08_L2SP_219076_20251207_02_T1`, `LC08_L2SP_219077_20260108_02_T1`, `LC08_L2SP_219077_20250121_02_T1`, `LC09_L2SP_219077_20260321_02_T1`, `LC08_L2SP_219077_20231218_02_T1`, `LC09_L2SP_219077_20250302_02_T1`, `LC09_L2SP_219077_20240111_02_T1`, `LC08_L2SP_219077_20231202_02_T1`, `LC09_L2SP_219077_20241212_02_T1`
- **singapore** (10 scenes, 2023-06-23 to 2025-09-24; reference LST 37.78 °C; P90 44.41 °C): `LC09_L2SP_125059_20250706_02_T1`, `LC08_L2SP_125059_20230725_02_T1`, `LC09_L2SP_125059_20250807_02_T1`, `LC08_L2SP_125059_20230927_02_T1`, `LC09_L2SP_125059_20250924_02_T1`, `LC09_L2SP_125059_20230919_02_T1`, `LC08_L2SP_125059_20250730_02_T1`, `LC08_L2SP_125059_20230623_02_T1`, `LC08_L2SP_125059_20240625_02_T1`, `LC09_L2SP_125059_20240703_02_T1`
- **tirana** (8 scenes, 2023-07-12 to 2025-08-10; reference LST 36.11 °C; P90 41.94 °C): `LC08_L2SP_186031_20250810_02_T1`, `LC08_L2SP_186031_20250725_02_T1`, `LC09_L2SP_186031_20240730_02_T1`, `LC08_L2SP_186031_20230720_02_T1`, `LC09_L2SP_186031_20230712_02_T1`, `LC09_L2SP_186031_20230728_02_T1`, `LC08_L2SP_186031_20250623_02_T1`, `LC09_L2SP_186031_20250615_02_T1`
- **skopje** (8 scenes, 2023-07-13 to 2025-08-27; reference LST 36.61 °C; P90 44.74 °C): `LC08_L2SP_185031_20230713_02_T1`, `LC09_L2SP_185031_20250811_02_T1`, `LC09_L2SP_185031_20250726_02_T1`, `LC09_L2SP_185031_20240824_02_T1`, `LC09_L2SP_185031_20230721_02_T1`, `LC08_L2SP_185031_20250616_02_T1`, `LC08_L2SP_185031_20240715_02_T1`, `LC09_L2SP_185031_20250827_02_T1`
- **zagreb** (16 scenes, 2023-06-30 to 2025-08-15; reference LST 33.77 °C; P90 41.08 °C): `LC08_L2SP_189028_20230826_02_T1`, `LC08_L2SP_189028_20240727_02_T1`, `LC08_L2SP_189028_20250714_02_T1`, `LC09_L2SP_189028_20250807_02_T1`, `LC08_L2SP_189028_20240711_02_T1`, `LC08_L2SP_189028_20240812_02_T1`, `LC09_L2SP_189028_20250706_02_T1`, `LC08_L2SP_189028_20250815_02_T1`, `LC09_L2SP_190028_20250814_02_T1`, `LC09_L2SP_190028_20250611_02_T1`, `LC09_L2SP_190028_20240726_02_T1`, `LC08_L2SP_190028_20230716_02_T1`, `LC08_L2SP_190028_20230630_02_T1`, `LC09_L2SP_190028_20240811_02_T1`, `LC09_L2SP_190028_20230708_02_T1`, `LC08_L2SP_190028_20250619_02_T1`
- **bogota** (8 scenes, 2023-12-12 to 2026-02-27; reference LST 24.90 °C; P90 34.18 °C): `LC09_L2SP_008057_20260227_02_T1`, `LC08_L2SP_008057_20250115_02_T1`, `LC08_L2SP_008057_20231212_02_T1`, `LC08_L2SP_008057_20240129_02_T1`, `LC09_L2SP_008057_20250123_02_T1`, `LC09_L2SP_008057_20240105_02_T1`, `LC09_L2SP_008057_20250107_02_T1`, `LC08_L2SP_008057_20260118_02_T1`
- **nairobi** (8 scenes, 2024-12-07 to 2026-02-12; reference LST 36.02 °C; P90 39.14 °C): `LC09_L2SP_168061_20250108_02_T1`, `LC09_L2SP_168061_20260212_02_T1`, `LC09_L2SP_168061_20241207_02_T1`, `LC09_L2SP_168061_20250209_02_T1`, `LC09_L2SP_168061_20260111_02_T1`, `LC08_L2SP_168061_20260103_02_T1`, `LC08_L2SP_168061_20250305_02_T1`, `LC08_L2SP_168061_20250116_02_T1`
- **jakarta** (14 scenes, 2023-07-12 to 2025-08-26; reference LST 41.58 °C; P90 45.67 °C): `LC09_L2SP_122064_20240831_02_T1`, `LC09_L2SP_122064_20240730_02_T1`, `LC08_L2SP_122064_20250826_02_T1`, `LC08_L2SP_122064_20230906_02_T1`, `LC09_L2SP_122064_20230712_02_T1`, `LC08_L2SP_122064_20230805_02_T1`, `LC08_L2SP_122064_20230922_02_T1`, `LC08_L2SP_122064_20230821_02_T1`, `LC08_L2SP_122065_20230906_02_T1`, `LC08_L2SP_122065_20230720_02_T1`, `LC08_L2SP_122065_20230922_02_T1`, `LC08_L2SP_122065_20240722_02_T1`, `LC09_L2SP_122065_20240815_02_T1`, `LC08_L2SP_122065_20230821_02_T1`


### 3.6 Copernicus DEM GLO-30, public instance (downloaded 2026-12-01)

- **Source:** AWS Open Data bucket `copernicus-dem-30m` (https://registry.opendata.aws/copernicus-dem/), keys from the bucket listing, each file checked against the listing's size and MD5 ETag. Pre-approved by the owner on 2026-12-01.
- **Licence, read in full:** "Copernicus Contributing Mission Data Access Licence" with the annexed "Licence for the use of Copernicus DEM instances COP-DEM-GLO-30-R and COP-DEM-EEA-10-R" (ESA, issue date 21/02/2025), https://dataspace.copernicus.eu/sites/default/files/media/files/2025-06/copernicus_contributing_mission_data_access_v2_cop_dem_licenses.pdf, linked from https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM. Article 3.5.1.6 allows publishing altered products "in printed or digital media and internet websites in 2D or 3D, also as part of web-mapping, for the purpose of ... research reporting or any other kind of public non-commercial information or services ... with the display of the following credit". The Data Space page states for the public GLO-30: "available worldwide with a free license"; notice for modified data: "produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved". **Use is non-commercial**: the thesis app qualifies; a commercial reuse would not.
- **The model is a surface model** (buildings and trees included): W06 is noisy and flagged.
- **Total:** 739,997,513 bytes (740.0 MB), 23 tiles; 2 tiles over open sea are not published by the bucket. More than the 524.5 MB estimated earlier: the estimate counted one tile per city, the perimeters touch more.

| Tile | Bytes | SHA-256 | URL |
|---|---|---|---|
| Copernicus_DSM_COG_10_N51_00_E003_00_DEM | 17,445,980 | `69c5cdedec45ae2ac7c2f13f4f12e3a9f2a0f604899f66fc89da44b910274fb9` | https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N51_00_E003_00_DEM/Copernicus_DSM_COG_10_N51_00_E003_00_DEM.tif |
| Copernicus_DSM_COG_10_N51_00_E004_00_DEM | 34,273,340 | `69bbfc6613a8dc5a85eae139f1476ec2507228d38d7ca718c61a1de3d129cbd8` | https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N51_00_E004_00_DEM/Copernicus_DSM_COG_10_N51_00_E004_00_DEM.tif |
| Copernicus_DSM_COG_10_N52_00_E003_00_DEM | — | — | absent from the bucket listing (sea) |
| Copernicus_DSM_COG_10_N52_00_E004_00_DEM | 17,037,271 | `edb307664fd717ca1805e77e8e16ad3267f1992f2614b2d0127193dfdf6851f1` | https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N52_00_E004_00_DEM/Copernicus_DSM_COG_10_N52_00_E004_00_DEM.tif |
| Copernicus_DSM_COG_10_N41_00_E002_00_DEM | 22,233,652 | `1e32cf23530c6d820dc1e0dafbb15bdf7ae7058271f7a39f0fe375842a5609c3` | https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N41_00_E002_00_DEM/Copernicus_DSM_COG_10_N41_00_E002_00_DEM.tif |
| Copernicus_DSM_COG_10_N49_00_E019_00_DEM | 42,275,885 | `5447343ad28e0cbd87ebe60c4edcd560f0c1dec3b8496c090dbcf5bcc716c690` | https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N49_00_E019_00_DEM/Copernicus_DSM_COG_10_N49_00_E019_00_DEM.tif |
| Copernicus_DSM_COG_10_N49_00_E020_00_DEM | 42,876,432 | `97b3cab2fba6af094b0ee8a15a2d978ae8c7ad1a89004049cdb282f9897656de` | https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N49_00_E020_00_DEM/Copernicus_DSM_COG_10_N49_00_E020_00_DEM.tif |
| Copernicus_DSM_COG_10_N50_00_E019_00_DEM | 29,085,111 | `1c5d9c9ebf4a5048a4ce6291ff1c1c13c8e20d2f638f5fd0b3d573d25225f879` | https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N50_00_E019_00_DEM/Copernicus_DSM_COG_10_N50_00_E019_00_DEM.tif |
| Copernicus_DSM_COG_10_N50_00_E020_00_DEM | 29,213,209 | `0f4ea07e394ac7e5ae595b9ff2b344f813621b211fdd5c31239cf415900ac532` | https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N50_00_E020_00_DEM/Copernicus_DSM_COG_10_N50_00_E020_00_DEM.tif |
| Copernicus_DSM_COG_10_S25_00_W047_00_DEM | 4,813,491 | `45e0292a615a5f4024de1963092fbfb4bc46da2ee60650b1b8747d78bbe8a4a9` | https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_S25_00_W047_00_DEM/Copernicus_DSM_COG_10_S25_00_W047_00_DEM.tif |
| Copernicus_DSM_COG_10_S24_00_W047_00_DEM | 42,276,212 | `cc3b187c19e797e3068dd6d68e962ba961f021a243513964b84659056b5cfe29` | https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_S24_00_W047_00_DEM/Copernicus_DSM_COG_10_S24_00_W047_00_DEM.tif |
| Copernicus_DSM_COG_10_N01_00_E103_00_DEM | 31,871,871 | `fe2cf9dbc8a06ac328fb6d3d11a3764adac203e91adfae6cb066e07390480417` | https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N01_00_E103_00_DEM/Copernicus_DSM_COG_10_N01_00_E103_00_DEM.tif |
| Copernicus_DSM_COG_10_N01_00_E104_00_DEM | 12,044,289 | `b33db33b7610096f6eff53d3662513ff12e71837d86682490ca094de189b3d08` | https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N01_00_E104_00_DEM/Copernicus_DSM_COG_10_N01_00_E104_00_DEM.tif |
| Copernicus_DSM_COG_10_N41_00_E019_00_DEM | 26,914,417 | `51faf559c4de2ded1a6d9a5e98b24b8e708bdcc6d91fe4815e552ef7569b6270` | https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N41_00_E019_00_DEM/Copernicus_DSM_COG_10_N41_00_E019_00_DEM.tif |
| Copernicus_DSM_COG_10_N41_00_E020_00_DEM | 42,107,694 | `13c80382a49fdefc20c57e64590d2e41c4b4a033ae0d540586c107dc3a2f2ec6` | https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N41_00_E020_00_DEM/Copernicus_DSM_COG_10_N41_00_E020_00_DEM.tif |
| Copernicus_DSM_COG_10_N41_00_E021_00_DEM | 42,682,670 | `1e63efb6a04244d85c05ee4a4ebcd3c1cbf237ee0d924bc64464b0c19d68fb86` | https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N41_00_E021_00_DEM/Copernicus_DSM_COG_10_N41_00_E021_00_DEM.tif |
| Copernicus_DSM_COG_10_N42_00_E021_00_DEM | 42,891,674 | `9be204057e6d8632c5199f214b0177de1534ff12fb1b94457cae5e7a9e98eeaa` | https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N42_00_E021_00_DEM/Copernicus_DSM_COG_10_N42_00_E021_00_DEM.tif |
| Copernicus_DSM_COG_10_N45_00_E015_00_DEM | 46,066,681 | `7cb00ff0bf52fa96177147f4a5110fd11a3e9f90c49b26e19b2c5cfa1be6d3da` | https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N45_00_E015_00_DEM/Copernicus_DSM_COG_10_N45_00_E015_00_DEM.tif |
| Copernicus_DSM_COG_10_N45_00_E016_00_DEM | 46,435,418 | `f3fc3d32ef735e7414f01dcb5f5af78240fe0f0620f6a7082ee1ab9979d7924e` | https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N45_00_E016_00_DEM/Copernicus_DSM_COG_10_N45_00_E016_00_DEM.tif |
| Copernicus_DSM_COG_10_N04_00_W075_00_DEM | 42,787,983 | `01434300ecd2be4a226fb863b9a88df15e01e42c07ba02bf8aed2125049d1da8` | https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N04_00_W075_00_DEM/Copernicus_DSM_COG_10_N04_00_W075_00_DEM.tif |
| Copernicus_DSM_COG_10_S02_00_E036_00_DEM | 38,977,060 | `e7984d6826564293fff54b518250b9e3f8b0fd68b119d618ae6f66a515d145ed` | https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_S02_00_E036_00_DEM/Copernicus_DSM_COG_10_S02_00_E036_00_DEM.tif |
| Copernicus_DSM_COG_10_S02_00_E037_00_DEM | 39,043,864 | `4d65f18cdbe9b3f74b8f4400abbd3072b1984ac375c3472c9da74039f948ef53` | https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_S02_00_E037_00_DEM/Copernicus_DSM_COG_10_S02_00_E037_00_DEM.tif |
| Copernicus_DSM_COG_10_S07_00_E106_00_DEM | 45,527,867 | `4ef7f2d546047858ca149c5888c3217de61d7610edb2acbbf7e35f44697be82a` | https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_S07_00_E106_00_DEM/Copernicus_DSM_COG_10_S07_00_E106_00_DEM.tif |
| Copernicus_DSM_COG_10_S06_00_E106_00_DEM | 1,115,442 | `ebf06910cdca6b235e805028d4008e4b28df4db459e18cd91029fd20c10287fb` | https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_S06_00_E106_00_DEM/Copernicus_DSM_COG_10_S06_00_E106_00_DEM.tif |
| Copernicus_DSM_COG_10_S05_00_E106_00_DEM | — | — | absent from the bucket listing (sea) |


### 3.7 Overture Maps buildings, release 2026-11-18.0 (Rotterdam and Barcelona on 2026-12-01, the other nine cities on 2026-12-03)

- **Source:** `s3://overturemaps-us-west-2/release/2026-11-18.0/theme=buildings/type=building/`, read with the official `overturemaps` CLI (`download --bbox ... -t building -r 2026-11-18.0 -f geoparquet`), which transfers only the row groups inside the box. Release pinned; Overture keeps releases for 60 days.
- **Licence:** "the buildings theme is published under the ODbL license" (https://docs.overturemaps.org/guides/buildings/); attribution "© OpenStreetMap contributors, Overture Maps Foundation". Pre-approved by the owner on 2026-12-01 (Rotterdam, Barcelona) and 2026-12-03 (all cities).
- **Used for:** M01, M06, M07 (Proxy). Heights are present for about 13% of Rotterdam's buildings, so M07 uses area classes only.

| City | Bytes | SHA-256 |
|---|---|---|
| rotterdam | 94,446,842 | `4a4309c81111d920d9948c5e4cd9f09204f1eb87bca58c30b4179d9d2a6a5b95` |
| barcelona | 29,701,734 | `05bc27deea1dfa1c509144f70e089938041abe9f20a146c14019cb5796cc7a7b` |
| krakow | 39,733,498 | `980e568826a140bf7285bdcb8033a9db2979c30f80bc6a55f231d10840d3e4e6` |
| bogota | 369,714,752 | `51c79acc8cee4e1d46c25d256f070a808a90a4b344464bfe5ca54bcb76dd344b` |
| skopje | 20,650,837 | `7ad3ed54dcefe1319c1610d6831381cdf97111d7cc21ad8f15a3c55ee399874a` |
| nairobi | 181,817,222 | `4f1392a3a9d12210bd48c519305b3315d7f283c703920e15c8e17dd4d4aba3b8` |
| zagreb | 39,405,739 | `f8902fcd5075bf69851382ea6704bcdfb1468736f67e687359e03bb9c169e3bf` |
| tirana | 28,546,012 | `f6b6123d17d41e342a8c1cce1a590bcb937d71ca9d2ad98aa9d0161c61067e15` |
| sao-paulo | 733,108,306 | `d958646fa465cc4d8aeb4a23126c2200238827bdba66b5940f94da02dd0060e2` |
| singapore | 97,985,186 | `7dd3a7122e28b37a277d2a30d953c37939b802b5ce18d82be010553d3dd54c7e` |
| jakarta | 571,049,441 | `47ccb4ab4836b1ab139b9ed64346332c63a62d6bdcb2f08d991378668b94dab1` |

### 3.8 OpenStreetMap regional extracts from Geofabrik (downloaded 2026-12-01)

- **Source:** the region page of each city on https://download.geofabrik.de/ (the `-latest.osm.pbf` link and its `.md5` read from the page). Each file checked against Geofabrik's published MD5.
- **Licence:** ODbL 1.0 ("Data processed by Geofabrik GmbH and created by OpenStreetMap Contributors"; "License: ODbL 1.0"). Credit shown: © OpenStreetMap contributors. Pre-approved by the owner on 2026-12-01.
- **Used for:** W01, W02, W03, W06 (with the DEM), W07 (city), M05, G04, G05, T01, T06, A01–A07, R01, R02, R05, R06, S05, W04, W05. Read with pyosmium; only ways and nodes inside each perimeter's box are used.
- **Total:** 3,686,616,494 bytes (3.69 GB), 11 files.

| City | URL | Bytes | SHA-256 | MD5 checked | Server date |
|---|---|---|---|---|---|
| barcelona | https://download.geofabrik.de/europe/spain/cataluna/cataluna-latest.osm.pbf | 275,052,838 | `94038dc13e1f1d7a6c4f3677be0b2e8fe170a29c644cd5c2a8b675a5bf44c6af` | yes | Tue, 01 Dec 2026 01:12:16 GMT |
| bogota | https://download.geofabrik.de/south-america/colombia/colombia-latest.osm.pbf | 335,377,799 | `98a7dc993cafad4647464dbde5ee89aae05c043b400e5c9c8f0a820eafb22325` | yes | Tue, 01 Dec 2026 00:05:49 GMT |
| jakarta | https://download.geofabrik.de/asia/indonesia/java/java-latest.osm.pbf | 899,848,132 | `8113d199e4e96ed9d2be1daf57a95c86480802e343eb758b4def3d751457e1a2` | yes | Tue, 01 Dec 2026 00:30:42 GMT |
| krakow | https://download.geofabrik.de/europe/poland/malopolskie/malopolskie-latest.osm.pbf | 204,282,861 | `802b1f75282633922d7c400a931487d948d8d2be50f17d3f152a12a335b1678c` | yes | Tue, 01 Dec 2026 01:06:59 GMT |
| nairobi | https://download.geofabrik.de/africa/kenya/kenya-latest.osm.pbf | 352,888,420 | `5ef3d9c8182287840ad72300b89fe5f01ee4509943d6b4a13928102fe7b4f426` | yes | Mon, 30 Nov 2026 23:55:01 GMT |
| rotterdam | https://download.geofabrik.de/europe/netherlands/zuid-holland/zuid-holland-latest.osm.pbf | 213,222,478 | `d42b7edf1964a3bbaf659bb599bf780544686981487d9c5b612c0689685d07aa` | yes | Tue, 01 Dec 2026 01:11:23 GMT |
| sao-paulo | https://download.geofabrik.de/south-america/brazil/sudeste/sudeste-latest.osm.pbf | 864,657,074 | `6b35ef98355d58189f00ac51c4189d370b755bb35eb7980ccd00128337354c83` | yes | Tue, 01 Dec 2026 00:06:42 GMT |
| singapore | https://download.geofabrik.de/asia/malaysia-singapore-brunei/malaysia-singapore-brunei-latest.osm.pbf | 254,074,601 | `6d4885dd6b89462b55ce56f518a78c0665f0b9e8c9621e31f2ad25916e7f2fcf` | yes | Mon, 30 Nov 2026 23:59:20 GMT |
| skopje | https://download.geofabrik.de/europe/macedonia/macedonia-latest.osm.pbf | 29,992,734 | `408268ca20d0e1ade344ef72fe1e237a13bf6889f679df1f82a25a875e4245ab` | yes | Tue, 01 Dec 2026 00:08:43 GMT |
| tirana | https://download.geofabrik.de/europe/albania/albania-latest.osm.pbf | 54,668,711 | `d62364024944f416f5183ff5a2b66e0417597f12687a02255e2bf84b61bce846` | yes | Tue, 01 Dec 2026 00:51:01 GMT |
| zagreb | https://download.geofabrik.de/europe/croatia/croatia-latest.osm.pbf | 202,550,846 | `8b614a569cbd78f2d147ef52d499e7bc369853127fbb889163a9a8096bd287a7` | yes | Tue, 01 Dec 2026 00:57:24 GMT |


### 3.9 GTFS Schedule feeds (downloaded 2026-12-03)

- **Source:** the feed URL of each catalogue entry (Mobility Database, Transitous, World Bank catalogue, operator pages and listings), read on 2026-11-26. Pre-approved by the owner on 2026-12-01; Nairobi's historical feed and Singapore's unofficial feed by the owner's instruction of 2026-12-03.
- **Singapore:** third-party feed derived from LTA DataMall, "Data is derived from LTA DataMall under the Singapore Open Data Licence" (its README). Its README says MRT timetables are synthetic ("typical frequencies are used"), so only bus services (route_type 3) are used, labelled "unofficial feed".
- **Nairobi:** Digital Matatus, calendar 2019-01-01 to 2020-12-31, published as historical; the comparison refuses it against current feeds (different period).
- **Barcelona:** TMB needs a key; the FGC and Rodalies feeds cover part of the network only (flagged). **São Paulo:** SPTrans needs a login: no value.

| City | Feed | Status | URL | Bytes | SHA-256 | Licence as stated | Result |
|---|---|---|---|---|---|---|---|
| barcelona | TMB metro and bus | needs_key | https://api.tmb.cat/v1/static/datasets/gtfs.zip (key needed) | — | — | not stated (developer.tmb.cat) | skipped: needs an account key (TMB_APP_ID, TMB_APP_KEY) |
| barcelona | FGC (partial network) | official_partial | https://www.fgc.cat/google/google_transit.zip | 1,212,879 | `7cf8cdb6aa7cf2bc53ee98328a091f2e90267aa9e296b79e6b3ff5c0a6d9ac06` | FGC open data portal (dadesobertes.fgc.cat), licence not named on the catalogue | ok |
| barcelona | Renfe Cercanias/Rodalies (partial network) | official_partial | https://ssl.renfe.com/ftransit/Fichero_CER_FOMENTO/fomento_transit.zip | 15,949,206 | `01392b8c49d6f6a533002288e95e0725e9bbaae05b1be81c5d275b71fbfb0094` | Renfe data portal, licence not read | ok |
| bogota | TransMilenio and SITP | official | https://storage.googleapis.com/gtfs-estaticos/GTFS_20260929.zip | 120,071,811 | `08d14e0b3a5b9caa5451b722659871fd554e3273b94bdd770fdf81a26bf02097` | CC BY 4.0 according to the World Bank catalogue | ok |
| jakarta | TransJakarta | official | https://gtfs.transjakarta.co.id/files/file_gtfs.zip | 2,499,759 | `6f0c4f9161f3e930efe72d0cefc205dcbcb5fd74d9b8f013a3343d23131fc297` | not stated; an OSM community thread says to check permission | ok |
| krakow | ZTP buses | official | https://gtfs.ztp.krakow.pl/GTFS_KRK_A.zip | 20,419,498 | `76e33dbc0673efd8eed4cf4aaf9f86733d4ea0b01af550115fb3643993d0a3ad` | not stated | ok |
| krakow | ZTP trams | official | https://gtfs.ztp.krakow.pl/GTFS_KRK_T.zip | 4,886,221 | `1c68b6728fe31b10cd6fa097da79f098da0587f844f59c919818d51331fb9313` | not stated | ok |
| krakow | ZTP mobile (M) | official | https://gtfs.ztp.krakow.pl/GTFS_KRK_M.zip | 2,785,331 | `227b0173bb44af5bf81dacc173adeb6c468de2138c0781184388ee6b5017d055` | not stated | ok |
| nairobi | Digital Matatus (historical) | historical | https://gitlab.com/digitaltransport/data/africa/nairobi/-/raw/master/Data/GTFS.zip?inline=false | 479,515 | `d18b4890281efeb54b1bb02e45db8adc26b54c6f39c991124ef5a896aa0c68c4` | not stated | ok |
| rotterdam | OVapi national feed (includes RET) | official | https://gtfs.ovapi.nl/nl/gtfs-nl.zip | 301,508,284 | `131ffbcd85a1f7e9a5ef33c097910143b3dbb7782c17c97b6364d661bea88370` | OVapi README: 'You are free to use this data, but there is no service level agreement (best-effort)'; no licence name | ok |
| sao-paulo | SPTrans buses | needs_key | https://www.sptrans.com.br/umbraco/Surface/PerfilDesenvolvedor/BaixarGTFS?memberName=sptrans (key needed) | — | — | CC BY 4.0 according to the Transitous aggregator, not stated by SPTrans | skipped: needs an account key (SPTRANS_LOGIN, SPTRANS_PASSWORD) |
| singapore | Singapore GTFS 2026 (third party, from LTA DataMall) | unofficial | https://github.com/thecrapone/singapore-gtfs-2026/raw/main/singapore-gtfs.zip | 335,668,255 | `1fcc6f5f2766d34aab08d40adabbb094f9124feba6e39aba671e5f532d4eb3cd` | README: 'Data is derived from LTA DataMall under the Singapore Open Data Licence' | ok |
| singapore | LTA DataMall (official API, not GTFS) | needs_key | https://datamall2.mytransport.sg/ltaodataservice/ (key needed) | — | — | Singapore Open Data Licence | skipped: needs an account key (LTA_ACCOUNT_KEY) |
| skopje | JSP Skopje | official | https://www.modeshift.app/api/v1/9814b106-2afe-47c8-919b-bdec6a5e521e/transport/gtfs/gtfs.zip | 1,288,217 | `0d9c75c778cfefe31c0fb05244a33ae2c8d64043c5915ade80a3f660ce3c2126` | not stated | ok |
| tirana | Municipality of Tirana | official | https://pt.tirana.al/gtfs/gtfs.zip | 1,242,442 | `783e917721aa5350496a5b6e6a1e101f1659b7228890d0d8445d28df5641d847` | CC BY-SA 4.0 according to Transitous | ok |
| zagreb | ZET trams and buses | official | https://zet.hr/gtfs-scheduled/latest | 9,990,853 | `04f86825d5056f003afc61a0849c8b7cea51de7b6c964e8f185958c4012851ee` | Otvorena dozvola / Open Licence – The Republic of Croatia (ZET page) | ok |

---

### 3.10 WorldPop Global2 R2025A, 2020, 100 m constrained: total and under 18 (downloaded 2026-12-03)
Licence CC BY 4.0 ("WorldPop datasets are licensed under the Creative Commons Attribution 4.0 International License").
File names read from the open directory listings; whole country files (the server answers no range requests).
The release statement calls R2025A an alpha version. Used only for S01. Total 2,000,904,343 bytes (2.00 GB).

| City | Kind | URL | Bytes | SHA-256 |
|---|---|---|---|---|
| singapore | pop | https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2020/SGP/v1/100m/constrained/sgp_pop_2020_CN_100m_R2025A_v1.tif | 268,809 | `887fe5c05338e755d1e1e9b7df98d1262c79e9f5f2a8a8606793a6df92922a43` |
| singapore | under18 | https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/2020/SGP/v1/100m/constrained_U18/sgp_T_Under_18_2020_CN_100m_R2025A_v1.tif | 266,428 | `2cba9c3c9e6029e1bcd83528a2c37b4361366c203fa35416d31f419947cf2009` |
| skopje | pop | https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2020/MKD/v1/100m/constrained/mkd_pop_2020_CN_100m_R2025A_v1.tif | 2,943,267 | `4a68781da42413ba68e4461d76b0d90a3dc3b27d8b6050679cfa658dc6c3d263` |
| skopje | under18 | https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/2020/MKD/v1/100m/constrained_U18/mkd_T_Under_18_2020_CN_100m_R2025A_v1.tif | 2,888,810 | `86743e2bc762c2a5e77e677c631e88d24d5c44e1391210b0e2302f74f4844ea8` |
| tirana | pop | https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2020/ALB/v1/100m/constrained/alb_pop_2020_CN_100m_R2025A_v1.tif | 5,286,777 | `06104f49305687df1ee9a0bb7d343b9931a2e597f9d5958f9785714b038d8300` |
| tirana | under18 | https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/2020/ALB/v1/100m/constrained_U18/alb_T_Under_18_2020_CN_100m_R2025A_v1.tif | 5,284,052 | `49395fb3ec3cb81c8c580685646740fd6e6f69b179c98abfef7cd6b658469c44` |
| zagreb | pop | https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2020/HRV/v1/100m/constrained/hrv_pop_2020_CN_100m_R2025A_v1.tif | 12,835,179 | `db73123af9b669f27eb7d3f09a73aa7d6fd8be70cbbb29be1f557c6b57c2c82a` |
| zagreb | under18 | https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/2020/HRV/v1/100m/constrained_U18/hrv_T_Under_18_2020_CN_100m_R2025A_v1.tif | 12,570,438 | `10096320e0610f13293a42382fdcc26fe04303ee58f45dbbb9c00584f8154de5` |
| rotterdam | pop | https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2020/NLD/v1/100m/constrained/nld_pop_2020_CN_100m_R2025A_v1.tif | 18,455,849 | `6325f1486add76d61cfe944736e116f24b4b9c8a2555d83a6eb67462508bfe13` |
| rotterdam | under18 | https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/2020/NLD/v1/100m/constrained_U18/nld_T_Under_18_2020_CN_100m_R2025A_v1.tif | 18,442,388 | `d3dec24121318b52df4930f12a1dd08cd35cd11bbf9a59fb21634aab283c902d` |
| bogota | pop | https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2020/COL/v1/100m/constrained/col_pop_2020_CN_100m_R2025A_v1.tif | 63,696,209 | `f71cd40fc76e841b888ab987d0f146d1d52a5d0f133e8a05cec6e4b943b9ec6d` |
| bogota | under18 | https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/2020/COL/v1/100m/constrained_U18/col_T_Under_18_2020_CN_100m_R2025A_v1.tif | 63,380,998 | `d1b152620012855b0c6b15370f82ec310e85a1a65319e9fc29d0ab9f9927c8ea` |
| nairobi | pop | https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2020/KEN/v1/100m/constrained/ken_pop_2020_CN_100m_R2025A_v1.tif | 68,815,833 | `29d0759d376a523c75231974e83110dee39f43e276843ca074af22aedab7eaf8` |
| nairobi | under18 | https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/2020/KEN/v1/100m/constrained_U18/ken_T_Under_18_2020_CN_100m_R2025A_v1.tif | 68,763,672 | `8e512eeb979d96aef5458e305a3d2d7ff8fcf47d7bdb5822e61c2a9207628d7f` |
| barcelona | pop | https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2020/ESP/v1/100m/constrained/esp_pop_2020_CN_100m_R2025A_v1.tif | 92,454,361 | `adbe3f768618967472fe8020044a35b411df203a668d93b14e501bfcf80aae1e` |
| barcelona | under18 | https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/2020/ESP/v1/100m/constrained_U18/esp_T_Under_18_2020_CN_100m_R2025A_v1.tif | 89,896,064 | `513634609c421a778317a71c689e07136f3a42d6bfef81e441c52bbc2c069b55` |
| krakow | pop | https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2020/POL/v1/100m/constrained/pol_pop_2020_CN_100m_R2025A_v1.tif | 92,624,251 | `830a6f34c0d71927c9a0e3b1b53ceb25c41a89fcf29b41aa7a34cf6624f8ed0a` |
| krakow | under18 | https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/2020/POL/v1/100m/constrained_U18/pol_T_Under_18_2020_CN_100m_R2025A_v1.tif | 92,622,638 | `4a63e0ccf9d5a748b43e7b2dffd5de6d3f365521b9925fba59cc9998663683ab` |
| jakarta | pop | https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2020/IDN/v1/100m/constrained/idn_pop_2020_CN_100m_R2025A_v1.tif | 167,745,725 | `f0ccedc4e6323385002ac0f7772ffd590ffdfd2a898c77244603505bca6a6b90` |
| jakarta | under18 | https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/2020/IDN/v1/100m/constrained_U18/idn_T_Under_18_2020_CN_100m_R2025A_v1.tif | 167,152,614 | `4f9bd3da2fbb7dddcae0cc18a5c1bd133773bd43850ecd5f3a0a5cebb799fae6` |
| sao-paulo | pop | https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2020/BRA/v1/100m/constrained/bra_pop_2020_CN_100m_R2025A_v1.tif | 477,903,799 | `d315be7c653c235696cfa11d10701c0595bd96520b39bc362f34295aeb3fbaf1` |
| sao-paulo | under18 | https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/2020/BRA/v1/100m/constrained_U18/bra_T_Under_18_2020_CN_100m_R2025A_v1.tif | 476,606,182 | `dee8275c5af64987e7f8590a6f037a92782aa10d78a87e35dfbe342f1a41d023` |

**Finding:** WorldPop's age structure is resolved by administrative unit. In Rotterdam, Tirana, Kraków, Barcelona,
Zagreb and São Paulo one under-18 share covers 80% or more of the residents, so S01 would be zero by construction:
those six are published as Missing (insufficient_coverage) with the reason in the flags. S01 has a value in
Singapore, Skopje, Bogotá, Nairobi and Jakarta.

### 3.11 Local statistics (downloaded 2026-12-02 and 2026-12-03)

| City | Used for | URL | Bytes | SHA-256 | Licence |
|---|---|---|---|---|---|
| rotterdam | F05, F06, H04 | https://datasets.cbs.nl/odata/v1/CBS/85984NED/Observations?%24filter=WijkenEnBuurten+eq+%27GM0599%27&%24top=500 | 14,277 | `61f89711de0f3363df587a330c4ac1cb040ac62d76edbd3ef46467f2711dcafc` | CC BY 4.0 (CBS) |
| barcelona | catalogue entry | https://opendata-ajuntament.barcelona.cat/data/api/3/action/package_show?id=atles-renda-mediana | 19,794 | `d17d64b70e7dc3cfd072512709ca7bac3db9350304f71160322c531a3faebfa2` | CC BY 4.0 (Ajuntament de Barcelona) |
| barcelona | F05 | https://opendata-ajuntament.barcelona.cat/data/dataset/147d27cf-13a0-49e4-812e-1decc3cb4736/resource/9bf3933d-1d2c-43a9-8ac6-21df9f6df070/download | 53,552 | `1deabdbe43ce60d895df98f170e0c2d4428419b310d369934b17205389725e80` | CC BY 4.0 (Ajuntament de Barcelona) |
| barcelona | catalogue entry | https://opendata-ajuntament.barcelona.cat/data/api/3/action/package_show?id=est-cadastre-habitatges-superficie-mitjana | 20,089 | `a738b5de46987fecd1f4357858b8a16ab3256ec5d1c9d9306a4f30659466c88b` | CC BY 4.0 |
| barcelona | H02 | https://opendata-ajuntament.barcelona.cat/data/dataset/b1c57236-9d41-4aef-b103-ef1f21da285c/resource/b4fd608e-6d4a-4435-81f3-d865ca63b3b5/download/2026_loc_hab_sup_mitjana.csv | 52,382 | `68396f958407249cc4fe8a13e4c760fbcea0627a03cdb5d5d202a54439ea62d9` | CC BY 4.0 |
| barcelona | catalogue entry | https://opendata-ajuntament.barcelona.cat/data/api/3/action/package_show?id=est-cadastre-habitatges-edat-mitjana | 18,354 | `b1d5449cf15e12565675b532e64281ff1c0ce339f3704b43ac1292d35715c480` | CC BY 4.0 |
| barcelona | H04 | https://opendata-ajuntament.barcelona.cat/data/dataset/9001c49e-c4e5-4ffb-a2f3-47edd94982d1/resource/dd1decdf-7d52-4668-ba0e-33172d759f71/download/2026_loc_hab_edat_mitjana.csv | 52,290 | `9a2cf27d65bc781aa6f30b27ed50b7bc0a970ffa5cc748e8255db210ca7ec268` | CC BY 4.0 |
| barcelona | H06 | https://analisi.transparenciacatalunya.cat/resource/j6ii-t3w2.json?%24select=qualificaci_de_consum_d%2C+count%28%2A%29+as+n&%24where=poblacio%3D%27Barcelona%27+AND+us_edifici+not+in+%28%27Terciari%27%2C%27Terciario%27%29&%24group=qualificaci_de_consum_d | 313 | `184fc6def9b61db07dd1717bf8881952d8b33c845e2d478173b874b5def10b43` | Llicència oberta d'ús d'informació - Catalunya |
| 6 European cities | R07 | https://ec.europa.eu/regional_policy/sources/reports/qol2023/quality_of_life_european_cities_2023_aggregated_data.xlsx | 815,216 | `49986134cde7cddd1858ad1536558e66698ae86d28252f4d9b911ee63d79c03c` | Reuse of Commission documents; no dataset-specific licence stated |
| zagreb | H01, H02, H03, H05 | https://podaci.dzs.hr/media/ryynjuzk/popis-2021-stambene-jedinice-po-gradovima-i-opcinama.xlsx | 477,084 | `38e30ef2a383ecd10aa3dda8795ea907beb6483cc953c9cceef1a49f29afade5` | Use with the source stated (note in the file) |

## 4. Known limits

The same three limits are written into the release manifest and shown in the Method dialog.
They are generated from the data, so the numbers below are the ones computed on 2026-11-25.

1. **Singapore: derived area differs from the official figure.** The land area derived here is 5.4% below the official figure: 704.2 km² against 744.3 km² (SingStat, December 2025). The cause has not been verified. Two causes are possible and neither has been checked: the official figure is built from land parcels and may count reservoirs as land, which WorldCover classifies as water; and land has been reclaimed since the 2021 map.

2. **Some areas have no external check.** Six cities have no external check of their area: Kraków, Tirana, Skopje, Bogotá, Nairobi and Jakarta. No official figure could be read for them, so their perimeter and land areas are unchecked.

3. **Jakarta: cells WorldCover does not classify.** WorldCover classifies nothing in a 28.6 km² block between 5.07° S and 5.00° S, at the northern edge of the perimeter, most likely open sea. The 569 gap cells in Jakarta keep the reason insufficient coverage. They are not treated as cells without land, because that rule applies only where pixels were classified.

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
- 2026-11-25 — Downloaded the thirteen remaining WorldCover tiles, one at a time and each checked
  against the bucket listing's size and ETag (1.5). The set was the one shown and approved
  beforehand (938.2 MB). Tile S03E036 came out with the same SHA-256 as the file downloaded by
  mistake earlier that evening, so two independent downloads agree. The listing was fetched again
  with sizes and ETags (1.3).
- 2026-11-25 — Read official areas for the comparison (2.1): found for Rotterdam, Barcelona, São
  Paulo, Singapore and Zagreb; not found for Kraków, Tirana, Skopje, Bogotá, Nairobi and Jakarta.
- 2026-11-25 — The cell rule is now set per city (`cells_without_land`): `exclude` for Singapore
  and Jakarta only, `keep` for the other nine. Rebuilt every city and re-exported; no new download.
- 2026-11-25 — Generated data and tiles are no longer tracked in git. Before this change
  `git ls-files apps/web/public/data` listed 23 tracked files (4.36 MB at HEAD, added in commits
  abc88e6, 240786a and 481a691): the manifest, cities, records, indicators and sources JSON,
  `active.json`, `coverage.csv`, 11 boundary files and Rotterdam's grid and cell files. They were
  removed from the index with `git rm --cached` and stay on disk; `apps/web/public/data/releases/`
  and `docs/coverage.csv` are now in `.gitignore`. The old blobs stay in history (about 4 MB), which
  was not rewritten. Everything is rebuilt by `python -m moreless regenerate`.
- 2026-11-26 — GHS-POP R2023A epoch 2020, 100 m: nine tiles, 329,421,882 bytes, downloaded after the owner saw the exact URLs and sizes; population per cell computed for the eleven cities (not yet in the release).
- 2026-11-27 — City basemaps: eleven PMTiles files (481,077,397 bytes) cut from Protomaps build 20261127; tool go-pmtiles v1.31.2 installed in `tools/`.
- 2026-11-27 — World basemap (zoom 0–6, 45 MB) cut from Protomaps build 20261127; two Landsat scenes probed with small window reads (Singapore, Jakarta), nothing stored.
- 2026-11-28 — Basemap context files (eleven, 80.7 MB, zoom 0-12) cut from Protomaps build 20261127.
- 2026-12-01 — GHS-BUILT-S and -V R2023A E2020 100 m: 18 tiles, 314,996,423 bytes; M03 and M04 published for 11 cities.
- 2026-12-01 — Landsat C2 L2 surface temperature: 128 scenes read by window for 11 cities; C01, C02, C04 published.
- 2026-12-01 — Copernicus DEM GLO-30: 739,997,513 bytes; licence read in full and recorded.
- 2026-12-01 — Overture buildings 2026-11-18.0 for Rotterdam and Barcelona; M01, M06, M07 for these two cities.
- 2026-12-01 — OpenStreetMap extracts (Geofabrik) for 11 cities, 3,686,616,494 bytes; networks and amenities computed.
- 2026-12-03 — Overture buildings for the other nine cities; GTFS feeds for ten cities (São Paulo needs a key).
