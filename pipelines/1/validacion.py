"""Controles de referencia y consistencia. Un fallo impide publicar oro."""
import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd

spec = importlib.util.spec_from_file_location("equipo1_comun", Path(__file__).with_name("comun.py"))
comun = importlib.util.module_from_spec(spec)
spec.loader.exec_module(comun)
fuentes = comun.modulo("fuentes")
oro = comun.modulo("oro")

def evaluar(tablas):
    referencias = json.loads(Path(__file__).with_name("referencias.json").read_text(encoding="utf-8"))["controles"]
    cat = tablas["1.catalogo"]
    if cat.empty or cat.fuente_id.duplicated().any() or set(cat.fuente_id) != set(fuentes.FUENTES):
        raise ValueError("Catálogo de fuentes incompleto o duplicado")
    versiones = set(cat.version)
    if len(versiones) != 1:
        raise ValueError("Captura mezclada en catálogo")
    primarias = cat[cat.papel.eq("primaria")]
    if len(primarias) != 8 or primarias.url.duplicated().any():
        raise ValueError("Debe haber ocho fuentes primarias distintas")
    for _, f in cat.iterrows():
        esperada = fuentes.FUENTES[f.fuente_id]
        if any(f[k] != esperada[k] for k in ["url", "papel", "institucion", "dataset"]):
            raise ValueError("Catálogo inconsistente con el registro de fuentes")
        if not f.objeto.startswith("1/") or len(f.sha256) != 64:
            raise ValueError("Falta objeto o huella de bronce")
        edad = datetime.now(timezone.utc) - datetime.fromisoformat(f.fecha_obtencion)
        if not 0 <= edad.total_seconds() <= 48 * 3600:
            raise ValueError("Captura caducada o futura; repetir ingesta")
    for sub in fuentes.SUBTEMAS:
        d = tablas["1." + sub]
        if d.empty or not set(comun.META).issubset(d) or d[comun.META].isna().any().any():
            raise ValueError(f"{sub}: tabla vacía o metadatos incompletos")
        if not d.viz_id.eq("1." + sub).all() or set(d.version) != versiones:
            raise ValueError(f"{sub}: viz_id o versión incorrectos")
        asignadas = cat[cat.dataset.eq(sub)]
        if len(asignadas[asignadas.papel.eq("primaria")]) != 1 or not asignadas.papel.eq("secundaria").any():
            raise ValueError(f"{sub}: falta primaria o secundaria")
        for _, fila in d.iterrows():
            evidencia = json.loads(fila.evidencia_bronce)
            fuente = cat[cat.fuente_id.eq(fila.fuente_id)]
            if len(fuente) != 1 or fuente.iloc[0].dataset != sub:
                raise ValueError(f"{sub}: procedencia incorrecta")
            for campo in ["objeto", "sha256", "url", "fecha_obtencion"]:
                if evidencia[campo] != fuente.iloc[0][campo]:
                    raise ValueError(f"{sub}: procedencia alterada ({campo})")
    def dato(sub):
        return tablas["1." + sub]
    def valor(sub, filtro, columna):
        d = dato(sub)
        valores = d.loc[filtro(d), columna]
        if len(valores) != 1 or pd.isna(valores.iloc[0]):
            raise ValueError(f"{sub}: referencia ausente o ambigua")
        return float(valores.iloc[0])
    valores = {
        "gobierno_universitario": valor("gobierno_universitario", lambda d: d.fuente_id.eq("creacion"), "anio"),
        "trayectoria_estudiantil": valor("trayectoria_estudiantil", lambda d: d.tipo.eq("matricula_total") & d.periodo.eq("2022"), "valor"),
        "financiamiento_infraestructura": valor("financiamiento_infraestructura", lambda d: d.concepto.eq("Ingresos de gestión") & d.periodo.eq("1T 2026"), "valor"),
        "carreras_modalidades": len(dato("carreras_modalidades")),
        "movilidad_internacional": valor("movilidad_internacional", lambda d: d.evento_id.eq("elcir-2018"), "participantes_total"),
        "participacion_estudiantil": valor("participacion_estudiantil", lambda d: d.evento_id.eq("robokaan-ucu-2026"), "estudiantes"),
        "investigacion_aplicada": valor("investigacion_aplicada", lambda d: d.fuente_id.eq("intel"), "nodos"),
        "vinculacion_empleo": valor("vinculacion_empleo", lambda d: d.fuente_id.eq("feria"), "dias"),
    }
    t = dato("trayectoria_estudiantil")
    ultimo = t.loc[t.tipo.eq("matricula_programa"), "periodo"].unique()
    if len(ultimo) != 1:
        raise ValueError("Trayectoria: mezcla de años en programas")
    total = valor("trayectoria_estudiantil", lambda d: d.tipo.eq("matricula_total") & d.periodo.eq(ultimo[0]), "valor")
    if any(t.loc[t.tipo.eq(tipo), "valor"].sum() != total for tipo in ["matricula_programa", "sexo"]):
        raise ValueError("Trayectoria: desagregados no suman matrícula")
    egresados = valor("trayectoria_estudiantil", lambda d: d.tipo.eq("egresados") & d.periodo.eq("2022"), "valor")
    if egresados != 62 or (t.valor < 0).any():
        raise ValueError("Trayectoria: referencia de egreso o rango incorrecto")
    if not dato("participacion_estudiantil").loc[lambda d: d.fuente_id.eq("robotica"), "estudiantes"].isna().all():
        raise ValueError("Dos premios no equivalen a dos estudiantes")
    finanzas = dato("financiamiento_infraestructura")
    if len(finanzas) != 12 or not finanzas.loc[finanzas.concepto.eq("Depreciación acumulada"), "valor"].lt(0).all():
        raise ValueError("Finanzas: cobertura o signo de depreciación incorrecto")
    filas = []
    for sub, observado in valores.items():
        r = referencias[sub]
        if abs(observado - r["referencia"]) > r["tolerancia"]:
            raise ValueError(f"{sub}: {r['metrica']}={observado}; esperado {r['referencia']} ± {r['tolerancia']}")
        filas.append(dict(viz_id="1." + sub, **r, observado=observado, estado="validado_con_alcance",
                          version=next(iter(versiones)), huella=comun.huella(tablas),
                          fecha_validacion=datetime.now(timezone.utc).isoformat()))
    return pd.DataFrame(filas)

def validar():
    with comun.motor().begin() as con:
        from sqlalchemy import text
        con.execute(text("SELECT pg_advisory_xact_lock(1001)"))
        controles = evaluar(oro.candidatos(con))
        comun.escribir("plata", {"1.validacion": controles}, con)
    return {"controles": len(controles), "estado": "aprobado"}

if __name__ == "__main__":
    print(validar())
