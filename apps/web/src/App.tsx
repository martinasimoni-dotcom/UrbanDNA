/**
 * Application shell.
 *
 * Path: Landing with DNA → World with eleven cities → City map, with the DNA
 * profile opened by the user. Data (coverage, comparison, export) is a sibling
 * view reached from the top bar.
 *
 * Loading, network error and "no data" are kept apart: confusing them would
 * suggest a completeness that does not exist.
 */

import { useEffect, useState } from "react";
import { AppBar } from "./components/AppBar";
import { CityMap } from "./components/CityMap";
import { DataView } from "./components/DataView";
import { LandingDNA } from "./components/LandingDNA";
import { MethodDialog } from "./components/MethodDialog";
import { SourceDrawer } from "./components/SourceDrawer";
import { WorldSelector } from "./components/WorldSelector";
import { findCity, findSource, useStore } from "./data/store";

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
  const [methodOpen, setMethodOpen] = useState(false);

  useEffect(() => {
    void load();
  }, [load]);

  const city = findCity(release, cityId);
  const source = findSource(release, sourceDrawerId);
  const fullBleed = view === "landing" || view === "world" || view === "city";

  return (
    <div className="app">
      <a className="skip-link" href="#main">
        Skip to content
      </a>

      <AppBar onMethod={() => setMethodOpen(true)} />

      <main id="main" className={fullBleed ? "app__main app__main--bleed" : "app__main"}>
        {loading ? (
          <p className="notice notice--center" role="status">
            Loading release…
          </p>
        ) : null}

        {error ? (
          <div className="notice notice--error notice--center" role="alert">
            <p>
              <strong>Loading error.</strong> {error}
            </p>
            <p className="muted">
              This is an error, not an absence of data. Generate the release with{" "}
              <code>python -m moreless export --release draft</code> from the{" "}
              <code>pipeline/</code> directory.
            </p>
            <button type="button" className="button" onClick={() => void load()}>
              Retry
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
                <CityMap key={city.id} release={release} city={city} onBack={() => setView("world")} />
              ) : (
                <p className="notice notice--center">
                  No city selected: open one from the world map.
                </p>
              )
            ) : null}

            {view === "gaps" || view === "compare" ? <DataView release={release} /> : null}
          </>
        ) : null}
      </main>

      {source ? <SourceDrawer source={source} onClose={() => openSource(null)} /> : null}
      {methodOpen ? (
        <MethodDialog
          onClose={() => setMethodOpen(false)}
          cellRules={release?.manifest.cell_rules ?? []}
          knownLimits={release?.manifest.known_limits ?? []}
          gridSizeM={release?.manifest.grid.size_m ?? 250}
        />
      ) : null}
    </div>
  );
}
