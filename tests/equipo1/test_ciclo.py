"""Pruebas unitarias y de integración. Integración exige EQUIPO1_INTEGRACION=1.

Ejecutar sólo contra tests/equipo1/compose.yml; nunca contra servicios en uso.
"""
import importlib.util
import json
import os
from pathlib import Path
from unittest.mock import patch
import pandas as pd
import pytest

RAIZ = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("equipo1_test_comun", RAIZ / "pipelines/1/comun.py")
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)
p = c.modulo("plata")
v = c.modulo("validacion")
o = c.modulo("oro")
cat = c.modulo("catalogo")
fuentes = c.modulo("fuentes")

def test_fuentes_y_referencias_completas():
    assert len(fuentes.SUBTEMAS) == 8
    primarias = [f["url"] for f in fuentes.FUENTES.values() if f["papel"] == "primaria"]
    assert len(primarias) == len(set(primarias)) == 8
    refs = json.loads((RAIZ / "pipelines/1/referencias.json").read_text())
    assert set(refs["controles"]) == set(fuentes.SUBTEMAS)
    for filas in refs["tablas"].values():
        for f in filas:
            assert f["prueba"] and f["fuente_id"] in fuentes.FUENTES

def test_rechaza_evidencia_que_cambio():
    fila = {"fuente_id": "organigrama", "prueba": {"sha256": "a" * 64}}
    with pytest.raises(ValueError, match="cambió el PDF"):
        p.comprobar_evidencia(fila, {}, {"fuentes": {"organigrama": {"sha256": "b" * 64}}})

def test_dos_premios_no_son_dos_estudiantes():
    refs = json.loads((RAIZ / "pipelines/1/referencias.json").read_text())
    f = next(f for f in refs["tablas"]["participacion_estudiantil"] if f["fuente_id"] == "robotica")
    assert f["estudiantes"] is None and f["premios"] == 2

def test_api_rechaza_otra_institucion():
    datos = {"data": [{"Year": 2022, "Institution ID": 999, "Students": 1}]}
    with pytest.raises(ValueError, match="institución distinta"):
        p.trayectoria({"matricula": json.dumps(datos), "egreso": json.dumps(datos)}, {})

@pytest.fixture(scope="module")
def servicios():
    if os.getenv("EQUIPO1_INTEGRACION") != "1":
        pytest.skip("Integración deshabilitada: usar servicios aislados")
    from sqlalchemy.engine import make_url
    url = make_url(c.env()["DATABASE_URL"])
    assert url.database == "equipo1_test" and url.port == 15433
    assert c.env()["MINIO_ENDPOINT"] == "127.0.0.1:19000"
    return c

def test_ciclo_completo_fuentes_reales(servicios):
    from sqlalchemy import text
    with c.motor().begin() as con:
        con.execute(text('CREATE SCHEMA IF NOT EXISTS oro'))
        con.execute(text('CREATE TABLE IF NOT EXISTS oro."otro_equipo_test" (valor integer)'))
        con.execute(text('TRUNCATE oro."otro_equipo_test"'))
        con.execute(text('INSERT INTO oro."otro_equipo_test" VALUES (67)'))
    assert len(p.construir()) == 9
    assert len(o.construir()) == 9
    assert v.validar()["controles"] == 8
    resultado = cat.publicar()
    assert len(resultado) == 10
    version = c.huella({"1." + s: c.leer("oro", "1." + s) for s in fuentes.SUBTEMAS})
    # Repetir capas no duplica filas ni cambia el contenido.
    p.construir(); o.construir(); v.validar(); cat.publicar()
    assert c.huella({"1." + s: c.leer("oro", "1." + s) for s in fuentes.SUBTEMAS}) == version
    with c.motor().connect() as con:
        assert con.execute(text('SELECT valor FROM oro."otro_equipo_test"')).scalar() == 67

def test_figuras_web_y_lectura_compartida(servicios):
    lector = c.modulo("lectura")
    for sub in fuentes.SUBTEMAS:
        d, cat_fuentes, control = lector.leer(sub)
        f = lector.figura(sub, d)
        assert len(f.data) > 0
        assert len(cat_fuentes) >= 2 and len(control) == 1
        json.loads(f.to_json())
        with pytest.raises((ValueError, LookupError)):
            lector.figura(sub, pd.DataFrame())
    # Carga real del registro Dash y cada layout; fallar si no hay Graph.
    from dash import Dash, dcc
    Dash("equipo1_tests", use_pages=True, pages_folder="", suppress_callback_exceptions=True)
    spec = importlib.util.spec_from_file_location("equipo1_pagina_tests", RAIZ / "app/pages/1/visualizacion.py")
    pagina = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pagina)
    for sub in fuentes.SUBTEMAS:
        layout = pagina.layout(slug=sub)
        def contiene_grafica(nodo):
            if isinstance(nodo, dcc.Graph):
                return True
            hijos = getattr(nodo, "children", None)
            if hijos is None:
                return False
            if not isinstance(hijos, (list, tuple)):
                hijos = [hijos]
            return any(contiene_grafica(hijo) for hijo in hijos)
        assert contiene_grafica(layout)

def test_finanzas_contra_cifras_documentales(servicios):
    d = c.leer("oro", "1.financiamiento_infraestructura")
    referencias = {
        ("Ingresos de gestión", "1T 2026"): 1017270.25,
        ("Ingresos de gestión", "2025 · comparativo del reporte"): 6682191.46,
        ("Transferencias y subsidios", "1T 2026"): 4159677.00,
        ("Transferencias y subsidios", "2025 · comparativo del reporte"): 25828042.86,
        ("Gastos de funcionamiento", "1T 2026"): 6888099.67,
        ("Gastos de funcionamiento", "2025 · comparativo del reporte"): 35090992.38,
        ("Gastos totales", "1T 2026"): 10151311.39,
        ("Gastos totales", "2025 · comparativo del reporte"): 52524695.18,
        ("Bienes inmuebles e infraestructura", "31-mar-2026"): 115042865.47,
        ("Bienes muebles", "31-mar-2026"): 79113504.48,
        ("Activos intangibles", "31-mar-2026"): 16830421.25,
        ("Depreciación acumulada", "31-mar-2026"): -101199132.08,
    }
    assert len(d) == 12
    for (concepto, periodo), esperado in referencias.items():
        observado = d.loc[d.concepto.eq(concepto) & d.periodo.eq(periodo), "valor"]
        assert len(observado) == 1 and abs(observado.iloc[0] - esperado) <= 0.01

def test_no_publica_candidatos_alterados(servicios):
    from sqlalchemy import text
    antes = c.huella({"1." + s: c.leer("oro", "1." + s) for s in fuentes.SUBTEMAS})
    with c.motor().begin() as con:
        con.execute(text('UPDATE plata."1.candidato_trayectoria_estudiantil" SET valor=valor+1 WHERE tipo=\'matricula_total\' AND periodo=\'2022\''))
    try:
        with pytest.raises(ValueError, match="cambiaron"):
            cat.publicar()
        assert c.huella({"1." + s: c.leer("oro", "1." + s) for s in fuentes.SUBTEMAS}) == antes
        with pytest.raises(ValueError):
            v.validar()
    finally:
        o.construir(); v.validar()

def test_fallo_ingesta_no_actualiza_manifiesto(servicios):
    ingesta = c.modulo("ingesta")
    antes = c.bajar("1/ultimo.json")
    with patch.object(ingesta, "descargar", side_effect=RuntimeError("red de prueba caída")):
        with pytest.raises(RuntimeError, match="Ingesta incompleta"):
            ingesta.ingerir()
    assert c.bajar("1/ultimo.json") == antes

def test_sql_se_revierte_si_falla_una_tabla(servicios):
    antes = c.leer("oro", "1.gobierno_universitario")
    with pytest.raises(Exception):
        c.escribir("oro", {"1.gobierno_universitario": pd.DataFrame({"columna": [1]}),
                           "1.no_serializable": pd.DataFrame({"dato": [object()]})})
    pd.testing.assert_frame_equal(c.leer("oro", "1.gobierno_universitario"), antes)

def test_captura_caducada_se_rechaza(servicios):
    m = json.loads(c.bajar("1/ultimo.json")); m["fecha_obtencion"] = "2000-01-01T00:00:00+00:00"
    with patch.object(p.comun, "bajar", return_value=json.dumps(m).encode()):
        with pytest.raises(ValueError, match="48 horas"):
            p.cargar_captura()
