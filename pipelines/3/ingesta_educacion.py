"""Equipo 3 · Ingesta de educación superior e instituciones educativas (Joel).

Las cuatro fuentes se depositan a mano en MinIO (no hay descarga automática: son archivos de datos.gob.mx, DENUE, ANUIES y SEP):

    bronze/3/educacion_superior_escolarizada/fecha=AAAA-MM-DD/educacion_superior_escolarizada_2024_2025.csv
    bronze/3/anuario_anuies/fecha=AAAA-MM-DD/base_anuario_2025-2026_2026-11-11.xlsx
    bronze/3/denue_yucatan/fecha=AAAA-MM-DD/denue_31_csv.zip   (o el CSV ya abierto)
    bronze-restringido/3/sep_centros_trabajo_yucatan/fecha=AAAA-MM-DD/catalogo_centro_trabajo_31_csv.csv   (trae datos de contacto)

`ingerir()` comprueba que cada archivo esté, que no esté vacío y que se pueda leer; abre el ZIP del DENUE junto al original.
No cambia nada de lo que depositó otro equipo.
"""
from __future__ import annotations

import importlib
import io
import zipfile

from . import _almacen_educacion as comun

SUBTEMAS = ["educacion_superior", "instituciones_educativas"]


def _modulos():
    return [importlib.import_module(f"pipelines.3.{n}") for n in SUBTEMAS]


def _clave(dataset, archivo, bucket):
    return comun.prefijo(dataset, comun.fecha_vigente(dataset, bucket)) + archivo


def _tamano(clave, bucket):
    from botocore.exceptions import ClientError

    try:
        return comun.s3().head_object(Bucket=bucket, Key=clave)["ContentLength"]
    except ClientError:
        return None


def ingerir() -> dict:
    resultado, faltan = {}, []
    for m in _modulos():
        for a in m.ARCHIVOS:
            bucket = comun.BUCKET_RESTRINGIDO if a["restringido"] else comun.BUCKET
            try:
                clave = _clave(a["dataset"], a["archivo"], bucket)
            except FileNotFoundError:
                faltan.append(f"{bucket}/{comun.EQUIPO}/{a['dataset']}/fecha=AAAA-MM-DD/{a['archivo']}")
                continue
            n = _tamano(clave, bucket)
            if n is None:
                # el DENUE puede estar ya abierto
                alt = [x for x in a.get("alternativas", []) if _tamano(comun.prefijo(a["dataset"], comun.fecha_vigente(a["dataset"], bucket)) + x, bucket)]
                if alt:
                    resultado[a["archivo"]] = f"abierto: {alt[0]}"
                    continue
                faltan.append(f"{bucket}/{clave}")
                continue
            if n == 0:
                raise ValueError(f"{bucket}/{clave} está vacío")
            if a["archivo"].endswith(".zip"):
                data = comun.bajar(a["dataset"], a["archivo"], bucket)
                base = clave.rsplit("/", 1)[0] + "/"
                with zipfile.ZipFile(io.BytesIO(data)) as z:
                    for info in z.infolist():
                        if info.is_dir():
                            continue
                        if info.filename.startswith("/") or ".." in info.filename.split("/"):
                            raise ValueError("Ruta insegura en el ZIP " + a["archivo"])
                        comun.subir(base + info.filename, z.read(info), bucket)
            resultado[a["archivo"]] = n
    if faltan:
        raise FileNotFoundError("Faltan archivos en MinIO. Súbelos (consola http://localhost:9001) a:\n  " + "\n  ".join(faltan))
    print("Ingesta educación:", resultado)
    return resultado


if __name__ == "__main__":
    print(ingerir())
