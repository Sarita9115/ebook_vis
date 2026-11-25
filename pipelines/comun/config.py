"""Configuración por variables de entorno. Ninguna ruta ni clave vive en el código.

Dentro de Docker (Airflow) las variables las define docker-compose.yml.
En tu máquina se leen del archivo `.env` de la raíz del repositorio, el mismo
que usa docker compose, o del entorno de la terminal.
"""

from __future__ import annotations

import os
from pathlib import Path

PENINSULA = {4: "Campeche", 23: "Quintana Roo", 31: "Yucatán"}
BUCKET_BRONCE = "bronze"
BUCKET_RESTRINGIDO = "bronze-restringido"
ESQUEMA_PLATA = "plata"
ESQUEMA_ORO = "oro"
SRID_PLATA = 32616  # UTM zona 16N, sistema de trabajo
SRID_ORO = 4326     # lo que consume la web

RAIZ = Path(__file__).resolve().parents[2]


def _cargar_env() -> None:
    """Lee RAIZ/.env sin pisar variables que ya existan. En Docker no hay .env y no hace nada."""
    archivo = RAIZ / ".env"
    if not archivo.is_file():
        return
    for linea in archivo.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if linea and not linea.startswith("#") and "=" in linea:
            clave, valor = linea.split("=", 1)
            os.environ.setdefault(clave.strip(), valor.strip())


_cargar_env()


def _requerida(nombre: str) -> str:
    valor = os.environ.get(nombre)
    if not valor:
        raise RuntimeError(
            f"Falta la variable {nombre}. Copia .env.example a .env en la raíz del repositorio "
            "o expórtala en la terminal."
        )
    return valor


def minio() -> dict:
    return {
        "endpoint_url": os.environ.get("MINIO_ENDPOINT", "http://localhost:9000"),
        "aws_access_key_id": _requerida("MINIO_ROOT_USER"),
        "aws_secret_access_key": _requerida("MINIO_ROOT_PASSWORD"),
    }


def url_postgres() -> str:
    usuario, clave, base = (_requerida(v) for v in ("POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_DB"))
    host = os.environ.get("POSTGRES_HOST", "localhost")
    puerto = os.environ.get("POSTGRES_PORT", "5432")
    return f"postgresql+psycopg2://{usuario}:{clave}@{host}:{puerto}/{base}"


def ruta_catalogo() -> Path:
    return Path(os.environ.get("CATALOGO_CSV", RAIZ / "catalog" / "catalog.csv"))
