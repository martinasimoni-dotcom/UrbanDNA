/**
 * Top bar. Landing and World: project name, Method, Explore. City and Data:
 * project name, city, All cities, Method, Data.
 */

import { findCity, useStore } from "../data/store";

interface Props {
  onMethod: () => void;
}

export function AppBar({ onMethod }: Props) {
  const view = useStore((state) => state.view);
  const release = useStore((state) => state.release);
  const cityId = useStore((state) => state.cityId);
  const setView = useStore((state) => state.setView);
  const city = findCity(release, cityId);
  const inWork = view === "city" || view === "gaps" || view === "compare";

  return (
    <header className={inWork ? "bar bar--work" : "bar"}>
      <div className="bar__left">
        <button type="button" className="bar__brand" onClick={() => setView("landing")}>
          The Moreless City
        </button>
        {view === "city" && city ? (
          <>
            <span className="bar__sep" aria-hidden="true" />
            <span className="bar__city">{city.name}</span>
          </>
        ) : null}
      </div>
      <nav className="bar__nav" aria-label="Main">
        {inWork ? (
          <button type="button" className="bar__link" onClick={() => setView("world")}>
            All cities
          </button>
        ) : null}
        <button type="button" className="bar__link" onClick={onMethod}>
          Method
        </button>
        {inWork ? (
          <button
            type="button"
            className="bar__link"
            aria-current={view === "gaps" || view === "compare" ? "page" : undefined}
            onClick={() => setView("gaps")}
          >
            Data
          </button>
        ) : (
          <button type="button" className="bar__cta" onClick={() => setView("world")}>
            Explore
          </button>
        )}
      </nav>
    </header>
  );
}
