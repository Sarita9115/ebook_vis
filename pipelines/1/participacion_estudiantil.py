"""Compatibilidad: consulta oro publicado, sin confundir premios y estudiantes."""
import importlib.util
from pathlib import Path

def construir_oro():
    spec = importlib.util.spec_from_file_location("equipo1_lectura", Path(__file__).with_name("lectura.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.leer("participacion_estudiantil")[0]
