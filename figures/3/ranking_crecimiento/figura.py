"""Tasa promedio anual de la población en viviendas particulares habitadas,
INEGI CPV 2020 / EIC 2025. Solo Campeche, Quintana Roo y Yucatán.
CONAPO (serie municipal agregada) es un contraste, no se mezcla con la tasa oficial.
"""
import json
import pandas as pd
import plotly.graph_objects as go
from shapely.geometry import shape

BG='#F7F7F2'; INK='#1C3E39'; GREEN='#2D7767'; BRICK='#C47757'

def figura(datos)->go.Figure:
    d=pd.DataFrame(datos).sort_values('tasa_anual_pct',ascending=True)
    if len(d)!=3 or set(d.cve_ent.astype(str).str.zfill(2))!={'04','23','31'}: raise ValueError('Se necesitan las tres entidades peninsulares')
    fig=go.Figure(); colores={'04':'#BDD8C8','31':'#C47757','23':'#266C5B'}
    for r in d.itertuples():
        k=str(r.cve_ent).zfill(2); g=shape(json.loads(r.geometry)); x=[];y=[]
        for p in (g.geoms if g.geom_type=='MultiPolygon' else [g]):
            xx,yy=p.exterior.xy; x+=list(xx)+[None]; y+=list(yy)+[None]
        tip=f'<b>{r.estado}</b><br>Tasa INEGI: {r.tasa_anual_pct:.1f}% anual<br>Población EIC 2025: {r.poblacion_2025:,.0f}<br>IC: {r.limite_inferior:,.0f}–{r.limite_superior:,.0f}<extra></extra>'
        fig.add_trace(go.Scatter(x=x,y=y,mode='lines',fill='toself',fillcolor=colores[k],line=dict(color=BG,width=2),hoveron='fills',hovertemplate=tip,showlegend=False,name=r.estado))
        p=g.representative_point();fig.add_trace(go.Scatter(x=[p.x],y=[p.y],mode='text',text=[f'{r.estado}<br>{r.tasa_anual_pct:.1f}%'],textfont=dict(color='white' if k!='04' else INK,size=13),hoverinfo='skip',showlegend=False))
    fig.add_trace(go.Bar(x=d.tasa_anual_pct,y=d.estado,orientation='h',xaxis='x2',yaxis='y2',marker_color=[colores[str(k).zfill(2)] for k in d.cve_ent],text=[f'{v:.1f}%' for v in d.tasa_anual_pct],textposition='outside',cliponaxis=False,hovertemplate='%{y}: %{x:.1f}% anual<extra></extra>',showlegend=False))
    fig.add_trace(go.Scatter(x=d.conapo_tasa_anual_pct,y=d.estado,xaxis='x2',yaxis='y2',mode='markers',marker=dict(symbol='diamond-open',size=12,color=INK,line=dict(width=2)),hovertemplate='%{y}<br>CONAPO: %{x:.2f}% anual<extra></extra>',name='CONAPO (contraste)',showlegend=False))
    fig.update_layout(autosize=True,height=650,paper_bgcolor=BG,plot_bgcolor=BG,font=dict(family='Arial',color=INK,size=13),margin=dict(l=42,r=38,t=105,b=82),title=dict(text='<b>El pulso demográfico de la península</b><br><sup>Tasa de crecimiento promedio anual · 2020–2025</sup>',x=.03),xaxis=dict(domain=[.02,.54],visible=False,fixedrange=True),yaxis=dict(domain=[.12,.89],visible=False,scaleanchor='x',scaleratio=1.07,fixedrange=True),xaxis2=dict(domain=[.73,.96],range=[0,3.0],ticksuffix='%',gridcolor='#DFE7DE',zeroline=False,anchor='y2'),yaxis2=dict(domain=[.25,.78],anchor='x2',automargin=True,categoryorder='array',categoryarray=d.estado.tolist()),annotations=[dict(x=.03,y=.97,xref='paper',yref='paper',text='<b>01 · TERRITORIO</b>',showarrow=False,xanchor='left'),dict(x=.60,y=.97,xref='paper',yref='paper',text='<b>02 · RANKING REGIONAL</b>',showarrow=False,xanchor='left'),dict(x=.60,y=.88,xref='paper',yref='paper',text='Barra: INEGI · rombo: CONAPO (contraste)',showarrow=False,xanchor='left',font=dict(size=11)),dict(x=.03,y=.03,xref='paper',yref='paper',text='INEGI: población en viviendas particulares habitadas. CONAPO: reconstrucción/proyección, distinta cobertura.',showarrow=False,xanchor='left',font=dict(size=11))],showlegend=False)
    return fig
