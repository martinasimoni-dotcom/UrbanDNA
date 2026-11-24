/**
 * Layer della griglia a 250 m per l'indicatore attivo.
 *
 * Tre regole visive derivate dalla specifica:
 *
 *  - il valore usa una scala sequenziale costruita dagli stop del manifest, non
 *    la palette categorica delle dimensioni, che identifica e non ordina;
 *  - una cella priva del valore non ha la proprietà corrispondente: viene
 *    disegnata in grigio con il bordo tratteggiato e non partecipa alla scala,
 *    perché un dato assente non è uno zero;
 *  - la selezione usa `feature-state`, non una ricolorazione della sorgente,
 *    così cambiare indicatore non perde la cella selezionata.
 */

import type {
  ExpressionSpecification,
  FilterSpecification,
  Map as MapLibreMap,
} from "maplibre-gl";
import type { LegendSpec, MapLayerDescriptor } from "../data/types";

export const MISSING_COLOR = "#5b6472";

export function sourceId(descriptor: MapLayerDescriptor): string {
  return `grid-${descriptor.city_id}-${descriptor.native_support ?? "cells"}`;
}

export function layerIds(descriptor: MapLayerDescriptor): {
  fill: string;
  missing: string;
  outline: string;
  selected: string;
} {
  const base = sourceId(descriptor);
  return {
    fill: `${base}-fill`,
    missing: `${base}-missing`,
    outline: `${base}-outline`,
    selected: `${base}-selected`,
  };
}

/** Interpolazione sugli stop del manifest. Richiede almeno due stop crescenti. */
export function colorExpression(
  valueProperty: string,
  legend: LegendSpec,
): ExpressionSpecification | string {
  const stops = legend.stops.filter(
    (stop, index, all) => index === 0 || stop.value > all[index - 1].value,
  );
  if (stops.length < 2) return stops[0]?.color ?? MISSING_COLOR;

  const interpolation: unknown[] = ["interpolate", ["linear"], ["get", valueProperty]];
  for (const stop of stops) {
    interpolation.push(stop.value, stop.color);
  }
  return interpolation as ExpressionSpecification;
}

export function hasValueFilter(valueProperty: string): FilterSpecification {
  return ["has", valueProperty] as FilterSpecification;
}

export function missingFilter(valueProperty: string): FilterSpecification {
  return ["!", ["has", valueProperty]] as FilterSpecification;
}

export interface ApplyOptions {
  descriptor: MapLayerDescriptor;
  /** URL già risolto dal manifest, non costruito dal frontend. */
  url: string;
  selectedAreaId: string;
}

/**
 * Aggiunge o aggiorna sorgente e layer sull'istanza esistente.
 *
 * Non ricrea la mappa e non ricarica la geometria quando cambia soltanto
 * l'indicatore: la sorgente è una sola per città, e cambiano i filtri e le
 * espressioni di colore.
 */
export function applyGridLayer(map: MapLibreMap, options: ApplyOptions): void {
  const { descriptor, url, selectedAreaId } = options;
  const valueProperty = descriptor.value_property ?? descriptor.indicator_id;
  const legend = descriptor.legend;
  if (!legend) return;

  const source = sourceId(descriptor);
  const ids = layerIds(descriptor);

  if (!map.getSource(source)) {
    map.addSource(source, {
      type: "geojson",
      data: url,
      // ID stabili fra tile e dettaglio: servono a feature-state e al join.
      promoteId: descriptor.feature_id_property ?? "id",
      attribution: (descriptor.attribution ?? []).join(" · "),
    });
  }

  if (!map.getLayer(ids.missing)) {
    // Celle senza valore: grigio tenue e bordo tratteggiato, mai un colore
    // della scala e mai uno zero.
    map.addLayer({
      id: ids.missing,
      type: "fill",
      source,
      filter: missingFilter(valueProperty),
      paint: {
        "fill-color": legend.missing_color ?? MISSING_COLOR,
        "fill-opacity": 0.22,
      },
    });
    map.addLayer({
      id: `${ids.missing}-dash`,
      type: "line",
      source,
      filter: missingFilter(valueProperty),
      paint: {
        "line-color": legend.missing_color ?? MISSING_COLOR,
        "line-width": 0.6,
        "line-dasharray": [2, 2],
        "line-opacity": 0.8,
      },
    });
  } else {
    map.setFilter(ids.missing, missingFilter(valueProperty));
    map.setFilter(`${ids.missing}-dash`, missingFilter(valueProperty));
    map.setPaintProperty(
      ids.missing,
      "fill-color",
      legend.missing_color ?? MISSING_COLOR,
    );
  }

  if (!map.getLayer(ids.fill)) {
    map.addLayer({
      id: ids.fill,
      type: "fill",
      source,
      filter: hasValueFilter(valueProperty),
      paint: {
        "fill-color": colorExpression(valueProperty, legend),
        "fill-opacity": 0.82,
      },
    });
  } else {
    map.setFilter(ids.fill, hasValueFilter(valueProperty));
    map.setPaintProperty(
      ids.fill,
      "fill-color",
      colorExpression(valueProperty, legend),
    );
  }

  if (!map.getLayer(ids.selected)) {
    map.addLayer({
      id: ids.selected,
      type: "line",
      source,
      paint: {
        "line-color": "#ffffff",
        "line-width": [
          "case",
          ["boolean", ["feature-state", "selected"], false],
          2.2,
          0,
        ],
      },
    });
  }

  // La cella selezionata arriva dallo stato condiviso, anche da una URL aperta
  // in una nuova scheda: va riapplicata dopo ogni cambio di sorgente.
  map.removeFeatureState({ source });
  if (selectedAreaId && selectedAreaId !== "city") {
    map.setFeatureState({ source, id: selectedAreaId }, { selected: true });
  }
}

export function removeGridLayer(map: MapLibreMap, descriptor: MapLayerDescriptor): void {
  const ids = layerIds(descriptor);
  for (const id of [ids.selected, ids.fill, `${ids.missing}-dash`, ids.missing]) {
    if (map.getLayer(id)) map.removeLayer(id);
  }
  const source = sourceId(descriptor);
  if (map.getSource(source)) map.removeSource(source);
}
