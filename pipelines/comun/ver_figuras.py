"""Dibuja las figuras de tus visualizaciones leyendo la tabla de oro de PostgreSQL.

Primero corre los procesos de Airflow (equipo_1 y equipo_3) para que existan las tablas de oro. Después:

    python -m pipelines.comun.ver_figuras              # las 4 figuras, se abren en el navegador
    python -m pipelines.comun.ver_figuras --sin-abrir  # solo guarda los HTML en previews_html/

La conexión sale de .env (POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_DB; el puerto 5432 está publicado por docker compose).
Los mapas necesitan internet para el mapa base.
"""

from __future__ import annotations

import argparse
import importlib.util
import webbrowser

from . import bd, config

VIZ = ["1.movilidad_internacional", "1.participacion_estudiantil", "3.educacion_superior", "3.instituciones_educativas"]


def cargar_figura(viz_id: str):
    equipo, subtema = viz_id.split(".", 1)
    ruta = config.RAIZ / "figures" / equipo / subtema / "figura.py"
    spec = importlib.util.spec_from_file_location(f"figura_{equipo}_{subtema}", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo.figura


def main(abrir: bool = True) -> None:
    salida = config.RAIZ / "previews_html"
    salida.mkdir(exist_ok=True)
    for viz in VIZ:
        fig = cargar_figura(viz)(bd.leer_oro(viz))
        destino = salida / f"{viz.split('.', 1)[1]}.html"
        fig.write_html(destino, include_plotlyjs="cdn")
        print("listo:", destino)
        if abrir:
            webbrowser.open(destino.as_uri())


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sin-abrir", action="store_true")
    main(not ap.parse_args().sin_abrir)
