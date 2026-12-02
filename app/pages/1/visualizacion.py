"""Las ocho vistas de UPY leen únicamente oro publicado por el DAG."""
import importlib.util
from pathlib import Path
import dash
from dash import dcc, html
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
        grafica = lectura.figura(slug, datos)
    except (LookupError, SQLAlchemyError):
        return html.Div([html.A("Volver al recorrido", href="/"), html.H1(titulo),
                         html.P("Esta visualización aún no tiene una versión publicada disponible. Ejecuta el DAG del equipo 1 o revisa sus logs.")], className="indice")
    fuentes = [html.Li([f"{f.papel.capitalize()} · {f.institucion}: ",
                        html.A(f.url, href=f.url, target="_blank", rel="noopener noreferrer")]) for f in catalogo.itertuples()]
    c = control.iloc[0]
    return html.Div([
        html.A("Volver al recorrido", href="/"), html.P("6 · La universidad en ese tiempo", className="kicker"),
        html.H1(titulo), dcc.Graph(figure=grafica, responsive=True, config={"displaylogo": False}),
        html.P("Hitos y cifras documentados; no constituyen un padrón exhaustivo de la UPY. Las fechas parciales se identifican en cada figura."),
        html.P(f"Fuentes obtenidas (UTC): {datos.fecha_obtencion.min()[:10]}. Responsable: Equipo 1 · Memoria UPY."),
        html.P(f"Control: {c.metrica} = {c.observado:g} {c.unidad}; referencia {c.referencia:g} ± {c.tolerancia:g}."),
        html.P(f"Validación: {c.fecha_validacion[:10]}. Captura: {c.version[:12]}."),
        html.P("Trayectoria estudiantil se consulta diariamente en la API de Data México; la periodicidad de los datos depende de ANUIES. Las demás fuentes son documentales."),
        html.H2("Fuentes"), html.Ul(fuentes),
    ], className="indice")
