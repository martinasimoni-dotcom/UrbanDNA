/**
 * Stato dell'applicazione (gestore leggero) e sincronizzazione con la URL.
 *
 * La URL conserva vista, città, indicatore, selezione e release, così un link
 * ricostruisce esattamente ciò che si stava guardando (§7, MapLibre e
 * distribuzione). La selezione non si perde quando cambia l'indicatore attivo.
 */

import { create } from "zustand";
import { loadCellDetails, loadRelease, ReleaseLoadError } from "./release";
import type {
  CellDetails,
  Category,
  Indicator,
  IndicatorRecord,
  MapLayerDescriptor,
  Release,
} from "./types";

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
  /** The DNA profile panel is opened by the user, never by default. */
  dnaOpen: boolean;
  compareCityIds: string[];
}

interface State extends Selection {
  release: Release | null;
  loading: boolean;
  error: string | null;
  sourceDrawerId: string | null;
  /** Dettagli per cella, memorizzati per `cityId/indicatorId`. */
  cellDetails: Record<string, CellDetails>;
  cellDetailsLoading: string[];
  load: (releaseId?: string) => Promise<void>;
  fetchCellDetails: (cityId: string, indicatorId: string) => Promise<void>;
  setView: (view: View) => void;
  selectCity: (cityId: string | null) => void;
  selectIndicator: (indicatorId: string | null, subseries?: string | null) => void;
  toggleCategory: (categoryKey: string) => void;
  setAreaId: (areaId: string) => void;
  setTableMode: (enabled: boolean) => void;
  setDnaOpen: (open: boolean) => void;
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
  dnaOpen: false,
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
  if (params.get("dna") === "1") result.dnaOpen = true;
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
  if (selection.dnaOpen) params.set("dna", "1");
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
  cellDetails: {},
  cellDetailsLoading: [],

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
          : `Unexpected error: ${(error as Error).message}`;
      set({ loading: false, error: detail, release: null });
    }
  },

  fetchCellDetails: async (cityId, indicatorId) => {
    const key = `${cityId}/${indicatorId}`;
    const state = get();
    if (state.cellDetails[key] || state.cellDetailsLoading.includes(key)) return;
    const descriptor = findLayer(state.release, cityId, indicatorId);
    if (!descriptor?.details_url) return;

    set({ cellDetailsLoading: [...state.cellDetailsLoading, key] });
    try {
      const details = await loadCellDetails(descriptor.details_url);
      set((current) => ({
        cellDetails: { ...current.cellDetails, [key]: details },
        cellDetailsLoading: current.cellDetailsLoading.filter((item) => item !== key),
      }));
    } catch (error) {
      if ((error as Error).name === "AbortError") return;
      set((current) => ({
        cellDetailsLoading: current.cellDetailsLoading.filter((item) => item !== key),
        error: `Cell detail not loaded: ${(error as Error).message}`,
      }));
    }
  },

  setView: (view) => {
    set({ view });
    syncUrl(get());
  },

  selectCity: (cityId) => {
    // Cambiare città non azzera l'indicatore attivo: la lettura continua sulla
    // stessa dimensione, come richiesto dal percorso di navigazione.
    set({ cityId, view: cityId ? "city" : "world", areaId: "city", dnaOpen: false });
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

  setDnaOpen: (open) => {
    set({ dnaOpen: open });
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
  // A support layer (modelled population) is not in the catalogue of indicators; it is described by its layer.
  const layer = release.manifest?.layers?.find(
    (entry) => entry.layer_kind === "support" && entry.indicator_id === indicatorId,
  );
  if (layer) {
    return {
      category: { id: "S", key: "support", name: "Support layer, not an indicator", color: "#c9d2de", indicators: [] },
      indicator: {
        id: layer.indicator_id,
        name: layer.label ?? layer.indicator_id,
        formula: layer.note ?? "",
        unit: layer.unit ?? null,
        support: layer.native_support ?? null,
        evidence_default: "P",
        default_missing_reason: null,
        sources: [],
        limits: layer.note ?? "",
        subseries: [],
        compute_implemented: true,
      },
    };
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
export function findLayer(
  release: Release | null,
  cityId: string | null,
  indicatorId: string | null,
): MapLayerDescriptor | null {
  if (!release || !cityId || !indicatorId) return null;
  return (
    release.manifest.layers.find(
      (layer) => layer.city_id === cityId && layer.indicator_id === indicatorId,
    ) ?? null
  );
}

/**
 * Record sintetico per una cella, costruito dal dettaglio più i metadati del
 * file. Ha la forma del contratto dati, così l'interfaccia non distingue fra
 * una riga letta e una ricomposta, ma la provenienza resta esplicita.
 */
export function cellRecord(
  details: CellDetails | undefined,
  cellId: string,
): IndicatorRecord | null {
  if (!details) return null;
  const base = {
    city_id: details.city_id,
    area_id: cellId,
    indicator_id: details.indicator_id,
    subseries: null,
    unit: details.unit,
    source_ids: details.source_ids,
    native_support: details.native_support,
    native_resolution_m: details.native_resolution_m,
    aggregation_method: details.aggregation_method,
    method_version: details.method_version,
    release_id: details.release_id,
    sample_n: null,
    computed_at: null,
  };

  const entry = details.cells[cellId];
  if (entry) {
    return {
      ...base,
      period: details.period,
      source_period: details.source_period,
      value: entry.v,
      evidence_type: details.evidence_type,
      coverage_fraction: entry.c,
      numerator: entry.n,
      denominator: entry.d,
      missing_reason: null,
    };
  }

  const reason = details.gaps[cellId];
  if (!reason) return null;
  return {
    ...base,
    period: null,
    source_period: null,
    value: null,
    evidence_type: "missing",
    coverage_fraction: null,
    numerator: null,
    denominator: null,
    missing_reason: reason,
  };
}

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
  /**
   * Risolutore opzionale: con una cella selezionata i valori arrivano dal
   * dettaglio per cella, non dai record cittadini. Senza di esso il conteggio
   * resta quello del totale cittadino.
   */
  recordFor?: (indicatorId: string) => IndicatorRecord | null,
): CategoryStatus {
  const total = category.indicators.length;

  if (recordFor) {
    const withValue = category.indicators.filter(
      (indicator) => recordFor(indicator.id)?.value != null,
    ).length;
    return {
      total,
      withValue,
      missing: total - withValue,
      share: total === 0 ? 0 : withValue / total,
    };
  }

  const ids = new Set(category.indicators.map((entry) => entry.id));
  const rows = (release?.records ?? []).filter(
    (record) =>
      record.city_id === cityId &&
      record.area_id === areaId &&
      record.subseries === null &&
      ids.has(record.indicator_id),
  );
  const withValue = rows.filter((record) => record.value !== null).length;
  const effectiveTotal = rows.length || total;
  return {
    total: effectiveTotal,
    withValue,
    missing: effectiveTotal - withValue,
    share: effectiveTotal === 0 ? 0 : withValue / effectiveTotal,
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
    label: withValue === 0 ? "Awaiting data" : `${withValue}/${rows.length} indicators`,
    awaiting: withValue === 0,
  };
}
