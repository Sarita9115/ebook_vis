"""Matrícula UPY: exploración web y figura completa para exportación.

Gaceta es contexto separado de ANUIES; egreso es un conteo independiente,
nunca el denominador de composición por sexo. Todas las cifras vienen de oro.
"""
from textwrap import wrap
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

TINTA = "#253c35"
VERDE = "#246653"
VIOLETA = "#6252a0"
AMBAR = "#b66a29"


def _datos(datos):
    if datos is None or len(datos) == 0:
        raise ValueError("Se requiere la tabla de oro publicada; no hay datos de respaldo.")
    d = datos.copy() if hasattr(datos, "columns") else pd.DataFrame(datos)
    if not {"tipo", "categoria", "valor", "periodo"}.issubset(d):
        raise ValueError("Faltan columnas de la tabla de trayectoria estudiantil")
    return d


def _base(fig, alto=370, izquierda=48):
    fig.update_layout(
        template="plotly_white", autosize=True, height=alto,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Source Sans 3, Arial, sans-serif", size=13, color=TINTA),
        margin=dict(l=izquierda, r=40, t=30, b=55), showlegend=False,
        hoverlabel=dict(bgcolor="#fffdf7", font_size=14), dragmode=False,
    )
    fig.update_xaxes(showgrid=False, zeroline=False, fixedrange=True)
    fig.update_yaxes(gridcolor="#e3e7df", zeroline=False, fixedrange=True)
    return fig


def vistas(datos):
    """Tres vistas independientes para pestañas y pantallas estrechas."""
    d = _datos(datos)
    total = d[d.tipo.eq("matricula_total")].sort_values("periodo")
    if total.empty:
        raise ValueError("Falta la serie ANUIES de matrícula")
    evolucion = _base(go.Figure(go.Scatter(
        x=total.periodo.astype(str), y=total.valor, mode="lines+markers+text",
        line=dict(color=VERDE, width=4),
        marker=dict(size=10, color=VERDE, line=dict(color="white", width=2)),
        fill="tozeroy", fillcolor="rgba(36,102,83,0.08)",
        text=total.valor.map(lambda v: f"{v:,.0f}"), textposition="top center",
        textfont=dict(size=15, color=TINTA), cliponaxis=False,
        hovertemplate="<b>%{x}</b><br>%{y:,.0f} estudiantes matriculados<br>ANUIES · Data México<extra></extra>",
    )))
    evolucion.update_xaxes(type="category", title_text="Año publicado")
    evolucion.update_yaxes(title_text="Estudiantes", range=[0, float(total.valor.max()) * 1.23])

    programas = d[d.tipo.eq("matricula_programa")]
    anio = programas.periodo.max()
    programas = programas[programas.periodo.eq(anio)].sort_values("valor")
    barras = _base(go.Figure(go.Bar(
        x=programas.valor, y=["<br>".join(wrap(str(s), 20)) for s in programas.categoria],
        orientation="h", marker_color=VERDE, width=0.52,
        text=programas.valor.map(lambda v: f"{v:,.0f}"),
        textposition="outside", textfont=dict(size=16), cliponaxis=False,
        customdata=programas.categoria,
        hovertemplate="<b>%{customdata}</b><br>%{x:,.0f} estudiantes<extra></extra>",
    )), izquierda=135)
    barras.update_xaxes(title_text="Estudiantes", range=[0, float(programas.valor.max()) * 1.25],
                        showgrid=True, gridcolor="#e3e7df")
    barras.update_yaxes(showgrid=False, automargin=True)

    sexo = d[d.tipo.eq("sexo")]
    sexo = sexo[sexo.periodo.eq(sexo.periodo.max())].sort_values("categoria")
    composicion = _base(go.Figure(go.Bar(
        x=sexo.valor, y=sexo.categoria, orientation="h", width=0.45,
        marker_color=[VIOLETA, AMBAR][:len(sexo)],
        text=[f"{v:,.0f} · {v / sexo.valor.sum():.1%}" for v in sexo.valor],
        textposition="outside", cliponaxis=False,
        hovertemplate="<b>%{y}</b><br>%{x:,.0f} estudiantes<extra></extra>",
    )), alto=300, izquierda=78)
    composicion.update_xaxes(title_text="Estudiantes matriculados",
                             range=[0, float(sexo.valor.max()) * 1.4],
                             showgrid=True, gridcolor="#e3e7df")
    composicion.update_yaxes(showgrid=False)
    return {"evolucion": evolucion, "programas": barras, "composicion": composicion}


def figura(datos=None):
    """Versión apilada: conserva las tres lecturas en la exportación."""
    d = _datos(datos)
    v = vistas(d)
    anio = d.loc[d.tipo.eq("matricula_programa"), "periodo"].max()
    fig = make_subplots(rows=3, cols=1, vertical_spacing=0.13,
                        subplot_titles=("Matrícula ANUIES", f"Por programa · {anio}",
                                        f"Composición por sexo · {anio}"))
    for i, grafica in enumerate(v.values(), 1):
        for trace in grafica.data:
            fig.add_trace(trace, row=i, col=1)
    _base(fig, alto=1150, izquierda=165)
    fig.update_xaxes(type="category", row=1, col=1)
    fig.update_yaxes(range=v["evolucion"].layout.yaxis.range, row=1, col=1)
    fig.update_xaxes(range=v["programas"].layout.xaxis.range,
                     showgrid=True, gridcolor="#e3e7df", row=2, col=1)
    fig.update_xaxes(range=v["composicion"].layout.xaxis.range,
                     showgrid=True, gridcolor="#e3e7df", row=3, col=1)
    fig.update_yaxes(showgrid=False, row=2, col=1)
    fig.update_yaxes(showgrid=False, row=3, col=1)
    egreso = d[d.tipo.eq("egresados")].sort_values("periodo").iloc[-1]
    contexto = d[d.tipo.eq("matricula_contexto")]
    nota = f"Egreso ANUIES {egreso.periodo}: {egreso.valor:,.0f} personas; conteo independiente de matrícula."
    if not contexto.empty:
        c = contexto.sort_values("periodo").iloc[-1]
        nota += f"<br>Gaceta {c.periodo}: {c.valor:,.0f} alumnos; contexto de otra fuente, fuera de la serie."
    fig.update_layout(title=dict(text="Trayectoria estudiantil · Memoria UPY", x=0.03),
                      paper_bgcolor="#fffdf8", plot_bgcolor="#fffdf8",
                      font_family="DejaVu Sans, Arial, sans-serif",
                      margin=dict(l=165, r=110, t=115, b=130))
    fig.add_annotation(x=0, y=-0.12, xref="paper", yref="paper", text=nota,
                       showarrow=False, align="left", xanchor="left", font_size=12)
    return fig
