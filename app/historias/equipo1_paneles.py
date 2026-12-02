"""Marco editorial de UPY y presentación de matrícula y finanzas.

Sin callbacks de escritura ni consultas adicionales. Las pestañas contienen
figuras de la misma versión recibida por la página y funcionan en el cliente.
"""
import importlib.util
from pathlib import Path
import pandas as pd
from dash import dcc, html

SLUGS = ("trayectoria_estudiantil", "financiamiento_infraestructura")
RAIZ = Path(__file__).resolve().parents[2]
CONFIG = dict(displayModeBar=False, responsive=True, scrollZoom=False)


def _modulo(slug):
    spec = importlib.util.spec_from_file_location("e1_panel_" + slug, RAIZ / "figures/1" / slug / "figura.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _numero(v, decimales=0):
    return f"{float(v):,.{decimales}f}"


def _tarjeta(numero, etiqueta, nota, clase=""):
    return html.Div([
        html.P(etiqueta, className="e1-kpi-label"),
        html.P(numero, className="e1-kpi-value"),
        html.P(nota, className="e1-kpi-note"),
    ], className="e1-kpi " + clase)


def _tabla(d, columnas, moneda=False):
    encabezados = [html.Th(t, scope="col") for _, t in columnas]
    filas = []
    for _, fila in d.iterrows():
        celdas = []
        for clave, _ in columnas:
            valor = fila[clave]
            if clave == "valor":
                valor = ("$" + _numero(valor, 2)) if moneda else _numero(valor)
            celdas.append(html.Td(str(valor)))
        filas.append(html.Tr(celdas))
    return html.Details([
        html.Summary("Ver los datos de esta vista"),
        html.Div(html.Table([
            html.Caption("Valores publicados · " + ("pesos mexicanos" if moneda else "estudiantes")),
            html.Thead(html.Tr(encabezados)), html.Tbody(filas),
        ]), className="e1-table-scroll"),
    ], className="e1-data")


def _vista(clave, titulo, texto, figura, tabla, columnas, moneda=False, nota=None):
    return html.Div([
        html.Div([html.H3(titulo), html.P(texto)], className="e1-chart-heading"),
        dcc.Graph(id="e1-" + clave, figure=figura, responsive=True, config=CONFIG),
        html.P(nota, className="e1-chart-note") if nota else None,
        _tabla(tabla, columnas, moneda),
    ], className="e1-view", role="region", **{"aria-label": titulo})


def _tab(label, clave, contenido):
    return dcc.Tab(label=label, value=clave, children=contenido,
                   className="e1-tab", selected_className="e1-tab-selected")


def _matricula(d):
    vistas = _modulo(SLUGS[0]).vistas(d)
    serie = d[d.tipo.eq("matricula_total")].sort_values("periodo")
    primero, ultimo = serie.iloc[0], serie.iloc[-1]
    egreso = d[d.tipo.eq("egresados")].sort_values("periodo").iloc[-1]
    programas = d[d.tipo.eq("matricula_programa")]
    programas = programas[programas.periodo.eq(programas.periodo.max())]
    sexo = d[d.tipo.eq("sexo")]
    sexo = sexo[sexo.periodo.eq(sexo.periodo.max())]
    diferencia = float(ultimo.valor) - float(primero.valor)
    cambio = ("más" if diferencia >= 0 else "menos")
    tarjetas = [
        _tarjeta(_numero(ultimo.valor), "Estudiantes matriculados", f"ANUIES · {ultimo.periodo}", "e1-kpi-main"),
        _tarjeta(("+" if diferencia >= 0 else "−") + _numero(abs(diferencia)), "Cambio en la matrícula",
                 f"Estudiantes {cambio} entre {primero.periodo} y {ultimo.periodo}."),
        _tarjeta(_numero(egreso.valor), "Egresados reportados", f"ANUIES · {egreso.periodo}. Conteo independiente de matrícula."),
    ]
    tabs = dcc.Tabs(id="e1-matricula-tabs", value="evolucion", className="e1-tabs",
        parent_className="e1-tabs-container", mobile_breakpoint=0, children=[
        _tab("Evolución", "evolucion", _vista("evolucion", "Una comunidad a través del tiempo",
             f"La serie ANUIES pasa de {_numero(primero.valor)} a {_numero(ultimo.valor)} estudiantes entre {primero.periodo} y {ultimo.periodo}.",
             vistas["evolucion"], serie, [("periodo", "Año"), ("valor", "Matrícula")],
             nota="Cada punto es un año publicado. No se interpolan años sin registros.")),
        _tab("Programas", "programas", _vista("programas", "¿Qué estudia esta comunidad?",
             f"Distribución de la matrícula en los {len(programas)} programas publicados para {programas.periodo.max()}.",
             vistas["programas"], programas, [("categoria", "Programa"), ("valor", "Estudiantes")],
             nota="Esta es la oferta registrada en ese año por ANUIES; no describe la oferta actual completa.")),
        _tab("Composición", "composicion", _vista("composicion", "Las personas detrás del total",
             f"Composición por sexo reportado en {sexo.periodo.max()}, sobre {_numero(sexo.valor.sum())} estudiantes matriculados.",
             vistas["composicion"], sexo, [("categoria", "Sexo reportado"), ("valor", "Estudiantes")],
             nota="El egreso se presenta por separado: no es una tasa de graduación ni una cohorte de seguimiento.")),
    ])
    contexto = []
    for c in d[d.tipo.eq("matricula_contexto")].sort_values("periodo").itertuples():
        contexto.append(html.Aside([
            html.Span("OTRA FUENTE · CONTEXTO", className="e1-overline"),
            html.H3(f"{_numero(c.valor)} alumnos en la Gaceta {c.periodo}"),
            html.P("Este registro documental tiene otro alcance. Se conserva separado de la serie ANUIES y no se usa para calcular su crecimiento."),
        ], className="e1-context"))
    return dict(numero="02", tema="Trayectoria estudiantil", titulo="Cada estudiante cuenta.",
        intro="Una comunidad se entiende mejor cuando miramos sus años, sus programas y a las personas que la forman.",
        sello=f"ANUIES · {primero.periodo}–{ultimo.periodo}", imagen="e1-campus.svg",
        alt="Ilustración conceptual de un campus universitario con aulas y estudiantes.",
        tarjetas=tarjetas, tabs=tabs, contexto=contexto,
        anterior=("gobierno_universitario", "Gobierno universitario"),
        siguiente=(SLUGS[1], "Financiamiento e infraestructura"))


def _finanzas(d):
    vistas = _modulo(SLUGS[1]).vistas(d)
    flujos = d[d.tipo.eq("flujo") & d.periodo.eq("1T 2026")]
    comparativo = d[d.tipo.eq("flujo") & d.periodo.eq("2025 · comparativo del reporte")]
    activos = d[d.tipo.eq("activo")]
    def cifra(concepto):
        return float(flujos.loc[flujos.concepto.eq(concepto), "valor"].iloc[0])
    columnas = [("concepto", "Concepto"), ("periodo", "Periodo del reporte"), ("valor", "Pesos mexicanos")]
    tarjetas = [
        _tarjeta("$" + _numero(cifra("Ingresos de gestión") / 1e6, 2), "Ingresos de gestión", "Millones de pesos · enero–marzo 2026", "e1-kpi-main"),
        _tarjeta("$" + _numero(cifra("Transferencias y subsidios") / 1e6, 2), "Transferencias y subsidios", "Millones de pesos · enero–marzo 2026"),
        _tarjeta("$" + _numero(cifra("Gastos totales") / 1e6, 2), "Gastos totales", "Millones de pesos · enero–marzo 2026"),
    ]
    tabs = dcc.Tabs(id="e1-finanzas-tabs", value="recursos", className="e1-tabs",
        parent_className="e1-tabs-container", mobile_breakpoint=0, children=[
        _tab("Recursos", "recursos", _vista("recursos", "El dinero reportado en el trimestre",
             "Ingresos y gastos de enero a marzo de 2026. Cada barra muestra un concepto del documento.",
             vistas["recursos"], flujos, columnas, True,
             "Los gastos de funcionamiento están incluidos en los gastos totales: no deben sumarse entre sí.")),
        _tab("Comparativo 2025", "comparativo", _vista("comparativo", "La otra columna del reporte",
             "Así se presentan las cifras de 2025 en el documento original. Su periodo no se equipara con enero–marzo de 2026.",
             vistas["comparativo"], comparativo, columnas, True,
             "No calculamos tasas de crecimiento o recorte entre estas columnas: no está acreditada la igualdad de periodos.")),
        _tab("Patrimonio", "patrimonio", _vista("patrimonio", "Lo que queda en el balance",
             "Saldos contables al 31 de marzo de 2026. El verde indica activos; el ámbar, depreciación acumulada.",
             vistas["patrimonio"], activos, columnas, True,
             "La depreciación conserva su signo negativo. Estos saldos no representan inversión ejercida ni presupuesto autorizado.")),
    ])
    return dict(numero="03", tema="Financiamiento e infraestructura", titulo="Los recursos que sostienen la UPY.",
        intro="Una lectura del dinero reportado y del patrimonio registrado, con cada cifra en su propio contexto.",
        sello="Reporte financiero · 1T 2026", imagen="e1-finanzas.svg",
        alt="Ilustración conceptual de un libro contable y edificios universitarios, sin codificación de cifras.",
        tarjetas=tarjetas, tabs=tabs,
        contexto=[html.Aside([html.Span("DOS LECTURAS DIFERENTES", className="e1-overline"),
            html.H3("Un trimestre de actividad. Un corte de patrimonio."),
            html.P("Los flujos describen lo reportado durante un periodo; los activos describen saldos en una fecha. Explora cada vista para distinguirlos.")], className="e1-context")],
        anterior=(SLUGS[0], "Trayectoria estudiantil"), siguiente=("carreras_modalidades", "Carreras y modalidades"))


def pagina(slug, datos, catalogo, control):
    if slug not in SLUGS:
        raise ValueError("Este diseño sólo corresponde a matrícula y finanzas")
    p = _matricula(datos) if slug == SLUGS[0] else _finanzas(datos)
    return marco(p, datos, catalogo, control)


def marco(p, datos, catalogo, control):
    """Marco editorial común. La configuración de las vistas 2 y 3 se conserva."""
    c = control.iloc[0]
    enlaces = [html.Li([
        html.Span(f.papel.capitalize(), className="e1-source-role"),
        html.A(f.institucion + " ↗", href=f.url, target="_blank", rel="noopener noreferrer"),
    ]) for f in catalogo.sort_values("papel").itertuples()]
    tecnico = html.Details([
        html.Summary("Fuentes y validación"),
        html.Ul(enlaces, className="e1-source-list"),
        html.P(f"Fuentes obtenidas (UTC): {str(datos.fecha_obtencion.min())[:10]}. Responsable: Equipo 1 · Memoria UPY."),
        html.P(f"Control: {c.metrica} = {_numero(c.observado, 2 if c.unidad == 'MXN' else 0)} {c.unidad}; referencia {_numero(c.referencia, 2 if c.unidad == 'MXN' else 0)} ± {_numero(c.tolerancia, 2)}."),
        html.P(f"Validación: {str(c.fecha_validacion)[:10]}. Captura: {str(c.version)[:12]}."),
        html.P("Las figuras leen oro publicado. ANUIES se consulta mediante sondeo diario; el año disponible depende de la fuente. Las demás fuentes son documentales."),
    ], className="e1-sources")
    return html.Main([
        html.Nav([html.A("← Volver al recorrido", href="/"), html.Span("MEMORIA UPY", className="e1-nav-brand")], className="e1-topnav", **{"aria-label": "Navegación del capítulo"}),
        html.Header([
            html.Div([html.P("EQUIPO 1 / " + p["numero"] + " DE 08", className="e1-overline"),
                html.P(p["tema"], className="e1-topic"), html.H1(p["titulo"]),
                html.P(p["intro"], className="e1-intro"), html.Span(p["sello"], className="e1-badge")], className="e1-hero-copy"),
            html.Div(html.Img(src="/assets/equipo1/" + p["imagen"], alt=p["alt"]), className="e1-hero-art"),
        ], className="e1-hero"),
        html.Section(p["tarjetas"], className="e1-kpis", **{"aria-label": "Cifras destacadas"}),
        html.Section([html.Div([html.Span("MIRA MÁS DE CERCA", className="e1-overline"),
            html.H2(p.get("explora_titulo", "Una pregunta, distintas miradas.")),
            html.P(p.get("explora_texto", "Elige una vista para explorar los datos."))], className="e1-section-heading"), p["tabs"]], className="e1-explore"),
        *p["contexto"], tecnico,
        html.Nav([html.A([html.Span("← ANTERIOR"), html.Strong(p["anterior"][1])], href="/1/" + p["anterior"][0]),
                  html.A([html.Span("SIGUIENTE →"), html.Strong(p["siguiente"][1])], href="/1/" + p["siguiente"][0])],
                 className="e1-bottomnav", **{"aria-label": "Otras visualizaciones del equipo 1"}),
        html.Footer("Memoria UPY · Hitos y cifras documentados", className="e1-footer"),
    ], className=p.get("clase", "e1-paneles"))
