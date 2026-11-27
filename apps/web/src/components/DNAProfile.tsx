/**
 * DNA Profile: one row per dimension, one tick per indicator.
 *
 * A tick says how the indicator is known, and does not depend on colour alone: the three
 * states differ in shape and each carries a text alternative.
 *   filled      Observed
 *   hatched     Proxy
 *   broken line Missing (the reason is in the expanded row)
 * Expanding a row shows the indicator details, with the reason when a value is missing.
 * These rows are data, not decoration: the decorative drawing of the landing page is the
 * only thing labelled "Illustrative scheme".
 */

import { cellRecord, findRecord, useStore } from "../data/store";
import { IndicatorDetail } from "./IndicatorDetail";
import { STATE_TEXT, stateSentence, tickState, type TickState } from "../data/ticks";
import type { Category, Release } from "../data/types";

export { STATE_TEXT, stateSentence, tickState };
export type { TickState };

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
        Ten dimensions, seven indicators each. A row is not a score: each tick
        shows how one indicator is known.
      </p>
      <TickKey />
      {isCell ? (
        <p className="notice notice--inline">
          Profile of cell <code>{areaId}</code> of the {release.manifest.grid.size_m} m grid.
          Indicators computed on other supports stay at the city total and say so.
        </p>
      ) : (
        <p className="muted">City total.</p>
      )}

      <ul className="dna-rows">
        {release.catalogue.categories.map((category) => (
          <DnaRow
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

function DnaRow({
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

  const counts = { published: 0, planned: 0, not_available: 0 };
  for (const indicator of category.indicators) {
    const state = tickState(recordFor(indicator.id), indicator);
    if (state === "planned") counts.planned += 1;
    else if (state === "not_available" || state === "missing") counts.not_available += 1;
    else counts.published += 1;
  }
  const panelId = `band-panel-${category.key}`;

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
          {counts.published} published · {counts.planned} planned · {counts.not_available} not available
        </span>
      </button>

      <ul className="ticks" aria-label={`Indicators of ${category.name}`}>
        {category.indicators.map((indicator) => {
          const record = recordFor(indicator.id);
          const state = tickState(record, indicator);
          return (
            <li key={indicator.id} className="tick" title={`${indicator.id} ${indicator.name}: ${stateSentence(state, indicator)}`}>
              <TickGlyph state={state} color={category.color} uid={`${category.key}-${indicator.id}`} />
              <span className="sr-only">
                {indicator.id} {indicator.name}: {stateSentence(state, indicator)}
              </span>
            </li>
          );
        })}
      </ul>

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


/** One tick. Shape, not colour, tells the states apart. */
function TickGlyph({ state, color, uid }: { state: TickState; color: string; uid: string }) {
  const hatch = `hatch-${uid}`;
  return (
    <svg className="tick__glyph" width="14" height="26" viewBox="0 0 14 26" aria-hidden="true" focusable="false">
      {state === "observed" ? (
        <rect x="1" y="1" width="12" height="24" rx="2" fill={color} />
      ) : null}
      {state === "proxy" ? (
        <>
          <defs>
            <pattern id={hatch} width="4" height="4" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
              <line x1="0" y1="0" x2="0" y2="4" stroke={color} strokeWidth="1.6" />
            </pattern>
          </defs>
          <rect x="1" y="1" width="12" height="24" rx="2" fill={`url(#${hatch})`} stroke={color} strokeWidth="1" />
        </>
      ) : null}
      {state === "not_available" || state === "missing" ? (
        <line x1="7" y1="1" x2="7" y2="25" stroke="var(--missing, #7b8696)" strokeWidth="2" strokeDasharray="5 4" />
      ) : null}
      {state === "planned" ? (
        <>
          {/* A broken line with an open ring on top: different in shape from Not available, and it is
              never filled, because a plan is not a value. */}
          <circle cx="7" cy="5" r="3.2" fill="none" stroke="var(--planned, #c9d2de)" strokeWidth="1.6" />
          <line x1="7" y1="11" x2="7" y2="25" stroke="var(--planned, #c9d2de)" strokeWidth="2" strokeDasharray="4 3.5" />
        </>
      ) : null}
    </svg>
  );
}

/** Key to the three tick shapes, drawn with the same glyphs. */
function TickKey() {
  return (
    <ul className="tick-key" aria-label="Key to the ticks">
      {(["observed", "proxy", "planned", "not_available"] as TickState[]).map((state) => (
        <li key={state}>
          <TickGlyph state={state} color="#c9d2de" uid={`key-${state}`} />
          {STATE_TEXT[state]}
        </li>
      ))}
    </ul>
  );
}
