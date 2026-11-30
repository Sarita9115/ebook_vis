"""Registro único de fuentes y asignación primaria/secundaria del equipo 1."""
API = "https://www.economia.gob.mx/apidatamexico/tesseract/data.jsonrecords?"
FUENTES = {}

def fuente(clave, dataset, url, institucion, papel="secundaria"):
    FUENTES[clave] = dict(dataset=dataset, url=url, institucion=institucion, papel=papel)

fuente("organigrama", "gobierno_universitario", "https://www.yucatan.gob.mx/docs/directorio/upy_590.pdf", "Gobierno de Yucatán", "primaria")
fuente("control", "gobierno_universitario", "https://www.upy.edu.mx/_files/ugd/c6cbd8_01c9facbb29f4b348855ffab11038ca2.pdf", "UPY")
fuente("organizacion", "gobierno_universitario", "https://www.upy.edu.mx/_files/ugd/c6cbd8_a190fe687d2a4b85a308df53cf643ce4.pdf", "UPY")
fuente("directorio", "gobierno_universitario", "https://www.yucatan.gob.mx/gobierno/detalle.php?id_d=78", "Gobierno de Yucatán")
fuente("creacion", "gobierno_universitario", "https://www.yucatan.gob.mx/docs/transparencia/informes_paraestatales/2026/1er_periodo/TVI_48_00.pdf", "UPY / Gobierno de Yucatán")
fuente("matricula", "trayectoria_estudiantil", API + "cube=anuies_enrollment&drilldowns=Year,Institution,Sex,Career&measures=Students&Institution=3460", "Secretaría de Economía / ANUIES", "primaria")
fuente("egreso", "trayectoria_estudiantil", API + "cube=anuies_status&drilldowns=Year,Institution,Status,Sex&measures=Students&Institution=3460", "Secretaría de Economía / ANUIES")
fuente("gaceta", "trayectoria_estudiantil", "https://ciencia.yucatan.gob.mx/wp-content/uploads/2024/01/67_compressed.pdf", "SIIES / SIIDETEY")
fuente("finanzas", "financiamiento_infraestructura", FUENTES["creacion"]["url"], "UPY / Gobierno de Yucatán", "primaria")
fuente("auditoria", "financiamiento_infraestructura", "https://asey.gob.mx/web/InformesPDF/CP2024/INFORME_2024_UPY.pdf", "ASEY")
fuente("oferta", "carreras_modalidades", "https://www.upy.edu.mx/carreras-profesionales", "UPY", "primaria")
fuente("ciees", "carreras_modalidades", "https://www.upy.edu.mx/post/ciees-acredita-la-ingenier%C3%ADa-en-rob%C3%B3tica-computacional-de-la-upy", "UPY")
fuente("apertura", "carreras_modalidades", "https://www.upy.edu.mx/post/la-upy-lanza-programa-educativo-de-ingenier%C3%ADa-en-ciberseguridad", "UPY")
fuente("modalidad", "carreras_modalidades", "https://www.university.upy.edu.mx/ciberseguridad", "UPY")
fuente("intel", "investigacion_aplicada", "https://www.upy.edu.mx/post/2017/08/24/intel-establece-laboratorio-de-iot-en-la-upy", "UPY", "primaria")
fuente("misty", "investigacion_aplicada", "https://www.upy.edu.mx/post/2018/12/11/misty-robotics-instalar%C3%A1-centro-de-investigaci%C3%B3n-y-desarrollo-en-la-upy", "UPY")
fuente("intel2025", "investigacion_aplicada", "https://www.yucatan.gob.mx/saladeprensa/ver_nota.php?id=9727", "Gobierno de Yucatán")
fuente("feria", "vinculacion_empleo", "https://www.university.upy.edu.mx/la-feria-virtual-de-estadias-upy-estudiantes-2026", "UPY", "primaria")
fuente("hikvision", "vinculacion_empleo", "https://www.yucatan.gob.mx/saladeprensa/ver_nota.php?id=9505", "Gobierno de Yucatán")
fuente("elcir2018", "movilidad_internacional", "https://yucatan-initiative.tamu.edu/new-university-yucatan-hosts-engineering-students", "Texas A&M", "primaria")
fuente("elcir2016", "movilidad_internacional", "https://yucatan-initiative.tamu.edu/programa-de-introduccion-a-la-investigacion-para-el-aprendizaje-comunitario-en-ingenieria", "Texas A&M")
fuente("elcir2019", "movilidad_internacional", "https://engineering.tamu.edu/news/2019/09/building-bridges-program-unites-texas-and-mexico-in-research.html", "Texas A&M")
fuente("cardiff", "movilidad_internacional", "https://www.posta.com.mx/mexico/jovenes-yucatecos-participan-en-campamento-de-ciberseguridad-en-gales/vl1602446", "Posta")
fuente("ucu", "participacion_estudiantil", "https://www.yucatan.com.mx/yucatan/2026/08/10/llevan-ciencia-y-robotica-a-ucu.html", "Diario de Yucatán", "primaria")
fuente("robotica", "participacion_estudiantil", "https://ciencia.yucatan.gob.mx/wp-content/uploads/2025/11/Ganadores-robotica-2025.pdf", "Secretaría de Ciencia de Yucatán")

SUBTEMAS = tuple(dict.fromkeys(f["dataset"] for f in FUENTES.values()))

def asignadas(subtema):
    return {k: f for k, f in FUENTES.items() if f["dataset"] == subtema}
