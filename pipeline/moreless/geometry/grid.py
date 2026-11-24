"""Griglia metrica di analisi.

Le celle sono quadrati nella proiezione locale della città, con origine fissata
dalla regola dichiarata in `config/cities.yml` e versionata. Gli identificatori
di cella derivano dalle coordinate assolute nel CRS di analisi, non dalla
posizione nel bbox: così restano stabili fra release anche se il perimetro
cambia, come richiede il vincolo sugli ID stabili fra tile e dettaglio.
"""

from __future__ import annotations

from dataclasses import dataclass


def snap_down(value: float, size: int) -> float:
    """Allinea verso il basso a un multiplo della dimensione di cella."""
    return float(size * (value // size))


def snap_up(value: float, size: int) -> float:
    snapped = snap_down(value, size)
    return snapped if snapped == value else snapped + size


def snap_bounds(
    bounds: tuple[float, float, float, float], size: int
) -> tuple[float, float, float, float]:
    """Bbox allineato alla griglia: contiene sempre il bbox di partenza."""
    min_x, min_y, max_x, max_y = bounds
    return (
        snap_down(min_x, size),
        snap_down(min_y, size),
        snap_up(max_x, size),
        snap_up(max_y, size),
    )


@dataclass(frozen=True)
class GridSpec:
    """Griglia allineata, con dimensioni in celle e in pixel."""

    size_m: int
    pixel_m: int
    min_x: float
    min_y: float
    max_x: float
    max_y: float

    @property
    def cols(self) -> int:
        return int(round((self.max_x - self.min_x) / self.size_m))

    @property
    def rows(self) -> int:
        return int(round((self.max_y - self.min_y) / self.size_m))

    @property
    def pixels_per_cell(self) -> int:
        """Pixel per lato di cella. Deve essere intero: niente celle a metà pixel."""
        ratio = self.size_m / self.pixel_m
        if ratio != int(ratio):
            raise ValueError(
                f"cella {self.size_m} m non divisibile per pixel {self.pixel_m} m"
            )
        return int(ratio)

    @property
    def width_px(self) -> int:
        return self.cols * self.pixels_per_cell

    @property
    def height_px(self) -> int:
        return self.rows * self.pixels_per_cell

    def cell_id(self, col: int, row: int) -> str:
        """ID stabile, derivato dalle coordinate assolute della cella."""
        x_index = int(round((self.min_x + col * self.size_m) / self.size_m))
        y_index = int(round((self.min_y + row * self.size_m) / self.size_m))
        return f"g{self.size_m}-{x_index}-{y_index}"

    def cell_bounds(self, col: int, row: int) -> tuple[float, float, float, float]:
        """Bbox della cella. La riga 0 è quella più a sud."""
        x0 = self.min_x + col * self.size_m
        y0 = self.min_y + row * self.size_m
        return (x0, y0, x0 + self.size_m, y0 + self.size_m)


def spec_for_bounds(
    bounds: tuple[float, float, float, float], size_m: int, pixel_m: int
) -> GridSpec:
    min_x, min_y, max_x, max_y = snap_bounds(bounds, size_m)
    spec = GridSpec(
        size_m=size_m,
        pixel_m=pixel_m,
        min_x=min_x,
        min_y=min_y,
        max_x=max_x,
        max_y=max_y,
    )
    spec.pixels_per_cell  # solleva subito se la geometria non è coerente
    return spec
