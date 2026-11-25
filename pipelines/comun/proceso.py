"""Los cinco pasos de cada DAG: ingesta → plata → oro → validación → catálogo.

Cada equipo declara sus subtemas en `pipelines/{equipo}/__init__.py` (lista SUBTEMAS). Cada subtema es un
módulo `pipelines/{equipo}/{subtema}.py` con este contrato:

    EQUIPO, SUBTEMA, VIZ_ID
    ARCHIVOS: list[dict]            archivos crudos que deben estar en bronce
                                    {"dataset", "archivo", "restringido": bool, "url": opcional}
    ingesta_extra(cliente, fecha)   opcional: captura y descargas que arma el propio proceso
    a_plata(lector) -> {tabla: (DataFrame, puntos|None)}
    a_oro(leer_plata) -> DataFrame  `leer_plata(tabla)` lee el esquema plata
    CIFRAS = {"primaria": f(oro), "secundaria": f(oro)}   la cifra publicada que el validador contrasta
"""

from __future__ import annotations

import importlib
import logging

from . import bd, bronce, config
from . import validacion as _val

log = logging.getLogger(__name__)


def modulos(equipo: int):
    pkg = importlib.import_module(f"pipelines.{equipo}")
    return [importlib.import_module(f"pipelines.{equipo}.{s}") for s in pkg.SUBTEMAS]


def ingesta(equipo: int) -> None:
    c = bronce.cliente()
    for m in modulos(equipo):
        for a in getattr(m, "ARCHIVOS", []):
            bucket = config.BUCKET_RESTRINGIDO if a["restringido"] else config.BUCKET_BRONCE
            fecha = bronce.ultima_fecha(c, bucket, m.EQUIPO, a["dataset"])
            clave = bronce.prefijo(m.EQUIPO, a["dataset"], fecha or "") + a["archivo"] if fecha else None
            if not (clave and bronce.existe(c, bucket, clave)):
                if not a.get("url"):
                    raise FileNotFoundError(
                        f"Falta {a['archivo']} en {bucket}/{m.EQUIPO}/{a['dataset']}/. Súbelo con la consola de MinIO o con:\n"
                        f"  python -m pipelines.comun.cargar_bronce --equipo {m.EQUIPO} --origen CARPETA_CON_LOS_ARCHIVOS"
                    )
                fecha = bronce.hoy()
                clave = bronce.prefijo(m.EQUIPO, a["dataset"], fecha) + a["archivo"]
                bronce.subir_bytes(c, bucket, clave, bronce.descargar(a["url"]))
            if a["archivo"].lower().endswith(".zip"):
                abiertos = bronce.abrir_zip(c, bucket, clave)
                log.info("%s: %d archivos abiertos junto al ZIP", a["archivo"], len(abiertos))
        if hasattr(m, "ingesta_extra"):
            m.ingesta_extra(c, bronce.hoy())
        log.info("ingesta lista: %s", m.VIZ_ID)


def plata(equipo: int) -> None:
    lector = bronce.Lector(equipo)
    tablas = {}
    for m in modulos(equipo):
        for nombre, (df, pts) in m.a_plata(lector).items():
            tablas[nombre] = (df, pts)
    filas = bd.escribir(config.ESQUEMA_PLATA, tablas, config.SRID_PLATA)
    log.info("plata: %s", filas)


def oro(equipo: int) -> None:
    leer_plata = lambda t: bd.leer(config.ESQUEMA_PLATA, t)  # noqa: E731
    tablas = {}
    for m in modulos(equipo):
        df = m.a_oro(leer_plata)
        tablas[f"viz_{m.EQUIPO}_{m.SUBTEMA}"] = (df, {"lat": "lat", "lon": "lon"} if {"lat", "lon"} <= set(df.columns) else None)
    filas = bd.escribir(config.ESQUEMA_ORO, tablas, config.SRID_ORO)
    log.info("oro: %s", filas)


def validacion(equipo: int) -> None:
    _val.validar(equipo, modulos(equipo))


def catalogo(equipo: int) -> None:
    _val.publicar_catalogo(equipo, modulos(equipo))
