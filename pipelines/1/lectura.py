"""Lectura de una versión publicada; compartida por Dash y exportación."""
import importlib.util
from pathlib import Path
from sqlalchemy import text

spec = importlib.util.spec_from_file_location("equipo1_comun", Path(__file__).with_name("comun.py"))
comun = importlib.util.module_from_spec(spec)
spec.loader.exec_module(comun)
fuentes = comun.modulo("fuentes")

def leer(subtema):
    if subtema not in fuentes.SUBTEMAS:
        raise ValueError("Subtema desconocido")
    with comun.motor().connect().execution_options(isolation_level="REPEATABLE READ") as con:
        with con.begin():
            # Comparte el bloqueo de publicación para evitar mezclar DDL y metadatos.
            con.execute(text("SELECT pg_advisory_xact_lock_shared(1001)"))
            datos = comun.leer("oro", "1." + subtema, con)
            catalogo = comun.leer("oro", "1.catalogo", con)
            validacion = comun.leer("oro", "1.validacion", con)
            control = validacion[validacion.viz_id.eq("1." + subtema)]
            if len(control) != 1 or set(datos.version) != set(control.version):
                raise LookupError("Versión publicada incompleta; ejecutar DAG equipo_1")
            return datos, catalogo[catalogo.viz_id.eq("1." + subtema)], control

def figura(subtema, datos):
    ruta = comun.RAIZ / "figures" / "1" / subtema / "figura.py"
    spec = importlib.util.spec_from_file_location("figura_equipo1_" + subtema, ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    if datos is None or datos.empty:
        raise LookupError("No hay datos publicados")
    return m.figura(datos)
