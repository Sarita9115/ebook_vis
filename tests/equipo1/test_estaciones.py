"""Seis vistas con captura real; sin servicios, escrituras ni cifras sintéticas."""
import importlib.util
import json
from pathlib import Path
import pandas as pd
import pytest
from dash import dcc, html
from plotly.utils import PlotlyJSONEncoder

RAIZ=Path(__file__).resolve().parents[2]
SNAP=json.loads((Path(__file__).parent/"fixtures/estaciones_publicadas.json").read_text(encoding="utf-8"))
SLUGS=[k[2:] for k in SNAP if k not in ("1.catalogo","1.validacion","_origen")]


def cargar(path,nombre):
    spec=importlib.util.spec_from_file_location(nombre,RAIZ/path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


def nodos(n):
    if isinstance(n,(list,tuple)):
        for x in n:yield from nodos(x)
    elif hasattr(n,"to_plotly_json"):
        yield n
        yield from nodos(getattr(n,"children",None))


@pytest.mark.parametrize("slug",SLUGS)
def test_estacion_usa_oro_y_conserva_evidencia(slug):
    m=cargar("app/historias/equipo1_estaciones.py","estaciones_test")
    d=pd.DataFrame(SNAP["1."+slug]);antes=d.copy(deep=True)
    cat=pd.DataFrame(SNAP["1.catalogo"]);control=pd.DataFrame(SNAP["1.validacion"])
    layout=m.pagina(slug,d,cat[cat.viz_id.eq("1."+slug)],control[control.viz_id.eq("1."+slug)])
    items=list(nodos(layout))
    assert layout.className=="e1-paneles e1-restantes"
    assert any(isinstance(x,dcc.Graph) for x in items)
    assert any(isinstance(x,html.Table) for x in items)
    assert any(isinstance(x,html.Details) and getattr(x,"className",None)=="e1-sources" for x in items)
    assert any(isinstance(x,html.Img) and x.src.endswith(".svg") for x in items)
    json.dumps(layout,cls=PlotlyJSONEncoder)
    pd.testing.assert_frame_equal(d,antes)


@pytest.mark.parametrize("slug",SLUGS)
def test_figura_exportable_sin_mutar_oro(slug):
    m=cargar("figures/1/"+slug+"/figura.py","fig_"+slug)
    d=pd.DataFrame(SNAP["1."+slug]);antes=d.copy(deep=True)
    fig=m.figura(d)
    assert fig.data and fig.layout.title.text and fig.layout.width is None
    json.loads(fig.to_json())
    assert m.vista(d).layout.title.text is None
    pd.testing.assert_frame_equal(d,antes)
    with pytest.raises(ValueError,match="oro publicado"):
        m.figura(pd.DataFrame())


def test_fechas_parciales_no_inventan_dia_y_epoch_no_se_vuelve_1970():
    m=cargar("figures/1/diseno_editorial.py","e1_precision")
    assert m.fecha(1722470400000,"mes")=="agosto 2024"
    assert m.fecha(1767225600000,"año")=="2026"
    assert m.fecha("2022-11-01","mes")=="noviembre 2022"


def test_ausencias_son_desconocidas_y_magnitudes_siguen_separadas():
    m=cargar("app/historias/equipo1_estaciones.py","e1_ausencias")
    assert m._texto(None)==m._texto(float("nan"))=="No publicado"
    p=pd.DataFrame(SNAP["1.participacion_estudiantil"])
    assert p.estudiantes.dropna().tolist()==[23]
    assert p.premios.dropna().tolist()==[2]
    viajes=pd.DataFrame(SNAP["1.movilidad_internacional"])
    carta=viajes[viajes.sentido.eq("Convenio")].iloc[0]
    assert pd.isna(carta.participantes_total)
    assert sum(viajes.sentido.eq("Entrante"))==2
