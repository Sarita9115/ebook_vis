"""Equipo 3 · Validación de educación superior e instituciones educativas contra catalog/catalog.csv.
Guarda el resultado en plata."3.validacion_educacion" y falla si una regla de rechazo no se cumple."""
from __future__ import annotations

import importlib

from . import _almacen_educacion as comun

SUBTEMAS = ["educacion_superior", "instituciones_educativas"]


def validar() -> dict:
    df = comun.validar_vizs([importlib.import_module(f"pipelines.3.{n}") for n in SUBTEMAS])
    return {"reglas": len(df), "advertencias": int(((~df.ok) & (df.severidad == "advertencia")).sum())}


if __name__ == "__main__":
    print(validar())
