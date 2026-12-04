/**
 * Mappa urbana con il DNA Profile accanto (pannello inferiore su mobile).
 *
 * Una sola istanza MapLibre: cambiare indicatore aggiorna filtri ed espressioni
 * di colore sulla sorgente esistente, non ricrea la mappa e non riscarica la
 * geometria della griglia. Lo stato "nessun dato" resta distinto da un errore
 * di rete, e la cella selezionata sopravvive al cambio di indicatore.
 */

import { useEffect, useRef, useState } from "react";
import type maplibregl from "maplibre-gl";
import type { MapGeoJSONFeature } from "maplibre-gl";
import { findIndicator, findLayer, findRecord, useStore } from "../data/store";
import type { City, Release } from "../data/types";
import {
  addBoundary,
  boundaryCaption,
  boundaryState,
  raiseBoundary,
  removeBoundary,
} from "../map/boundaryLayer";
import { cityStyle } from "../map/basemap";
import { applyGridLayer, layerIds, removeGridLayer } from "../map/gridLayer";
import { attachLabels } from "../map/labels";
import {
  applyBlocksLayer,
  BLOCK_LAYER_IDS,
  blocksFor,
  type BlocksIndex,
  loadBlocksIndex,
  removeBlocksLayer,
} from "../map/blocksLayer";
import { formatShapeValue, layerSourceText, stateOf, yearOf } from "../map/mapInfo";
import { closeShapeCard, showShapeCard } from "../map/shapeCard";
import { MISSING_REASON_LABELS } from "../data/format";
import { cityViewport } from "../map/viewport";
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
  const dnaOpen = useStore((state) => state.dnaOpen);
  const setDnaOpen = useStore((state) => state.setDnaOpen);
  const [layersOpen, setLayersOpen] = useState(false);
  const fetchCellDetails = useStore((state) => state.fetchCellDetails);

  const center = city.center ?? city.label_point;
  const { map, ready, webgl } = useMapInstance(container, {
    center: [center.lon, center.lat],
    zoom: 10,
    navigation: "bottom-right",
    style: cityStyle(city.id),
  });

  const activeLayer = findLayer(release, city.id, indicatorId);
  const boundary = boundaryState(city);
  const [blocksIndex, setBlocksIndex] = useState<BlocksIndex | null>(null);
  const [zoom, setZoom] = useState(10);
  const blocks = activeLayer ? blocksFor(blocksIndex, city.id, activeLayer.value_property ?? activeLayer.indicator_id) : null;
  const showingBlocks = Boolean(blocks && zoom >= blocks.min_zoom);
  const blockProperty = activeLayer ? (activeLayer.value_property ?? activeLayer.indicator_id) : "";
  const override = blocks?.overrides?.[blockProperty];
  const nativeM = blocks?.native_resolution_m?.[blockProperty] ?? 10;
  // The layer as drawn: the blocks' own legend where their unit differs from the 250 m cells (population density).
  const drawnLayer =
    activeLayer && showingBlocks && override && activeLayer.legend
      ? { ...activeLayer, unit: override.unit, legend: { ...activeLayer.legend, basis: "quantiles_of_blocks", stops: override.stops } }
      : activeLayer;

  useEffect(() => {
    void loadBlocksIndex().then(setBlocksIndex);
  }, []);

  useEffect(() => {
    if (!map || !ready) return;
    const update = () => setZoom(map.getZoom());
    update();
    map.on("zoomend", update);
    return () => {
      map.off("zoomend", update);
    };
  }, [map, ready]);

  // Inquadratura: il bbox dell'AOI quando il perimetro è stato acquisito,
  // altrimenti il punto di etichetta proxy, senza finta precisione.
  useEffect(() => {
    if (!map || !ready) return;
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const viewport = cityViewport(city);
    if (viewport) {
      const [west, south, east, north] = viewport;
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

  // City boundary. Added once per city and removed when the city changes, so it
  // is not reloaded every time the indicator does.
  useEffect(() => {
    if (!map || !ready) return;
    addBoundary(map, city);
    return () => removeBoundary(map, city.id);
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

  // Blocks, where the city has them for this indicator: drawn from their minimum zoom, with the grid below it.
  // Same legend, same states; the grid stays the support of the DNA and of every statistic.
  useEffect(() => {
    if (!map || !ready || !activeLayer?.legend) return;
    const ids = layerIds(activeLayer);
    const gridLayers = [ids.fill, ids.missing, ids.notApplicable];
    if (!blocks) {
      removeBlocksLayer(map);
      for (const id of gridLayers) if (map.getLayer(id)) map.setLayerZoomRange(id, 0, 24);
      return;
    }
    const legendForBlocks = override ? { ...activeLayer.legend, stops: override.stops } : activeLayer.legend;
    applyBlocksLayer(map, blocks, activeLayer.value_property ?? activeLayer.indicator_id, legendForBlocks, ids.selected);
    for (const id of gridLayers) if (map.getLayer(id)) map.setLayerZoomRange(id, 0, blocks.min_zoom);
    return () => {
      if (map.getStyle()) removeBlocksLayer(map);
    };
  }, [map, ready, activeLayer, blocks, override]);

  // Declared after the grid effect on purpose: effects run in order, so the
  // boundary is raised above the cells each time the grid is redrawn.
  useEffect(() => {
    if (!map || !ready) return;
    raiseBoundary(map, city.id);
  }, [map, ready, city.id, activeLayer, areaId]);

  // Clic su una cella: aggiorna la selezione, anche quando la cella è una
  // lacuna, perché il motivo della lacuna è parte del risultato.
  useEffect(() => {
    if (!map || !ready || !activeLayer) return;
    const handler = (event: { features?: MapGeoJSONFeature[]; lngLat: maplibregl.LngLat }) => {
      const feature = event.features?.[0];
      const id = feature?.id;
      if (typeof id !== "string") return;
      setAreaId(id);
      const found = findIndicator(release, activeLayer.indicator_id);
      if (!found) return;
      const record = findRecord(release, city.id, activeLayer.indicator_id, null, "city");
      const property = activeLayer.value_property ?? activeLayer.indicator_id;
      const raw = feature?.properties?.[property];
      const notApplicable = String(feature?.properties?.na ?? "").split(",").includes(property);
      const details = useStore.getState().cellDetails[`${city.id}/${activeLayer.indicator_id}`];
      const reason = details?.gaps?.[id];
      const hasValue = typeof raw === "number";
      showShapeCard(map, event.lngLat, {
        title: `${found.indicator.name} · 250 m cell`,
        value: hasValue
          ? formatShapeValue(raw, activeLayer.unit ?? found.indicator.unit)
          : notApplicable
            ? "Not applicable (no land)"
            : `Data not available${reason ? ` — ${MISSING_REASON_LABELS[reason as keyof typeof MISSING_REASON_LABELS] ?? reason}` : ""}`,
        missing: !hasValue,
        rows: [
          ["Unit", activeLayer.unit ?? found.indicator.unit ?? "—"],
          ["Year", yearOf(activeLayer.period ?? record?.period)],
          ["Source", layerSourceText(release, found.indicator, record, activeLayer.attribution)],
          ["State", hasValue ? stateOf(found.indicator, record) : notApplicable ? "Not applicable" : "Missing"],
        ],
      });
    };
    const enter = () => {
      map.getCanvas().style.cursor = "pointer";
    };
    const leave = () => {
      map.getCanvas().style.cursor = "";
    };

    const blockHandler = (event: { features?: MapGeoJSONFeature[]; lngLat: maplibregl.LngLat }) => {
      const feature = event.features?.[0];
      const found = findIndicator(release, activeLayer.indicator_id);
      if (!feature || !found) return;
      const record = findRecord(release, city.id, activeLayer.indicator_id, null, "city");
      const property = activeLayer.value_property ?? activeLayer.indicator_id;
      const raw = feature.properties?.[property];
      const notApplicable = String(feature.properties?.na ?? "").split(",").includes(property);
      const hasValue = typeof raw === "number";
      showShapeCard(map, event.lngLat, {
        title: `${found.indicator.name} · block`,
        value: hasValue
          ? formatShapeValue(raw, override?.unit ?? activeLayer.unit ?? found.indicator.unit)
          : notApplicable
            ? "Not applicable"
            : "Data not available — too few readable pixels in the block",
        missing: !hasValue,
        rows: [
          ["Unit", override?.unit ?? activeLayer.unit ?? found.indicator.unit ?? "—"],
          ["Year", yearOf(activeLayer.period ?? record?.period)],
          ["Source", layerSourceText(release, found.indicator, record, activeLayer.attribution)],
          ["State", hasValue ? stateOf(found.indicator, record) : notApplicable ? "Not applicable" : "Missing"],
          ["Support", `Block from OSM streets; ${nativeM} m source pixels; DNA and statistics use the 250 m grid`],
        ],
      });
    };
    const blockTargets = Object.values(BLOCK_LAYER_IDS).filter((id) => map.getLayer(id));
    for (const id of blockTargets) {
      map.on("click", id, blockHandler);
      map.on("mouseenter", id, () => (map.getCanvas().style.cursor = "pointer"));
      map.on("mouseleave", id, () => (map.getCanvas().style.cursor = ""));
    }

    // I gestori vanno legati ai layer: un `click` sulla mappa non porta
    // `features`, e le celle senza valore devono restare cliccabili.
    const ids = layerIds(activeLayer);
    const targets = [ids.fill, ids.missing, ids.notApplicable].filter((id) => map.getLayer(id));
    for (const id of targets) {
      map.on("click", id, handler);
      map.on("mouseenter", id, enter);
      map.on("mouseleave", id, leave);
    }
    return () => {
      for (const id of blockTargets) map.off("click", id, blockHandler);
      for (const id of targets) {
        map.off("click", id, handler);
        map.off("mouseenter", id, enter);
        map.off("mouseleave", id, leave);
      }
    };
  }, [map, ready, activeLayer, setAreaId, release, city.id, blocks, override, nativeM]);

  // Names of water and neighbourhoods, from the basemap tiles, in the app's font.
  useEffect(() => {
    if (!map || !ready) return;
    const detach = attachLabels(map, "protomaps");
    return () => {
      detach();
      closeShapeCard();
    };
  }, [map, ready]);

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
    <section
      className={dnaOpen ? "city city--dna" : "city"}
      aria-label={`${city.name}, ${city.country}`}
    >
      <div className="city__stage">
        {!webgl ? (
          <p className="notice notice--warning notice--center" role="status">
            WebGL is not available, so the map cannot be drawn. The table view holds the
            same records.
          </p>
        ) : null}

        <div className={showTable ? "city__map city__map--hidden" : "city__map"}>
          <div ref={container} className="map-canvas" />

          <div className="city__topleft">
            <button type="button" className="chip" onClick={onBack}>
              ← World
            </button>
            <button
              type="button"
              className="chip chip--strong"
              aria-expanded={layersOpen}
              onClick={() => setLayersOpen((open) => !open)}
            >
              Change layer
              {found ? <span className="chip__value">{found.indicator.name}</span> : null}
            </button>
            {layersOpen ? (
              <div className="popover" role="dialog" aria-label="Choose a layer">
                <LayerPicker
                  release={release}
                  cityId={city.id}
                  activeIndicatorId={indicatorId}
                  areaId={areaId}
                />
              </div>
            ) : null}
          </div>

          <div className="city__topright">
            <label className="chip chip--check">
              <input
                type="checkbox"
                checked={showTable}
                disabled={!webgl}
                onChange={(event) => setTableMode(event.target.checked)}
              />
              Table view
            </label>
            <button
              type="button"
              className={dnaOpen ? "chip chip--strong chip--on" : "chip chip--strong"}
              aria-expanded={dnaOpen}
              onClick={() => setDnaOpen(!dnaOpen)}
            >
              {dnaOpen ? "Close DNA profile" : "Open DNA profile"}
            </button>
          </div>

          <div className="city__bottomleft">
            {boundary.drawn ? (
              <p className="boundary-key" title={boundaryCaption(boundary)}>
                <svg width="26" height="8" aria-hidden="true">
                  <line
                    x1="1"
                    y1="4"
                    x2="25"
                    y2="4"
                    stroke="currentColor"
                    strokeWidth="1.6"
                    strokeDasharray={boundary.evidence === "observed" ? undefined : "4 3"}
                  />
                </svg>
                Boundary · {boundary.evidence === "observed" ? "Observed" : "Proxy"}
              </p>
            ) : (
              <p className="notice notice--inline">{boundaryCaption(boundary)}</p>
            )}
            {!activeLayer ? (
              <p className="notice notice--inline">
                No layer published for{" "}
                {found ? `${found.indicator.id} ${found.indicator.name}` : "this indicator"}
                {record?.missing_reason ? ` — ${record.missing_reason}` : ""}.
              </p>
            ) : null}
            {found ? (
              <Legend
                category={found.category}
                indicator={found.indicator}
                record={record}
                layer={drawnLayer}
                support={showingBlocks ? "blocks" : "cells"}
                nativeResolutionM={showingBlocks ? nativeM : undefined}
              />
            ) : null}
          </div>
        </div>

        {showTable ? <TableView release={release} cityId={city.id} areaId={areaId} /> : null}
      </div>

      {dnaOpen ? (
        <aside className="city__dna" aria-label="DNA profile">
          <AreaInspector
            city={city}
            manifest={release.manifest}
            areaId={areaId}
            onResetArea={() => setAreaId("city")}
          />
          <DNAProfile release={release} cityId={city.id} areaId={areaId} />
        </aside>
      ) : null}
    </section>
  );
}
