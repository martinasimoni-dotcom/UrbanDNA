# The Moreless City — Urban DNA

Strumento per leggere la spazialità urbana di undici città attraverso dieci
dimensioni e settanta indicatori. Dashboard React + TypeScript con MapLibre,
pipeline Python riproducibile, contratto dati tracciabile.

La specifica completa è in [`.md`](.md); le decisioni di implementazione sono in
[`docs/methodology.md`](docs/methodology.md).

> **Stato attuale.** Questa release pubblica la struttura: 11 città, 10
> dimensioni, 70 indicatori e 1177 righe del contratto dati, **tutte con valore
> `null` e un motivo di lacuna registrato**. Nessun valore urbano è stato
> calcolato, nessun layer di mappa è pubblicato e nessuna città è dichiarata
> coperta. È il risultato previsto per la Fase 1: la tracciabilità delle lacune,
> non una falsa completezza.

## Avvio rapido

```bash
# 1. Pipeline: audit delle fonti e generazione della release
pip install -e ".[dev]"
cd pipeline
python -m moreless audit --all-cities      # scrive docs/source-audit.csv
python -m moreless export --release draft  # scrive apps/web/public/data/releases/draft/
python -m moreless validate --release draft

# 2. Frontend
cd ../apps/web
npm install
npm run dev                                 # http://localhost:5173
```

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
| `python -m moreless fetch --city zagreb --source src-L10-zagreb-zet-stops` | Acquisizione di una fonte con cache, hash e metadati |
| `python -m moreless build --city rotterdam --indicators G01,G02,G03` | Calcola solo gli indicatori con funzione registrata e input eleggibili |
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
apps/web/src/map/          istanza MapLibre unica, PMTiles, risoluzione basemap
apps/web/src/data/         tipi, caricamento release, stato, formattazione
pipeline/moreless/adapters/    fetch con cache e hash; WorldCover, Zagreb ZET
pipeline/moreless/indicators/  matematica condivisa e registro delle funzioni
pipeline/moreless/quality/     validazione del contratto dati
pipeline/moreless/export/      costruzione atomica della release
config/cities.yml              11 città: CRS metrico, perimetro, fuso, codici
config/indicators.yml          70 indicatori: formula, unità, limiti, fonti
config/sources.yml             25 fonti: stato di verifica, licenza, note
config/feasibility_matrix.yml  matrice città × dimensione (§4 della specifica)
config/accessibility_profiles.yml  profili, tutti da revisione esperta
schemas/indicator-record.schema.json   contratto dati
data/raw|interim|processed/    cache immutabile e artefatti, esclusi da git
apps/web/public/data/releases/ manifest, JSON, coverage.csv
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
python -m pytest            # 80 test della pipeline
cd apps/web && npx vitest run   # 18 test del frontend
cd apps/web && npm run build    # typecheck + bundle
```

Coprono i criteri di accettazione verificabili senza dati reali: percentuali nei
limiti, NoData distinto da zero, conversione LST, denominatore zero, medie
pesate, soglie ed estremi, tile WorldCover su entrambi gli emisferi, coordinate
invertite segnalate e non corrette, pagina HTML di errore distinta da un file
dati, scenario stretto ≤ permissivo, ignoto che non diventa sì né no, confronto
rifiutato su periodi o metodi incompatibili, selezione condivisa nella URL,
nessuna dimensione vuota che mostri 0 o una barra piena.

## Che cosa serve per la Fase 2

In ordine di dipendenza: un confine amministrativo ufficiale versionato, una
popolazione di riferimento dichiarata, WorldCover 2021 sull'AOI per il primo
layer reale (G01 copertura vegetata), uno snapshot OSM o Overture congelato per
rete e servizi, e la produzione di tile XYZ o PMTiles per il browser. Il
dettaglio è in [`docs/methodology.md`](docs/methodology.md).

## Limiti

L'audit delle fonti è del 23 novembre 2026 e non garantisce la disponibilità
futura dei servizi. Dieci fonti su venticinque hanno accesso incompleto o
licenza non accertata. Nessun bulk download, nessuna acquisizione autenticata
(LTA, CDS) e nessuna validazione statistica sono stati eseguiti. Le fixture
esistono solo nei test e non entrano in nessuna release.
