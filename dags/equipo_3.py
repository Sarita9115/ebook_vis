"""Equipo 3: cuatro subtemas de Gael. Todas las tareas ejecutan código real.
No reemplazar un DAG que ya incluya los otros subtemas: integrar sus tareas.
"""
from datetime import datetime, timedelta, timezone
from airflow import DAG
from airflow.operators.python import PythonVirtualenvOperator

REQUIREMENTS = ['pandas==2.2.3','numpy>=1.26,<3','sqlalchemy>=2,<3','psycopg2-binary>=2.9,<3','boto3>=1.35,<2','PyMuPDF>=1.24,<2','shapely>=2,<3','pyproj>=3.6,<4']

def ejecutar(modulo, funcion):
    import importlib, sys
    from pathlib import Path
    sys.dont_write_bytecode = True
    # /opt/airflow/pipelines es el montaje oficial del compose, no carpeta de datos.
    sys.path.insert(0, str(Path('/opt/airflow')))
    resultado = getattr(importlib.import_module('pipelines.3.' + modulo), funcion)()
    print(resultado)

def tarea(nombre, modulo, funcion):
    return PythonVirtualenvOperator(task_id=nombre,python_callable=ejecutar,op_args=[modulo,funcion],requirements=REQUIREMENTS,system_site_packages=False,venv_cache_path='/tmp/venv-equipo3',do_xcom_push=False,execution_timeout=timedelta(minutes=30))

with DAG(dag_id='equipo_3',start_date=datetime(2026,11,19,tzinfo=timezone.utc),schedule=None,catchup=False,max_active_runs=1,tags=['equipo-3'],default_args={'retries':0}) as dag:
    ingesta=tarea('ingesta','ingesta','ingerir')
    plata=tarea('plata','plata','construir')
    oro=tarea('oro','oro','construir')
    validacion=tarea('validacion','validacion','validar')
    catalogo=tarea('catalogo','catalogo_e3','publicar')
    ingesta >> plata >> oro >> validacion >> catalogo

    ingesta_josue = tarea('ingesta_josue', 'ingesta', 'ingerir_josue')
    plata_josue = tarea('plata_josue', 'plata', 'construir_josue')
    oro_josue = tarea('oro_josue', 'oro', 'construir_josue')
    validacion_josue = tarea('validacion_josue', 'validacion', 'validar_josue')
    catalogo_josue = tarea('catalogo_josue', 'catalogo_e3', 'publicar_josue')

    ingesta_josue >> plata_josue >> oro_josue >> validacion_josue >> catalogo_josue

    # El catálogo compartido se actualiza en secuencia.
    catalogo >> catalogo_josue
