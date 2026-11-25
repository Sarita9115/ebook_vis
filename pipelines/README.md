# Cómo correr los procesos (equipos 1 y 3)

Los DAGs `equipo_1` y `equipo_3` ya no son tareas vacías. Cada paso hace trabajo real:

| Tarea | Qué hace |
| --- | --- |
| `ingesta` | Verifica que los archivos crudos estén en MinIO (`bronze/` y `bronze-restringido/`). Abre el ZIP del DENUE junto al original. En el equipo 1 deja la captura de eventos y descarga cada página HTML citada, con fecha. |
| `plata` | Lee de MinIO, recorta a Campeche, Yucatán y Quintana Roo y carga el esquema `plata` de PostgreSQL (puntos en EPSG:32616). Reemplaza todo en una sola transacción. |
| `oro` | Construye una tabla por visualización en el esquema `oro` (`oro.viz_3_educacion_superior`, etc.). Puntos en EPSG:4326. |
| `validacion` | Compara las cifras con el valor de referencia del catálogo, revisa CRS, primaria única, secundaria, columnas confidenciales y recorte. Si algo falla, el DAG se pone en rojo. |
| `catalogo` | Publica en `oro.catalogo` las filas del equipo con su estado de validación. |

No hay rutas locales en el código. Las conexiones salen de `.env` (o de las variables de Docker).

## Pasos

1. `cp .env.example .env` y `docker compose up -d`. Esto levanta PostgreSQL, MinIO y Airflow, y crea los buckets `bronze`, `bronze-restringido` y `raster`.
2. Sube los archivos crudos a MinIO (es la carga inicial desde la carpeta de Drive). Indica la carpeta donde los descargaste; el script los busca en cualquier subcarpeta:

   ```bash
   pip install -r requirements.txt
   python -m pipelines.comun.cargar_bronce --equipo 3 --origen RUTA/A/TU/CARPETA
   ```

   También puedes subirlos a mano en la consola de MinIO (http://localhost:9001) a `bronze/3/{dataset}/fecha=AAAA-MM-DD/`.
   Equipo 3 espera estos archivos:

   | Archivo | Bucket | Conjunto |
   | --- | --- | --- |
   | `educacion_superior_escolarizada_2024_2025.csv` | `bronze` | `educacion_superior_escolarizada` |
   | `base_anuario_2025-2026_2026-11-11.xlsx` | `bronze` | `anuario_anuies` |
   | `denue_31_csv.zip` | `bronze` | `denue_yucatan` |
   | `catalogo_centro_trabajo_31_csv.csv` | `bronze-restringido` | `sep_centros_trabajo_yucatan` |

   El catálogo de centros de trabajo trae CURP, RFC, nombres, correos y teléfonos de contacto, por eso va al bucket restringido y esas columnas no pasan a plata.
3. En Airflow (http://localhost:8080, usuario `admin`) activa y lanza `equipo_3` y `equipo_1`. El equipo 1 no necesita archivos: su ingesta arma la captura de eventos y baja las páginas.
4. Mira las figuras, ya leyendo la tabla de oro:

   ```bash
   python -m pipelines.comun.ver_figuras
   ```

## Agregar un subtema

Escribe `pipelines/{equipo}/{subtema}.py` con el contrato descrito en `pipelines/comun/proceso.py` y agrega su nombre a `SUBTEMAS` en `pipelines/{equipo}/__init__.py`. El DAG del equipo lo recoge solo.

## Para las páginas y el PDF

`pipelines.comun.bd.leer_oro("3.educacion_superior")` devuelve el DataFrame que recibe `figura(datos)`. Es la misma lectura para la página Dash y para la exportación a imagen.
