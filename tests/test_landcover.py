"""Test degli indicatori di copertura del suolo e della pubblicazione.

Verificano le regole che distinguono un calcolo corretto da uno plausibile:
denominatori diversi fra G01 e G03, NoData che non diventa zero, patch contate a
8 vicini, codici di soppressione letti come null e legenda monotona.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "pipeline"))

from moreless.adapters import cbs_boundary  # noqa: E402
from moreless.export import layers  # noqa: E402
from moreless.indicators import landcover  # noqa: E402


def stats(**overrides: int) -> landcover.CellStats:
    base = {
        "aoi_pixels": 100,
        "valid_pixels": 100,
        "water_pixels": 0,
        "land_pixels": 100,
        "vegetation_pixels": 0,
        "tree_pixels": 0,
        "built_up_pixels": 0,
    }
    base.update(overrides)
    return landcover.CellStats(**base)  # type: ignore[arg-type]


class TestDenominatori:
    def test_g01_e_g02_usano_la_terra_valida_g03_il_totale(self) -> None:
        # 100 pixel validi, 20 d'acqua: 80 di terra. 40 vegetali su 80 = 50%,
        # mentre l'acqua è 20 su 100 = 20%. Usare lo stesso denominatore per
        # entrambi darebbe 40% e 25%: numeri diversi, significato sbagliato.
        values = landcover.indicator_values(
            stats(water_pixels=20, land_pixels=80, vegetation_pixels=40, tree_pixels=20),
            patches=0,
        )
        assert values["G01"]["value"] == pytest.approx(50.0)
        assert values["G02"]["value"] == pytest.approx(25.0)
        assert values["G03"]["value"] == pytest.approx(20.0)

    def test_una_cella_tutta_acqua_non_ha_copertura_vegetata(self) -> None:
        # Senza superficie terrestre il denominatore è zero: il risultato è
        # null, non 0%, perché non esiste terra su cui misurare il verde.
        values = landcover.indicator_values(
            stats(water_pixels=100, land_pixels=0), patches=0
        )
        assert values["G01"]["value"] is None
        assert values["G02"]["value"] is None
        assert values["G06"]["value"] is None
        assert values["G03"]["value"] == pytest.approx(100.0)

    def test_numeratore_e_denominatore_sono_in_metri_quadrati(self) -> None:
        values = landcover.indicator_values(
            stats(vegetation_pixels=40, land_pixels=100), patches=0
        )
        # 40 pixel da 10 m per lato = 4000 m²; 100 pixel = 10000 m².
        assert values["G01"]["numerator"] == pytest.approx(4000.0)
        assert values["G01"]["denominator"] == pytest.approx(10000.0)

    def test_g06_e_una_densita_per_chilometro_quadrato(self) -> None:
        # 10000 pixel da 100 m² = 1 km²; 7 patch danno 7 patch/km².
        values = landcover.indicator_values(
            stats(aoi_pixels=10000, valid_pixels=10000, land_pixels=10000), patches=7
        )
        assert values["G06"]["value"] == pytest.approx(7.0)
        assert values["G06"]["unit"] == "patch/km²"


class TestCopertura:
    def test_nodata_abbassa_la_copertura_e_non_diventa_zero(self) -> None:
        # 60 pixel validi su 100 interni all'AOI: copertura 60%, sotto la
        # soglia dell'80%, quindi la cella non è pubblicabile.
        partial = stats(aoi_pixels=100, valid_pixels=60, land_pixels=60)
        assert partial.coverage_fraction == pytest.approx(0.6)
        ok, reason = landcover._publishable(partial)
        assert ok is False
        assert reason == "insufficient_coverage"

    def test_una_cella_piena_e_pubblicabile(self) -> None:
        ok, reason = landcover._publishable(stats())
        assert ok is True
        assert reason is None

    def test_una_scheggia_di_aoi_non_viene_pubblicata(self) -> None:
        sliver = stats(aoi_pixels=4, valid_pixels=4, land_pixels=4)
        ok, reason = landcover._publishable(sliver)
        assert ok is False
        assert reason == "insufficient_coverage"

    def test_aoi_vuoto_non_ha_copertura(self) -> None:
        assert stats(aoi_pixels=0, valid_pixels=0).coverage_fraction is None


class TestPatch:
    def test_diagonale_connessa_a_otto_vicini(self) -> None:
        # Con connettività a 4 vicini queste sarebbero due patch.
        mask = np.array([[True, False], [False, True]])
        assert landcover.count_patches(mask) == 1

    def test_patch_separate_vengono_contate_separatamente(self) -> None:
        mask = np.array(
            [
                [True, False, False, True],
                [False, False, False, True],
                [True, False, False, False],
            ]
        )
        assert landcover.count_patches(mask) == 3

    def test_maschera_vuota_da_zero_patch(self) -> None:
        # Zero è legittimo qui: la maschera è stata esaminata per intero.
        assert landcover.count_patches(np.zeros((5, 5), dtype=bool)) == 0

    def test_soglia_di_area_minima_scarta_le_patch_piccole(self) -> None:
        mask = np.array([[True, True, False], [False, False, False], [False, False, True]])
        assert landcover.count_patches(mask, min_pixels=1) == 2
        assert landcover.count_patches(mask, min_pixels=2) == 1

    def test_tutta_la_maschera_piena_e_una_sola_patch(self) -> None:
        assert landcover.count_patches(np.ones((10, 10), dtype=bool)) == 1


class TestBlocchi:
    def test_il_raster_si_divide_in_celle_senza_perdere_pixel(self) -> None:
        array = np.arange(100, dtype=np.uint8).reshape(10, 10)
        blocks = landcover._blocks(array, 5)
        assert blocks.shape == (2, 2, 25)
        assert int(blocks.sum()) == int(array.sum())

    def test_il_primo_blocco_e_l_angolo_in_alto_a_sinistra(self) -> None:
        array = np.arange(16, dtype=np.uint8).reshape(4, 4)
        blocks = landcover._blocks(array, 2)
        assert sorted(blocks[0, 0].tolist()) == [0, 1, 4, 5]


class TestSoppressione:
    def test_i_codici_del_produttore_diventano_null(self) -> None:
        # -99997 è un codice CBS: trattarlo come numero darebbe aree negative.
        assert cbs_boundary.read_suppressed(-99997) is None
        assert cbs_boundary.read_suppressed(-99999) is None

    def test_i_valori_reali_restano(self) -> None:
        assert cbs_boundary.read_suppressed(21842) == pytest.approx(21842.0)
        assert cbs_boundary.read_suppressed(0) == pytest.approx(0.0)

    def test_valori_non_numerici_diventano_null(self) -> None:
        assert cbs_boundary.read_suppressed(None) is None
        assert cbs_boundary.read_suppressed("NEE") is None


class TestLegenda:
    def test_le_percentuali_usano_break_fissi(self) -> None:
        legend = layers.legend_for("G01", "%", [12.0, 44.0, 71.0])
        assert legend["basis"] == "fixed_percent_breaks"
        assert [stop["value"] for stop in legend["stops"]] == layers.PERCENT_BREAKS

    def test_le_altre_unita_usano_quantili_dichiarati(self) -> None:
        legend = layers.legend_for("G06", "patch/km²", [1.0, 2.0, 3.0, 10.0, 50.0])
        assert legend["basis"].startswith("quantiles")
        values = [stop["value"] for stop in legend["stops"]]
        assert values == sorted(values)

    def test_gli_stop_sono_strettamente_crescenti(self) -> None:
        # Valori tutti uguali produrrebbero break ripetuti: una scala non
        # monotona non si può interpolare.
        legend = layers.legend_for("G06", "patch/km²", [5.0, 5.0, 5.0])
        values = [stop["value"] for stop in legend["stops"]]
        assert len(values) == len(set(values))

    def test_la_legenda_dichiara_sempre_il_colore_del_mancante(self) -> None:
        legend = layers.legend_for("G03", "%", [10.0])
        assert legend["missing_color"]
        assert legend["missing_label"] == "Data not available"
        # Not applicable has its own entry and its own colour: it is not missing data.
        assert legend["not_applicable_label"] == "Not applicable (no land)"
        assert legend["not_applicable_color"] != legend["missing_color"]


class TestRecordCalcolato:
    def test_un_record_calcolato_e_proxy_e_porta_la_provenienza(self) -> None:
        record = landcover._value_record(
            city_id="rotterdam",
            area_id="city",
            indicator_id="G01",
            payload=landcover.indicator_values(
                stats(vegetation_pixels=44, land_pixels=100), patches=0
            )["G01"],
            stats=stats(vegetation_pixels=44, land_pixels=100),
            native_support="city",
            release_id="draft",
            qa_flags=[],
        )
        # Una classificazione satellitare non è un dato osservato.
        assert record["evidence_type"] == "proxy"
        assert record["source_ids"] == [landcover.SOURCE_ID]
        assert record["period"] == "2021"
        assert record["missing_reason"] is None
        assert record["native_resolution_m"] == 10.0


class TestArrotondamento:
    def test_scale_molto_diverse_restano_rappresentabili(self) -> None:
        # Regressione: il denominatore di G06 e l'area di una cella in km2,
        # dell'ordine di 0.0287. Arrotondato a un decimale diventava 0.0, e la
        # release pubblicava un denominatore zero accanto a un valore valido.
        assert landcover.round_significant(0.0287225) == pytest.approx(0.0287225)
        assert landcover.round_significant(0.028722512345) != 0.0
        assert landcover.round_significant(28700.0) == pytest.approx(28700.0)

    def test_lo_zero_resta_zero(self) -> None:
        assert landcover.round_significant(0.0) == 0.0

    def test_i_valori_negativi_non_cambiano_segno(self) -> None:
        assert landcover.round_significant(-0.0287225) < 0


class TestValidazioneCelle:
    def _cells(self, **overrides: object) -> dict:
        entry = {"v": 44.4, "c": 1.0, "n": 27700.0, "d": 62500.0, "p": 0}
        entry.update(overrides)
        return {"g250-1-1": entry}

    def test_una_serie_coerente_non_ha_errori(self) -> None:
        from moreless.quality import validate

        assert (
            validate.validate_cell_series(
                indicator_id="G01",
                unit="%",
                cells=self._cells(),
                gaps={"g250-1-2": "insufficient_coverage"},
                coverage_threshold=0.8,
            )
            == []
        )

    def test_denominatore_zero_con_un_valore_e_un_errore(self) -> None:
        from moreless.quality import validate

        errors = validate.validate_cell_series(
            indicator_id="G06",
            unit="patch/km²",
            cells=self._cells(d=0.0),
            gaps={},
            coverage_threshold=0.8,
        )
        assert any("denominatore zero" in error for error in errors)

    def test_copertura_sotto_la_soglia_non_va_pubblicata(self) -> None:
        from moreless.quality import validate

        errors = validate.validate_cell_series(
            indicator_id="G01",
            unit="%",
            cells=self._cells(c=0.4),
            gaps={},
            coverage_threshold=0.8,
        )
        assert any("sotto la soglia" in error for error in errors)

    def test_una_cella_non_puo_essere_insieme_pubblicata_e_in_lacuna(self) -> None:
        from moreless.quality import validate

        errors = validate.validate_cell_series(
            indicator_id="G01",
            unit="%",
            cells=self._cells(),
            gaps={"g250-1-1": "insufficient_coverage"},
            coverage_threshold=0.8,
        )
        assert any("pubblicate e in lacuna" in error for error in errors)

    def test_motivo_di_lacuna_non_ammesso_e_un_errore(self) -> None:
        from moreless.quality import validate

        errors = validate.validate_cell_series(
            indicator_id="G01",
            unit="%",
            cells={},
            gaps={"g250-1-1": "boh"},
            coverage_threshold=0.8,
        )
        assert any("non ammesso" in error for error in errors)
