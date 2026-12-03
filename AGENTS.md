# The Moreless City — regole di lavoro

App per leggere e confrontare la spazialità urbana: 11 città × 10 dimensioni × 70
indicatori. Tesi di architettura, deadline **14 dicembre**. Il risultato deve
essere professionale, non "fatto da un'IA".

## Prima di toccare qualcosa

Leggi in quest'ordine: `docs/HANDOFF.md`, poi il dossier (il file `DOSSIER.md` nella radice,
la specifica), poi `config/` e `schemas/`, poi `pipeline/`. Se il codice
contraddice il dossier, segnalalo **prima** di cambiare qualcosa.

## Regole che valgono sempre

- L'interfaccia è tutta in inglese.
- Mai inventare valori, disponibilità o endpoint. Se una sorgente manca o non è
  raggiungibile, il dato è "missing" con il motivo scritto. Missing non è zero.
- Distingui sempre Observed / Proxy / Missing. Le classificazioni satellitari
  sono Proxy.
- Gli URL delle fonti si trovano leggendo la pagina ufficiale o elencando il
  bucket, mai indovinando una convenzione.
- Il DNA decorativo porta l'etichetta "Illustrative scheme". Le fixture solo in
  modalità demo, chiaramente etichettate.
- Dopo ogni passo fai girare typecheck, build e test, e riporta i numeri.
  Lavora un passo alla volta.
- Non fare push su `main`. Si lavora su `ui-v2` e poi pull request. **Chiedi
  prima di ogni push.**

## Decisioni di design già prese (non cambiarle)

- Landing A → World con 11 punti colorati cliccabili (zoom + card "Open the
  city") → City con la mappa al centro. Il pannello DNA si apre solo quando lo
  sceglie l'utente. Nel World non ci sono nomi di città sulla mappa.
- Sfondo nero, colori brillanti. Font: TWK Everett, fallback Hanken Grotesk.
- Righe DNA: una per dimensione, una tacca per indicatore. Pieno = Observed,
  tratteggiato = Proxy, linea spezzata = Missing. Le righe si espandono.

## Comandi

```bash
# Test della pipeline (dalla radice)
python -m pytest tests

# Pipeline: va lanciata dalla directory pipeline/
cd pipeline && python -m moreless <audit|fetch|build|validate|export> ...

# Frontend
cd apps/web && npx tsc --noEmit && npm run build && npx vitest run
```

## Cose apprese che non si vedono dal codice

- Il rename atomico della release può fallire su Windows se il dev server tiene
  aperta `apps/web/public/`: `export` ritenta e fa rollback, ma conviene fermare
  il server prima di un export lungo.
- I dati scaricati vanno in `data/raw/` (cache immutabile con hash), gli
  intermedi in `data/interim/`, i perimetri e i bundle in `data/processed/`:
  tutto fuori da git.
- `export` non calcola nulla: unisce i bundle già prodotti da `build`.
- I valori per cella sono validati prima della pubblicazione: se la validazione
  fallisce, non si pubblica nulla.
- I test non devono mai toccare la rete né le cartelle `data/` reali: `tests/conftest.py`
  blocca `urlopen`. Un test vecchio che dava per scontato "Nairobi non ha perimetro" ha
  scaricato una tile da 135 MB prima dell'approvazione. I test usano cartelle temporanee.
- Verso OpenStreetMap: al massimo una richiesta al secondo per host, User-Agent che
  identifica l'app e nessun contatto personale (email) dentro. Il limite sta in
  `adapters/base.py` (`MIN_INTERVAL_S`).
- I download delle fonti elencate in `docs/SOURCES_LOG.md` e `docs/INDICATOR_PLAN.md` sono
  pre-approvati dal proprietario (1 dicembre 2026); per fonti nuove si chiede. Ogni fonte scaricata
  va in `docs/SOURCES_LOG.md` con URL, data, dimensione, SHA-256, licenza e città.
- `build` non scarica mai: legge le tile da `worldcover.cached_tiles`. I download di tile
  passano da `download_tiles`, che li fa uno alla volta, li confronta con dimensione ed ETag del
  listing (multiparte, parti da 8 MiB) e si ferma al primo errore.
- Un dev server acceso su `apps/web/` blocca l'`export` su Windows: fermarlo prima.
- Aree ufficiali che si leggono bene da qui: Idescat (API emex), IBGE SIDRA, SingStat Table
  Builder. Non rispondono bene: IBGE Cidades (403), BPS (403), KNBS (TLS), sdp.gov.co.
- I dati generati (`apps/web/public/data/releases/`, `docs/coverage.csv`) e le tile **non sono
  in git né in LFS**: si rigenerano con `python -m moreless regenerate` (da `pipeline/`). Prima di
  committare controllare con `git status` che non siano rientrati.
- Le celle di sola acqua si gestiscono per città (`cells_without_land` in `cities.yml`): `exclude`
  solo dove il perimetro include il mare (Singapore, Jakarta), `keep` altrove. Una regola
  uniforme cancellava invasi e fiumi (São Paulo, Rotterdam).
- Deploy su Netlify: dalla CLI, dalla cartella `apps/web/dist` già costruita (contiene dati e basemap, che non
  sono in git). `netlify.toml` salta le build da Git (`ignore = "exit 0"`): nella lista dei deploy compaiono come
  annullate, ed è voluto. Il sito è `morelessdna` (id in `netlify sites:list`). Il login lo fa l'utente nel browser.
- Cambiare branch fra uno che traccia i file generati e uno che non li traccia li sovrascrive o li cancella
  (è successo con `main` prima dell'allineamento). Dopo un cambio di branch controllare `apps/web/public/data/releases/`
  e, se manca `active.json`, rieseguire `python -m moreless export --release draft`.
