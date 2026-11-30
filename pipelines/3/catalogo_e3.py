"""Catálogo compartido: reemplaza únicamente las cuatro filas de nuestros viz_id.
Se conservan otras filas y columnas; detalles de archivos en oro."""
import pandas as pd
from sqlalchemy import inspect,text
from . import _almacen_e3 as a
from .oro import META, leer
from .validacion import validar, cerca

# primaria, secundaria, valores de referencia contrastados con la fuente; no streaming artificial.
REFERENCIAS={
'crecimiento_densidad': [('primaria','702825198046.pdf','1335.1','0.05','Kanasín, hab/km² 2020'),('secundaria','702825003373.pdf','1955577','0','Yucatán, población 2010')],
'ranking_crecimiento': [('primaria','eic_tasas_peninsula.csv','1.4','0','Tasa anual Yucatán, INEGI'),('primaria','conjunto_de_datos_eic2025_105_csv.zip','2502326','0','Misma fuente EIC, estimación 2025'),('secundaria','data-2026-11-22.csv','1.241172','0.000001','Tasa anual CONAPO Yucatán 2020–2025; contraste, no mezcla de estimadores'),('secundaria','estados_peninsula_generalizados.geojson','3','0','Polígonos simplificados')],
'poblacion_joven': [('primaria','data-2026-11-22.csv','627901','0','Suma jóvenes 15–29 Yucatán 2025'),('secundaria','702825198046.pdf','995129','0','Mérida censo 2020'),('secundaria','municipios_yucatan_generalizados.geojson','106','0','Geometrías')],
'expansion_merida': [('primaria','0250-7161-eure-51-153-1c.pdf','42186.63','0.005','Superficie urbanizada en 2020, ha'),('secundaria','702825198046.pdf','995129','0','Mérida población censal 2020'),('secundaria','702825003373.pdf','1955577','0','Población censal estatal 2010')],
}
def filas():
    fuentes={m['archivo']:m for m in a.MANIFEST}; out=[]
    for slug,refs in REFERENCIAS.items():
        for papel,archivo,val,tol,nota in refs:
            f=fuentes[archivo]
            out.append(dict(equipo='3',subtema=META[slug][0],viz_id='3.'+slug,papel=papel,enlace=f['enlace'],valor_referencia=val or None,tolerancia=tol or None,streaming='no',estado='validado_snapshot',archivo=archivo,fuente=f['fuente'],fecha_obtencion=f['fecha_obtencion'],responsable='Gael Lara',formato=archivo.rsplit('.',1)[-1],peso_bytes=f['bytes'],sha256=f['sha256'],objeto_bronce=f['objeto'],nota=nota))
    return pd.DataFrame(out)

CAMPOS=['equipo','subtema','viz_id','papel','enlace','valor_referencia','tolerancia','streaming','estado']
EXTRA={
    'formato':'text','peso_mb':'double precision','fecha_obtencion':'text',
    'responsable':'text','institucion':'text','crs':'text','confidencial':'text',
    'prefijo_bronce':'text','valor_publicado':'double precision','motivos':'text',
    'fecha_validacion':'timestamptz',
}

def resultados():
    """Cifras calculadas desde oro; nunca copiar el valor de referencia como observado."""
    d=leer('3.crecimiento_densidad'); r=leer('3.ranking_crecimiento'); j=leer('3.poblacion_joven'); e=leer('3.expansion_merida')
    mer=float(d.loc[(d.cvegeo=='31050') & (d.anio==2020),'poblacion'].iloc[0]); cpv10=float(d.loc[d.anio==2010,'poblacion'].sum())
    k=float(d.loc[(d.cvegeo=='31041') & (d.anio==2020),'densidad'].iloc[0]); ry=r.loc[r.cve_ent=='31'].iloc[0]
    jdata=j[j.fila_tipo=='dato']; jm=float(jdata.loc[(jdata.cvegeo=='31050') & (jdata.anio==2020),'censo_2020'].iloc[0]); ep=e[e.fila_tipo=='periodo']
    return {
        ('crecimiento_densidad','702825198046.pdf'):k,('crecimiento_densidad','702825003373.pdf'):cpv10,
        ('ranking_crecimiento','eic_tasas_peninsula.csv'):float(ry.tasa_anual_pct),('ranking_crecimiento','conjunto_de_datos_eic2025_105_csv.zip'):float(ry.poblacion_2025),
        ('ranking_crecimiento','data-2026-11-22.csv'):float(ry.conapo_tasa_anual_pct),('ranking_crecimiento','estados_peninsula_generalizados.geojson'):len(r),
        ('poblacion_joven','data-2026-11-22.csv'):float(jdata.loc[jdata.anio==2025,'jovenes'].sum()),('poblacion_joven','702825198046.pdf'):jm,
        ('poblacion_joven','municipios_yucatan_generalizados.geojson'):int((j.fila_tipo=='geometria').sum()),
        ('expansion_merida','0250-7161-eure-51-153-1c.pdf'):float(ep.loc[ep.anio==2020,'hectareas'].iloc[0]),
        ('expansion_merida','702825198046.pdf'):mer,('expansion_merida','702825003373.pdf'):cpv10,
    }

def publicar():
    validar(); d=filas(); valores=resultados()
    d['valor_publicado']=[valores[(row.viz_id.split('.',1)[1],row.archivo)] for row in d.itertuples()]
    for row in d.itertuples():
        cerca(row.valor_publicado,float(row.valor_referencia),float(row.tolerancia),row.viz_id+' '+row.archivo)
    d['peso_mb']=d.peso_bytes/1_000_000
    d['prefijo_bronce']=d.objeto_bronce.str.rsplit('/',n=1).str[0]+'/'
    d['institucion']=d.viz_id.map(lambda v:META[v.split('.',1)[1]][3])
    d['crs']=d.viz_id.map(lambda x:'EPSG:4326' if x.endswith(('ranking_crecimiento','poblacion_joven')) else None)
    d['confidencial']='no'; d['motivos']=d.nota; d['fecha_validacion']=pd.Timestamp.now(tz='UTC')
    # Una primaria por viz_id; todos los enlaces y mediciones quedan en el detalle.
    base=d[~((d.papel=='primaria') & d.duplicated(['viz_id','papel']))][CAMPOS+list(EXTRA)].copy()
    with a.motor().begin() as con:
        a.esquema(con,'oro'); a.escribir(con,'3.catalogo_fuentes',d,'oro')
        if con.dialect.name=='postgresql':
            definicion=', '.join(f'"{k}" text' for k in CAMPOS)
            con.execute(text(f'CREATE TABLE IF NOT EXISTS oro.catalogo ({definicion})'))
            # El esquema compartido usa los mismos nombres que pipelines/6/_almacen.py.
            for k,tipo in EXTRA.items():
                con.execute(text(f'ALTER TABLE oro.catalogo ADD COLUMN IF NOT EXISTS "{k}" {tipo}'))
        if inspect(con).has_table('catalogo',schema='oro'):
            cols={x['name']:x for x in inspect(con).get_columns('catalogo',schema='oro')}
            if not set(CAMPOS)<=set(cols): raise ValueError('oro.catalogo incompatible: faltan columnas oficiales')
            # Verificar primarias duplicadas fuera de los cuatro viz_id; no borrar sus filas.
            ids={'3.'+k for k in a.IDS}
            otras=con.execute(text("SELECT viz_id,enlace FROM oro.catalogo WHERE equipo='3' AND papel='primaria'")).all()
            for viz_id,enlace in otras:
                if viz_id not in ids and enlace in set(base.loc[base.papel=='primaria','enlace']):
                    raise ValueError(f'Fuente primaria repetida con {viz_id}: {enlace}')
            for k in a.IDS: con.execute(text('DELETE FROM oro.catalogo WHERE viz_id=:v'),{'v':'3.'+k})
            insert=base[[k for k in base.columns if k in cols]].copy()
            if str(cols['streaming']['type']).upper()=='BOOLEAN': insert['streaming']=False
            insert.to_sql('catalogo',con,schema='oro',if_exists='append',index=False)
        else: base.to_sql('catalogo',con,schema='oro',if_exists='fail',index=False)
    return {'detalle':len(d),'catalogo':len(base)}


def publicar_josue():
    from .oro import META_JOSUE, leer_josue
    from .validacion import validar_tablas_josue

    with a.motor().begin() as con:
        tablas = {slug: leer_josue(slug, con) for slug in META_JOSUE}
        validar_tablas_josue(tablas)
        definicion = ", ".join(f'"{campo}" text' for campo in CAMPOS)
        con.execute(text(f"CREATE TABLE IF NOT EXISTS oro.catalogo ({definicion})"))
        for campo, tipo in EXTRA.items():
            con.execute(text(f'ALTER TABLE oro.catalogo ADD COLUMN IF NOT EXISTS "{campo}" {tipo}'))
        cols = {d["name"]: d for d in inspect(con).get_columns("catalogo", schema="oro")}
        ids = {f"3.{slug}" for slug in META_JOSUE}
        primarias = {a.MANIFEST_JOSUE[meta[4]]["enlace"] for meta in META_JOSUE.values()}
        existentes = con.execute(text(
            "SELECT viz_id,enlace FROM oro.catalogo WHERE equipo='3' AND papel='primaria'"
        ))
        for viz_id, enlace in existentes:
            if viz_id not in ids and enlace in primarias:
                raise ValueError(f"Fuente primaria repetida con {viz_id}: {enlace}")

        filas = []
        for slug, (titulo, _, institucion, lectura, archivo, referencia) in META_JOSUE.items():
            datos = tablas[slug]
            total = (datos.loc[datos.anio.eq(2023), "nacimientos"].sum() if slug == "natalidad"
                     else datos.adultos_alfabetizados.sum())
            for papel, nombre, esperado, observado in [
                ("primaria", archivo, referencia, total),
                ("secundaria", a.MAPA_JOSUE, 106, datos.clave_municipio.nunique()),
            ]:
                fuente = a.MANIFEST_JOSUE[nombre]
                filas.append(dict(
                    equipo="3", subtema=titulo, viz_id=f"3.{slug}", papel=papel,
                    enlace=fuente["enlace"], valor_referencia=str(esperado), tolerancia="0",
                    streaming=False if str(cols["streaming"]["type"]).upper() == "BOOLEAN" else "no",
                    estado="validado_snapshot", formato=nombre.rsplit(".", 1)[1],
                    peso_mb=fuente["bytes"] / 1_000_000, fecha_obtencion=fuente["fecha_obtencion"],
                    responsable="Josué Chan", institucion=institucion, crs="EPSG:4326",
                    confidencial="no", prefijo_bronce=fuente["objeto"].rsplit("/", 1)[0] + "/",
                    valor_publicado=float(observado), motivos=lectura,
                    fecha_validacion=pd.Timestamp.now(tz="UTC"),
                ))
        for viz_id in ids:
            con.execute(text("DELETE FROM oro.catalogo WHERE viz_id=:id"), {"id": viz_id})
        pd.DataFrame(filas).to_sql("catalogo", con, schema="oro", if_exists="append", index=False)
    return {"catalogo": len(filas)}
