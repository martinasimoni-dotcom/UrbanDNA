# The Moreless City

## Specifiche dei dati e brief di sviluppo Urban DNA

Versione 1.0 · Verifica documentale del 23 novembre 2026 · Lingua del progetto italiano, identificatori tecnici inglesi.

The Moreless City è uno strumento per leggere la spazialità urbana attraverso dieci dimensioni, non un progetto di data art. Il percorso è landing con DNA, mappa mondiale con undici città, mappa urbana e DNA Profile espandibile accanto alla mappa. Questo documento definisce 70 indicatori, le fonti individuate, le condizioni di calcolo e un contratto di sviluppo per React, MapLibre e Python.

Le città sono Rotterdam, Barcelona, Kraków, São Paulo, Singapore, Tirana, Skopje, Zagreb, Bogotá, Nairobi e Jakarta. Tutte devono comparire nell'interfaccia con tutte le dieci dimensioni, anche quando mancano dati. Non è stata eseguita una raccolta completa dei file per le undici città: le verifiche qui documentate riguardano pagine ufficiali, documentazione, schede e alcuni collegamenti alle risorse. Non esistono ancora valori calcolati o una classifica validata.

La base comune realizzabile comprende morfologia stimata, coperture del suolo, analisi della rete e servizi mappati. Housing, affordability, inclusione, prestazioni energetiche e accessibilità universale hanno coperture diseguali. Per queste dimensioni la visualizzazione dei dati mancanti è parte del risultato scientifico.

## 1 Regole vincolanti sui dati

### Natura del valore e stato della fonte

Conservare due attributi distinti. La natura del valore non dimostra che il file sia già disponibile.

| Natura | Codice | Significato |
|---|---|---|
| Osservato o amministrativo | O | Rilievo, registro, censimento, transazione; resta soggetto a errori, soppressioni e definizioni locali |
| Proxy o modello | P | Classificazione satellitare, stima, rianalisi, routing, interpolazione o indicatore sostitutivo |
| Mancante | M | Nessun valore utilizzabile per quella combinazione di luogo, periodo e indicatore |

| Verifica | Codice | Cosa è stato effettivamente accertato |
|---|---|---|
| Documentazione o scheda letta | V | Pagina ufficiale aperta e contenuto pertinente leggibile; non certifica il download completo |
| Risorsa leggibile | R | Risorsa dati aperta dal verificatore; non equivale a QA geografica o statistica completa |
| Collegamento al file identificato | L | Link risolto dalla pagina ufficiale; formato non interpretato dal verificatore |
| Fonte individuata con accesso incompleto | I | Risultato ufficiale indicizzato, ma apertura fallita, timeout o accesso negato |
| Non verificato | N | Campo, feed, licenza o dataset specifico non accertato; nessuna disponibilità promessa |

Nel database separare `evidence_type` da `acquisition_status`. Usare `null`, mai zero, per mancante, soppresso, non applicabile, errore o insufficienza di copertura. Registrare `missing_reason`: `not_sourced`, `access_blocked`, `license_pending`, `insufficient_coverage`, `not_applicable`, `suppressed`, `incompatible_period`, `incompatible_geography`, `download_failed`.

Un conteggio pari a zero è ammesso soltanto se il territorio è stato rilevato con completezza adeguata per quel fenomeno. Nessun POI in OSM significa di regola nessun POI mappato, non assenza certa di servizi. Un attributo di accessibilità assente significa sconosciuto.

### Geografia e tempo

Usare due supporti paralleli: griglia metrica di 250 m per indicatori ambientali e spaziali; unità statistiche native per dati sociali. Testare sensibilità a 500 m. Le celle sono quadrati in una proiezione locale adatta alla città, con origine fissata e versionata. Non calcolare aree in EPSG:4326 o EPSG:3857. Per confronto internazionale confrontare indicatori con definizioni omogenee, non identità geometrica delle celle.

Per ogni città acquisire un confine amministrativo ufficiale con versione. Se manca, usare un confine alternativo esplicitamente marcato proxy. Separare perimetro amministrativo e urban centre GHSL; non usare una bounding box come città. Singapore è una città Stato; Jakarta deve indicare se il perimetro include le isole; São Paulo non equivale alla regione metropolitana; Tirana municipio non equivale alla prefettura; Skopje città non equivale alla regione statistica. La selezione iniziale deve mostrare il perimetro scelto.

Non trasferire redditi di quartiere agli edifici come se fossero misurati per edificio. Una disaggregazione eventuale rimane un layer P separato e conserva l'unità di origine. Il profilo di una selezione restituisce i dati sociali delle unità intersecate con un avviso sulla scala, oppure un'aggregazione esplicitamente stimata. Non calcolare medie di mediane per ricostruire una mediana cittadina.

Baseline proposta: WorldCover 2021, GHSL R2023A con epoca esplicita per prodotto, censimenti e registri nei rispettivi anni nativi. Snapshot OSM e Overture congelati alla data di acquisizione; clima su una finestra completa scelta per città. Non chiamare tutto questo “dati 2026”. Anno del fenomeno, pubblicazione, revisione e acquisizione sono campi diversi.

## 2 Catalogo degli indicatori

Sono 70 indicatori di primo livello, sette per categoria. Alcuni producono sottoserie, ad esempio accesso alle diverse tipologie di servizi. Le formule sono definizioni operative proposte per il progetto, salvo conversioni del produttore esplicitamente citate. Non sono tutte standard ufficiali né sono già state eseguite.

Notazione: A è l'area del supporto, A_land la sua superficie terrestre, P la popolazione residente, H il numero di famiglie, N un conteggio, L una lunghezza, a_b il footprint dell'edificio, h_b la sua altezza, f_b il numero di piani. Usare intersezioni geometriche reali, non soli centroidi, per superfici e lunghezze. Denominatore nullo o sconosciuto produce `null`. Le sigle G e L rimandano alle fonti delle sezioni 5 e 6. O/P indica una scelta dipendente dalla provenienza, mai una licenza per confonderle.

### 01 Morphology

| ID | Indicatore e formula | Unità e supporto | Fonte e limite |
|---|---|---|---|
| M01 | Copertura edilizia = 100 × area unione footprint / A_land | %, cella | G01 o G04/G05; P globale, O solo rilievo locale; deduplicare edifici e parti |
| M02 | FAR = somma(a_b × f_b) / A_land | m²/m², cella | P con piani mappati; M se non noti. Altezza/3 m ammessa solo come scenario separato P |
| M03 | Altezza media pesata = somma(a_b × h_b) / somma(a_b); anche P10/P50/P90 | m, cella/edifici | G01 altezza raster P, non altezza osservata di ogni edificio |
| M04 | Intensità volumetrica = somma(a_b × h_b) / A_land | m³/m² | G01 oppure footprint e altezze; gestire parti sovrapposte e quota di altezze note |
| M05 | Area mediana isolati chiusi dalla rete | m², cella/quartiere | G05 P; escludere poligoni aperti al bordo, infrastrutture e acqua secondo regola versionata |
| M06 | Compattezza edifici = mediana(4πa_b / perimetro_b²) | 0–1 | G04/G05 P; dipende dalla generalizzazione delle geometrie |
| M07 | Diversità morfologica = −somma(p_k ln p_k)/ln K | 0–1 | P; classi fisse di area footprint e altezza, K e soglie registrati; non indicatore di qualità |

### 02 Green and Blue

| ID | Indicatore e formula | Unità e supporto | Fonte e limite |
|---|---|---|---|
| G01 | Copertura vegetata = 100 × area classi vegetali / area terrestre valida | %, cella | G02 P; includere 10,20,30,40,90,95,100; specificare che include coltivi |
| G02 | Copertura classe arborea = 100 × area classe 10 / area terrestre valida | %, cella | G02 P; non censimento chiome o alberi stradali; mangrovie separabili |
| G03 | Copertura acqua = 100 × area classe 80 / area valida totale | %, cella | G02 P; maschera costiera esplicita, non misura accessibilità alle rive |
| G04 | Residenti entro 300 m pedonali da ingresso di verde pubblico = F_access(300 m) | %, cella/quartiere | G05 + popolazione; P; proprietà e ingresso pubblico devono essere noti |
| G05 | Verde pubblico = area unione verde accessibile / P | m²/persona | O area locale + P/O popolazione; non usare tutta vegetazione privata |
| G06 | Frammentazione = numero patch vegetali / A_land_km² | patch/km² | G02 P; connettività 8 vicini, area minima 100 m², analisi anche a 500 m |
| G07 | Superficie impermeabile = 100 × area impermeabile / A_land | % | M senza layer dedicato; classe built-up di WorldCover è solo proxy distinto, non misura equivalente |

### 03 Urban Climate

| ID | Indicatore e formula | Unità e supporto | Fonte e limite |
|---|---|---|---|
| C01 | LST = DN × 0.00341802 + 149 − 273.15; mediana dei passaggi validi | °C, raster/cella | G03 P da telerilevamento; formula USGS Collection 2; maschere nuvole, ombre, fill |
| C02 | Anomalia superficiale = LST_cella − mediana LST del riferimento periurbano | °C | G03 P; stessa data/stagione e quota comparabile; riferimento salvato |
| C03 | Temperatura aria = media temporale(t2m − 273.15), con P95 | °C, griglia nativa | G06 P; non microclima a 250 m. Sensori locali O solo con QA |
| C04 | Esposizione a calore superficiale = 100 × somma(P_i × I[LST_i>T]) / somma(P_i) | % popolazione | G03+G01/G07 P; T=P90 del baseline locale congelato; non soglia clinica |
| C05 | Radiazione e ombra = energia integrata/m²; quota area pedonale ombreggiata all'ora t | kWh/m² e % | M finché manca simulazione validata con 3D, alberi, meteo; due output distinti |
| C06 | Ventilazione e comfort = mediana velocità vento pedonale; ore UTCI in intervalli dichiarati | m/s e ore | M senza modello e input idonei; UTCI richiede aria, umidità, vento e temperatura media radiante |
| C07 | Precipitazione = somma intervalli non sovrapposti; esposizione alluvione = 100 × P in hazard / P | mm/periodo e % | G06 solo pioggia P; hazard M senza mappa, scenario e tempo di ritorno. Pioggia non equivale a rischio |

### 04 Walkability

| ID | Indicatore e formula | Unità e supporto | Fonte e limite |
|---|---|---|---|
| W01 | Intersezioni pedonali = nodi fisici di grado ≥3 / A_land_km² | n/km² | G05 P; semplificare nodi tecnici e incroci a livelli diversi |
| W02 | Lunghezza mediana dei segmenti tra intersezioni | m | G05 P; non chiamarla automaticamente lunghezza degli isolati |
| W03 | Continuità = 100 × lunghezza nella maggiore componente connessa / lunghezza rete | % | G05 P; non misura stato della pavimentazione |
| W04 | Marciapiedi = 100 × L con presenza confermata / L con stato noto | % e copertura | G05/audit O parziale; contare lati strada separatamente, evitare duplicati tra tag e geometrie |
| W05 | Attraversamenti mappati = N attraversamenti / km strada pedonalmente rilevante | n/km | G05 O parziale; non implica sicurezza; mostrare completezza del rilievo |
| W06 | Pendenza = 100 × dislivello / distanza orizzontale, per segmento; quota L oltre soglia | % | DTM locale O/P; G08 P grossolano; nessuna certificazione di rampa da DSM |
| W07 | Detour ratio = distanza di rete / distanza euclidea tra origini e destinazioni definite | rapporto ≥1 | G05 P; escludere coincidenti; irraggiungibili separati, non nascosti dalla media |

### 05 Transit Access

| ID | Indicatore e formula | Unità e supporto | Fonte e limite |
|---|---|---|---|
| T01 | Residenti entro 500 m pedonali da fermata = F_access(500 m) | % | Fermate G05 o locali + rete; P; non significa servizio frequente |
| T02 | Frequenza = partenze utili nella fascia / durata fascia | partenze/ora | GTFS ufficiale o LTA; servizio programmato P rispetto al servizio effettivo |
| T03 | Span = ultima partenza − prima partenza del giorno di servizio | ore | GTFS; gestire orari oltre 24:00 e non scambiare span con continuità |
| T04 | Accesso a rete frequente = F_access(500 m) verso fermate con almeno 4 partenze/ora | % | P, fascia 07–09 feriale locale; soglia progettuale, non universale |
| T05 | Opportunità raggiungibili = somma servizi raggiungibili entro 30 e 45 minuti | n e quota | P, routing multimodale con attesa/trasbordi; campionare partenze ogni 10 minuti |
| T06 | Fermate/stazioni accessibili = 100 × N sì / N con stato noto | % e copertura | GTFS wheelchair_boarding o audit O parziale; usare ereditarietà dello standard |
| T07 | Viaggi con mezzi accessibili = 100 × viaggi sì / viaggi con stato noto | % e copertura | GTFS wheelchair_accessible O dichiarato; ascensori e percorsi interni non deducibili dal solo veicolo |

### 06 Daily Amenities

| ID | Indicatore e formula | Unità e supporto | Fonte e limite |
|---|---|---|---|
| A01 | Accesso scuola primaria = F_access(15 min) | % residenti; anche min | G05 o registri; P; popolazione 6–11 anni solo se disponibile e compatibile |
| A02 | Accesso asili = F_access(10 min) | %; capacità/100 bambini se nota | Locale L11, G05 P; vicinanza non garantisce posto né gratuità |
| A03 | Accesso sanità primaria = F_access(15 min); ospedali in serie separata | % e min | G05/registri P; non equiparare studio medico, farmacia e pronto soccorso |
| A04 | Accesso alimentari = F_access(10 min) | % e min | G05/G04 P; tassonomia fissa supermercato/alimentari/mercato, non ristorazione |
| A05 | Accesso farmacia = F_access(10 min) | % e min | G05/registri P; orari e turni se disponibili |
| A06 | Accesso sport, cultura e ricreazione = F_access(15 min) per ciascuna classe | tre quote % | G05/registri P; mantenere tre sottoserie, non confonderle in un unico conteggio |
| A07 | Mix di prossimità = numero delle 8 classi precedenti raggiunte / 8 × 100 | % classi | P; scuola, asilo, sanità primaria, alimentari, farmacia, sport, cultura, ricreazione; non qualità/capacità |

### 07 Housing

| ID | Indicatore e formula | Unità e supporto | Fonte e limite |
|---|---|---|---|
| H01 | Densità alloggi = N alloggi / A_land_ha | alloggi/ha | Censimenti O; edifici non equivalgono ad alloggi |
| H02 | Superficie abitativa = superficie utile alloggi occupati / residenti negli stessi alloggi | m²/persona | O locale; vietato sostituire con volume edificato senza modello separato |
| H03 | Affollamento = persone / stanze abitabili; quota famiglie >1 persona/stanza se calcolabile | rapporto e % | O censuario; soglia operativa, non definizione Eurostat; classi aperte richiedono bounds |
| H04 | Epoca e tipologia = quota alloggi per classe di anno e tipo | % per classe | O registri/censimenti; età stimata satellitare P separata |
| H05 | Vacanza = 100 × alloggi non occupati / alloggi totali; condizioni carenti in sottoserie | % | O censimenti; stagionale, vuoto e inagibile distinti; condizioni secondo definizione locale |
| H06 | Prestazione certificata = quota per classe EPC; intensità teorica se numerica | % e kWh/m²/anno | M senza registro; classi nazionali non omogenee; una classe non è consumo reale |
| H07 | Consumi = energia annuale misurata / superficie servita; elettricità e gas separati | kWh/m²/anno | O locale; CBS offre anche aggregati per abitazione, da mantenere in unità originale; no conversioni inventate |

### 08 Affordability

| ID | Indicatore e formula | Unità e supporto | Fonte e limite |
|---|---|---|---|
| F01 | Affitto/reddito = 100 × costo annuo affitto / reddito netto annuo famiglia | % | O se abbinati per famiglia; rapporto di aggregati territoriali è P e va denominato tale |
| F02 | Prezzo/reddito = prezzo abitazione di riferimento / reddito netto annuo famiglia | anni di reddito | O/P; stesso periodo e universo; non prezzo al m² diviso reddito familiare |
| F03 | Sovraccarico = 100 × famiglie con costi abitativi/reddito >0.40 / famiglie eleggibili | % famiglie | M senza distribuzione congiunta; soglia progettuale, non rivendicare equivalenza a statistiche ufficiali |
| F04 | Peso energia = 100 × spesa energetica annua / reddito netto annuo | % | O microdati o P aggregato; non dedurre spesa da classe EPC |
| F05 | Reddito disponibile mediano equivalente | valuta/persona equivalente/anno | O fonte locale; mantenere scala di equivalenza originale; confronto internazionale solo con armonizzazione |
| F06 | Povertà relativa = 100 × persone sotto 60% mediana nazionale equivalente / persone | % | O se definizioni e dati disponibili; non sostituire mediana nazionale con media cittadina |
| F07 | Distribuzione prezzi e affitti = P10, P50, P90 e P90/P10 | valuta e rapporto | O registri; distinguere offerta, nuovi contratti, transazioni e stock; copertura per numerosità |

### 09 Social Inclusion

| ID | Indicatore e formula | Unità e supporto | Fonte e limite |
|---|---|---|---|
| S01 | Divario accesso = F_access gruppo svantaggiato − F_access riferimento | punti percentuali | P derivato; richiede gruppi e geografie compatibili; segno negativo indica svantaggio |
| S02 | Dissimilazione = 0.5 × somma_i abs(a_i/A_tot − b_i/B_tot) | 0–1, città | O derivato da due gruppi; sensibile ai confini e alla scala; non assegna qualità ai gruppi |
| S03 | Accessibilità carrozzina = F_access su rete e ingressi conformi al profilo wheelchair | % e intervallo | P con audit; ignoto resta ignoto; vedi metodo dei limiti inferiori/superiori |
| S04 | Accesso senza gradini = F_access su itinerari senza gradini e ascensori funzionanti noti | % e copertura | P; distinto dalla piena fruibilità in carrozzina |
| S05 | Supporti a persone cieche/ipovedenti = N attraversamenti con ausili richiesti / N verificati ×100 | % e copertura | O audit/tag parziali; tattili e segnali acustici separati; non certifica un itinerario autonomo |
| S06 | Servizi economicamente accessibili = N servizi gratuiti o sotto soglia esplicita / N con tariffa nota ×100 | % | M senza tariffe, esenzioni e condizioni di accesso; definire profilo di famiglia |
| S07 | Partecipazione e inclusione percepita = media pesata risposte comparabili e tasso di partecipazione | scala e % | O indagine; questionario, campione e intervallo di confidenza obbligatori; non inferire da social media |

### 10 Public Realm

| ID | Indicatore e formula | Unità e supporto | Fonte e limite |
|---|---|---|---|
| R01 | Spazio pubblico fruibile = area unione spazi pubblici aperti / P | m²/persona | O inventario locale, P OSM; escludere carreggiate salvo sottoserie esplicita |
| R02 | Quota suolo pubblico fruibile = 100 × area precedente / A_land | % | Come R01; distinguere proprietà pubblica da accesso pubblico |
| R03 | Continuità spazi pubblici = lunghezza rete pedonale pubblica nella componente maggiore / totale ×100 | % | P rete; separato da W03 perché limitato agli spazi pubblici |
| R04 | Ombra dello spazio pubblico = 100 × area ombreggiata / area pubblica analizzata | %, ora e data | P simulazione o O rilievo; M senza 3D/dati; non usare copertura alberi come ombra certa |
| R05 | Sedute e illuminazione = panchine/km pedonale; L illuminata/L con stato noto ×100 | n/km e % | O parziale/audit; densità lampioni non equivale a illuminamento |
| R06 | Bagni pubblici accessibili = N con accesso verificato / 10.000 residenti; quota con stato noto | n/10.000 e % | O parziale; orari, tariffa, accessibilità ingresso e interno separati |
| R07 | Sicurezza percepita = quota rispondenti che si sentono sicuri, per fascia oraria e gruppo | % | O indagine; reati denunciati non sono sostituto automatico |

## 3 Metodi di calcolo e confronto

### Accesso pedonale e qualità della rete

F_access(d) = 100 × somma_o[P_o × I(min_j costo(o,j) ≤ d)] / somma_o P_o. Le origini sono centroidi di celle popolazione spostati su un accesso alla rete oppure ingressi residenziali pesati. Il peso non si può distribuire ugualmente agli edifici e poi dichiarare osservato. Usare una rete con buffer esterno di almeno 2 km per percorsi pedonali e più ampio per il trasporto; non tagliare le opportunità al confine della città prima del routing.

Per analisi in minuti impostare velocità ordinaria iniziale 4.8 km/h, dichiarata come assunzione; effettuare sensibilità a 3.6 km/h. Non usarla come velocità universale per persone con disabilità. Separare impedenza per pendenza, attraversamento, superficie e orari quando ci sono dati. Ingresso assente non equivale a ingresso al centro del parco. Conservare quota di origini con aggancio riuscito e distanza massima di snap; default 50 m, oltre la soglia stato sconosciuto da verificare.

Attributi candidati OSM: `highway`, `foot`, `access`, `sidewalk`, `crossing`, `kerb`, `incline`, `surface`, `smoothness`, `width`, `wheelchair`, `tactile_paving`, `traffic_signals:sound`, `lit`, `opening_hours`. È una lista di campi da controllare, non una dichiarazione di copertura. Tenere il tag grezzo e la regola di trasformazione. Per wheelchair il progetto richiede un profilo concordato con competenze di accessibilità: larghezza, pendenza, cordoli, superficie, ostacoli e continuità devono essere verificati. Nessuna soglia proposta è una certificazione normativa.

Calcolare due scenari: rete stretta con soli segmenti e ingressi confermati; rete permissiva che include gli sconosciuti ma esclude i non conformi. Restituire quota raggiungibile nello scenario stretto e permissivo come intervallo informativo, non intervallo probabilistico. Distinguere “non raggiungibile sulla rete nota” da “accertato non accessibile”. Per i supporti visivi servono requisiti e rilievi diversi; non riusare il profilo wheelchair.

### Copertura spaziale e qualità

Per raster, `coverage_fraction = area valida / area supporto pertinente`. Per attributi di rete, `known_fraction = lunghezza con stato noto / lunghezza totale pertinente`; per POI usare oggetti noti/totali mappati e specificare che non misura completezza dell'universo reale. Pubblicare la statistica solo oltre una soglia documentata: default progettuale 80% area valida raster; LST almeno 3 osservazioni valide nel periodo per pixel prima della sintesi. Conservare n osservazioni e date. Queste soglie si validano con analisi di sensibilità, non sono prescrizioni del produttore.

Nel calcolo delle percentuali aggregare numeratore e denominatore, non fare la media semplice delle percentuali. Popolazione e conteggi si sommano; variabili intensive si pesano per area o popolazione secondo significato. Per ricampionare raster categorici usare nearest neighbour; per conteggi una procedura conservativa che preservi il totale; per grandezze continue medie pesate e maschera NoData. Riportare la risoluzione nativa anche se la mappa usa celle più piccole.

### Firma descrittiva e ranking

La Urban DNA Signature non è un voto. Ogni dimensione mostra valori grezzi, distribuzioni e, se utile, percentili. Normalizzazione descrittiva robusta: z_i = clip((x_i − q05)/(q95 − q05), 0, 1). Se q95=q05 mostrare variabile costante senza classifica. Quantili calcolati su una popolazione di riferimento esplicita e congelati; percentili interni alla città e quantili comuni alle undici città sono modalità diverse.

La prima mappa mostra un indicatore comune disponibile, inizialmente copertura vegetata G01, con modalità Signature opzionale dopo QA. Per tipologie sintetiche usare esclusivamente un insieme comune di indicatori completi, non un numero diverso di dimensioni per città. Eventuale clustering: standardizzazione comune, seed fisso, numero di cluster scelto con stabilità e interpretabilità, medoid e profilo medio esportati. I cluster descrivono tipologie e non hanno ordine migliore/peggiore.

Un Urban Quality Index è opzionale e disattivato nel primo rilascio. Per abilitarlo definire funzioni di utilità u_j, segni e target; altezza, densità, pioggia e diversità non hanno automaticamente un verso positivo. Formula proposta: D_k = somma_j(w_j u_j)/somma_j w_j su un set fisso completo; Q = somma_k(W_k D_k)/somma_k W_k. Vietato rinormalizzare pesi su ciò che resta disponibile per ogni quartiere. Se un indicatore del set obbligatorio manca, Q è null. Un indice ridotto usa un nome/versione diversa e lo stesso set in tutte le aree confrontate. Mostrare pesi, copertura e sensibilità a variazioni dei pesi di ±20%; nessuna classifica delle undici città prima dell'armonizzazione.

## 4 Matrice delle undici città

Questa matrice è una sintesi di fattibilità, non una tabella di dati già acquisiti. `P` = percorso globale plausibile documentato, da estrarre e validare localmente; `O*` = almeno una fonte ufficiale pertinente individuata, verificata come specificato nel registro; `M` = nessuna fonte sufficiente verificata per completare la dimensione. Ogni casella resta parziale: la presenza di una fonte non rende disponibili tutti e sette gli indicatori.

| Città | Morph | Green Blue | Climate | Walk | Transit | Amenities | Housing | Afford | Inclusion | Public Realm |
|---|---|---|---|---|---|---|---|---|---|---|
| Rotterdam | P | P | P | P | P | P | O* | O* | M/P | P |
| Barcelona | P | P | P | P | P | P | M | O* | M/P | P |
| Kraków | P | P | P | P | P | O*/P | M | M | O*/P | P |
| São Paulo | P | P | P | P | P | P | O* | M | O*/P | P |
| Singapore | P | P | P | P | O*/P | P | O* | O* | M/P | P |
| Tirana | P | P | P | P | P | P | O* | M | O*/P | P |
| Skopje | P | P | P | P | P | P | O* | M | M/P | P |
| Zagreb | P | P | P | P | O*/P | O*/P | M | M | M/P | P |
| Bogotá | P | P | P | P | P | P | O* | M | O*/P | O* |
| Nairobi | P | P | P | P | P | P | O* | M | M/P | P |
| Jakarta | P | P | P | P | P | P | M | M | O*/P | P |

Per tutte le città: Climate P copre solo C01–C04 e il ramo precipitazione di C07; C05–C06 e hazard alluvionale rimangono M senza fonti specifiche. Transit P riguarda essenzialmente T01, non T02–T07. Public Realm P riguarda geometrie/oggetti mappati, non qualità, ombra o sicurezza percepita. Inclusion P indica un metodo di analisi potenziale, non dati completi su disabilità. Non è stata verificata una rete universale accessibile completa in nessuna delle undici città.

Nel rilascio software espandere questa matrice in 770 righe, una per città × indicatore, con stati reali del download e del calcolo; per sottoserie usare righe aggiuntive. Inizializzare a null, poi promuovere soltanto dopo QA. La matrice esecutiva deve essere esportabile come CSV.

## 5 Fonti globali e documentazione tecnica

Gli URL seguenti appartengono ai produttori o ai progetti. “Ufficiale del progetto” per OSM e Overture non significa dato di un governo. Le licenze non esplicitamente accertate devono essere verificate prima di ripubblicare i dati. I portali non sono presentati come URL di file.

### G01 GHSL della Commissione europea JRC

- Accesso ufficiale V: https://human-settlement.emergency.copernicus.eu/downloadWizard.php
- Selettore download V: https://human-settlement.emergency.copernicus.eu/download.php
- Scheda built-up V: https://human-settlement.emergency.copernicus.eu/ghs_buS2023.php
- Manuale: https://human-settlement.emergency.copernicus.eu/documents/GHSL_Data_Package_2023.pdf

GHS-BUILT-S, GHS-BUILT-H, GHS-BUILT-V e GHS-POP sono prodotti distinti. Altezza 2018 R2023A è una stima raster; built-up, volume e popolazione hanno epoche e risoluzioni da scegliere nel catalogo. Non trattare epoche proiettate come osservate. Usare M01, M03, M04 e pesi demografici come P; salvare prodotto, epoca, CRS e risoluzione. La pagina autorizza riuso con riconoscimento della fonte. Acquisizione: selezionare prodotto/epoca, intersecare tile con AOI e salvare gli URL restituiti, senza inventare nomi file. GHS-AGE e GHS-OBAT citati nella conversazione non sono necessari al MVP e qui non se ne certifica disponibilità o schema.

### G02 ESA WorldCover

- Scheda e istruzioni V: https://esa-worldcover.org/en/data-access
- Archivio ufficialmente collegato: https://registry.opendata.aws/esa-worldcover/
- Versione 2021: https://doi.org/10.5281/zenodo.7254221
- Percorso dati documentato: `s3://esa-worldcover/v200/2021/map/`.

Classificazione globale a 10 m, COG, EPSG:4326, 11 classi, riferimento 2021 v200, CC BY 4.0. P per G01–G03 e G06. Il progetto documenta anche 2020 v100: differenze tra anni includono il cambio di algoritmo. Non calcolare una tendenza ecologica dal semplice confronto dei due raster. Estrarre solo tile interessate; servizi WMS/WMTS RGB sono per visualizzazione, non per conteggi analitici. Verificare NoData e maschera terra/acqua nel manuale; non assumere che il colore visualizzato sia il codice di classe.

### G03 USGS Landsat Collection 2 Surface Temperature

- Prodotto e conversione V: https://www.usgs.gov/landsat-missions/landsat-collection-2-surface-temperature
- Dataset DOI collegato: https://doi.org/10.5066/P9OGBGM6

Prodotto Level-2 per LST; scena e data sono parte del dato. Usare banda termica del prodotto corretto, QA_PIXEL e metadati di qualità; Landsat 8/9 ha output a 30 m ma risoluzione termica effettiva più grossolana. P per C01–C04. Nuvole, emissività e date possono lasciare lacune; scegliere finestre stagionali locali, senza confondere emisferi e clima equatoriale. LST non è temperatura dell'aria. Uso Landsat senza restrizioni dichiarate nella pagina; citazione richiesta. Il DOI è accesso al prodotto, non download diretto di una scena già selezionata.

### G04 Overture Maps

- Accesso e client V: https://docs.overturemaps.org/getting-data/
- Buildings V: https://docs.overturemaps.org/guides/buildings/
- Catalogo indicato dalla documentazione: https://stac.overturemaps.org/catalog.json

Edifici e luoghi in GeoParquet con estrazione per bounding box; filtrare poi al vero AOI. Congelare release e schema, non dipendere da latest nei risultati pubblicati. Geometrie e attributi possono provenire da fonti diverse: P come base globale e O solo dove la provenienza lo giustifica. Altezza/piani non garantiti. Non sommare Overture e OSM: deduplicare o scegliere una priorità per città. Licenza e attribuzione vanno conservate per tema e fonte, non assumere una sola licenza per tutto Overture.

### G05 OpenStreetMap

- Progetto e licenza V: https://www.openstreetmap.org/copyright
- Documentazione primaria dei tag: https://wiki.openstreetmap.org/wiki/Map_features
- Esportazione del progetto: https://www.openstreetmap.org/export

Rete, POI, parchi e attributi contributivi, con completezza variabile. O parziale per oggetti mappati, P per accessibilità e densità territoriali; non dato statistico ufficiale. ODbL e attribuzione ai contributori. Per città intere usare snapshot PBF o estrazione autorizzata con cache; non fare download massivi dal server cartografico. Gli ultimi due link sono riferimenti operativi da verificare in implementazione; la licenza è stata letta. Non utilizzare un'API live per ogni movimento della mappa.

### G06 Copernicus ERA5 Land

- Scheda V: https://cds.climate.copernicus.eu/datasets/reanalysis-era5-land?tab=overview

Rianalisi oraria dal 1950, modello condizionato indirettamente da osservazioni. P per temperatura, vento di contesto e precipitazioni; griglia di circa 0.1°, non strada o isolato. Accesso CDS con account e condizioni del dataset; selezione variabili/tempo/area dal catalogo. Scaricare licenza e metadati insieme al prodotto. La precipitazione accumulata richiede interpretazione dell'accumulo: vietato sommare cumulati sovrapposti. Vento a quota standard non equivale a ventilazione pedonale.

### G07 WorldPop

- Catalogo del produttore V: https://www.worldpop.org/datacatalog/

Alternative per popolazione e demografia modellate; selezionare esplicitamente prodotto, paese, anno, constrained/unconstrained e risoluzione. Il catalogo segnala anche Global 2 con anni fino al 2030: le proiezioni non sono osservazioni. Stato P, non censimento puntuale. Non alternare WorldPop e GHSL tra quartieri della stessa città per colmare buchi senza una metodologia. Licenza e file specifici da registrare dal prodotto selezionato; il catalogo aperto non verifica tutti i file delle undici città.

### G08 Elevazione

- Copernicus DEM, fonte candidata I per timeout: https://spacedata.copernicus.eu/collections/copernicus-digital-elevation-model

Da verificare prodotto e condizioni di accesso. Un DSM include oggetti sopra il terreno: non è un rilievo dei cordoli né una certificazione di percorribilità. Preferire DTM comunali; W06 resta P grossolano o M. Non attivare routing wheelchair sulla sola base di questo prodotto.

### G09 Trasporto e sviluppo

- GTFS Schedule, standard V: https://gtfs.org/documentation/schedule/reference/
- React, documentazione V: https://react.dev/learn
- MapLibre GL JS, documentazione V: https://maplibre.org/maplibre-gl-js/docs/
- PMTiles in MapLibre, documentazione V: https://docs.protomaps.com/pmtiles/maplibre

GTFS è uno standard, non un dataset globale disponibile per tutte le città. Richiedere feed del produttore con licenza, calendario e validità. `stops`, `trips`, `stop_times`, `calendar`, `calendar_dates`, eventuali `frequencies` e `pathways` alimentano T02–T07. Valori sconosciuti e regole di ereditarietà per accessibilità vanno interpretati secondo lo standard; nessun flag assente diventa “no”.

## 6 Registro delle fonti locali

### Rotterdam

**L01 CBS Kerncijfers wijken en buurten 2024** — V scheda, L file collegato.

https://www.cbs.nl/nl-nl/cijfers/detail/85984NED

Download risolto dalla scheda: https://datasets.cbs.nl/CSV/CBS/nl/85984NED

Geometrie ufficiali: https://www.cbs.nl/nl-nl/dossier/nederland-regionaal/geografische-data/wijk-en-buurtkaart-2024

Tabella per gemeenten/wijken/buurten: popolazione, alloggi, tipologie, vacanza, valori WOZ, variabili reddituali ed energetiche. Filtrare Rotterdam tramite codice territoriale verificato, unire al confine dello stesso anno. H01/H04/H05/H07 e alcune variabili di F05; WOZ non equivale a prezzo di compravendita. Energia aggregata non per edificio. Riferimento tabella 2024, ma anno di ciascuna variabile da leggere; soppressioni possibili. Licenza CC BY 4.0 indicata dal catalogo governativo https://data.overheid.nl/dataset/ae1f9113-9a72-4d2b-9459-729d19bd8897 . Affitto/reddito abbinato, EPC per edificio e accessibilità universale: M in questo audit.

### Barcelona

**L02 Generalitat e INCASÒL Lloguers Barcelona per districtes i barris** — V scheda, L XLSX.

https://habitatge.gencat.cat/ca/dades/indicadors_estadistiques/estadistiques_de_construccio_i_mercat_immobiliari/mercat_de_lloguer/lloguers-barcelona-per-districtes-i-barris/

File trimestrale affitto medio collegato: https://habitatge.gencat.cat/web/.content/home/dades/estadistiques/01_Estadistiques_de_construccio_i_mercat_immobiliari/03_Mercat_de_lloguer/03_Lloguers_Barcelona_per_districtes_i_barris/trimestral_bcn_lloguer.xlsx

Distretti dal 2000 e quartieri dal 2013 secondo la scheda; medie di nuovi contratti/depositi, non mediana dello stock di affittuari. Alimenta livelli di affitto F07 solo come media disponibile, senza inventare P10/P50/P90. F01 necessita reddito familiare compatibile e rimane M fino ad acquisizione. Riutilizzo da verificare nell'avviso del produttore.

Scheda municipale alternativa I, accesso non riuscito: https://opendata-ajuntament.barcelona.cat/data/ca/dataset/est-mercat-immobiliari-lloguer-mitja-mensual . Non inventare resource UUID. TMB developer https://developer.tmb.cat/data non accessibile al verificatore: feed e credenziali N. Nessuna disponibilità completa di EPC, consumi, rete tattile o ingressi accessibili certificata qui.

### Kraków

**L03 Centra Aktywności Seniora w Krakowie** — V.

https://otwartedane.um.krakow.pl/zbiory-danych/centra-aktywnosci-seniora-w-krakowie

Scheda comunale con tabella e download CSV/XLSX/JSON dichiarati, data dati 11 giugno 2026, aggiornamento semestrale. È un elenco di centri anziani, utilizzabile come servizio aggiuntivo in A06 e contesto inclusione; non misura partecipazione, capacità o accessibilità fisica. Endpoint concreto da ricavare dall'API della scheda, non verificato qui. Catalogo V: https://otwartedane.um.krakow.pl/zbiory-danych . Per piani, verde e confini il collegamento municipale MSIP è un percorso di ricerca, non disponibilità già accertata. Housing, affitto/reddito e consumi: M. Condizioni di riuso della singola risorsa da acquisire.

### São Paulo

**L04 IBGE Censo 2022 Agregados por Setores Censitários** — I: prodotto ufficiale indicizzato, apertura 403.

https://www.ibge.gov.br/estatisticas/sociais/populacao/22827-censo-demografico-2022.html?edicao=41852&t=downloads

Geometrie censuarie: https://www.ibge.gov.br/estatisticas/sociais/populacao/22827-censo-demografico-2022.html?edicao=41851&t=resultados

Popolazione e domicílios per settore, potenziali H01/H05 e denominatori sociali. Acquisire dizionario e codice comunale verificato; allineare geometrie definitive e revisione delle tabelle. La ricerca ufficiale non verifica che reddito, spese o disabilità siano presenti alla stessa scala. Licenza e singoli file N.

**L05 GeoSampa** — V soltanto interfaccia del portale: https://download.geosampa.prefeitura.sp.gov.br/ . Possibile ingresso a layer comunali; nessun layer edilizio/energia dichiarato disponibile sulla sola base del portale. Richiede risoluzione del servizio e metadati. Affitti, consumi individuali e accessibilità universale restano M.

### Singapore

**L06 HDB Resale flat prices based on registration date from Jan 2017 onwards** — V.

https://data.gov.sg/datasets?resultId=d_8b84c4ee58e3cfc0ece0d773c8ca6abc

Transazioni HDB con periodo da gennaio 2017; unità temporale e campi da verificare nel file prima del mapping. Prezzi osservati per il mercato coperto: non tutti gli immobili e non affitti. Escluse alcune transazioni non rappresentative del pieno prezzo di mercato secondo la scheda. F07 e contesto abitativo; F02 solo con reddito abbinabile e tipologia di riferimento. Licenza Singapore Open Data Licence collegata nella pagina; archiviare testo/versione. Geocodifica blocco non è coordinata certa dell'appartamento.

**L07 LTA DataMall** — V: https://datamall.lta.gov.sg/content/datamall/en/dynamic-data.html . Documentati Bus Stops, Bus Routes e Bus Services, con coordinate, prime/ultime corse e frequenze per fasce. Richiesta accesso API esplicita. T01–T04 potenziali, ma nessuna credenziale usata né chiamata dati verificata. Non assumere che sia un GTFS. Energia alloggio, reddito microterritoriale abbinato e intera catena di accessibilità: M.

### Tirana

**L08 INSTAT Cens 2023 Tirana** — V PDF leggibile.

https://www.instat.gov.al/media/14323/cens-2023-tirana.pdf

Pubblicazione censuaria 2023 per prefettura/municipi e alcune unità amministrative. Popolazione e abitazioni costituiscono contesto O per H e demografia, con granularità specifica per tabella. Non usare dato della prefettura come quartiere. Estrarre le tabelle con controllo manuale di intestazioni e totali; registrare pagina e unità. Il PDF contiene una restrizione di riproduzione: non ripubblicare integralmente il file o grandi estratti; verificare termini per estrazione e riuso statistico prima di distribuire dataset derivati. Affitti, energia per edificio e rete accessibile: M. Non assumere aggiornamento annuale.

### Skopje

**L09 MAKSTAT Occupied dwellings by number of rooms and inhabitants Census 2021** — V.

https://makstat.stat.gov.mk/PXWeb/pxweb/en/MakStat/MakStat__Popisi__Popis2021__NaselenieVkupno__Stanovi/T3004P21.px/

Alloggi occupati per stanze e persone a scala municipale, aggiornamento indicato 27 luglio 2022. Fonte O per H03, subordinata a classi e codici. Tabella superficie utile candidata: https://makstat.stat.gov.mk/PXWeb/pxweb/en/MakStat/MakStat__Popisi__Popis2021__NaselenieVkupno__Stanovi/T3002P21.px/ . Esportare selezione PxWeb, conservare metadati; endpoint POST non verificato. La città comprende dieci municipalità: non sommare anche il totale City of Skopje. Copyright indicato, termini di riuso da verificare. Redditi, energia, tariffe e disabilità fisica della rete: M.

### Zagreb

**L10 Geoportal Autobusna stajališta ZET** — V scheda e R GeoJSON leggibile.

https://data.zagreb.hr/hr/dataset/autobusna-stajalista-zet

https://data.zagreb.hr/dataset/cc7e45ae-4bad-4a07-bca2-25e82f1e082c/resource/3b12a182-afa3-4b07-833f-17d8bcf80ea9/download/data.geojson

Fermate autobus O; aggiornamento dichiarato ogni 90 giorni, ultima modifica scheda 30 ottobre 2026. Alimenta T01 con routing, non frequenza o accessibilità.

**L11 Gradski vrtići Grada Zagreba** — V scheda, L CSV.

https://data.zagreb.hr/hr/dataset/gradski_vrtici_grada_zagreba

https://data.zagreb.hr/dataset/10f10ce2-44a0-4a2c-96f5-249f218b3d21/resource/2773b849-6783-491d-a4d2-3a63c5d2bfe5/download/data.csv

Elenco asili con indirizzo/quartiere e tipo; A02 dopo geocodifica verificata, non capacità. Entrambe le schede dichiarano Otvorena dozvola OD. Housing, affitto/reddito ed energia non verificati in questo audit, quindi M.

### Bogotá

**L12 DADEP Indicador Espacio Público Localidad** — I, timeout in apertura.

https://datosabiertos.bogota.gov.co/dataset/indicador-espacio-publico-localidad-bogota-d-c

Indicatore locale di spazio pubblico, fonte candidata per R01; verificare definizione del numeratore, anno e denominator population prima di confronto. Non è automaticamente una geometria di tutti i parchi. Metadati indicizzati rimandano a dizionario e qualità; file e licenza da acquisire.

**L13 DANE CNPV 2018** — I geovisore, errore 502.

https://geoportal.dane.gov.co/geovisores/sociedad/cnpv-2018/

Il produttore documenta informazione censuaria e territoriale, con dati anche per manzana nei suoi strumenti. Popolazione, abitazioni e famiglie possono supportare H01 e analisi sociali; campi esatti e risorsa da verificare. Non usare proiezioni recenti per sostituire automaticamente misure 2018. Affitti, consumi e percorsi accessibili: M.

### Nairobi

**L14 KNBS Census 2019** — I, indice e report individuati, aperture fallite 502/timeout.

https://www.knbs.or.ke/reports/kenya-census-2019/

Report Housing Conditions and Amenities: https://www.knbs.or.ke/wp-content/uploads/2023/09/2019-Kenya-population-and-Housing-Census-Analytical-Report-on-Housing-Conditions-and-Amenities.pdf

Scala da controllare per tabella; dati 2019, report tematico pubblicato successivamente. Housing e denominatori demografici sono candidati O, non conferma di dati completi per isolato. Non estrarre valori da grafici senza tabella e controllo. File XLSX, granularità, condizioni di riuso e aggiornamenti richiedono verifica nell'acquisizione. Reddito/affitto abbinati, energia e accessibilità: M. I servizi informali non sono necessariamente rappresentati da OSM.

### Jakarta

**L15 BPS DKI Jakarta popolazione per kabupaten e kota** — I, scheda indicizzata, apertura 403.

https://jakarta.bps.go.id/id/statistics-table/2/MTI3MCMy/jumlahpendudukmenurut-kabupaten-kota-di-provinsi-dki-jakarta-.html

Contesto demografico, non reddito o qualità abitativa. Registrare periodo e natura censuaria/proiezione/registro: fonti diverse non sono intercambiabili.

**L16 Satu Data Data Kependudukan** — I tramite catalogo governativo.

https://data.go.id/dataset/dataset/data-kependudukan3

Link locale indicato dal catalogo: https://satudata.jakarta.go.id/open-data/detail/data-kependudukan

La descrizione riguarda Jakarta Pusat per kecamatan/kelurahan: non copertura di tutta Jakarta. Endpoint, file, anno e licenza da verificare. Non estendere a Jakarta Sud, Nord, Est, Ovest o isole. Housing, affordability e rete accessibile restano M in questo audit.

## 7 Brief di sviluppo per Claude

### Obiettivo e comportamento del prodotto

Costruire una dashboard utilizzabile, con dati reali dove acquisiti e stati vuoti espliciti altrove. Non inventare numeri per riempire il DNA. Il successo del primo rilascio è la tracciabilità completa di pochi layer nelle undici città, insieme alle dieci dimensioni visibili e ai loro limiti, non una falsa completezza.

Landing su sfondo quasi nero con una struttura DNA fatta di linee e bande; se decorativa, etichetta “Schema illustrativo”. Nessun riferimento ad artisti. Pulsante Esplora porta a mappa mondiale con 11 marker; marker con nome, stato di elaborazione e copertura. Clic su città apre la mappa con perimetro, legenda, indicatore attivo, periodo e fonte. Clic su cella/quartiere apre DNA Profile con dieci bande. Espandendo una banda compaiono i sette indicatori, valori grezzi, unità, stato O/P/M, formula, fonte e periodo. Clic su indicatore aggiorna layer e legenda senza perdere selezione.

Palette identitaria proposta, non scala dei valori: Morphology #F472D0; Green Blue #46D6B3; Climate #F6D85E; Walkability #A7D94C; Transit #5AB6FF; Amenities #B69CFF; Housing #FFB17A; Affordability #F58EAB; Inclusion #79DFE8; Public Realm #D7DCE5. Etichette e numeri distinguono sempre le categorie: non affidarsi al solo colore. Indicatori quantitativi usano scale sequenziali o divergenti coerenti con unità e punto centrale, non la palette categorica come basso–alto. Mancante grigio tratteggiato con testo “Dato non disponibile”, diverso da zero. Luminosità e densità di punti non devono introdurre un secondo valore ambiguo.

Componenti: `LandingDNA`, `WorldSelector`, `CityMap`, `LayerPicker`, `Legend`, `AreaInspector`, `DNAProfile`, `IndicatorDetail`, `SourceDrawer`, `DataGapExplorer`, `ComparePanel`, `ExportPanel`. Vista tabellare alternativa alla mappa, focus da tastiera, contrasto leggibile, testi accessibili e rispetto di `prefers-reduced-motion`. Il DNA si apre accanto alla mappa su desktop, in pannello inferiore su mobile.

### Stack e struttura del repository

Frontend React + TypeScript + Vite, MapLibre GL JS per mappa, SVG per bande DNA, un gestore stato leggero. Scegliere versioni stabili compatibili al momento dell'implementazione e bloccarle nel lockfile; nessuna versione è imposta qui. PMTiles per vettori grandi, JSON per indici e dettaglio; GeoJSON solo per subset piccoli. Raster analitici COG restano nel deposito dati; per il browser produrre tile raster XYZ o un servizio di tiling, non passare un COG direttamente a un normale source raster MapLibre.

Python: ambiente bloccato con GeoPandas, Shapely, PyProj, Rasterio, xarray, pandas, PyArrow, DuckDB, Pydantic e libreria di rete appropriata. GTFS: parser e validatore, routing temporale opzionale in fase successiva. Per il MVP precomputare routing e aggregazioni. Backend FastAPI solo quando serve selezione arbitraria o calcolo on demand; preferire artefatti statici per il primo rilascio. Nessuna chiave API nel frontend.

```text
apps/web/src/components/
apps/web/src/map/
apps/web/src/data/
pipeline/moreless/adapters/
pipeline/moreless/indicators/
pipeline/moreless/quality/
pipeline/moreless/export/
config/cities.yml
config/sources.yml
config/indicators.yml
config/accessibility_profiles.yml
schemas/indicator-record.schema.json
data/raw/                 # cache immutabile, esclusa da git
data/interim/             # risultati rigenerabili
data/processed/           # GeoParquet e COG
public/data/releases/     # manifest, JSON e riferimenti tile
tests/fixtures/           # dati sintetici solo per test
docs/methodology.md
docs/source-audit.csv
```

ID città immutabili: `rotterdam`, `barcelona`, `krakow`, `sao-paulo`, `singapore`, `tirana`, `skopje`, `zagreb`, `bogota`, `nairobi`, `jakarta`. Nomi visualizzati con diacritici. In `cities.yml` registrare paese, fuso IANA, perimetro/CRS, codice territoriale, versione confine e centro derivato dalla geometria, non coordinate inventate. Rete e dataset internazionali devono usare lo stesso perimetro di analisi con buffer.

### Contratto dei dati

Una riga per `city_id + area_id + indicator_id + subseries + period + method_version`. Campi richiesti: `value`, `unit`, `evidence_type`, `source_ids`, `source_period`, `native_support`, `native_resolution_m`, `aggregation_method`, `coverage_fraction`, `sample_n`, `numerator`, `denominator`, `missing_reason`, `method_version`, `computed_at`, `release_id`. `evidence_type` non può essere O per un routing o una disaggregazione modellata. Conservare anche il tipo di evidenza dei singoli input nel lineage.

Esempio di record mancante valido, non un risultato urbano:

```json
{
  "city_id": "tirana",
  "area_id": "city",
  "indicator_id": "H06",
  "subseries": "epc_class_share",
  "period": null,
  "value": null,
  "unit": "%",
  "evidence_type": "missing",
  "source_ids": [],
  "source_period": null,
  "native_support": null,
  "native_resolution_m": null,
  "aggregation_method": null,
  "coverage_fraction": null,
  "sample_n": null,
  "numerator": null,
  "denominator": null,
  "missing_reason": "not_sourced",
  "method_version": "1.0.0",
  "computed_at": null,
  "release_id": "draft"
}
```

Ogni fonte ha `source_id`, produttore, `landing_url`, `resource_url` nullable, `verification_status`, `checked_at`, formato, licenza e testo attribuzione, schema/campi nativi, trasformazioni, anno, supporto, URL di documentazione, autenticazione richiesta, checksum SHA256 e data di download. Non convertire gli ID indicatore G01 ecc. in ID fonte: gli ID del registro vanno prefissati, per esempio `src-G02-worldcover` per evitare collisioni.

`manifest.json` contiene città, layer disponibili, bbox, date, zoom, source-layer dei vettori, schema, release, attribution e URL dei dettagli. `coverage.csv` espone tutte le combinazioni città/indicatore. `sources.json` consente di aprire le fonti dall'interfaccia. Non includere migliaia di metadati ripetuti in ogni feature tile: usare ID e join client ai dettagli.

### Pipeline riproducibile

1. **Discover**: leggere i registri di questo documento; risolvere URL risorse dalle pagine ufficiali. Se accesso o licenza mancano, creare un record di lacuna e continuare gli altri adapter. Nessun bypass di login.
2. **Fetch**: retry limitati con backoff, timeout, cache, controllo MIME, hash, dimensione e data. Salvare raw immutabile e metadata affiancato. Distinguere pagina HTML di errore da CSV apparentemente riuscito.
3. **Validate**: schema e unità, coordinate, CRS, bbox, anno, licenza, duplicati, geometrie e NoData. Per PDF estrazione con verifica manuale dei totali e riferimenti di pagina. Nessuna tabella OCR entra in produzione senza controllo.
4. **Harmonize**: AOI e buffer, unità, tassonomie POI, deduplicazione edifici/servizi e join territoriali. Non perdere codici con zeri iniziali. Conservare i campi nativi e la mappatura adottata.
5. **Compute**: eseguire solo funzioni con input eleggibili. Griglia 250 m per base ambientale, supporti nativi per sociale. Trattare geometrie fuori città per routing ma escluderle dal denominatore cittadino.
6. **Quality**: produrre distribuzioni, coverage, controlli di massa, errori di snap, mappe di anomalie, confronto campione con fonte. Non correggere automaticamente outlier reali; registrarli.
7. **Publish**: esportare GeoParquet, JSON, PMTiles/XYZ, manifest, registro fonti e CSV coverage. La release è atomica: upload completo prima di cambiare il puntatore attivo. Nessuna pubblicazione di dati con licenza pendente.

Comandi da implementare, non comandi già esistenti:

```text
python -m moreless audit --all-cities
python -m moreless fetch --city rotterdam --source src-G02-worldcover
python -m moreless build --city rotterdam --indicators G01,G02,G03
python -m moreless validate --release draft
python -m moreless export --release draft
```

Adapter iniziali prioritari: WorldCover COG, GHSL raster, Overture/OSM snapshot, CBS CSV, Generalitat XLSX, Zagreb GeoJSON/CSV. LTA richiede configurazione credenziali; portali con I richiedono verifica manuale o adapter successivo. Un catalogo senza endpoint verificato resta nel registro, non viene trasformato in un URL supposto.

### MapLibre e distribuzione

Una sola istanza MapLibre per schermata; aggiornare source/layer invece di ricreare la mappa ad ogni filtro. Registrare protocollo PMTiles una sola volta e usare URL dal manifest. Gli ID feature devono essere stabili tra tile e dettaglio; `feature-state` per selezione. Caricamento cancellabile quando cambia città, errori separati da “nessun dato”, stati di attesa espliciti. Non scaricare tutti gli edifici delle undici città al primo avvio.

Hosting statico con HTTPS, CORS e richieste HTTP Range compatibili con PMTiles. Conservare attribuzioni basemap e dataset. Tile server e basemap hanno condizioni proprie: MapLibre non fornisce gratuitamente una basemap globale di produzione. Memorizzare filtri nella URL per condividere città, indicatore, periodo, selezione e release. Esportazione CSV con metadati; esportazione immagine con legenda, periodo e fonte, non screenshot senza contesto.

Budget iniziale da misurare su dispositivo/rete dichiarati: interfaccia utilizzabile entro 3 secondi dopo manifest e primi tile su connessione ordinaria, interazioni pannello senza chiamate bloccanti. È un obiettivo di sviluppo, non prestazione verificata. Misurare dimensione bundle, primo layer visibile, memoria su città grande e comportamento con WebGL non disponibile; offrire tabella di fallback.

### Test di accettazione

- Tutte le 11 città e 10 categorie sono raggiungibili; nessuna serie mancante mostra 0 o una barra piena.
- Almeno un layer reale per ciascuna città nel rilascio comune; se acquisizione bloccata, città indicata “in attesa di dati”, mai dichiarata completata.
- Ogni valore pubblicato risale a risorsa, periodo, formula, hash e release. Nessun dato fixture in produzione.
- Test matematici: percentuali nei limiti; NoData distinto da zero; somma conteggi conservata; conversione LST corretta; denominatore zero; medie pesate; soglie ed estremi.
- Test geografici: area in CRS metrico, geometrie valide, celle di bordo, duplicati, buffer rete e attraversamenti a livelli diversi.
- Test GTFS: calendari/eccezioni, fuso/DST, orari oltre 24:00, frequenze, duplicati e flag accessibilità sconosciuti.
- Test accessibilità: ignoto non diventa sì/no, limite stretto ≤ permissivo, endpoint non accessibile blocca il percorso, mancanza di audit visibile.
- Test UI: clic mappa sincronizza DNA; legenda e unità cambiano insieme; confronto rifiuta periodi/metodi incompatibili; selezione condivisa ripristina release; navigazione da tastiera e reduced motion.
- Data Gap Explorer distingue fonte individuata, scaricata, validata e pubblicabile; link alle fonti testati, errori conservati in audit.

### Ordine di consegna

Fase 1: scheletro applicazione e contratto dati; undici città, dieci bande, lacune corrette. Fase 2: WorldCover e GHSL, poi rete/servizi con QA e provenienza. Fase 3: fonti locali effettivamente acquisibili, iniziando da Rotterdam, Barcelona e Zagreb. Fase 4: trasporto con orari e accessibilità documentata. Fase 5: confronto e eventuale indice valutativo solo dopo approvazione metodologica dei pesi e dei set comuni. Nessun ranking globale richiesto per considerare riuscito il primo rilascio.

## 8 Istruzione pronta da usare con Claude

Usa questo documento come specifica di The Moreless City. Implementa una dashboard React e TypeScript con MapLibre e una pipeline Python riproducibile. Mantieni le undici città, le dieci categorie e i 70 indicatori identificati. Parti dal contratto dati, dal catalogo fonti e dagli stati mancanti; poi implementa il primo adapter reale e verifica un campione prima di estendere alle altre città. Non inventare endpoint, disponibilità, valori, coordinate di edifici o licenze. Non sostituire dati mancanti con numeri sintetici. Distingui osservati, proxy e mancanti in database, mappa, DNA e download. Le fixture possono esistere soltanto nei test e in una modalità demo esplicitamente separata. Ogni scelta che modifica formule, perimetri, popolazioni di riferimento o criteri di ranking va documentata. Consegna codice, istruzioni di avvio, lockfile, audit fonti, test e una release di dati tracciabile; indica quali indicatori restano non calcolabili. Prima di affermare che una città è coperta, verifica i suoi file e la loro compatibilità geografica e temporale.

## 9 Limiti della verifica e manutenzione

Data della verifica: 23 novembre 2026. Le pagine consultate possono cambiare; risultati indicizzati e aperture riuscite non garantiscono disponibilità futura del servizio. Nessun bulk download delle undici città, nessuna acquisizione autenticata LTA/CDS e nessuna validazione statistica dell'intero corpus sono stati eseguiti per questo documento. Il registro distingue questi casi per evitare che il brief venga scambiato per un dataset pronto.

Rieseguire l'audit prima della prima release e ad ogni aggiornamento dei dati; mantenere snapshot e changelog. Una modifica al metodo o a una fonte non deve riscrivere silenziosamente vecchie mappe o ranking. La grafica di riferimento della conversazione informa il brief tramite la descrizione testuale disponibile; questo documento non pretende di riprodurre fedelmente le immagini originali.
