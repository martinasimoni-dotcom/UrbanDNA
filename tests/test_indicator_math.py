"""Test matematici richiesti dai criteri di accettazione (§7).

Coprono: percentuali nei limiti, NoData distinto da zero, somma dei conteggi
conservata, conversione LST, denominatore zero, medie pesate, soglie ed estremi.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))

from moreless.indicators import math as mm  # noqa: E402


class TestDenominatori:
    def test_denominatore_zero_produce_none_non_zero(self) -> None:
        assert mm.safe_ratio(5, 0) is None
        assert mm.safe_percentage(5, 0) is None

    def test_denominatore_sconosciuto_produce_none(self) -> None:
        assert mm.safe_ratio(5, None) is None
        assert mm.safe_percentage(None, 10) is None

    def test_numeratore_zero_resta_zero(self) -> None:
        # Un numeratore nullo misurato è un valore legittimo, non una lacuna.
        assert mm.safe_percentage(0, 10) == 0.0


class TestPercentuali:
    def test_aggregazione_non_e_media_delle_percentuali(self) -> None:
        # Due celle: 1/100 e 9/10. La media delle percentuali darebbe 45.5%,
        # l'aggregazione corretta dà 10/110 = 9.09%.
        aggregated = mm.aggregate_percentage([1, 9], [100, 10])
        assert aggregated is not None
        assert math.isclose(aggregated, 1000 / 110)

    def test_coppie_sconosciute_escluse_da_entrambe_le_somme(self) -> None:
        assert mm.aggregate_percentage([1, None], [100, 10]) == 1.0

    def test_tutto_sconosciuto_produce_none(self) -> None:
        assert mm.aggregate_percentage([None, None], [None, 10]) is None

    def test_percentuale_resta_nei_limiti(self) -> None:
        value = mm.aggregate_percentage([3, 7], [3, 7])
        assert value == 100.0
        assert 0.0 <= value <= 100.0

    def test_lunghezze_incoerenti_sollevano(self) -> None:
        with pytest.raises(ValueError):
            mm.aggregate_percentage([1], [1, 2])


class TestMediePesate:
    def test_media_pesata_ignora_le_coppie_sconosciute(self) -> None:
        assert mm.weighted_mean([10, None, 20], [1, 5, 1]) == 15.0

    def test_peso_totale_nullo_produce_none(self) -> None:
        assert mm.weighted_mean([10, 20], [0, 0]) is None

    def test_peso_negativo_solleva(self) -> None:
        with pytest.raises(ValueError):
            mm.weighted_mean([10], [-1])


class TestLst:
    def test_conversione_usgs(self) -> None:
        # Valori della conversione del produttore: DN × 0.00341802 + 149 − 273.15
        assert mm.lst_celsius(0) == pytest.approx(149.0 - 273.15)
        assert mm.lst_celsius(44000) == pytest.approx(44000 * 0.00341802 + 149 - 273.15)

    def test_nodata_non_diventa_zero_gradi(self) -> None:
        assert mm.lst_celsius(None) is None

    def test_mediana_dei_passaggi_validi_ignora_i_mascherati(self) -> None:
        assert mm.median([mm.lst_celsius(44000), None, mm.lst_celsius(45000)]) is not None
        assert mm.median([None, None]) is None


class TestPercentili:
    def test_percentile_su_estremi(self) -> None:
        values = [1.0, 2.0, 3.0, 4.0]
        assert mm.percentile(values, 0) == 1.0
        assert mm.percentile(values, 100) == 4.0
        assert mm.percentile(values, 50) == pytest.approx(2.5)

    def test_percentile_di_un_solo_valore(self) -> None:
        assert mm.percentile([7.0], 90) == 7.0

    def test_percentile_di_lista_vuota_o_sconosciuta(self) -> None:
        assert mm.percentile([], 50) is None
        assert mm.percentile([None, None], 90) is None

    def test_q_fuori_intervallo_solleva(self) -> None:
        with pytest.raises(ValueError):
            mm.percentile([1.0], 101)


class TestDiversita:
    def test_classi_equiprobabili_danno_uno(self) -> None:
        assert mm.shannon_evenness([5, 5, 5, 5]) == pytest.approx(1.0)

    def test_una_sola_classe_non_ha_denominatore(self) -> None:
        # ln K con K=1 è zero: il risultato è None, non zero.
        assert mm.shannon_evenness([10]) is None
        assert mm.shannon_evenness([10, 0, 0]) is None

    def test_totale_nullo_produce_none(self) -> None:
        assert mm.shannon_evenness([0, 0]) is None


class TestCompattezza:
    def test_cerchio_vale_uno(self) -> None:
        radius = 10.0
        area = math.pi * radius**2
        perimeter = 2 * math.pi * radius
        assert mm.compactness(area, perimeter) == pytest.approx(1.0)

    def test_quadrato_e_minore_di_uno(self) -> None:
        value = mm.compactness(100.0, 40.0)
        assert value is not None and value < 1.0

    def test_perimetro_zero_produce_none(self) -> None:
        assert mm.compactness(100.0, 0.0) is None


class TestAccesso:
    def test_quota_pesata_per_popolazione(self) -> None:
        assert mm.access_share([100, 300], [True, False]) == 25.0

    def test_ignoto_non_diventa_si_ne_no(self) -> None:
        # L'origine con stato sconosciuto esce da numeratore e denominatore:
        # 100/(100+100) = 50%, non 33% e non 66%.
        assert mm.access_share([100, 100, 500], [True, False, None]) == 50.0

    def test_popolazione_nulla_produce_none(self) -> None:
        assert mm.access_share([0, 0], [True, False]) is None

    def test_tutte_le_origini_sconosciute_producono_none(self) -> None:
        assert mm.access_share([100, 200], [None, None]) is None

    def test_scenario_stretto_non_supera_il_permissivo(self) -> None:
        population = [100, 100, 100]
        strict = mm.access_share(population, [True, False, False])
        permissive = mm.access_share(population, [True, True, False])
        assert strict is not None and permissive is not None
        assert strict <= permissive


class TestNormalizzazione:
    def test_clip_agli_estremi(self) -> None:
        assert mm.robust_normalise(-5, 0, 10) == 0.0
        assert mm.robust_normalise(15, 0, 10) == 1.0
        assert mm.robust_normalise(5, 0, 10) == 0.5

    def test_variabile_costante_non_ammette_classifica(self) -> None:
        assert mm.robust_normalise(5, 5, 5) is None

    def test_quantili_sconosciuti_producono_none(self) -> None:
        assert mm.robust_normalise(5, None, 10) is None


class TestConservazioneConteggi:
    def test_somma_dei_conteggi_conservata_nell_aggregazione(self) -> None:
        counts = [12, 0, 7, 31]
        assert sum(counts) == 50
        value = mm.aggregate_percentage(counts, [100] * len(counts))
        assert value == pytest.approx(50 / 400 * 100)
