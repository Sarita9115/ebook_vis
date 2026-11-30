"""Equipo 3 · educación (educación superior e instituciones educativas): conexiones y utilidades compartidas por ingesta, plata, oro, validación y catálogo.

- Bronce: MinIO, `bronze/3/{dataset}/fecha=AAAA-MM-DD/` (y `bronze-restringido/` para lo que trae datos personales).
- Plata y oro: PostgreSQL, base `vis`, tablas `plata."3.<nombre>"` y `oro."3.<subtema>"` (el nombre de oro es el viz_id).
- El catálogo es `catalog/catalog.csv`; sus filas se publican en `oro.catalogo`.

Las credenciales salen de las variables de entorno (Airflow las hereda del scheduler: DATABASE_URL, MINIO_*) o, si no están,
del `.env` de la raíz, el mismo que usa docker compose. Fuera de Docker, MinIO y PostgreSQL se buscan en localhost.
No hay rutas de ninguna máquina en este código.
"""
from __future__ import annotations

import csv
import io
import os
from functools import lru_cache
from pathlib import Path

import pandas as pd
import warnings

from sqlalchemy import URL, create_engine, inspect, text

warnings.filterwarnings("ignore", message="Did not recognize type 'geometry'")

EQUIPO = 3
BUCKET = "bronze"
BUCKET_RESTRINGIDO = "bronze-restringido"
RAIZ = Path(__file__).resolve().parents[2]
PENINSULA = {4: "Campeche", 23: "Quintana Roo", 31: "Yucatán"}
SRID_PLATA, SRID_ORO = 32616, 4326
CAMPOS_CATALOGO = ["equipo", "subtema", "viz_id", "papel", "enlace", "valor_referencia", "tolerancia", "streaming", "estado"]
EXTRA_CATALOGO = {
    "formato": "text", "peso_mb": "double precision", "fecha_obtencion": "text", "responsable": "text", "institucion": "text",
    "crs": "text", "confidencial": "text", "prefijo_bronce": "text", "valor_publicado": "double precision",
    "motivos": "text", "fecha_validacion": "timestamptz",
}


def env() -> dict:
    valores = {}
    ruta = RAIZ / ".env"
    if ruta.exists():
        for linea in ruta.read_text(encoding="utf-8").splitlines():
            linea = linea.strip()
            if linea and not linea.startswith("#") and "=" in linea:
                k, v = linea.split("=", 1)
                valores[k.strip()] = v.strip().strip("'\"")
    return {**valores, **os.environ}


# ---------------------------------------------------------------- PostgreSQL
@lru_cache(maxsize=None)
def motor():
    e = env()
    url = e.get("ORO_DB_URL") or e.get("DATABASE_URL")
    if url:
        url = url.replace("postgres://", "postgresql+psycopg2://", 1) if url.startswith("postgres://") else url
    else:
        url = URL.create("postgresql+psycopg2", username=e.get("POSTGRES_USER"), password=e.get("POSTGRES_PASSWORD"),
                         host=e.get("POSTGRES_HOST", "localhost"), port=int(e.get("POSTGRES_PORT", 5432)), database=e.get("POSTGRES_DB", "vis"))
    return create_engine(url, pool_pre_ping=True)


def escribir(esquema: str, tablas: dict, puntos: dict | None = None) -> dict:
    """Reemplaza las tablas en una sola transacción: se confirman todas o ninguna.

    `tablas` = {nombre: DataFrame}. `puntos` = {nombre: ("col_lat", "col_lon")} agrega `geom` (Point) en el SRID del
    esquema (plata 32616, oro 4326) a partir de coordenadas en EPSG:4326.
    """
    srid = SRID_PLATA if esquema == "plata" else SRID_ORO
    puntos = puntos or {}
    with motor().begin() as con:
        con.execute(text(f"CREATE SCHEMA IF NOT EXISTS {esquema}"))
        for nombre, df in tablas.items():
            if df.empty:
                raise ValueError(f'{esquema}."{nombre}": tabla vacía')
            con.execute(text(f'DROP TABLE IF EXISTS {esquema}."{nombre}" CASCADE'))
            df.to_sql(nombre, con, schema=esquema, index=False, chunksize=2000)
            if nombre in puntos:
                la, lo = puntos[nombre]
                con.execute(text(f'ALTER TABLE {esquema}."{nombre}" ADD COLUMN geom geometry(Point,{srid})'))
                con.execute(text(
                    f'UPDATE {esquema}."{nombre}" SET geom = ST_Transform(ST_SetSRID(ST_MakePoint("{lo}","{la}"),4326),{srid}) '
                    f'WHERE "{la}" IS NOT NULL AND "{lo}" IS NOT NULL AND "{la}" <> 0 AND "{lo}" <> 0'))
    return {n: len(d) for n, d in tablas.items()}


def columnas(esquema: str, nombre: str) -> list[str]:
    return [c["name"] for c in inspect(motor()).get_columns(nombre, schema=esquema)]


def leer_tabla(esquema: str, nombre: str) -> pd.DataFrame:
    """Tabla completa sin la columna `geom` (las figuras usan lat/lon)."""
    if not inspect(motor()).has_table(nombre, schema=esquema):
        raise LookupError(f'No existe {esquema}."{nombre}". Corre antes la capa {esquema} del equipo {EQUIPO} en Airflow.')
    sel = ", ".join(f'"{c}"' for c in columnas(esquema, nombre) if c != "geom")
    with motor().connect() as con:
        return pd.read_sql(text(f'SELECT {sel} FROM {esquema}."{nombre}"'), con)


# ---------------------------------------------------------------- MinIO
@lru_cache(maxsize=None)
def s3():
    import boto3
    from botocore.config import Config

    e = env()
    endpoint = e.get("MINIO_ENDPOINT", "localhost:9000")
    if not endpoint.startswith(("http://", "https://")):
        endpoint = "http://" + endpoint
    return boto3.client("s3", endpoint_url=endpoint, aws_access_key_id=e.get("MINIO_ROOT_USER"), aws_secret_access_key=e.get("MINIO_ROOT_PASSWORD"),
                        region_name="us-east-1", config=Config(signature_version="s3v4", s3={"addressing_style": "path"}, connect_timeout=10,
                                                              read_timeout=120, retries={"max_attempts": 3}))


def prefijo(dataset: str, fecha: str) -> str:
    return f"{EQUIPO}/{dataset}/fecha={fecha}/"


def fechas(dataset: str, bucket: str = BUCKET) -> list[str]:
    base = f"{EQUIPO}/{dataset}/"
    r = s3().list_objects_v2(Bucket=bucket, Prefix=base, Delimiter="/")
    return sorted(p["Prefix"][len(base):].strip("/").split("=", 1)[1] for p in r.get("CommonPrefixes", []) if "fecha=" in p["Prefix"])


def fecha_vigente(dataset: str, bucket: str = BUCKET) -> str:
    f = fechas(dataset, bucket)
    if not f:
        raise FileNotFoundError(f"No hay nada en {bucket}/{EQUIPO}/{dataset}/fecha=AAAA-MM-DD/. Súbelo a MinIO y corre de nuevo la ingesta.")
    return f[-1]


def existe(clave: str, bucket: str = BUCKET) -> bool:
    from botocore.exceptions import ClientError

    try:
        s3().head_object(Bucket=bucket, Key=clave)
        return True
    except ClientError:
        return False


def subir(clave: str, datos: bytes, bucket: str = BUCKET) -> None:
    s3().put_object(Bucket=bucket, Key=clave, Body=datos)


def bajar(dataset: str, archivo: str, bucket: str = BUCKET) -> bytes:
    """Archivo de la fecha vigente de un conjunto, completo en memoria."""
    clave = prefijo(dataset, fecha_vigente(dataset, bucket)) + archivo
    r = s3().get_object(Bucket=bucket, Key=clave)
    try:
        return r["Body"].read()
    finally:
        r["Body"].close()


def csv_de(dataset: str, archivo: str, bucket: str = BUCKET, **kw) -> pd.DataFrame:
    return pd.read_csv(io.BytesIO(bajar(dataset, archivo, bucket)), **kw)


# ---------------------------------------------------------------- Catálogo
def ruta_catalogo() -> Path:
    for c in (os.environ.get("CATALOG_CSV"), "/opt/airflow/catalog/catalog.csv", RAIZ / "catalog" / "catalog.csv"):
        if c and Path(c).exists():
            return Path(c)
    raise FileNotFoundError("No se encontró catalog/catalog.csv. En Docker, monta ./catalog en /opt/airflow/catalog (o define CATALOG_CSV).")


def filas_catalogo(viz_id: str | None = None) -> list[dict]:
    with open(ruta_catalogo(), newline="", encoding="utf-8") as f:
        filas = list(csv.DictReader(f))
    return [x for x in filas if viz_id is None or x["viz_id"] == viz_id]


# ---------------------------------------------------------------- Validación y catálogo (arquitectura, secciones 5 y 9)
import re  # noqa: E402

CONFIDENCIAL = re.compile(r"curp|rfc|correo|email|telefono|celular|apellido|contacto|nombre_director", re.I)
TABLA_VALIDACION = "3.validacion_educacion"


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return float("nan")


def _srids(esquema: str, tabla: str) -> set:
    if "geom" not in columnas(esquema, tabla):
        return set()
    with motor().connect() as con:
        return {r[0] for r in con.execute(text(f'SELECT DISTINCT ST_SRID(geom) FROM {esquema}."{tabla}" WHERE geom IS NOT NULL'))}


def validar_vizs(modulos: list) -> pd.DataFrame:
    """Valida oro."<viz_id>" contra catalog/catalog.csv. Guarda el resultado en plata."3.validacion_educacion" y devuelve la tabla.

    Rechaza si: la cifra publicada no coincide con valor_referencia ± tolerancia (diferencia absoluta); el CRS no es el
    acordado (plata 32616, oro 4326); la fuente primaria se repite en el equipo; falta la secundaria; hay columnas de
    contacto o datos personales; el conjunto no está recortado a Campeche, Yucatán y Quintana Roo; faltan metadatos
    o el título no es el del subtema. Un enlace directo ausente se reporta como advertencia.
    """
    res = []
    primarias_vistas: dict = {}
    todas = filas_catalogo()

    def reg(viz, regla, ok, detalle, rechaza=True):
        res.append(dict(viz_id=viz, regla=regla, ok=bool(ok), detalle=str(detalle), severidad="rechazo" if rechaza else "advertencia"))

    for m in modulos:
        viz = m.VIZ_ID
        try:
            oro = leer_tabla("oro", viz)
        except Exception as exc:  # noqa: BLE001
            reg(viz, "tabla de oro", False, exc)
            continue
        filas = [f for f in todas if f["viz_id"] == viz]
        for papel, funcion in m.CIFRAS.items():
            f = [x for x in filas if x["papel"] == papel]
            if not f:
                reg(viz, f"cifra {papel}", False, "no hay fila de catálogo para este papel")
                continue
            ref, tol = _num(f[0]["valor_referencia"]), _num(f[0]["tolerancia"])
            if pd.isna(ref) or pd.isna(tol):
                reg(viz, f"cifra {papel}", False, "el catálogo no tiene valor de referencia o tolerancia")
                continue
            pub = float(funcion(oro))
            reg(viz, f"cifra {papel}", abs(pub - ref) <= tol, f"publicada={pub:g} referencia={ref:g} tolerancia={tol:g}")
        s_oro = _srids("oro", viz)
        reg(viz, "CRS oro", s_oro <= {SRID_ORO}, f"SRID {sorted(s_oro) or 'sin geometría'} (acordado {SRID_ORO})")
        for t in m.TABLAS_PLATA:
            s = _srids("plata", t)
            reg(viz, f"CRS plata.{t}", s <= {SRID_PLATA}, f"SRID {sorted(s) or 'sin geometría'} (acordado {SRID_PLATA})")
        prim = {f["enlace"] for f in filas if f["papel"] == "primaria" and f["enlace"].strip()}
        otras = {o["enlace"] for o in todas if o["equipo"] == str(EQUIPO) and o["papel"] == "primaria" and o["viz_id"] != viz and o["enlace"].strip()}
        reg(viz, "primaria única en el equipo", not (prim & otras), ", ".join(sorted(prim & otras)) or "no se repite")
        fp = str(oro["fuente_primaria"].iloc[0])
        reg(viz, "primaria única entre mis subtemas", primarias_vistas.setdefault(fp, viz) == viz, fp)
        reg(viz, "fuente secundaria", any(f["papel"] == "secundaria" for f in filas) and bool(str(oro["fuente_secundaria"].iloc[0]).strip()), "catálogo y oro")
        malas = [f"{e}.{t}.{c}" for e, t in [("oro", viz)] + [("plata", t) for t in m.TABLAS_PLATA] for c in columnas(e, t) if CONFIDENCIAL.search(c)]
        reg(viz, "sin información confidencial", not malas, ", ".join(malas) or "ninguna columna de contacto")
        fuera = []
        for e, t in [("oro", viz)] + [("plata", t) for t in m.TABLAS_PLATA]:
            if "cve_entidad" in columnas(e, t):
                with motor().connect() as con:
                    ents = {int(r[0]) for r in con.execute(text(f'SELECT DISTINCT cve_entidad FROM {e}."{t}"')) if r[0] is not None}
                if ents - set(PENINSULA):
                    fuera.append(f"{e}.{t}: {sorted(ents - set(PENINSULA))}")
        reg(viz, "alcance península", not fuera, "; ".join(fuera) or "Campeche, Yucatán y Quintana Roo")
        faltan = [c for c in ("fuente_primaria", "fuente_secundaria", "institucion", "fecha_obtencion", "responsable") if c not in oro or oro[c].isna().any()]
        reg(viz, "metadatos de oro", not faltan, ", ".join(faltan) or "completos")
        titulo_cat = filas[0]["subtema"] if filas else None
        reg(viz, "título del subtema", titulo_cat == m.META["titulo"], f"catálogo «{titulo_cat}» / módulo «{m.META['titulo']}»")
        sin_enlace = [f["papel"] for f in filas if not f["enlace"].strip()]
        reg(viz, "enlace directo", not sin_enlace, ("falta en: " + ", ".join(sin_enlace)) if sin_enlace else "completo", rechaza=False)

    df = pd.DataFrame(res)
    df["fecha"] = pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%d %H:%M:%S")
    with motor().begin() as con:
        con.execute(text("CREATE SCHEMA IF NOT EXISTS plata"))
        if inspect(con).has_table(TABLA_VALIDACION, schema="plata"):
            for viz in df.viz_id.unique():
                con.execute(text(f'DELETE FROM plata."{TABLA_VALIDACION}" WHERE viz_id = :v'), {"v": viz})
            df.to_sql(TABLA_VALIDACION, con, schema="plata", if_exists="append", index=False)
        else:
            df.to_sql(TABLA_VALIDACION, con, schema="plata", index=False)
    for r in df.itertuples():
        print(("OK    " if r.ok else ("FALLA " if r.severidad == "rechazo" else "AVISO ")) + f"[{r.viz_id}] {r.regla}: {r.detalle}")
    rechazos = df[(~df.ok) & (df.severidad == "rechazo")]
    if len(rechazos):
        raise ValueError("Validación rechazada:\n" + "\n".join(f"  {r.viz_id} · {r.regla}: {r.detalle}" for r in rechazos.itertuples()))
    return df


def publicar_catalogo_vizs(modulos: list) -> dict:
    """Publica en oro.catalogo las filas de catalog/catalog.csv de estos viz_id, con su estado de validación.

    Reemplaza solo las filas de estos viz_id: conserva las de los demás subtemas y las columnas que ya existan.
    """
    try:
        val = leer_tabla("plata", TABLA_VALIDACION)
    except LookupError:
        val = pd.DataFrame(columns=["viz_id", "regla", "ok", "detalle", "severidad", "fecha"])
    filas = []
    for m in modulos:
        oro = leer_tabla("oro", m.VIZ_ID) if inspect(motor()).has_table(m.VIZ_ID, schema="oro") else None
        v = val[val.viz_id == m.VIZ_ID]
        rechazada = bool(len(v)) and bool(((~v.ok.astype(bool)) & (v.severidad == "rechazo")).any())
        estado = "sin validar" if not len(v) else ("rechazado" if rechazada else "validado")
        motivos = "; ".join(f"{r.regla}: {r.detalle}" for r in v.itertuples() if not r.ok) or None
        publicadas = {p: (float(f(oro)) if oro is not None else None) for p, f in m.CIFRAS.items()}
        crs = f"EPSG:{SRID_ORO}" if oro is not None and "geom" in columnas("oro", m.VIZ_ID) else None
        for f in filas_catalogo(m.VIZ_ID):
            ds = m.DATASETS.get(f["papel"])
            filas.append({**{k: f.get(k) or None for k in CAMPOS_CATALOGO}, "estado": estado,
                          "formato": m.FORMATO.get(f["papel"]), "fecha_obtencion": None if oro is None else str(oro["fecha_obtencion"].iloc[0]),
                          "responsable": m.META["responsable"], "institucion": m.META["institucion"], "crs": crs,
                          "confidencial": "sí" if m.META.get("confidencial") else "no",
                          "prefijo_bronce": f"{BUCKET}/{EQUIPO}/{ds}/" if ds else None,
                          "valor_publicado": publicadas.get(f["papel"]), "motivos": motivos,
                          "fecha_validacion": pd.Timestamp.now(tz="UTC")})
    d = pd.DataFrame(filas)
    with motor().begin() as con:
        con.execute(text("SELECT pg_advisory_xact_lock(7300031)"))  # un solo equipo a la vez toca oro.catalogo
        con.execute(text("CREATE SCHEMA IF NOT EXISTS oro"))
        con.execute(text("CREATE TABLE IF NOT EXISTS oro.catalogo (" + ", ".join(f'"{k}" text' for k in CAMPOS_CATALOGO) + ")"))
        for k, tipo in EXTRA_CATALOGO.items():
            con.execute(text(f'ALTER TABLE oro.catalogo ADD COLUMN IF NOT EXISTS "{k}" {tipo}'))
        tipos = {c["name"]: str(c["type"]).upper() for c in inspect(con).get_columns("catalogo", schema="oro")}
        for m in modulos:
            con.execute(text("DELETE FROM oro.catalogo WHERE viz_id = :v"), {"v": m.VIZ_ID})
        insertar = d[[c for c in d.columns if c in tipos]].copy()
        for c in insertar.columns:
            t = tipos[c]
            if "BOOL" in t:
                insertar[c] = insertar[c].map(lambda x: str(x).strip().lower() in ("sí", "si", "true", "yes", "1"))
            elif any(x in t for x in ("DOUBLE", "FLOAT", "NUMERIC", "REAL")):
                insertar[c] = pd.to_numeric(insertar[c], errors="coerce")
            elif "TIMESTAMP" not in t:
                insertar[c] = insertar[c].map(lambda x: None if x is None or (isinstance(x, float) and pd.isna(x)) else str(x))
        insertar.to_sql("catalogo", con, schema="oro", if_exists="append", index=False)
    return {"filas_catalogo": len(d), "estados": sorted(set(d.estado))}
