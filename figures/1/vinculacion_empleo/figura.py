"""Vinculación con la industria y empleo

viz_id: 1.vinculacion_empleo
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
    return m.figura_eventos(datos, "Vinculación con la industria y empleo",
                           "Convenios y feria de estadías documentados.<br>Las fuentes no publican una tasa de empleo, salarios ni contrataciones efectivas.")
