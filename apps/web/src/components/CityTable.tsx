/**
 * "All cities": the eleven cities as a readable table, the text alternative to the world map.
 *
 * Readable columns first (city, country, indicators published, boundary type, area). The technical
 * facts (boundary version and hash, analysis CRS, local sources) sit in an expandable "Details".
 * Boundary type: Official when the perimeter comes from the national statistical office (observed),
 * OSM proxy when it is an OpenStreetMap administrative relation (proxy).
 */

import { cityStatus } from "../data/store";
import type { City, Release } from "../data/types";

interface Props {
  release: Release;
  onSelect: (cityId: string) => void;
  onMapView: () => void;
}

export function boundaryType(city: City): "Official" | "OSM proxy" | "Not acquired" {
  if (!city.perimeter.official_boundary) return "Not acquired";
  return city.perimeter.evidence_type === "observed" ? "Official" : "OSM proxy";
}

function formatArea(km2: number | undefined): string {
  if (km2 === undefined) return "—";
  return `${new Intl.NumberFormat("en-US", { maximumFractionDigits: km2 < 100 ? 1 : 0 }).format(km2)} km²`;
}

export function CityTable({ release, onSelect, onMapView }: Props) {
  return (
    <div className="cities-page">
      <header className="cities-page__head">
        <div>
          <h1 className="cities-page__title">All cities</h1>
          <p className="cities-page__lead">
            The eleven cities of the study. For each one: how many of the 70 indicators already have a
            value, what kind of boundary the analysis uses, and how large the area is. Open a city to
            read it on the map.
          </p>
        </div>
        <button type="button" className="cta cities-page__map" onClick={onMapView}>
          ← Map view
        </button>
      </header>

      <div className="table-scroll">
        <table className="data-table cities-table">
          <caption className="sr-only">
            The eleven cities with indicators published, boundary type and area.
          </caption>
          <thead>
            <tr>
              <th scope="col">City</th>
              <th scope="col">Country</th>
              <th scope="col">Indicators published</th>
              <th scope="col">Boundary</th>
              <th scope="col" className="num">
                Area
              </th>
              <th scope="col">
                <span className="sr-only">Open</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {release.cities.map((city) => (
              <CityRow key={city.id} city={city} release={release} onSelect={onSelect} />
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function CityRow({ city, release, onSelect }: { city: City; release: Release; onSelect: (id: string) => void }) {
  const status = cityStatus(release, city.id);
  const total = status.indicators || 1;
  const share = Math.round((100 * status.withValue) / total);
  const type = boundaryType(city);
  const p = city.perimeter;
  return (
    <>
      <tr>
        <th scope="row">{city.name}</th>
        <td>{city.country}</td>
        <td>
          <div className="meter" title={`${status.withValue} of ${status.indicators} indicators have a value`}>
            <span className="meter__bar" aria-hidden="true">
              <span className="meter__fill" style={{ width: `${share}%` }} />
            </span>
            <span className="meter__text">
              {status.withValue} <span className="muted">/ {status.indicators}</span>
            </span>
          </div>
        </td>
        <td>
          <span className={type === "Official" ? "pill pill--official" : "pill"}>{type}</span>
        </td>
        <td className="num">{formatArea(p.analysis_area_km2)}</td>
        <td>
          <button type="button" className="button" onClick={() => onSelect(city.id)}>
            Open
          </button>
        </td>
      </tr>
      <tr className="cities-table__details">
        <td colSpan={6}>
          <details>
            <summary>Details for {city.name}</summary>
            <dl className="details-list">
              <dt>Boundary source</dt>
              <dd>{p.official_boundary ?? `Not acquired (${p.missing_reason ?? "reason not recorded"})`}</dd>
              <dt>Boundary kind</dt>
              <dd>{p.kind ?? "—"}</dd>
              <dt>Version and hash</dt>
              <dd>
                <code>{p.boundary_version ?? "—"}</code>
              </dd>
              <dt>Analysis CRS</dt>
              <dd>
                <code>{city.analysis_crs}</code>
              </dd>
              <dt>Administrative area</dt>
              <dd>{formatArea(p.admin_area_km2)}</dd>
              <dt>Local sources</dt>
              <dd>{city.local_source_ids.length > 0 ? city.local_source_ids.join(", ") : "none registered"}</dd>
            </dl>
          </details>
        </td>
      </tr>
    </>
  );
}
