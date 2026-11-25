"""Fetch con cache immutabile, hash e metadati affiancati (§7, passo 2).

Comportamenti obbligatori implementati qui:
  - retry limitati con backoff e timeout;
  - cache in `data/raw/<source_id>/`, immutabile: un file già presente con lo
    stesso hash non viene riscaricato;
  - controllo di MIME, dimensione e data, salvati in un sidecar `.meta.json`;
  - distinzione fra una pagina HTML di errore e un file dati apparentemente
    riuscito, che è l'errore più insidioso di questa pipeline;
  - nessun bypass di login: una fonte autenticata senza credenziali configurate
    produce una lacuna dichiarata, non un tentativo di aggiramento.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .. import config
from ..paths import raw_dir

# Identifies the application, as the OpenStreetMap usage policies ask. It carries no
# personal contact on purpose: add one here if the project owner wants it.
USER_AGENT = "MorelessCity/1.0 (urban-indicators thesis project; open-data lookups)"
TIMEOUT_S = 120
MAX_ATTEMPTS = 3
BACKOFF_BASE_S = 2.0

# Minimum seconds between two requests to the same host. The OpenStreetMap
# Nominatim policy allows at most one request per second; 1.1 leaves a margin for
# clock granularity. Other hosts are not throttled.
MIN_INTERVAL_S: dict[str, float] = {
    "nominatim.openstreetmap.org": 1.1,
    "api.openstreetmap.org": 1.1,
}
_last_request_at: dict[str, float] = {}
_clock = time.monotonic
_sleep = time.sleep


def _throttle(url: str) -> None:
    """Waits so that requests to a rate-limited host are spaced out."""
    host = urllib.parse.urlparse(url).hostname or ""
    interval = MIN_INTERVAL_S.get(host)
    if interval is None:
        return
    previous = _last_request_at.get(host)
    if previous is not None:
        wait = interval - (_clock() - previous)
        if wait > 0:
            _sleep(wait)
    _last_request_at[host] = _clock()

HTML_SNIFF_PREFIXES = (b"<!doctype html", b"<html", b"<!DOCTYPE HTML")


class GapError(RuntimeError):
    """Impossibile acquisire la risorsa: genera un record di lacuna, non un valore.

    `reason` usa il vocabolario di `missing_reason` del contratto dati, così la
    lacuna entra nel coverage senza traduzioni intermedie.
    """

    def __init__(self, source_id: str, reason: str, detail: str) -> None:
        super().__init__(f"[{source_id}] {reason}: {detail}")
        self.source_id = source_id
        self.reason = reason
        self.detail = detail


@dataclass
class FetchResult:
    source_id: str
    resource_url: str
    path: str
    sha256: str
    bytes: int
    content_type: str | None
    downloaded_at: str
    from_cache: bool


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def looks_like_html(data: bytes) -> bool:
    head = data[:256].lstrip().lower()
    return any(head.startswith(prefix.lower()) for prefix in HTML_SNIFF_PREFIXES)


def http_get(url: str, *, source_id: str = "") -> tuple[bytes, str | None]:
    """GET con retry limitati, backoff e timeout. Nessun tentativo illimitato."""
    last_error: Exception | None = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        _throttle(url)
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_S) as response:
                return response.read(), response.headers.get("Content-Type")
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as error:
            last_error = error
            if attempt < MAX_ATTEMPTS:
                time.sleep(BACKOFF_BASE_S ** attempt)
    raise GapError(source_id, "download_failed", f"{url}: {last_error}")


def _request(url: str) -> tuple[bytes, str | None]:
    return http_get(url)


def fetch_url(
    url: str,
    *,
    source_id: str,
    subdir: str | None = None,
    expect_html: bool = False,
    filename: str | None = None,
) -> FetchResult:
    """Scarica un URL già risolto da un listing o da una pagina ufficiale.

    Serve per le fonti in cui una sola `resource_url` non basta, come le tile di
    un raster globale. L'URL deve arrivare da una risoluzione verificabile: qui
    non si costruiscono nomi di file.
    """
    target_dir = raw_dir(source_id) / subdir if subdir else raw_dir(source_id)
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / (filename or _filename_from_url(url))
    meta_path = target.with_suffix(target.suffix + ".meta.json")

    if target.exists() and meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        # La cache è immutabile: si fida dell'hash registrato invece di
        # rileggere centinaia di megabyte a ogni avvio della pipeline.
        if meta.get("bytes") == target.stat().st_size:
            return FetchResult(**{**meta, "from_cache": True})

    data, content_type = http_get(url, source_id=source_id)
    if not data:
        raise GapError(source_id, "download_failed", f"risposta vuota per {url}")
    if looks_like_html(data) and not expect_html:
        raise GapError(
            source_id,
            "download_failed",
            f"la risposta per {url} è una pagina HTML, non il file dati atteso",
        )

    result = FetchResult(
        source_id=source_id,
        resource_url=url,
        path=str(target),
        sha256=_sha256(data),
        bytes=len(data),
        content_type=content_type,
        downloaded_at=_utcnow(),
        from_cache=False,
    )
    target.write_bytes(data)
    meta = asdict(result)
    meta.pop("from_cache")
    meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    return result


def fetch(
    source_id: str,
    *,
    expect_html: bool = False,
    filename: str | None = None,
    allow_restricted: bool = False,
) -> FetchResult:
    """Scarica la `resource_url` registrata per la fonte, se risolta.

    Non costruisce URL: un catalogo senza endpoint verificato resta una lacuna.
    """
    entry = config.source(source_id)
    url = entry.get("resource_url")

    if not url:
        raise GapError(
            source_id,
            "not_sourced",
            "nessuna resource_url risolta nel registro; non inventare un endpoint",
        )
    if entry.get("resource_kind") == "s3_prefix" or str(url).startswith("s3://"):
        raise GapError(
            source_id,
            "not_sourced",
            "prefisso S3: richiede un adapter che selezioni le tile sull'AOI",
        )
    if entry.get("auth_required") and not _credentials_available(source_id):
        raise GapError(
            source_id,
            "license_pending",
            "fonte autenticata senza credenziali configurate; nessun bypass di login",
        )
    if entry.get("redistribution") == "restricted" and not allow_restricted:
        # La fonte dichiara una restrizione di riproduzione: l'acquisizione
        # richiede una conferma esplicita di chi ha letto quei termini, perché
        # l'estratto finirebbe in un dataset derivato distribuito con la release.
        raise GapError(
            source_id,
            "license_pending",
            "redistribuzione limitata: serve allow_restricted dopo aver verificato i termini",
        )
    if entry.get("license_status") == "N" and entry.get("redistribution") == "restricted":
        raise GapError(
            source_id,
            "license_pending",
            "redistribuzione limitata e licenza non accertata",
        )

    target_dir = raw_dir(source_id)
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / (filename or _filename_from_url(url))
    meta_path = target.with_suffix(target.suffix + ".meta.json")

    if target.exists() and meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if meta.get("sha256") == _sha256(target.read_bytes()):
            return FetchResult(**{**meta, "from_cache": True})

    data, content_type = _request(url)
    if not data:
        raise GapError(source_id, "download_failed", "risposta vuota")
    if looks_like_html(data) and not expect_html:
        raise GapError(
            source_id,
            "download_failed",
            "la risposta è una pagina HTML, non il file dati atteso",
        )

    result = FetchResult(
        source_id=source_id,
        resource_url=url,
        path=str(target),
        sha256=_sha256(data),
        bytes=len(data),
        content_type=content_type,
        downloaded_at=_utcnow(),
        from_cache=False,
    )
    target.write_bytes(data)
    meta = asdict(result)
    meta.pop("from_cache")
    meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    return result


def _filename_from_url(url: str) -> str:
    tail = url.split("?")[0].rstrip("/").rsplit("/", 1)[-1]
    return tail or "download.bin"


def _credentials_available(source_id: str) -> bool:
    """Le credenziali vivono solo nell'ambiente, mai nel repository o nel frontend."""
    env_var = f"MORELESS_{source_id.replace('-', '_').upper()}_TOKEN"
    return bool(os.environ.get(env_var))


def read_cached(source_id: str, filename: str) -> tuple[bytes, dict[str, Any]]:
    path: Path = raw_dir(source_id) / filename
    meta_path = path.with_suffix(path.suffix + ".meta.json")
    if not path.exists() or not meta_path.exists():
        raise GapError(source_id, "not_sourced", f"nessuna copia in cache: {path}")
    return path.read_bytes(), json.loads(meta_path.read_text(encoding="utf-8"))
