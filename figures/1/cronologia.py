"""Cronología documental compartida por investigación y vinculación."""
import pandas as pd
import plotly.graph_objects as go

def figura_eventos(datos, titulo, alcance):
    if datos is None or datos.empty:
        raise ValueError("Se requiere la tabla de oro publicada")
    d = datos.sort_values("fecha").copy()
    d["fecha"] = pd.to_datetime(d["fecha"])
    etiquetas = d["fecha"].dt.strftime("%Y-%m-%d")
    if "fecha_fin" in d:
        etiquetas = [f"{inicio} a {fin}" if pd.notna(fin) and fin else inicio
                     for inicio, fin in zip(etiquetas, d["fecha_fin"])]
    fig = go.Figure(go.Scatter(
        x=d["fecha"], y=d["hito"], mode="markers", marker=dict(size=18, color="#0F766E"),
        customdata=list(zip(d["tipo"], etiquetas, d["detalle"])),
        hovertemplate="<b>%{y}</b><br>%{customdata[0]}<br>%{customdata[1]}<br>%{customdata[2]}<extra></extra>"))
    fig.update_layout(title=titulo, template="plotly_white", height=500,
                      margin=dict(l=25, r=30, t=80, b=110),
                      xaxis=dict(title="Fecha del anuncio o publicación"), yaxis=dict(title="", automargin=True),
                      annotations=[dict(text=alcance, x=0, y=-0.27, xref="paper", yref="paper",
                                        xanchor="left", showarrow=False, align="left")])
    return fig
