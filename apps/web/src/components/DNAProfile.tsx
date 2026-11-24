/**
 * DNA Profile: dieci bande, una per dimensione.
 *
 * Espandendo una banda compaiono i sette indicatori con valore grezzo, unità,
 * stato O/P/M, formula, fonte e periodo. Una dimensione senza dati non mostra
 * né uno zero né una barra piena: mostra una traccia tratteggiata e il conteggio
 * degli indicatori pubblicati.
 */

import { categoryStatus, cellRecord, findRecord, useStore } from "../data/store";
import type { Category, Release } from "../data/types";
import { IndicatorDetail } from "./IndicatorDetail";

interface Props {
  release: Release;
  cityId: string;
  areaId: string;
}

export function DNAProfile({ release, cityId, areaId }: Props) {
  const expandedCategory = useStore((state) => state.expandedCategory);
  const toggleCategory = useStore((state) => state.toggleCategory);
  const isCell = areaId !== "city";

  return (
    <section className="dna-profile" aria-labelledby="dna-profile-title">
      <h3 id="dna-profile-title">DNA Profile</h3>
      <p className="muted">
        Dieci dimensioni, sette indicatori ciascuna. Le bande non sono un voto:
        mostrano quanti indicatori hanno un valore pubblicato e, per ciascuno, la
        natura del dato.
      </p>
      {isCell ? (
        <p className="notice notice--inline">
          Profilo della cella <code>{areaId}</code> della griglia a{" "}
          {release.manifest.grid.size_m} m. Gli indicatori calcolati su altri
          supporti restano al totale cittadino e lo dichiarano.
        </p>
      ) : null}

      <ul className="bands">
        {release.catalogue.categories.map((category) => (
          <Band
            key={category.key}
            release={release}
            cityId={cityId}
            areaId={areaId}
            category={category}
            expanded={expandedCategory === category.key}
            onToggle={() => toggleCategory(category.key)}
          />
        ))}
      </ul>
    </section>
  );
}

function Band({
  release,
  cityId,
  areaId,
  category,
  expanded,
  onToggle,
}: {
  release: Release;
  cityId: string;
  areaId: string;
  category: Category;
  expanded: boolean;
  onToggle: () => void;
}) {
  const cellDetails = useStore((state) => state.cellDetails);

  /**
   * Record da mostrare per un indicatore.
   *
   * Con una cella selezionata si usa il record ricomposto dal dettaglio; se
   * quell'indicatore non è calcolato su griglia si ricade sul totale
   * cittadino, perché inventare un valore per cella sarebbe falso.
   */
  const recordFor = (indicatorId: string) => {
    if (areaId !== "city") {
      const fromCell = cellRecord(cellDetails[`${cityId}/${indicatorId}`], areaId);
      if (fromCell) return fromCell;
    }
    return findRecord(release, cityId, indicatorId, null, "city");
  };

  const status = categoryStatus(release, cityId, category, areaId, recordFor);
  const panelId = `band-panel-${category.key}`;
  const empty = status.withValue === 0;

  return (
    <li className="band">
      <button
        type="button"
        className="band__header"
        aria-expanded={expanded}
        aria-controls={panelId}
        onClick={onToggle}
      >
        <span className="band__color" style={{ backgroundColor: category.color }} aria-hidden="true" />
        <span className="band__name">
          <span className="band__id">{category.id}</span>
          {category.name}
        </span>
        <span className="band__count">
          {status.withValue}/{status.total} indicatori
        </span>
        <span
          className={empty ? "band__track band__track--empty" : "band__track"}
          role="img"
          aria-label={
            empty
              ? `Nessun indicatore pubblicato per ${category.name}: dato non disponibile`
              : `${status.withValue} indicatori pubblicati su ${status.total} per ${category.name}`
          }
        >
          {!empty ? (
            <span className="band__fill" style={{ width: `${status.share * 100}%` }} />
          ) : null}
        </span>
      </button>

      <div id={panelId} className="band__panel" hidden={!expanded}>
        <ul className="indicator-list">
          {category.indicators.map((indicator) => (
            <IndicatorDetail
              key={indicator.id}
              release={release}
              category={category}
              indicator={indicator}
              record={recordFor(indicator.id)}
              subseriesRecords={indicator.subseries.map((sub) => ({
                subseries: sub,
                record: findRecord(release, cityId, indicator.id, sub.id, "city"),
              }))}
            />
          ))}
        </ul>
      </div>
    </li>
  );
}
