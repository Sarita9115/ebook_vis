"""Trayectoria estudiantil: matrícula, composición por programa y egreso.

viz_id: 1.trayectoria_estudiantil

Columnas de `datos`: tipo, categoria, valor, periodo. Valores admitidos en tipo:
matricula_programa, matricula_total, sexo, egresados.
Lee la serie ANUIES de oro y distingue la cifra contextual de la Gaceta 2023.
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def figura(datos=None) -> go.Figure:
    """Construye una figura con los datos de matrícula y egreso disponibles."""
    if datos is None or (hasattr(datos, "empty") and datos.empty):
        raise ValueError("Se requiere la tabla de oro publicada; no hay datos de respaldo.")
    else:
        df = datos.copy() if hasattr(datos, "copy") else pd.DataFrame(datos)
        requeridas = {"tipo", "categoria", "valor", "periodo"}
        faltantes = requeridas.difference(df.columns)
        if faltantes:
            raise ValueError(f"A datos le faltan columnas: {', '.join(sorted(faltantes))}")

    programas = df[df["tipo"] == "matricula_programa"].copy()
    totales = df[df["tipo"].isin(["matricula_total", "matricula_contexto"])].copy()
    sexos = df[df["tipo"] == "sexo"].copy()
    egresados = df[df["tipo"] == "egresados"]
    anio = programas["periodo"].max()

    fig = make_subplots(
        rows=1, cols=3,
        subplot_titles=(f"Matrícula por programa ({anio})", "Registros de matrícula", f"Composición por sexo ({anio})"),
        specs=[[{"type": "xy"}, {"type": "xy"}, {"type": "domain"}]],
        column_widths=[0.39, 0.30, 0.31], horizontal_spacing=0.11,
    )
    programas = programas.sort_values("valor")
    fig.add_trace(go.Bar(
        x=programas["valor"], y=programas["categoria"], orientation="h",
        marker_color="#6D28D9", text=programas["valor"], textposition="outside",
        hovertemplate="%{y}: %{x} estudiantes<extra></extra>", name="Matrícula por programa",
    ), row=1, col=1)
    totales = totales.sort_values("categoria")
    fig.add_trace(go.Bar(
        x=totales["categoria"], y=totales["valor"],
        marker_color=["#F59E0B" if tipo == "matricula_contexto" else "#0F766E" for tipo in totales["tipo"]],
        text=totales["valor"], textposition="outside",
        customdata=totales["fuente_id"].map({"matricula": "Data México · ANUIES", "gaceta": "Gaceta SIIDETEY"}),
        hovertemplate="%{x}: %{y} estudiantes<br>Fuente: %{customdata}<extra></extra>",
        name="Matrícula reportada",
    ), row=1, col=2)
    if not sexos.empty:
        fig.add_trace(go.Pie(
            labels=sexos["categoria"], values=sexos["valor"], hole=0.58,
            marker=dict(colors=["#6D28D9", "#F59E0B"]),
            textinfo="label+percent", hovertemplate="%{label}: %{value} (%{percent})<extra></extra>",
            showlegend=False,
        ), row=1, col=3)
    if egresados.empty:
        raise ValueError("Falta la serie de egreso de oro")
    anio_egreso = egresados["periodo"].max()
    total_egresados = int(egresados.loc[egresados["periodo"].eq(anio_egreso), "valor"].iloc[0])
    centro = sum(fig.data[-1].domain.x) / 2 if not sexos.empty else 0.84
    fig.add_annotation(x=centro, y=0.5, xref="paper", yref="paper", showarrow=False,
                       xanchor="center", yanchor="middle",
                       text=f"<b>{total_egresados}</b><br>egresados reportados<br>en {anio_egreso}",
                       font=dict(size=14, color="#334155"), align="center")
    fig.update_layout(
        title=dict(text="Trayectoria estudiantil en la UPY: matrícula y egreso", x=0.02),
        template="plotly_white", height=500, margin=dict(l=30, r=35, t=105, b=105),
        showlegend=False,
        annotations=list(fig.layout.annotations) + [dict(
            x=0.01, y=-0.23, xref="paper", yref="paper", showarrow=False,
            text="Data México: serie ANUIES. El registro de 530 alumnos de la Gaceta 2023 es contexto documental y no pertenece a la misma serie anual.",
            font=dict(size=10, color="#475569"), align="left",
        )],
    )
    fig.update_xaxes(title_text="Estudiantes", row=1, col=1, showgrid=True, gridcolor="#E2E8F0")
    fig.update_xaxes(range=[0, float(programas["valor"].max()) * 1.18], row=1, col=1)
    fig.update_yaxes(title_text="", row=1, col=1)
    fig.update_yaxes(title_text="Estudiantes", row=1, col=2, showgrid=True, gridcolor="#E2E8F0")
    return fig
