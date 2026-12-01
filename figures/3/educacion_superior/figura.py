"""Evolución de la población con educación superior

viz_id: 3.educacion_superior

Mide a las personas que concluyen la educación superior: egresados y titulados. La matrícula no es la población con
educación superior (son quienes estudian), por eso aparece solo como dato de contexto en el detalle de cada burbuja.

Mapa de burbujas de la península (Campeche, Yucatán y Quintana Roo): cada burbuja es un municipio y su área es el número de
egresados del ciclo 2024-2025 (SEP, modalidad escolarizada). A la derecha, por entidad: egresados y titulados 2024-2025 (SEP)
y egresados 2025-2026 (ANUIES).

Fuente primaria  : SEP, Educación superior escolarizada 2024-2025 (datos.gob.mx).
Fuente secundaria: ANUIES, Anuario Estadístico de Educación Superior 2025-2026.

`datos` es la tabla de oro (pipelines/3/educacion_superior.py): una fila por municipio (nivel="municipio", ciclo 2024-2025)
y por entidad (nivel="entidad", ciclos 2024-2025 y 2025-2026). El Anuario no publica titulados.
"""

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

TITULO = "Evolución de la población con educación superior"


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
COLOR_BURBUJA = "#2A78D6"
PX_MAX = 62  # diámetro en píxeles de la burbuja más grande


def _vacia(mensaje: str) -> go.Figure:
    fig = go.Figure()
    fig.update_layout(
        title=TITULO,
        annotations=[dict(text=mensaje, x=0.5, y=0.5, xref="paper", yref="paper", showarrow=False)],
        xaxis=dict(visible=False), yaxis=dict(visible=False),
    )
    return fig


def figura(datos) -> go.Figure:
    """Construye la figura de Plotly a partir de la tabla de oro."""
    if datos is None or len(datos) == 0:
        return _vacia("Sin datos para mostrar")

    mun = datos[datos["nivel"] == "municipio"].dropna(subset=["lat", "lon"])
    ent = datos[datos["nivel"] == "entidad"]
    if mun.empty:
        return _vacia("Sin datos municipales para mostrar")
    mun = mun.sort_values("egresados", ascending=False)

    fig = make_subplots(
        rows=1, cols=2, column_widths=[0.62, 0.38], horizontal_spacing=0.04,
        specs=[[{"type": "geo"}, {"type": "xy"}]],
        subplot_titles=("Egresados por municipio, ciclo 2024-2025", "Egresados y titulados por entidad"),
    )

    maximo = float(mun["egresados"].max())
    sizeref = 2.0 * maximo / (PX_MAX ** 2)
    hover = (
        "<b>%{customdata[0]}</b>, %{customdata[1]}<br>"
        "Egresados: %{customdata[2]:,.0f}<br>"
        "Titulados: %{customdata[3]:,.0f}<br>"
        "Matrícula (contexto): %{customdata[4]:,.0f}<br>"
        "Escuelas: %{customdata[5]:,.0f}<extra></extra>"
    )
    custom = np.column_stack([mun["municipio"], mun["entidad"], mun["egresados"], mun["titulados"], mun["matricula"], mun["escuelas"]])

    fig.add_trace(go.Scattergeo(
        lat=mun["lat"], lon=mun["lon"], mode="markers", name="Egresados",
        marker=dict(size=mun["egresados"], sizemode="area", sizeref=sizeref, sizemin=5,
                    color=COLOR_BURBUJA, opacity=0.45, line=dict(width=0.8, color=COLOR_BURBUJA)),
        customdata=custom, hovertemplate=hover, showlegend=False,
    ), row=1, col=1)

    # El birrete marca cada municipio y crece con el número de egresados.
    tam_birrete = 11 + 17 * np.sqrt(mun["egresados"] / maximo)
    fig.add_trace(go.Scattergeo(
        lat=mun["lat"], lon=mun["lon"], mode="text", text=["🎓"] * len(mun),
        textfont=dict(size=list(tam_birrete)), customdata=custom, hovertemplate=hover,
        showlegend=False, name="Birrete",
    ), row=1, col=1)

    # Rótulo solo de los municipios con más egresados, para no saturar el mapa.
    top = mun.head(6)
    fig.add_trace(go.Scattergeo(
        lat=top["lat"], lon=top["lon"], mode="text", text=top["municipio"],
        textposition="bottom center", textfont=dict(size=11, color=TINTA),
        hoverinfo="skip", showlegend=False,
    ), row=1, col=1)

    # Panel derecho: por entidad, quienes concluyen y quienes se titulan.
    a = ent[ent["ciclo"] == "2024-2025"].sort_values("entidad")
    b = ent[ent["ciclo"] == "2025-2026"].sort_values("entidad")
    barras = [
        ("Egresados 2024-2025 (SEP)", a, "egresados", AZUL),
        ("Titulados 2024-2025 (SEP)", a, "titulados", AGUA),
        ("Egresados 2025-2026 (ANUIES)", b, "egresados", NARANJA),
    ]
    for nombre, sub, col, color in barras:
        if sub.empty:
            continue
        fig.add_trace(go.Bar(
            x=sub["entidad"], y=sub[col], name=nombre, marker_color=color,
            text=[f"{v:,.0f}" for v in sub[col]], textposition="outside", cliponaxis=False,
            hovertemplate="%{x}<br>" + nombre + ": %{y:,.0f}<extra></extra>",
        ), row=1, col=2)
    fig.update_yaxes(title_text="Personas", tickformat=",", gridcolor=REJILLA, row=1, col=2)
    fig.update_xaxes(showgrid=False, row=1, col=2)

    fig.update_layout(
        title=TITULO,
        geo=dict(
            scope="north america", resolution=50, projection_type="mercator",
            lonaxis=dict(range=[-92.6, -86.2]), lataxis=dict(range=[17.7, 21.9]),
            showland=True, landcolor=TIERRA, showocean=True, oceancolor=AZUL_CLARO,
            showcountries=True, countrycolor="#B8B5AC", showcoastlines=True, coastlinecolor=TINTA_3,
            showsubunits=True, subunitcolor="#b5b5b5", showlakes=False, bgcolor=PAPEL,
        ),
        barmode="group", bargap=0.25,
        legend=dict(orientation="h", x=0.62, y=-0.12),
        margin=dict(l=20, r=20, t=90, b=140), height=640, width=1180,
        annotations=list(fig.layout.annotations) + [
            dict(
                x=0.0, y=-0.2, xref="paper", yref="paper", xanchor="left", yanchor="top", showarrow=False, align="left",
                text=("Egresados: personas que concluyen sus estudios superiores en el ciclo; titulados: quienes obtienen el título. "
                      "La matrícula (quienes estudian) no es la población con educación superior y solo aparece como contexto al pasar el cursor.<br>"
                      "El ciclo 2024-2025 es la modalidad escolarizada de la SEP; el 2025-2026 es el total del Anuario ANUIES, con otra cobertura: "
                      "no forman una serie continua. El área de la burbuja es proporcional a los egresados."),
                font=dict(size=11, color=TINTA_3),
            )
        ],
    )
    return _estilo(fig)
