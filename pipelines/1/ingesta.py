"""Descargas reales; sólo una captura completa actualiza el manifiesto de bronce.

Los objetos llevan SHA-256 en su ruta. Un fallo conserva el manifiesto anterior;
una copia antigua nunca se presenta como una descarga actual.
"""
from __future__ import annotations
import importlib.util
import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

spec = importlib.util.spec_from_file_location("equipo1_comun", Path(__file__).with_name("comun.py"))
comun = importlib.util.module_from_spec(spec)
spec.loader.exec_module(comun)
fuentes = comun.modulo("fuentes")

def descargar(url, intentos=3):
    for intento in range(intentos):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json,application/pdf,text/html,*/*"})
            with urllib.request.urlopen(req, timeout=90) as r:
                datos = r.read()
                tipo = r.headers.get_content_type()
                if not datos:
                    raise ValueError("Respuesta vacía")
                if url.lower().endswith(".pdf") and not datos.startswith(b"%PDF"):
                    raise ValueError("La fuente PDF devolvió otro contenido")
                if "data.jsonrecords" in url and not json.loads(datos).get("data"):
                    raise ValueError("La API no devolvió registros")
                return datos, tipo
        except Exception:
            if intento + 1 == intentos:
                raise
            time.sleep(2 * (intento + 1))

def ingerir():
    ahora = datetime.now(timezone.utc).isoformat()
    cache, objetos, errores = {}, {}, []
    for clave, fuente in fuentes.FUENTES.items():
        try:
            url = fuente["url"]
            if url not in cache:
                cache[url] = descargar(url)
            contenido, tipo = cache[url]
            sha = comun.sha(contenido)
            objeto = f"1/{fuente['dataset']}/fecha={ahora[:10]}/{sha}/{clave}"
            comun.subir(objeto, contenido, tipo)
            objetos[clave] = {**fuente, "objeto": objeto, "sha256": sha, "fecha_obtencion": ahora}
        except Exception as error:
            errores.append(f"{clave}: {type(error).__name__}: {error}")
    if errores:
        raise RuntimeError("Ingesta incompleta; no se cambió el manifiesto:\n" + "\n".join(errores))
    revision = Path(__file__).with_name("referencias.json").read_bytes()
    objeto = f"1/revision/fecha={ahora[:10]}/{comun.sha(revision)}/referencias.json"
    comun.subir(objeto, revision, "application/json")
    manifiesto = {"fecha_obtencion": ahora, "fuentes": objetos, "revision": {"objeto": objeto, "sha256": comun.sha(revision)}}
    contenido = comun.json_bytes(manifiesto)
    version = comun.sha(contenido)
    comun.subir(f"1/manifiestos/{version}.json", contenido, "application/json")
    comun.subir("1/ultimo.json", contenido, "application/json")
    return {"fuentes": len(objetos), "version": version}

if __name__ == "__main__":
    print(ingerir())
