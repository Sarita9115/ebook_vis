"""Conectores de producción. No hay fallback local. """
import os,json
from functools import lru_cache
from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine,text
from sqlalchemy.engine import URL

IDS=("crecimiento_densidad","ranking_crecimiento","poblacion_joven","expansion_merida")
MANIFEST=json.loads(Path(__file__).with_name('fuentes.json').read_text(encoding='utf-8'))
MANIFEST_JOSUE = {f['archivo']: f for f in MANIFEST if f.get('grupo') == 'josue'}
MANIFEST = [f for f in MANIFEST if f.get('grupo') != 'josue']
MAPA_JOSUE = "municipios_josue.geojson"
CLAVES_JOSUE = {f"31{i:03d}" for i in range(1, 107)}

BUCKET='bronze'

def s3():
    import boto3
    from botocore.config import Config
    endpoint=os.environ.get('MINIO_ENDPOINT','minio:9000')
    if not endpoint.startswith(('https://','http://')): endpoint='http://'+endpoint
    return boto3.client('s3',endpoint_url=endpoint,aws_access_key_id=os.environ['MINIO_ROOT_USER'],aws_secret_access_key=os.environ['MINIO_ROOT_PASSWORD'],region_name='us-east-1',config=Config(signature_version='s3v4',s3={'addressing_style':'path'},connect_timeout=10,read_timeout=120,retries={'max_attempts':3}))

@lru_cache(maxsize=1)
def motor():
    url=os.environ.get('ORO_DB_URL') or os.environ.get('DATABASE_URL')
    if not url:
        url=URL.create('postgresql+psycopg2',username=os.environ['POSTGRES_USER'],password=os.environ['POSTGRES_PASSWORD'],host=os.environ.get('POSTGRES_HOST','postgres'),port=int(os.environ.get('POSTGRES_PORT','5432')),database=os.environ.get('POSTGRES_DB','vis'))
    elif url.startswith('postgres://'): url='postgresql+psycopg2://'+url[len('postgres://'):]
    return create_engine(url,pool_pre_ping=True,connect_args={'connect_timeout':10})

def leer_tabla(nombre,esquema,con=None):
    if esquema not in ('plata','oro') or not nombre.startswith('3.') or '"' in nombre: raise ValueError(nombre)
    if con is None:
        with motor().connect() as c: return leer_tabla(nombre,esquema,c)
    return pd.read_sql(text(f'SELECT * FROM {esquema}."{nombre}"'),con)

def escribir(con,nombre,df,esquema):
    if esquema not in ('plata','oro') or not nombre.startswith('3.') or '"' in nombre: raise ValueError(nombre)
    if df.empty: raise ValueError(f'{nombre}: tabla vacía')
    # Mantener permisos de tablas existentes: reemplazo transaccional de filas, no DROP.
    from sqlalchemy import inspect
    if inspect(con).has_table(nombre,schema=esquema):
        columnas={c['name'] for c in inspect(con).get_columns(nombre,schema=esquema)}
        if columnas!=set(df.columns) and not (esquema=='plata' and nombre.startswith('3.geometria_') and columnas==set(df.columns)|{'geom'}): raise ValueError(f'Esquema previo incompatible {esquema}.{nombre}; migración manual requerida: {columnas ^ set(df.columns)}')
        con.execute(text(f'DELETE FROM {esquema}."{nombre}"'))
    df.to_sql(nombre,con,schema=esquema,if_exists='append',index=False,chunksize=500)

def esquema(con,nombre):
    if con.dialect.name=='postgresql': con.execute(text(f'CREATE SCHEMA IF NOT EXISTS {nombre}'))
