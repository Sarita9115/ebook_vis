"""Subtema 3.educacion_superior · Evolución de la población con educación superior.

Qué mide: las personas que concluyen estudios superiores (egresados) y las que obtienen su título (titulados). La
matrícula queda solo como contexto: son quienes estudian, no quienes ya tienen la educación superior. Las fuentes no
traen el acervo total de adultos con título (eso es del Censo); lo que sí dicen es cuántas personas la concluyen cada ciclo.

Primaria  : SEP, Educación superior escolarizada 2024-2025 (datos.gob.mx, CSV por escuela).
Secundaria: ANUIES, Anuario Estadístico de Educación Superior 2025-2026 (XLSX por entidad).

Bronce : bronze/3/educacion_superior_escolarizada/ y bronze/3/anuario_anuies/
Plata  : plata."3.sep_educacion_superior_escuelas", plata."3.anuies_anuario_entidad" (recortadas a Campeche, Yucatán y
         Quintana Roo) y plata."3.ref_municipios_peninsula" (posición de cada municipio).
Oro    : oro."3.educacion_superior"

Las posiciones de los municipios de Yucatán salen de la mediana de los centros de trabajo de la SEP
(plata."3.sep_centros_trabajo_yucatan", que carga el subtema instituciones_educativas); las de Campeche y Quintana Roo son
la cabecera municipal aproximada, porque ningún archivo recibido trae sus coordenadas.
"""
from __future__ import annotations

import io
import unicodedata

import pandas as pd

from . import _almacen_educacion as comun

EQUIPO, SUBTEMA = 3, "educacion_superior"
VIZ_ID = f"{EQUIPO}.{SUBTEMA}"
RESPONSABLE = "Joel Alejandro Perez Yupit"
FUENTE_PRIMARIA = "SEP · Educación superior escolarizada 2024-2025 (datos.gob.mx)"
FUENTE_SECUNDARIA = "ANUIES · Anuario Estadístico de Educación Superior 2025-2026"

ARCHIVOS = [
    dict(dataset="educacion_superior_escolarizada", archivo="educacion_superior_escolarizada_2024_2025.csv", restringido=False),
    dict(dataset="anuario_anuies", archivo="base_anuario_2025-2026_2026-11-11.xlsx", restringido=False),
]
TABLAS_PLATA = ["3.sep_educacion_superior_escuelas", "3.anuies_anuario_entidad", "3.ref_municipios_peninsula"]
DATASETS = {"primaria": "educacion_superior_escolarizada", "secundaria": "anuario_anuies"}
FORMATO = {"primaria": "csv", "secundaria": "xlsx"}
META = dict(
    titulo="Evolución de la población con educación superior",
    fuente_primaria=FUENTE_PRIMARIA,
    fuente_secundaria=FUENTE_SECUNDARIA,
    institucion="SEP / ANUIES",
    responsable=RESPONSABLE,
    confidencial=False,
    lectura=(
        "Cada burbuja son las personas que concluyeron estudios superiores en el municipio en el ciclo 2024-2025 (SEP, modalidad "
        "escolarizada). Las barras comparan los egresados de cada entidad con los del Anuario ANUIES 2025-2026, una base con cobertura "
        "distinta: no forman una serie continua. La matrícula solo se muestra en el detalle de cada burbuja."
    ),
)

# Cabecera municipal aproximada (lat, lon) de Campeche y Quintana Roo, que no vienen en los archivos.
CABECERAS_APROX = {
    (4, 1): (20.37, -90.05), (4, 2): (19.845, -90.525), (4, 3): (18.645, -91.825), (4, 4): (19.355, -90.72),
    (4, 5): (20.175, -90.13), (4, 6): (19.745, -89.845), (4, 7): (18.255, -92.09), (4, 9): (18.61, -90.74),
    (4, 10): (18.50, -89.40), (4, 11): (18.18, -91.04), (4, 13): (20.31, -90.06),
    (23, 1): (20.51, -86.95), (23, 2): (19.58, -88.05), (23, 3): (21.23, -86.73), (23, 4): (18.50, -88.30),
    (23, 5): (21.16, -86.85), (23, 6): (19.75, -88.71), (23, 8): (20.63, -87.08), (23, 9): (20.21, -87.47),
    (23, 10): (18.68, -88.39), (23, 11): (20.85, -86.88),
}
# Columnas del CSV de la SEP por nivel: matrícula, egresados (total, hombres, mujeres) y titulados (total, hombres, mujeres)
NIVELES = {
    "tec": ("alumnos_tec_esc", "egre_tec_total_esc", "egre_tec_hom_esc", "egre_tec_muj_esc", "titu_tec_total_esc", "titu_tec_hom_esc", "titu_tec_muj_esc"),
    "lic": ("alumnos_lic_esc", "egre_lic_total_esc", "egre_lic_hom_esc", "egre_lic_muj_esc", "titu_lic_total_esc", "titu_lic_hom_esc", "titu_lic_muj_esc"),
    "normal": ("alumnos_lic_esc_normal", "egre_normal_total_esc", "egre_normal_hom_esc", "egre_normal_muj_esc", "titu_normal_total_esc", "titu_normal_hom_esc", "titu_normal_muj_esc"),
    "pos": ("alum_pos_esc", "egre_pos_total_esc", "egre_pos_hombres_esc", "egre_pos_mujeres_esc", "titu_pos_total_esc", "titu_pos_hombres_esc", "titu_pos_mujeres_esc"),
}
MEDIDAS = ["matricula", "egresados", "egresados_hombres", "egresados_mujeres", "titulados", "titulados_hombres", "titulados_mujeres"]


def _sin_acentos(t) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", str(t)) if unicodedata.category(c) != "Mn").upper()


def a_plata() -> dict:
    """{nombre de tabla de plata: (DataFrame, puntos|None)}, leyendo solo de MinIO."""
    esc = comun.csv_de("educacion_superior_escolarizada", ARCHIVOS[0]["archivo"])
    esc = esc[esc["cve_entidad"].isin(comun.PENINSULA)].copy()  # recorte a la península
    if esc.empty:
        raise ValueError("El CSV de la SEP no trae Campeche, Yucatán ni Quintana Roo.")
    for i, medida in enumerate(MEDIDAS):
        esc[medida] = esc[[NIVELES[n][i] for n in NIVELES]].fillna(0).sum(axis=1)
    escuelas = esc[["cve_entidad", "entidad", "cve_municipio", "municipio", "cve_localidad", "localidad", "escuela", "cv_control", "control",
                    "modalidad", *MEDIDAS]].copy()
    escuelas["fecha_obtencion"] = comun.fecha_vigente("educacion_superior_escolarizada")

    anu = pd.read_excel(io.BytesIO(comun.bajar("anuario_anuies", ARCHIVOS[1]["archivo"])))
    anu["clave"] = anu["ENTIDAD"].map(_sin_acentos)
    filas = []
    for cve, nombre in comun.PENINSULA.items():
        r = anu[anu["clave"] == _sin_acentos(nombre)]
        if r.empty:
            raise ValueError(f"El anuario no trae la entidad {nombre}.")
        r = r.iloc[0]
        filas.append(dict(cve_entidad=cve, entidad=nombre, matricula=r["Matrícula Total"], nuevo_ingreso=r["Nuevo Ingreso Total"],
                          egresados=r["Egresados Total"], egresados_mujeres=r["Egresados Mujeres"], egresados_hombres=r["Egresados Hombres"],
                          fecha_obtencion=comun.fecha_vigente("anuario_anuies")))
    ref = pd.DataFrame([dict(cve_entidad=k[0], cve_municipio=k[1], lat=v[0], lon=v[1], coord_origen="cabecera municipal aproximada")
                        for k, v in CABECERAS_APROX.items()])
    return {
        "3.sep_educacion_superior_escuelas": (escuelas, None),
        "3.anuies_anuario_entidad": (pd.DataFrame(filas), None),
        "3.ref_municipios_peninsula": (ref, ("lat", "lon")),
    }


def a_oro(leer_plata) -> pd.DataFrame:
    """Plata -> tabla de oro de la figura. `leer_plata(nombre)` lee del esquema plata."""
    esc = leer_plata("3.sep_educacion_superior_escuelas")
    anu = leer_plata("3.anuies_anuario_entidad")
    ref = leer_plata("3.ref_municipios_peninsula").set_index(["cve_entidad", "cve_municipio"])
    cct = leer_plata("3.sep_centros_trabajo_yucatan")  # lo carga el subtema instituciones_educativas
    cct = cct[(cct["latitud"] > 19) & (cct["longitud"] < -86)]
    med = cct.groupby("cve_municipio")[["latitud", "longitud"]].median()

    mun = esc.groupby(["cve_entidad", "entidad", "cve_municipio", "municipio"], as_index=False).agg(
        **{m: (m, "sum") for m in MEDIDAS}, escuelas=("escuela", "nunique"))

    def pos(r):
        if r.cve_entidad == 31 and int(r.cve_municipio) in med.index:
            m = med.loc[int(r.cve_municipio)]
            return pd.Series([m["latitud"], m["longitud"], "mediana de centros de trabajo SEP"])
        k = (int(r.cve_entidad), int(r.cve_municipio))
        if k in ref.index:
            x = ref.loc[k]
            return pd.Series([x["lat"], x["lon"], x["coord_origen"]])
        return pd.Series([None, None, None])

    mun[["lat", "lon", "coord_origen"]] = mun.apply(pos, axis=1)
    mun["nivel"], mun["ciclo"] = "municipio", "2024-2025"
    ent_a = mun.groupby(["cve_entidad", "entidad"], as_index=False)[MEDIDAS].sum()
    ent_a["nivel"], ent_a["ciclo"] = "entidad", "2024-2025"
    ent_b = anu[["cve_entidad", "entidad", "matricula", "egresados", "egresados_mujeres", "egresados_hombres"]].copy()
    ent_b["nivel"], ent_b["ciclo"] = "entidad", "2025-2026"

    oro = pd.concat([mun, ent_a, ent_b], ignore_index=True)
    oro.insert(0, "viz_id", VIZ_ID)
    oro["subtema"] = META["titulo"]
    oro["fuente_primaria"], oro["fuente_secundaria"] = FUENTE_PRIMARIA, FUENTE_SECUNDARIA
    oro["institucion"], oro["responsable"], oro["lectura"] = META["institucion"], RESPONSABLE, META["lectura"]
    oro["fecha_obtencion"] = esc["fecha_obtencion"].iloc[0]
    return oro


CIFRAS = {
    # egresados de Yucatán en cada fuente
    "primaria": lambda o: o[(o.nivel == "entidad") & (o.ciclo == "2024-2025") & (o.cve_entidad == 31)]["egresados"].sum(),
    "secundaria": lambda o: o[(o.nivel == "entidad") & (o.ciclo == "2025-2026") & (o.cve_entidad == 31)]["egresados"].sum(),
}
