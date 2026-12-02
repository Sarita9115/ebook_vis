"""Pruebas de presentación con una captura real; no necesitan servicios SQL."""
import importlib.util
import json
from pathlib import Path
import pandas as pd
import pytest

RAIZ = Path(__file__).resolve().parents[2]
CAPTURA = json.loads((Path(__file__).parent / "fixtures/paneles_publicados.json").read_text(encoding="utf-8"))


def cargar(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def datos(slug):
    return pd.DataFrame(CAPTURA["1." + slug])


def nodos(obj):
    if obj is None:
        return
    if isinstance(obj, (list, tuple)):
        for hijo in obj:
            yield from nodos(hijo)
    elif hasattr(obj, "to_plotly_json"):
        yield obj
        yield from nodos(getattr(obj, "children", None))


def test_serie_no_mezcla_gaceta_ni_egreso():
    m = cargar("figures/1/trayectoria_estudiantil/figura.py", "matricula_panel_test")
    d = datos("trayectoria_estudiantil")
    serie = d[d.tipo.eq("matricula_total")].sort_values("periodo")
    f = m.vistas(d)["evolucion"]
    assert list(f.data[0].x) == list(serie.periodo)
    assert list(f.data[0].y) == list(serie.valor)
    assert 530 not in f.data[0].y and 62 not in f.data[0].y
    assert f.layout.width is None


def test_programas_y_composicion_conservan_el_total():
    m = cargar("figures/1/trayectoria_estudiantil/figura.py", "matricula_total_test")
    v = m.vistas(datos("trayectoria_estudiantil"))
    assert sum(v["programas"].data[0].x) == 481
    assert sum(v["composicion"].data[0].x) == 481
    assert all(t.type != "pie" for t in v["composicion"].data)


def test_finanzas_conserva_las_doce_cifras_y_su_signo():
    m = cargar("figures/1/financiamiento_infraestructura/figura.py", "finanzas_panel_test")
    d = datos("financiamiento_infraestructura")
    v = m.vistas(d)
    vistos = []
    for clave, f in v.items():
        for concepto, valor in f.data[0].customdata:
            periodo = {"recursos": "1T 2026", "comparativo": "2025 · comparativo del reporte",
                       "patrimonio": "31-mar-2026"}[clave]
            vistos.append((concepto, periodo, float(valor)))
        assert f.layout.width is None
    esperados = [(f.concepto, f.periodo, float(f.valor)) for f in d.itertuples()]
    assert sorted(vistos) == sorted(esperados)
    assert min(v["patrimonio"].data[0].x) < 0


@pytest.mark.parametrize("slug", ["trayectoria_estudiantil", "financiamiento_infraestructura"])
def test_panel_ofrece_tres_vistas_datos_y_evidencia(slug):
    from dash import dcc, html
    m = cargar("app/historias/equipo1_paneles.py", "paneles_test")
    d = datos(slug)
    cat = pd.DataFrame(CAPTURA["1.catalogo"])
    control = pd.DataFrame(CAPTURA["1.validacion"])
    pagina = m.pagina(slug, d, cat[cat.dataset.eq(slug)], control[control.viz_id.eq("1." + slug)])
    elementos = list(nodos(pagina))
    assert pagina.className == "e1-paneles"
    tabs = [n for n in elementos if isinstance(n, dcc.Tabs)]
    assert len(tabs) == 1 and len(tabs[0].children) == 3
    graficas = [n for n in elementos if isinstance(n, dcc.Graph)]
    assert len(graficas) == 3 and all(g.responsive for g in graficas)
    assert len([n for n in elementos if isinstance(n, html.Table)]) == 3
    assert any(isinstance(n, html.Details) and n.className == "e1-sources" for n in elementos)


@pytest.mark.parametrize("slug", ["trayectoria_estudiantil", "financiamiento_infraestructura"])
def test_exportacion_completa_y_entrada_vacia(slug):
    m = cargar("figures/1/" + slug + "/figura.py", "exportacion_" + slug)
    d = datos(slug)
    original = d.copy(deep=True)
    f = m.figura(d)
    assert len(f.data) == 3 and f.layout.title.text
    json.loads(f.to_json())
    pd.testing.assert_frame_equal(d, original)
    with pytest.raises(ValueError, match="oro publicada"):
        m.figura(pd.DataFrame())
