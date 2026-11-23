"""Funzioni matematiche condivise dagli indicatori.

Regole applicate in tutto il modulo:
  - un denominatore nullo, zero o sconosciuto produce `None`, non zero;
  - le percentuali si ottengono aggregando numeratore e denominatore, mai come
    media semplice di percentuali;
  - NoData non è zero: i valori `None` in ingresso non contribuiscono né al
    numeratore né al denominatore, e la copertura va riportata a parte.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

# Conversione del produttore per Landsat Collection 2 Level-2 Surface Temperature
# (USGS). Non è una formula del progetto e non va modificata senza citare la
# documentazione corrispondente.
LST_SCALE = 0.00341802
LST_OFFSET = 149.0
KELVIN_TO_CELSIUS = 273.15


def safe_ratio(numerator: float | None, denominator: float | None) -> float | None:
    """Rapporto che restituisce None invece di zero o di un errore."""
    if numerator is None or denominator is None:
        return None
    if denominator == 0:
        return None
    return numerator / denominator


def safe_percentage(numerator: float | None, denominator: float | None) -> float | None:
    ratio = safe_ratio(numerator, denominator)
    return None if ratio is None else 100.0 * ratio


def aggregate_percentage(
    numerators: Sequence[float | None], denominators: Sequence[float | None]
) -> float | None:
    """Percentuale aggregata: somma i numeratori e i denominatori noti.

    Le coppie in cui uno dei due termini è sconosciuto vengono escluse da
    entrambe le somme, così il risultato resta coerente; la quota esclusa va
    pubblicata come `coverage_fraction`.
    """
    if len(numerators) != len(denominators):
        raise ValueError("numeratori e denominatori hanno lunghezze diverse")
    num_total = 0.0
    den_total = 0.0
    used = 0
    for num, den in zip(numerators, denominators):
        if num is None or den is None:
            continue
        num_total += num
        den_total += den
        used += 1
    if used == 0:
        return None
    return safe_percentage(num_total, den_total)


def weighted_mean(
    values: Sequence[float | None], weights: Sequence[float | None]
) -> float | None:
    """Media pesata che ignora le coppie sconosciute e rifiuta pesi negativi."""
    if len(values) != len(weights):
        raise ValueError("valori e pesi hanno lunghezze diverse")
    num = 0.0
    den = 0.0
    for value, weight in zip(values, weights):
        if value is None or weight is None:
            continue
        if weight < 0:
            raise ValueError("peso negativo non ammesso")
        num += value * weight
        den += weight
    return safe_ratio(num, den)


def lst_celsius(digital_number: float | None) -> float | None:
    """LST in °C dal DN del prodotto Landsat Collection 2 Level-2."""
    if digital_number is None:
        return None
    return digital_number * LST_SCALE + LST_OFFSET - KELVIN_TO_CELSIUS


def median(values: Sequence[float | None]) -> float | None:
    """Mediana dei soli valori noti."""
    known = sorted(value for value in values if value is not None)
    if not known:
        return None
    middle = len(known) // 2
    if len(known) % 2 == 1:
        return known[middle]
    return (known[middle - 1] + known[middle]) / 2.0


def percentile(values: Sequence[float | None], q: float) -> float | None:
    """Percentile per interpolazione lineare, sui soli valori noti.

    `q` è espresso in [0, 100]. Serve per P10/P50/P90 e per le soglie locali
    congelate (per esempio T = P90 del baseline in C04).
    """
    if not 0.0 <= q <= 100.0:
        raise ValueError("q deve stare in [0, 100]")
    known = sorted(value for value in values if value is not None)
    if not known:
        return None
    if len(known) == 1:
        return known[0]
    position = (len(known) - 1) * (q / 100.0)
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return known[int(position)]
    weight = position - lower
    return known[lower] * (1 - weight) + known[upper] * weight


def shannon_evenness(counts: Sequence[float]) -> float | None:
    """Diversità normalizzata −somma(p ln p)/ln K, su classi fisse e registrate.

    Con una sola classe effettivamente presente il denominatore ln K non è
    definito: il risultato è None, non zero.
    """
    positive = [count for count in counts if count and count > 0]
    total = sum(positive)
    if total <= 0:
        return None
    k = len(positive)
    if k < 2:
        return None
    entropy = -sum((count / total) * math.log(count / total) for count in positive)
    return entropy / math.log(k)


def compactness(area: float | None, perimeter: float | None) -> float | None:
    """Compattezza di Polsby-Popper: 4π·area / perimetro²."""
    if area is None or perimeter is None or perimeter == 0:
        return None
    return (4.0 * math.pi * area) / (perimeter**2)


def access_share(
    population: Sequence[float | None], reached: Sequence[bool | None]
) -> float | None:
    """F_access(d) = 100 × somma(P_o × I(costo ≤ d)) / somma(P_o).

    `reached=None` significa stato sconosciuto: l'origine viene esclusa da
    numeratore e denominatore e va riportata nella copertura. Un ignoto non
    diventa né raggiunto né non raggiunto.
    """
    if len(population) != len(reached):
        raise ValueError("popolazione e raggiungibilità hanno lunghezze diverse")
    num = 0.0
    den = 0.0
    for weight, is_reached in zip(population, reached):
        if weight is None or is_reached is None:
            continue
        den += weight
        if is_reached:
            num += weight
    return safe_percentage(num, den)


def known_fraction(known: float | None, total: float | None) -> float | None:
    """Quota con stato noto. Non misura la completezza dell'universo reale."""
    return safe_ratio(known, total)


def robust_normalise(
    value: float | None, q05: float | None, q95: float | None
) -> float | None:
    """z = clip((x − q05)/(q95 − q05), 0, 1), per la firma descrittiva.

    Non è un voto. Se q95 == q05 la variabile è costante sulla popolazione di
    riferimento e non ammette classifica: il risultato è None.
    """
    if value is None or q05 is None or q95 is None:
        return None
    if q95 == q05:
        return None
    return min(1.0, max(0.0, (value - q05) / (q95 - q05)))
