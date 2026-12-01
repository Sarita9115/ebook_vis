"""Páginas del equipo 3: la única fuente en ejecución es PostgreSQL oro."""
import importlib, logging
from functools import lru_cache
from time import time
from dash import html,dcc,callback,Input,Output,State,ctx,no_update
from dash.exceptions import PreventUpdate
from plotly import graph_objects as go

oro=importlib.import_module('pipelines.3.oro'); vistas=importlib.import_module('pipelines.3.vistas')
SLUGS=tuple(oro.META)
YEARS=[1990,2000,2010,2020,2025,2030,2035,2040]
PERIODS=[1993,2000,2010,2020]
NATAL_YEARS=list(range(2008,2024))
CONFIG={'displaylogo':False,'responsive':True,'scrollZoom':False,'modeBarButtonsToRemove':['lasso2d','select2d']}
log=logging.getLogger(__name__)

def prefijo(slug): return 'e3-'+slug
@lru_cache(maxsize=16)
def tabla(slug,revision): return oro.leer('3.'+slug)
@lru_cache(maxsize=16)
def base(slug,revision): return vistas.modulo(slug).figura(tabla(slug,revision))
def revision(): return int(time()//60)

def lectura(slug):
    try:
        row=tabla(slug,revision()).iloc[0]
        campos=[('Fuente primaria','fuente_primaria'),('Fuente secundaria','fuente_secundaria'),('Institución','institucion'),('Fecha de obtención','fecha_obtencion'),('Responsable','responsable')]
        return html.Section([html.P(row.lectura),html.Dl([part for label,key in campos for part in (html.Dt(label),html.Dd(str(row[key])))])],className='e3-ficha')
    except Exception:
        log.exception('Error leyendo metadatos oro %s',slug)
        return html.P('No se pudo leer la ficha de oro. IT debe verificar la conexión y el DAG equipo_3.',className='e3-error')

def layout(slug):
    p=prefijo(slug); titulo=oro.META[slug][0]; controls=[]
    if slug=='crecimiento_densidad':
        controls=[html.Div([html.Label('Puestos según densidad 2020'),dcc.Dropdown(id=p+'-grupo',options=[{'label':f'Puestos {i+1}–{min(i+6,106)}','value':i//6} for i in range(0,106,6)],value=0,clearable=False)],className='e3-grupo'),html.Div([html.Label('Año censal'),dcc.RadioItems(id=p+'-anio',options=[{'label':str(x),'value':x} for x in (2010,2020)],value=2020,inline=True)],className='e3-anio')]
    elif slug=='poblacion_joven':
        controls=[html.Div([html.Label('Año'),dcc.Slider(id=p+'-anio',min=0,max=7,step=1,marks={i:str(y) for i,y in enumerate(YEARS)},value=4)],className='e3-timeline'),html.Button('Reproducir / pausar',id=p+'-play',n_clicks=0,className='e3-button'),dcc.Interval(id=p+'-interval',interval=1700,disabled=True,n_intervals=0)]
    elif slug=='natalidad':
        controls=[html.Div([html.Label('Año de nacimiento'),dcc.Slider(id=p+'-anio',min=0,max=len(NATAL_YEARS)-1,step=1,marks={i:str(y) for i,y in enumerate(NATAL_YEARS)},value=len(NATAL_YEARS)-1)],className='e3-timeline'),html.Button('Reproducir / pausar',id=p+'-play',n_clicks=0,className='e3-button'),dcc.Interval(id=p+'-interval',interval=1000,disabled=True,n_intervals=0)]
    elif slug=='expansion_merida':
        controls=[html.Div([html.Label('Periodo de referencia'),dcc.Slider(id=p+'-anio',min=0,max=3,step=1,marks={i:str(y) for i,y in enumerate(PERIODS)},value=3)],className='e3-timeline')]
    try: f=render(slug,None)
    except Exception: f=error_fig(slug)
    return html.Main([html.A('← Volver al recorrido',href='/'),html.P('CAPÍTULO 2 · LA GENTE QUE LLEGA',className='e3-kicker'),html.H1(titulo),html.Nav([html.A(oro.META[s][0],href='/v/3/'+s,className='e3-link active' if s==slug else 'e3-link') for s in SLUGS],className='e3-nav'),html.Div(controls,className='e3-controls') if controls else None,dcc.Loading(dcc.Graph(id=p+'-fig',figure=f,responsive=True,config=CONFIG,style={'width':'100%','minWidth':0,'height':f'{f.layout.height or 650}px'})),lectura(slug)],className='e3-page')

def error_fig(slug):
    log.exception('No se pudo mostrar %s',slug)
    f=go.Figure();f.add_annotation(text='No se pudo leer la tabla de oro.<br>Verifique el DAG equipo_3 y la conexión PostgreSQL.',showarrow=False);f.update_layout(height=360,xaxis_visible=False,yaxis_visible=False);return f

def render(slug,frame):
    original=base(slug,revision())
    if slug in ('alfabetizacion','educacion_superior','instituciones_educativas'):
        # Restyle/update de Plotly debe conservarse para los selectores nativos.
        f=go.Figure(original)
    else:
        f=vistas.seleccionar(original,frame)
    if not f.data: raise ValueError('Figura vacía')
    return f

def registrar_callbacks():
    p=prefijo('crecimiento_densidad')
    @callback(Output(p+'-fig','figure'),Input(p+'-grupo','value'),Input(p+'-anio','value'))
    def dens(g,y):
        try:return render('crecimiento_densidad',int(g)*2+(int(y)==2010))
        except Exception:return error_fig('crecimiento_densidad')
    p=prefijo('poblacion_joven')
    @callback(Output(p+'-fig','figure'),Input(p+'-anio','value'))
    def joven(i):
        try:return render('poblacion_joven',YEARS[int(i)])
        except Exception:return error_fig('poblacion_joven')
    @callback(Output(p+'-interval','disabled'),Input(p+'-play','n_clicks'),prevent_initial_call=True)
    def play(n):return n%2==0
    @callback(Output(p+'-anio','value'),Input(p+'-interval','n_intervals'),State(p+'-anio','value'),prevent_initial_call=True)
    def advance(n,i):return (int(i)+1)%len(YEARS)
    p=prefijo('natalidad')
    @callback(Output(p+'-fig','figure'),Input(p+'-anio','value'))
    def natal(i):
        try:return render('natalidad',NATAL_YEARS[int(i)])
        except Exception:return error_fig('natalidad')
    @callback(Output(p+'-interval','disabled'),Input(p+'-play','n_clicks'),prevent_initial_call=True)
    def natal_play(n):return n%2==0
    @callback(Output(p+'-anio','value'),Input(p+'-interval','n_intervals'),State(p+'-anio','value'),prevent_initial_call=True)
    def natal_advance(n,i):return (int(i)+1)%len(NATAL_YEARS)
    p=prefijo('expansion_merida')
    @callback(Output(p+'-fig','figure'),Input(p+'-anio','value'))
    def expansion(i):
        try:return render('expansion_merida',PERIODS[int(i)])
        except Exception:return error_fig('expansion_merida')
registrar_callbacks()
