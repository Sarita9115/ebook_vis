"""Las ocho vistas de UPY leen únicamente oro publicado por el DAG."""
import importlib.util
from pathlib import Path
import dash
from dash import html
from sqlalchemy.exc import SQLAlchemyError
try:
    from app.recorrido import ficha
except ImportError:
    from recorrido import ficha

RAIZ = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("equipo1_lectura_web", RAIZ / "pipelines/1/lectura.py")
lectura = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lectura)

dash.register_page(__name__, path_template="/1/<slug>", name="Memoria UPY", title="Memoria UPY", order=60)

def layout(slug=None, **_):
    if slug not in lectura.fuentes.SUBTEMAS:
        return html.Div([html.A("Volver al recorrido", href="/"), html.H1("Subtema no encontrado")], className="indice")
    titulo = ficha("1", slug)[2]
    try:
        datos, catalogo, control = lectura.leer(slug)
        if slug in ("trayectoria_estudiantil", "financiamiento_infraestructura"):
            spec_paneles = importlib.util.spec_from_file_location(
                "equipo1_paneles_web", RAIZ / "app/historias/equipo1_paneles.py")
            paneles = importlib.util.module_from_spec(spec_paneles)
            spec_paneles.loader.exec_module(paneles)
            return paneles.pagina(slug, datos, catalogo, control)
        spec_estaciones = importlib.util.spec_from_file_location(
            "equipo1_estaciones_web", RAIZ / "app/historias/equipo1_estaciones.py")
        estaciones = importlib.util.module_from_spec(spec_estaciones)
        spec_estaciones.loader.exec_module(estaciones)
        return estaciones.pagina(slug, datos, catalogo, control)
    except (LookupError, SQLAlchemyError):
        return html.Div([html.A("Volver al recorrido", href="/"), html.H1(titulo),
                         html.P("Esta visualización aún no tiene una versión publicada disponible. Ejecuta el DAG del equipo 1 o revisa sus logs.")], className="indice")
