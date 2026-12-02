"""participacion estudiantil. Datos exclusivamente de oro publicado."""
import importlib.util
from pathlib import Path


def _diseno():
    spec = importlib.util.spec_from_file_location("e1_diseno_participacion_estudiantil", Path(__file__).parents[1] / "diseno_editorial.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def figura(datos=None):
    return _diseno().participacion(datos)


def vista(datos):
    fig = figura(datos)
    fig.update_layout(title=None, margin_t=25, paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)")
    return fig
