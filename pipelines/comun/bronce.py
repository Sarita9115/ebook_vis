"""Lectura y escritura del datalake (MinIO, interfaz S3).

Estructura: {bucket}/{equipo}/{dataset}/fecha=AAAA-MM-DD/{archivo}
"""

from __future__ import annotations

import io
import posixpath
import zipfile
from datetime import date

import boto3
import pandas as pd
from botocore.client import Config
from botocore.exceptions import ClientError

from . import config


def cliente():
    return boto3.client("s3", region_name="us-east-1", config=Config(s3={"addressing_style": "path"}), **config.minio())


def asegurar_bucket(c, bucket: str) -> None:
    try:
        c.head_bucket(Bucket=bucket)
    except ClientError:
        c.create_bucket(Bucket=bucket)


def prefijo(equipo: int, dataset: str, fecha: str) -> str:
    return f"{equipo}/{dataset}/fecha={fecha}/"


def hoy() -> str:
    return date.today().isoformat()


def fechas(c, bucket: str, equipo: int, dataset: str) -> list[str]:
    """Fechas de obtención que existen para el conjunto, de la más vieja a la más nueva."""
    base = f"{equipo}/{dataset}/"
    resp = c.list_objects_v2(Bucket=bucket, Prefix=base, Delimiter="/")
    nombres = [p["Prefix"][len(base):].strip("/") for p in resp.get("CommonPrefixes", [])]
    return sorted(n.split("=", 1)[1] for n in nombres if n.startswith("fecha="))


def ultima_fecha(c, bucket: str, equipo: int, dataset: str) -> str | None:
    f = fechas(c, bucket, equipo, dataset)
    return f[-1] if f else None


def existe(c, bucket: str, clave: str) -> bool:
    try:
        c.head_object(Bucket=bucket, Key=clave)
        return True
    except ClientError:
        return False


def subir_bytes(c, bucket: str, clave: str, datos: bytes) -> None:
    asegurar_bucket(c, bucket)
    c.put_object(Bucket=bucket, Key=clave, Body=datos)


def leer_bytes(c, bucket: str, clave: str) -> bytes:
    return c.get_object(Bucket=bucket, Key=clave)["Body"].read()


def listar(c, bucket: str, pref: str) -> list[str]:
    claves, token = [], None
    while True:
        kw = dict(Bucket=bucket, Prefix=pref)
        if token:
            kw["ContinuationToken"] = token
        r = c.list_objects_v2(**kw)
        claves += [o["Key"] for o in r.get("Contents", [])]
        if not r.get("IsTruncated"):
            return claves
        token = r["NextContinuationToken"]


def abrir_zip(c, bucket: str, clave_zip: str) -> list[str]:
    """El ZIP solo se abre en bronce: su contenido queda junto al original."""
    carpeta = posixpath.dirname(clave_zip)
    with zipfile.ZipFile(io.BytesIO(leer_bytes(c, bucket, clave_zip))) as z:
        creadas = []
        for nombre in z.namelist():
            if nombre.endswith("/"):
                continue
            destino = f"{carpeta}/{nombre}"
            if not existe(c, bucket, destino):
                subir_bytes(c, bucket, destino, z.read(nombre))
            creadas.append(destino)
    return creadas


class Lector:
    """Lee de bronce la versión más reciente de cada conjunto de un equipo."""

    def __init__(self, equipo: int, c=None):
        self.equipo, self.c = equipo, c or cliente()
        self._fechas: dict[str, str] = {}

    def fecha(self, dataset: str, bucket: str = config.BUCKET_BRONCE) -> str:
        if dataset not in self._fechas:
            f = ultima_fecha(self.c, bucket, self.equipo, dataset)
            if f is None:
                raise FileNotFoundError(f"No hay datos de {dataset} en {bucket}/{self.equipo}/. Corre la ingesta.")
            self._fechas[dataset] = f
        return self._fechas[dataset]

    def _clave(self, dataset: str, archivo: str, bucket: str) -> str:
        return prefijo(self.equipo, dataset, self.fecha(dataset, bucket)) + archivo

    def bytes(self, dataset: str, archivo: str, restringido: bool = False) -> bytes:
        bucket = config.BUCKET_RESTRINGIDO if restringido else config.BUCKET_BRONCE
        return leer_bytes(self.c, bucket, self._clave(dataset, archivo, bucket))

    def csv(self, dataset: str, archivo: str, restringido: bool = False, **kw) -> pd.DataFrame:
        return pd.read_csv(io.BytesIO(self.bytes(dataset, archivo, restringido)), **kw)

    def excel(self, dataset: str, archivo: str, restringido: bool = False, **kw) -> pd.DataFrame:
        return pd.read_excel(io.BytesIO(self.bytes(dataset, archivo, restringido)), **kw)

    def claves(self, dataset: str, bucket: str = config.BUCKET_BRONCE) -> list[str]:
        return listar(self.c, bucket, prefijo(self.equipo, dataset, self.fecha(dataset, bucket)))


def descargar(url: str, tiempo: int = 30) -> bytes:
    """Descarga un enlace. Las fuentes que solo existen como enlace las baja el proceso del equipo."""
    import urllib.request

    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (ebook_vis; proyecto universitario UPY)"})
    with urllib.request.urlopen(req, timeout=tiempo) as r:  # noqa: S310
        return r.read()
