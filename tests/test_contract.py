"""Test del contratto dati, del catalogo e del registro fonti.

Verificano i requisiti strutturali della specifica: 11 città, 10 categorie da 7
indicatori, 770 righe di primo livello, nessun valore sintetico, nessun ID fonte
che collida con un ID indicatore, e la coerenza fra gli stati di verifica
dichiarati e gli URL effettivamente registrati.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "pipeline"))

from moreless import audit, config, records  # noqa: E402
from moreless.indicators import registry  # noqa: E402
from moreless.quality import validate  # noqa: E402

EXPECTED_CITY_IDS = [
    "rotterdam",
    "barcelona",
    "krakow",
    "sao-paulo",
    "singapore",
    "tirana",
    "skopje",
    "zagreb",
    "bogota",
    "nairobi",
    "jakarta",
]


class TestStruttura:
    def test_undici_citta_con_id_immutabili(self) -> None:
        assert config.city_ids() == EXPECTED_CITY_IDS

    def test_dieci_categorie_da_sette_indicatori(self) -> None:
        categories = config.categories()
        assert len(categories) == 10
        for category in categories:
            assert len(category["indicators"]) == 7, category["key"]

    def test_settanta_indicatori_con_id_unici(self) -> None:
        ids = [indicator.id for indicator in config.indicators()]
        assert len(ids) == 70
        assert len(set(ids)) == 70

    def test_ogni_categoria_ha_un_colore_della_palette(self) -> None:
        colors = {category["color"] for category in config.categories()}
        assert len(colors) == 10
        for color in colors:
            assert color.startswith("#") and len(color) == 7


class TestGeografia:
    def test_nessuna_citta_calcola_aree_in_gradi(self) -> None:
        # EPSG:4326 e EPSG:3857 non sono ammessi come CRS di analisi.
        for city in config.cities():
            assert city["analysis_crs"] not in {"EPSG:4326", "EPSG:3857"}

    def test_il_centro_non_e_inventato(self) -> None:
        # Il centro deve derivare dalla geometria: finché il perimetro non è
        # acquisito resta null, e il punto di etichetta è dichiarato proxy.
        for city in config.cities():
            if city["perimeter"]["official_boundary"] is None:
                assert city["center"] is None, city["id"]
                assert city["label_point"]["evidence_type"] == "proxy"
                assert city["label_point"]["provenance"] == "approximate_label_point"

    def test_perimetro_mancante_ha_un_motivo_o_un_adapter(self) -> None:
        # Un perimetro senza confine dichiarato deve o spiegare perche manca, o
        # indicare l'adapter che lo acquisisce: non puo restare ambiguo.
        for city in config.cities():
            perimeter = city["perimeter"]
            if perimeter["official_boundary"] is not None:
                continue
            if perimeter.get("acquired_by_adapter"):
                assert perimeter["missing_reason"] is None, city["id"]
            else:
                assert perimeter["missing_reason"] in records.MISSING_REASONS, city["id"]

    def test_il_confine_acquisito_non_viene_scritto_nei_config(self) -> None:
        # La versione del confine e il centroide sono dati derivati: stanno
        # nell'artefatto AOI, non in un file mantenuto a mano.
        for city in config.cities():
            assert city["perimeter"]["boundary_version"] is None, city["id"]
            assert city["center"] is None, city["id"]

    def test_griglia_dichiara_origine_e_versione(self) -> None:
        grid = config.cities_config()["grid"]
        assert grid["size_m"] == 250
        assert grid["sensitivity_size_m"] == 500
        assert grid["origin_rule"]
        assert grid["version"]


class TestRecord:
    def test_righe_di_primo_livello_sono_settecentosettanta(self) -> None:
        rows = [row for row in records.initial_records() if row["subseries"] is None]
        assert len(rows) == 770

    def test_le_sottoserie_sono_righe_aggiuntive(self) -> None:
        all_rows = records.initial_records()
        assert len(all_rows) > 770
        for indicator in config.indicators():
            if indicator.subseries:
                assert indicator.subseries_ids[0] is None

    def test_nessun_valore_sintetico(self) -> None:
        for row in records.initial_records():
            assert row["value"] is None
            assert row["evidence_type"] == "missing"
            assert row["missing_reason"] in records.MISSING_REASONS

    def test_chiavi_del_contratto_unique(self) -> None:
        records.assert_unique(records.initial_records())

    def test_i_record_passano_la_validazione(self) -> None:
        report = validate.validate_records(records.initial_records())
        assert report["invalid_records"] == 0, report["problems"][:3]

    def test_fonte_locale_di_un_altra_citta_non_e_pertinente(self) -> None:
        # L11 è una fonte di Zagabria: non deve rendere A02 fattibile a Nairobi.
        indicator = config.indicator("A02")
        zagreb = {
            entry["source_id"] for entry in records.applicable_sources(indicator, "zagreb")
        }
        nairobi = {
            entry["source_id"] for entry in records.applicable_sources(indicator, "nairobi")
        }
        assert "src-L11-zagreb-vrtici" in zagreb
        assert "src-L11-zagreb-vrtici" not in nairobi

    def test_indicatore_dichiarato_mancante_resta_mancante(self) -> None:
        # H06 (EPC) e C05 (ombra) sono M per limite metodologico, in ogni città.
        for indicator_id in ("H06", "C05", "C06", "F03", "G07", "R04", "S06"):
            indicator = config.indicator(indicator_id)
            assert indicator.evidence_default == "M"
            for city_id in config.city_ids():
                assert (
                    records.infer_missing_reason(indicator, city_id)
                    == indicator.default_missing_reason
                )


class TestValidazione:
    def _record(self, **overrides: object) -> dict:
        base = records.missing_record(
            city_id="zagreb",
            indicator=config.indicator("G01"),
            subseries=None,
        )
        base.update(overrides)
        return base

    def test_valore_senza_motivo_di_lacuna_e_valido(self) -> None:
        row = self._record(
            value=31.4,
            evidence_type="proxy",
            missing_reason=None,
            coverage_fraction=0.97,
        )
        assert validate.invariant_errors(row) == []

    def test_mancante_con_valore_e_un_errore(self) -> None:
        row = self._record(value=0)
        assert any("valore non nullo" in error for error in validate.invariant_errors(row))

    def test_zero_senza_copertura_dichiarata_e_un_errore(self) -> None:
        row = self._record(value=0, evidence_type="proxy", missing_reason=None)
        assert any("zero richiede" in error for error in validate.invariant_errors(row))

    def test_percentuale_fuori_limite_e_un_errore(self) -> None:
        row = self._record(
            value=140.0,
            evidence_type="proxy",
            missing_reason=None,
            coverage_fraction=1.0,
        )
        assert any("percentuale fuori" in error for error in validate.invariant_errors(row))

    def test_osservato_su_routing_e_un_errore(self) -> None:
        row = self._record(
            value=42.0,
            evidence_type="observed",
            missing_reason=None,
            coverage_fraction=1.0,
            aggregation_method="network_routing_population_weighted",
        )
        assert any("routing" in error for error in validate.invariant_errors(row))

    def test_copertura_fuori_intervallo_e_un_errore(self) -> None:
        row = self._record(
            value=10.0, evidence_type="proxy", missing_reason=None, coverage_fraction=1.4
        )
        assert any("coverage_fraction" in error for error in validate.invariant_errors(row))


class TestFonti:
    def test_gli_id_fonte_sono_prefissati(self) -> None:
        # Senza prefisso, la fonte G02 (WorldCover) collidirebbe con
        # l'indicatore G02 (copertura arborea).
        indicator_ids = {indicator.id for indicator in config.indicators()}
        for source in config.sources():
            assert source["source_id"].startswith("src-")
            assert source["source_id"] not in indicator_ids

    def test_ogni_fonte_citata_esiste_nel_registro(self) -> None:
        known = {source["source_id"] for source in config.sources()}
        for indicator in config.indicators():
            for source_id in indicator.sources:
                assert source_id in known, f"{indicator.id} cita {source_id}"

    def test_fonti_con_accesso_bloccato_non_hanno_risorsa_promessa(self) -> None:
        for source in config.sources():
            if source["verification_status"] == "I":
                assert audit.acquisition_status(source) in {
                    "identified_not_resolved",
                    "identified_access_blocked",
                }

    def test_ogni_fonte_dichiara_licenza_e_stato(self) -> None:
        for source in config.sources():
            assert source.get("license")
            assert source.get("license_status") in {"V", "R", "L", "I", "N"}

    def test_matrice_di_fattibilita_copre_citta_e_categorie(self) -> None:
        matrix = config.feasibility_config()["matrix"]
        keys = {category["key"] for category in config.categories()}
        assert set(matrix) == set(config.city_ids())
        for city_id, row in matrix.items():
            assert set(row) == keys, city_id


class TestRegistroCalcolo:
    # Indicatori calcolati dalla Fase 2: copertura del suolo da WorldCover.
    LANDCOVER = ["G01", "G02", "G03", "G06"]

    def test_solo_gli_indicatori_di_copertura_sono_dichiarati(self) -> None:
        # Aggiungere una funzione di calcolo richiede di aggiornare questo
        # elenco insieme ai test di qualità del nuovo indicatore.
        assert registry.declared() == self.LANDCOVER

    def test_gli_altri_sessantasei_restano_non_calcolabili(self) -> None:
        pending = registry.pending()
        assert len(pending) == 70 - len(self.LANDCOVER)
        assert not set(pending) & set(self.LANDCOVER)

    def test_gli_indicatori_dello_stesso_bundle_condividono_una_lettura(self) -> None:
        # Separarli costringerebbe a riproiettare gli stessi pixel quattro volte.
        grouped = registry.bundles_for(self.LANDCOVER)
        assert grouped == {"landcover": self.LANDCOVER}

    def test_un_indicatore_non_dichiarato_non_ha_bundle(self) -> None:
        assert registry.bundle_name("M01") is None
        assert registry.bundles_for(["M01", "H06"]) == {}

    def test_registrare_un_id_inesistente_solleva(self) -> None:
        with pytest.raises(KeyError):
            registry.register("Z99")(lambda **_: [])


class TestProfiliAccessibilita:
    def test_il_profilo_wheelchair_richiede_revisione_esperta(self) -> None:
        profiles = {
            profile["id"]: profile
            for profile in config.accessibility_config()["profiles"]
        }
        assert profiles["wheelchair"]["status"] == "draft_requires_expert_review"
        assert profiles["wheelchair"]["requires_audit"] is True
        # Nessuna velocità assunta per il profilo wheelchair.
        assert profiles["wheelchair"]["speed_kmh"] is None

    def test_lo_scenario_stretto_esclude_gli_ignoti_il_permissivo_li_include(self) -> None:
        profiles = {
            profile["id"]: profile
            for profile in config.accessibility_config()["profiles"]
        }
        scenarios = profiles["wheelchair"]["scenarios"]
        assert "unknown" in scenarios["strict"]["exclude"]
        assert "unknown" in scenarios["permissive"]["include"]
        # In nessuno dei due scenari un non conforme diventa raggiungibile.
        assert "non_compliant" in scenarios["permissive"]["exclude"]

    def test_il_profilo_per_persone_cieche_non_riusa_quello_wheelchair(self) -> None:
        profiles = {
            profile["id"]: profile
            for profile in config.accessibility_config()["profiles"]
        }
        assert set(profiles["blind_low_vision"]["attributes_required"]) == {
            "tactile_paving",
            "traffic_signals:sound",
        }
