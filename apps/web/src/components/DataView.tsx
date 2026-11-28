/**
 * Data: coverage, comparison and export, kept out of the main path.
 */

import { useState } from "react";
import type { Release } from "../data/types";
import { ComparePanel } from "./ComparePanel";
import { DataGapExplorer } from "./DataGapExplorer";
import { ExportPanel } from "./ExportPanel";
import { ProgressView } from "./ProgressView";

type Tab = "coverage" | "progress" | "compare" | "export";

export function DataView({ release }: { release: Release }) {
  const [tab, setTab] = useState<Tab>("coverage");
  const tabs: Array<[Tab, string]> = [
    ["coverage", "Coverage"],
    ["progress", "Progress"],
    ["compare", "Compare"],
    ["export", "Export"],
  ];
  return (
    <div className="dataview">
      <div className="tabs" role="tablist" aria-label="Data sections">
        {tabs.map(([id, label]) => (
          <button
            key={id}
            type="button"
            role="tab"
            id={`tab-${id}`}
            aria-selected={tab === id}
            aria-controls={`panel-${id}`}
            className={tab === id ? "tab tab--active" : "tab"}
            onClick={() => setTab(id)}
          >
            {label}
          </button>
        ))}
      </div>
      <div id={`panel-${tab}`} role="tabpanel" aria-labelledby={`tab-${tab}`}>
        {tab === "coverage" ? <DataGapExplorer release={release} /> : null}
        {tab === "progress" ? <ProgressView release={release} /> : null}
        {tab === "compare" ? <ComparePanel release={release} /> : null}
        {tab === "export" ? <ExportPanel release={release} /> : null}
      </div>
    </div>
  );
}
