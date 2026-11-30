"""Financiamiento e infraestructura: flujos reportados y saldos contables.

viz_id: 1.financiamiento_infraestructura

Columnas de `datos`: tipo, concepto, periodo, valor. Valores de tipo:
flujo (enero-marzo 2026 y columna comparativa 2025 sin inferir su periodicidad)
y activo (saldo al 31-mar-2026). Los valores proceden exclusivamente de oro.
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def figura(datos=None) -> go.Figure:
    """Devuelve una comparación financiera trimestral y un corte de activos."""
    if datos is None or (hasattr(datos, "empty") and datos.empty):
        raise ValueError("Se requiere la tabla de oro publicada; no hay datos de respaldo.")
    else:
        df = datos.copy() if hasattr(datos, "copy") else pd.DataFrame(datos)
        requeridas = {"tipo", "concepto", "periodo", "valor"}
        faltantes = requeridas.difference(df.columns)
        if faltantes:
            raise ValueError(f"A datos le faltan columnas: {', '.join(sorted(faltantes))}")

    flujos = df[df["tipo"] == "flujo"]
    activos = df[df["tipo"] == "activo"]
    fig = make_subplots(
        rows=1, cols=2,
        subplot_titles=("Flujos y comparativo del reporte (millones de pesos)", "Saldos de activos al 31 de marzo de 2026 (millones de pesos)"),
        specs=[[{"type": "xy"}, {"type": "xy"}]],
        column_widths=[0.56, 0.44], horizontal_spacing=0.15,
    )
    for periodo, color in [("2025 · comparativo del reporte", "#94A3B8"), ("1T 2026", "#6D28D9")]:
        parte = flujos[flujos["periodo"] == periodo]
        fig.add_trace(go.Bar(
            name=periodo, x=parte["concepto"], y=parte["valor"] / 1_000_000,
            marker_color=color, text=(parte["valor"] / 1_000_000).round(2),
            texttemplate="%{text:.2f}", textposition="outside",
            hovertemplate="%{x}<br>%{y:.2f} millones de pesos<extra>" + periodo + "</extra>",
        ), row=1, col=1)
    activos = activos.sort_values("valor")
    fig.add_trace(go.Bar(
        x=activos["valor"] / 1_000_000, y=activos["concepto"], orientation="h",
        marker_color=["#D97706" if v < 0 else "#0F766E" for v in activos["valor"]],
        text=(activos["valor"] / 1_000_000).round(2), texttemplate="%{text:.2f}",
        textposition="outside",
        hovertemplate="%{y}<br>%{x:.2f} millones de pesos<extra></extra>",
        showlegend=False,
    ), row=1, col=2)
    fig.update_layout(
        title=dict(text="Financiamiento e infraestructura de la UPY", x=0.02),
        template="plotly_white", height=570, barmode="group",
        margin=dict(l=35, r=35, t=145, b=150), legend=dict(orientation="h", y=1.24, x=0.02),
        annotations=list(fig.layout.annotations) + [dict(
            x=0.01, y=-0.31, xref="paper", yref="paper", showarrow=False,
            text="2026: enero-marzo. 2025: columna comparativa del documento, sin asumir igualdad de periodos. Los activos son saldos contables, no inversión ejercida ni presupuestos autorizados.",
            font=dict(size=10, color="#475569"), align="left",
        )],
    )
    fig.update_yaxes(title_text="Millones de pesos", row=1, col=1, showgrid=True, gridcolor="#E2E8F0")
    fig.update_xaxes(title_text="Millones de pesos", row=1, col=2, showgrid=True, gridcolor="#E2E8F0")
    fig.update_xaxes(range=[-140, 140], row=1, col=2)
    return fig
