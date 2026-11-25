/**
 * Pannello della fonte.
 *
 * Mostra ciò che il registro ha accertato e ciò che non ha accertato, senza
 * fonderli: `verification_status` descrive l'accesso, `license_status` la
 * licenza. Un link alla risorsa appare solo se la risorsa è stata risolta; i
 * portali restano link alla pagina di atterraggio, non URL di file supposti.
 */

import { useEffect, useRef } from "react";
import { VERIFICATION_LABELS } from "../data/format";
import { useStore } from "../data/store";
import type { Source } from "../data/types";

export function SourceDrawer({ source, onClose }: { source: Source; onClose: () => void }) {
  const legend = useStore((state) => state.release?.sources.status_legend ?? null);
  const closeRef = useRef<HTMLButtonElement>(null);

  // Il focus entra nel pannello e Esc lo chiude: navigazione da tastiera.
  useEffect(() => {
    closeRef.current?.focus();
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <aside
      className="drawer"
      role="dialog"
      aria-modal="true"
      aria-labelledby="drawer-title"
    >
      <header className="drawer__header">
        <h3 id="drawer-title">
          {source.ref ? `${source.ref} · ` : ""}
          {source.producer}
        </h3>
        <button ref={closeRef} type="button" className="button button--ghost" onClick={onClose}>
          Close
        </button>
      </header>

      <dl className="kv">
        <div>
          <dt>Identifier</dt>
          <dd>
            <code>{source.source_id}</code>
          </dd>
        </div>
        <div>
          <dt>Verification status</dt>
          <dd>
            <span className="pill">{source.verification_status}</span>{" "}
            {legend?.[source.verification_status] ??
              VERIFICATION_LABELS[source.verification_status]}
            {source.access_error ? ` · error: ${source.access_error}` : ""}
            {source.verification_scope ? ` · scope: ${source.verification_scope}` : ""}
          </dd>
        </div>
        <div>
          <dt>Licence</dt>
          <dd>
            {source.license}{" "}
            <span className="pill">{source.license_status}</span>
            {source.license_status === "N" ? (
              <span className="missing">
                {" "}
                — to be checked before republishing the data
              </span>
            ) : null}
          </dd>
        </div>
        <div>
          <dt>Authentication</dt>
          <dd>
            {source.auth_required === null
              ? "not established"
              : source.auth_required
                ? "required"
                : "not required"}
            {source.auth_note ? ` · ${source.auth_note}` : ""}
          </dd>
        </div>
        {source.native_support ? (
          <div>
            <dt>Native support</dt>
            <dd>{source.native_support}</dd>
          </div>
        ) : null}
        {source.format ? (
          <div>
            <dt>Format</dt>
            <dd>{source.format}</dd>
          </div>
        ) : null}
        <div>
          <dt>Adapter</dt>
          <dd>{source.adapter_available ? "available" : "not written yet"}</dd>
        </div>
      </dl>

      <h4>Links</h4>
      <ul className="link-list">
        <li>
          <a href={source.landing_url} target="_blank" rel="noreferrer noopener">
            Official page
          </a>
        </li>
        {source.resource_url ? (
          <li>
            {source.resource_url.startsWith("s3://") ? (
              <code>{source.resource_url}</code>
            ) : (
              <a href={source.resource_url} target="_blank" rel="noreferrer noopener">
                Resolved data resource
              </a>
            )}
          </li>
        ) : (
          <li className="missing">
            No resource resolved: the catalogue entry stays in the register and is
            not turned into a guessed URL.
          </li>
        )}
        {(source.documentation_urls ?? []).map((url) => (
          <li key={url}>
            <a href={url} target="_blank" rel="noreferrer noopener">
              Documentation
            </a>
          </li>
        ))}
        {source.geometry_url ? (
          <li>
            <a href={source.geometry_url} target="_blank" rel="noreferrer noopener">
              Official geometries
            </a>
          </li>
        ) : null}
      </ul>

      {source.notes ? (
        <>
          <h4>Recorded limits</h4>
          <p className="indicator__limits">{source.notes}</p>
        </>
      ) : null}

      {source.related?.length ? (
        <>
          <h4>Related references</h4>
          <ul className="link-list">
            {source.related.map((entry) => (
              <li key={entry.url}>
                <a href={entry.url} target="_blank" rel="noreferrer noopener">
                  {entry.url}
                </a>
                <span className="pill">{entry.verification_status}</span>
                <span className="muted"> {entry.note}</span>
              </li>
            ))}
          </ul>
        </>
      ) : null}
    </aside>
  );
}
