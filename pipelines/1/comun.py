"""Infraestructura del equipo 1; escrituras SQL atómicas por capa."""
from __future__ import annotations
import hashlib
import importlib.util
import io
import json
import os
import sys
from functools import lru_cache
from pathlib import Path
import pandas as pd
from minio import Minio
from sqlalchemy import URL, create_engine, inspect, text

RAIZ = Path(__file__).resolve().parents[2]
BUCKET = os.environ.get("EQUIPO1_BUCKET", "bronze")
META = ["viz_id", "fuente_primaria", "fuente_secundaria", "institucion",
        "fecha_obtencion", "responsable", "version", "evidencia_bronce"]

def modulo(nombre):
    clave = "equipo1_" + nombre
    if clave not in sys.modules:
        spec = importlib.util.spec_from_file_location(clave, Path(__file__).with_name(nombre + ".py"))
        m = importlib.util.module_from_spec(spec)
        sys.modules[clave] = m
        spec.loader.exec_module(m)
    return sys.modules[clave]

def env():
    valores = {}
    ruta = RAIZ / ".env"
    if ruta.exists():
        for linea in ruta.read_text().splitlines():
            if linea.strip() and not linea.lstrip().startswith("#") and "=" in linea:
                k, v = linea.split("=", 1)
                valores[k.strip()] = v.strip().strip("\"'")
    return {**valores, **os.environ}

@lru_cache(maxsize=1)
def motor():
    e = env()
    url = e.get("DATABASE_URL") or URL.create(
        "postgresql+psycopg2", username=e.get("POSTGRES_USER"), password=e.get("POSTGRES_PASSWORD"),
        host=e.get("POSTGRES_HOST", "localhost"), port=int(e.get("POSTGRES_PORT", 5432)),
        database=e.get("POSTGRES_DB"))
    return create_engine(url, pool_pre_ping=True)

@lru_cache(maxsize=1)
def minio():
    e = env()
    return Minio(e.get("MINIO_ENDPOINT", "localhost:9000"), access_key=e.get("MINIO_ROOT_USER"),
                 secret_key=e.get("MINIO_ROOT_PASSWORD"), secure=e.get("MINIO_SECURE", "false").lower() == "true")

def subir(objeto, contenido, tipo="application/octet-stream"):
    minio().put_object(BUCKET, objeto, io.BytesIO(contenido), len(contenido), content_type=tipo)

def bajar(objeto):
    r = minio().get_object(BUCKET, objeto)
    try:
        return r.read()
    finally:
        r.close()
        r.release_conn()

def sha(contenido):
    return hashlib.sha256(contenido).hexdigest()

def json_bytes(valor):
    return json.dumps(valor, ensure_ascii=False, sort_keys=True, allow_nan=False).encode("utf-8")

def leer(esquema, nombre, con=None):
    if esquema not in {"plata", "oro"} or not nombre.startswith("1."):
        raise ValueError("Sólo se permiten tablas del equipo 1 en plata/oro")
    enlace = con if con is not None else motor()
    if not inspect(enlace).has_table(nombre, schema=esquema):
        raise LookupError(f'Falta {esquema}."{nombre}"; ejecuta el DAG equipo_1.')
    return pd.read_sql_table(nombre, enlace, schema=esquema)

def escribir(esquema, tablas, con=None):
    if con is None:
        with motor().begin() as transaccion:
            escribir(esquema, tablas, transaccion)
        return
    if esquema not in {"plata", "oro"} or any(not n.startswith("1.") for n in tablas):
        raise ValueError("Escritura fuera del equipo 1")
    con.execute(text(f'CREATE SCHEMA IF NOT EXISTS {esquema}'))
    con.execute(text("SELECT pg_advisory_xact_lock(1001)"))
    for nombre, datos in tablas.items():
        datos.to_sql(nombre, con, schema=esquema, if_exists="replace", index=False)

def resumen(tablas):
    return {nombre: len(datos) for nombre, datos in tablas.items()}

def huella(tablas):
    partes = []
    for nombre, df in sorted(tablas.items()):
        partes.append([nombre, list(df.columns), df.to_json(orient="records", date_format="iso", double_precision=10)])
    return sha(json_bytes(partes))
