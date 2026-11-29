"""Lee exclusivamente la captura completa de bronce y normaliza sus datos."""
from __future__ import annotations
import importlib.util
import io
import json
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
import pdfplumber
from bs4 import BeautifulSoup

spec = importlib.util.spec_from_file_location("equipo1_comun", Path(__file__).with_name("comun.py"))
comun = importlib.util.module_from_spec(spec)
spec.loader.exec_module(comun)
fuentes = comun.modulo("fuentes")

def normalizar(texto):
    return " ".join("".join(c for c in unicodedata.normalize("NFD", texto.lower()) if not unicodedata.combining(c)).split())

def texto(contenido):
    if contenido.startswith(b"%PDF"):
        with pdfplumber.open(io.BytesIO(contenido)) as pdf:
            return "\n".join(p.extract_text() or "" for p in pdf.pages)
    soup = BeautifulSoup(contenido, "lxml")
    for elemento in soup(["script", "style", "nav", "footer"]):
        elemento.decompose()
    return soup.get_text(" ", strip=True)

def comprobar_evidencia(fila, textos, manifiesto):
    prueba = fila["prueba"]
    clave = fila["fuente_id"]
    if "sha256" in prueba:
        if manifiesto["fuentes"][clave]["sha256"] != prueba["sha256"]:
            raise ValueError(f"{clave}: cambió el PDF transcrito; requiere revisión documental")
    for patron in prueba.get("patrones", []):
        if not re.search(patron, normalizar(textos[clave])):
            raise ValueError(f"{clave}: falta evidencia {patron!r}; requiere revisión documental")

def trayectoria(capturas, textos):
    a = pd.DataFrame(json.loads(capturas["matricula"])["data"])
    b = pd.DataFrame(json.loads(capturas["egreso"])["data"])
    for d in [a, b]:
        for columna in ["Year", "Institution ID", "Students"]:
            d[columna] = pd.to_numeric(d[columna], errors="raise")
        if not d["Institution ID"].eq(3460).all() or (d["Students"] < 0).any():
            raise ValueError("API: institución distinta a UPY o conteos negativos")
        if not d["Students"].mod(1).eq(0).all():
            raise ValueError("API: estudiantes no enteros")
    if a.duplicated(["Year", "Sex ID", "Career ID"]).any() or b.duplicated(["Year", "Status ID", "Sex ID"]).any():
        raise ValueError("API: claves duplicadas")
    filas = []
    for anio, grupo in a.groupby("Year"):
        filas.append(dict(tipo="matricula_total", categoria=str(anio), valor=int(grupo.Students.sum()), periodo=str(anio), fuente_id="matricula"))
    ultimo = int(a.Year.max())
    for carrera, grupo in a[a.Year.eq(ultimo)].groupby("Career"):
        etiqueta = carrera
        for termino, nombre in [("robotics", "Robótica Computacional"), ("data", "Ingeniería en Datos"),
                                ("embedded", "Sistemas Embebidos Computacionales")]:
            if termino in carrera.lower():
                etiqueta = nombre
                break
        filas.append(dict(tipo="matricula_programa", categoria=etiqueta, valor=int(grupo.Students.sum()), periodo=str(ultimo), fuente_id="matricula"))
    sexos = {1: "Hombres", 2: "Mujeres"}
    for sexo, grupo in a[a.Year.eq(ultimo)].groupby("Sex ID"):
        if int(sexo) not in sexos:
            raise ValueError(f"API: categoría de sexo nueva: {sexo}; revisar")
        filas.append(dict(tipo="sexo", categoria=sexos[int(sexo)], valor=int(grupo.Students.sum()), periodo=str(ultimo), fuente_id="matricula"))
    b = b[pd.to_numeric(b["Status ID"]).eq(1)]
    if b.empty:
        raise ValueError("API: sin egresados (Status ID 1)")
    for anio, grupo in b.groupby("Year"):
        filas.append(dict(tipo="egresados", categoria="Egresados", valor=int(grupo.Students.sum()), periodo=str(anio), fuente_id="egreso"))
    if not re.search(r"matricula actual de 530 alumnos", normalizar(textos["gaceta"])):
        raise ValueError("Gaceta: cambió la referencia documental de 530 alumnos")
    filas.append(dict(tipo="matricula_contexto", categoria="2023 · Gaceta", valor=530, periodo="2023", fuente_id="gaceta"))
    return pd.DataFrame(filas)

def finanzas(contenido):
    with pdfplumber.open(io.BytesIO(contenido)) as pdf:
        t = "\n".join(p.extract_text() or "" for p in pdf.pages[:3])
    if not all(s in normalizar(t) for s in ["universidad politecnica de yucatan", "31 de marzo de 2026", "2026 2025"]):
        raise ValueError("Finanzas: cambió la institución, corte o columnas del reporte")
    dinero = r"(-?\$[\d,]+\.\d{2})"
    def cantidades(patron):
        coincidencia = re.search(patron + r"[^\n$]*?" + dinero + r"\s+" + dinero, t, re.I)
        if not coincidencia:
            raise ValueError(f"Finanzas: no se pudo extraer {patron}")
        return [float(v.replace("$", "").replace(",", "")) for v in coincidencia.groups()]
    filas = []
    for etiqueta, patron in [
        ("Ingresos de gestión", "Ingresos de Gestión"),
        ("Transferencias y subsidios", "Transferencias, Asignaciones, Subsidios y Subvenciones, y Pensiones y"),
        ("Gastos de funcionamiento", "Gastos de Funcionamiento"),
        ("Gastos totales", "Total de Gastos y Otras Pérdidas")]:
        for periodo, valor in zip(["1T 2026", "2025 · comparativo del reporte"], cantidades(patron)):
            filas.append(dict(tipo="flujo", concepto=etiqueta, periodo=periodo, valor=valor, fuente_id="finanzas"))
    for etiqueta, patron in [
        ("Bienes inmuebles e infraestructura", "Bienes Inmuebles, Infraestructura y Construcciones en"),
        ("Bienes muebles", "PBrieonceess oMuebles|Bienes Muebles"),
        ("Activos intangibles", "Activos Intangibles"),
        ("Depreciación acumulada", r"(?m:^Bienes)(?= -\$)")]:
        valor = cantidades("(?:" + patron + ")")[0]
        filas.append(dict(tipo="activo", concepto=etiqueta, periodo="31-mar-2026", valor=valor, fuente_id="finanzas"))
    return pd.DataFrame(filas)

def cargar_captura():
    contenido = comun.bajar("1/ultimo.json")
    m = json.loads(contenido)
    edad = datetime.now(timezone.utc) - datetime.fromisoformat(m["fecha_obtencion"])
    if not 0 <= edad.total_seconds() <= 48 * 3600:
        raise ValueError("Captura de más de 48 horas o fecha futura; ejecutar ingesta")
    if set(m["fuentes"]) != set(fuentes.FUENTES):
        raise ValueError("Manifiesto incompleto o de otra versión del registro de fuentes")
    capturas = {}
    for clave, f in m["fuentes"].items():
        if any(f[c] != fuentes.FUENTES[clave][c] for c in ["url", "dataset", "papel", "institucion"]):
            raise ValueError(f"{clave}: metadatos de origen inconsistentes")
        capturas[clave] = comun.bajar(f["objeto"])
        if comun.sha(capturas[clave]) != f["sha256"]:
            raise ValueError(f"{clave}: SHA-256 incorrecto")
    revision = comun.bajar(m["revision"]["objeto"])
    if comun.sha(revision) != m["revision"]["sha256"]:
        raise ValueError("SHA-256 incorrecto en revisión documental")
    if comun.sha(revision) != comun.sha(Path(__file__).with_name("referencias.json").read_bytes()):
        raise ValueError("Cambió la revisión documental; repetir ingesta con esta versión del código")
    return m, capturas, json.loads(revision), comun.sha(contenido)

def construir():
    m, capturas, revision, version = cargar_captura()
    textos = {k: texto(v) for k, v in capturas.items() if k not in {"matricula", "egreso", "finanzas", "creacion"}}
    tablas = {}
    for sub, filas in revision["tablas"].items():
        for fila in filas:
            comprobar_evidencia(fila, textos, m)
        tablas[sub] = pd.DataFrame([{k: v for k, v in f.items() if k != "prueba"} for f in filas])
    tablas["trayectoria_estudiantil"] = trayectoria(capturas, textos)
    tablas["financiamiento_infraestructura"] = finanzas(capturas["finanzas"])
    for sub, datos in tablas.items():
        asignadas = fuentes.asignadas(sub)
        datos["viz_id"] = "1." + sub
        datos["fuente_primaria"] = next(f["url"] for f in asignadas.values() if f["papel"] == "primaria")
        datos["fuente_secundaria"] = json.dumps([f["url"] for f in asignadas.values() if f["papel"] == "secundaria"], ensure_ascii=False)
        datos["institucion"] = datos.fuente_id.map(lambda k: m["fuentes"][k]["institucion"])
        datos["fecha_obtencion"] = datos.fuente_id.map(lambda k: m["fuentes"][k]["fecha_obtencion"])
        datos["fuente_url"] = datos.fuente_id.map(lambda k: m["fuentes"][k]["url"])
        datos["responsable"] = "Equipo 1 · Memoria UPY"
        datos["version"] = version
        datos["evidencia_bronce"] = datos.fuente_id.map(lambda k: json.dumps(m["fuentes"][k], ensure_ascii=False))
    catalogo = pd.DataFrame([dict(fuente_id=k, viz_id="1." + f["dataset"], version=version, **f) for k, f in m["fuentes"].items()])
    resultado = {"1." + sub: d for sub, d in tablas.items()}
    resultado["1.fuentes"] = catalogo
    comun.escribir("plata", resultado)
    return comun.resumen(resultado)

if __name__ == "__main__":
    print(construir())
