/**
 * Mappa urbana con il DNA Profile accanto (pannello inferiore su mobile).
 *
 * Una sola istanza MapLibre: cambiare indicatore aggiorna source e layer, non
 * ricrea la mappa. Il caricamento è cancellabile quando cambia città, e lo
 * stato "nessun dato" resta distinto da un errore di rete.
 */

import { useEffect, useRef } from "react";
import { findIndicator, findRecord, useStore } from "../data/store";
import type { City, Release } from "../data/types";
import { useMapInstance } from "../map/useMapInstance";
import { AreaInspector } from "./AreaInspector";
import { DNAProfile } from "./DNAProfile";
import { LayerPicker } from "./LayerPicker";
import { Legend } from "./Legend";
import { TableView } from "./TableView";

interface Props {
  release: Release;
  city: City;
  onBack: () => void;
}

export function CityMap({ release, city, onBack }: Props) {
  const container = useRef<HTMLDivElement>(null);
  const indicatorId = useStore((state) => state.indicatorId);
  const areaId = useStore((state) => state.areaId);
  const setAreaId = useStore((state) => state.setAreaId);
  const tableMode = useStore((state) => state.tableMode);
  const setTableMode = useStore((state) => state.setTableMode);

  const { map, ready, webgl } = useMapInstance(container, {
    center: [city.label_point.lon, city.label_point.lat],
    zoom: 10,
  });

  // Il cambio di città sposta la vista sull'istanza esistente.
  useEffect(() => {
    if (!map || !ready) return;
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    map.jumpTo({ center: [city.label_point.lon, city.label_point.lat], zoom: 10 });
    if (!reduceMotion) map.triggerRepaint();
  }, [map, ready, city]);

  // I layer dell'indicatore attivo si aggiungono e rimuovono sull'istanza
  // esistente. In questa release `manifest.layers` è vuoto per costruzione:
  // nessun input è stato acquisito, quindi non c'è nulla da disegnare.
  useEffect(() => {
    if (!map || !ready || !indicatorId) return;
    const layer = release.manifest.layers.find(
      (entry) => entry.city_id === city.id && entry.indicator_id === indicatorId,
    );
    if (!layer) return;

    const sourceId = `src-${layer.id}`;
    if (!map.getSource(sourceId)) {
      if (layer.kind === "pmtiles-vector") {
        map.addSource(sourceId, { type: "vector", url: layer.url, attribution: layer.attribution });
      } else if (layer.kind === "xyz-raster") {
        map.addSource(sourceId, {
          type: "raster",
          tiles: [layer.url],
          tileSize: 256,
          attribution: layer.attribution,
        });
      } else {
        map.addSource(sourceId, { type: "geojson", data: layer.url, attribution: layer.attribution });
      }
    }
    return () => {
      if (map.getLayer(layer.id)) map.removeLayer(layer.id);
      if (map.getSource(sourceId)) map.removeSource(sourceId);
    };
  }, [map, ready, indicatorId, release, city.id]);

  const found = findIndicator(release, indicatorId);
  const record = indicatorId
    ? findRecord(release, city.id, indicatorId, null, areaId)
    : null;
  const activeLayer =
    release.manifest.layers.find(
      (entry) => entry.city_id === city.id && entry.indicator_id === indicatorId,
    ) ?? null;

  const showTable = tableMode || !webgl;

  return (
    <section className="city" aria-labelledby="city-title">
      <header className="city__header">
        <div>
          <button type="button" className="button button--ghost" onClick={onBack}>
            ← Undici città
          </button>
          <h2 id="city-title">
            {city.name} <span className="muted">· {city.country}</span>
          </h2>
          <p className="muted">
            Fuso {city.timezone} · codice territoriale{" "}
            {city.territorial_code ? (
              <>
                <code>{city.territorial_code.value}</code> ({city.territorial_code.scheme},
                verifica {city.territorial_code.verification_status})
              </>
            ) : (
              "non registrato"
            )}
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

      <div className="city__body">
        <div className="city__map-column">
          {!webgl ? (
            <p className="notice notice--warning" role="status">
              WebGL non disponibile: la mappa non può essere disegnata. La vista
              tabellare contiene gli stessi record.
            </p>
          ) : null}

          <div className={showTable ? "city__map city__map--hidden" : "city__map"}>
            <div ref={container} className="map-canvas" />
            <div className="map-overlay">
              {!city.perimeter.official_boundary ? (
                <p className="notice notice--inline">
                  Perimetro non disegnato: il confine amministrativo ufficiale non
                  è acquisito ({city.perimeter.missing_reason}). Una bounding box
                  non è la città, quindi non ne viene mostrata una.
                </p>
              ) : null}
              {!activeLayer ? (
                <p className="notice notice--inline">
                  {release.manifest.layers_note}
                </p>
              ) : null}
            </div>
          </div>

          {showTable ? <TableView release={release} cityId={city.id} areaId={areaId} /> : null}

          {found ? (
            <Legend
              category={found.category}
              indicator={found.indicator}
              record={record}
              layer={activeLayer}
            />
          ) : null}

          <LayerPicker
            release={release}
            cityId={city.id}
            activeIndicatorId={indicatorId}
            areaId={areaId}
          />
        </div>

        <div className="city__dna-column">
          <AreaInspector
            city={city}
            manifest={release.manifest}
            areaId={areaId}
            onResetArea={() => setAreaId("city")}
          />
          <DNAProfile release={release} cityId={city.id} areaId={areaId} />
        </div>
      </div>
    </section>
  );
}
