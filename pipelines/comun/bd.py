"""PostgreSQL con PostGIS: esquemas plata y oro.

La escritura es transaccional e idempotente: cada llamada reemplaza por completo
las tablas indicadas, todas dentro de una sola transacción. Si algo falla, no
queda ningún cambio parcial.
"""

from __future__ import annotations

import pandas as pd
from sqlalchemy import create_engine, text

from . import config

_engine = None


def engine():
    global _engine
    if _engine is None:
        _engine = create_engine(config.url_postgres(), pool_pre_ping=True)
    return _engine


def escribir(esquema: str, tablas: dict[str, tuple[pd.DataFrame, dict | None]], srid_geom: int) -> dict[str, int]:
    """Reemplaza `tablas` = {nombre: (DataFrame, puntos)} y devuelve las filas escritas.

    `puntos` = {"lat": "col_lat", "lon": "col_lon"} agrega `geom` (Point, `srid_geom`) a partir de
    coordenadas en EPSG:4326. Con None la tabla queda sin geometría.
    """
    filas = {}
    with engine().begin() as con:
        con.execute(text(f"CREATE SCHEMA IF NOT EXISTS {esquema}"))
        for nombre, (df, puntos) in tablas.items():
            con.execute(text(f'DROP TABLE IF EXISTS {esquema}."{nombre}" CASCADE'))
            df.to_sql(nombre, con, schema=esquema, index=False, chunksize=2000, method="multi")
            if puntos:
                la, lo = puntos["lat"], puntos["lon"]
                con.execute(text(f'ALTER TABLE {esquema}."{nombre}" ADD COLUMN geom geometry(Point,{srid_geom})'))
                con.execute(text(
                    f'UPDATE {esquema}."{nombre}" SET geom = ST_Transform(ST_SetSRID(ST_MakePoint("{lo}","{la}"),4326),{srid_geom}) '
                    f'WHERE "{la}" IS NOT NULL AND "{lo}" IS NOT NULL AND "{la}" <> 0 AND "{lo}" <> 0'
                ))
            filas[nombre] = len(df)
    return filas


def columnas(esquema: str, tabla: str) -> list[str]:
    with engine().connect() as con:
        r = con.execute(text(
            "SELECT column_name FROM information_schema.columns WHERE table_schema=:e AND table_name=:t ORDER BY ordinal_position"),
            {"e": esquema, "t": tabla})
        return [x[0] for x in r]


def leer(esquema: str, tabla: str) -> pd.DataFrame:
    """Lee una tabla completa sin la columna de geometría (las figuras usan lat/lon)."""
    cols = [c for c in columnas(esquema, tabla) if c != "geom"]
    if not cols:
        raise LookupError(f"No existe {esquema}.{tabla}. Corre el proceso de Airflow del equipo.")
    sel = ", ".join(f'"{c}"' for c in cols)
    with engine().connect() as con:
        return pd.read_sql(text(f'SELECT {sel} FROM {esquema}."{tabla}"'), con)


def leer_oro(viz_id: str) -> pd.DataFrame:
    """Tabla de oro de una visualización: leer_oro("3.educacion_superior"). Es lo que recibe `figura(datos)`."""
    equipo, subtema = viz_id.split(".", 1)
    return leer(config.ESQUEMA_ORO, f"viz_{equipo}_{subtema}")
