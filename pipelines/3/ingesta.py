"""Verifica fuentes depositadas en MinIO; abre ZIP en el mismo prefijo."""
import hashlib,io,zipfile
from . import _almacen_e3 as a

def obtener(cliente,m):
    cuerpo=cliente.get_object(Bucket=a.BUCKET,Key=m['objeto'])['Body']
    try: data=cuerpo.read()
    finally: cuerpo.close()
    if len(data)!=m['bytes'] or hashlib.sha256(data).hexdigest()!=m['sha256']:
        raise ValueError('Fuente corrupta o distinta: '+m['objeto'])
    return data

def ingerir():
    cliente=a.s3(); resultado={}
    for m in a.MANIFEST:
        data=obtener(cliente,m); resultado[m['archivo']]=len(data)
        if m['archivo'].endswith('.zip'):
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                for info in z.infolist():
                    if info.is_dir(): continue
                    if info.filename.startswith('/') or '..' in info.filename.split('/'): raise ValueError('Ruta insegura en ZIP')
                    key=m['objeto'].rsplit('/',1)[0]+'/'+info.filename
                    cliente.put_object(Bucket=a.BUCKET,Key=key,Body=z.read(info))
    print('Ingesta verificada:',resultado); return resultado


from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory


@contextmanager
def descargar_josue(cliente, archivos):
    """Verifica tamaño y SHA-256 al copiar los objetos de bronce."""
    with TemporaryDirectory(prefix="e3-josue-") as carpeta:
        rutas = {}
        for archivo in archivos:
            fuente = a.MANIFEST_JOSUE[archivo]
            ruta = Path(carpeta) / archivo
            cuerpo = cliente.get_object(Bucket=a.BUCKET, Key=fuente["objeto"])["Body"]
            digest = hashlib.sha256()
            with cuerpo, ruta.open("wb") as destino:
                for bloque in iter(lambda: cuerpo.read(1024 * 1024), b""):
                    digest.update(bloque)
                    destino.write(bloque)
            if ruta.stat().st_size != fuente["bytes"] or digest.hexdigest() != fuente["sha256"]:
                raise ValueError(f"Fuente corrupta o distinta: {fuente['objeto']}")
            rutas[archivo] = ruta
        yield rutas


def ingerir_josue():
    with descargar_josue(a.s3(), a.MANIFEST_JOSUE) as rutas:
        return {nombre: ruta.stat().st_size for nombre, ruta in rutas.items()}
