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
