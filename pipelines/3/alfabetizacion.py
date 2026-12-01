"""Extracción del cuadro 6.22 (Anuario INEGI 2017, IEAEY, año 2016)."""
import json
import unicodedata
import fitz
import pandas as pd
from shapely.geometry import shape


def normalizar(nombre):
    return ''.join(c for c in unicodedata.normalize('NFD', nombre.lower())
                   if c.isalnum() and not unicodedata.combining(c))


def catalogo_municipios(ruta):
    """GeoJSON municipal de Josué, claves oficiales y punto representativo WGS84."""
    with open(ruta, encoding='utf-8') as f:
        features = json.load(f)['features']
    filas = []
    for feature in features:
        clave = str(feature['id']).zfill(5)
        geom = shape(feature['geometry'])
        if not geom.is_valid:
            from shapely import make_valid
            geom = make_valid(geom)
        if geom.is_empty or geom.geom_type not in ('Polygon', 'MultiPolygon'):
            raise ValueError(f'Geometría municipal inválida: {clave}')
        punto = geom.representative_point()
        filas.append(dict(clave_municipio=clave, municipio=feature['properties']['municipio'],
                          lat=punto.y, lon=punto.x, geometry=json.dumps(feature['geometry'], ensure_ascii=False)))
    df = pd.DataFrame(filas)
    if len(df) != 106 or set(df.clave_municipio) != {f'31{i:03}' for i in range(1,107)}:
        raise ValueError('El marco municipal no contiene las 106 claves de Yucatán')
    return df


def extraer_cuadro(ruta_pdf):
    """Lee la columna Total de educandos alfabetizados, no la de registrados.
    El PDF duplica algunos glifos: se deduplican por texto y posición.
    Se conserva el PDF original y se comprueba su total estatal publicado.
    """
    filas = []
    with fitz.open(ruta_pdf) as doc:
        for i in (402, 403, 404):
            pagina = doc[i]
            if 'Cuadro 6.22' not in pagina.get_text() or '2016' not in pagina.get_text():
                raise ValueError('El PDF no corresponde al cuadro 6.22 esperado')
            palabras = []
            for w in pagina.get_text('words'):
                if not any(w[4] == v[4] and abs(w[0]-v[0]) < .8 and abs(w[1]-v[1]) < .8 for v in palabras):
                    palabras.append(w)
            ys = []
            for w in sorted(palabras, key=lambda w:w[1]):
                if 350 < w[0] < 390 and 120 < w[1] < 710 and w[4].isdigit() and not any(abs(y-w[1]) < .8 for y in ys):
                    ys.append(w[1])
            for y in ys:
                numeros = [w for w in palabras if 350 < w[0] < 390 and abs(w[1]-y) < .8 and w[4].isdigit()]
                nombre = [w for w in palabras if 57 < w[0] < 155 and abs(w[1]-y) < .8]
                if nombre and numeros:
                    filas.append((' '.join(w[4] for w in sorted(nombre)), int(''.join(w[4] for w in sorted(numeros)))))
    df = pd.DataFrame(filas, columns=['nombre_pdf','adultos_alfabetizados'])
    estado = df[df.nombre_pdf.eq('Estado')]
    df = df[~df.nombre_pdf.eq('Estado')].copy()
    if len(estado) != 1 or int(estado.adultos_alfabetizados.iloc[0]) != 2279 or len(df) != 106 or df.adultos_alfabetizados.sum() != 2279:
        raise ValueError('Cuadro 6.22 incompleto o total estatal inconsistente')
    df['clave_nombre'] = df.nombre_pdf.map(normalizar).replace({'suma':'sumadehidalgo'})
    return df


def construir_oro(ruta_pdf, municipios):
    datos = extraer_cuadro(ruta_pdf)
    geo = municipios.assign(clave_nombre=municipios.municipio.map(normalizar))
    datos = datos.merge(geo, on='clave_nombre', how='left', validate='one_to_one')
    if datos.clave_municipio.isna().any() or len(datos) != 106:
        raise ValueError('No se pudieron enlazar los 106 municipios del cuadro')
    return datos[['clave_municipio','municipio','adultos_alfabetizados','lat','lon','geometry']].assign(anio=2016)
