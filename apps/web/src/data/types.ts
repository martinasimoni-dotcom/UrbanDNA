/**
 * Tipi degli artefatti di release, prodotti da `python -m moreless export`.
 * Il frontend non possiede una copia del catalogo indicatori o del registro
 * fonti: li legge da questi file, così non possono divergere dai config.
 */

export type EvidenceType = "observed" | "proxy" | "missing";

/** Codice della natura attesa del valore, come nel catalogo: O, P, M o O/P. */
export type EvidenceCode = "O" | "P" | "M" | "O/P";

export type MissingReason =
  | "not_sourced"
  | "access_blocked"
  | "license_pending"
  | "insufficient_coverage"
  | "not_applicable"
  | "suppressed"
  | "incompatible_period"
  | "incompatible_geography"
  | "download_failed";

/** Stato di verifica della fonte: distinto dalla natura del valore. */
export type VerificationStatus = "V" | "R" | "L" | "I" | "N";

export interface LabelPoint {
  lon: number;
  lat: number;
  evidence_type: EvidenceType;
  provenance: string;
  note?: string | null;
}

export interface CityPerimeter {
  kind: string | null;
  official_boundary: string | null;
  boundary_version: string | null;
  missing_reason: MissingReason | null;
  includes_islands?: string | null;
  note: string | null;
  candidate_source_ids: string[];
  /** Presenti solo quando il perimetro è stato acquisito e versionato. */
  evidence_type?: EvidenceType;
  analysis_area_km2?: number;
  admin_area_km2?: number;
  official_areas_ha?: Record<string, number | null>;
  analysis_perimeter_rule?: string;
  a_land_note?: string;
  mass_balance_delta_ha?: number | null;
  acquired_at?: string;
  /** Published display copy of the boundary, resolved by the release, never built here. */
  boundary_url?: string;
  boundary_license?: string;
  /** The producers' own credit lines, to be shown with the map. */
  boundary_attribution?: string[];
  boundary_display_simplification_m?: number;
}

export interface CityCenter {
  lon: number;
  lat: number;
  /** Provenienza del centro: derivato dalla geometria, non inserito a mano. */
  provenance?: string;
}

export interface City {
  id: string;
  name: string;
  country: string;
  country_code: string | null;
  timezone: string;
  analysis_crs: string;
  territorial_code: {
    scheme: string;
    value: string;
    verification_status: VerificationStatus;
  } | null;
  perimeter: CityPerimeter;
  center: CityCenter | null;
  label_point: LabelPoint;
  local_source_ids: string[];
  bbox_wgs84?: [number, number, number, number];
  /** Box of the cells with a value. The map frames the city on this, not on the perimeter. */
  focus_bbox_wgs84?: [number, number, number, number];
}

export interface Subseries {
  id: string;
  evidence_default?: EvidenceCode;
  default_missing_reason?: MissingReason;
}

export interface PlanStatus {
  /** `planned`: in the work plan, nothing computed, no date promised. `not_available`: not computable, with a reason. */
  status: "planned" | "not_available";
  scope?: string | null;
  source?: string | null;
  reason?: string | null;
}

export interface Indicator {
  plan_status?: PlanStatus;
  id: string;
  name: string;
  formula: string;
  unit: string | null;
  support: string | null;
  evidence_default: EvidenceCode;
  default_missing_reason: MissingReason | null;
  sources: string[];
  limits: string;
  subseries: Subseries[];
  /** Funzione di calcolo importabile nell'ambiente che ha prodotto la release. */
  compute_implemented: boolean;
  /** Dichiarata nel registro, anche se lo stack geospaziale non era presente. */
  compute_declared?: boolean;
}

export interface Category {
  id: string;
  key: string;
  name: string;
  color: string;
  indicators: Indicator[];
}

export interface IndicatorCatalogue {
  method_version: string;
  categories: Category[];
  palette_note: string;
}

export interface AcquisitionState {
  identified: boolean;
  downloaded: boolean;
  validated: boolean;
  publishable: boolean;
}

export interface Source {
  /** The four states of the dossier, each attested by a file in the pipeline, never by a URL. */
  acquisition?: AcquisitionState;
  source_id: string;
  ref?: string;
  scope: "global" | "local" | "standard";
  city_ids?: string[];
  producer: string;
  landing_url: string;
  documentation_urls?: string[];
  resource_url: string | null;
  resource_kind?: string;
  geometry_url?: string;
  report_url?: string;
  local_landing_url?: string;
  verification_status: VerificationStatus;
  landing_verification_status?: VerificationStatus;
  verification_scope?: string;
  access_error?: string;
  auth_required: boolean | null;
  auth_note?: string;
  license: string;
  license_status: VerificationStatus;
  license_note?: string;
  license_catalog_url?: string;
  attribution_text?: string;
  format?: string;
  crs?: string;
  native_support?: string;
  native_resolution_m?: number;
  native_resolution_deg?: number;
  reference_year?: number;
  phenomenon_year?: number;
  release?: string;
  products?: string[];
  declared_formats?: string[];
  documented_datasets?: string[];
  feeds_indicators?: string[];
  candidate_attributes?: string[];
  periodicity?: string;
  update_frequency?: string;
  data_date?: string;
  updated_at?: string;
  landing_modified?: string;
  period_from?: string;
  reference_table_year?: number;
  redistribution?: string;
  related?: Array<{ url: string; verification_status: VerificationStatus; note: string }>;
  notes: string | null;
  adapter_available: boolean;
}

export interface SourceRegistry {
  verification_date: string;
  status_legend: Record<VerificationStatus, string>;
  sources: Source[];
}

/** Una riga del contratto dati (§7). */
export interface IndicatorRecord {
  city_id: string;
  area_id: string;
  indicator_id: string;
  subseries: string | null;
  period: string | null;
  value: number | string | null;
  unit: string | null;
  evidence_type: EvidenceType;
  source_ids: string[];
  source_period: string | null;
  native_support: string | null;
  native_resolution_m: number | null;
  aggregation_method: string | null;
  coverage_fraction: number | null;
  sample_n: number | null;
  numerator: number | null;
  denominator: number | null;
  missing_reason: MissingReason | null;
  method_version: string;
  computed_at: string | null;
  release_id: string;
  known_fraction?: number | null;
  scenario?: "strict" | "permissive" | null;
}

export interface LegendSpec {
  kind: "sequential" | "diverging" | "categorical";
  /** Come sono stati scelti i break: fissi o quantili di questa release. */
  basis?: string;
  stops: Array<{ value: number; color: string; label?: string }>;
  center?: number;
  missing_color?: string;
  missing_label?: string;
  not_applicable_color?: string;
  not_applicable_label?: string;
}

export interface MapLayerDescriptor {
  id: string;
  indicator_id: string;
  city_id: string;
  kind: "pmtiles-vector" | "xyz-raster" | "geojson";
  /** `support`: a layer that is not an indicator, such as modelled population. Never counted as coverage. */
  layer_kind?: "support";
  label?: string;
  note?: string;
  url: string;
  /** File di dettaglio per cella, con i metadati una volta sola. */
  details_url?: string;
  /** Proprietà della feature che porta il valore dell'indicatore. */
  value_property?: string;
  source_layer?: string;
  feature_id_property?: string;
  features?: number;
  published_cells?: number;
  gap_cells?: number;
  /** Cells with no land: not applicable, not drawn, not counted in the city totals. */
  excluded_cells?: number;
  /** Cells with no land that stay drawn: a land-based indicator has nothing to measure there. */
  not_applicable_cells?: number;
  native_support?: string;
  native_resolution_m?: number;
  period?: string;
  unit?: string | null;
  min_zoom?: number;
  max_zoom?: number;
  attribution?: string[];
  legend?: LegendSpec;
}

/** Dettaglio per cella: i metadati stanno in testa, non ripetuti per feature. */
export interface CellDetails {
  city_id: string;
  indicator_id: string;
  unit: string | null;
  period: string;
  source_period: string;
  evidence_type: EvidenceType;
  source_ids: string[];
  native_support: string;
  native_resolution_m: number;
  aggregation_method: string;
  coverage_threshold: number;
  method_version: string;
  release_id: string;
  fields: Record<string, string>;
  cells: Record<string, { v: number; c: number; n: number; d: number; p: number }>;
  gaps: Record<string, MissingReason>;
}

export interface KnownLimit {
  id: string;
  title: string;
  text: string;
}

export interface AreaCheck {
  status: "found" | "not_found";
  perimeter_km2: number | null;
  derived_land_km2: number | null;
  kind?: "total" | "land";
  official_km2?: number;
  year?: number | null;
  label?: string | null;
  compared_with?: "perimeter" | "derived_land";
  derived_km2?: number | null;
  delta_percent?: number | null;
  tried?: string | null;
}

export interface CellRule {
  id: string;
  title: string;
  text: string;
}

export interface ProgressIndicator {
  id: string;
  name: string;
  state: "published" | "planned" | "not_available";
  published_cities: number;
  scope: string | null;
  source: string | null;
  reason: string | null;
}

export interface ProgressDimension {
  id: string;
  key: string;
  name: string;
  color: string;
  total: number;
  published: number;
  planned: number;
  not_available: number;
  indicators: ProgressIndicator[];
}

export interface Milestone {
  date: string;
  label: string;
  tier: number | null;
  state: "done" | "in_progress" | "planned" | "conditional";
}

/** Built by the pipeline from the release and from config/plan_status.yml and config/timeline.yml. */
export interface Progress {
  dimensions: ProgressDimension[];
  totals: { indicators: number; published: number; planned: number; not_available: number };
  sources: Array<{
    source_id: string;
    ref?: string | null;
    producer: string;
    scope: string;
    license?: string | null;
    acquisition: AcquisitionState;
  }>;
  timeline: { updated: string; tiers: Record<string, string>; milestones: Milestone[] };
}

export interface Manifest {
  /** Every release is a draft; a failed check is written here and the release is published anyway. */
  draft?: boolean;
  validation?: { passed: boolean; problems: string[] };
  progress?: Progress;
  release_id: string;
  built_at: string;
  method_version: string;
  grid: {
    version: string;
    size_m: number;
    sensitivity_size_m: number;
    origin_rule: string;
    note: string;
  };
  routing_defaults: Record<string, unknown>;
  city_ids: string[];
  cities_with_boundary?: string[];
  qa?: Record<string, Record<string, unknown>>;
  counts: {
    cities: number;
    categories: number;
    indicators: number;
    coverage_rows: number;
    records: number;
    records_with_value: number;
    indicators_implemented: number;
    layers?: number;
    published_cells?: number;
    records_replaced_by_compute?: number;
  };
  missing_by_reason: Record<string, number>;
  layers: MapLayerDescriptor[];
  layers_note: string;
  /** Rules about which cells exist, published by the pipeline and shown in the Method dialog. */
  cell_rules?: CellRule[];
  /** Limits a reader should know about, written by the pipeline from the data that triggered them. */
  known_limits?: KnownLimit[];
  /** Derived areas against official ones, where an official figure could be read. */
  area_checks?: Record<string, AreaCheck>;
  /** Per city: whether cells with no land are kept or excluded. */
  cells_without_land?: Record<string, "keep" | "exclude">;
  default_indicator_id: string;
  attribution: string[];
  basemap: { configured: boolean; note: string };
  artefacts: string[];
  disclaimer: string;
}

export interface Release {
  manifest: Manifest;
  cities: City[];
  catalogue: IndicatorCatalogue;
  sources: SourceRegistry;
  records: IndicatorRecord[];
}
