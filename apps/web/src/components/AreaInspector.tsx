/**
 * Selected area: cella della griglia o unità statistica nativa.
 *
 * Le due geografie non si confondono. Finché non esistono aree pubblicate,
 * l'unico supporto disponibile è il totale cittadino `city`, e questo
 * componente lo dice invece di mostrare un profilo di quartiere inesistente.
 *
 * Avviso di scala obbligatorio: il profilo di una selezione restituisce i dati
 * sociali delle unità intersecate, non valori misurati per cella o per edificio.
 */

import { MISSING_REASON_LABELS } from "../data/format";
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
      <h3 id="inspector-title">Selected area</h3>
      <dl className="kv">
        <div>
          <dt>Support</dt>
          <dd>
            {isCityTotal
              ? "City total (area_id: city)"
              : `Area ${areaId}`}
          </dd>
        </div>
      </dl>

      {cell || gapReason ? (
        <dl className="kv">
          <div>
            <dt>Cell</dt>
            <dd>
              <code>{areaId}</code>
            </dd>
          </div>
          {cell ? (
            <>
              <div>
                <dt>Cell coverage</dt>
                <dd>{Math.round(cell.c * 100)}% with a valid classification</dd>
              </div>
              <div>
                <dt>Numerator and denominator</dt>
                <dd>
                  {cell.n} / {cell.d}
                </dd>
              </div>
              {cell.p === 1 ? (
                <div>
                  <dt>Note</dt>
                  <dd>
                    Cell partly inside the perimeter: the denominator is the
                    inside part only.
                  </dd>
                </div>
              ) : null}
            </>
          ) : (
            <div>
              <dt>Status</dt>
              <dd>
                <span className="missing">Data not available ({gapReason ? MISSING_REASON_LABELS[gapReason] : "no reason recorded"})</span>
              </dd>
            </div>
          )}
        </dl>
      ) : null}

      <details className="inspector__more">
        <summary>Grid, perimeter and scale notice</summary>
        <dl className="kv">
        <div>
          <dt>Metric grid</dt>
          <dd>
            {manifest.grid.size_m} m · sensitivity {manifest.grid.sensitivity_size_m} m ·{" "}
            {manifest.grid.version}
          </dd>
        </div>
        <div>
          <dt>Analysis CRS</dt>
          <dd>
            <code>{city.analysis_crs}</code>
          </dd>
        </div>
        <div>
          <dt>Perimeter</dt>
          <dd>
            {city.perimeter.official_boundary ? (
              <>
                <code>{city.perimeter.official_boundary}</code>
                <br />
                version {city.perimeter.boundary_version}
              </>
            ) : (
              <span className="missing">
                Not acquired ({city.perimeter.missing_reason})
              </span>
            )}
          </dd>
        </div>
        {city.perimeter.analysis_area_km2 !== undefined ? (
          <div>
            <dt>Analysis perimeter area</dt>
            <dd>
              {city.perimeter.analysis_area_km2} km²
              {city.perimeter.admin_area_km2 !== undefined
                ? ` · administrative ${city.perimeter.admin_area_km2} km²`
                : ""}
            </dd>
          </div>
        ) : null}
        </dl>
        {city.perimeter.note ? <p className="muted">{city.perimeter.note}</p> : null}
      <p className="notice notice--inline">
        Scale notice: social data keep the statistical unit they come from.
        They are not passed down to cells or buildings as if measured at that
        scale; a disaggregation would stay a separate proxy layer.
      </p>
      </details>

      {!isCityTotal ? (
        <button type="button" className="button" onClick={onResetArea}>
          Back to the city total
        </button>
      ) : (
        <p className="muted">
          {(manifest.counts.layers ?? 0) > 0
            ? `No cell selected: the profile shows the city total. Click a ${manifest.grid.size_m} m grid cell for its profile.`
            : `No sub-city area is published in this release: the ${manifest.grid.size_m} m grid and the native statistical units first need the official perimeter and the population.`}
        </p>
      )}
    </section>
  );
}
