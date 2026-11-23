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

import type { City, Manifest } from "../data/types";

interface Props {
  city: City;
  manifest: Manifest;
  areaId: string;
  onResetArea: () => void;
}

export function AreaInspector({ city, manifest, areaId, onResetArea }: Props) {
  const isCityTotal = areaId === "city";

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
            {city.perimeter.official_boundary ?? (
              <span className="missing">
                Non acquisito ({city.perimeter.missing_reason})
              </span>
            )}
          </dd>
        </div>
      </dl>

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
          Nessuna area sub-cittadina è pubblicata in questa release: la griglia a{" "}
          {manifest.grid.size_m} m e le unità statistiche native richiedono prima
          il perimetro ufficiale e la popolazione.
        </p>
      )}
    </section>
  );
}
