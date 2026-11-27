/**
 * World: a black map with eleven coloured points.
 *
 * Click a point and the map flies in; a card then offers "Open the city". The
 * point colour is decorative identity, not a value; the processing status is
 * always written out. Names appear only once the map has zoomed in, because at
 * world scale the six European cities would overlap.
 *
 * A city list and a table remain available: the geographic choice has a text
 * alternative that works without a pointer or without WebGL.
 */

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import maplibregl from "maplibre-gl";
import { cityStatus, useStore } from "../data/store";
import type { City, Release } from "../data/types";
import { useMapInstance } from "../map/useMapInstance";
import { basemapLayers, cityBasemapUrl, CITY_BASEMAP_ATTRIBUTION } from "../map/basemap";
import { cityViewport } from "../map/viewport";

interface Props {
  release: Release;
  onSelect: (cityId: string) => void;
}

/** Decorative identity colours. They carry no meaning and are not the dimension palette. */
const CITY_COLORS: Record<string, string> = {
  barcelona: "#F472D0",
  bogota: "#F6D85E",
  jakarta: "#5AB6FF",
  krakow: "#A7D94C",
  nairobi: "#FFB17A",
  rotterdam: "#46D6B3",
  "sao-paulo": "#B69CFF",
  singapore: "#79DFE8",
  skopje: "#F58EAB",
  tirana: "#FF8A5B",
  zagreb: "#E6F26B",
};

const WORLD_CENTER: [number, number] = [14, 22];

function prefersReducedMotion(): boolean {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

export function WorldSelector({ release, onSelect }: Props) {
  const container = useRef<HTMLDivElement>(null);
  const tableMode = useStore((state) => state.tableMode);
  const setTableMode = useStore((state) => state.setTableMode);
  const worldZoom = useMemo(() => {
    const width = typeof window === "undefined" ? 1440 : window.innerWidth;
    return Math.max(0.6, Math.log2(width / 512) - 0.05);
  }, []);
  const { map, ready, webgl } = useMapInstance(container, {
    center: WORLD_CENTER,
    zoom: worldZoom,
    navigation: "top-left",
  });
  const markersRef = useRef<maplibregl.Marker[]>([]);
  const [focusId, setFocusId] = useState<string | null>(null);
  const [listOpen, setListOpen] = useState(false);

  const cities = useMemo(
    () => [...release.cities].sort((a, b) => a.name.localeCompare(b.name, "en")),
    [release.cities],
  );
  const focus = cities.find((city) => city.id === focusId) ?? null;

  const flyToCity = useCallback(
    (city: City) => {
      setFocusId(city.id);
      setListOpen(false);
      if (!map) return;
      // Frame the city's own extent (the cells with a value, else the perimeter), so each
      // city arrives at the zoom that fits it, not at one fixed zoom for all. The card sits
      // at the bottom, so the frame leaves room for it.
      const point = city.center ?? city.label_point;
      const viewport = cityViewport(city);
      const duration = prefersReducedMotion() ? 0 : 1400;
      const camera = viewport
        ? map.cameraForBounds(
            [
              [viewport[0], viewport[1]],
              [viewport[2], viewport[3]],
            ],
            { padding: { top: 90, left: 60, right: 60, bottom: 260 }, maxZoom: 11 },
          )
        : undefined;
      if (camera?.center && camera.zoom !== undefined) {
        const { lng, lat } = maplibregl.LngLat.convert(camera.center as [number, number]);
        map.flyTo({ center: [lng, lat], zoom: camera.zoom, duration, essential: true });
      } else {
        map.flyTo({ center: [point.lon, point.lat], zoom: 6.2, duration, essential: true });
      }
    },
    [map],
  );

  // The world file stops at zoom 6, so a city that is focused gets its own basemap laid over it:
  // the same roads and buildings the city map shows, instead of coarse over-zoomed tiles.
  useEffect(() => {
    if (!map || !ready || !focusId) return;
    const source = "focus-basemap";
    const prefix = "focus-bm-";
    if (!map.getSource(source)) {
      map.addSource(source, { type: "vector", url: cityBasemapUrl(focusId), attribution: CITY_BASEMAP_ATTRIBUTION });
      for (const layer of basemapLayers(source)) {
        if (layer.type === "background") continue; // the world file already paints the background
        map.addLayer({ ...layer, id: prefix + layer.id } as maplibregl.LayerSpecification);
      }
    }
    return () => {
      if (!map.getStyle()) return;
      for (const layer of map.getStyle().layers ?? []) {
        if (layer.id.startsWith(prefix)) map.removeLayer(layer.id);
      }
      if (map.getSource(source)) map.removeSource(source);
    };
  }, [map, ready, focusId]);

  const backToWorld = useCallback(() => {
    setFocusId(null);
    map?.flyTo({
      center: WORLD_CENTER,
      zoom: worldZoom,
      duration: prefersReducedMotion() ? 0 : 1100,
      essential: true,
    });
  }, [map, worldZoom]);

  useEffect(() => {
    if (!map || !ready) return;
    for (const marker of markersRef.current) marker.remove();
    markersRef.current = [];

    for (const city of release.cities) {
      const status = cityStatus(release, city.id);
      const point = city.center ?? city.label_point;
      const color = CITY_COLORS[city.id] ?? "#F2F4F3";
      const element = document.createElement("button");
      element.type = "button";
      element.className = "pin";
      element.dataset.city = city.id;
      element.style.setProperty("--pin", color);
      element.setAttribute("aria-label", `${city.name}, ${city.country}. ${status.label}. Open on the map.`);
      element.innerHTML = `
        <span class="pin__ring" aria-hidden="true"></span>
        <span class="pin__core" aria-hidden="true"></span>
        <span class="pin__label"></span>`;
      // textContent, not innerHTML: names come from data.
      element.querySelector(".pin__label")!.textContent = city.name;
      element.addEventListener("click", () => flyToCity(city));
      markersRef.current.push(
        new maplibregl.Marker({ element, anchor: "center" })
          .setLngLat([point.lon, point.lat])
          .addTo(map),
      );
    }
    return () => {
      for (const marker of markersRef.current) marker.remove();
      markersRef.current = [];
    };
  }, [map, ready, release, flyToCity]);

  // Selected state of the pins.
  useEffect(() => {
    for (const marker of markersRef.current) {
      const element = marker.getElement();
      element.classList.toggle("pin--selected", element.dataset.city === focusId);
    }
  }, [focusId, map, ready]);

  const showTable = tableMode || !webgl;
  const focusStatus = focus ? cityStatus(release, focus.id) : null;

  return (
    <section className="world" aria-label="World map of the eleven cities">
      {!webgl ? (
        <p className="notice notice--warning notice--center" role="status">
          WebGL is not available in this browser, so the map cannot be drawn. The table
          below holds the same information.
        </p>
      ) : null}

      <div
        className={
          (showTable ? "world__map world__map--hidden" : "world__map") +
          (focus ? " world__map--focus" : "")
        }
      >
        <div ref={container} className="map-canvas" />

        {!focus ? <p className="world__hint">Click a city to open it.</p> : null}

        <div className="world__bottomleft">
          {focus ? (
            <button type="button" className="chip" onClick={backToWorld}>
              ← Whole world
            </button>
          ) : (
            <button
              type="button"
              className="chip"
              aria-expanded={listOpen}
              onClick={() => setListOpen((open) => !open)}
            >
              City list
            </button>
          )}
          {webgl ? (
            <label className="chip chip--check">
              <input
                type="checkbox"
                checked={tableMode}
                onChange={(event) => setTableMode(event.target.checked)}
              />
              Table view
            </label>
          ) : null}
        </div>

        {listOpen && !focus ? (
          <nav className="citylist" aria-label="City list">
            {cities.map((city) => {
              const status = cityStatus(release, city.id);
              return (
                <button
                  key={city.id}
                  type="button"
                  className="citylist__item"
                  onClick={() => flyToCity(city)}
                >
                  <span
                    className="citylist__dot"
                    style={{ backgroundColor: CITY_COLORS[city.id] }}
                    aria-hidden="true"
                  />
                  <span className="citylist__text">
                    <span className="citylist__name">{city.name}</span>
                    <span className="citylist__meta">
                      {city.country} · {status.awaiting ? "Awaiting data" : "Partial coverage"}
                    </span>
                  </span>
                </button>
              );
            })}
          </nav>
        ) : null}

        {focus && focusStatus ? (
          <aside className="citycard" aria-live="polite">
            <p className="citycard__country">{focus.country}</p>
            <h2 className="citycard__name">{focus.name}</h2>
            <p className="citycard__status">
              <span
                className="citycard__dot"
                style={{ backgroundColor: CITY_COLORS[focus.id] }}
                aria-hidden="true"
              />
              {focusStatus.awaiting ? "Awaiting data" : "Partial coverage"}
            </p>
            <p className="citycard__detail">
              {focusStatus.awaiting
                ? "Data not yet acquired."
                : `${focusStatus.withValue} of ${focusStatus.indicators} indicators published.`}
            </p>
            {focusStatus.awaiting ? (
              <p className="citycard__soon">Data coming soon</p>
            ) : (
              <button type="button" className="cta" onClick={() => onSelect(focus.id)}>
                Open the city
              </button>
            )}
          </aside>
        ) : null}
      </div>

      {showTable ? <CityTable release={release} onSelect={onSelect} /> : null}
    </section>
  );
}

function CityTable({ release, onSelect }: { release: Release; onSelect: (id: string) => void }) {
  return (
    <div className="table-scroll table-scroll--pad">
      <table className="data-table">
        <caption>The eleven cities with processing status, perimeter and local sources.</caption>
        <thead>
          <tr>
            <th scope="col">City</th>
            <th scope="col">Country</th>
            <th scope="col">Status</th>
            <th scope="col">Perimeter</th>
            <th scope="col">Analysis CRS</th>
            <th scope="col">Local sources</th>
            <th scope="col" />
          </tr>
        </thead>
        <tbody>
          {release.cities.map((city) => (
            <CityRow key={city.id} city={city} release={release} onSelect={onSelect} />
          ))}
        </tbody>
      </table>
    </div>
  );
}

function CityRow({
  city,
  release,
  onSelect,
}: {
  city: City;
  release: Release;
  onSelect: (id: string) => void;
}) {
  const status = cityStatus(release, city.id);
  return (
    <tr>
      <th scope="row">{city.name}</th>
      <td>{city.country}</td>
      <td>
        <span className={status.awaiting ? "pill pill--awaiting" : "pill"}>{status.label}</span>
      </td>
      <td>
        {city.perimeter.official_boundary ? (
          <>
            {city.perimeter.kind} · version {city.perimeter.boundary_version}
          </>
        ) : (
          <span className="missing">Not acquired ({city.perimeter.missing_reason})</span>
        )}
      </td>
      <td>
        <code>{city.analysis_crs}</code>
      </td>
      <td>{city.local_source_ids.length}</td>
      <td>
        <button type="button" className="button" onClick={() => onSelect(city.id)}>
          Open
        </button>
      </td>
    </tr>
  );
}
