"""Exporta el capítulo UPY usando exactamente las figuras y el oro de Dash.

Uso: python pipelines/1/exportar.py --salida .test-artifacts/ebook --pdf
Requiere requirements-equipo1-export.txt, Chrome para Kaleido y Quarto (Typst).
"""
import argparse
import importlib.util
from pathlib import Path
import subprocess
from sqlalchemy import text

spec = importlib.util.spec_from_file_location("equipo1_comun", Path(__file__).with_name("comun.py"))
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)
lector = c.modulo("lectura")

def exportar(salida, pdf=False):
    destino = Path(salida).resolve()
    destino.mkdir(parents=True, exist_ok=True)
    imagenes = destino / "figuras"
    imagenes.mkdir(exist_ok=True)
    with c.motor().connect().execution_options(isolation_level="REPEATABLE READ") as con:
        with con.begin():
            con.execute(text("SELECT pg_advisory_xact_lock_shared(1001)"))
            tablas = {s: c.leer("oro", "1." + s, con) for s in lector.fuentes.SUBTEMAS}
            catalogo = c.leer("oro", "1.catalogo", con)
            controles = c.leer("oro", "1.validacion", con)
    versiones = set(catalogo.version) | set(controles.version)
    for d in tablas.values():
        versiones |= set(d.version)
    if len(versiones) != 1 or len(controles) != 8:
        raise ValueError("Publicación inconsistente; repetir DAG equipo_1")
    contenido = ['---', 'title: "Memoria de la Universidad Politécnica de Yucatán"',
                 'lang: es', 'format:', '  typst:', '    papersize: a4', '    fontsize: 10pt',
                 '    mainfont: "DejaVu Sans"', '---', '',
                 'Hitos y cifras documentados. No constituyen un padrón exhaustivo de la UPY.',
                 'Trayectoria: sondeo diario de ANUIES en Data México; no datos en tiempo real.',
                 'Fechas parciales: el inicio del mes/año sólo posiciona el punto en la figura.',
                 f'Captura: `{next(iter(versiones))}`.', '']
    for indice, (sub, d) in enumerate(tablas.items()):
        fig = lector.figura(sub, d)
        # PNG evita dependencias de JavaScript en PDF; la función Plotly es compartida.
        fig.write_image(str(imagenes / (sub + ".png")), width=1450, scale=1.5)
        control = controles[controles.viz_id.eq("1." + sub)].iloc[0]
        contenido += [f'## {fig.layout.title.text}', '',
                      f'![](figuras/{sub}.png)', '',
                      f'Fuentes obtenidas (UTC): {d.fecha_obtencion.min()[:10]}. Responsable: Equipo 1.',
                      f'Control: {control.metrica} = {control.observado:g} {control.unidad}; referencia {control.referencia:g} ± {control.tolerancia:g}.', '']
        for fuente in catalogo[catalogo.dataset.eq(sub)].itertuples():
            contenido += [f'- [{fuente.papel.capitalize()} · {fuente.institucion}]({fuente.url}) · SHA-256: `{fuente.sha256[:16]}`.']
        contenido += ['', '{{< pagebreak >}}', ''] if indice + 1 < len(tablas) else ['']
    ruta = destino / "equipo1.qmd"
    ruta.write_text("\n".join(contenido), encoding="utf-8")
    if pdf:
        subprocess.run(["quarto", "render", str(ruta), "--to", "typst"], check=True, cwd=destino)
    return ruta

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", required=True)
    parser.add_argument("--pdf", action="store_true")
    args = parser.parse_args()
    print(exportar(args.salida, args.pdf))
