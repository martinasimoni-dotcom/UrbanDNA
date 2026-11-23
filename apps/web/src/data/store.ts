/**
 * Stato dell'applicazione (gestore leggero) e sincronizzazione con la URL.
 *
 * La URL conserva vista, città, indicatore, selezione e release, così un link
 * ricostruisce esattamente ciò che si stava guardando (§7, MapLibre e
 * distribuzione). La selezione non si perde quando cambia l'indicatore attivo.
 */

import { create } from "zustand";
import { loadRelease, ReleaseLoadError } from "./release";
import type { Category, Indicator, IndicatorRecord, Release } from "./types";

export type View = "landing" | "world" | "city" | "gaps" | "compare";

export interface Selection {
  view: View;
  cityId: string | null;
  indicatorId: string | null;
  subseries: string | null;
  areaId: string;
  expandedCategory: string | null;
  releaseId: string | null;
  tableMode: boolean;
  compareCityIds: string[];
}

interface State extends Selection {
  release: Release | null;
  loading: boolean;
  error: string | null;
  sourceDrawerId: string | null;
  load: (releaseId?: string) => Promise<void>;
  setView: (view: View) => void;
  selectCity: (cityId: string | null) => void;
  selectIndicator: (indicatorId: string | null, subseries?: string | null) => void;
  toggleCategory: (categoryKey: string) => void;
  setAreaId: (areaId: string) => void;
  setTableMode: (enabled: boolean) => void;
  openSource: (sourceId: string | null) => void;
  toggleCompareCity: (cityId: string) => void;
}

const DEFAULTS: Selection = {
  view: "landing",
  cityId: null,
  indicatorId: null,
  subseries: null,
  areaId: "city",
  expandedCategory: null,
  releaseId: null,
  tableMode: false,
  compareCityIds: [],
};

const VIEWS: View[] = ["landing", "world", "city", "gaps", "compare"];

export function readUrlSelection(search: string): Partial<Selection> {
  const params = new URLSearchParams(search);
  const view = params.get("view");
  const compare = params.get("compare");
  const result: Partial<Selection> = {};
  if (view && (VIEWS as string[]).includes(view)) result.view = view as View;
  if (params.get("city")) result.cityId = params.get("city");
  if (params.get("indicator")) result.indicatorId = params.get("indicator");
  if (params.get("subseries")) result.subseries = params.get("subseries");
  if (params.get("area")) result.areaId = params.get("area") as string;
  if (params.get("category")) result.expandedCategory = params.get("category");
  if (params.get("release")) result.releaseId = params.get("release");
  if (params.get("table") === "1") result.tableMode = true;
  if (compare) result.compareCityIds = compare.split(",").filter(Boolean);
  return result;
}

export function writeUrlSelection(selection: Selection): string {
  const params = new URLSearchParams();
  params.set("view", selection.view);
  if (selection.cityId) params.set("city", selection.cityId);
  if (selection.indicatorId) params.set("indicator", selection.indicatorId);
  if (selection.subseries) params.set("subseries", selection.subseries);
  if (selection.areaId && selection.areaId !== "city") params.set("area", selection.areaId);
  if (selection.expandedCategory) params.set("category", selection.expandedCategory);
  if (selection.releaseId) params.set("release", selection.releaseId);
  if (selection.tableMode) params.set("table", "1");
  if (selection.compareCityIds.length) {
    params.set("compare", selection.compareCityIds.join(","));
  }
  return `?${params.toString()}`;
}

function syncUrl(selection: Selection): void {
  if (typeof window === "undefined") return;
  const next = writeUrlSelection(selection);
  if (next !== window.location.search) {
    window.history.replaceState(null, "", `${window.location.pathname}${next}`);
  }
}

let inFlight: AbortController | null = null;

export const useStore = create<State>((set, get) => ({
  ...DEFAULTS,
  ...(typeof window !== "undefined" ? readUrlSelection(window.location.search) : {}),
  release: null,
  loading: false,
  error: null,
  sourceDrawerId: null,

  load: async (releaseId) => {
    inFlight?.abort();
    const controller = new AbortController();
    inFlight = controller;
    set({ loading: true, error: null });
    try {
      const release = await loadRelease(
        releaseId ?? get().releaseId ?? undefined,
        controller.signal,
      );
      if (controller.signal.aborted) return;
      set({
        release,
        loading: false,
        releaseId: release.manifest.release_id,
        indicatorId: get().indicatorId ?? release.manifest.default_indicator_id,
      });
      syncUrl(get());
    } catch (error) {
      if ((error as Error).name === "AbortError") return;
      const detail =
        error instanceof ReleaseLoadError
          ? error.message
          : `Errore inatteso: ${(error as Error).message}`;
      set({ loading: false, error: detail, release: null });
    }
  },

  setView: (view) => {
    set({ view });
    syncUrl(get());
  },

  selectCity: (cityId) => {
    // Cambiare città non azzera l'indicatore attivo: la lettura continua sulla
    // stessa dimensione, come richiesto dal percorso di navigazione.
    set({ cityId, view: cityId ? "city" : "world", areaId: "city" });
    syncUrl(get());
  },

  selectIndicator: (indicatorId, subseries = null) => {
    set({ indicatorId, subseries });
    syncUrl(get());
  },

  toggleCategory: (categoryKey) => {
    set({
      expandedCategory: get().expandedCategory === categoryKey ? null : categoryKey,
    });
    syncUrl(get());
  },

  setAreaId: (areaId) => {
    set({ areaId });
    syncUrl(get());
  },

  setTableMode: (enabled) => {
    set({ tableMode: enabled });
    syncUrl(get());
  },

  openSource: (sourceId) => set({ sourceDrawerId: sourceId }),

  toggleCompareCity: (cityId) => {
    const current = get().compareCityIds;
    const next = current.includes(cityId)
      ? current.filter((id) => id !== cityId)
      : [...current, cityId];
    set({ compareCityIds: next });
    syncUrl(get());
  },
}));

// ---------------------------------------------------------------- selettori ---

export function findIndicator(
  release: Release | null,
  indicatorId: string | null,
): { category: Category; indicator: Indicator } | null {
  if (!release || !indicatorId) return null;
  for (const category of release.catalogue.categories) {
    const indicator = category.indicators.find((entry) => entry.id === indicatorId);
    if (indicator) return { category, indicator };
  }
  return null;
}

export function findCity(release: Release | null, cityId: string | null) {
  if (!release || !cityId) return null;
  return release.cities.find((city) => city.id === cityId) ?? null;
}

export function findSource(release: Release | null, sourceId: string | null) {
  if (!release || !sourceId) return null;
  return release.sources.sources.find((entry) => entry.source_id === sourceId) ?? null;
}

/** Record per una combinazione precisa. Assente significa assente, non zero. */
export function findRecord(
  release: Release | null,
  cityId: string | null,
  indicatorId: string,
  subseries: string | null = null,
  areaId = "city",
): IndicatorRecord | null {
  if (!release || !cityId) return null;
  return (
    release.records.find(
      (record) =>
        record.city_id === cityId &&
        record.indicator_id === indicatorId &&
        record.subseries === subseries &&
        record.area_id === areaId,
    ) ?? null
  );
}

export interface CategoryStatus {
  total: number;
  withValue: number;
  missing: number;
  /** Quota di indicatori con un valore pubblicato: 0 non si disegna come barra piena. */
  share: number;
}

export function categoryStatus(
  release: Release | null,
  cityId: string | null,
  category: Category,
  areaId = "city",
): CategoryStatus {
  const ids = new Set(category.indicators.map((entry) => entry.id));
  const rows = (release?.records ?? []).filter(
    (record) =>
      record.city_id === cityId &&
      record.area_id === areaId &&
      record.subseries === null &&
      ids.has(record.indicator_id),
  );
  const withValue = rows.filter((record) => record.value !== null).length;
  const total = rows.length || category.indicators.length;
  return {
    total,
    withValue,
    missing: total - withValue,
    share: total === 0 ? 0 : withValue / total,
  };
}

export function cityStatus(release: Release | null, cityId: string) {
  const rows = (release?.records ?? []).filter(
    (record) => record.city_id === cityId && record.subseries === null,
  );
  const withValue = rows.filter((record) => record.value !== null).length;
  return {
    indicators: rows.length,
    withValue,
    /** Nessun indicatore pubblicato: la città è "in attesa di dati", non completata. */
    label: withValue === 0 ? "In attesa di dati" : `${withValue}/${rows.length} indicatori`,
    awaiting: withValue === 0,
  };
}
