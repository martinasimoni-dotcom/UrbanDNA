/**
 * Scelta dell'indicatore da mostrare in mappa.
 *
 * Cambiare indicatore aggiorna layer e legenda senza perdere la selezione
 * dell'area: è il comportamento richiesto dal percorso di navigazione. Gli
 * indicatori senza layer pubblicato restano selezionabili e mostrano il motivo
 * della lacuna, invece di essere nascosti.
 */

import { findRecord, useStore } from "../data/store";
import type { Release } from "../data/types";

interface Props {
  release: Release;
  cityId: string;
  activeIndicatorId: string | null;
  areaId: string;
}

export function LayerPicker({ release, cityId, activeIndicatorId, areaId }: Props) {
  const selectIndicator = useStore((state) => state.selectIndicator);
  const cityLayers = release.manifest.layers.filter((layer) => layer.city_id === cityId);
  const supportLayers = cityLayers.filter((layer) => layer.layer_kind === "support");
  const publishedIds = new Set(
    cityLayers.filter((layer) => layer.layer_kind !== "support").map((layer) => layer.indicator_id),
  );

  return (
    <nav className="layer-picker" aria-label="Indicator shown on the map">
      {release.catalogue.categories.map((category) => (
        <details key={category.key} className="layer-picker__group">
          <summary>
            <span
              className="legend__chip"
              style={{ backgroundColor: category.color }}
              aria-hidden="true"
            />
            {category.id} {category.name}
          </summary>
          <ul>
            {category.indicators.map((indicator) => {
              const record = findRecord(release, cityId, indicator.id, null, areaId);
              const hasLayer = publishedIds.has(indicator.id);
              const active = indicator.id === activeIndicatorId;
              return (
                <li key={indicator.id}>
                  <button
                    type="button"
                    className={active ? "layer-option layer-option--active" : "layer-option"}
                    aria-current={active ? "true" : undefined}
                    onClick={() => selectIndicator(indicator.id)}
                  >
                    <span className="layer-option__id">{indicator.id}</span>
                    <span className="layer-option__name">{indicator.name}</span>
                    <span
                      className={hasLayer ? "pill pill--ok" : "pill pill--awaiting"}
                      title={
                        hasLayer
                          ? "Layer published in this release"
                          : record?.missing_reason ?? "No layer published"
                      }
                    >
                      {hasLayer ? "layer" : "missing"}
                    </span>
                  </button>
                </li>
              );
            })}
          </ul>
        </details>
      ))}
      {supportLayers.length > 0 ? (
        <details className="layer-picker__group" open={supportLayers.some((l) => l.indicator_id === activeIndicatorId)}>
          <summary>
            <span className="legend__chip" style={{ backgroundColor: "#c9d2de" }} aria-hidden="true" />
            Support layers (not indicators)
          </summary>
          <ul>
            {supportLayers.map((layer) => (
              <li key={layer.id}>
                <button
                  type="button"
                  className={layer.indicator_id === activeIndicatorId ? "layer-option layer-option--active" : "layer-option"}
                  aria-current={layer.indicator_id === activeIndicatorId ? "true" : undefined}
                  onClick={() => selectIndicator(layer.indicator_id)}
                >
                  <span className="layer-option__id">{layer.indicator_id}</span>
                  <span className="layer-option__name">{layer.label}</span>
                  <span className="pill pill--ok" title={layer.note}>support</span>
                </button>
              </li>
            ))}
          </ul>
        </details>
      ) : null}
    </nav>
  );
}
