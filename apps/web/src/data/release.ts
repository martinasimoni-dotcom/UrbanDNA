/**
 * Caricamento della release attiva.
 *
 * Il puntatore `active.json` viene letto per primo: la release è atomica, il
 * puntatore cambia solo quando tutti gli artefatti sono pubblicati. Il
 * caricamento è cancellabile (AbortSignal) perché cambiare città o release non
 * deve lasciare richieste in volo che sovrascrivono lo stato successivo.
 */

import type { CellDetails, Release } from "./types";

const BASE = "data/releases";

export class ReleaseLoadError extends Error {
  readonly artefact: string;
  readonly status: number | null;

  constructor(artefact: string, status: number | null, detail: string) {
    super(`Impossibile caricare ${artefact}: ${detail}`);
    this.name = "ReleaseLoadError";
    this.artefact = artefact;
    this.status = status;
  }
}

async function getJson<T>(path: string, signal?: AbortSignal): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, { signal });
  } catch (error) {
    if ((error as Error).name === "AbortError") throw error;
    throw new ReleaseLoadError(path, null, (error as Error).message);
  }
  if (!response.ok) {
    throw new ReleaseLoadError(path, response.status, `HTTP ${response.status}`);
  }
  const text = await response.text();
  // Un server statico mal configurato restituisce index.html con 200: va
  // distinto da un artefatto valido, non interpretato come dato assente.
  if (text.trimStart().startsWith("<")) {
    throw new ReleaseLoadError(path, response.status, "risposta HTML, non JSON");
  }
  return JSON.parse(text) as T;
}

export async function resolveActiveReleaseId(signal?: AbortSignal): Promise<string> {
  const pointer = await getJson<{ active_release_id: string }>(
    `${BASE}/active.json`,
    signal,
  );
  if (!pointer.active_release_id) {
    throw new ReleaseLoadError(`${BASE}/active.json`, null, "puntatore senza release");
  }
  return pointer.active_release_id;
}

export async function loadRelease(
  releaseId?: string,
  signal?: AbortSignal,
): Promise<Release> {
  const id = releaseId ?? (await resolveActiveReleaseId(signal));
  const root = `${BASE}/${id}`;
  const [manifest, cities, catalogue, sources, records] = await Promise.all([
    getJson<Release["manifest"]>(`${root}/manifest.json`, signal),
    getJson<Release["cities"]>(`${root}/cities.json`, signal),
    getJson<Release["catalogue"]>(`${root}/indicators.json`, signal),
    getJson<Release["sources"]>(`${root}/sources.json`, signal),
    getJson<Release["records"]>(`${root}/records.json`, signal),
  ]);

  if (manifest.method_version !== catalogue.method_version) {
    throw new ReleaseLoadError(
      root,
      null,
      `method_version incoerente fra manifest (${manifest.method_version}) e catalogo (${catalogue.method_version})`,
    );
  }

  return { manifest, cities, catalogue, sources, records };
}

/**
 * Dettaglio per cella di un indicatore.
 *
 * Il percorso arriva dal descrittore di layer nel manifest: il frontend non
 * costruisce URL di artefatti, così una release con un'altra struttura non
 * produce 404 silenziosi.
 */
export async function loadCellDetails(
  detailsUrl: string,
  signal?: AbortSignal,
): Promise<CellDetails> {
  return getJson<CellDetails>(detailsUrl, signal);
}
