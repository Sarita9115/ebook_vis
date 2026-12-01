"""Página de 3.educacion_superior: Evolución de la población con educación superior.

La figura es la de figures/3/educacion_superior/figura.py, alimentada con la tabla oro."3.educacion_superior" de PostgreSQL.
"""

import importlib.util
import sys
from pathlib import Path

import dash

SUBTEMA = "educacion_superior"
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
    path="/3/educacion_superior",
    name="Evolución de la población con educación superior",
    title="Evolución de la población con educación superior · Los aluxes del Mayab",
    viz_id=VIZ_ID,
    order=301,
)

LECTURA = (
    "Cada burbuja son las personas que concluyeron estudios superiores (egresados) en el municipio en 2024-2025, según la SEP. Las barras comparan, por entidad, egresados y titulados de ese ciclo con los egresados del Anuario ANUIES 2025-2026; son bases con cobertura distinta y no forman una serie continua. La matrícula no se usa como medida: solo aparece como contexto."
)


def layout(**_):
    return viz.pagina(EQUIPO, SUBTEMA, LECTURA)
