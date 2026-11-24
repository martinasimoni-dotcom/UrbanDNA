/**
 * Mappa urbana con il DNA Profile accanto (pannello inferiore su mobile).
 *
 * Una sola istanza MapLibre: cambiare indicatore aggiorna filtri ed espressioni
 * di colore sulla sorgente esistente, non ricrea la mappa e non riscarica la
 * geometria della griglia. Lo stato "nessun dato" resta distinto da un errore
 * di rete, e la cella selezionata sopravvive al cambio di indicatore.
 */

import { useEffect, useRef } from "react";
import type { MapGeoJSONFeature } from "maplibre-gl";
import { findIndicator, findLayer, findRecord, useStore } from "../data/store";
import type { City, Release } from "../data/types";
import { applyGridLayer, layerIds, removeGridLayer } from "../map/gridLayer";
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
  const fetchCellDetails = useStore((state) => state.fetchCellDetails);

  const center = city.center ?? city.label_point;
  const { map, ready, webgl } = useMapInstance(container, {
    center: [center.lon, center.lat],
    zoom: 10,
  });

  const activeLayer = findLayer(release, city.id, indicatorId);

  // Inquadratura: il bbox dell'AOI quando il perimetro è stato acquisito,
  // altrimenti il punto di etichetta proxy, senza finta precisione.
  useEffect(() => {
    if (!map || !ready) return;
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (city.bbox_wgs84) {
      const [west, south, east, north] = city.bbox_wgs84;
      map.fitBounds(
        [
          [west, south],
          [east, north],
        ],
        { padding: 28, duration: reduceMotion ? 0 : 600 },
      );
    } else {
      const point = city.center ?? city.label_point;
      map.jumpTo({ center: [point.lon, point.lat], zoom: 10 });
    }
  }, [map, ready, city]);

  // Layer dell'indicatore attivo. Il descrittore e la sua URL arrivano dal
  // manifest: il frontend non costruisce percorsi di artefatti.
  useEffect(() => {
    if (!map || !ready) return;
    if (!activeLayer) return;
    applyGridLayer(map, {
      descriptor: activeLayer,
      url: activeLayer.url,
      selectedAreaId: areaId,
    });
    return () => {
      if (map.getStyle()) removeGridLayer(map, activeLayer);
    };
  }, [map, ready, activeLayer, areaId]);

  // Clic su una cella: aggiorna la selezione, anche quando la cella è una
  // lacuna, perché il motivo della lacuna è parte del risultato.
  useEffect(() => {
    if (!map || !ready || !activeLayer) return;
    const handler = (event: { features?: MapGeoJSONFeature[] }) => {
      const id = event.features?.[0]?.id;
      if (typeof id === "string") setAreaId(id);
    };
    const enter = () => {
      map.getCanvas().style.cursor = "pointer";
    };
    const leave = () => {
      map.getCanvas().style.cursor = "";
    };

    // I gestori vanno legati ai layer: un `click` sulla mappa non porta
    // `features`, e le celle senza valore devono restare cliccabili.
    const ids = layerIds(activeLayer);
    const targets = [ids.fill, ids.missing].filter((id) => map.getLayer(id));
    for (const id of targets) {
      map.on("click", id, handler);
      map.on("mouseenter", id, enter);
      map.on("mouseleave", id, leave);
    }
    return () => {
      for (const id of targets) {
        map.off("click", id, handler);
        map.off("mouseenter", id, enter);
        map.off("mouseleave", id, leave);
      }
    };
  }, [map, ready, activeLayer, setAreaId]);

  // Dettagli per cella di tutti gli indicatori con un layer: servono al DNA
  // Profile, che deve mostrare la cella selezionata su tutte le dimensioni.
  useEffect(() => {
    if (areaId === "city") return;
    for (const layer of release.manifest.layers) {
      if (layer.city_id === city.id) {
        void fetchCellDetails(city.id, layer.indicator_id);
      }
    }
  }, [areaId, release, city.id, fetchCellDetails]);

  const found = findIndicator(release, indicatorId);
  const record = indicatorId
    ? findRecord(release, city.id, indicatorId, null, "city")
    : null;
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
                  Nessun layer pubblicato per{" "}
                  {found ? `${found.indicator.id} ${found.indicator.name}` : "questo indicatore"}
                  {record?.missing_reason ? ` — ${record.missing_reason}` : ""}.
                </p>
              ) : (
                <p className="notice notice--inline">
                  Griglia a {release.manifest.grid.size_m} m ·{" "}
                  {activeLayer.published_cells} celle con valore,{" "}
                  {activeLayer.gap_cells} senza. Clic su una cella per il suo profilo.
                </p>
              )}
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
