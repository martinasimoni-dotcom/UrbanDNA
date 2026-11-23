/**
 * Composizione dell'applicazione.
 *
 * Il percorso è quello della specifica: landing con DNA → mappa mondiale con
 * undici città → mappa urbana con DNA Profile accanto. Data Gap Explorer e
 * confronto sono viste sorelle, raggiungibili dalla stessa barra.
 *
 * Gli stati sono tenuti distinti: caricamento, errore di rete e "nessun dato"
 * non si assomigliano, perché confonderli produrrebbe l'impressione di una
 * completezza inesistente.
 */

import { useEffect } from "react";
import { ComparePanel } from "./components/ComparePanel";
import { CityMap } from "./components/CityMap";
import { DataGapExplorer } from "./components/DataGapExplorer";
import { ExportPanel } from "./components/ExportPanel";
import { LandingDNA } from "./components/LandingDNA";
import { SourceDrawer } from "./components/SourceDrawer";
import { WorldSelector } from "./components/WorldSelector";
import { findCity, findSource, useStore, type View } from "./data/store";

const NAV: Array<{ view: View; label: string }> = [
  { view: "landing", label: "Landing" },
  { view: "world", label: "Undici città" },
  { view: "city", label: "Mappa urbana" },
  { view: "gaps", label: "Data Gap Explorer" },
  { view: "compare", label: "Confronto" },
];

export default function App() {
  const release = useStore((state) => state.release);
  const loading = useStore((state) => state.loading);
  const error = useStore((state) => state.error);
  const view = useStore((state) => state.view);
  const cityId = useStore((state) => state.cityId);
  const sourceDrawerId = useStore((state) => state.sourceDrawerId);
  const load = useStore((state) => state.load);
  const setView = useStore((state) => state.setView);
  const selectCity = useStore((state) => state.selectCity);
  const openSource = useStore((state) => state.openSource);

  useEffect(() => {
    void load();
  }, [load]);

  const city = findCity(release, cityId);
  const source = findSource(release, sourceDrawerId);

  return (
    <div className="app">
      <a className="skip-link" href="#main">
        Salta al contenuto
      </a>

      <header className="app__bar">
        <p className="app__brand">
          The Moreless City <span className="muted">· Urban DNA</span>
        </p>
        <nav aria-label="Viste">
          <ul className="app__nav">
            {NAV.map((entry) => (
              <li key={entry.view}>
                <button
                  type="button"
                  className={view === entry.view ? "navlink navlink--active" : "navlink"}
                  aria-current={view === entry.view ? "page" : undefined}
                  disabled={entry.view === "city" && !cityId}
                  onClick={() => setView(entry.view)}
                >
                  {entry.label}
                </button>
              </li>
            ))}
          </ul>
        </nav>
        {release ? (
          <p className="app__release">
            release <code>{release.manifest.release_id}</code> · metodo{" "}
            <code>{release.manifest.method_version}</code>
          </p>
        ) : null}
      </header>

      <main id="main" className="app__main">
        {loading ? (
          <p className="notice" role="status">
            Caricamento della release in corso…
          </p>
        ) : null}

        {error ? (
          <div className="notice notice--error" role="alert">
            <p>
              <strong>Errore di caricamento.</strong> {error}
            </p>
            <p className="muted">
              Questo è un errore, non un'assenza di dati. Generare la release con{" "}
              <code>python -m moreless export --release draft</code> dalla
              directory <code>pipeline/</code>.
            </p>
            <button type="button" className="button" onClick={() => void load()}>
              Riprova
            </button>
          </div>
        ) : null}

        {release && !loading ? (
          <>
            {view === "landing" ? (
              <LandingDNA
                categories={release.catalogue.categories}
                onExplore={() => setView("world")}
              />
            ) : null}

            {view === "world" ? (
              <WorldSelector release={release} onSelect={selectCity} />
            ) : null}

            {view === "city" ? (
              city ? (
                <CityMap release={release} city={city} onBack={() => setView("world")} />
              ) : (
                <p className="notice">
                  Nessuna città selezionata: aprirne una dalla mappa mondiale.
                </p>
              )
            ) : null}

            {view === "gaps" ? <DataGapExplorer release={release} /> : null}
            {view === "compare" ? <ComparePanel release={release} /> : null}

            {view !== "landing" ? <ExportPanel release={release} /> : null}
          </>
        ) : null}
      </main>

      {source ? <SourceDrawer source={source} onClose={() => openSource(null)} /> : null}

      <footer className="app__footer">
        {release ? (
          <>
            <p>
              {release.manifest.attribution.map((line) => (
                <span key={line} className="app__attribution">
                  {line}
                </span>
              ))}
            </p>
            <p className="muted">{release.manifest.disclaimer}</p>
          </>
        ) : null}
      </footer>
    </div>
  );
}
