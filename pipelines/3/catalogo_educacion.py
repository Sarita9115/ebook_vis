"""Equipo 3 · Catálogo de educación superior e instituciones educativas: publica sus filas en oro.catalogo con el estado de
validación. Solo reemplaza las filas de 3.educacion_superior y 3.instituciones_educativas."""
from __future__ import annotations

import importlib

from . import _almacen_educacion as comun

SUBTEMAS = ["educacion_superior", "instituciones_educativas"]


def publicar() -> dict:
    r = comun.publicar_catalogo_vizs([importlib.import_module(f"pipelines.3.{n}") for n in SUBTEMAS])
    print("Catálogo educación:", r)
    return r


if __name__ == "__main__":
    print(publicar())
