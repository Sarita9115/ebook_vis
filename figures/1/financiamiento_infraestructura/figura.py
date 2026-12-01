"""Finanzas UPY: flujos y patrimonio en vistas separadas.

2025 conserva el alcance de la columna comparativa, sin equiparar periodos.
Los activos son saldos contables, no presupuesto ni inversión ejercida.
"""
from textwrap import wrap
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

VERDE = "#246653"
VIOLETA = "#6252a0"
AMBAR = "#b66a29"


def _datos(datos):
    if datos is None or len(datos) == 0:
        raise ValueError("Se requiere la tabla de oro publicada; no hay datos de respaldo.")
    d = datos.copy() if hasattr(datos, "columns") else pd.DataFrame(datos)
    if not {"tipo", "concepto", "periodo", "valor"}.issubset(d):
        raise ValueError("Faltan columnas de la tabla de financiamiento")
    return d


def _base(fig, alto=460):
    fig.update_layout(
        template="plotly_white", autosize=True, height=alto, showlegend=False,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Source Sans 3, Arial, sans-serif", size=13, color="#253c35"),
        margin=dict(l=137, r=52, t=24, b=60), dragmode=False,
        hoverlabel=dict(bgcolor="#fffdf7", font_size=14),
    )
    fig.update_xaxes(title_text="Millones de pesos", gridcolor="#e3e7df", zeroline=False, fixedrange=True)
    fig.update_yaxes(showgrid=False, zeroline=False, fixedrange=True, automargin=True)
    return fig


def vistas(datos):
    d = _datos(datos)
    salida = {}
    for clave, periodo, color in [("recursos", "1T 2026", VERDE),
                                  ("comparativo", "2025 · comparativo del reporte", "#8a80b2")]:
        p = d[d.tipo.eq("flujo") & d.periodo.eq(periodo)].copy()
        # Funcionamiento está incluido en gastos totales: no sumar ambos.
        p = p.set_index("concepto").loc[["Gastos totales", "Gastos de funcionamiento",
                                         "Transferencias y subsidios", "Ingresos de gestión"]].reset_index()
        f = _base(go.Figure(go.Bar(
            x=p.valor / 1e6, y=["<br>".join(wrap(str(s), 19)) for s in p.concepto],
            orientation="h", width=0.5, marker_color=color,
            text=[f"{v / 1e6:.2f}" for v in p.valor], textposition="outside", cliponaxis=False,
            textfont=dict(size=15), customdata=list(zip(p.concepto, p.valor)),
            hovertemplate="<b>%{customdata[0]}</b><br>$%{customdata[1]:,.2f} MXN<extra>" + periodo + "</extra>",
        )))
        f.update_xaxes(range=[0, float(p.valor.max()) / 1e6 * 1.28])
        salida[clave] = f
    p = d[d.tipo.eq("activo")].sort_values("valor")
    patrimonio = _base(go.Figure(go.Bar(
        x=p.valor / 1e6, y=["<br>".join(wrap(str(s), 19)) for s in p.concepto],
        orientation="h", width=0.5,
        marker_color=[AMBAR if v < 0 else VERDE for v in p.valor],
        text=[f"{v / 1e6:.2f}" for v in p.valor], textposition="outside", cliponaxis=False,
        customdata=list(zip(p.concepto, p.valor)),
        hovertemplate="<b>%{customdata[0]}</b><br>$%{customdata[1]:,.2f} MXN<extra>Saldo al 31-mar-2026</extra>",
    )), alto=470)
    patrimonio.update_xaxes(range=[float(p.valor.min()) / 1e6 * 1.3, float(p.valor.max()) / 1e6 * 1.3],
                             zeroline=True, zerolinecolor="#a4afa4", zerolinewidth=1)
    salida["patrimonio"] = patrimonio
    return salida


def figura(datos=None):
    """Exporta las doce cifras apiladas, sin comparar periodos como tasas."""
    v = vistas(datos)
    fig = make_subplots(rows=3, cols=1, vertical_spacing=0.13,
                        subplot_titles=("Recursos reportados · enero–marzo 2026",
                                        "Columna comparativa 2025 · periodo no equiparado",
                                        "Patrimonio · saldo al 31-mar-2026"))
    for i, f in enumerate(v.values(), 1):
        for trace in f.data:
            fig.add_trace(trace, row=i, col=1)
        fig.update_xaxes(range=f.layout.xaxis.range, row=i, col=1)
    _base(fig, alto=1350)
    fig.update_layout(title=dict(text="Financiamiento e infraestructura · Memoria UPY", x=0.03),
                      paper_bgcolor="#fffdf8", plot_bgcolor="#fffdf8",
                      font_family="DejaVu Sans, Arial, sans-serif",
                      margin=dict(l=190, r=100, t=115, b=115))
    fig.add_annotation(x=0, y=-0.08, xref="paper", yref="paper", showarrow=False, xanchor="left",
                       text="2025 conserva el alcance del reporte; no se calculan tasas contra 1T 2026.<br>Activos: saldos contables. Gastos totales incluyen los de funcionamiento; no sumarlos.",
                       align="left", font_size=12)
    return fig
