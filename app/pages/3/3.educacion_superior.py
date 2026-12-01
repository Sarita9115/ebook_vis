"""Página Dash del subtema, registrada en la ruta que ya usa el índice del ebook."""
import dash
try:
    from equipo3 import layout as pagina
except ImportError:
    from app.equipo3 import layout as pagina

dash.register_page(__name__, path='/v/3/educacion_superior', name='educacion_superior', title='Los aluxes del Mayab · Equipo 3')
def layout(**kwargs): return pagina('educacion_superior')
