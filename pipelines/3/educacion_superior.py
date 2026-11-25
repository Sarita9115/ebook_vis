"""Pipeline 3.educacion_superior: bronce → plata → oro.

Primaria  : SEP, Educación superior escolarizada 2024-2025 (datos.gob.mx, CSV por escuela).
Secundaria: ANUIES, Anuario Estadístico de Educación Superior 2025-2026 (XLSX por entidad).

Bronce : bronze/3/educacion_superior_escolarizada/ y bronze/3/anuario_anuies/
Plata  : plata.sep_educacion_superior_escuelas, plata.anuies_anuario_entidad (recortadas a Campeche, Yucatán
         y Quintana Roo) y plata.ref_municipios_peninsula (posición de cada municipio).
Oro    : oro.viz_3_educacion_superior

Las posiciones de los municipios de Yucatán salen de la mediana de los centros de trabajo de la SEP
(plata.sep_centros_trabajo_yucatan, que carga el subtema instituciones_educativas); las de Campeche y Quintana Roo
son la cabecera municipal aproximada, porque ningún archivo recibido trae sus coordenadas.
"""

from __future__ import annotations

import unicodedata

import pandas as pd

from pipelines.comun.config import PENINSULA

EQUIPO, SUBTEMA = 3, "educacion_superior"
VIZ_ID = f"{EQUIPO}.{SUBTEMA}"
FUENTE_PRIMARIA = "SEP · Educación superior escolarizada 2024-2025 (datos.gob.mx)"
FUENTE_SECUNDARIA = "ANUIES · Anuario Estadístico de Educación Superior 2025-2026"
INSTITUCION = "SEP / ANUIES"
RESPONSABLE = "Joel Alejandro Perez Yupit"

ARCHIVOS = [
    dict(dataset="educacion_superior_escolarizada", archivo="educacion_superior_escolarizada_2024_2025.csv", restringido=False),
    dict(dataset="anuario_anuies", archivo="base_anuario_2025-2026_2026-11-11.xlsx", restringido=False),
]
TABLAS_PLATA = ["sep_educacion_superior_escuelas", "anuies_anuario_entidad", "ref_municipios_peninsula"]

# Cabecera municipal aproximada (lat, lon) de Campeche y Quintana Roo, que no vienen en los archivos.
CABECERAS_APROX = {
    (4, 1): (20.37, -90.05), (4, 2): (19.845, -90.525), (4, 3): (18.645, -91.825),
    (4, 4): (19.355, -90.72), (4, 5): (20.175, -90.13), (4, 6): (19.745, -89.845),
    (4, 7): (18.255, -92.09), (4, 9): (18.61, -90.74), (4, 10): (18.50, -89.40),
    (4, 11): (18.18, -91.04), (4, 13): (20.31, -90.06),
    (23, 1): (20.51, -86.95), (23, 2): (19.58, -88.05), (23, 3): (21.23, -86.73),
    (23, 4): (18.50, -88.30), (23, 5): (21.16, -86.85), (23, 6): (19.75, -88.71),
    (23, 8): (20.63, -87.08), (23, 9): (20.21, -87.47), (23, 10): (18.68, -88.39),
    (23, 11): (20.85, -86.88),
}
# (matrícula, hombres, mujeres, nuevo ingreso, egresados) de cada nivel en el CSV de la SEP
NIVELES = {
    "tec": ("alumnos_tec_esc", "tec_hom_esc", "tec_muj_esc", "ni_tec_total_esc", "egre_tec_total_esc"),
    "lic": ("alumnos_lic_esc", "lic_hom_esc", "lic_muj_esc", "ni_lic_total_esc", "egre_lic_total_esc"),
    "normal": ("alumnos_lic_esc_normal", "normal_hom_esc", "normal_muj_esc", "ni_normal_total_esc", "egre_normal_total_esc"),
    "pos": ("alum_pos_esc", "pos_hombres_esc", "pos_mujeres_esc", "ni_pos_totales_esc", "egre_pos_total_esc"),
}


def _sin_acentos(t) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", str(t)) if unicodedata.category(c) != "Mn").upper()


def a_plata(lector) -> dict:
    esc = lector.csv("educacion_superior_escolarizada", ARCHIVOS[0]["archivo"])
    esc = esc[esc["cve_entidad"].isin(PENINSULA)].copy()  # recorte a la península
    if esc.empty:
        raise ValueError("El CSV de la SEP no trae Campeche, Yucatán ni Quintana Roo.")
    suma = lambda i: esc[[NIVELES[n][i] for n in NIVELES]].fillna(0).sum(axis=1)  # noqa: E731
    esc["matricula"], esc["hombres"], esc["mujeres"] = suma(0), suma(1), suma(2)
    esc["nuevo_ingreso"], esc["egresados"] = suma(3), suma(4)
    escuelas = esc[["cve_entidad", "entidad", "cve_municipio", "municipio", "cve_localidad", "localidad",
                    "escuela", "cv_control", "control", "modalidad",
                    "matricula", "mujeres", "hombres", "nuevo_ingreso", "egresados"]].copy()
    escuelas["fecha_obtencion"] = lector.fecha("educacion_superior_escolarizada")

    anu = lector.excel("anuario_anuies", ARCHIVOS[1]["archivo"])
    anu["clave"] = anu["ENTIDAD"].map(_sin_acentos)
    filas = []
    for cve, nombre in PENINSULA.items():
        r = anu[anu["clave"] == _sin_acentos(nombre)]
        if r.empty:
            raise ValueError(f"El anuario no trae la entidad {nombre}.")
        r = r.iloc[0]
        filas.append(dict(cve_entidad=cve, entidad=nombre, matricula=r["Matrícula Total"], mujeres=r["Matrícula Mujeres"],
                          hombres=r["Matrícula Hombres"], nuevo_ingreso=r["Nuevo Ingreso Total"], egresados=r["Egresados Total"]))
    anuario = pd.DataFrame(filas)

    ref = pd.DataFrame([dict(cve_entidad=k[0], cve_municipio=k[1], lat=v[0], lon=v[1], coord_origen="cabecera municipal aproximada")
                        for k, v in CABECERAS_APROX.items()])
    return {
        "sep_educacion_superior_escuelas": (escuelas, None),
        "anuies_anuario_entidad": (anuario, None),
        "ref_municipios_peninsula": (ref, {"lat": "lat", "lon": "lon"}),
    }


def a_oro(leer_plata) -> pd.DataFrame:
    esc = leer_plata("sep_educacion_superior_escuelas")
    anu = leer_plata("anuies_anuario_entidad")
    ref = leer_plata("ref_municipios_peninsula")
    cct = leer_plata("sep_centros_trabajo_yucatan")  # lo carga el subtema instituciones_educativas
    cct = cct[(cct["latitud"] > 19) & (cct["longitud"] < -86)]
    med = cct.groupby("cve_municipio")[["latitud", "longitud"]].median()

    mun = esc.groupby(["cve_entidad", "entidad", "cve_municipio", "municipio"], as_index=False).agg(
        matricula=("matricula", "sum"), mujeres=("mujeres", "sum"), hombres=("hombres", "sum"),
        nuevo_ingreso=("nuevo_ingreso", "sum"), egresados=("egresados", "sum"), escuelas=("escuela", "nunique"))
    ref = ref.set_index(["cve_entidad", "cve_municipio"])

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

    ent_a = mun.groupby(["cve_entidad", "entidad"], as_index=False)[["matricula", "mujeres", "hombres", "nuevo_ingreso", "egresados"]].sum()
    ent_a["nivel"], ent_a["ciclo"] = "entidad", "2024-2025"
    ent_b = anu.copy()
    ent_b["nivel"], ent_b["ciclo"] = "entidad", "2025-2026"

    oro = pd.concat([mun, ent_a, ent_b], ignore_index=True)
    fecha = esc["fecha_obtencion"].iloc[0]
    oro.insert(0, "viz_id", VIZ_ID)
    oro["fuente_primaria"], oro["fuente_secundaria"] = FUENTE_PRIMARIA, FUENTE_SECUNDARIA
    oro["institucion"], oro["fecha_obtencion"], oro["responsable"] = INSTITUCION, fecha, RESPONSABLE
    cols = ["viz_id", "nivel", "ciclo", "cve_entidad", "entidad", "cve_municipio", "municipio", "lat", "lon", "coord_origen",
            "escuelas", "matricula", "mujeres", "hombres", "nuevo_ingreso", "egresados",
            "fuente_primaria", "fuente_secundaria", "institucion", "fecha_obtencion", "responsable"]
    return oro[cols]


CIFRAS = {
    # matrícula de Yucatán en cada fuente
    "primaria": lambda o: o[(o.nivel == "entidad") & (o.ciclo == "2024-2025") & (o.cve_entidad == 31)]["matricula"].sum(),
    "secundaria": lambda o: o[(o.nivel == "entidad") & (o.ciclo == "2025-2026") & (o.cve_entidad == 31)]["matricula"].sum(),
}
