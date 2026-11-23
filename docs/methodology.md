# Metodologia e decisioni di implementazione

Versione del metodo: `1.0.0` · Audit delle fonti: 23 novembre 2026 · Release:
`draft`

Questo documento registra le scelte che modificano formule, perimetri,
popolazioni di riferimento o criteri di confronto, come richiesto dalla
specifica. Chi legge un valore deve poter risalire alla decisione che lo ha
prodotto.

## 1 Cosa contiene questa release

La release `draft` pubblica la **struttura** del progetto e **non contiene
nessun valore urbano**:

| Elemento | Stato |
|---|---|
| Città | 11, con ID immutabili |
| Categorie | 10, con palette identitaria |
| Indicatori di primo livello | 70 |
| Righe del contratto dati | 1177 (770 di primo livello + 407 sottoserie) |
| Record con un valore | 0 |
| Layer di mappa pubblicati | 0 |
| Indicatori con funzione di calcolo registrata | 0 |

Non è un difetto dell'implementazione: nessun input è stato acquisito e
validato, quindi ogni record nasce mancante con un `missing_reason` motivato.
Promuovere un record senza l'input corrispondente produrrebbe esattamente la
falsa completezza che la specifica vieta.

Distribuzione dei motivi di lacuna nella release corrente:

| Motivo | Record | Significato |
|---|---|---|
| `not_sourced` | 1095 | Fonte individuata ma nessun file scaricato e validato |
| `license_pending` | 63 | Licenza o condizioni di riuso non accertate |
| `access_blocked` | 19 | Pagina ufficiale irraggiungibile (403, 502, timeout) |

## 2 Decisioni che modificano le formule

### 2.1 Centro delle città

La specifica richiede che il centro derivi dalla geometria del perimetro. Nessun
perimetro ufficiale è acquisito, quindi `center` resta `null` per tutte e undici
le città. L'interfaccia posiziona i marker su `label_point`, un **punto di
etichetta approssimato** marcato `evidence_type: proxy` e
`provenance: approximate_label_point`. Non è un centroide e non va usato per
calcoli: serve solo a collocare un'etichetta nella mappa mondiale.

### 2.2 CRS di analisi per città

Le aree non si calcolano in EPSG:4326 né in EPSG:3857. Ogni città dichiara un
CRS metrico locale in `config/cities.yml`. Dove esiste un sistema nazionale
consolidato è stato preferito (Rotterdam EPSG:28992, Kraków EPSG:2180, Zagreb
EPSG:3765, Singapore EPSG:3414, São Paulo EPSG:31983); altrove è stata scelta la
zona UTM corrispondente (Tirana e Skopje EPSG:32634, Bogotá EPSG:32618, Nairobi
EPSG:32737, Jakarta EPSG:32748, Barcelona EPSG:25831). Queste scelte vanno
riviste con il perimetro ufficiale alla mano: una zona UTM ai margini introduce
distorsioni che per ora non sono state quantificate.

### 2.3 Griglia

Celle di 250 m con analisi di sensibilità a 500 m, origine fissata dalla regola
`snap_to_multiples_of_250m_in_city_analysis_crs` e versionata come
`grid-1.0.0`. La regola è dichiarata come tale perché l'origine assoluta dipende
dal CRS di ciascuna città: non esiste una griglia comune alle undici città, e il
confronto internazionale avviene fra indicatori con definizioni omogenee, non
fra celle geometricamente identiche.

### 2.4 Righe di primo livello e sottoserie

La specifica chiede 770 righe città × indicatore e righe *aggiuntive* per le
sottoserie. L'implementazione mantiene quindi sempre la riga di primo livello
(`subseries: null`) e aggiunge una riga per ciascuna sottoserie dichiarata nel
catalogo — anche quando la sottoserie scompone completamente l'indicatore, come
in C07 (precipitazione ed esposizione alluvionale) o H07 (elettricità e gas).

### 2.5 Sottoserie con natura diversa dall'indicatore

C07 è l'unico indicatore in cui due sottoserie hanno natura diversa: il ramo
precipitazione è P da ERA5-Land, il ramo esposizione alluvionale è M senza mappa
di hazard, scenario e tempo di ritorno. Il catalogo lo registra a livello di
sottoserie (`evidence_default` e `default_missing_reason` per singola serie), non
a livello di indicatore, così il ramo disponibile non eredita la lacuna
dell'altro e viceversa.

### 2.6 Indicatori strutturalmente mancanti

Sette indicatori restano `M` per limite metodologico, non per mancanza di
acquisizione, e lo restano in tutte le città anche dopo il download delle fonti:

| ID | Perché |
|---|---|
| G07 | Nessun layer di impermeabilità; la classe built-up di WorldCover è un proxy distinto |
| C05 | Radiazione e ombra richiedono una simulazione validata con 3D, alberi e meteo |
| C06 | UTCI richiede aria, umidità, vento e temperatura media radiante |
| H06 | Nessun registro EPC; le classi nazionali non sono omogenee |
| F03 | Il sovraccarico richiede la distribuzione congiunta di costi e redditi |
| S06 | Servono tariffe, esenzioni e condizioni di accesso |
| R04 | L'ombra non si deduce dalla copertura arborea |

`infer_missing_reason` dà priorità a questi limiti su qualunque stato di
accesso, perché un download non li risolve.

### 2.7 Pertinenza delle fonti locali

Una fonte locale non vale per le altre città: `applicable_sources` filtra per
`city_ids`, altrimenti citare L11 (asili di Zagabria) renderebbe A02
apparentemente fattibile a Nairobi. È coperto da test.

### 2.8 Zero e null

Un conteggio pari a zero è ammesso solo con copertura dichiarata: la validazione
rifiuta `value: 0` senza `coverage_fraction`. Nessun POI in OSM significa nessun
POI mappato, non assenza certa di servizi.

## 3 Accessibilità

I profili in `config/accessibility_profiles.yml` hanno stato
`draft_requires_expert_review` e non sono utilizzabili in produzione: nessuna
soglia proposta è una certificazione normativa. Il profilo `wheelchair` non
dichiara alcuna velocità, perché riusare i 4.8 km/h del profilo pedonale
ordinario sarebbe un errore di sostanza.

Ignoto resta ignoto: nello scenario stretto gli attributi sconosciuti sono
esclusi, nel permissivo sono inclusi, e in nessuno dei due un elemento non
conforme diventa raggiungibile. La coppia stretto/permissivo è un **intervallo
informativo, non probabilistico**. Il profilo per persone cieche o ipovedenti ha
attributi e rilievi propri e non riusa quello wheelchair.

## 4 Confronto e indice

Il confronto fra città viene **rifiutato** quando differiscono versione di
metodo, periodo del fenomeno, unità o supporto nativo, oppure quando meno di due
città hanno un valore pubblicato. È implementato in `compatibility()` e coperto
da test.

L'Urban Quality Index è disattivato e non implementato, come previsto dal primo
rilascio. La normalizzazione descrittiva `robust_normalise` esiste nel modulo
matematico ma non è usata da nessun artefatto: quando q95 = q05 restituisce
`null`, cioè dichiara la variabile costante invece di produrre una classifica.
Nessun ranking delle undici città è previsto prima dell'armonizzazione.

## 5 Scelte dell'interfaccia

- **Basemap**: MapLibre non fornisce una basemap globale di produzione. Senza
  `VITE_BASEMAP_STYLE_URL` la mappa usa uno stile vuoto dichiarato
  nell'interfaccia. Non è stato inserito nessun servizio di tile di default, per
  non vincolare il progetto a condizioni d'uso non lette.
- **Perimetro**: non viene disegnata nessuna bounding box al posto del confine,
  perché una bounding box non è la città. La mappa urbana dichiara il perimetro
  come non acquisito.
- **Dato mancante**: grigio tratteggiato con il testo "Dato non disponibile" più
  il motivo. Le bande del DNA senza dati mostrano una traccia tratteggiata
  vuota, mai una barra piena né uno zero.
- **Colore**: la palette identifica le dimensioni e non è una scala basso–alto;
  ogni categoria porta sempre ID e etichetta accanto al colore.
- **Landing**: la struttura DNA è etichettata "Schema illustrativo"; la geometria
  è deterministica e non deriva da dati, così non può essere letta come un
  valore.
- **Stati distinti**: caricamento, errore di rete e assenza di dato hanno tre
  presentazioni diverse. Un errore `fetch` non viene mai mostrato come "nessun
  dato".
- **Fallback**: vista tabellare sempre disponibile, attivata automaticamente
  quando WebGL non è disponibile.

## 6 Cosa manca per la Fase 2

In ordine di dipendenza:

1. Confine amministrativo ufficiale per almeno una città, con versione. Senza
   AOI nessun adapter raster può selezionare le tile.
2. Popolazione (GHSL o WorldPop, scelta dichiarata e non alternata fra
   quartieri) come denominatore di ogni indicatore di accesso.
3. WorldCover 2021 v200 sull'AOI per G01–G03 e G06: è il primo layer previsto e
   l'indicatore comune della prima mappa.
4. Snapshot OSM o Overture congelato per la rete e i servizi, con
   deduplicazione dichiarata.
5. Tile raster XYZ o PMTiles per il browser: un COG non va passato a un normale
   source raster MapLibre.

## 7 Limiti di questa verifica

L'audit del 23 novembre 2026 ha letto pagine, schede e documentazione; non ha
eseguito bulk download, non ha usato credenziali LTA o CDS e non ha validato
statisticamente alcun corpus. Dieci fonti su venticinque hanno accesso
incompleto o licenza non accertata. L'audit va rieseguito prima della prima
release e a ogni aggiornamento dei dati, con snapshot e changelog: una modifica
al metodo o a una fonte non deve riscrivere silenziosamente vecchie mappe.
