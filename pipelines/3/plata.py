"""MinIO -> tablas limpias en plata. Temporal solo para parsers PDF/ZIP, nunca una fuente local."""
import json,tempfile
from pathlib import Path
import pandas as pd
from shapely.geometry import shape
from shapely.ops import transform
from pyproj import Transformer
from sqlalchemy import text
from . import _almacen_e3 as a, extraccion as ex, extraccion_v2 as v2
from .ingesta import obtener

# Los límites simplificados se reproyectan a UTM16N en plata.
def geometria(path,campo):
    t=Transformer.from_crs(4326,32616,always_xy=True).transform
    features=json.loads(path.read_text(encoding='utf-8'))['features']; rows=[]
    for f in features:
        g=shape(f['geometry']); g=transform(t,g)
        if not g.is_valid:
            from shapely import make_valid
            g=make_valid(g)
        if g.is_empty or g.geom_type not in ('Polygon','MultiPolygon'): raise ValueError('Geometría inválida '+str(f['properties']))
        rows.append({campo:str(f['properties'][campo]).zfill(5 if campo=='cvegeo' else 2),'wkt_32616':g.wkt})
    return pd.DataFrame(rows)

def extraer(src):
    dens=ex.densidad(src)
    # CONAPO únicamente Yucatán para jóvenes. Ranking: EIC oficial 3 entidades.
    joven=ex.joven(src,dens)
    ranking=ex.ranking(src).drop(columns=['tasa_anual_pct','periodo'])
    tasas=pd.read_csv(src/'eic_tasas_peninsula.csv',dtype={'cve_ent':str}); ranking['cve_ent']=ranking.cve_ent.astype(str).str.zfill(2)
    ranking=ranking.merge(tasas,on='cve_ent',validate='one_to_one')
    # Serie CONAPO solo de península como contraste de la tasa INEGI (no mezcla estimadores).
    d=pd.read_csv(src/'data-2026-11-22.csv',usecols=['CLAVE_ENT','ANO','POB_TOTAL'])
    d=d[d.CLAVE_ENT.isin([4,23,31]) & d.ANO.isin([2020,2025])]
    p=d.groupby(['CLAVE_ENT','ANO']).POB_TOTAL.sum().unstack(); p['conapo_tasa_anual_pct']=((p[2025]/p[2020])**.2-1)*100
    ranking['conapo_tasa_anual_pct']=ranking.cve_ent.astype(int).map(p.conapo_tasa_anual_pct)
    urb=ex.expansion(src,dens); mun=pd.DataFrame(v2.MUNICIPIOS_METRO,columns=['municipio','crecimiento_ha','area_urbana_2020'])
    return {'censos':dens,'jovenes':joven,'eic_estados':ranking,'urbana_periodos':urb,'urbana_municipios':mun,'geometria_municipal':geometria(src/'municipios_yucatan_generalizados.geojson','cvegeo'),'geometria_estatal':geometria(src/'estados_peninsula_generalizados.geojson','cve_ent')}

def construir():
    cliente=a.s3()
    with tempfile.TemporaryDirectory(prefix='e3-bronce-') as tmp:
        src=Path(tmp)
        for m in a.MANIFEST: (src/m['archivo']).write_bytes(obtener(cliente,m))
        tablas=extraer(src)
    with a.motor().begin() as con:
        a.esquema(con,'plata')
        for nombre,df in tablas.items():
            a.escribir(con,'3.'+nombre,df,'plata')
            if nombre.startswith('geometria_') and con.dialect.name=='postgresql':
                # PostGIS materializa un vector UTM real; WKT conserva trazabilidad y permite pruebas portables.
                con.execute(text(f'ALTER TABLE plata."3.{nombre}" ADD COLUMN IF NOT EXISTS geom geometry(Geometry,32616)'))
                con.execute(text(f'UPDATE plata."3.{nombre}" SET geom=ST_GeomFromText(wkt_32616,32616)'))
    return {k:len(v) for k,v in tablas.items()}


from shapely.geometry import MultiPolygon, mapping
from shapely.geometry.polygon import orient
from .ingesta import descargar_josue


def geometria_josue(ruta):
    registros = []
    for feature in json.loads(ruta.read_text(encoding="utf-8"))["features"]:
        clave = str(feature["id"])
        geo = shape(feature["geometry"])
        x0, y0, x1, y1 = geo.bounds
        municipio = feature["properties"]["municipio"]
        if (not municipio or geo.is_empty or geo.geom_type not in {"Polygon", "MultiPolygon"}
                or not (-94 < x0 < x1 < -87 and 19 < y0 < y1 < 23)):
            raise ValueError(f"Geometría WGS84 inválida: {clave}")
        centro = geo.representative_point()
        if geo.geom_type == "Polygon":
            geo = orient(geo, sign=-1)
        else:
            geo = MultiPolygon([orient(p, sign=-1) for p in geo.geoms])
        registros.append((clave, municipio, centro.y, centro.x, json.dumps(mapping(geo), separators=(",", ":"))))
    mapa = pd.DataFrame(registros, columns=["clave_municipio", "municipio", "lat", "lon", "geometry"])
    if len(mapa) != 106 or set(mapa.clave_municipio) != a.CLAVES_JOSUE:
        raise ValueError("La cartografía debe incluir una geometría por cada municipio de Yucatán")
    return mapa


def construir_josue():
    with descargar_josue(a.s3(), a.MANIFEST_JOSUE) as rutas:
        mapa = geometria_josue(rutas[a.MAPA_JOSUE])
        nacimientos = pd.read_csv(rutas["nacimientos-agregados.csv"], dtype={"clave_municipio": str})
        alfabetizacion = ex.extraer_cuadro(rutas["yuc-anuario-ieaey.pdf"], mapa)
    tablas = {"geometria_josue": mapa, "natalidad": nacimientos, "alfabetizacion": alfabetizacion}
    with a.motor().begin() as con:
        a.esquema(con, "plata")
        for slug, datos in tablas.items():
            a.escribir(con, f"3.{slug}", datos, "plata")
    return {slug: len(datos) for slug, datos in tablas.items()}
