"""Proceso del equipo 1: ingesta → plata → oro → validación → catálogo.

Cada paso llama a `pipelines/comun/proceso.py`, que recorre los subtemas listados en
`pipelines/1/__init__.py`. Para sumar un subtema, escribe su módulo en `pipelines/1/` y agrégalo a esa lista.
"""

from datetime import datetime

from airflow import DAG
from airflow.operators.python import PythonOperator

EQUIPO = 1


def _paso(nombre):
    def _ejecutar(**_):
        from pipelines.comun import proceso  # se importa aquí para no frenar la lectura del DAG

        getattr(proceso, nombre)(EQUIPO)

    return _ejecutar


with DAG(
    dag_id="equipo_1",
    start_date=datetime(2026, 11, 19),
    schedule=None,
    catchup=False,
    tags=["equipo-1"],
) as dag:
    ingesta, plata, oro, validacion, catalogo = (
        PythonOperator(task_id=t, python_callable=_paso(t)) for t in ("ingesta", "plata", "oro", "validacion", "catalogo")
    )
    ingesta >> plata >> oro >> validacion >> catalogo
