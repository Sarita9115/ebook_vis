"""Publica las ocho tablas, evidencia y catálogo en una única transacción.

Una captura inválida conserva la última versión visible; nunca toca otro equipo.
"""
import importlib.util
from pathlib import Path
from sqlalchemy import text

spec = importlib.util.spec_from_file_location("equipo1_comun", Path(__file__).with_name("comun.py"))
comun = importlib.util.module_from_spec(spec)
spec.loader.exec_module(comun)
oro = comun.modulo("oro")
validacion = comun.modulo("validacion")

def publicar():
    with comun.motor().begin() as con:
        con.execute(text("SELECT pg_advisory_xact_lock(1001)"))
        tablas = oro.candidatos(con)
        aprobacion = comun.leer("plata", "1.validacion", con)
        if aprobacion.empty or set(aprobacion.huella) != {comun.huella(tablas)}:
            raise ValueError("Los candidatos cambiaron desde la validación; repetir validacion")
        tablas["1.validacion"] = validacion.evaluar(tablas)
        comun.escribir("oro", tablas, con)
    return comun.resumen(tablas)

if __name__ == "__main__":
    print(publicar())
