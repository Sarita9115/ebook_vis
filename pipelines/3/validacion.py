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
    n=t['natalidad']; claves={f'31{i:03}' for i in range(1,107)}
    exige(len(n)==20352 and set(n.clave_municipio)==claves and set(n.anio)==set(range(2008,2024)) and set(n.mes)==set(range(1,13)), 'natalidad cobertura')
    exige(not n.duplicated(['clave_municipio','anio','mes']).any() and n.nacimientos.ge(0).all() and n.groupby(['clave_municipio','anio']).mes.nunique().eq(12).all(), 'natalidad claves y meses')
    cerca(n.nacimientos.sum(),522965,0,'total del agregado SINAC entregado')
    f=t['alfabetizacion']; exige(len(f)==106 and set(f.clave_municipio)==claves and not f.clave_municipio.duplicated().any() and set(f.anio)=={2016} and f.adultos_alfabetizados.ge(0).all(),'alfabetización cobertura')
    cerca(f.adultos_alfabetizados.sum(),2279,0,'IEAEY cuadro 6.22')
    for slug,df in [('natalidad',n),('alfabetizacion',f)]:
        g=df[df.geometry.notna()]; exige(len(g)==106 and set(g.clave_municipio)==claves,slug+' geometrías')
        exige(df.lat.between(19,23).all() and df.lon.between(-92,-86).all(),slug+' coordenadas')
        for v in g.geometry:
            geom=shape(json.loads(v)); exige(not geom.is_empty and geom.geom_type in ('Polygon','MultiPolygon'),slug+' geometría no poligonal')
    edu=t['educacion_superior']; ent=edu[edu.nivel.eq('entidad')]; mun=edu[edu.nivel.eq('municipio')]
    exige(set(edu.cve_entidad)=={4,23,31} and len(ent)==6 and not ent.duplicated(['cve_entidad','ciclo']).any() and not mun.duplicated(['cve_entidad','cve_municipio','ciclo']).any(),'educación cobertura')
    exige(edu.matricula.ge(0).all() and not mun.empty,'educación matrícula')
    for ciclo,ref in [('2024-2025',79353),('2025-2026',93345)]:
        cerca(ent.loc[ent.cve_entidad.eq(31)&ent.ciclo.eq(ciclo),'matricula'].iloc[0],ref,0,'matrícula Yucatán '+ciclo)
    inst=t['instituciones_educativas']; exige(set(inst.fuente)=={'DENUE','SEP'} and set(inst.cve_entidad)=={31} and set(inst.cve_municipio)=={50},'instituciones cobertura')
    exige(inst.lat.notna().all() and inst.lon.notna().all() and inst.lat.between(19,23).all() and inst.lon.between(-92,-86).all(),'instituciones coordenadas')
    cerca(inst.fuente.eq('DENUE').sum(),1145,0,'DENUE Mérida'); cerca(inst.fuente.eq('SEP').sum(),1689,0,'SEP Mérida')
    exige(not {str(c).lower() for c in inst.columns}&{'curp','rfc','mail','correo','telefono','celular','nombre_contacto'},'campos de contacto en oro')
    exige(set(t)==set(a.IDS),'ocho tablas de oro requeridas')
    for k,df in t.items():
        exige(df.viz_id.eq('3.'+k).all(),'viz_id'); exige(df[['fuente_primaria','fuente_secundaria','institucion','fecha_obtencion','responsable','lectura']].notna().all().all(),'metadatos incompletos')
    exige(len({df.fuente_primaria.iloc[0] for df in t.values()})==len(a.IDS),'primarias duplicadas en el equipo')
    return {k:len(v) for k,v in t.items()}

def validar():
    from .oro import leer
    r=validar_tablas({k:leer('3.'+k) for k in a.IDS}); print('Validación oro:',r); return r
