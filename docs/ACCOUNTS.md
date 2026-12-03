# Sources that need your account

Five sources cannot be downloaded without an account of yours. The adapters are written and tested without network
and without invented data. Once a key exists, one command downloads the source and rebuilds the indicators that use it:

```bash
cd pipeline
python -m moreless keyed <tmb | sptrans | lta | era5 | infrared | all>
python -m moreless export --release draft     # then deploy as usual
```

Keys go in environment variables of your own terminal, never in a file in git and never in a chat. In PowerShell,
for the current window only:

```powershell
$env:TMB_APP_ID = "..." ; $env:TMB_APP_KEY = "..."
$env:LTA_ACCOUNT_KEY = "..."
$env:INFRARED_API_KEY = "..."
```

Status on 3 December 2026: none of the five has a key; every indicator that depends on them stays Missing with the
reason written, or uses the partial or unofficial feed already published (flagged).

| Source | Indicators | What it adds | Cost |
|---|---|---|---|
| TMB (Barcelona) | T02, T03, T04, T07 | metro and city buses; today only FGC and Rodalies (partial network) | free |
| SPTrans (São Paulo) | T02, T03, T04, T07 | São Paulo's buses; today no transit value at all | free |
| LTA DataMall (Singapore) | T02, T03, T04 | official bus stops, routes and dispatch frequencies; today a third-party feed | free |
| ERA5-Land, Copernicus CDS | C03, C07 (rainfall) | air temperature (mean, P95) and yearly rainfall, 2023-2025, city level, Proxy | free |
| Infrared.city | C05, C06, R04 | shade, radiation, wind, UTCI in one 1 km sample area per city | free tier 900 tokens; publishing needs written permission |

---

## 1. TMB — Barcelona metro and buses

- Portal: https://developer.tmb.cat/
- Steps: register on the portal, confirm the email, create an application; the portal shows its **app_id** and **app_key**.
- Feed used by the adapter: `https://api.tmb.cat/v1/static/datasets/gtfs.zip?app_id=…&app_key=…` (from the Mobility
  Database entry https://mobilitydatabase.org/feeds/gtfs/mdb-2359). Licence: not stated by TMB; it will be recorded
  in `docs/SOURCES_LOG.md` as read at download time.
- Then: `$env:TMB_APP_ID`, `$env:TMB_APP_KEY`, and `python -m moreless keyed tmb`.

## 2. SPTrans — São Paulo buses

- Portal: https://www.sptrans.com.br/desenvolvedores/
- Steps: create a developer account (Cadastro) and log in. The GTFS zip is downloaded from the logged-in developer
  area (the site uses a login session, not a key, so the download is done by hand in the browser).
- Then: `python -m moreless keyed sptrans --file C:\path\to\the\downloaded.zip`. The adapter checks that the
  file is a GTFS zip (stops, trips, stop_times, routes), copies it into the cache with its SHA-256 and rebuilds the
  transit indicators of São Paulo.
- Licence: CC BY 4.0 according to the Transitous aggregator, not stated by SPTrans: to be read on the portal.

## 3. LTA DataMall — Singapore buses

- Request form: https://datamall.lta.gov.sg/content/datamall/en/request-for-api.html
- Fields read on the form: Name, Email, Contact No, Company Name (optional); Purpose of Usage (tick **Research** or
  **Student Projects**), a description, a captcha; and the required acceptance of the Singapore Open Data Licence and
  the Terms of Service. The page does not say how the key is delivered (expect an email).
- Then: `$env:LTA_ACCOUNT_KEY` and `python -m moreless keyed lta`.
- What the adapter does (endpoints from the API User Guide v6.11, 30 Oct 2026): it downloads BusStops, BusServices and
  BusRoutes (header `AccountKey`, 500 records a call, `$skip` paging) and turns them into a GTFS-shaped file: LTA's
  stops, services and stop order; each stop's weekday first-bus time; departures from the published dispatch bands
  with the **midpoint** of each range (flagged). It then replaces the third-party feed. MRT is not in these datasets.
- Licence: Singapore Open Data Licence v1.0. The attribution notice and the link to the licence go on the Sources page.

## 4. ERA5-Land — Copernicus Climate Data Store

- Site: https://cds.climate.copernicus.eu/ (dataset https://cds.climate.copernicus.eu/datasets/reanalysis-era5-land)
- Steps:
  1. create an ECMWF account and log in on the CDS;
  2. open the dataset page, tab **Download**, and accept the Terms of Use at the bottom of the form ("One must agree
     to the Terms of Use of a dataset before downloading any data out of it");
  3. open https://cds.climate.copernicus.eu/how-to-api and copy the two lines shown there (`url: …` and
     `key: <your token>`) into the file `C:\Users\<you>\.cdsapirc`;
  4. `pip install "cdsapi>=0.7.7" h5py` (also listed as the `keyed` extra in `pyproject.toml`).
- Then: `python -m moreless keyed era5` (or `--city rotterdam` to try one city first). 16 small requests per city:
  temperature one quarter at a time, precipitation once a day at 00 UTC (daily totals, never overlapping
  accumulations). The CDS queues requests: expect minutes to hours.
- To check on the first run: the keys `area` and `download_format` follow the CDS form. If the CDS rejects them, copy
  the form's "Show API request code" and send it to me; nothing is published from a failed request.
- Licence: CC BY 4.0, DOI 10.24381/cds.e2161bac.

## 5. Infrared.city — shade, radiation, wind, comfort

- Site: https://infrared.city/ (SDK docs https://infrared.city/docs/sdk/)
- Steps:
  1. create an account (the free tier, 900 tokens valid 42 days, is enough for one 1 km area per city) and create an
     API key; set `$env:INFRARED_API_KEY`;
  2. write to **info@infrared.city** asking for written permission to publish derived maps and numbers in a public
     thesis app. The terms read so far say nothing about publishing results;
  3. when the answer is yes, record it in `config/infrared_permission.yml`:
     `granted: true`, `date: YYYY-MM-DD`, `reference: <who wrote and how>`;
  4. draw the sample areas (one polygon per city, about 1 km × 1 km) into `config/infrared_areas.geojson`, with
     `city_id` in the properties. The neighbourhoods proposed in `docs/INDICATOR_PLAN.md` §6.3 are names only.
- Then: `python -m moreless keyed infrared` checks the key (`GET /v2/health`, costs no tokens), the permission and the
  areas, and says what is missing.
- **Not yet automatic:** simulations are submitted through Infrared's SDK. The docs give SDK methods, not raw HTTP
  paths, so the adapter runs no simulation until the SDK is installed and its calls are checked against its reference
  page. Building heights in each area must be checked too (Overture's height coverage is not published).
