"""Ciclo completo UPY. Sondeo diario de Data México y fuentes documentales."""
from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonVirtualenvOperator

REQUISITOS = ["pandas>=2.2,<4", "sqlalchemy>=2.0,<3", "psycopg2-binary>=2.9,<3",
              "minio>=7.2,<8", "beautifulsoup4>=4.12,<5", "lxml>=5,<7", "pdfplumber>=0.11,<0.12"]

def correr_capa(script, funcion):
    import importlib.util
    import sys
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("equipo1_tarea", "/opt/airflow/pipelines/1/" + script)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    resultado = getattr(modulo, funcion)()
    print(resultado)
    return resultado

with DAG(
    dag_id="equipo_1", start_date=datetime(2026, 11, 28), schedule="0 12 * * *",
    catchup=False, max_active_runs=1, tags=["equipo-1", "upy"],
    default_args={"retries": 1, "retry_delay": timedelta(minutes=5)},
) as dag:
    tareas = []
    for nombre, funcion in [("ingesta", "ingerir"), ("plata", "construir"), ("oro", "construir"),
                            ("validacion", "validar"), ("catalogo", "publicar")]:
        tareas.append(PythonVirtualenvOperator(
            task_id=nombre, python_callable=correr_capa, op_args=[nombre + ".py", funcion],
            requirements=REQUISITOS, system_site_packages=False, venv_cache_path="/tmp/venv-equipo1",
            execution_timeout=timedelta(minutes=45)))
    for anterior, siguiente in zip(tareas, tareas[1:]):
        anterior >> siguiente
