"""Página de 3.instituciones_educativas: Disponibilidad de instituciones educativas en Yucatán.

La figura es la de figures/3/instituciones_educativas/figura.py, alimentada con la tabla oro."3.instituciones_educativas" de PostgreSQL.
"""

import importlib.util
import sys
from pathlib import Path

import dash

SUBTEMA = "instituciones_educativas"
EQUIPO = "3"
VIZ_ID = f"{EQUIPO}.{SUBTEMA}"


def _piezas():
    if "mis_viz_oro" not in sys.modules:
        spec = importlib.util.spec_from_file_location("mis_viz_oro", Path(__file__).resolve().parents[1] / "_viz_oro.py")
        modulo = importlib.util.module_from_spec(spec)
        sys.modules["mis_viz_oro"] = modulo
        spec.loader.exec_module(modulo)
    return sys.modules["mis_viz_oro"]


viz = _piezas()

dash.register_page(
    __name__,
    path="/3/instituciones_educativas",
    name="Disponibilidad de instituciones educativas en Yucatán",
    title="Disponibilidad de instituciones educativas en Yucatán · Los aluxes del Mayab",
    viz_id=VIZ_ID,
    order=302,
)

LECTURA = (
    "El municipio de Mérida se divide en celdas de unos 850 m. El área y el color de cada burbuja indican cuántas instituciones educativas hay en la celda, según el DENUE (INEGI) o el catálogo de centros de trabajo (SEP)."
)


def layout(**_):
    return viz.pagina(EQUIPO, SUBTEMA, LECTURA)
