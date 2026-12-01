"""Plata -> ocho tablas de oro; publicación atómica con validación previa."""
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
 'natalidad':('Natalidad y crecimiento poblacional de los municipios de Yucatán','RIISP/INSP SINAC 2008–2023 (agregado)','GeoBoundaries, municipios de Yucatán','INSP / GeoBoundaries','2026-11-22','Nacimientos certificados por residencia materna; no equivalen al crecimiento poblacional total.'),
 'alfabetizacion':('Comparativa de población alfabetizada en los municipios de Yucatán','IEAEY, Anuario INEGI 2017, cuadro 6.22','GeoBoundaries, municipios de Yucatán','IEAEY / INEGI','2026-11-23','En 2016 se registraron 2,279 adultos alfabetizados mediante el IEAEY; no mide a toda la población alfabetizada.'),
 'educacion_superior':('Evolución de la población con educación superior','SEP, formato 911 superior escolarizada 2024–2025','ANUIES, Anuario 2025–2026; catálogo CCT SEP','SEP / ANUIES','2026-11-11','Las matrículas de ambos ciclos tienen coberturas distintas y no representan una serie directamente comparable.'),
 'instituciones_educativas':('Disponibilidad de instituciones educativas en Yucatán','INEGI DENUE Yucatán, mayo 2026','SEP, catálogo de centros de trabajo','INEGI / SEP','2026-11-11','El mapa muestra concentración relativa en Mérida; los conteos de DENUE y SEP corresponden a universos diferentes.'),
}
RESPONSABLES={k:'Gael Lara' for k in ('crecimiento_densidad','ranking_crecimiento','poblacion_joven','expansion_merida')}
RESPONSABLES.update(natalidad='Josué',alfabetizacion='Josué',educacion_superior='Joel Alejandro Perez Yupit',instituciones_educativas='Joel Alejandro Perez Yupit')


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
    out={'crecimiento_densidad':dens,'ranking_crecimiento':ranking,'poblacion_joven':joven,'expansion_merida':urbana}
    for slug in ('natalidad','alfabetizacion','educacion_superior','instituciones_educativas'):
        out[slug]=leer(slug)
    for k,df in out.items():
        titulo,fp,fs,inst,fecha,lectura=META[k]
        out[k]=df.assign(viz_id='3.'+k,subtema=titulo,fuente_primaria=fp,fuente_secundaria=fs,institucion=inst,fecha_obtencion=fecha,responsable=RESPONSABLES[k],lectura=lectura)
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
    # pandas.attrs no se conserva en PostgreSQL; reconstruir el mapa desde oro.
    if viz_id in ('3.natalidad','3.alfabetizacion'):
        g=df.loc[df.geometry.notna(),['clave_municipio','geometry']].drop_duplicates('clave_municipio')
        if len(g)!=106: raise ValueError(f'Geometrías incompletas: {viz_id}')
        df.attrs['geojson']={'type':'FeatureCollection','features':[{'type':'Feature','id':str(r.clave_municipio),'properties':{},'geometry':json.loads(r.geometry)} for r in g.itertuples(index=False)]}
    return df
