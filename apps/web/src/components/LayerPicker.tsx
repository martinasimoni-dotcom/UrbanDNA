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
  const publishedIds = new Set(
    release.manifest.layers
      .filter((layer) => layer.city_id === cityId)
      .map((layer) => layer.indicator_id),
  );

  return (
    <nav className="layer-picker" aria-label="Indicatore mostrato in mappa">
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
                          ? "Layer pubblicato in questa release"
                          : record?.missing_reason ?? "Nessun layer pubblicato"
                      }
                    >
                      {hasLayer ? "layer" : "assente"}
                    </span>
                  </button>
                </li>
              );
            })}
          </ul>
        </details>
      ))}
    </nav>
  );
}
