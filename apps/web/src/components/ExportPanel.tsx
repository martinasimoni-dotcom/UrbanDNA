/**
 * Esportazione.
 *
 * Il CSV esce con un'intestazione di metadati: release, metodo, data di
 * costruzione, città e attribuzioni. Un CSV senza questi campi non sarebbe
 * tracciabile, e la tracciabilità è il risultato richiesto al primo rilascio.
 *
 * L'esportazione immagine richiede legenda, periodo e fonte: senza un layer
 * pubblicato non esiste una mappa da esportare, e il pannello lo dice invece di
 * produrre uno screenshot vuoto.
 */

import { useStore } from "../data/store";
import type { IndicatorRecord, Release } from "../data/types";

const CSV_FIELDS: Array<keyof IndicatorRecord> = [
  "city_id",
  "area_id",
  "indicator_id",
  "subseries",
  "period",
  "value",
  "unit",
  "evidence_type",
  "source_ids",
  "source_period",
  "native_support",
  "native_resolution_m",
  "aggregation_method",
  "coverage_fraction",
  "sample_n",
  "numerator",
  "denominator",
  "missing_reason",
  "method_version",
  "computed_at",
  "release_id",
];

function escapeCsv(value: unknown): string {
  if (value === null || value === undefined) return "";
  const text = Array.isArray(value) ? value.join(" ") : String(value);
  return /[",\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
}

export function buildCsv(release: Release, records: IndicatorRecord[]): string {
  const header = [
    `# The Moreless City — export ${new Date().toISOString()}`,
    `# release_id: ${release.manifest.release_id}`,
    `# method_version: ${release.manifest.method_version}`,
    `# built_at: ${release.manifest.built_at}`,
    `# grid: ${release.manifest.grid.size_m} m (${release.manifest.grid.version})`,
    `# records esportati: ${records.length}`,
    `# attribuzioni: ${release.manifest.attribution.join(" | ")}`,
    "# null significa dato mancante, non zero. Il motivo è in missing_reason.",
  ].join("\n");

  const rows = records.map((record) =>
    CSV_FIELDS.map((field) => escapeCsv(record[field])).join(","),
  );
  return `${header}\n${CSV_FIELDS.join(",")}\n${rows.join("\n")}\n`;
}

function download(filename: string, content: string, type: string): void {
  const blob = new Blob([content], { type });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  anchor.click();
  URL.revokeObjectURL(url);
}

export function ExportPanel({ release }: { release: Release }) {
  const cityId = useStore((state) => state.cityId);
  const indicatorId = useStore((state) => state.indicatorId);
  const hasLayer = release.manifest.layers.some(
    (layer) => layer.city_id === cityId && layer.indicator_id === indicatorId,
  );

  const scoped = release.records.filter((record) => !cityId || record.city_id === cityId);

  return (
    <section className="export" aria-labelledby="export-title">
      <h3 id="export-title">Esportazione</h3>
      <div className="export__actions">
        <button
          type="button"
          className="button"
          onClick={() =>
            download(
              `moreless-${release.manifest.release_id}-${cityId ?? "tutte"}.csv`,
              buildCsv(release, scoped),
              "text/csv;charset=utf-8",
            )
          }
        >
          CSV con metadati ({scoped.length} record)
        </button>
        <button
          type="button"
          className="button"
          onClick={() =>
            download(
              `moreless-${release.manifest.release_id}-manifest.json`,
              JSON.stringify(release.manifest, null, 2),
              "application/json",
            )
          }
        >
          Manifest della release
        </button>
        <button type="button" className="button" disabled={!hasLayer} aria-disabled={!hasLayer}>
          Immagine con legenda
        </button>
      </div>
      {!hasLayer ? (
        <p className="muted">
          Esportazione immagine non disponibile: nessun layer pubblicato per
          questa combinazione. Un'immagine senza legenda, periodo e fonte non è
          un'esportazione valida.
        </p>
      ) : null}
    </section>
  );
}
