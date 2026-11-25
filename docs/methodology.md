# Metodologia e decisioni di implementazione

Versione del metodo: `1.0.0` · Audit delle fonti: 23 novembre 2026 · Release:
`draft`

Questo documento registra le scelte che modificano formule, perimetri,
popolazioni di riferimento o criteri di confronto, come richiesto dalla
specifica. Chi legge un valore deve poter risalire alla decisione che lo ha
prodotto.

## 1 Cosa contiene questa release

| Elemento | Stato |
|---|---|
| Città | 11, con ID immutabili |
| Città con perimetro ufficiale acquisito | 1 (Rotterdam) |
| Categorie | 10, con palette identitaria |
| Indicatori di primo livello | 70 |
| Indicatori con funzione di calcolo | 4 (G01, G02, G03, G06) |
| Righe del contratto dati | 1177 (770 di primo livello + 407 sottoserie) |
| Record con un valore pubblicato | 4, tutti per Rotterdam |
| Celle della griglia a 250 m pubblicate | 18.562 su 4 indicatori |
| Layer di mappa pubblicati | 4 |

I 1173 record restanti sono mancanti con un motivo registrato: 1091
`not_sourced`, 63 `license_pending`, 19 `access_blocked`. Dieci dimensioni su
dieci restano visibili nell'interfaccia; nove su dieci non hanno alcun valore, e
lo dichiarano.

## 2 Fase 2: la catena di acquisizione eseguita

### 2.1 Il perimetro viene prima di tutto

Nessun indicatore raster è calcolabile senza un AOI, e un AOI richiede un
confine. L'ordine seguito è stato: confine ufficiale → copertura del suolo →
griglia → indicatori → pubblicazione.

L'URL del file CBS non è stato costruito per convenzione: è stato risolto
leggendo la pagina ufficiale della Wijk- en Buurtkaart 2024, che pubblica
`WijkBuurtkaart_2024_v2.zip` (104 MB, GeoPackage) e dichiara la condizione di
riuso, cioè la citazione di CBS e Kadaster. La fonte è registrata come
`src-L17-cbs-wijkbuurtkaart-2024`, distinta dalla tabella statistica 85984NED
(L01), perché sono due prodotti diversi.

Il GeoPackage viene letto con `sqlite3` più Shapely, senza GeoPandas né Fiona: un
GeoPackage è un database SQLite e i nomi dei layer si leggono da
`gpkg_contents`, non si indovinano. Questo tiene la pipeline installabile anche
dove le ruote geospaziali non esistono.

### 2.2 Due righe per comune, e una è tutta soppressa

Il layer `gemeenten` contiene **due** righe per Rotterdam:

| Riga | Area geometrica | Attributi |
|---|---|---|
| parte statistica | 294,03 km² | reali (670.610 abitanti, 324.597 alloggi) |
| acqua esterna | 30,11 km² | tutti a `-99997` |

`-99997` è un codice di soppressione del produttore, non un numero: trattarlo
come valore darebbe aree e popolazioni negative. Viene letto come `null`.

**Decisione che cambia i denominatori**: il perimetro di analisi è la sola parte
statistica (294,03 km²). L'acqua esterna entra nel perimetro amministrativo
(324,14 km²) ma non nei denominatori, perché è una superficie senza popolazione e
senza statistiche.

**Controllo di massa**: 294,03 + 30,11 = 324,14 km², che riproduce
`oppervlakte_totaal_in_ha` con uno scarto di 0,41 ha su 32.414. L'adapter
rifiuta di salvare l'AOI se lo scarto supera un ettaro.

### 2.3 A_land non è l'area del perimetro

L'area ufficiale di terra è 218,42 km², mentre il perimetro di analisi misura
294,03 km²: la differenza sono 75,6 km² di acque interne, porto compreso.
Confondere i due valori gonfierebbe del 35% il denominatore di ogni indicatore
di copertura.

`A_land` viene quindi derivato dalla classificazione del suolo, come area valida
meno la classe acqua, e **confrontato** con il valore ufficiale come controllo di
qualità, non corretto su di esso:

| Grandezza | Valore |
|---|---|
| A_land da WorldCover | 219,83 km² |
| A_land ufficiale CBS | 218,42 km² |
| Scarto | +0,65% |

Uno scarto sotto l'uno percento fra una classificazione satellitare a 10 m e una
misura catastale è un risultato atteso, e il fatto che sia piccolo è la prova che
riproiezione, ritaglio e conteggio sono allineati. Lo scarto resta pubblicato nel
manifest: non viene assorbito.

### 2.4 Nomi delle tile risolti, non indovinati

Le tile WorldCover sono distribuite su un prefisso S3. La convenzione di
denominazione potrebbe cambiare fra release, e indovinarla produrrebbe 404
silenziosi o, peggio, il file di un'altra epoca. L'adapter elenca il bucket
pubblico, mette in cache il listing e risolve il nome della tile che serve; se
una tile richiesta dall'AOI non compare nel listing, dichiara una lacuna.

Per Rotterdam serve una sola tile, `N51E003`, 54,6 MB, con SHA256 registrato.

### 2.5 Conteggi nel CRS metrico, non in gradi

Il raster arriva in EPSG:4326. Prima di contare qualunque pixel viene
riproiettato in EPSG:28992, il CRS metrico locale di Rotterdam, con **nearest
neighbour**, perché è un raster categorico e una media di codici di classe non
significa nulla.

La griglia di destinazione è allineata a multipli di 250 m nel CRS di analisi,
così ogni cella contiene esattamente 25×25 pixel da 10 m: nessun pixel viene
spalmato fra due celle. La rasterizzazione dell'AOI produce 2.940.356 pixel
interni, cioè 294,04 km² contro i 294,03 km² della geometria: la maschera è
fedele al perimetro.

### 2.6 Denominatori distinti per indicatore

| Indicatore | Numeratore | Denominatore | Valore per Rotterdam |
|---|---|---|---|
| G01 copertura vegetata | classi 10, 20, 30, 40, 90, 95, 100 | superficie terrestre valida | 44,45% |
| G02 copertura arborea | classe 10 | superficie terrestre valida | 19,89% |
| G03 copertura d'acqua | classe 80 | area valida **totale** | 25,24% |
| G06 frammentazione | patch vegetali | A_land in km² | 35,59 patch/km² |

G03 usa un denominatore diverso da G01 e G02, come prescrive il catalogo.
Usare lo stesso per tutti darebbe numeri plausibili e sbagliati.

G01 **include i coltivi** (classe 40, 1,79% dell'area): è una scelta del
catalogo e l'interfaccia la dichiara, perché "verde" e "vegetazione agricola"
non sono la stessa cosa per chi legge una mappa urbana.

### 2.7 Celle pubblicate e celle in lacuna

Delle 5.081 celle che intersecano l'AOI, 5.008 superano le soglie di
pubblicazione e 73 no. Le soglie sono progettuali e da validare con analisi di
sensibilità:

- copertura minima dell'80% della parte interna all'AOI con classificazione
  valida;
- almeno 25 pixel di AOI nella cella, cioè il 4% della sua superficie, perché
  una scheggia di perimetro produce un valore rumoroso.

Per G01 le celle con valore sono 4.518 e 563 restano in lacuna: oltre alle 73
sotto soglia, sono celle **interamente d'acqua**, dove la superficie terrestre è
zero. Il denominatore nullo produce `null`, non 0%: non esiste terra su cui
misurare il verde. È lo stesso motivo per cui G06 è nullo in quelle celle,
mentre G03 vale 100%.

### 2.8 G06 e il taglio al bordo della cella

Le patch vegetali si contano con connettività a 8 vicini e area minima di 100 m²,
che a 10 m di risoluzione è un pixel. Le patch vengono **tagliate al bordo della
cella**: una macchia che attraversa due celle viene contata in entrambe. È la
convenzione dichiarata per il supporto di cella; il valore cittadino, 35,59
patch/km², è invece calcolato su tutto l'AOI con 7.824 patch e non è la media
delle celle.

### 2.9 Un bug trovato dalla validazione

La validazione dei file per cella, aggiunta prima della pubblicazione, ha
intercettato un difetto reale: numeratori e denominatori venivano arrotondati a
un decimale fisso. Per G06 il denominatore è l'area di una cella in km², cioè
circa 0,0287, che arrotondato diventa `0.0`. La release avrebbe pubblicato 1.473
celle con un denominatore zero accanto a un valore valido.

La correzione arrotonda a sei cifre significative invece che a decimali fissi,
perché le quattro grandezze vivono su scale che differiscono di sei ordini di
grandezza. Il caso è coperto da un test di regressione.

## 3 Decisioni che modificano le formule

### 3.1 Centro delle città

Il centro deve derivare dalla geometria. Per Rotterdam è ora il centroide del
perimetro di analisi, 4,3046 E 51,9269 N, marcato
`centroid_of_analysis_geometry`. È sensibilmente a ovest del punto di etichetta
usato prima (4,4777 E) perché il comune si estende lungo il porto fino a
Maasvlakte: è esattamente il tipo di errore che il punto di etichetta proxy
poteva introdurre, e per cui era marcato come proxy.

Le altre dieci città non hanno perimetro, quindi `center` resta `null` e
l'interfaccia usa `label_point`, dichiarato proxy. La mappa mondiale distingue i
due casi nella didascalia e nella tabella.

I config non vengono riscritti dalla pipeline: `boundary_version` e `center`
restano `null` in `config/cities.yml`, e il valore acquisito vive
nell'artefatto AOI in `data/processed/aoi/`. Rotterdam dichiara soltanto
`acquired_by_adapter`.

### 3.2 CRS di analisi per città

Le aree non si calcolano in EPSG:4326 né in EPSG:3857. Ogni città dichiara un
CRS metrico locale. Dove esiste un sistema nazionale consolidato è stato
preferito (Rotterdam EPSG:28992, Kraków EPSG:2180, Zagreb EPSG:3765, Singapore
EPSG:3414, São Paulo EPSG:31983); altrove è stata scelta la zona UTM
corrispondente. Queste scelte vanno riviste con il perimetro alla mano: per
Rotterdam il CRS dichiarato coincide con quello del file CBS, e l'adapter si
rifiuta di procedere se i due divergono.

### 3.3 Griglia

Celle di 250 m con sensibilità a 500 m, origine allineata a multipli di 250 m nel
CRS di analisi, versione `grid-1.0.0`. Gli ID di cella derivano dalle coordinate
assolute (`g250-273-1786`), non dalla posizione nel bbox: restano stabili fra
release anche se il perimetro cambia, come richiede il join fra tile e dettaglio.

Non esiste una griglia comune alle undici città: il confronto internazionale
avviene fra indicatori con definizioni omogenee, non fra celle geometricamente
identiche.

### 3.4 Righe di primo livello e sottoserie

La specifica chiede 770 righe città × indicatore e righe *aggiuntive* per le
sottoserie. La riga di primo livello (`subseries: null`) resta sempre presente.

Quando un indicatore viene calcolato, il suo segnaposto mancante viene
**sostituito**, non affiancato: l'abbinamento ignora `period` e
`method_version`, perché il segnaposto nasce senza periodo mentre il record
calcolato porta quello del fenomeno. Confrontare la chiave completa lascerebbe in
release due righe per lo stesso indicatore, una vuota e una piena.

### 3.5 Sottoserie con natura diversa dall'indicatore

C07 è l'unico indicatore con due sottoserie di natura diversa: il ramo
precipitazione è P da ERA5-Land, il ramo esposizione alluvionale è M senza mappa
di hazard. Il catalogo lo registra a livello di sottoserie, così il ramo
disponibile non eredita la lacuna dell'altro.

### 3.6 Indicatori strutturalmente mancanti

Sette indicatori restano `M` per limite metodologico, non per mancata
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
accesso, perché un download non li risolve. In particolare G07 resta M **anche
ora** che WorldCover è acquisito: la classe built-up è il 39,96% dell'area di
Rotterdam, ma "costruito" non è "impermeabile".

### 3.7 Pertinenza delle fonti locali

Una fonte locale non vale per le altre città: `applicable_sources` filtra per
`city_ids`, altrimenti citare L11 (asili di Zagabria) renderebbe A02
apparentemente fattibile a Nairobi. È coperto da test.

### 3.8 Zero e null

Un conteggio pari a zero è ammesso solo con copertura dichiarata: la validazione
rifiuta `value: 0` senza `coverage_fraction`. Nelle celle pubblicate uno zero è
una misura reale, per esempio G02 a zero dove non c'è un solo pixel di chioma, e
la copertura della cella è registrata accanto al valore.

### 3.9 Perimetri delle altre dieci città

**Fonte.** OpenStreetMap, relazioni amministrative, per le dieci città senza confine
ufficiale acquisito dal produttore. Rotterdam resta sul confine CBS e Kadaster.

Scartate dopo aver letto le licenze alla fonte:

- GADM: "Redistribution or commercial use is not allowed without prior permission".
  Disegnare il confine in una mappa pubblica è ridistribuirlo.
- geoBoundaries: il dataset è CC BY 4.0 / ODbL, ma la prova di licenza per singolo
  confine è disomogenea (Colombia "noted by CC icon on web page", Macedonia "noted in
  metadata tab", Brasile e Indonesia senza dettaglio, Singapore etichettato ODbL con una
  nota che rimanda a un'altra licenza). Non ha inoltre il municipio attuale di Tirana.

Ogni relazione è scelta per `admin_level` e confermata sui tag della relazione stessa
(`admin_level` e `wikidata`, letti dall'API OSM), non per nome: una relazione che non
corrisponde ferma la città invece di disegnare l'unità sbagliata. L'esito è **Proxy**:
mappato dalla comunità, non pubblicato dall'autorità. Versione e data di ogni relazione
sono registrate in `docs/SOURCES_LOG.md`.

**Bogotá.** Scelta del titolare del progetto, non del dossier, che non tratta il caso:

| | Area | Relazione |
|---|---|---|
| Perimetro di analisi (parte urbana) | 393,40 km² | 7426387, livello 7 |
| Perimetro amministrativo (Distrito Capital) | 1.630,09 km² | 12893646, livello 4 |

La parte urbana è il 24,1% del distretto ed è contenuta al 100% nel distretto. Il distretto
resta registrato come perimetro amministrativo, come il dossier chiede di distinguere dal
perimetro di analisi. Conseguenza da ricordare: le fonti sociali previste (DADEP per
localidad, DANE per manzana) coprono tutto il distretto, Sumapaz compreso, quindi non si
uniscono al perimetro urbano con un semplice ritaglio e richiedono l'avviso di scala.

**Il perimetro non è la terra.** Alcuni perimetri OSM includono il mare. Si applica la regola
di Rotterdam: `A_land` si deriva dalla classificazione del suolo, non dall'area del perimetro.

| Città | Area del perimetro | Nota |
|---|---|---|
| Singapore | 1.662,45 km² | tre parti; confine nazionale con acque territoriali |
| Jakarta | 6.589,56 km² | un solo poligono fino a 5,0° S: **include le isole** (Kepulauan Seribu) e il mare |
| Barcelona | 101,27 km² | segue la costa |

L'area di terra di queste città si conosce solo dopo aver acquisito WorldCover. Con celle
da 250 m, un perimetro che include il mare produrrebbe circa 105.000 celle per Jakarta e
26.600 per Singapore, troppe per un GeoJSON da servire al browser. La regola per le celle
di mare aperto (non pubblicarle, o segnarle `not_applicable`) è una **decisione aperta**.

### 3.10 WorldCover per tutte le città: download verificati e celle senza terra

**Download.** Le 14 tile (992,8 MB) sono state scaricate una alla volta, nell'ordine delle
città, con arresto al primo errore, e ciascuna è stata confrontata con dimensione ed ETag del
listing del bucket. Gli ETag sono multiparte: sono stati riprodotti dai byte scaricati come MD5
dell'MD5 di ogni parte da 8 MiB, e coincidono tutti (S27W048, a parte singola, con MD5
semplice). Una tile già in cache viene ricontrollata, non data per buona. Un ETag multiparte
che non si riesce a riprodurre ferma il download senza cancellare il file, perché
l'inconcludenza non è una prova di corruzione; un file di dimensione errata viene cancellato.

`build` non scarica mai: legge le tile solo dalla cache (`cached_tiles`) e, se ne manca una,
dichiara la lacuna. Il download involontario di una tile da parte di un test, prima
dell'approvazione, è descritto in `docs/SOURCES_LOG.md`.

**Celle senza terra: regola per città.** Una cella da 250 m i cui pixel classificati dentro il
perimetro sono tutti acqua non ha terra da misurare. Che cosa succede lo decide
`cells_without_land` in `config/cities.yml`, città per città:

- `exclude` (solo **Singapore e Jakarta**, perimetri che includono il mare: circa il 58% e il
  90%): la cella è `not_applicable`, non viene disegnata, non viene pubblicata e non entra nei
  totali di città.
- `keep` (le altre nove): la cella resta pubblicata. La copertura d'acqua (G03) vale 100% e
  G01, G02 e G06 sono `not_applicable` lì: non una lacuna. La mappa la disegna piatta e scura,
  non tratteggiata, e il conteggio è separato da quello delle lacune.

In entrambe le modalità una cella con anche solo un po' di terra resta pubblicata, con G01, G02
e G06 calcolati sulla terra della cella; G03 mantiene la definizione del catalogo (acqua
sull'area valida della cella). Una cella non classificata abbastanza (meno dell'80% dei pixel)
o che è solo una scheggia di perimetro è una lacuna: "senza terra" ha senso solo dove la
classificazione c'è. La regola è nel manifest (`cell_rules`, `cells_without_land`) e il Method
dialog la mostra da lì.

*Perché per città.* La prima versione valeva per tutte. A São Paulo cancellava gli invasi
Billings e Guarapiranga, la maggiore acqua interna della città, che comparivano come buchi
vuoti nella mappa della copertura d'acqua, e portava G03 di Rotterdam dal 25,24% al 17,68%
perché fiume e bacini del porto uscivano dai totali. Il titolare del progetto ha deciso di
limitarla ai due perimetri con mare. Le celle di sola acqua delle altre città avevano inoltre,
nella release precedente, il motivo `insufficient_coverage`, che era sbagliato: ora è
`not_applicable`.

| Città | Modo | Celle nel perimetro | Con terra | Solo acqua (tenute) | Escluse | In lacuna |
|---|---|---|---|---|---|---|
| Rotterdam | keep | 5.081 | 4.518 | 490 | 0 | 73 |
| Barcelona | keep | 1.852 | 1.806 | 0 | 0 | 46 |
| Kraków | keep | 5.500 | 5.454 | 4 | 0 | 42 |
| São Paulo | keep | 25.194 | 24.520 | 500 | 0 | 174 |
| Singapore | exclude | 27.194 | 12.968 | 0 | 14.226 | 0 |
| Tirana | keep | 18.017 | 17.888 | 28 | 0 | 101 |
| Skopje | keep | 9.574 | 9.482 | 0 | 0 | 92 |
| Zagreb | keep | 10.651 | 10.554 | 6 | 0 | 91 |
| Bogotá (urbana) | keep | 6.836 | 6.719 | 0 | 0 | 117 |
| Nairobi | keep | 11.592 | 11.464 | 25 | 0 | 103 |
| Jakarta | exclude | 106.419 | 11.370 | 0 | 94.480 | 569 |

Tutte le lacune hanno motivo `insufficient_coverage`.

**Area del perimetro e area di terra derivata dalla classificazione**, con l'area ufficiale
dove è stata letta alla fonte (`docs/SOURCES_LOG.md`, 2.1; il dettaglio per città è in
`config/official_areas.yml`). Un'area ufficiale *totale* si confronta con il perimetro, una di
*terra* con la terra derivata, e i due confronti non si mescolano:

| Città | Perimetro km² | Terra derivata km² | Ufficiale | Scarto |
|---|---|---|---|---|
| Rotterdam | 294,03 | 219,83 | terra 218,42 (CBS, 2024) | terra +0,65% |
| Barcelona | 101,27 | 100,92 | totale 101,35 (Idescat) | perimetro -0,08% |
| Kraków | 326,43 | 320,47 | non trovata |  |
| São Paulo | 1.524,08 | 1.467,39 | totale 1.523,30 (IBGE, 2010) | perimetro +0,05% |
| Singapore | 1.662,45 | 704,16 | terra 744,30 (SingStat, December 2025) | terra -5,39% |
| Tirana | 1.094,58 | 1.084,99 | non trovata |  |
| Skopje | 571,77 | 570,15 | non trovata |  |
| Zagreb | 641,13 | 636,04 | totale 641,22 (City of Zagreb, 2025) | perimetro -0,01% |
| Bogotá (urbana) | 393,40 | 392,46 | non trovata |  |
| Nairobi | 695,94 | 691,72 | non trovata |  |
| Jakarta | 6.589,56 | 646,32 | non trovata |  |

Su Singapore e Jakarta la regola di esclusione cambia G03, che ha l'acqua nel numeratore:
Singapore dal 57,64% al 13,11%, Jakarta dal 90,15% al 7,31%. Terra sul perimetro: Singapore
42,4%, Jakarta 9,8%.

**Limiti noti** (scritti dalla pipeline nel manifest e mostrati nel Method dialog):

- **Singapore: derived area differs from the official figure.** The land area derived here is 5.4% below the official figure: 704.2 km² against 744.3 km² (SingStat, December 2025). The cause has not been verified. Two causes are possible and neither has been checked: the official figure is built from land parcels and may count reservoirs as land, which WorldCover classifies as water; and land has been reclaimed since the 2021 map.
- **Some areas have no external check.** Six cities have no external check of their area: Kraków, Tirana, Skopje, Bogotá, Nairobi and Jakarta. No official figure could be read for them, so their perimeter and land areas are unchecked.
- **Jakarta: cells WorldCover does not classify.** WorldCover classifies nothing in a 28.6 km² block between 5.07° S and 5.00° S, at the northern edge of the perimeter, most likely open sea. The 569 gap cells in Jakarta keep the reason insufficient coverage. They are not treated as cells without land, because that rule applies only where pixels were classified.

## 4 Accessibilità

I profili in `config/accessibility_profiles.yml` hanno stato
`draft_requires_expert_review` e non sono utilizzabili in produzione: nessuna
soglia proposta è una certificazione normativa. Il profilo `wheelchair` non
dichiara alcuna velocità, perché riusare i 4,8 km/h del profilo pedonale
sarebbe un errore di sostanza.

Ignoto resta ignoto: nello scenario stretto gli attributi sconosciuti sono
esclusi, nel permissivo sono inclusi, e in nessuno dei due un elemento non
conforme diventa raggiungibile. La coppia stretto/permissivo è un **intervallo
informativo, non probabilistico**. Il profilo per persone cieche o ipovedenti ha
attributi propri e non riusa quello wheelchair.

## 5 Confronto e indice

Il confronto fra città viene **rifiutato** quando differiscono versione di
metodo, periodo del fenomeno, unità o supporto nativo, oppure quando meno di due
città hanno un valore pubblicato. Oggi solo Rotterdam ha valori, quindi ogni
confronto è rifiutato per quest'ultimo motivo: è il comportamento corretto.

L'Urban Quality Index è disattivato e non implementato. La normalizzazione
descrittiva `robust_normalise` esiste nel modulo matematico ma non è usata da
nessun artefatto: con q95 uguale a q05 restituisce `null`, cioè dichiara la
variabile costante invece di produrre una classifica. Nessun ranking delle undici
città è previsto prima dell'armonizzazione.

## 6 Scelte dell'interfaccia

- **Basemap**: senza `VITE_BASEMAP_STYLE_URL` la mappa usa uno stile vuoto
  dichiarato nell'interfaccia. Nessun servizio di tile di default, per non
  vincolare il progetto a condizioni d'uso non lette.
- **Una sola sorgente per città**: la geometria della griglia è un file,
  riusato dai quattro indicatori. Nelle proprietà di ogni cella viaggiano l'ID e
  i valori pubblicati; unità, fonte, periodo e metodo stanno una volta sola nel
  manifest e nei file di dettaglio. Cambiare indicatore aggiorna filtri ed
  espressioni di colore, non riscarica le celle.
- **Dato mancante in mappa**: una cella senza valore non ha la proprietà
  corrispondente, viene esclusa dal filtro della scala e disegnata in grigio con
  bordo tratteggiato. Resta cliccabile, perché il motivo della lacuna è parte del
  risultato.
- **Scale**: sequenziali, con break fissi per le percentuali e sui quantili delle
  celle pubblicate per le altre unità. La base dei break è dichiarata nella
  legenda, perché i quantili dipendono da questa release.
- **Colore**: la palette identifica le dimensioni e non è una scala basso–alto;
  ogni categoria porta sempre ID ed etichetta accanto al colore.
- **Selezione**: `feature-state` per la cella attiva, così cambiare indicatore
  non perde la selezione; la cella sta nella URL e un link la ripristina.
- **Perimetro**: non viene disegnata nessuna bounding box al posto del confine.
- **Landing**: la struttura DNA è etichettata "Schema illustrativo"; la geometria
  è deterministica e non deriva da dati.
- **Stati distinti**: caricamento, errore di rete e assenza di dato hanno tre
  presentazioni diverse.
- **Fallback**: vista tabellare sempre disponibile, automatica senza WebGL.

## 7 Release atomica su Windows

Il primo tentativo di pubblicazione è fallito con `PermissionError` perché il
server di sviluppo teneva aperta la directory `public/`. Lo scambio ora sposta la
release precedente da parte, mette la nuova al suo posto e solo allora cancella
la vecchia, con pochi tentativi ravvicinati sui lock temporanei e un rollback se
il secondo spostamento non riesce. Una release parziale è lo scenario che la
pubblicazione atomica deve escludere.

## 8 Cosa manca per la Fase 3

In ordine di dipendenza:

1. **Popolazione di riferimento** (GHSL GHS-POP o WorldPop, scelta dichiarata e
   non alternata fra quartieri): è il denominatore di G04, G05, C04 e di ogni
   indicatore di accesso. È il prossimo passo con il maggior effetto.
2. **GHSL** per M01, M03 e M04: la morfologia è la dimensione con il percorso
   globale più diretto dopo la copertura del suolo.
3. **Snapshot OSM o Overture** congelato per rete e servizi, con deduplicazione
   dichiarata: sblocca W01–W03, A01–A07 e T01.
4. **Statistiche CBS** per Rotterdam: il file L17 già scaricato contiene
   `woningvoorraad`, `percentage_onbewoond`, `gemiddeld_aardgasverbruik` e
   `gemiddelde_elektriciteitslevering` a livello di buurt, cioè H01, H05 e H07
   su unità statistica nativa. Vanno pubblicati sul loro supporto, non
   trasferiti alle celle.
5. **Altre città**: il perimetro è il collo di bottiglia. Zagreb e Barcelona
   sono le candidate successive per fonti locali verificate.
6. **PMTiles** al posto del GeoJSON quando le città pubblicate saranno più di
   due: 1,5 MB per città è accettabile, undici no.

## 9 Limiti di questa verifica

L'audit delle fonti è del 23 novembre 2026 e non garantisce la disponibilità
futura dei servizi. Dieci fonti su ventisei hanno accesso incompleto o licenza
non accertata. Nessuna acquisizione autenticata (LTA, CDS) è stata eseguita.

I valori pubblicati riguardano **una sola città e quattro indicatori su
settanta**, da una classificazione satellitare, quindi `proxy`. Non sono stati
confrontati con rilievi locali di verde urbano, non c'è analisi di sensibilità
sulla griglia a 500 m e le soglie di pubblicazione non sono state validate. Il
confronto con l'area terrestre ufficiale è l'unico controllo esterno eseguito.

L'audit va rieseguito prima di ogni release, con snapshot e changelog: una
modifica al metodo o a una fonte non deve riscrivere silenziosamente vecchie
mappe.
