"""Pipeline 3.instituciones_educativas: bronce → plata → oro.

Primaria  : INEGI, DENUE Yucatán (consulta por entidad), servicios educativos SCIAN 6111-6113.
Secundaria: SEP, Catálogo de centros de trabajo de Yucatán (centros activos).

Bronce : bronze/3/denue_yucatan/ (ZIP abierto junto al original) y
         bronze-restringido/3/sep_centros_trabajo_yucatan/ (el catálogo trae CURP, RFC, nombres, correos y
         teléfonos de contacto, por eso va al bucket restringido).
Plata  : plata.denue_servicios_educativos_yucatan y plata.sep_centros_trabajo_yucatan, con geometría en EPSG:32616.
         De la SEP se descartan todas las columnas de contacto.
Oro    : oro.viz_3_instituciones_educativas, recortada al municipio de Mérida (cve 31-050).
"""

from __future__ import annotations

import pandas as pd

from pipelines.comun.config import PENINSULA

EQUIPO, SUBTEMA = 3, "instituciones_educativas"
VIZ_ID = f"{EQUIPO}.{SUBTEMA}"
FUENTE_PRIMARIA = "INEGI · DENUE Yucatán 05-2026, servicios educativos"
FUENTE_SECUNDARIA = "SEP · Catálogo de centros de trabajo, Yucatán"
INSTITUCION = "INEGI / SEP"
RESPONSABLE = "Joel Alejandro Perez Yupit"
CVE_ENT, CVE_MUN, MUNICIPIO = 31, 50, "Mérida"

CSV_DENUE = "conjunto_de_datos/denue_inegi_31_.csv"
ARCHIVOS = [
    dict(dataset="denue_yucatan", archivo="denue_31_csv.zip", restringido=False),
    dict(dataset="sep_centros_trabajo_yucatan", archivo="catalogo_centro_trabajo_31_csv.csv", restringido=True),
]
TABLAS_PLATA = ["denue_servicios_educativos_yucatan", "sep_centros_trabajo_yucatan"]

COLS_DENUE = ["id", "nom_estab", "codigo_act", "nombre_act", "per_ocu", "cve_ent", "cve_mun", "municipio",
              "nomb_asent", "latitud", "longitud", "fecha_alta"]
# Columnas del catálogo de la SEP que se conservan. Las de contacto (contacto_*) no pasan a plata.
COLS_CCT = ["cv_cct", "c_tipo", "c_estatus", "inmueble_cv_ent", "inmueble_cv_mun", "inmueble_c_nom_mun",
            "inmueble_c_nom_asen", "sostenimiento_c_control", "tiponivelsub_c_servicion1", "latitud", "longitud"]


def a_plata(lector) -> dict:
    d = lector.csv("denue_yucatan", CSV_DENUE, encoding="latin-1", low_memory=False, usecols=COLS_DENUE)
    d = d[d["cve_ent"].isin(PENINSULA)]  # recorte: el DENUE se pide por entidad, nunca nacional
    if d.empty:
        raise ValueError("El DENUE no trae la península: no entra a plata.")
    d = d[d["codigo_act"].astype(str).str.startswith("61")].copy()  # servicios educativos
    d["codigo_act"] = d["codigo_act"].astype(str)
    d["cve_entidad"] = d["cve_ent"]
    d = d.drop(columns=["cve_ent"]).rename(columns={"cve_mun": "cve_municipio"})
    d["fecha_obtencion"] = lector.fecha("denue_yucatan")

    c = lector.csv("sep_centros_trabajo_yucatan", ARCHIVOS[1]["archivo"], restringido=True, low_memory=False, usecols=COLS_CCT)
    c = c.rename(columns={"inmueble_cv_ent": "cve_entidad", "inmueble_cv_mun": "cve_municipio"})
    c = c[c["cve_entidad"].isin(PENINSULA)].copy()
    c["fecha_obtencion"] = lector.fecha("sep_centros_trabajo_yucatan", "bronze-restringido")
    return {
        "denue_servicios_educativos_yucatan": (d, {"lat": "latitud", "lon": "longitud"}),
        "sep_centros_trabajo_yucatan": (c, {"lat": "latitud", "lon": "longitud"}),
    }


def _grupo_denue(nombre: str) -> str:
    n = nombre.lower()
    if "necesidades especiales" in n:
        return "Especial"
    if "combinan" in n:
        return "Combinada / otros"
    if "superior" in n and "media superior" not in n:
        return "Superior"
    if "media" in n:
        return "Media superior"
    return "Básica"  # preescolar, primaria y secundaria


def _grupo_cct(nivel) -> str:
    return {"BÁSICA": "Básica", "MEDIA SUPERIOR": "Media superior", "SUPERIOR": "Superior",
            "ESPECIAL": "Especial"}.get(str(nivel).upper(), "Combinada / otros")


def a_oro(leer_plata) -> pd.DataFrame:
    d = leer_plata("denue_servicios_educativos_yucatan")
    d = d[(d["cve_municipio"] == CVE_MUN) & d["codigo_act"].str[:4].isin(["6111", "6112", "6113"])].dropna(subset=["latitud", "longitud"])
    a = pd.DataFrame({
        "fuente": "DENUE", "id_registro": d["id"].astype(str), "nivel_grupo": d["nombre_act"].map(_grupo_denue),
        "sostenimiento": d["nombre_act"].map(lambda n: "Público" if "sector público" in n.lower() else "Privado"),
        "tamano": d["per_ocu"], "colonia": d["nomb_asent"], "lat": d["latitud"], "lon": d["longitud"],
        "fecha_obtencion": d["fecha_obtencion"],
    })
    c = leer_plata("sep_centros_trabajo_yucatan")
    c = c[(c["cve_municipio"] == CVE_MUN) & (c["c_estatus"] == "ACTIVO")
          & c["c_tipo"].isin(["ESCUELA", "PLANTEL (MEDIA SUPERIOR)"]) & (c["latitud"] > 19) & (c["longitud"] < -86)]
    b = pd.DataFrame({
        "fuente": "SEP", "id_registro": c["cv_cct"].astype(str), "nivel_grupo": c["tiponivelsub_c_servicion1"].map(_grupo_cct),
        "sostenimiento": c["sostenimiento_c_control"].str.capitalize(), "tamano": None, "colonia": c["inmueble_c_nom_asen"],
        "lat": c["latitud"], "lon": c["longitud"], "fecha_obtencion": c["fecha_obtencion"],
    })
    oro = pd.concat([a, b], ignore_index=True)
    oro.insert(0, "viz_id", VIZ_ID)
    oro["cve_entidad"], oro["cve_municipio"], oro["municipio"] = CVE_ENT, CVE_MUN, MUNICIPIO
    oro["fuente_primaria"], oro["fuente_secundaria"] = FUENTE_PRIMARIA, FUENTE_SECUNDARIA
    oro["institucion"], oro["responsable"] = INSTITUCION, RESPONSABLE
    return oro


CIFRAS = {
    "primaria": lambda o: (o["fuente"] == "DENUE").sum(),
    "secundaria": lambda o: (o["fuente"] == "SEP").sum(),
}
