/**
 * Una sola istanza MapLibre per schermata.
 *
 * La mappa non viene ricreata quando cambiano città, indicatore o filtri: si
 * aggiornano source e layer sull'istanza esistente. Il protocollo PMTiles si
 * registra una volta per sessione, non a ogni montaggio del componente.
 */

import { useEffect, useRef, useState } from "react";
import maplibregl, { type Map as MapLibreMap } from "maplibre-gl";
import { Protocol } from "pmtiles";
import type { StyleSpecification } from "maplibre-gl";
import { resolveStyle, webglAvailable } from "./basemap";

let pmtilesRegistered = false;

function registerPmtilesOnce(): void {
  if (pmtilesRegistered) return;
  const protocol = new Protocol();
  maplibregl.addProtocol("pmtiles", protocol.tile);
  pmtilesRegistered = true;
}

export interface MapInstanceState {
  map: MapLibreMap | null;
  ready: boolean;
  webgl: boolean;
}

export function useMapInstance(
  container: React.RefObject<HTMLDivElement>,
  options: {
    center: [number, number];
    zoom: number;
    navigation?: "top-left" | "top-right" | "bottom-right";
    /** Style fixed at creation; the city map remounts per city, so it never changes. */
    style?: StyleSpecification | string;
  },
): MapInstanceState {
  const mapRef = useRef<MapLibreMap | null>(null);
  const [ready, setReady] = useState(false);
  const [webgl] = useState(() => webglAvailable());

  useEffect(() => {
    if (!webgl || !container.current || mapRef.current) return;
    registerPmtilesOnce();

    const map = new maplibregl.Map({
      container: container.current,
      style: options.style ?? resolveStyle(),
      center: options.center,
      zoom: options.zoom,
      attributionControl: false,
      // `prefers-reduced-motion` disattiva le animazioni della mappa.
      fadeDuration: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 300,
    });

    // In a bottom corner the control added last sits on top, so attribution is added
    // first to stay on the map edge with the zoom buttons above it.
    // Credits behind an "i": compact, and closed at start (MapLibre opens a compact control on load).
    map.addControl(
      new maplibregl.AttributionControl({ compact: true, customAttribution: [] }),
      "bottom-right",
    );
    map.once("load", () => {
      container.current?.querySelector(".maplibregl-ctrl-attrib")?.classList.remove("maplibregl-compact-show");
    });
    map.addControl(
      new maplibregl.NavigationControl({ visualizePitch: false }),
      options.navigation ?? "top-left",
    );
    map.once("load", () => setReady(true));
    mapRef.current = map;
    // Development only: lets the local screenshot scripts move and query the map. Not in the production build.
    if (import.meta.env.DEV) (window as unknown as { __map?: MapLibreMap }).__map = map;

    return () => {
      map.remove();
      mapRef.current = null;
      setReady(false);
    };
    // Centro e zoom iniziali non devono ricreare la mappa: si aggiornano con easeTo.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [container, webgl]);

  return { map: mapRef.current, ready, webgl };
}
