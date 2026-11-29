"""Parseo de las fuentes originales recuperadas de MinIO a temporales de ejecución."""
import argparse, base64, re, zipfile
from pathlib import Path
import fitz
import pandas as pd

IDS = ['crecimiento_densidad','ranking_crecimiento','poblacion_joven','expansion_merida']
# Tabulado INEGI: tasa media anual de población en viviendas particulares habitadas.
# Transcripción de las filas peninsulares de 2020-2025, no crecimiento acumulado.
TASAS = {4:0.8,23:2.2,31:1.4}
TASA_URL = 'https://www.inegi.org.mx/app/tabulados/interactivos/?pxq=Poblacion_Poblacion_03_304f9bc3-c135-4a2c-9600-8d27b69fa256'
# EURE 2025, figura 1 (p.8) y tabla 1 (p.9), transcripción verificada.
URBANA = {1993:7931.19,2000:21103.13,2010:33079.19,2020:42186.63}
METRO = ['Acanceh','Chicxulub Pueblo','Conkal','Hunucmá','Ixil','Kanasín','Mérida','Progreso','Samahil','Timucuy','Tixkokob','Tixpéhual','Ucú','Umán']

def num(s): return float(s.replace(' ',''))

def densidad(src):
    rows=[]
    with fitz.open(src/'702825003373.pdf') as doc:
        for i in range(12,224,2):
            t=doc[i].get_text(); m=re.search(r'Municipio: (.*?) \((\d{3})\)',t)
            p=re.search(r'Población total:\s*([\d ]+)',t); de=re.search(r'Densidad de población \(hab./km²\):\s*([\d.]+)',t)
            rows.append(dict(cvegeo='31'+m[2],municipio=m[1],anio=2010,poblacion=int(num(p[1])),densidad=num(de[1]),superficie_km2=None,pagina_pdf=i+1))
    names={r['cvegeo']:r['municipio'] for r in rows}
    with fitz.open(src/'702825198046.pdf') as doc:
        for i in range(9,115):
            t=doc[i].get_text(); m=re.search(r'(?m)^([A-ZÁÉÍÓÚÜÑ ]+)\n(\d{3})\s*$',t)
            p=re.search(r'Población total\s*([\d ]+)',t); de=re.search(r'del\s+territorio estatal\s*([\d .]+)\n([\d .]+)\n',t)
            k='31'+m[2]
            rows.append(dict(cvegeo=k,municipio=names[k],anio=2020,poblacion=int(num(p[1])),densidad=num(de[2]),superficie_km2=num(de[1]),pagina_pdf=i+1))
    d=pd.DataFrame(rows); assert len(d)==212 and not d.duplicated(['cvegeo','anio']).any()
    assert d.groupby('anio').poblacion.sum().to_dict()=={2010:1955577,2020:2320898}
    # La densidad oficial se conserva; la superficie 2010 no figura en el documento.
    d['densidad_yucatan']=d.anio.map({2010:49.5,2020:58.7})
    p=d.pivot(index='cvegeo',columns='anio',values='poblacion'); d['crecimiento_2010_2020']=d.cvegeo.map((p[2020]/p[2010]-1)*100)
    assert d.loc[(d.cvegeo=='31041')&(d.anio==2020),'densidad'].iat[0]==1335.1
    return d

def ranking(src):
    with zipfile.ZipFile(src/'conjunto_de_datos_eic2025_105_csv.zip') as z:
        path=next(n for n in z.namelist() if n.startswith('conjunto_de_datos/') and n.endswith('.csv'))
        d=pd.read_csv(z.open(path),encoding='latin1',usecols=['CVE_ENT','CVE_MUN','CVE_LOC','NOM_ENT','ESTIMADOR','POBTOT'])
    d=d[(d.CVE_MUN==0)&(d.CVE_LOC==0)&d.CVE_ENT.isin(TASAS)]
    d=d.pivot(index=['CVE_ENT','NOM_ENT'],columns='ESTIMADOR',values='POBTOT').reset_index().rename(columns={'CVE_ENT':'cve_ent','NOM_ENT':'estado','Valor':'poblacion_2025','Límite inferior de confianza':'limite_inferior','Límite superior de confianza':'limite_superior','Error estándar':'error_estandar','Coeficiente de variación':'coef_variacion'})
    d['tasa_anual_pct']=d.cve_ent.map(TASAS); d['periodo']='2020–2025'
    assert len(d)==3 and (d.limite_inferior<=d.poblacion_2025).all() and (d.poblacion_2025<=d.limite_superior).all()
    return d

def joven(src,dens):
    d=pd.read_csv(src/'data-2026-11-22.csv',usecols=['CLAVE','CLAVE_ENT','NOM_MUN','SEXO','ANO','POB_TOTAL','POB_015_019','POB_20_24','POB_25_29'])
    d=d[d.CLAVE_ENT==31].copy(); assert not d.duplicated(['CLAVE','ANO','SEXO']).any(); assert set(d.SEXO)=={'HOMBRES','MUJERES'}
    d['jovenes']=d[['POB_015_019','POB_20_24','POB_25_29']].sum(axis=1)
    d=d.groupby(['CLAVE','NOM_MUN','ANO'],as_index=False)[['POB_TOTAL','jovenes']].sum().rename(columns={'CLAVE':'cvegeo','NOM_MUN':'municipio','ANO':'anio','POB_TOTAL':'poblacion'})
    d['cvegeo']=d.cvegeo.astype(str).str.zfill(5);d['porcentaje']=100*d.jovenes/d.poblacion; d['tipo']=d.anio.map(lambda x:'Reconstrucción' if x<=2020 else 'Proyección')
    d['censo_2020']=d.cvegeo.map(dens[dens.anio==2020].set_index('cvegeo').poblacion)
    assert len(d)==106*51 and d.porcentaje.between(0,100).all() and d.censo_2020.notna().all()
    return d

def expansion(src,dens):
    with fitz.open(src/'0250-7161-eure-51-153-1c.pdf') as doc:
        page=doc[7]; xref=page.get_images(full=True)[0][0]; obj=doc.extract_image(xref)
        uri='data:image/'+obj['ext']+';base64,'+base64.b64encode(obj['image']).decode()
    metro=dens[dens.municipio.isin(METRO)].groupby('anio').poblacion.sum(); assert dens[dens.municipio.isin(METRO)].cvegeo.nunique()==14
    d=pd.DataFrame({'anio':list(URBANA),'hectareas':list(URBANA.values())}); d['cambio_desde_2000']=100*(d.hectareas/URBANA[2000]-1); d['poblacion_censal_municipios']=d.anio.map(metro);d['mapa_original_uri']=None;d.loc[d.anio==2020,'mapa_original_uri']=uri
    return d

