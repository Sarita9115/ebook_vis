"""Comprobaciones explícitas de cardinalidad, claves y cifras de referencia."""
import json,math
from shapely.geometry import shape
from . import _almacen_e3 as a

def exige(cond,msg):
    if not bool(cond): raise ValueError(msg)

def cerca(x,y,tol,msg): exige(math.isfinite(float(x)) and abs(float(x)-y)<=tol,msg+f': {x} vs {y} ±{tol}')

def validar_tablas(t):
    d=t['crecimiento_densidad']; exige(len(d)==212 and not d.duplicated(['cvegeo','anio']).any(),'densidad claves'); exige(set(d.anio)=={2010,2020},'años censales'); exige(d.groupby('anio').poblacion.sum().to_dict()=={2010:1955577,2020:2320898},'población censal'); cerca(d.loc[(d.cvegeo=='31041')&(d.anio==2020),'densidad'].iloc[0],1335.1,.05,'Kanasín');
    cerca(d.loc[(d.cvegeo=='31050')&(d.anio==2020),'poblacion'].iloc[0],995129,0,'Mérida CPV 2020');
    r=t['ranking_crecimiento']; exige(set(r.cve_ent)=={'04','23','31'} and len(r)==3,'ranking solo península'); exige(r.set_index('cve_ent').tasa_anual_pct.to_dict()=={'04':.8,'23':2.2,'31':1.4},'tasas EIC'); cerca(r.loc[r.cve_ent=='31','poblacion_2025'].iloc[0],2502326,0,'estimación EIC Yucatán'); exige(((r.limite_inferior<=r.poblacion_2025)&(r.poblacion_2025<=r.limite_superior)).all(),'intervalos EIC');
    j=t['poblacion_joven']; datos=j[j.fila_tipo=='dato']; g=j[j.fila_tipo=='geometria']; exige(len(datos)==5406 and len(g)==106 and g.cvegeo.nunique()==106,'joven cardinalidad'); exige(set(datos.anio)==set(range(1990,2041)) and datos.groupby('anio').size().eq(106).all() and not datos.duplicated(['anio','cvegeo']).any(),'municipio-año único'); exige(set(datos.cvegeo)==set(g.cvegeo) and datos.porcentaje.between(0,100).all() and (datos.jovenes<=datos.poblacion).all(),'geometrías y porcentajes jóvenes'); cerca(datos[datos.anio==2025].jovenes.sum(),627901,0,'jóvenes proyección 2025');
    for serie in (g.geometry,r.geometry):
        for v in serie:
            geom=shape(json.loads(v)); exige(not geom.is_empty and geom.geom_type in ('Polygon','MultiPolygon'),'geometría no poligonal'); x0,y0,x1,y1=geom.bounds; exige(-94<x0<x1<-85 and 17<y0<y1<23,'EPSG4326 fuera de península')
    e=t['expansion_merida']; p=e[e.fila_tipo=='periodo']; m=e[e.fila_tipo=='municipio']; exige(len(p)==4 and len(m)==14 and m.municipio.nunique()==14,'expansión filas'); exige(set(p.anio)=={1993,2000,2010,2020},'expansión años'); cerca(p.loc[p.anio==2020,'hectareas'].iloc[0],42186.63,.005,'EURE 2020'); exige(p.mapa_original_uri.dropna().str.startswith('data:image/').any(),'mapa EURE');
    for k,df in t.items():
        exige(df.viz_id.eq('3.'+k).all(),'viz_id'); exige(df[['fuente_primaria','fuente_secundaria','institucion','fecha_obtencion','responsable','lectura']].notna().all().all(),'metadatos incompletos')
    exige(len({df.fuente_primaria.iloc[0] for df in t.values()})==4,'primarias duplicadas en los cuatro módulos')
    return {k:len(v) for k,v in t.items()}

def validar():
    from .oro import leer
    r=validar_tablas({k:leer('3.'+k) for k in a.IDS}); print('Validación oro:',r); return r
