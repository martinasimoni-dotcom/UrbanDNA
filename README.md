# The Moreless City — Urban DNA

Strumento per leggere la spazialità urbana di undici città attraverso dieci
dimensioni e settanta indicatori. Dashboard React + TypeScript con MapLibre,
pipeline Python riproducibile, contratto dati tracciabile.

La specifica completa è in [`.md`](.md); le decisioni di implementazione sono in
[`docs/methodology.md`](docs/methodology.md).

> **Stato attuale (Fase 2).** 11 città, 10 dimensioni, 70 indicatori e 1177
> righe del contratto dati. **Quattro indicatori sono calcolati su dati reali**
> per Rotterdam — copertura vegetata, arborea, d'acqua e frammentazione da ESA
> WorldCover 2021 sul perimetro amministrativo CBS 2024 — su una griglia di
> 18.562 celle a 250 m. I restanti 1173 record sono mancanti con un motivo
> registrato. Nove dimensioni su dieci non hanno alcun valore, e lo dichiarano.

| Indicatore | Rotterdam | Natura |
|---|---|---|
| G01 copertura vegetata | 44,45% | proxy |
| G02 copertura arborea | 19,89% | proxy |
| G03 copertura d'acqua | 25,24% | proxy |
| G06 frammentazione | 35,59 patch/km² | proxy |

Controllo esterno: la superficie terrestre derivata dalla classificazione è
219,83 km² contro i 218,42 km² ufficiali CBS, uno scarto dello 0,65%.

## Avvio rapido

```bash
# 1. Pipeline. shapely e pyproj sono nel nucleo (export legge i perimetri);
#    rasterio serve solo a `build`, che legge i raster.
pip install -e ".[dev]"
pip install rasterio                        # necessario solo per `build`

cd pipeline
python -m moreless audit --all-cities       # scrive docs/source-audit.csv

# Catena di acquisizione: prima il perimetro, poi il raster, poi il calcolo.
python -m moreless fetch --source src-L17-cbs-wijkbuurtkaart-2024   # 104 MB
python -m moreless fetch --city rotterdam --source src-G02-worldcover  # 55 MB
python -m moreless build --city rotterdam --indicators G01,G02,G03,G06

python -m moreless export --release draft   # scrive apps/web/public/data/releases/
python -m moreless validate --release draft

# 2. Frontend
cd ../apps/web
npm install
npm run dev                                  # http://localhost:5173
```

I dati scaricati finiscono in `data/raw/` con hash e metadati affiancati, esclusa
da git. Senza `build` la release si genera comunque, con tutti i record
mancanti: `export` non calcola nulla.

Il frontend legge gli artefatti di release come file statici: senza
`python -m moreless export` mostra un errore di caricamento, tenuto distinto da
un'assenza di dati.

### Basemap

MapLibre non fornisce una basemap globale di produzione. Copiare `.env.example`
in `.env` e indicare uno style URL di cui si accettano le condizioni d'uso:

```
VITE_BASEMAP_STYLE_URL=https://…/style.json
VITE_BASEMAP_ATTRIBUTION=© …
```

Senza questa variabile la mappa funziona su uno stile vuoto, dichiarato
nell'interfaccia. Nessuna chiave API va nel frontend.

## Comandi della pipeline

| Comando | Cosa fa |
|---|---|
| `python -m moreless audit --all-cities` | Audit del registro fonti → `docs/source-audit.csv` |
| `python -m moreless fetch --source src-L17-cbs-wijkbuurtkaart-2024` | Acquisizione di una fonte con cache, hash e metadati |
| `python -m moreless fetch --city rotterdam --source src-G02-worldcover` | Fonti che dipendono dall'AOI richiedono `--city` |
| `python -m moreless build --city rotterdam --indicators G01,G02,G03,G06` | Calcola solo gli indicatori dichiarati e con input eleggibili |
| `python -m moreless validate --release draft` | Schema, invarianti e unicità delle chiavi |
| `python -m moreless export --release draft` | Esportazione atomica della release |

`fetch` e `build` non inventano nulla: una fonte senza `resource_url` risolta,
senza licenza accertata o senza credenziali configurate produce una lacuna
dichiarata con il suo `missing_reason`, non un tentativo di aggiramento.

## Struttura

```
apps/web/src/components/   LandingDNA, WorldSelector, CityMap, LayerPicker, Legend,
                           AreaInspector, DNAProfile, IndicatorDetail, SourceDrawer,
                           DataGapExplorer, ComparePanel, ExportPanel, TableView
apps/web/src/map/          istanza MapLibre unica, layer della griglia, basemap
apps/web/src/data/         tipi, caricamento release, stato, formattazione
pipeline/moreless/adapters/    fetch con cache e hash; CBS, WorldCover, Zagreb ZET
pipeline/moreless/geometry/    lettura GeoPackage, AOI versionato, griglia metrica
pipeline/moreless/indicators/  matematica, copertura del suolo, registro, deposito
pipeline/moreless/quality/     validazione del contratto dati
pipeline/moreless/export/      costruzione atomica della release
config/cities.yml              11 città: CRS metrico, perimetro, fuso, codici
config/indicators.yml          70 indicatori: formula, unità, limiti, fonti
config/sources.yml             26 fonti: stato di verifica, licenza, note
config/feasibility_matrix.yml  matrice città × dimensione (§4 della specifica)
config/accessibility_profiles.yml  profili, tutti da revisione esperta
schemas/indicator-record.schema.json   contratto dati
data/raw|interim|processed/    cache immutabile e artefatti, esclusi da git
apps/web/public/data/releases/ manifest, JSON, coverage.csv, layers/, cells/
data/processed/aoi/            perimetri acquisiti e versionati (fuori da git)
docs/methodology.md            decisioni che modificano formule e perimetri
docs/source-audit.csv          audit delle fonti, esportabile
tests/                         test della pipeline (fixture solo per i test)
```

## Contratto dati

Una riga per `city_id + area_id + indicator_id + subseries + period +
method_version`. `null` significa mancante, soppresso, non applicabile o
copertura insufficiente — **mai zero**. Il motivo è sempre in `missing_reason`:
`not_sourced`, `access_blocked`, `license_pending`, `insufficient_coverage`,
`not_applicable`, `suppressed`, `incompatible_period`,
`incompatible_geography`, `download_failed`.

Due attributi restano distinti: la **natura del valore** (`evidence_type`:
osservato, proxy, mancante) e lo **stato di acquisizione** della fonte
(`verification_status` nel registro: V, R, L, I, N). Una fonte letta non è un
dato scaricato, e un dato scaricato non è pubblicabile se la licenza non è
accertata. Il Data Gap Explorer mostra questa catena senza fonderla.

## Test

```bash
python -m pytest                 # 216 test della pipeline
cd apps/web && npx vitest run    # 45 test del frontend
cd apps/web && npm run build     # typecheck + bundle
```

Coprono i criteri di accettazione verificabili senza dati reali: percentuali nei
limiti, NoData distinto da zero, conversione LST, denominatore zero, medie
pesate, soglie ed estremi, tile WorldCover su entrambi gli emisferi, coordinate
invertite segnalate e non corrette, pagina HTML di errore distinta da un file
dati, scenario stretto ≤ permissivo, ignoto che non diventa sì né no, confronto
rifiutato su periodi o metodi incompatibili, selezione condivisa nella URL,
nessuna dimensione vuota che mostri 0 o una barra piena.

## Che cosa serve per la Fase 3

Una popolazione di riferimento dichiarata (GHSL o WorldPop): è il denominatore di
ogni indicatore di accesso e il passo con il maggior effetto. Poi GHSL per la
morfologia, uno snapshot OSM o Overture congelato per rete e servizi, e le
statistiche CBS per buurt già presenti nel file scaricato (H01, H05, H07). Il
perimetro resta il collo di bottiglia per le altre dieci città. Il dettaglio, con
le decisioni che cambiano i denominatori, è in
[`docs/methodology.md`](docs/methodology.md).

## Limiti

L'audit delle fonti è del 23 novembre 2026 e non garantisce la disponibilità
futura dei servizi. Dieci fonti su ventisei hanno accesso incompleto o licenza
non accertata; nessuna acquisizione autenticata (LTA, CDS) è stata eseguita.

I valori pubblicati riguardano una sola città e quattro indicatori su settanta,
da una classificazione satellitare, quindi `proxy` e non osservati. Non sono
stati confrontati con rilievi locali di verde urbano, non c'è analisi di
sensibilità sulla griglia a 500 m e le soglie di pubblicazione non sono
validate. Il confronto con l'area terrestre ufficiale CBS è l'unico controllo
esterno eseguito. Le fixture esistono solo nei test e non entrano in nessuna
release.
