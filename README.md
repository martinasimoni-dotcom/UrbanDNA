# The Moreless City — Urban DNA

Strumento per leggere la spazialità urbana di undici città attraverso dieci
dimensioni e settanta indicatori. Dashboard React + TypeScript con MapLibre,
pipeline Python riproducibile, contratto dati tracciabile.

La specifica completa è in [`DOSSIER.md`](DOSSIER.md); le decisioni di implementazione sono in
[`docs/methodology.md`](docs/methodology.md).

> **Stato attuale (Fase 2).** 11 città, 10 dimensioni, 70 indicatori e 1177 righe del
> contratto dati. **Quattro indicatori sono calcolati su dati reali per tutte e undici
> le città**: copertura vegetata (G01), arborea (G02), d'acqua (G03) e frammentazione
> (G06), da ESA WorldCover 2021, su una griglia a 250 m. I perimetri sono ufficiali per
> Rotterdam (CBS e Kadaster, Observed) e da OpenStreetMap per le altre dieci (Proxy). I
> restanti 1.133 record sono mancanti con un motivo registrato; nove dimensioni su dieci
> non hanno alcun valore, e lo dichiarano.

I numeri per città, i controlli d'area con le fonti ufficiali e i limiti noti stanno nel
manifest della release e nel Method dialog. Ogni fonte scaricata, con URL esatto, licenza,
data, dimensione e hash, è in [`docs/SOURCES_LOG.md`](docs/SOURCES_LOG.md).

## Rigenerare i dati

I dati generati e le tile **non sono in git e non sono in Git LFS**: si rigenerano. Dopo
aver clonato il repository, un solo comando, da `pipeline/`:

```bash
pip install -e ".[dev]"
pip install rasterio scipy      # rasterio serve a `build`; scipy è facoltativo e accelera il calcolo

cd pipeline
python -m moreless regenerate --release draft
```

Il comando esegue, in quest'ordine e fermandosi al primo errore:

1. il perimetro ufficiale di Rotterdam (CBS e Kadaster, 108,7 MB);
2. i perimetri OpenStreetMap delle altre dieci città (circa 1,3 MB, una richiesta al secondo);
3. le tile WorldCover per tutte le città (14 tile, 992,8 MB), una alla volta, ciascuna
   confrontata con dimensione ed ETag del listing del bucket;
4. il calcolo di G01, G02, G03 e G06 per ogni città;
5. l'esportazione atomica in `apps/web/public/data/releases/` e la validazione.

In totale sono circa 1,1 GB di download e pochi minuti di calcolo. I file scaricati restano
in `data/raw/` come cache immutabile con hash: una seconda esecuzione non riscarica nulla, e
`--no-fetch` salta del tutto la parte 1–3 e rifà solo calcolo ed esportazione.

Due avvertenze:

- I perimetri OpenStreetMap vengono letti nella versione che la relazione ha in quel
  momento. Versione e data di ogni relazione sono registrate nei file in `data/raw/` e in
  `docs/SOURCES_LOG.md`. Per ricostruire la stessa release non va cancellato `data/raw/`.
- Su Windows va fermato il dev server prima dell'esportazione: tiene aperta
  `apps/web/public/` e blocca la sostituzione della release.

## Avvio rapido

```bash
# 1. Dati: vedi "Rigenerare i dati". Poi, a mano, i passi singoli se servono:
cd pipeline
python -m moreless audit --all-cities       # scrive docs/source-audit.csv
python -m moreless fetch --source src-L17-cbs-wijkbuurtkaart-2024
python -m moreless fetch --city all --source src-G10-osm-admin-boundaries
python -m moreless fetch --city all --source src-G02-worldcover
python -m moreless build --city rotterdam --indicators G01,G02,G03,G06
python -m moreless export --release draft
python -m moreless validate --release draft

# 2. Frontend
cd ../apps/web
npm install
npm run dev                                  # http://localhost:5173
```

Il frontend legge gli artefatti di release come file statici: senza
`python -m moreless regenerate` (o `export`) mostra un errore di caricamento, tenuto
distinto da un'assenza di dati. `build` non scarica mai: legge le tile dalla cache.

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
| `python -m moreless regenerate --release draft` | Rigenera tutto ciò che non è in git: download, calcolo di ogni città, esportazione, validazione |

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
python -m pytest                 # 259 test della pipeline
cd apps/web && npx vitest run    # 53 test del frontend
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
