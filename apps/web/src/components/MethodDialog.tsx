/**
 * Short method note. The full methodology lives in docs/methodology.md.
 */

import { useEffect, useRef } from "react";
import type { CellRule } from "../data/types";

interface Props {
  onClose: () => void;
  /** Published by the pipeline in the manifest, so this text is the rule that was applied. */
  cellRules?: CellRule[];
  gridSizeM?: number;
}

export function MethodDialog({ onClose, cellRules = [], gridSizeM = 250 }: Props) {
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const previous = document.activeElement as HTMLElement | null;
    ref.current?.focus();
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => {
      window.removeEventListener("keydown", onKey);
      previous?.focus();
    };
  }, [onClose]);

  return (
    <div className="dialog__backdrop" onClick={onClose}>
      <div
        ref={ref}
        className="dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="method-title"
        tabIndex={-1}
        onClick={(event) => event.stopPropagation()}
      >
        <h2 id="method-title">Method</h2>
        <p>
          The Moreless City reads the spatial structure of eleven cities through ten
          dimensions and seventy indicators. It is a tool for reading and comparing
          urban space, not a ranking.
        </p>
        <p>
          Every value declares its nature: <strong>observed</strong> (survey, register,
          census), <strong>proxy</strong> (satellite classification, model, estimate) or{" "}
          <strong>missing</strong>. Missing is never shown as zero. Each value carries its
          source, period, scale, formula and licence.
        </p>
        <p>
          The environmental base is computed on a 250 m metric grid. Social data keep
          their native statistical units and are never transferred to buildings as if
          they were measured there.
        </p>
        {cellRules.length > 0 ? (
          <section aria-labelledby="method-cells">
            <h3 id="method-cells">Cells and open water</h3>
            <p>
              Cells are squares of {gridSizeM} m. Three kinds are kept apart: cells with a value,
              cells with missing data, and cells that are not applicable.
            </p>
            <ul className="dialog__rules">
              {cellRules.map((rule) => (
                <li key={rule.id}>
                  <strong>{rule.title}.</strong> {rule.text}
                </li>
              ))}
            </ul>
          </section>
        ) : null}
        <p className="dialog__small">
          Full methodology: <code>docs/methodology.md</code> in the repository.
        </p>
        <button type="button" className="cta cta--small" onClick={onClose}>
          Close
        </button>
      </div>
    </div>
  );
}
