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

# Subtemas de Joel (educacion_superior e instituciones_educativas): cadena propia, en paralelo a la de Gael.
# Solo agrega tareas; no toca las de los demás subtemas. Su entorno aparte necesita openpyxl (ANUIES, xlsx).
REQUIREMENTS_EDUCACION = ['pandas==2.2.3','numpy>=1.26,<3','sqlalchemy>=2,<3','psycopg2-binary>=2.9,<3','boto3>=1.35,<2','openpyxl>=3.1,<4']

def tarea(nombre, modulo, funcion):
    return PythonVirtualenvOperator(task_id=nombre,python_callable=ejecutar,op_args=[modulo,funcion],requirements=REQUIREMENTS,system_site_packages=False,venv_cache_path='/tmp/venv-equipo3',do_xcom_push=False,execution_timeout=timedelta(minutes=30))

with DAG(dag_id='equipo_3',start_date=datetime(2026,11,19,tzinfo=timezone.utc),schedule=None,catchup=False,max_active_runs=1,tags=['equipo-3'],default_args={'retries':0}) as dag:
    ingesta=tarea('ingesta','ingesta','ingerir')
    plata=tarea('plata','plata','construir')
    oro=tarea('oro','oro','construir')
    validacion=tarea('validacion','validacion','validar')
    catalogo=tarea('catalogo','catalogo_e3','publicar')
    ingesta >> plata >> oro >> validacion >> catalogo

    # --- educacion_superior e instituciones_educativas (Joel) ---
    def tarea_educacion(nombre, modulo, funcion, **kw):
        return PythonVirtualenvOperator(task_id=nombre,python_callable=ejecutar,op_args=[modulo,funcion],requirements=REQUIREMENTS_EDUCACION,system_site_packages=False,venv_cache_path='/tmp/venv-equipo3-educacion',do_xcom_push=False,execution_timeout=timedelta(minutes=30),**kw)

    ingesta_educacion=tarea_educacion('ingesta_educacion','ingesta_educacion','ingerir')
    plata_educacion=tarea_educacion('plata_educacion','plata_educacion','construir')
    oro_educacion=tarea_educacion('oro_educacion','oro_educacion','construir')
    validacion_educacion=tarea_educacion('validacion_educacion','validacion_educacion','validar')
    # corre aunque la validación rechace, para que el rechazo quede registrado en el catálogo
    catalogo_educacion=tarea_educacion('catalogo_educacion','catalogo_educacion','publicar',trigger_rule='all_done')
    ingesta_educacion >> plata_educacion >> oro_educacion >> validacion_educacion >> catalogo_educacion
