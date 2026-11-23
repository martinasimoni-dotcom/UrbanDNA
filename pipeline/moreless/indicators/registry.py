"""Registro delle funzioni di calcolo per indicatore.

`moreless build` esegue soltanto gli indicatori che hanno una funzione
registrata E input eleggibili già scaricati e validati. Tutto il resto resta un
record mancante con il proprio motivo: è il comportamento richiesto, non una
mancanza dell'implementazione.

Nessun indicatore è ancora eseguibile in questo repository perché nessun input è
stato acquisito (vedi `config/sources.yml` e §9 della specifica). Registrare una
funzione qui significa dichiarare che la formula è implementata, testata e che
il suo `evidence_type` è coerente con la provenienza degli input.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from .. import config

ComputeFn = Callable[..., list[dict[str, Any]]]

_REGISTRY: dict[str, ComputeFn] = {}


def register(indicator_id: str) -> Callable[[ComputeFn], ComputeFn]:
    """Associa una funzione a un indicatore, verificandone l'esistenza."""

    def decorator(fn: ComputeFn) -> ComputeFn:
        config.indicator(indicator_id)  # solleva se l'ID non è nel catalogo
        if indicator_id in _REGISTRY:
            raise ValueError(f"Indicatore già registrato: {indicator_id}")
        _REGISTRY[indicator_id] = fn
        return fn

    return decorator


def get(indicator_id: str) -> ComputeFn | None:
    return _REGISTRY.get(indicator_id)


def implemented() -> list[str]:
    return sorted(_REGISTRY)


def pending() -> list[str]:
    return [entry.id for entry in config.indicators() if entry.id not in _REGISTRY]
