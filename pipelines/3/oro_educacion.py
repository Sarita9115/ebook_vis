"""Equipo 3 · Oro de educación superior e instituciones educativas: plata -> oro."3.educacion_superior" y
oro."3.instituciones_educativas" (EPSG:4326). `leer(viz_id)` devuelve la tabla que recibe `figura(datos)`.
"""
from __future__ import annotations

import importlib

import pandas as pd

from . import _almacen_educacion as comun

SUBTEMAS = ["educacion_superior", "instituciones_educativas"]


def _modulos():
    return {m.VIZ_ID: m for m in (importlib.import_module(f"pipelines.3.{n}") for n in SUBTEMAS)}


def construir() -> dict:
    tablas, puntos = {}, {}
    for viz, m in _modulos().items():
        tablas[viz] = m.a_oro(lambda t: comun.leer_tabla("plata", t))
        puntos[viz] = ("lat", "lon")
    filas = comun.escribir("oro", tablas, puntos)
    print("Oro educación:", filas)
    return filas


def leer(viz_id: str) -> pd.DataFrame:
    if viz_id not in _modulos():
        raise ValueError(viz_id)
    df = comun.leer_tabla("oro", viz_id)
    if df.empty:
        raise ValueError("Tabla oro vacía " + viz_id)
    return df


if __name__ == "__main__":
    print(construir())
