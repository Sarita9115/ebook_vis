"""Validador de oro y publicación del catálogo (arquitectura, secciones 5 y 9).

Rechaza la tabla de oro de una visualización si:
  1. la cifra publicada no coincide con el valor de referencia del catálogo, dentro de su tolerancia
     (la tolerancia es una diferencia absoluta, en las mismas unidades que la cifra);
  2. el sistema de coordenadas no es el acordado (plata en EPSG:32616, oro en EPSG:4326);
  3. la fuente primaria ya la usa otra visualización del mismo equipo;
  4. falta la fuente secundaria;
  5. una tabla lleva columnas de información confidencial (CURP, RFC, correo, teléfono, nombres de contacto);
  6. el conjunto conserva alcance nacional (solo pueden venir Campeche, Yucatán y Quintana Roo).
Un enlace directo ausente en el catálogo se reporta como advertencia y no rechaza la tabla.
"""

from __future__ import annotations

import logging
import re

import pandas as pd
from sqlalchemy import text

from . import bd, config

log = logging.getLogger(__name__)

CONFIDENCIAL = re.compile(r"curp|rfc|correo|email|telefono|celular|apellido|contacto|nombre_director", re.I)


def _num(valor):
    try:
        return float(valor)
    except (TypeError, ValueError):
        return float("nan")


def _catalogo() -> pd.DataFrame:
    df = pd.read_csv(config.ruta_catalogo(), dtype=str, keep_default_na=False)
    return df


def _tablas_de(esquema: str, prefijo: str | None = None) -> list[str]:
    with bd.engine().connect() as con:
        r = con.execute(text("SELECT table_name FROM information_schema.tables WHERE table_schema=:e"), {"e": esquema})
        return [x[0] for x in r if prefijo is None or x[0].startswith(prefijo)]


def _srids(esquema: str, tabla: str) -> set[int]:
    if "geom" not in bd.columnas(esquema, tabla):
        return set()
    with bd.engine().connect() as con:
        return {x[0] for x in con.execute(text(f'SELECT DISTINCT ST_SRID(geom) FROM {esquema}."{tabla}" WHERE geom IS NOT NULL'))}


def validar(equipo: int, modulos: list) -> pd.DataFrame:
    cat = _catalogo()
    cat = cat[cat["equipo"].astype(str) == str(equipo)]
    res: list[dict] = []

    def reg(viz, regla, ok, detalle, rechaza=True):
        res.append(dict(viz_id=viz, regla=regla, ok=bool(ok), detalle=detalle, severidad="rechazo" if rechaza else "advertencia"))

    primarias: dict[str, str] = {}
    tablas_plata = set(_tablas_de(config.ESQUEMA_PLATA))
    for m in modulos:
        viz, tabla_oro = m.VIZ_ID, f"viz_{m.EQUIPO}_{m.SUBTEMA}"
        oro = bd.leer(config.ESQUEMA_ORO, tabla_oro)
        filas = cat[cat["viz_id"] == viz]

        # 1. cifras contra el valor de referencia
        for papel, funcion in m.CIFRAS.items():
            f = filas[filas["papel"] == papel]
            if f.empty:
                reg(viz, f"cifra {papel}", False, "no hay fila de catálogo para este papel")
                continue
            ref, tol = _num(f.iloc[0]["valor_referencia"]), _num(f.iloc[0]["tolerancia"])
            if pd.isna(ref) or pd.isna(tol):
                reg(viz, f"cifra {papel}", False, "el catálogo no tiene valor de referencia o tolerancia")
                continue
            pub = float(funcion(oro))
            reg(viz, f"cifra {papel}", abs(pub - ref) <= tol, f"publicada={pub:g}, referencia={ref:g}, tolerancia={tol:g}")

        # 2. sistema de coordenadas
        srids_oro = _srids(config.ESQUEMA_ORO, tabla_oro)
        reg(viz, "CRS oro", srids_oro <= {config.SRID_ORO}, f"SRID en oro: {sorted(srids_oro) or 'sin geometría'}")
        for t in getattr(m, "TABLAS_PLATA", []):
            s = _srids(config.ESQUEMA_PLATA, t)
            reg(viz, f"CRS plata.{t}", s <= {config.SRID_PLATA}, f"SRID: {sorted(s) or 'sin geometría'}")

        # 3. primaria única dentro del equipo
        fp = str(oro["fuente_primaria"].iloc[0])
        previa = primarias.get(fp)
        reg(viz, "primaria única", previa is None, f"«{fp}»" + (f" ya la usa {previa}" if previa else ""))
        primarias.setdefault(fp, viz)

        # 4. secundaria presente
        sec = filas[filas["papel"] == "secundaria"]
        reg(viz, "fuente secundaria", len(sec) > 0 and bool(str(oro["fuente_secundaria"].iloc[0]).strip()), "catálogo y oro")

        # 5. sin columnas confidenciales
        revisadas = [(config.ESQUEMA_ORO, tabla_oro)] + [(config.ESQUEMA_PLATA, t) for t in getattr(m, "TABLAS_PLATA", []) if t in tablas_plata]
        malas = [f"{e}.{t}.{c}" for e, t in revisadas for c in bd.columnas(e, t) if CONFIDENCIAL.search(c)]
        reg(viz, "sin información confidencial", not malas, ", ".join(malas) or "ninguna columna de contacto")

        # 6. alcance recortado a la península
        fuera = []
        for e, t in revisadas:
            if "cve_entidad" in bd.columnas(e, t):
                with bd.engine().connect() as con:
                    ents = {int(x[0]) for x in con.execute(text(f'SELECT DISTINCT cve_entidad FROM {e}."{t}"')) if x[0] is not None}
                if ents - set(config.PENINSULA):
                    fuera.append(f"{e}.{t}: {sorted(ents - set(config.PENINSULA))}")
        reg(viz, "alcance península", not fuera, "; ".join(fuera) or "Campeche, Yucatán y Quintana Roo")

        # advertencia: enlace directo
        sin_enlace = filas[filas["enlace"].str.strip() == ""]["papel"].tolist()
        reg(viz, "enlace directo", not sin_enlace, ("falta el enlace de: " + ", ".join(sin_enlace)) if sin_enlace else "completo", rechaza=False)

    df = pd.DataFrame(res)
    df["equipo"], df["fecha"] = equipo, pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%d %H:%M:%S")
    with bd.engine().begin() as con:
        con.execute(text(f"CREATE SCHEMA IF NOT EXISTS {config.ESQUEMA_ORO}"))
        con.execute(text(f"CREATE TABLE IF NOT EXISTS {config.ESQUEMA_ORO}.validacion (viz_id text, regla text, ok boolean, detalle text, severidad text, equipo int, fecha text)"))
        con.execute(text(f"DELETE FROM {config.ESQUEMA_ORO}.validacion WHERE equipo=:e"), {"e": equipo})
        df.to_sql("validacion", con, schema=config.ESQUEMA_ORO, if_exists="append", index=False)
    for _, r in df.iterrows():
        log.log(logging.INFO if r.ok else (logging.ERROR if r.severidad == "rechazo" else logging.WARNING), "[%s] %s %s: %s", r.viz_id, "OK " if r.ok else "FALLA", r.regla, r.detalle)
    rechazos = df[(~df.ok) & (df.severidad == "rechazo")]
    if len(rechazos):
        raise ValueError("Validación rechazada:\n" + "\n".join(f"  {r.viz_id} · {r.regla}: {r.detalle}" for r in rechazos.itertuples()))
    return df


def publicar_catalogo(equipo: int, modulos: list) -> pd.DataFrame:
    """Copia al esquema oro las filas del catálogo del equipo, con su estado de validación."""
    cat = _catalogo()
    cat = cat[cat["equipo"].astype(str) == str(equipo)]
    vizs = {m.VIZ_ID: m for m in modulos}
    cat = cat[cat["viz_id"].isin(vizs)].copy()
    val = bd.leer(config.ESQUEMA_ORO, "validacion")
    val = val[val["equipo"] == equipo]
    estado = val.groupby("viz_id").apply(lambda g: "validada" if g[g.severidad == "rechazo"]["ok"].all() else "rechazada")
    cat["estado_validacion"] = cat["viz_id"].map(estado).fillna("sin validar")
    cat["crs"] = f"EPSG:{config.SRID_ORO}"
    resp, fecha = {}, {}
    for viz, m in vizs.items():
        oro = bd.leer(config.ESQUEMA_ORO, f"viz_{m.EQUIPO}_{m.SUBTEMA}")
        resp[viz], fecha[viz] = oro["responsable"].iloc[0], oro["fecha_obtencion"].iloc[0]
    cat["responsable"], cat["fecha_obtencion"] = cat["viz_id"].map(resp), cat["viz_id"].map(fecha)
    cat["confidencial"] = cat.apply(lambda r: any(a["restringido"] for a in getattr(vizs[r["viz_id"]], "ARCHIVOS", [])), axis=1)
    with bd.engine().begin() as con:
        con.execute(text(f"CREATE SCHEMA IF NOT EXISTS {config.ESQUEMA_ORO}"))
        existe = con.execute(text("SELECT to_regclass('oro.catalogo')")).scalar()
        if existe:
            con.execute(text("DELETE FROM oro.catalogo WHERE equipo = :e"), {"e": str(equipo)})
        cat.to_sql("catalogo", con, schema=config.ESQUEMA_ORO, if_exists="append", index=False)
    log.info("catálogo publicado: %d filas del equipo %s", len(cat), equipo)
    return cat
