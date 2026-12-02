"""Seis estaciones editoriales de UPY sobre las tablas ya publicadas."""
import importlib.util
from pathlib import Path
import pandas as pd
from dash import dcc, html

RAIZ=Path(__file__).resolve().parents[2]
SLUGS=("gobierno_universitario","carreras_modalidades","investigacion_aplicada",
       "vinculacion_empleo","movilidad_internacional","participacion_estudiantil")
ORDEN=("gobierno_universitario","trayectoria_estudiantil","financiamiento_infraestructura",
       "carreras_modalidades","investigacion_aplicada","vinculacion_empleo",
       "movilidad_internacional","participacion_estudiantil")
TEMAS=("Gobierno universitario","Trayectoria estudiantil","Financiamiento e infraestructura",
       "Carreras y modalidades","Investigación aplicada","Vinculación y empleo",
       "Movilidad internacional","Participación estudiantil")


def _cargar(path,nombre):
    spec=importlib.util.spec_from_file_location(nombre,RAIZ/path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


ui=_cargar(Path("app/historias/equipo1_paneles.py"),"e1_marco_estaciones")
diseno=_cargar(Path("figures/1/diseno_editorial.py"),"e1_fechas_estaciones")


def _presente(v):
    return v is not None and not pd.isna(v) and str(v)!=""


def _texto(v):
    if not _presente(v):
        return "No publicado"
    return f"{v:g}" if isinstance(v,(int,float)) else str(v)


def _evidencia(f):
    url=f.get("fuente_url")
    return html.A("Leer la fuente ↗",href=url,target="_blank",rel="noopener noreferrer",
                  className="e1-evidence-link") if _presente(url) else None


def _registro(f,fecha,titulo,detalle,indice,etiqueta=None):
    return html.Details([
        html.Summary([
            html.Span(f"{indice+1:02}",className="e1-event-index"),
            html.Span([html.Span(fecha,className="e1-event-date"),html.Strong(titulo),
                       html.Span(etiqueta or str(f.get("tipo","Documento")),className="e1-event-kind")]),
        ]),
        html.Div([html.P(detalle),_evidencia(f)],className="e1-event-body"),
    ],className="e1-event",open=indice==0)


def _tabla(d,columnas):
    return html.Details([html.Summary("Consultar los registros"),
        html.Div(html.Table([html.Caption("Registros publicados · sin completar cifras ausentes"),
            html.Thead(html.Tr([html.Th(t,scope="col") for _,t in columnas])),
            html.Tbody([html.Tr([html.Td(_texto(f.get(c))) for c,_ in columnas]) for _,f in d.iterrows()])]),
            className="e1-table-scroll")],className="e1-data")


def _sintesis(slug,d):
    m=_cargar(Path("figures/1")/slug/"figura.py","e1_vista_"+slug)
    return html.Details([html.Summary("Explorar la síntesis visual"),
        dcc.Graph(id="e1-sintesis-"+slug,figure=m.vista(d),responsive=True,
                  config=ui.CONFIG)],className="e1-synthesis")


def _contexto(titulo,texto):
    return html.Aside([html.Span("ALCANCE DE LA EVIDENCIA",className="e1-overline"),
                      html.H3(titulo),html.P(texto)],className="e1-context")


def _gobierno(d):
    d=d.sort_values("anio")
    institucion=d[d.tipo.eq("Institucional")]
    registros=d[~d.tipo.eq("Institucional")]
    cards=[_registro(f,str(int(f.anio)),f.hito,f.detalle,i) for i,(_,f) in enumerate(d.iterrows())]
    return dict(titulo="Una universidad con historia.",intro="Sigue los documentos que cuentan el nacimiento de la UPY y quiénes aparecen al frente de ella.",
        sello=f"Registros · {int(d.anio.min())}–{int(d.anio.max())}",imagen="e1-gobierno.svg",
        tarjetas=[ui._tarjeta(str(int(institucion.anio.min())),"Creación de la UPY","Año del decreto documentado.","e1-kpi-main"),
                  ui._tarjeta(str(len(d)),"Registros documentales","Cada tarjeta conserva su propia evidencia."),
                  ui._tarjeta(str(len(registros)),"Registros de rectoría","No son periodos completos de nombramiento.")],
        contenido=html.Div(cards,className="e1-events"),
        tabla=_tabla(d,[("anio","Año del registro"),("hito","Hito o titular"),("tipo","Tipo de evidencia")]),
        contexto=[_contexto("Los documentos marcan momentos, no mandatos.","Las fechas indican el año del documento o de la consulta. No acreditan el inicio ni el fin de cada gestión; no se dibujan periodos de rectoría supuestos.")],
        explora_titulo="Cinco momentos para abrir y leer.",explora_texto="Selecciona cada documento para conocer qué acredita.")


def _carreras(d,catalogo):
    cards=[]
    for i,(_,f) in enumerate(d.iterrows()):
        fecha=diseno.fecha(f.fecha_hito,f.precision) if _presente(f.fecha_hito) else "Sin fecha de hito publicada"
        clave={"Robótica Computacional":"ciees","Ciberseguridad":"apertura"}.get(f.programa)
        fuentes_hito=catalogo[catalogo.fuente_id.eq(clave)] if clave else catalogo.iloc[:0]
        enlaces_hito=[html.A("Documento del hito ↗",href=u,target="_blank",rel="noopener noreferrer",
                            className="e1-evidence-link") for u in fuentes_hito.url]
        cards.append(html.Article([
            html.Div([html.Span(f"{i+1:02}",className="e1-course-number"),html.Span("DOBLE TITULACIÓN",className="e1-overline")],className="e1-course-head"),
            html.H3(f.programa),
            html.Div([html.Span("TSU",className="e1-degree-label"),html.P(f.tsu),
                html.Span("↓",className="e1-path-arrow",**{"aria-hidden":"true"}),
                html.Span("INGENIERÍA",className="e1-degree-label"),html.P(f.ingenieria)],className="e1-degree-path"),
            html.Details([html.Summary("Modalidad y evidencia"),html.P(f.modalidad),
                html.P(fecha,className="e1-event-date"),html.P(f.hito),_evidencia(f),*enlaces_hito]),
        ],className="e1-course"))
    fechados=int(d.fecha_hito.map(_presente).sum())
    return dict(titulo="Cuatro caminos para construir el futuro.",
        intro="Explora los programas documentados y las dos etapas de su ruta de titulación, del TSU a la ingeniería.",
        sello="Oferta documentada · portal UPY",imagen="e1-carreras.svg",
        tarjetas=[ui._tarjeta(str(len(d)),"Programas documentados","Según la oferta institucional consultada.","e1-kpi-main"),
                  ui._tarjeta("TSU → Ing.","Ruta de titulación","Dos etapas; no una duración o tasa de conclusión.","e1-kpi-text"),
                  ui._tarjeta(str(fechados),"Hitos con fecha","Apertura o acreditación, según su fuente.")],
        contenido=html.Div(cards,className="e1-course-grid"),
        tabla=_tabla(d,[("programa","Programa"),("tsu","TSU"),("ingenieria","Ingeniería"),("modalidad","Modalidad / alcance")]),
        contexto=[_contexto("La oferta y sus matices.","Ciberseguridad se anuncia como mixta, mientras la misma ficha también muestra presencial. Se conserva esa discrepancia. La oferta actual documentada no equivale a la matrícula ANUIES de 2022.")],
        explora_titulo="De una etapa a la siguiente.",explora_texto="Abre «Modalidad y evidencia» para consultar los hitos de cada programa.")


def _documentales(slug,d):
    d=d.copy().sort_values("fecha")
    d["fecha_publicada"]=[diseno.fecha(f.fecha,f.precision) for f in d.itertuples()]
    investigacion=slug=="investigacion_aplicada"
    cards=[_registro(f,f.fecha_publicada,f.hito,f.detalle,i) for i,(_,f) in enumerate(d.iterrows())]
    if investigacion:
        nodos=d[d.nodos.notna()].iloc[0]
        return dict(titulo="Ideas que encuentran un laboratorio.",
            intro="Tres registros muestran espacios, anuncios y colaboraciones de investigación. Abre cada ficha para conocer la evidencia.",
            sello="Laboratorios y colaboración",imagen="e1-investigacion.svg",
            tarjetas=[ui._tarjeta(str(len(d)),"Hitos documentados","Laboratorio, anuncio y encuentro.","e1-kpi-main"),
                      ui._tarjeta(_texto(nodos.nodos),"Nodos del clúster","Cifra del laboratorio Intel, documentada en 2017."),
                      ui._tarjeta("Sin total","Proyectos concluidos","Las fuentes no publican un inventario completo.","e1-kpi-text")],
            contenido=html.Div(cards,className="e1-events"),
            tabla=_tabla(d,[("fecha_publicada","Fecha publicada"),("hito","Registro"),("tipo","Tipo"),("nodos","Nodos")]),
            contexto=[_contexto("Un anuncio conserva su nombre.","El registro de Misty Robotics acredita un acuerdo anunciado para instalar un centro. No acredita su conclusión ni empleos creados; los 88 nodos no son 88 proyectos.")],
            explora_titulo="Del laboratorio a la colaboración.",explora_texto="Cada ficha distingue lo inaugurado, lo anunciado y lo documentado como colaboración.")
    feria=d[d.dias.notna()].iloc[0]
    return dict(titulo="Puentes hacia nuevas oportunidades.",
        intro="Un convenio y una feria acercan a la comunidad universitaria con el sector productivo. Aquí se muestra lo que sus fuentes permiten afirmar.",
        sello="Vinculación documentada",imagen="e1-vinculacion.svg",
        tarjetas=[ui._tarjeta(str(len(d)),"Iniciativas documentadas","Acuerdo de colaboración y feria.","e1-kpi-main"),
                  ui._tarjeta(_texto(feria.dias),"Días de la feria","Del 16 al 20 de noviembre de 2026, inclusive."),
                  ui._tarjeta("No publicado","Tasa de empleo","No se infiere a partir de convenios o ferias.","e1-kpi-text")],
        contenido=html.Div(cards,className="e1-events e1-bridge-events"),
        tabla=_tabla(d,[("fecha_publicada","Inicio / fecha"),("hito","Iniciativa"),("fecha_fin","Fin publicado"),("dias","Días")]),
        contexto=[_contexto("Una oportunidad no es una contratación.","Las fuentes documentan colaboración, formación y una feria de estadías. No publican entrevistas, ofertas, contrataciones efectivas ni salarios.")],
        explora_titulo="Dos formas de tender un puente.",explora_texto="Selecciona la iniciativa para leer qué ocurrió y hasta dónde llega la información.")


def _movilidad(d):
    d=d.copy().sort_values("fecha")
    d["fecha_publicada"]=[diseno.fecha(f.fecha,f.precision) for f in d.itertuples()]
    tabs=[]
    for i,pais in enumerate(d.pais.drop_duplicates()):
        grupo=d[d.pais.eq(pais)];cards=[]
        for j,(_,f) in enumerate(grupo.iterrows()):
            origen,destino=(f.pais,"Yucatán") if f.sentido=="Entrante" else ("Yucatán",f.pais)
            if f.sentido=="Convenio":origen,destino="UPY",f.institucion_aliada
            conteo=(_texto(f.participantes_total)+" participantes del grupo reportado") if _presente(f.participantes_total) else "Sin conteo de participantes publicado"
            cards.append(html.Article([
                html.Div([html.Span(f.fecha_publicada,className="e1-event-date"),
                    html.Span(f.sentido,className="e1-route-kind")],className="e1-route-meta"),
                html.Div([html.Strong(origen),html.Span("↔" if f.sentido=="Convenio" else "→",**{"aria-hidden":"true"}),
                    html.Strong(destino)],className="e1-route-line"),
                html.P(f.institucion_aliada,className="e1-route-partner"),
                html.Details([html.Summary(f.titulo),html.P(conteo,className="e1-route-count"),
                    html.P(f.nota),_evidencia(f)],open=j==0),
            ],className="e1-route"))
        tabs.append(ui._tab(pais,"pais-"+str(i),html.Div(cards,className="e1-route-grid")))
    return dict(titulo="Conexiones que cruzan fronteras.",
        intro="Sigue los intercambios y acuerdos documentados entre Yucatán y sus instituciones aliadas, con cada grupo en su contexto.",
        sello="Movilidad y colaboración internacional",imagen="e1-movilidad.svg",
        tarjetas=[ui._tarjeta(str(len(d)),"Eventos documentados","Intercambios, campamento y carta de intención.","e1-kpi-main"),
                  ui._tarjeta(str(d.pais.nunique()),"Países vinculados","Según las instituciones de los registros."),
                  ui._tarjeta(str(d.institucion_aliada.nunique()),"Instituciones aliadas","No equivale a un padrón completo de convenios.")],
        contenido=dcc.Tabs(id="e1-movilidad-paises",value="pais-0",className="e1-tabs",parent_className="e1-tabs-container",
                          mobile_breakpoint=0,children=tabs),
        tabla=_tabla(d,[("fecha_publicada","Fecha publicada"),("institucion_aliada","Institución"),("pais","País"),("sentido","Sentido"),("participantes_total","Participantes del grupo")]),
        contexto=[_contexto("Cada cifra describe a su propio grupo.","Los participantes pueden incluir otras universidades y profesores. El grupo de Cardiff tiene diez personas, de las que seis son de la UPY. Los eventos no se suman como un total de estudiantes UPY; una carta de intención no es un viaje.")],
        explora_titulo="¿De dónde llegan y hacia dónde van?",explora_texto="Elige un país y abre el registro. Las flechas muestran el sentido del intercambio, no distancia geográfica.")


def _participacion(d):
    d=d.copy().sort_values("fecha")
    d["fecha_publicada"]=[diseno.fecha(f.fecha,f.precision) for f in d.itertuples()]
    estudiantes=d[d.estudiantes.notna()].iloc[0];premios=d[d.premios.notna()].iloc[0]
    cards=[]
    for i,(_,f) in enumerate(d.iterrows()):
        clases="e1-activity e1-community" if f.tipo!="Competencia" else "e1-activity"
        magnitud=(_texto(f.estudiantes)+" estudiantes") if _presente(f.estudiantes) else (
            _texto(f.premios)+" premios reportados" if _presente(f.premios) else "Sin conteo de estudiantes publicado")
        cards.append(html.Article([
            html.Div([html.Span("✦" if f.tipo=="Competencia" else "◉",**{"aria-hidden":"true"}),
                html.Span(f.tipo,className="e1-overline")],className="e1-activity-top"),
            html.P(f.fecha_publicada,className="e1-event-date"),html.H3(f.titulo),
            html.P(magnitud,className="e1-activity-number"),html.P(f.lugar,className="e1-route-partner"),
            html.Details([html.Summary("Leer la experiencia"),html.P(f.nota),_evidencia(f)],open=i==len(d)-1),
        ],className=clases))
    return dict(titulo="Talento que sale del aula.",
        intro="De la competencia a la plaza pública: experiencias documentadas de robótica y trabajo con la comunidad.",
        sello="Participación y comunidad",imagen="e1-participacion.svg",
        tarjetas=[ui._tarjeta(_texto(estudiantes.estudiantes),"Estudiantes de RoboKaan","Equipo reportado en la actividad de Ucú.","e1-kpi-main"),
                  ui._tarjeta(_texto(premios.premios),"Podios en Robot ratón","Resultados de 2025; son premios, no personas."),
                  ui._tarjeta(str(len(d)),"Experiencias documentadas","No es un inventario de toda la participación estudiantil.")],
        contenido=html.Div(cards,className="e1-activity-grid"),
        tabla=_tabla(d,[("fecha_publicada","Fecha publicada"),("titulo","Actividad"),("lugar","Lugar"),("estudiantes","Estudiantes"),("premios","Premios")]),
        contexto=[_contexto("Lo que sabemos de las personas y los premios.","Se distinguen los 23 estudiantes reportados en RoboKaan de los dos podios de Robot ratón. En los otros registros no se completa con ceros un conteo de estudiantes ausente; las fechas parciales mantienen su precisión.")],
        explora_titulo="Tres experiencias, distintas formas de participar.",explora_texto="Abre cada experiencia para consultar el alcance del dato y su fuente.")


def pagina(slug,datos,catalogo,control):
    if slug not in SLUGS:raise ValueError("Estación desconocida")
    d=datos.copy()
    if d.empty:raise LookupError("No hay oro publicado")
    if slug=="gobierno_universitario":p=_gobierno(d)
    elif slug=="carreras_modalidades":p=_carreras(d,catalogo)
    elif slug in ("investigacion_aplicada","vinculacion_empleo"):p=_documentales(slug,d)
    elif slug=="movilidad_internacional":p=_movilidad(d)
    else:p=_participacion(d)
    i=ORDEN.index(slug)
    p.update(numero=f"{i+1:02}",tema=TEMAS[i],clase="e1-paneles e1-restantes",
             alt="Ilustración conceptual: "+TEMAS[i].lower()+". No representa cantidades.",
             anterior=(ORDEN[i-1],TEMAS[i-1]) if i>0 else (ORDEN[-1],TEMAS[-1]),
             siguiente=(ORDEN[i+1],TEMAS[i+1]) if i<7 else (ORDEN[0],TEMAS[0]))
    p["tabs"]=html.Div([p.pop("contenido"),p.pop("tabla"),_sintesis(slug,d)])
    return ui.marco(p,d,catalogo,control)
