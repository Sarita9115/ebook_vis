"""Figuras documentales del equipo 1, sin datos de respaldo ni geografía supuesta."""
from textwrap import wrap
from numbers import Number
import pandas as pd
import plotly.graph_objects as go

VERDE, VIOLETA, AMBAR = "#246653", "#6252a0", "#b66a29"
MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio",
         "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre")


def fecha(valor, precision="dia"):
    if pd.isna(valor) or str(valor) == "":
        return "Sin fecha publicada"
    f = pd.to_datetime(valor, unit="ms") if isinstance(valor, Number) else pd.to_datetime(valor)
    if precision == "año":
        return str(f.year)
    mes = MESES[f.month - 1]
    return f"{mes} {f.year}" if precision == "mes" else f"{f.day} {mes} {f.year}"


def _base(fig, titulo, alto):
    fig.update_layout(template="plotly_white", title=dict(text=titulo, x=0.03),
        autosize=True, height=alto, paper_bgcolor="#fffdf8", plot_bgcolor="#fffdf8",
        font=dict(family="DejaVu Sans, Arial, sans-serif", color="#253c35", size=13),
        margin=dict(l=30,r=35,t=90,b=65), showlegend=False,
        hoverlabel=dict(bgcolor="#fffdf8", font_size=13))
    fig.update_xaxes(visible=False, fixedrange=True)
    fig.update_yaxes(visible=False, fixedrange=True)
    return fig


def documental(datos, titulo):
    if datos is None or len(datos) == 0:
        raise ValueError("Se requiere oro publicado; no hay datos de respaldo")
    d = datos.copy()
    gobierno = "anio" in d
    d = d.sort_values("anio" if gobierno else "fecha")
    n = len(d)
    fig = _base(go.Figure(), titulo, max(460, n * 140 + 160))
    ys = list(range(n - 1, -1, -1))
    fig.add_trace(go.Scatter(x=[0]*n,y=ys,mode="lines+markers",
        line=dict(color="#d6dfd2",width=3),marker=dict(size=14,color=VERDE),
        customdata=[[str(f.get("hito",f.get("titulo",""))),str(f.get("detalle",f.get("nota","")))] for _,f in d.iterrows()],
        hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]}<extra></extra>"))
    for y, (_, f) in zip(ys,d.iterrows()):
        cuando = str(int(f.anio)) if gobierno else fecha(f.fecha, f.get("precision","dia"))
        hito = str(f.get("hito", f.get("titulo","")))
        tipo = str(f.get("tipo",""))
        texto = f"<b>{cuando}</b><br>" + "<br>".join(wrap(hito, 32))
        fig.add_annotation(x=0.08,y=y,xref="paper",yref="y",text=texto,
                            showarrow=False,xanchor="left",align="left",font_size=13)
    fig.update_xaxes(range=[-0.02,1])
    fig.update_yaxes(range=[-0.5,n-0.5])
    fig.add_annotation(x=0,y=-0.08,xref="paper",yref="paper",xanchor="left",
        text="Orden documental.<br>La separación entre tarjetas<br>no representa duración.",
        showarrow=False,font_size=11)
    return fig


def carreras(datos):
    if datos is None or len(datos)==0:
        raise ValueError("Se requiere oro publicado; no hay datos de respaldo")
    d=datos.copy();n=len(d)
    fig=_base(go.Figure(),"Carreras y modalidades · dos etapas de formación",max(780,n*185+160))
    for i,f in enumerate(d.itertuples()):
        y=n-1-i
        fig.add_trace(go.Scatter(x=[0.06,0.9],y=[y,y],mode="lines+markers",
            line=dict(color="#b8cbb6",width=3),marker=dict(color=[VERDE,VIOLETA],size=14),
            customdata=[f.tsu,f.ingenieria],
            hovertemplate="%{customdata}<extra></extra>"))
        fig.add_annotation(x=0,y=y+.35,xref="paper",text="<b>"+"<br>".join(wrap(f.programa,35))+"</b>",showarrow=False,
                            align="left",xanchor="left",font_size=14)
        for x,label,valor in [(0.03,"TSU",f.tsu),(0.55,"INGENIERÍA",f.ingenieria)]:
            fig.add_annotation(x=x,y=y,xref="paper",
                text=label+"<br>"+"<br>".join(wrap(str(valor),18)),showarrow=False,
                align="left",xanchor="left",yshift=-20,font_size=12)
    fig.update_xaxes(range=[0,1]);fig.update_yaxes(range=[-.5,n-.35])
    fig.add_annotation(x=0,y=-.08,xref="paper",yref="paper",showarrow=False,xanchor="left",
        text="Rutas de titulación documentadas.<br>No representa matrícula, duración<br>ni tasas de conclusión.",font_size=11)
    return fig


def movilidad(datos):
    if datos is None or len(datos)==0:
        raise ValueError("Se requiere oro publicado; no hay datos de respaldo")
    d=datos.copy().sort_values("fecha");n=len(d)
    fig=_base(go.Figure(),"Movilidad internacional · conexiones documentadas",max(900,n*160+150))
    colores={"Entrante":VERDE,"Saliente":VIOLETA,"Convenio":AMBAR}
    for i,(_,f) in enumerate(d.iterrows()):
        y=n-1-i;sentido=str(f.sentido)
        if sentido=="Entrante":
            origen,destino=f.pais,"Yucatán"
        elif sentido=="Saliente":
            origen,destino="Yucatán",f.pais
        else:origen,destino="UPY",f.institucion_aliada
        fig.add_trace(go.Scatter(x=[0,.9],y=[y,y],mode="lines+markers",
             marker=dict(size=11,color=colores.get(sentido,VERDE),symbol="diamond-open" if sentido=="Convenio" else "circle"),
             line=dict(color=colores.get(sentido,VERDE),width=2,dash="dot" if sentido=="Convenio" else "solid"),
             hovertemplate=str(f.nota)+"<extra></extra>"))
        conteo="Sin conteo publicado" if pd.isna(f.participantes_total) else f"{f.participantes_total:g} participantes del grupo reportado"
        fig.add_annotation(x=0,y=y+.28,xref="paper",showarrow=False,xanchor="left",align="left",
            text=f"<b>{fecha(f.fecha,f.precision)}</b> · {sentido}<br>{origen} → {destino}")
        fig.add_annotation(x=0,y=y-.23,xref="paper",showarrow=False,xanchor="left",align="left",
            text=conteo,font=dict(size=12,color="#61736b"))
    fig.update_xaxes(range=[-.02,1]);fig.update_yaxes(range=[-.6,n-.4])
    fig.add_annotation(x=0,y=-.06,xref="paper",yref="paper",showarrow=False,xanchor="left",
        text="Esquema de conexiones, no mapa geográfico.<br>No sumar participantes como un total<br>de estudiantes UPY.",font_size=11)
    return fig


def participacion(datos):
    fig=documental(datos,"Participación estudiantil · experiencias y comunidad")
    # Las magnitudes se distinguen en texto; los premios no se codifican como personas.
    d=datos.copy().sort_values("fecha")
    for y,(_,f) in zip(range(len(d)-1,-1,-1),d.iterrows()):
        partes=[]
        if pd.notna(f.get("premios")):partes.append(f"{f.premios:g} premios reportados")
        if pd.notna(f.get("estudiantes")):partes.append(f"{f.estudiantes:g} estudiantes reportados")
        if not partes:partes.append("Sin conteo de estudiantes publicado")
        fig.add_annotation(x=.08,y=y-.36,xref="paper",showarrow=False,xanchor="left",
            text=" · ".join(partes),font=dict(size=12,color=VIOLETA))
    fig.update_layout(height=max(660,len(d)*190+160))
    return fig
