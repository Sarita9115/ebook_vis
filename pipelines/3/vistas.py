"""Única función Plotly por subtema. Materializa el fotograma elegido para Dash y PDF."""
import importlib
from functools import lru_cache
import plotly.graph_objects as go
from .oro import leer, META

@lru_cache(maxsize=4)
def modulo(slug):
    if slug not in META: raise ValueError(slug)
    return importlib.import_module('figures.3.'+slug+'.figura')

def seleccionar(fig, frame=None):
    # dcc.Graph no debe depender de un registro JS de frames del HTML antiguo.
    # Combinar trazas parciales (por ejemplo hover de juventud) con trazas base.
    f=go.Figure(fig)
    traces=[t.to_plotly_json() for t in f.data]
    if frame is not None:
        match=next((x for x in f.frames if x.name==str(frame)),None)
        if match is None: raise ValueError(f'Fotograma no disponible: {frame}')
        for i,tr in zip(match.traces or range(len(match.data)),match.data):
            # Figura densidad contiene trazas vacías intencionales: sustituir completas.
            # Juventud usa actualizaciones parciales: conservar geometría, x/y y estilo.
            obj=f.data[i].to_plotly_json(); upd=tr.to_plotly_json()
            if 'x' in upd and 'y' in upd: obj=upd
            else: obj.update(upd)
            traces[i]=obj
        # update_layout fusiona listas de anotaciones; sustituirlas por completo
        lay=match.layout.to_plotly_json() if match.layout else {}
        if 'annotations' in lay: f.layout.annotations=lay.pop('annotations')
        f.update_layout(lay)
    f.frames=[]; f.layout.updatemenus=[]; f.layout.sliders=[]
    return go.Figure(data=traces,layout=f.layout)

def construir(slug,datos=None,frame=None):
    if datos is None: datos=leer('3.'+slug)
    if datos.empty: raise ValueError('No hay datos '+slug)
    f=modulo(slug).figura(datos)
    if not f.data: raise ValueError('Figura vacía '+slug)
    if slug in ('alfabetizacion','educacion_superior','instituciones_educativas') and frame is None:
        return f
    return seleccionar(f,frame)
