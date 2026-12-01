"""Página Dash del subtema, registrada en la ruta que ya usa el índice del ebook."""
import dash
try:
    from equipo3 import layout as pagina
except ImportError:
    from app.equipo3 import layout as pagina

dash.register_page(__name__, path='/v/3/instituciones_educativas', name='instituciones_educativas', title='Los aluxes del Mayab · Equipo 3')
def layout(**kwargs): return pagina('instituciones_educativas')
