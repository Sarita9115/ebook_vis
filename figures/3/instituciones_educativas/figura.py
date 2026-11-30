"""Disponibilidad de instituciones educativas en Yucatán

viz_id: 3.instituciones_educativas

Mapa de burbujas de Mérida. La ciudad se divide en celdas de unos 850 m; cada
burbuja es una celda: su área es el número de instituciones y su color va del
rojo (pocas) al amarillo (media) y al verde (muchas). A la derecha, las 10
colonias con más instituciones. Un selector cambia entre las dos fuentes:
DENUE (primaria) y el catálogo de centros de trabajo de la SEP (secundaria).

Fuente primaria  : INEGI, DENUE Yucatán 2026, servicios educativos (SCIAN 6111-6113).
Fuente secundaria: SEP, Catálogo de centros de trabajo (centros activos).

`datos` es la tabla de oro (pipelines/3/instituciones_educativas.py): una fila
por institución, con `fuente` ("DENUE" o "SEP"), `colonia`, `lat` y `lon`
en EPSG:4326.
"""

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

TITULO = "Disponibilidad de instituciones educativas en Yucatán"


# Estilo editorial del libro (el mismo papel, tipografía y paleta que el equipo 4).
PAPEL, TINTA, TINTA_2, TINTA_3, REJILLA, TIERRA = "#FBFAF7", "#1A1A19", "#52514E", "#8A8880", "#E8E6E1", "#ECEAE4"
AZUL, NARANJA, AGUA, ROJO, GRIS, AZUL_CLARO = "#2A78D6", "#EB6834", "#1BAF7A", "#E34948", "#C9C6BE", "#E6F0FB"
LETRA = "'Source Sans 3', Inter, 'Helvetica Neue', Arial, sans-serif"
LETRA_TITULO = "'Source Serif 4', Georgia, 'Times New Roman', serif"


def _estilo(fig: go.Figure) -> go.Figure:
    """Papel cálido, tipografía y tooltip comunes; no cambia datos ni ejes."""
    fig.update_layout(
        title=dict(text=TITULO, x=0.01, xanchor="left", y=0.98, yanchor="top", font=dict(family=LETRA_TITULO, size=22, color=TINTA)),
        paper_bgcolor=PAPEL, plot_bgcolor=PAPEL, width=None, font=dict(family=LETRA, size=13, color=TINTA_2),
        hoverlabel=dict(bgcolor="white", bordercolor=REJILLA, font=dict(family=LETRA, size=13, color=TINTA)),
    )
    return fig
CENTRO_MERIDA = dict(lat=20.975, lon=-89.62)
CELDA = 0.008  # grados; ~850 m
PX_MAX = 46
# Rojo = pocas, amarillo = media, verde = muchas.
ESCALA = [[0.0, "#d73027"], [0.5, "#fee08b"], [1.0, "#1a9850"]]
ETIQUETAS = {"DENUE": "DENUE (INEGI)", "SEP": "Centros de trabajo (SEP)"}
SIN_COLONIA = {"NINGUNO", "", "NAN"}


def _vacia(mensaje: str) -> go.Figure:
    fig = go.Figure()
    fig.update_layout(
        title=TITULO,
        annotations=[dict(text=mensaje, x=0.5, y=0.5, xref="paper", yref="paper", showarrow=False)],
        xaxis=dict(visible=False), yaxis=dict(visible=False),
    )
    return fig


def _celdas(sub):
    """Cuenta instituciones por celda y devuelve centro (media de los puntos) y total."""
    g = sub.assign(_i=np.floor(sub["lat"] / CELDA).astype(int), _j=np.floor(sub["lon"] / CELDA).astype(int))
    c = g.groupby(["_i", "_j"]).agg(lat=("lat", "mean"), lon=("lon", "mean"), n=("lat", "size")).reset_index()
    return c.sort_values("n")  # las más grandes se dibujan al final, no tapan a las chicas


def figura(datos, estilo_mapa: str = "carto-positron") -> go.Figure:
    """Construye la figura de Plotly a partir de la tabla de oro."""
    if datos is None or len(datos) == 0:
        return _vacia("Sin datos para mostrar")

    fuentes = [f for f in ("DENUE", "SEP") if (datos["fuente"] == f).any()]
    fig = make_subplots(
        rows=1, cols=2, column_widths=[0.58, 0.42], horizontal_spacing=0.13,
        specs=[[{"type": "map"}, {"type": "xy"}]],
        subplot_titles=("Instituciones por celda de ~850 m", "Las 10 colonias con más instituciones"),
    )

    totales = {}
    for i, fuente in enumerate(fuentes):
        sub = datos[datos["fuente"] == fuente].dropna(subset=["lat", "lon"])
        totales[fuente] = len(sub)
        celdas = _celdas(sub)
        cmax = float(celdas["n"].max())
        # El Centro concentra mucho más que el resto: el color sigue la escala logarítmica.
        color = np.log10(celdas["n"])
        cmin_l, cmax_l = 0.0, float(np.log10(cmax))
        marcas = [cmin_l, (cmin_l + cmax_l) / 2, cmax_l]
        fig.add_trace(go.Scattermap(
            lat=celdas["lat"], lon=celdas["lon"], mode="markers", name=ETIQUETAS[fuente],
            marker=dict(
                size=celdas["n"], sizemode="area", sizeref=2.0 * cmax / (PX_MAX ** 2), sizemin=5,
                color=color, colorscale=ESCALA, cmin=cmin_l, cmax=cmax_l, opacity=0.78,
                colorbar=dict(
                    title=dict(text="Concentración"), x=0.52, xanchor="right", len=0.55, y=0.5,
                    tickvals=marcas, ticktext=["Pocas", "Media", "Muchas"],
                ),
            ),
            customdata=celdas["n"], hovertemplate="%{customdata} instituciones en esta celda<extra></extra>",
            showlegend=False, visible=(i == 0),
        ), row=1, col=1)

        con_colonia = sub[~sub["colonia"].astype(str).str.upper().str.strip().isin(SIN_COLONIA)]
        top = con_colonia["colonia"].astype(str).str.title().value_counts().head(10).sort_values()
        fig.add_trace(go.Bar(
            x=top.values, y=top.index, orientation="h", marker_color="#1BAF7A", name=ETIQUETAS[fuente],
            text=[f"{v:,}" for v in top.values], textposition="outside", showlegend=False,
            hovertemplate="%{y}: %{x} instituciones<extra></extra>", visible=(i == 0),
        ), row=1, col=2)

    n = len(fuentes)
    botones = [
        dict(label=ETIQUETAS[f], method="update",
             args=[{"visible": [(j // 2) == i for j in range(2 * n)]},
                   {"annotations[2].text": _nota(f, totales[f])}])
        for i, f in enumerate(fuentes)
    ]
    fig.update_xaxes(showgrid=False, visible=False, range=[0, 1.25 * max(
        (t.x.max() for t in fig.data if t.type == "bar"), default=1)], row=1, col=2)
    fig.update_yaxes(automargin=True, row=1, col=2)
    fig.update_layout(
        title=TITULO,
        map=dict(style=estilo_mapa, center=CENTRO_MERIDA, zoom=10.7),
        updatemenus=[dict(type="buttons", direction="right", x=1.0, y=1.17, xanchor="right", yanchor="top", buttons=botones)],
        annotations=list(fig.layout.annotations) + [
            dict(text=_nota(fuentes[0], totales[fuentes[0]]), x=0.0, y=-0.08, xref="paper", yref="paper",
                 xanchor="left", yanchor="top", showarrow=False, font=dict(size=11, color="#555")),
        ],
        margin=dict(l=10, r=20, t=110, b=60), height=640, width=1180,
    )
    return _estilo(fig)


def _nota(fuente: str, n: int) -> str:
    return (f"Municipio de Mérida · {n:,} instituciones según {ETIQUETAS[fuente]}. "
            "El área y el color de cada burbuja indican cuántas instituciones hay en su celda.")
