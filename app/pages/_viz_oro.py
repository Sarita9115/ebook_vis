"""Piezas comunes de las páginas de 1.movilidad_internacional, 1.participacion_estudiantil,
3.educacion_superior y 3.instituciones_educativas.

Dash no registra este archivo como página porque empieza con "_".

- Lee la tabla de oro de la visualización solo de PostgreSQL (esquema `oro`, tabla con el nombre del viz_id), con `leer(viz_id)` del
  módulo oro de su equipo (pipelines/1/oro.py y pipelines/3/oro_educacion.py).
  Si la base no contesta o la tabla no existe, la página lo dice con todas sus letras; no hay datos de respaldo.
- Importa `figura(datos)` desde figures/{equipo}/{subtema}/figura.py, sin redibujarla.
- Muestra la ficha con fuentes, fecha de obtención y responsable, que salen de la misma tabla de oro.
"""

from __future__ import annotations

import importlib
import importlib.util
import logging
import sys
import time
from pathlib import Path

from dash import dcc, html

RAIZ = Path(__file__).resolve().parents[2]
REFRESCO_S = 300
log = logging.getLogger("mis_viz")
_cache: dict[str, tuple[float, object]] = {}
LECTORES = {"1": "pipelines.1.oro", "3": "pipelines.3.oro_educacion"}

try:
    from app.recorrido import ficha as _ficha
except ImportError:  # python app/app.py pone app/ en el path
    from recorrido import ficha as _ficha

CONFIG = {"displaylogo": False, "responsive": True, "modeBarButtonsToRemove": ["select2d", "lasso2d"],
          "toImageButtonOptions": {"format": "png", "scale": 2}}


def _figura(equipo: str, subtema: str):
    ruta = RAIZ / "figures" / equipo / subtema / "figura.py"
    spec = importlib.util.spec_from_file_location(f"figura_{equipo}_{subtema}", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo.figura


def cargar(equipo: str, subtema: str):
    """(figura, ficha, error). Guarda el resultado 5 minutos para no consultar la base en cada clic."""
    viz_id = f"{equipo}.{subtema}"
    previo = _cache.get(viz_id)
    if previo and time.time() - previo[0] < REFRESCO_S:
        return previo[1]
    try:
        if str(RAIZ) not in sys.path:
            sys.path.insert(0, str(RAIZ))
        # Cada equipo lee su oro con su propio módulo de pipelines (arquitectura: oro.leer(viz_id)).
        leer = importlib.import_module(LECTORES[equipo]).leer
        datos = leer(viz_id)
        if datos.empty:
            raise LookupError(f'oro."{viz_id}" existe pero no tiene filas.')
        primera = datos.iloc[0]
        meta = {k: str(primera.get(k, "")) for k in ("fuente_primaria", "fuente_secundaria", "fecha_obtencion", "responsable")}
        resultado = (_figura(equipo, subtema)(datos), meta, None)
    except Exception as exc:  # noqa: BLE001 - la página explica qué falló
        log.error("No se pudo leer oro.%s: %s", viz_id, exc)
        resultado = (None, None, f'No se pudo leer oro."{viz_id}": {exc}. Corre antes el DAG del equipo {equipo} en Airflow.')
    if resultado[2] is None:
        _cache[viz_id] = (time.time(), resultado)
    return resultado


def pagina(equipo: str, subtema: str, lectura: str):
    capitulo, numero, titulo = _ficha(equipo, subtema)
    figura, meta, error = cargar(equipo, subtema)
    cuerpo = [html.P(error, style={"color": "#8a1c1c"})] if error else [
        dcc.Graph(figure=figura, config=CONFIG, style={"height": f"{int(figura.layout.height or 640)}px"}),
        html.Div(style={"marginTop": "16px"}, children=[
            html.P(lectura),
            html.P([html.Strong("Fuente primaria: "), meta["fuente_primaria"]]),
            html.P([html.Strong("Fuente secundaria: "), meta["fuente_secundaria"]]),
            html.P([html.Strong("Fecha de obtención: "), meta["fecha_obtencion"], " · ", html.Strong("Responsable: "), meta["responsable"]]),
        ]),
    ]
    return html.Div(className="indice", children=[
        html.Div(style={"maxWidth": "1200px", "margin": "0 auto", "padding": "24px"}, children=[
            html.A("Volver al recorrido", href="/"),
            html.P(f"{capitulo['orden']} · {capitulo['titulo']}" if capitulo else "", className="kicker"),
            html.H1(f"{numero}. {titulo}" if capitulo else subtema),
            *cuerpo,
        ]),
    ])
