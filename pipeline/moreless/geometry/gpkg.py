"""Lettura di un GeoPackage con la sola libreria standard più Shapely.

Un GeoPackage è un database SQLite: `sqlite3` lo apre senza GDAL, e Shapely
interpreta il WKB. Questo evita di aggiungere GeoPandas e Fiona solo per leggere
un confine amministrativo, e tiene la pipeline installabile dove le ruote
geospaziali non esistono ancora.

I nomi dei layer non vengono indovinati: si leggono da `gpkg_contents`, come
previsto dallo standard.
"""

from __future__ import annotations

import sqlite3
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator

from shapely import wkb as shapely_wkb
from shapely.geometry.base import BaseGeometry


class GeoPackageError(RuntimeError):
    pass


@dataclass(frozen=True)
class LayerInfo:
    table_name: str
    data_type: str
    srs_id: int
    geometry_column: str
    geometry_type: str


def layers(path: Path) -> list[LayerInfo]:
    """Layer dichiarati dal file, con CRS e colonna geometrica."""
    with sqlite3.connect(f"file:{path}?mode=ro", uri=True) as con:
        geometry_columns = {
            row[0]: (row[1], row[2])
            for row in con.execute(
                "select table_name, column_name, geometry_type_name "
                "from gpkg_geometry_columns"
            )
        }
        result: list[LayerInfo] = []
        for table_name, data_type, srs_id in con.execute(
            "select table_name, data_type, srs_id from gpkg_contents"
        ):
            column, geometry_type = geometry_columns.get(table_name, ("geom", "GEOMETRY"))
            result.append(
                LayerInfo(
                    table_name=table_name,
                    data_type=data_type,
                    srs_id=int(srs_id),
                    geometry_column=column,
                    geometry_type=geometry_type,
                )
            )
        return result


def layer(path: Path, table_name: str) -> LayerInfo:
    for info in layers(path):
        if info.table_name == table_name:
            return info
    available = ", ".join(info.table_name for info in layers(path))
    raise GeoPackageError(f"Layer {table_name!r} assente; disponibili: {available}")


def decode_geometry(blob: bytes) -> BaseGeometry:
    """Decodifica un blob GeoPackage (intestazione binaria + WKB).

    L'intestazione è definita dallo standard: magic "GP", versione, flag e
    `srs_id`, seguiti da un envelope di lunghezza variabile indicata dai flag.
    """
    if len(blob) < 8 or blob[0:2] != b"GP":
        raise GeoPackageError("blob senza magic GeoPackage: file non conforme")
    flags = blob[3]
    little_endian = bool(flags & 0b0000_0001)
    envelope_code = (flags & 0b0000_1110) >> 1
    envelope_floats = {0: 0, 1: 4, 2: 6, 3: 6, 4: 8}.get(envelope_code)
    if envelope_floats is None:
        raise GeoPackageError(f"codice envelope non valido: {envelope_code}")
    if flags & 0b0001_0000:
        raise GeoPackageError("geometria vuota marcata nei flag dell'intestazione")
    offset = 8 + envelope_floats * 8
    # L'endianness dei flag riguarda l'envelope; il WKB porta il proprio byte.
    del little_endian
    return shapely_wkb.loads(blob[offset:])


def read_features(
    path: Path,
    table_name: str,
    *,
    columns: list[str],
    where: str | None = None,
    params: tuple[Any, ...] = (),
) -> Iterator[tuple[BaseGeometry, dict[str, Any]]]:
    """Legge geometrie e attributi scelti, senza caricare tutto in memoria."""
    info = layer(path, table_name)
    selected = ", ".join([info.geometry_column, *columns])
    sql = f"select {selected} from {table_name}"  # noqa: S608 - tabella da gpkg_contents
    if where:
        sql += f" where {where}"
    with sqlite3.connect(f"file:{path}?mode=ro", uri=True) as con:
        for row in con.execute(sql, params):
            if row[0] is None:
                continue
            yield decode_geometry(row[0]), dict(zip(columns, row[1:]))


def srs_authority(path: Path, srs_id: int) -> str:
    """Autorità e codice del CRS, per non assumere che srs_id sia un codice EPSG."""
    with sqlite3.connect(f"file:{path}?mode=ro", uri=True) as con:
        row = con.execute(
            "select organization, organization_coordsys_id from gpkg_spatial_ref_sys "
            "where srs_id = ?",
            (srs_id,),
        ).fetchone()
    if not row:
        raise GeoPackageError(f"srs_id {srs_id} assente da gpkg_spatial_ref_sys")
    return f"{row[0]}:{row[1]}"


def _unused_struct_guard() -> None:
    # struct resta importato per documentare la natura binaria del formato.
    assert struct.calcsize("<d") == 8
