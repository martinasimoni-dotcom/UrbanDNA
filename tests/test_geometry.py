"""Test della griglia metrica e della lettura GeoPackage.

Le fixture sono sintetiche e vivono solo qui: servono a verificare che un
allineamento sbagliato o un blob malformato producano un errore, non un numero
plausibile.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from shapely.geometry import Point, box

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "pipeline"))

from moreless.geometry import gpkg, grid  # noqa: E402


class TestAllineamento:
    def test_il_bbox_allineato_contiene_sempre_quello_di_partenza(self) -> None:
        bounds = (57062.3, 428647.9, 101033.1, 446671.2)
        snapped = grid.snap_bounds(bounds, 250)
        assert snapped[0] <= bounds[0] and snapped[1] <= bounds[1]
        assert snapped[2] >= bounds[2] and snapped[3] >= bounds[3]

    def test_ogni_bordo_e_un_multiplo_della_cella(self) -> None:
        snapped = grid.snap_bounds((57062.3, 428647.9, 101033.1, 446671.2), 250)
        for value in snapped:
            assert value % 250 == 0

    def test_un_bbox_gia_allineato_non_viene_espanso(self) -> None:
        bounds = (57000.0, 428500.0, 101000.0, 446750.0)
        assert grid.snap_bounds(bounds, 250) == bounds

    def test_coordinate_negative_si_allineano_verso_il_basso(self) -> None:
        # Le città nell'emisfero sud o a ovest hanno coordinate negative in
        # alcune proiezioni: l'allineamento non deve invertirsi.
        assert grid.snap_down(-10.0, 250) == -250.0
        assert grid.snap_up(-10.0, 250) == 0.0


class TestGridSpec:
    def _spec(self) -> grid.GridSpec:
        return grid.spec_for_bounds((1000.0, 2000.0, 1500.0, 2500.0), 250, 10)

    def test_dimensioni_in_celle_e_in_pixel(self) -> None:
        spec = self._spec()
        assert (spec.cols, spec.rows) == (2, 2)
        assert spec.pixels_per_cell == 25
        assert (spec.width_px, spec.height_px) == (50, 50)

    def test_una_cella_non_divisibile_per_il_pixel_solleva(self) -> None:
        # 250 m con pixel da 30 m non dà un numero intero di pixel per cella:
        # aggregare comunque spalmerebbe mezzo pixel fra due celle.
        with pytest.raises(ValueError):
            grid.spec_for_bounds((0.0, 0.0, 250.0, 250.0), 250, 30)

    def test_id_di_cella_derivato_dalle_coordinate_assolute(self) -> None:
        spec = self._spec()
        assert spec.cell_id(0, 0) == "g250-4-8"
        assert spec.cell_id(1, 1) == "g250-5-9"

    def test_id_stabile_anche_con_un_bbox_diverso(self) -> None:
        # Stessa cella, perimetro più ampio: l'ID non cambia, come richiesto
        # per il join fra tile e dettaglio.
        wider = grid.spec_for_bounds((500.0, 1500.0, 2000.0, 3000.0), 250, 10)
        narrow = self._spec()
        assert wider.cell_id(2, 2) == narrow.cell_id(0, 0)

    def test_la_riga_zero_e_la_piu_a_sud(self) -> None:
        spec = self._spec()
        assert spec.cell_bounds(0, 0) == (1000.0, 2000.0, 1250.0, 2250.0)
        assert spec.cell_bounds(0, 1)[1] > spec.cell_bounds(0, 0)[1]


class TestGeoPackageBlob:
    def _blob(self, geometry, *, envelope_code: int = 0, srs_id: int = 28992) -> bytes:
        import struct

        flags = envelope_code << 1
        header = b"GP" + bytes([0, flags]) + struct.pack(">i", srs_id)
        envelope = b"\x00" * (8 * {0: 0, 1: 4, 2: 6, 3: 6, 4: 8}[envelope_code])
        return header + envelope + geometry.wkb

    def test_decodifica_senza_envelope(self) -> None:
        geometry = box(0, 0, 10, 10)
        decoded = gpkg.decode_geometry(self._blob(geometry))
        assert decoded.equals(geometry)

    def test_decodifica_con_envelope_quadridimensionale(self) -> None:
        geometry = Point(3, 4)
        decoded = gpkg.decode_geometry(self._blob(geometry, envelope_code=1))
        assert decoded.equals(geometry)

    def test_blob_senza_magic_solleva(self) -> None:
        with pytest.raises(gpkg.GeoPackageError):
            gpkg.decode_geometry(b"XX" + b"\x00" * 20)

    def test_codice_envelope_non_valido_solleva(self) -> None:
        import struct

        blob = b"GP" + bytes([0, 5 << 1]) + struct.pack(">i", 4326)
        with pytest.raises(gpkg.GeoPackageError):
            gpkg.decode_geometry(blob)

    def test_geometria_vuota_dichiarata_nei_flag_solleva(self) -> None:
        import struct

        blob = b"GP" + bytes([0, 0b0001_0000]) + struct.pack(">i", 4326)
        with pytest.raises(gpkg.GeoPackageError):
            gpkg.decode_geometry(blob)
