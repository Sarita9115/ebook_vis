"""Investigación e innovación aplicada

viz_id: 1.investigacion_aplicada
El formato de fuentes agrupa los enlaces de este equipo en siete títulos.
Esta carpeta sigue el título del relato y no abre una carpeta extra.
"""

import importlib.util
from pathlib import Path
import plotly.graph_objects as go


def figura(datos) -> go.Figure:
    """Construye la figura de Plotly a partir de la tabla de oro."""
    spec = importlib.util.spec_from_file_location("cronologia_upy", Path(__file__).parents[1] / "cronologia.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.figura_eventos(datos, "Investigación e innovación aplicada",
                           "Hitos documentados de laboratorios y colaboración.<br>Los anuncios de centros no acreditan su conclusión ni un total de proyectos ejecutados.")
