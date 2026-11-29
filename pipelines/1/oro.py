"""Prepara ocho tablas candidatas. Sólo catálogo publica después de validar."""
import importlib.util
from pathlib import Path
import pandas as pd

spec = importlib.util.spec_from_file_location("equipo1_comun", Path(__file__).with_name("comun.py"))
comun = importlib.util.module_from_spec(spec)
spec.loader.exec_module(comun)
fuentes = comun.modulo("fuentes")

def construir():
    tablas = {}
    with comun.motor().begin() as con:
        # Una sola lectura consistente; el DAG impide ejecuciones simultáneas.
        from sqlalchemy import text
        con.execute(text("SELECT pg_advisory_xact_lock(1001)"))
        for sub in fuentes.SUBTEMAS:
            d = comun.leer("plata", "1." + sub, con)
            if "fecha" in d:
                d["fecha"] = pd.to_datetime(d["fecha"], errors="raise")
                d = d.sort_values(["fecha", "fuente_id"]).reset_index(drop=True)
            tablas["1.candidato_" + sub] = d
        tablas["1.candidato_fuentes"] = comun.leer("plata", "1.fuentes", con)
        comun.escribir("plata", tablas, con)
    return comun.resumen(tablas)

def candidatos(con=None):
    tablas = {"1." + s: comun.leer("plata", "1.candidato_" + s, con) for s in fuentes.SUBTEMAS}
    tablas["1.catalogo"] = comun.leer("plata", "1.candidato_fuentes", con)
    return tablas

if __name__ == "__main__":
    print(construir())
