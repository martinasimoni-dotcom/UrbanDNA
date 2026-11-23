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
  identified: "Fonte individuata",
  resolved: "Risorsa risolta",
  downloaded: "Scaricata",
  validated: "Validata",
  publishable: "Pubblicabile",
};

/**
 * Stato più avanzato raggiunto da una fonte, secondo ciò che la release attesta.
 * `downloaded` e `validated` richiedono un'attestazione nel manifest: in assenza
 * restano non attestati, mai dedotti dall'esistenza di un URL.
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
            Verifica del {release.sources.verification_date}. Un risultato
            indicizzato o un'apertura riuscita non garantiscono la disponibilità
            futura del servizio: l'audit va rieseguito prima di ogni release.
          </p>
        </div>
        <label className="toggle">
          Ambito
          <select value={scope} onChange={(event) => setScope(event.target.value as typeof scope)}>
            <option value="all">Tutte le fonti</option>
            <option value="global">Globali</option>
            <option value="local">Locali</option>
          </select>
        </label>
      </header>

      <div className="gaps__summary">
        <h3>Record mancanti per motivo</h3>
        <ul className="chips">
          {reasons.map(([reason, count]) => (
            <li key={reason}>
              <span className="chips__count">{count}</span>
              {MISSING_REASON_LABELS[reason as keyof typeof MISSING_REASON_LABELS] ?? reason}
            </li>
          ))}
        </ul>
        <p className="muted">
          Su {release.manifest.counts.records} record del contratto dati,{" "}
          {release.manifest.counts.records_with_value} hanno un valore pubblicato.
        </p>
      </div>

      <div className="table-scroll">
        <table className="data-table">
          <caption>
            Catena di acquisizione per fonte. Le colonne non si sommano: ogni
            stato presuppone il precedente.
          </caption>
          <thead>
            <tr>
              <th scope="col">Fonte</th>
              <th scope="col">Ambito</th>
              <th scope="col">Verifica</th>
              <th scope="col">Licenza</th>
              {(Object.keys(STAGE_LABELS) as Stage[]).map((stage) => (
                <th scope="col" key={stage}>
                  {STAGE_LABELS[stage]}
                </th>
              ))}
              <th scope="col">Errore registrato</th>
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
                        <span className="state state--yes" aria-label="raggiunto">
                          sì
                        </span>
                      ) : (
                        <span className="state state--unknown" aria-label="non attestato">
                          non attestato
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
