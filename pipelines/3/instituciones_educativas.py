"""Subtema 3.instituciones_educativas · Disponibilidad de instituciones educativas en Yucatán.

Primaria  : INEGI, DENUE Yucatán (consulta por entidad), servicios educativos SCIAN 6111-6113.
Secundaria: SEP, Catálogo de centros de trabajo de Yucatán (SIGED), centros activos.

Bronce : bronze/3/denue_yucatan/ (el ZIP se abre junto al original) y
         bronze-restringido/3/sep_centros_trabajo_yucatan/ (el catálogo trae CURP, RFC, nombres, correos y teléfonos de
         contacto, por eso va al bucket restringido).
Plata  : plata."3.denue_servicios_educativos_yucatan" y plata."3.sep_centros_trabajo_yucatan", con geometría en EPSG:32616.
         De la SEP se descartan todas las columnas de contacto.
Oro    : oro."3.instituciones_educativas", recortada al municipio de Mérida (clave 31-050).
"""
from __future__ import annotations

import io

import pandas as pd

from . import _almacen_educacion as comun

EQUIPO, SUBTEMA = 3, "instituciones_educativas"
VIZ_ID = f"{EQUIPO}.{SUBTEMA}"
RESPONSABLE = "Joel Alejandro Perez Yupit"
FUENTE_PRIMARIA = "INEGI · DENUE Yucatán 05-2026, servicios educativos"
FUENTE_SECUNDARIA = "SEP · Catálogo de centros de trabajo, Yucatán"
CVE_ENT, CVE_MUN, MUNICIPIO = 31, 50, "Mérida"

# El DENUE puede llegar como ZIP (se abre en bronce) o ya abierto: se acepta cualquiera de las dos rutas.
CSV_DENUE = ("conjunto_de_datos/denue_inegi_31_.csv", "denue_inegi_31_.csv")
ARCHIVOS = [
    dict(dataset="denue_yucatan", archivo="denue_31_csv.zip", alternativas=list(CSV_DENUE), restringido=False),
    dict(dataset="sep_centros_trabajo_yucatan", archivo="catalogo_centro_trabajo_31_csv.csv", restringido=True),
]
TABLAS_PLATA = ["3.denue_servicios_educativos_yucatan", "3.sep_centros_trabajo_yucatan"]
DATASETS = {"primaria": "denue_yucatan", "secundaria": "sep_centros_trabajo_yucatan"}
FORMATO = {"primaria": "csv", "secundaria": "csv"}
META = dict(
    titulo="Disponibilidad de instituciones educativas en Yucatán",
    fuente_primaria=FUENTE_PRIMARIA,
    fuente_secundaria=FUENTE_SECUNDARIA,
    institucion="INEGI / SEP",
    responsable=RESPONSABLE,
    confidencial=True,  # la fuente secundaria viene con datos de contacto; en plata y oro no pasan
    lectura=(
        "El municipio de Mérida se divide en celdas de unos 850 m. El área y el color de cada burbuja indican cuántas instituciones "
        "educativas hay en la celda, según el DENUE (INEGI) o el catálogo de centros de trabajo (SEP)."
    ),
)
COLS_DENUE = ["id", "nom_estab", "codigo_act", "nombre_act", "per_ocu", "cve_ent", "cve_mun", "municipio", "nomb_asent", "latitud", "longitud", "fecha_alta"]
# Del catálogo de la SEP solo pasan estas columnas; las de contacto (contacto_*) no entran a plata.
COLS_CCT = ["cv_cct", "c_tipo", "c_estatus", "inmueble_cv_ent", "inmueble_cv_mun", "inmueble_c_nom_mun", "inmueble_c_nom_asen",
            "sostenimiento_c_control", "tiponivelsub_c_servicion1", "latitud", "longitud"]


def _csv_denue() -> pd.DataFrame:
    for ruta in CSV_DENUE:
        try:
            return pd.read_csv(io.BytesIO(comun.bajar("denue_yucatan", ruta)), encoding="latin-1", low_memory=False, usecols=COLS_DENUE)
        except Exception as exc:  # noqa: BLE001
            ultimo = exc
    raise FileNotFoundError(f"No encuentro el CSV del DENUE en bronze/3/denue_yucatan/: {ultimo}")


def a_plata() -> dict:
    d = _csv_denue()
    d = d[d["cve_ent"].isin(comun.PENINSULA)]  # recorte: el DENUE se pide por entidad, nunca nacional
    if d.empty:
        raise ValueError("El DENUE no trae la península: no entra a plata.")
    d = d[d["codigo_act"].astype(str).str.startswith("61")].copy()  # servicios educativos
    d["codigo_act"] = d["codigo_act"].astype(str)
    d["cve_entidad"] = d["cve_ent"]
    d = d.drop(columns=["cve_ent"]).rename(columns={"cve_mun": "cve_municipio"})
    d["fecha_obtencion"] = comun.fecha_vigente("denue_yucatan")

    c = comun.csv_de("sep_centros_trabajo_yucatan", ARCHIVOS[1]["archivo"], bucket=comun.BUCKET_RESTRINGIDO, low_memory=False, usecols=COLS_CCT)
    c = c.rename(columns={"inmueble_cv_ent": "cve_entidad", "inmueble_cv_mun": "cve_municipio"})
    c = c[c["cve_entidad"].isin(comun.PENINSULA)].copy()
    c["fecha_obtencion"] = comun.fecha_vigente("sep_centros_trabajo_yucatan", comun.BUCKET_RESTRINGIDO)
    return {
        "3.denue_servicios_educativos_yucatan": (d, ("latitud", "longitud")),
        "3.sep_centros_trabajo_yucatan": (c, ("latitud", "longitud")),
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
    return {"BÁSICA": "Básica", "MEDIA SUPERIOR": "Media superior", "SUPERIOR": "Superior", "ESPECIAL": "Especial"}.get(str(nivel).upper(), "Combinada / otros")


def a_oro(leer_plata) -> pd.DataFrame:
    d = leer_plata("3.denue_servicios_educativos_yucatan")
    d = d[(d["cve_municipio"] == CVE_MUN) & d["codigo_act"].str[:4].isin(["6111", "6112", "6113"])].dropna(subset=["latitud", "longitud"])
    a = pd.DataFrame({
        "fuente": "DENUE", "id_registro": d["id"].astype(str), "nivel_grupo": d["nombre_act"].map(_grupo_denue),
        "sostenimiento": d["nombre_act"].map(lambda n: "Público" if "sector público" in n.lower() else "Privado"),
        "tamano": d["per_ocu"], "colonia": d["nomb_asent"], "lat": d["latitud"], "lon": d["longitud"], "fecha_obtencion": d["fecha_obtencion"],
    })
    c = leer_plata("3.sep_centros_trabajo_yucatan")
    c = c[(c["cve_municipio"] == CVE_MUN) & (c["c_estatus"] == "ACTIVO") & c["c_tipo"].isin(["ESCUELA", "PLANTEL (MEDIA SUPERIOR)"])
          & (c["latitud"] > 19) & (c["longitud"] < -86)]
    b = pd.DataFrame({
        "fuente": "SEP", "id_registro": c["cv_cct"].astype(str), "nivel_grupo": c["tiponivelsub_c_servicion1"].map(_grupo_cct),
        "sostenimiento": c["sostenimiento_c_control"].str.capitalize(), "tamano": None, "colonia": c["inmueble_c_nom_asen"],
        "lat": c["latitud"], "lon": c["longitud"], "fecha_obtencion": c["fecha_obtencion"],
    })
    oro = pd.concat([a, b], ignore_index=True)
    oro.insert(0, "viz_id", VIZ_ID)
    oro["cve_entidad"], oro["cve_municipio"], oro["municipio"] = CVE_ENT, CVE_MUN, MUNICIPIO
    oro["subtema"] = META["titulo"]
    oro["fuente_primaria"], oro["fuente_secundaria"] = FUENTE_PRIMARIA, FUENTE_SECUNDARIA
    oro["institucion"], oro["responsable"], oro["lectura"] = META["institucion"], RESPONSABLE, META["lectura"]
    return oro


CIFRAS = {
    "primaria": lambda o: (o["fuente"] == "DENUE").sum(),
    "secundaria": lambda o: (o["fuente"] == "SEP").sum(),
}
