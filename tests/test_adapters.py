"""Test degli adapter.

Le fixture sintetiche di questo file esistono SOLO per i test, come richiesto
dalla specifica: non entrano in nessuna release e non vengono mai promosse a
dati. Servono a verificare che un file malformato produca una lacuna dichiarata
invece di un valore plausibile.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "pipeline"))

from moreless.adapters import base, worldcover, zagreb_zet  # noqa: E402


class TestWorldCoverTile:
    def test_nome_tile_emisfero_nord_est(self) -> None:
        # Rotterdam ricade nella tile 3°×3° con angolo a N51 E003.
        assert worldcover.tile_name(4.48, 51.92) == "N51E003"

    def test_nome_tile_emisfero_sud_ovest(self) -> None:
        # São Paulo: latitudine negativa, longitudine negativa.
        assert worldcover.tile_name(-46.63, -23.55) == "S24W048"

    def test_bbox_a_cavallo_di_due_tile(self) -> None:
        tiles = worldcover.tiles_for_bbox((2.9, 51.9, 3.1, 52.0))
        assert tiles == ["N51E000", "N51E003"]

    def test_bbox_non_valido_solleva(self) -> None:
        with pytest.raises(ValueError):
            worldcover.tiles_for_bbox((10.0, 10.0, 9.0, 11.0))

    def test_senza_aoi_dichiara_la_lacuna_invece_di_scaricare(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # Una cartella AOI vuota: nessuna città ha un perimetro. Il test non dipende
        # dai perimetri realmente acquisiti, che cambiano e che farebbero scaricare.
        from moreless.geometry import aoi as aoi_module

        monkeypatch.setattr(aoi_module, "AOI_DIR", tmp_path / "aoi")
        with pytest.raises(base.GapError) as error:
            worldcover.acquire("nairobi")
        assert error.value.reason == "incompatible_geography"
        assert "bounding box" in error.value.detail

    def test_il_nome_del_file_non_si_costruisce_per_convenzione(self) -> None:
        # Una tile fuori dal listing non produce un URL plausibile.
        from moreless.adapters.worldcover import _parse_listing

        found, token = _parse_listing(
            "<ListBucketResult><Contents><Key>"
            "v200/2021/map/ESA_WorldCover_10m_2021_v200_N51E003_Map.tif"
            "</Key></Contents><IsTruncated>false</IsTruncated></ListBucketResult>"
        )
        assert set(found) == {"N51E003"}
        assert found["N51E003"]["key"] == (
            "v200/2021/map/ESA_WorldCover_10m_2021_v200_N51E003_Map.tif"
        )
        assert token is None

    def test_il_listing_troncato_porta_un_token_di_continuazione(self) -> None:
        from moreless.adapters.worldcover import _parse_listing

        _, token = _parse_listing(
            "<ListBucketResult><IsTruncated>true</IsTruncated>"
            "<NextContinuationToken>abc123</NextContinuationToken></ListBucketResult>"
        )
        assert token == "abc123"

    def test_le_classi_vegetali_includono_i_coltivi(self) -> None:
        # G01 include la classe 40 Cropland: va dichiarato, non nascosto.
        assert 40 in worldcover.VEGETATION_CLASSES
        assert worldcover.CLASSES[40] == "Cropland"
        # La classe built-up non è una misura di impermeabilità (G07).
        assert worldcover.BUILT_UP_CLASS not in worldcover.VEGETATION_CLASSES


class TestZagrebValidazione:
    def _collection(self, features: list[dict]) -> dict:
        return {"type": "FeatureCollection", "features": features}

    def _point(self, lon: float, lat: float) -> dict:
        return {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [lon, lat]},
            "properties": {},
        }

    def test_fermate_valide_alimentano_solo_t01(self) -> None:
        report = zagreb_zet.validate(
            self._collection([self._point(15.98, 45.81), self._point(16.0, 45.79)])
        )
        assert report["points_valid"] == 2
        assert report["points_outside_expected_window"] == 0
        assert report["feeds_indicators"] == ["T01"]

    def test_coordinate_invertite_vengono_segnalate_non_corrette(self) -> None:
        report = zagreb_zet.validate(self._collection([self._point(45.81, 15.98)]))
        assert report["points_outside_expected_window"] == 1
        # Il dato non viene riscritto: l'anomalia resta registrata.
        assert report["points_valid"] == 1

    def test_geometria_assente_abbassa_la_quota_nota(self) -> None:
        report = zagreb_zet.validate(
            self._collection(
                [
                    self._point(15.98, 45.81),
                    {"type": "Feature", "geometry": None, "properties": {}},
                ]
            )
        )
        assert report["features_without_point_geometry"] == 1
        assert report["known_fraction_geometry"] == 0.5

    def test_collezione_vuota_e_una_lacuna_non_uno_zero(self) -> None:
        with pytest.raises(base.GapError) as error:
            zagreb_zet.validate(self._collection([]))
        assert error.value.reason == "insufficient_coverage"

    def test_file_che_non_e_una_feature_collection(self) -> None:
        with pytest.raises(base.GapError) as error:
            zagreb_zet.validate({"type": "Topology"})
        assert error.value.reason == "download_failed"


class TestFetch:
    def test_pagina_html_riconosciuta_come_non_dato(self) -> None:
        assert base.looks_like_html(b"<!DOCTYPE html>\n<html><body>404")
        assert base.looks_like_html(b"  <html>")
        assert not base.looks_like_html(b'{"type": "FeatureCollection"}')
        assert not base.looks_like_html(b"city_id,value\nzagreb,")

    def test_risorsa_non_risolta_non_viene_indovinata(self) -> None:
        # src-L12 è un portale con timeout: nessuna resource_url registrata.
        with pytest.raises(base.GapError) as error:
            base.fetch("src-L12-dadep-espacio-publico")
        assert error.value.reason == "not_sourced"

    def test_prefisso_s3_richiede_un_client_dedicato(self) -> None:
        with pytest.raises(base.GapError) as error:
            base.fetch("src-G02-worldcover")
        assert error.value.reason == "not_sourced"
        assert "S3" in error.value.detail

    def test_fonte_autenticata_senza_credenziali_non_viene_aggirata(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv("MORELESS_SRC_G06_ERA5_LAND_TOKEN", raising=False)
        with pytest.raises(base.GapError) as error:
            base.fetch("src-G06-era5-land")
        # ERA5 non ha resource_url: la lacuna arriva prima, e va bene così —
        # in nessun caso la pipeline tenta un accesso non autorizzato.
        assert error.value.reason in {"not_sourced", "license_pending"}

    def test_pdf_con_redistribuzione_limitata_non_viene_ripubblicato(self) -> None:
        # L08 (INSTAT) dichiara una restrizione di riproduzione nel PDF.
        with pytest.raises(base.GapError) as error:
            base.fetch("src-L08-instat-cens-2023")
        assert error.value.reason in {"license_pending", "download_failed"}
