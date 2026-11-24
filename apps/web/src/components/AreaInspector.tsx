/**
 * Area selezionata: cella della griglia o unità statistica nativa.
 *
 * Le due geografie non si confondono. Finché non esistono aree pubblicate,
 * l'unico supporto disponibile è il totale cittadino `city`, e questo
 * componente lo dice invece di mostrare un profilo di quartiere inesistente.
 *
 * Avviso di scala obbligatorio: il profilo di una selezione restituisce i dati
 * sociali delle unità intersecate, non valori misurati per cella o per edificio.
 */

import { useStore } from "../data/store";
import type { City, Manifest } from "../data/types";

interface Props {
  city: City;
  manifest: Manifest;
  areaId: string;
  onResetArea: () => void;
}

export function AreaInspector({ city, manifest, areaId, onResetArea }: Props) {
  const isCityTotal = areaId === "city";
  const indicatorId = useStore((state) => state.indicatorId);
  const cellDetails = useStore((state) => state.cellDetails);
  const details = indicatorId ? cellDetails[`${city.id}/${indicatorId}`] : undefined;
  const cell = !isCityTotal && details ? details.cells[areaId] : undefined;
  const gapReason = !isCityTotal && details ? details.gaps[areaId] : undefined;

  return (
    <section className="inspector" aria-labelledby="inspector-title">
      <h3 id="inspector-title">Area selezionata</h3>
      <dl className="kv">
        <div>
          <dt>Supporto</dt>
          <dd>
            {isCityTotal
              ? "Totale cittadino (area_id: city)"
              : `Area ${areaId}`}
          </dd>
        </div>
        <div>
          <dt>Griglia metrica</dt>
          <dd>
            {manifest.grid.size_m} m · sensibilità {manifest.grid.sensitivity_size_m} m ·{" "}
            {manifest.grid.version}
          </dd>
        </div>
        <div>
          <dt>CRS di analisi</dt>
          <dd>
            <code>{city.analysis_crs}</code>
          </dd>
        </div>
        <div>
          <dt>Perimetro</dt>
          <dd>
            {city.perimeter.official_boundary ? (
              <>
                <code>{city.perimeter.official_boundary}</code>
                <br />
                versione {city.perimeter.boundary_version}
              </>
            ) : (
              <span className="missing">
                Non acquisito ({city.perimeter.missing_reason})
              </span>
            )}
          </dd>
        </div>
        {city.perimeter.analysis_area_km2 !== undefined ? (
          <div>
            <dt>Area del perimetro di analisi</dt>
            <dd>
              {city.perimeter.analysis_area_km2} km²
              {city.perimeter.admin_area_km2 !== undefined
                ? ` · amministrativa ${city.perimeter.admin_area_km2} km²`
                : ""}
            </dd>
          </div>
        ) : null}
      </dl>

      {cell || gapReason ? (
        <dl className="kv">
          <div>
            <dt>Cella</dt>
            <dd>
              <code>{areaId}</code>
            </dd>
          </div>
          {cell ? (
            <>
              <div>
                <dt>Copertura della cella</dt>
                <dd>{Math.round(cell.c * 100)}% con classificazione valida</dd>
              </div>
              <div>
                <dt>Numeratore e denominatore</dt>
                <dd>
                  {cell.n} / {cell.d}
                </dd>
              </div>
              {cell.p === 1 ? (
                <div>
                  <dt>Nota</dt>
                  <dd>
                    Cella parzialmente interna al perimetro: il denominatore è la
                    sola parte interna.
                  </dd>
                </div>
              ) : null}
            </>
          ) : (
            <div>
              <dt>Stato</dt>
              <dd>
                <span className="missing">Dato non disponibile ({gapReason})</span>
              </dd>
            </div>
          )}
        </dl>
      ) : null}

      {city.perimeter.note ? <p className="muted">{city.perimeter.note}</p> : null}

      <p className="notice notice--inline">
        Avviso di scala: i dati sociali conservano l'unità statistica di origine.
        Non vengono trasferiti a celle o edifici come se fossero misurati a quella
        scala; una disaggregazione resterebbe un layer proxy separato.
      </p>

      {!isCityTotal ? (
        <button type="button" className="button" onClick={onResetArea}>
          Torna al totale cittadino
        </button>
      ) : (
        <p className="muted">
          {(manifest.counts.layers ?? 0) > 0
            ? `Nessuna cella selezionata: il profilo mostra il totale cittadino. Clic su una cella della griglia a ${manifest.grid.size_m} m per il suo profilo.`
            : `Nessuna area sub-cittadina è pubblicata in questa release: la griglia a ${manifest.grid.size_m} m e le unità statistiche native richiedono prima il perimetro ufficiale e la popolazione.`}
        </p>
      )}
    </section>
  );
}
