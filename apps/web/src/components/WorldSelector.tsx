/**
 * Mappa mondiale con gli undici marker.
 *
 * Ogni marker riporta nome, stato di elaborazione e copertura. La posizione è
 * il centroide della geometria quando il perimetro ufficiale è stato acquisito,
 * e altrimenti il `label_point`, che è un punto di etichetta approssimato e
 * marcato proxy. La didascalia dichiara quale dei due si sta guardando.
 *
 * La vista tabellare non è un ripiego per browser rotti: è un'alternativa
 * sempre disponibile alla mappa, usabile da tastiera.
 */

import { useEffect, useRef } from "react";
import maplibregl from "maplibre-gl";
import { cityStatus, useStore } from "../data/store";
import type { City, Release } from "../data/types";
import { useMapInstance } from "../map/useMapInstance";

interface Props {
  release: Release;
  onSelect: (cityId: string) => void;
}

export function WorldSelector({ release, onSelect }: Props) {
  const container = useRef<HTMLDivElement>(null);
  const tableMode = useStore((state) => state.tableMode);
  const setTableMode = useStore((state) => state.setTableMode);
  const { map, ready, webgl } = useMapInstance(container, { center: [12, 20], zoom: 1.2 });
  const markersRef = useRef<maplibregl.Marker[]>([]);

  useEffect(() => {
    if (!map || !ready) return;

    for (const marker of markersRef.current) marker.remove();
    markersRef.current = [];

    for (const city of release.cities) {
      const status = cityStatus(release, city.id);
      // Centroide della geometria quando il perimetro e stato acquisito,
      // altrimenti punto di etichetta proxy: i due non si confondono.
      const point = city.center ?? city.label_point;
      const element = document.createElement("button");
      element.type = "button";
      element.className = "marker";
      element.setAttribute(
        "aria-label",
        `${city.name}, ${city.country}. ${status.label}. Apri la mappa urbana.`,
      );
      element.innerHTML = `
        <span class="marker__dot" aria-hidden="true"></span>
        <span class="marker__label">
          <span class="marker__name"></span>
          <span class="marker__status"></span>
        </span>`;
      // textContent, non innerHTML, per i valori: i nomi arrivano dai dati.
      element.querySelector(".marker__name")!.textContent = city.name;
      element.querySelector(".marker__status")!.textContent = status.label;
      element.addEventListener("click", () => onSelect(city.id));

      markersRef.current.push(
        new maplibregl.Marker({ element, anchor: "left" })
          .setLngLat([point.lon, point.lat])
          .addTo(map),
      );
    }

    return () => {
      for (const marker of markersRef.current) marker.remove();
      markersRef.current = [];
    };
  }, [map, ready, release, onSelect]);

  const showTable = tableMode || !webgl;

  return (
    <section className="world" aria-labelledby="world-title">
      <header className="world__header">
        <div>
          <h2 id="world-title">Undici città</h2>
          <p className="muted">
            Dove il confine ufficiale è stato acquisito il marker sta sul
            centroide del perimetro; altrove su un punto di etichetta
            approssimato, marcato proxy. Non sono la stessa cosa: la tabella
            distingue le città con e senza perimetro.
          </p>
        </div>
        <label className="toggle">
          <input
            type="checkbox"
            checked={showTable}
            disabled={!webgl}
            onChange={(event) => setTableMode(event.target.checked)}
          />
          Vista tabellare
        </label>
      </header>

      {!webgl ? (
        <p className="notice notice--warning" role="status">
          WebGL non disponibile in questo browser: la mappa non può essere
          disegnata. La tabella sotto contiene le stesse informazioni.
        </p>
      ) : null}

      <div className={showTable ? "world__map world__map--hidden" : "world__map"}>
        <div ref={container} className="map-canvas" />
        {!release.manifest.basemap.configured ? (
          <p className="notice notice--inline">
            Nessuna basemap configurata: {release.manifest.basemap.note}
          </p>
        ) : null}
      </div>

      {showTable ? <CityTable release={release} onSelect={onSelect} /> : null}
    </section>
  );
}

function CityTable({ release, onSelect }: { release: Release; onSelect: (id: string) => void }) {
  return (
    <div className="table-scroll">
      <table className="data-table">
        <caption>
          Undici città con stato di elaborazione, perimetro e fonti locali
          individuate.
        </caption>
        <thead>
          <tr>
            <th scope="col">Città</th>
            <th scope="col">Paese</th>
            <th scope="col">Stato</th>
            <th scope="col">Perimetro</th>
            <th scope="col">CRS di analisi</th>
            <th scope="col">Fonti locali</th>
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
            {city.perimeter.kind} · versione {city.perimeter.boundary_version}
          </>
        ) : (
          <span className="missing">Non acquisito ({city.perimeter.missing_reason})</span>
        )}
      </td>
      <td>
        <code>{city.analysis_crs}</code>
      </td>
      <td>{city.local_source_ids.length}</td>
      <td>
        <button type="button" className="button" onClick={() => onSelect(city.id)}>
          Apri
        </button>
      </td>
    </tr>
  );
}
