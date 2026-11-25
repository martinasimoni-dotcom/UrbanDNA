/**
 * Data Gap Explorer.
 *
 * Distingue quattro stati che altrove vengono confusi: fonte individuata,
 * risorsa risolta e scaricata, dato validato, dato pubblicabile. Una fonte
 * individuata non è un dato, e un dato validato non è pubblicabile se la licenza
 * non è accertata.
 *
 * Gli errori di accesso registrati nell'audit restano visibili: sono il
 * risultato della verifica, non un fallimento da nascondere.
 */

import { useMemo, useState } from "react";
import { MISSING_REASON_LABELS } from "../data/format";
import { useStore } from "../data/store";
import type { Release, Source } from "../data/types";

type Stage = "identified" | "resolved" | "downloaded" | "validated" | "publishable";

const STAGE_LABELS: Record<Stage, string> = {
  identified: "Source identified",
  resolved: "Resource resolved",
  downloaded: "Downloaded",
  validated: "Validated",
  publishable: "Publishable",
};

/**
 * Furthest stage a source has reached, according to what the release attests.
 * `downloaded` and `validated` need an attestation in the manifest: without one
 * they stay unattested, never inferred from the existence of a URL.
 */
function stageOf(source: Source, release: Release): { stage: Stage; attested: boolean } {
  const publishedSources = new Set(
    release.manifest.layers.flatMap((layer) => layer.attribution ?? []),
  );
  if (publishedSources.has(source.source_id)) {
    return { stage: "publishable", attested: true };
  }
  if (!source.resource_url || source.verification_status === "I") {
    return { stage: "identified", attested: true };
  }
  return { stage: "resolved", attested: true };
}

export function DataGapExplorer({ release }: { release: Release }) {
  const openSource = useStore((state) => state.openSource);
  const [scope, setScope] = useState<"all" | "global" | "local">("all");

  const rows = useMemo(() => {
    return release.sources.sources
      .filter((source) => (scope === "all" ? true : source.scope === scope))
      .map((source) => ({ source, ...stageOf(source, release) }));
  }, [release, scope]);

  const reasons = Object.entries(release.manifest.missing_by_reason).sort(
    (a, b) => b[1] - a[1],
  );

  return (
    <section className="gaps" aria-labelledby="gaps-title">
      <header className="gaps__header">
        <div>
          <h2 id="gaps-title">Data Gap Explorer</h2>
          <p className="muted">
            Checked on {release.sources.verification_date}. An indexed result
            or a successful open does not guarantee the service stays
            available: the audit is rerun before every release.
          </p>
        </div>
        <label className="toggle">
          Scope
          <select value={scope} onChange={(event) => setScope(event.target.value as typeof scope)}>
            <option value="all">All sources</option>
            <option value="global">Global</option>
            <option value="local">Local</option>
          </select>
        </label>
      </header>

      <div className="gaps__summary">
        <h3>Missing records by reason</h3>
        <ul className="chips">
          {reasons.map(([reason, count]) => (
            <li key={reason}>
              <span className="chips__count">{count}</span>
              {MISSING_REASON_LABELS[reason as keyof typeof MISSING_REASON_LABELS] ?? reason}
            </li>
          ))}
        </ul>
        <p className="muted">
          Of {release.manifest.counts.records} records in the data contract,{" "}
          {release.manifest.counts.records_with_value} have a published value.
        </p>
      </div>

      <div className="table-scroll">
        <table className="data-table">
          <caption>
            Acquisition chain by source. The columns do not add up: each
            stage assumes the previous one.
          </caption>
          <thead>
            <tr>
              <th scope="col">Source</th>
              <th scope="col">Scope</th>
              <th scope="col">Check</th>
              <th scope="col">Licence</th>
              {(Object.keys(STAGE_LABELS) as Stage[]).map((stage) => (
                <th scope="col" key={stage}>
                  {STAGE_LABELS[stage]}
                </th>
              ))}
              <th scope="col">Recorded error</th>
            </tr>
          </thead>
          <tbody>
            {rows.map(({ source, stage }) => {
              const order: Stage[] = [
                "identified",
                "resolved",
                "downloaded",
                "validated",
                "publishable",
              ];
              const reachedIndex = order.indexOf(stage);
              return (
                <tr key={source.source_id}>
                  <th scope="row">
                    <button type="button" className="link" onClick={() => openSource(source.source_id)}>
                      {source.ref ?? source.source_id}
                    </button>
                    <span className="muted"> {source.producer}</span>
                  </th>
                  <td>{source.scope}</td>
                  <td>
                    <span className="pill">{source.verification_status}</span>
                  </td>
                  <td>
                    <span className="pill">{source.license_status}</span>
                  </td>
                  {order.map((candidate, index) => (
                    <td key={candidate} className="cell-state">
                      {index <= reachedIndex ? (
                        <span className="state state--yes" aria-label="reached">
                          yes
                        </span>
                      ) : (
                        <span className="state state--unknown" aria-label="not attested">
                          not attested
                        </span>
                      )}
                    </td>
                  ))}
                  <td>{source.access_error ?? ""}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
}
