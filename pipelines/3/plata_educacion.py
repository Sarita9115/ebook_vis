"""Equipo 3 · Plata de educación superior e instituciones educativas: bronce (MinIO) -> PostgreSQL, esquema `plata`.

Crea plata."3.sep_educacion_superior_escuelas", plata."3.anuies_anuario_entidad", plata."3.ref_municipios_peninsula",
plata."3.denue_servicios_educativos_yucatan" y plata."3.sep_centros_trabajo_yucatan" (con `geom`, EPSG:32616). Solo reemplaza
esas tablas; las de los demás subtemas del equipo no se tocan.
"""
from __future__ import annotations

import importlib

from . import _almacen_educacion as comun

SUBTEMAS = ["educacion_superior", "instituciones_educativas"]


def construir() -> dict:
    tablas, puntos = {}, {}
    for n in SUBTEMAS:
        for nombre, (df, pts) in importlib.import_module(f"pipelines.3.{n}").a_plata().items():
            tablas[nombre] = df
            if pts:
                puntos[nombre] = pts
    filas = comun.escribir("plata", tablas, puntos)
    print("Plata educación:", filas)
    return filas


if __name__ == "__main__":
    print(construir())
