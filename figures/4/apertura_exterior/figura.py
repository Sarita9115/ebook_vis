"""La balanza con el mundo: efecto económico de la apertura al exterior (2018-2025)

viz_id: 4.apertura_exterior

Tabla de oro (`datos`): una fila por año completo desde 2018.
  anio, exportaciones_mdd (lo que Yucatán vende al mundo), importaciones_mdd (lo que compra), saldo_mdd,
  comercio_mdd (suma de las dos), ied_mdd (IED del año, contraste), veces_ied, y los metadatos.

Una balanza por año. En la charola izquierda va lo que Yucatán vende; en la derecha, lo que compra. Cada caja son
1,000 millones de dólares y la balanza se inclina hacia el lado que pesa más.

Fuente primaria: Secretaría de Economía, Data México (comercio exterior por estado, API pública).
Secundaria: Secretaría de Economía, estadística oficial de la IED por entidad federativa (cifras anuales).
"""
import sys
from pathlib import Path

import numpy as np
import plotly.graph_objects as go

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import estilo_equipo4 as e  # noqa: E402

TITULO = "La balanza con el mundo: efecto económico de la apertura al exterior (2018-2025)"
UNIDAD = 1000         # millones de dólares por caja
COLUMNAS = 4
ANCHO, ALTO = 10.0, 11.8   # tamaño de la celda de cada balanza (unidades de datos)
PIVOTE, BRAZO, CUERDA = 8.4, 3.05, 4.6
CAJA_W, CAJA_H = 1.5, 0.62
GRADOS_POR_SALDO = 70  # inclinación: grados por cada 100 % de diferencia relativa
VENDE, COMPRA = e.AGUA, e.NARANJA
ESTRUCTURA = "#6B6964"

# Paso a paso de la historia: qué años se encienden (None = todos).
PASOS = {1: "pandemia", 2: "deficit", 3: "record"}


def _juntar(formas):
    xs, ys = [], []
    for fx, fy in formas:
        xs += list(fx) + [None]
        ys += list(fy) + [None]
    return xs, ys


def _rect(x0, y0, w, h):
    return [x0, x0 + w, x0 + w, x0, x0], [y0, y0, y0 + h, y0 + h, y0]


GEOMETRIA = dict(pivote=PIVOTE, brazo=BRAZO, cuerda=CUERDA, caja_w=CAJA_W, caja_h=CAJA_H, base=1.3,
                 charola=(1.1, 0.85), cuerdas=0.95)
GRANDE = dict(pivote=12.6, brazo=6.2, cuerda=7.4, caja_w=2.7, caja_h=0.86, base=2.6, charola=(1.9, 1.5), cuerdas=1.65)


def _balanza(cx, cy, vende, compra, g=GEOMETRIA):
    """Polígonos de una balanza: estructura (líneas), cajas de cada charola y posición de sus charolas."""
    PIVOTE, BRAZO, CUERDA, CAJA_W, CAJA_H = g["pivote"], g["brazo"], g["cuerda"], g["caja_w"], g["caja_h"]  # noqa: N806
    ch_ext, ch_int = g["charola"]
    ang = np.radians(GRADOS_POR_SALDO * (compra - vende) / (compra + vende))
    px, py = cx, cy + PIVOTE
    izq = (px - BRAZO * np.cos(ang), py + BRAZO * np.sin(ang))   # sube si compra > vende
    der = (px + BRAZO * np.cos(ang), py - BRAZO * np.sin(ang))
    lineas = [
        ([cx, cx], [cy + 0.35, py]),                                     # poste
        ([cx - g["base"], cx + g["base"]], [cy + 0.35, cy + 0.35]),      # base
        ([izq[0], der[0]], [izq[1], der[1]]),                            # brazo
        ([cx - 0.35, cx, cx + 0.35], [py + 0.45, py, py + 0.45]),        # remate del pivote
    ]
    charolas, cajas = [], {"vende": [], "compra": []}
    for (ex, ey), valor, lado in [(izq, vende, "vende"), (der, compra, "compra")]:
        fondo = ey - CUERDA
        c = g["cuerdas"]
        lineas += [([ex, ex - c], [ey, fondo + 0.18]), ([ex, ex + c], [ey, fondo + 0.18])]  # cuerdas
        charolas.append(([ex - ch_ext, ex + ch_ext, ex + ch_int, ex - ch_int, ex - ch_ext],
                         [fondo + 0.18, fondo + 0.18, fondo - 0.12, fondo - 0.12, fondo + 0.18]))
        n = valor / UNIDAD
        for k in range(int(np.ceil(n))):
            frac = min(1.0, n - k)
            if frac < 0.04:
                continue
            cajas[lado].append(_rect(ex - CAJA_W / 2, fondo + 0.24 + k * (CAJA_H + 0.06), CAJA_W, CAJA_H * frac))
    return lineas, charolas, cajas, izq, der


def _foco(d, paso):
    """Años que enciende cada paso: el de la pandemia, el del mayor déficit y el de las ventas récord."""
    clave = PASOS.get(paso)
    if clave == "pandemia":
        return {int(d.loc[d.comercio_mdd.idxmin(), "anio"])}
    if clave == "deficit":
        return {int(d.loc[d.saldo_mdd.idxmin(), "anio"])}
    if clave == "record":
        return {int(d.loc[d.exportaciones_mdd.idxmax(), "anio"])}
    return set(d.anio.astype(int))


def figura(datos, paso: int | None = None) -> go.Figure:
    """Construye la figura de Plotly a partir de la tabla de oro.

    paso 1 enciende el año de la pandemia, 2 el del mayor déficit y 3 el de las ventas récord; None, todos.
    """
    fig = e.base(go.Figure(), TITULO, alto=680)
    fig.update_layout(margin=dict(l=10, r=10, t=105, b=10))
    if datos is None or len(datos) == 0:
        return fig

    d = datos.sort_values("anio").reset_index(drop=True)
    encendidos = _foco(d, paso)
    filas = int(np.ceil(len(d) / COLUMNAS))

    for i, r in d.iterrows():
        fila, col = divmod(i, COLUMNAS)
        cx, cy = col * ANCHO + ANCHO / 2, (filas - 1 - fila) * ALTO
        op = 1.0 if int(r.anio) in encendidos else 0.18
        lineas, charolas, cajas, izq, der = _balanza(cx, cy, r.exportaciones_mdd, r.importaciones_mdd)

        lx, ly = _juntar(lineas)
        fig.add_trace(go.Scatter(x=lx, y=ly, mode="lines", line=dict(color=ESTRUCTURA, width=2), opacity=op,
                                 hoverinfo="skip"))
        hx, hy = _juntar(charolas)
        fig.add_trace(go.Scatter(x=hx, y=hy, mode="lines", fill="toself", fillcolor=ESTRUCTURA,
                                 line=dict(color=ESTRUCTURA, width=1), opacity=op, hoverinfo="skip"))
        for lado, color in [("vende", VENDE), ("compra", COMPRA)]:
            bx, by = _juntar(cajas[lado])
            fig.add_trace(go.Scatter(x=bx, y=by, mode="lines", fill="toself", fillcolor=color,
                                     line=dict(color=e.PAPEL, width=1.5), opacity=op, hoverinfo="skip"))

        # Año, cifras bajo cada charola y saldo.
        texto = dict(showarrow=False, font=dict(family=e.LETRA, size=12.5, color=e.TINTA), opacity=max(op, 0.4))
        fig.add_annotation(x=cx, y=cy + PIVOTE + 1.25, text=f"<b>{int(r.anio)}</b>",
                           **{**texto, "font": dict(family=e.LETRA, size=16, color=e.TINTA)})
        for (ex, ey), valor in [(izq, r.exportaciones_mdd), (der, r.importaciones_mdd)]:
            fig.add_annotation(x=ex, y=ey - CUERDA - 0.55, text=f"{valor:,.0f}", yanchor="top", **texto)
        signo = "−" if r.saldo_mdd < 0 else "+"
        fig.add_annotation(x=cx, y=cy - 0.35, yanchor="top", text=f"saldo {signo}{abs(r.saldo_mdd):,.0f}",
                           **{**texto, "font": dict(family=e.LETRA, size=11.5,
                                                    color=e.ROJO if r.saldo_mdd < 0 else e.AGUA)})

        # Tooltip en cada charola.
        detalle = (f"<b>{int(r.anio)}</b><br>Vende al mundo: {r.exportaciones_mdd:,.0f} mdd<br>"
                   f"Compra al mundo: {r.importaciones_mdd:,.0f} mdd<br>Saldo: {signo}{abs(r.saldo_mdd):,.0f} mdd")
        if r.ied_mdd == r.ied_mdd:
            detalle += (f"<br>Su comercio exterior equivale a {r.veces_ied:,.0f} veces<br>"
                        f"la inversión extranjera del año ({r.ied_mdd:,.0f} mdd)")
        fig.add_trace(go.Scatter(x=[izq[0], der[0]], y=[izq[1] - CUERDA + 1.2, der[1] - CUERDA + 1.2],
                                 mode="markers", marker=dict(size=46, color="rgba(0,0,0,0)"),
                                 hovertemplate=detalle + "<extra></extra>"))

    # Leyenda arriba: las dos charolas y la unidad.
    leyenda = (f"<span style='color:{VENDE}'>■</span> lo que Yucatán <b>vende</b> al mundo (exportaciones)"
               f"     <span style='color:{COMPRA}'>■</span> lo que <b>compra</b> (importaciones)"
               "     cada caja = 1,000 millones de dólares")
    fig.add_annotation(text=leyenda, xref="paper", yref="paper", x=0, y=1.035, xanchor="left", yanchor="bottom",
                       showarrow=False, font=dict(family=e.LETRA, size=13, color=e.TINTA))

    fig.update_xaxes(visible=False, range=[0, COLUMNAS * ANCHO])
    fig.update_yaxes(visible=False, range=[-1.3, filas * ALTO - 0.4], scaleanchor="x", scaleratio=1)
    return fig


def _cuadro_grande(r):
    """Trazas y textos de la balanza grande para un año (mismo número de trazas en todos los años)."""
    lineas, charolas, cajas, izq, der = _balanza(0, 0, r.exportaciones_mdd, r.importaciones_mdd, GRANDE)
    def xy(formas):
        x, y = _juntar(formas)
        return dict(x=x, y=y)

    trazas = [
        go.Scatter(**xy(lineas), mode="lines", line=dict(color=ESTRUCTURA, width=3), hoverinfo="skip"),
        go.Scatter(**xy(charolas), mode="lines", fill="toself", fillcolor=ESTRUCTURA,
                   line=dict(color=ESTRUCTURA, width=1), hoverinfo="skip"),
        go.Scatter(**xy(cajas["vende"]), mode="lines", fill="toself", fillcolor=VENDE,
                   line=dict(color=e.PAPEL, width=2), hoverinfo="skip"),
        go.Scatter(**xy(cajas["compra"]), mode="lines", fill="toself", fillcolor=COMPRA,
                   line=dict(color=e.PAPEL, width=2), hoverinfo="skip"),
    ]
    signo = "−" if r.saldo_mdd < 0 else "+"
    fondo = lambda p: p[1] - GRANDE["cuerda"]  # noqa: E731
    texto = lambda **k: dict(showarrow=False, font=dict(family=e.LETRA, size=k.pop("tam", 15),  # noqa: E731
                                                         color=k.pop("color", e.TINTA)), **k)
    notas = [
        texto(x=0, y=GRANDE["pivote"] + 2.7, text=f"<b>{int(r.anio)}</b>", tam=30),
        texto(x=izq[0], y=fondo(izq) - 0.6, yanchor="top", text=f"<b>{r.exportaciones_mdd:,.0f}</b> mdd<br>"
              "<span style='font-size:13px'>vende al mundo</span>", color=VENDE, tam=19),
        texto(x=der[0], y=fondo(der) - 0.6, yanchor="top", text=f"<b>{r.importaciones_mdd:,.0f}</b> mdd<br>"
              "<span style='font-size:13px'>compra al mundo</span>", color=COMPRA, tam=19),
    ]
    lado = [(0.86, "SALDO", f"<b>{signo}{abs(r.saldo_mdd):,.0f}</b> mdd", e.ROJO if r.saldo_mdd < 0 else e.AGUA),
            (0.60, "COMERCIO CON EL MUNDO", f"<b>{r.comercio_mdd:,.0f}</b> mdd", e.TINTA)]
    if r.ied_mdd == r.ied_mdd:
        lado.append((0.34, "FRENTE A LA INVERSIÓN EXTRANJERA", f"<b>{r.veces_ied:,.0f}×</b>", e.AZUL))
    for y, etiqueta, valor, color in lado:
        notas += [dict(xref="paper", yref="paper", x=0.70, y=y, xanchor="left", yanchor="top", showarrow=False,
                       text=etiqueta, font=dict(family=e.LETRA, size=12, color=e.TINTA_3)),
                  dict(xref="paper", yref="paper", x=0.70, y=y - 0.045, xanchor="left", yanchor="top",
                       showarrow=False, text=valor, font=dict(family=e.LETRA, size=34, color=color))]
    if r.ied_mdd == r.ied_mdd:
        notas.append(dict(xref="paper", yref="paper", x=0.70, y=0.18, xanchor="left", yanchor="top",
                          showarrow=False, align="left", font=dict(family=e.LETRA, size=12.5, color=e.TINTA_2),
                          text=f"su comercio exterior equivale a<br>{r.veces_ied:,.0f} veces la IED del año "
                               f"({r.ied_mdd:,.0f} mdd)"))
    return trazas, notas


def figura_explorar(datos, anio: int | None = None) -> go.Figure:
    """Explorador interactivo: una balanza grande con deslizador de años y botón para animarla.

    anio elige el año que se muestra al abrir (por omisión, el más reciente).
    """
    fig = e.base(go.Figure(), "Explora la balanza año por año", alto=640)
    fig.update_layout(margin=dict(l=10, r=10, t=60, b=10))
    if datos is None or len(datos) == 0:
        return fig
    d = datos.sort_values("anio").reset_index(drop=True)
    inicial = d[d.anio == anio].iloc[0] if anio in set(d.anio) else d.iloc[-1]

    cuadros = {int(r.anio): _cuadro_grande(r) for _, r in d.iterrows()}
    trazas, notas = cuadros[int(inicial.anio)]
    for t in trazas:
        fig.add_trace(t)
    leyenda = dict(xref="paper", yref="paper", x=0, y=1.0, xanchor="left", yanchor="bottom", showarrow=False,
                   font=dict(family=e.LETRA, size=13, color=e.TINTA),
                   text=f"<span style='color:{VENDE}'>■</span> vende     <span style='color:{COMPRA}'>■</span> "
                        "compra     cada caja = 1,000 millones de dólares")
    fig.update_layout(annotations=notas + [leyenda])
    fig.frames = [go.Frame(name=str(a), data=t, layout=dict(annotations=n + [leyenda]))
                  for a, (t, n) in cuadros.items()]

    paso_anim = dict(frame=dict(duration=0, redraw=True), mode="immediate", transition=dict(duration=0))
    fig.update_layout(
        sliders=[dict(active=list(cuadros).index(int(inicial.anio)), x=0.13, len=0.52, y=0.02, pad=dict(t=10),
                      currentvalue=dict(visible=False), font=dict(family=e.LETRA, size=12, color=e.TINTA_2),
                      steps=[dict(label=str(a), method="animate", args=[[str(a)], paso_anim]) for a in cuadros])],
        updatemenus=[dict(type="buttons", direction="left", x=0.0, y=0.02, xanchor="left", yanchor="top",
                          pad=dict(t=0, r=6), showactive=False, font=dict(family=e.LETRA, size=13),
                          buttons=[dict(label="▶ Reproducir", method="animate",
                                        args=[None, dict(frame=dict(duration=1100, redraw=True), fromcurrent=False,
                                                         transition=dict(duration=0), mode="immediate")])])])
    alto = GRANDE["pivote"] + 4
    fig.update_xaxes(visible=False, range=[-11, 11], domain=[0, 0.66])
    fig.update_yaxes(visible=False, range=[-3.2, alto], scaleanchor="x", scaleratio=1)
    return fig
