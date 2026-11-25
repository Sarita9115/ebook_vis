"""Carga inicial al bronce: sube a MinIO los archivos crudos de un equipo.

Es el paso de «Producción toma los archivos de la carpeta de Drive y los deposita en el prefijo del equipo».
No tiene rutas fijas: tú indicas la carpeta de origen y el script busca ahí, en cualquier subcarpeta,
cada archivo que declaran los módulos del equipo en ARCHIVOS.

    python -m pipelines.comun.cargar_bronce --equipo 3 --origen RUTA/A/LA/CARPETA
    python -m pipelines.comun.cargar_bronce --equipo 3 --origen RUTA --fecha 2026-11-11
"""

from __future__ import annotations

import argparse
from pathlib import Path

from . import bronce, config, proceso


def buscar(origen: Path, nombre: str) -> Path | None:
    for p in origen.rglob("*"):
        if p.is_file() and p.name == nombre:
            return p
    return None


def cargar(equipo: int, origen: Path, fecha: str | None = None) -> list[str]:
    c = bronce.cliente()
    fecha = fecha or bronce.hoy()
    subidos, faltan = [], []
    for m in proceso.modulos(equipo):
        for a in getattr(m, "ARCHIVOS", []):
            ruta = buscar(origen, a["archivo"])
            if ruta is None:
                faltan.append(a["archivo"])
                continue
            bucket = config.BUCKET_RESTRINGIDO if a["restringido"] else config.BUCKET_BRONCE
            clave = bronce.prefijo(equipo, a["dataset"], fecha) + a["archivo"]
            bronce.subir_bytes(c, bucket, clave, ruta.read_bytes())
            subidos.append(f"{bucket}/{clave}")
    if faltan:
        print("No encontré en la carpeta de origen:", ", ".join(faltan))
    for s in subidos:
        print("subido:", s)
    return subidos


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--equipo", type=int, required=True)
    ap.add_argument("--origen", type=Path, required=True, help="carpeta donde están los archivos descargados")
    ap.add_argument("--fecha", help="fecha de obtención AAAA-MM-DD (por omisión, hoy)")
    args = ap.parse_args()
    cargar(args.equipo, args.origen, args.fecha)
