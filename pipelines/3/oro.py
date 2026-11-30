"""Plata -> cuatro tablas de oro; publicación atómica con validación previa."""
import json
import pandas as pd
from sqlalchemy import text
from shapely import wkt
from shapely.geometry import mapping
from shapely.ops import transform
from pyproj import Transformer
from . import _almacen_e3 as a

META={
 'crecimiento_densidad':('Crecimiento poblacional y densidad territorial','INEGI CPV 2020','INEGI CPV 2010','INEGI','2026-11-22','Kanasín pasó de 767.9 a 1,335.1 hab/km² y superó a Mérida en 2020.'),
 'ranking_crecimiento':('Crecimiento poblacional en la península de Yucatán','INEGI EIC 2025, tasa media anual 2020–2025','CONAPO 1990–2040 (contraste de proyecciones); marco INEGI generalizado','INEGI / CONAPO','2026-11-28','Quintana Roo registra 2.2% anual, Yucatán 1.4% y Campeche 0.8%. Se comparan habitantes de viviendas particulares habitadas, no tasas acumuladas.'),
 'poblacion_joven':('Municipios con mayor concentración de población joven','CONAPO reconstrucción y proyecciones municipales 1990–2040','INEGI CPV 2020; marco INEGI generalizado','CONAPO / INEGI','2026-11-22','Las proporciones y los números absolutos de jóvenes de 15–29 años describen dimensiones distintas. Después de 2020 son proyecciones.'),
 'expansion_merida':('Expansión urbana en Mérida','Aguilar, Flores-Espinosa y Hernández (EURE, 2025), fig. 1 y tabla 1','INEGI CPV 2010 y 2020','EURE / INEGI','2026-11-22','La superficie urbanizada metropolitana pasó de 21,103 a 42,187 ha entre 2000 y 2020; el mapa publicado muestra conjuntamente los cuatro periodos.'),
}

def geo(con,nombre,campo):
    if con.dialect.name=='postgresql':
        return pd.read_sql(text(f'SELECT {campo},ST_AsGeoJSON(ST_Transform(geom,4326),9) AS geometry FROM plata."3.{nombre}"'),con)
    # Solo para prueba portable de la lógica, no es una fuente alternativa.
    df=a.leer_tabla('3.'+nombre,'plata',con); t=Transformer.from_crs(32616,4326,always_xy=True).transform
    return pd.DataFrame({campo:df[campo], 'geometry':df.wkt_32616.map(lambda v:json.dumps(mapping(transform(t,wkt.loads(v)))))})

def tablas(con):
    def leer(n): return a.leer_tabla('3.'+n,'plata',con)
    dens=leer('censos'); ranking=leer('eic_estados').merge(geo(con,'geometria_estatal','cve_ent'),on='cve_ent',validate='one_to_one')
    ranking=ranking.sort_values('tasa_anual_pct',ascending=False).reset_index(drop=True); ranking['puesto']=ranking.index+1
    joven=leer('jovenes').assign(fila_tipo='dato'); g=geo(con,'geometria_municipal','cvegeo').assign(fila_tipo='geometria'); joven=pd.concat([joven,g],ignore_index=True)
    urbana=pd.concat([leer('urbana_periodos').assign(fila_tipo='periodo'),leer('urbana_municipios').assign(fila_tipo='municipio')],ignore_index=True)
    out=dict(zip(a.IDS,[dens,ranking,joven,urbana]))
    for k,df in out.items():
        titulo,fp,fs,inst,fecha,lectura=META[k]
        out[k]=df.assign(viz_id='3.'+k,subtema=titulo,fuente_primaria=fp,fuente_secundaria=fs,institucion=inst,fecha_obtencion=fecha,responsable='Gael Lara',lectura=lectura)
    return out

def construir():
    from .validacion import validar_tablas
    with a.motor().begin() as con:
        a.esquema(con,'oro'); out=tablas(con); validar_tablas(out)
        for k,df in out.items(): a.escribir(con,'3.'+k,df,'oro')
    return {k:len(v) for k,v in out.items()}

def leer(viz_id):
    if viz_id not in ['3.'+k for k in a.IDS]: raise ValueError(viz_id)
    df=a.leer_tabla(viz_id,'oro')
    if df.empty: raise ValueError('Tabla oro vacía '+viz_id)
    return df


from .natalidad import preparar_oro

META_JOSUE = {
    "natalidad": (
        "El pulso de Yucatán", "SINAC 2008–2023 (RIISP/INSP)", "INSP",
        "Nacimientos certificados por año y municipio de residencia de la madre.",
        "nacimientos-agregados.csv", 25318,
    ),
    "alfabetizacion": (
        "La biblioteca de Yucatán", "IEAEY, cuadro 6.22 del Anuario 2017", "IEAEY",
        "Adultos alfabetizados por el programa en 2016. El cuadro reproduce registros del IEAEY.",
        "yuc-anuario-ieaey.pdf", 2279,
    ),
}


def construir_josue():
    from .validacion import validar_tablas_josue

    with a.motor().begin() as con:
        a.esquema(con, "oro")
        mapa = a.leer_tabla("3.geometria_josue", "plata", con)
        tablas = {}
        for slug, (titulo, fuente, institucion, lectura, archivo, _) in META_JOSUE.items():
            datos = a.leer_tabla(f"3.{slug}", "plata", con)
            if slug == "natalidad":
                datos = preparar_oro(datos, mapa)
            else:
                datos = datos.merge(mapa.drop(columns="geometry"), on="clave_municipio", validate="one_to_one")
            tablas[slug] = datos.assign(
                viz_id=f"3.{slug}", subtema=titulo, fuente_primaria=fuente,
                fuente_secundaria=a.MANIFEST_JOSUE[a.MAPA_JOSUE]["fuente"], institucion=institucion,
                fecha_obtencion=a.MANIFEST_JOSUE[archivo]["fecha_obtencion"], responsable="Josué Chan",
                lectura=lectura,
            )
        resultado = validar_tablas_josue(tablas)
        a.escribir(con, "3.geometria_josue", mapa, "oro")
        for slug, datos in tablas.items():
            a.escribir(con, f"3.{slug}", datos, "oro")
    return resultado


def leer_josue(slug, con=None):
    if slug not in META_JOSUE:
        raise ValueError(slug)
    if con is None:
        with a.motor().connect() as conexion:
            return leer_josue(slug, conexion)
    datos = a.leer_tabla(f"3.{slug}", "oro", con)
    mapa = a.leer_tabla("3.geometria_josue", "oro", con)
    if len(mapa) != 106 or set(mapa.clave_municipio) != a.CLAVES_JOSUE:
        raise ValueError("El mapa publicado no incluye los 106 municipios")
    features = [
        {"type": "Feature", "id": clave, "properties": {}, "geometry": json.loads(geo)}
        for clave, geo in mapa[["clave_municipio", "geometry"]].itertuples(index=False, name=None)
    ]
    datos.attrs["geojson"] = {"type": "FeatureCollection", "features": features}
    return datos
