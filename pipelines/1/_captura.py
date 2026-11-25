"""Captura de eventos del equipo 1: de las páginas HTML a la tabla de eventos.

El equipo 1 trabaja con páginas y notas, no con un archivo único. El proceso:
  - guarda en bronce la captura estructurada de los eventos (CSV, una fila por evento);
  - descarga cada página citada como HTML fechado, junto a la captura (si el sitio no responde, lo avisa y sigue);
  - en plata contrasta la cifra de cada evento con el texto de su HTML cuando el HTML está en bronce.
"""

from __future__ import annotations

import io
import logging
import re

import pandas as pd

from pipelines.comun import bronce, config

log = logging.getLogger(__name__)


def subir(c, equipo: int, dataset: str, fecha: str, eventos: list[dict], archivo: str) -> None:
    pref = bronce.prefijo(equipo, dataset, fecha)
    buf = io.StringIO()
    pd.DataFrame(eventos).to_csv(buf, index=False)
    bronce.subir_bytes(c, config.BUCKET_BRONCE, pref + archivo, buf.getvalue().encode("utf-8"))
    for ev in eventos:
        clave = f"{pref}html/{ev['evento_id']}.html"
        if bronce.existe(c, config.BUCKET_BRONCE, clave):
            continue
        try:
            bronce.subir_bytes(c, config.BUCKET_BRONCE, clave, bronce.descargar(ev["fuente_url"]))
        except Exception as exc:  # noqa: BLE001 - un sitio caído no debe tirar la ingesta
            log.warning("No pude descargar %s (%s): %s", ev["fuente_url"], ev["evento_id"], exc)


def _cifra_en_html(lector, dataset: str, ev) -> bool | None:
    try:
        from .html_eventos import extraer_html
        html = lector.bytes(dataset, f"html/{ev.evento_id}.html").decode("utf-8", errors="ignore")
    except Exception:  # noqa: BLE001 - sin HTML o sin bs4, no hay contraste
        return None
    cifra = ev.cifra
    if pd.isna(cifra):
        return None
    numeros = {n for n, _ in re.findall(r"\b(\d{1,3})\s+(\w+)", extraer_html(html)["texto"])}
    return str(int(cifra)) in numeros


def leer(lector, dataset: str, archivo: str, columna_cifra: str) -> pd.DataFrame:
    df = lector.csv(dataset, archivo)
    df["fecha"] = pd.to_datetime(df["fecha"]).dt.date
    df["fecha_obtencion"] = lector.fecha(dataset)
    df["cifra"] = df[columna_cifra]
    df["cifra_en_html"] = [_cifra_en_html(lector, dataset, ev) for ev in df.itertuples()]
    return df.drop(columns=["cifra"])
