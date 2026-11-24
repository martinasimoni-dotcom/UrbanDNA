"""Registro delle funzioni di calcolo per indicatore.

`moreless build` esegue soltanto gli indicatori dichiarati qui E con input
eleggibili già scaricati e validati. Tutto il resto resta un record mancante con
il proprio motivo: è il comportamento richiesto, non una mancanza
dell'implementazione.

La dichiarazione è per nome di modulo e viene importata solo quando serve: così
`audit`, `export` e `validate` restano eseguibili senza lo stack geospaziale,
che è una dipendenza opzionale.
"""

from __future__ import annotations

import importlib
from collections.abc import Callable
from typing import Any

from .. import config

ComputeFn = Callable[..., dict[str, Any]]

# indicator_id -> (modulo, funzione, nome del bundle di calcolo)
_DECLARED: dict[str, tuple[str, str, str]] = {
    "G01": ("moreless.indicators.landcover", "compute", "landcover"),
    "G02": ("moreless.indicators.landcover", "compute", "landcover"),
    "G03": ("moreless.indicators.landcover", "compute", "landcover"),
    "G06": ("moreless.indicators.landcover", "compute", "landcover"),
}

_RUNTIME: dict[str, ComputeFn] = {}


def register(indicator_id: str) -> Callable[[ComputeFn], ComputeFn]:
    """Registra una funzione a runtime, verificando che l'indicatore esista."""

    def decorator(fn: ComputeFn) -> ComputeFn:
        config.indicator(indicator_id)  # solleva se l'ID non è nel catalogo
        if indicator_id in _RUNTIME:
            raise ValueError(f"Indicatore già registrato: {indicator_id}")
        _RUNTIME[indicator_id] = fn
        return fn

    return decorator


def bundle_name(indicator_id: str) -> str | None:
    """Nome del bundle che calcola l'indicatore, se dichiarato.

    Gli indicatori dello stesso bundle condividono una sola lettura del raster:
    separarli costringerebbe a riproiettare gli stessi pixel quattro volte.
    """
    declared = _DECLARED.get(indicator_id)
    return declared[2] if declared else None


def bundles_for(indicator_ids: list[str]) -> dict[str, list[str]]:
    """Raggruppa gli indicatori richiesti per bundle di calcolo."""
    grouped: dict[str, list[str]] = {}
    for indicator_id in indicator_ids:
        name = bundle_name(indicator_id)
        if name is None:
            continue
        grouped.setdefault(name, []).append(indicator_id)
    return grouped


def get(indicator_id: str) -> ComputeFn | None:
    """Funzione di calcolo, importata su richiesta."""
    if indicator_id in _RUNTIME:
        return _RUNTIME[indicator_id]
    declared = _DECLARED.get(indicator_id)
    if declared is None:
        return None
    module_name, attribute, _ = declared
    try:
        module = importlib.import_module(module_name)
    except ImportError:
        # Lo stack geospaziale non è installato: l'indicatore resta non
        # calcolabile in questo ambiente, e va detto invece di fingere.
        return None
    return getattr(module, attribute)


def declared() -> list[str]:
    return sorted(_DECLARED)


def implemented() -> list[str]:
    """Indicatori con una funzione effettivamente importabile qui."""
    return sorted(
        indicator_id for indicator_id in _DECLARED if get(indicator_id) is not None
    )


def pending() -> list[str]:
    available = set(implemented()) | set(_RUNTIME)
    return [entry.id for entry in config.indicators() if entry.id not in available]
