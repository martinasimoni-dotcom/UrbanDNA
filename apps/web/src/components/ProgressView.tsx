/**
 * Progress: where the project stands, from the manifest alone.
 *
 * Nothing on this page is written into the interface. The counts, the reasons, the states of the
 * sources and the dates all come from `manifest.progress`, which the pipeline builds from the release
 * and from two configuration files. The same block becomes docs/STATUS.md.
 *
 * Published, Planned and Not available are never added into one coverage figure: Planned promises
 * nothing and is not coverage.
 */

import { useState } from "react";
import type { Milestone, ProgressDimension, Release } from "../data/types";

const STAGES = ["identified", "downloaded", "validated", "publishable"] as const;
const STAGE_LABEL: Record<(typeof STAGES)[number], string> = {
  identified: "Identified",
  downloaded: "Downloaded",
  validated: "Validated",
  publishable: "Publishable",
};
const MILESTONE_STATE: Record<Milestone["state"], string> = {
  done: "Done",
  in_progress: "In progress",
  planned: "Planned",
  conditional: "Conditional",
};

function Bar({ dimension }: { dimension: ProgressDimension }) {
  const { total, published, planned, not_available } = dimension;
  return (
    <span
      className="pbar"
      role="img"
      aria-label={`${published} published, ${planned} planned, ${not_available} not available, of ${total}`}
    >
      <span className="pbar__seg pbar__seg--published" style={{ flexGrow: published }} />
      <span className="pbar__seg pbar__seg--planned" style={{ flexGrow: planned }} />
      <span className="pbar__seg pbar__seg--na" style={{ flexGrow: not_available }} />
    </span>
  );
}

export function ProgressView({ release }: { release: Release }) {
  const progress = release.manifest.progress;
  const [open, setOpen] = useState<string | null>(null);
  if (!progress) {
    return (
      <p className="notice">
        This release carries no progress block. Run <code>python -m moreless regenerate</code> to build one.
      </p>
    );
  }
  const { totals } = progress;
  const sources = progress.sources;
  const downloaded = sources.filter((s) => s.acquisition.downloaded).length;
  const tierLabel = (tier: number | null) =>
    tier ? `Tier ${tier} · ${progress.timeline.tiers[String(tier)] ?? ""}` : "";

  return (
    <section className="progress" aria-labelledby="progress-title">
      <h2 id="progress-title">Progress</h2>
      <p className="muted">
        <strong>{totals.published}</strong> of {totals.indicators} indicators published ·{" "}
        <strong>{totals.planned}</strong> planned · <strong>{totals.not_available}</strong> not available. Planned
        means a source is identified and the indicator is in the work plan: nothing is computed and no date is
        promised. It is not coverage.
      </p>

      <h3>Dimensions</h3>
      <ul className="pdims">
        {progress.dimensions.map((dimension) => (
          <li key={dimension.key} className="pdim">
            <button
              type="button"
              className="pdim__head"
              aria-expanded={open === dimension.key}
              onClick={() => setOpen(open === dimension.key ? null : dimension.key)}
            >
              <span className="band__color" style={{ backgroundColor: dimension.color }} aria-hidden="true" />
              <span className="pdim__name">
                <span className="band__id">{dimension.id}</span> {dimension.name}
              </span>
              <Bar dimension={dimension} />
              <span className="pdim__counts">
                {dimension.published} published · {dimension.planned} planned · {dimension.not_available} not
                available
              </span>
            </button>
            {open === dimension.key ? (
              <ul className="pdim__list">
                {dimension.indicators.map((item) => (
                  <li key={item.id}>
                    <span className={`pstate pstate--${item.state}`}>
                      {item.state === "published" ? "Published" : item.state === "planned" ? "Planned" : "Not available"}
                    </span>
                    <span className="pdim__item">
                      <span className="band__id">{item.id}</span> {item.name}
                      {item.state === "published" ? (
                        <span className="muted">
                          {" "}
                          — {item.published_cities} of {release.manifest.counts.cities} cities
                        </span>
                      ) : null}
                      {item.state === "planned" ? (
                        <span className="muted">
                          {" "}
                          — {item.scope}; {item.source}
                        </span>
                      ) : null}
                      {item.state === "not_available" ? <span className="muted"> — {item.reason}</span> : null}
                    </span>
                  </li>
                ))}
              </ul>
            ) : null}
          </li>
        ))}
      </ul>

      <h3>Sources</h3>
      <p className="muted">
        {sources.length} sources identified, {downloaded} downloaded. Each state is attested by a file in the
        pipeline, never by a URL.
      </p>
      <div className="table-scroll">
        <table className="data-table data-table--sources">
          <thead>
            <tr>
              <th scope="col">Source</th>
              <th scope="col">Licence</th>
              {STAGES.map((stage) => (
                <th scope="col" key={stage}>
                  {STAGE_LABEL[stage]}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {sources.map((source) => (
              <tr key={source.source_id}>
                <th scope="row">
                  {source.ref ? <span className="band__id">{source.ref} </span> : null}
                  {source.producer}
                </th>
                <td>{source.license ?? "not recorded"}</td>
                {STAGES.map((stage) => (
                  <td key={stage} className="cell-state">
                    {source.acquisition[stage] ? (
                      <span className="state state--yes" aria-label={`${STAGE_LABEL[stage]}: yes`}>
                        ✓ yes
                      </span>
                    ) : (
                      <span className="state state--unknown" aria-label={`${STAGE_LABEL[stage]}: no`}>
                        – no
                      </span>
                    )}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h3>Timeline</h3>
      <ol className="ptimeline">
        {progress.timeline.milestones.map((milestone) => (
          <li key={`${milestone.date}-${milestone.label}`} className={`ptl ptl--${milestone.state}`}>
            <time dateTime={milestone.date} className="ptl__date">
              {new Date(`${milestone.date}T12:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "short" })}
            </time>
            <span className="ptl__body">
              {milestone.label}
              <span className="muted">
                {" "}
                {tierLabel(milestone.tier) ? `· ${tierLabel(milestone.tier)} ` : ""}·{" "}
                {MILESTONE_STATE[milestone.state]}
              </span>
            </span>
          </li>
        ))}
      </ol>
      <p className="muted">Timeline from config/timeline.yml, updated {progress.timeline.updated}.</p>
    </section>
  );
}
