# Equipo 1: ciclo de vida de Memoria UPY

El DAG `equipo_1` cubre ocho visualizaciones y 25 asignaciones de fuentes
(24 URL distintas). Ejecuta ingesta, plata, preparación de oro, validación y
publicación del catálogo. Tiene una sola ejecución activa y sondeo diario a
las 12:00 UTC (06:00 de Ciudad de México).

## Datos y alcance

| Visualización | Contenido disponible | Alcance |
| --- | --- | --- |
| Gobierno universitario | Cinco hitos y registros de rectoría | Fechas documentales; no periodos completos de nombramiento |
| Trayectoria estudiantil | Serie de matrícula ANUIES, composición del último año, egreso y contexto de Gaceta | La API actualmente llega a 2022; la Gaceta 2023 no es una continuación homogénea |
| Financiamiento e infraestructura | Ocho cifras de flujos y cuatro saldos de activos | Enero-marzo 2026 y columna comparativa 2025, sin asumir igualdad de periodos |
| Carreras y modalidades | Cuatro programas, doble titulación y dos hitos | Conserva la discrepancia mixta/presencial de Ciberseguridad |
| Investigación aplicada | Laboratorio Intel 2017, anuncio Misty 2018 y colaboración Intel 2025 | No equivale a proyectos terminados ni a un inventario exhaustivo |
| Vinculación y empleo | Convenio Hikvision y feria de estadías 2026 | Las fuentes no permiten calcular tasas de empleo, salarios o contrataciones |
| Movilidad internacional | Cinco eventos | Participantes del grupo reportado, que puede incluir otras universidades y profesores |
| Participación estudiantil | Tres eventos | Dos podios son premios, no dos estudiantes; el equipo RoboKaan reporta 23 estudiantes |

Las cifras y los hitos documentales provienen de las fuentes registradas en
`pipelines/1/fuentes.py`. `referencias.json` conserva la transcripción revisada,
sus comprobaciones de evidencia y un control numérico por subtema. No contiene
datos de prueba ni nombres de estudiantes. Se retiraron las cifras incorporadas
en las funciones gráficas como respaldo de producción.

Hay dos mecanismos de actualización: matrícula y egreso se extraen de la API
oficial de Data México (`Institution=3460`); los hitos son transcripciones
documentales revisadas, contrastadas contra el contenido descargado. Esto es
sondeo programado, no un flujo de eventos en tiempo real. La disponibilidad de
nuevos años depende de ANUIES. Agregar hitos o cambiar un PDF transcrito exige
revisión humana, cambios en las referencias y nueva ingesta; nunca se generan
hechos a partir de suposiciones. Los PDF de creación y organigrama quedan
vinculados a su SHA-256; el segundo no contiene texto extraíble.

## Capas y publicación

1. **Bronce:** descargas originales en
   `bronze/1/<subtema>/fecha=AAAA-MM-DD/<sha256>/<fuente_id>`, junto con la revisión
   documental y un manifiesto inmutable. `1/ultimo.json` sólo cambia si terminan
   todas las descargas. Un error se reporta en el log, sin reutilizar una copia
   vieja como si fuera nueva.
2. **Plata:** verifica SHA-256, origen, integridad del manifiesto, vigencia de
   captura (48 horas), tipos y evidencia; escribe `plata."1.<subtema>"` y
   `plata."1.fuentes"` en una transacción. Fecha de obtención significa fecha
   de descarga, no periodo al que corresponde la cifra.
3. **Oro:** prepara `plata."1.candidato_<subtema>"`; todavía no es visible.
4. **Validación:** contrasta los controles con las referencias, suma de
   desagregados, institución, egreso, procedencia, versiones y asignación de
   primarias/secundarias. Registra una huella del conjunto candidato.
5. **Catálogo:** exige esa aprobación, vuelve a evaluar y publica las ocho
   tablas `oro."1.<subtema>"`, `oro."1.catalogo"` y `oro."1.validacion"` en una
   transacción. Un fallo conserva la última versión publicada. Las escrituras
   están limitadas a los nombres del equipo 1.

Dash y la exportación leen exclusivamente oro, con un bloqueo compartido que
evita mezclar la publicación y sus metadatos. Las lecturas no construyen tablas.
Cada fila conserva procedencia, fecha, institución, responsable y versión.
La ruta `/1/<subtema>` muestra fuentes, fecha y control de referencia; si no
existe una publicación, presenta un estado de disponibilidad sin cifras de
respaldo. El índice enlaza las ocho rutas.

## Ejecutar después de revisar e integrar el PR

Usar la configuración existente de MinIO y PostgreSQL (`DATABASE_URL`,
`MINIO_ENDPOINT`, `MINIO_ROOT_USER`, `MINIO_ROOT_PASSWORD`), o el `.env` de la
raíz. El bucket `bronze` debe existir; `EQUIPO1_BUCKET` permite otro nombre.
No se guardan credenciales en Git.

```bash
python -m pip install -r requirements.txt
python pipelines/1/ingesta.py
python pipelines/1/plata.py
python pipelines/1/oro.py
python pipelines/1/validacion.py
python pipelines/1/catalogo.py
python app/app.py
```

Con Airflow, habilitar y disparar `equipo_1`. Los montajes ya existentes de
`dags/` y `pipelines/` incluyen las referencias. Cada tarea usa un entorno
virtual cacheado, separado de las dependencias internas de Airflow. Los logs
de cada tarea muestran conteos; si falla una fuente o cambia su formato,
el error identifica la fuente o comprobación que debe revisarse. No omitir la
validación para forzar la publicación.

Los scripts de compatibilidad `movilidad_internacional.py` y
`participacion_estudiantil.py` ahora consultan oro publicado. El ciclo completo
se ejecuta con las cinco capas anteriores.

## Pruebas aisladas

Las pruebas de integración se ejecutan contra servicios exclusivos con datos
temporales en RAM y puertos de loopback 15433/19000. Nunca apuntarlas a
producción. Los valores del siguiente ejemplo sólo son credenciales de prueba.

```bash
docker compose -p ebook-equipo1-pr -f tests/equipo1/compose.yml up -d
export DATABASE_URL=postgresql+psycopg2://equipo1_test:equipo1_test_local_only@127.0.0.1:15433/equipo1_test
export MINIO_ENDPOINT=127.0.0.1:19000
export MINIO_ROOT_USER=equipo1_test
export MINIO_ROOT_PASSWORD=equipo1_test_local_only
python -m pip install -r requirements-equipo1-test.txt
python -c 'import runpy; c=runpy.run_path("pipelines/1/comun.py"); m=c["minio"](); m.make_bucket(c["BUCKET"]) if not m.bucket_exists(c["BUCKET"]) else None'
python pipelines/1/ingesta.py
EQUIPO1_INTEGRACION=1 python -m pytest tests/equipo1 -q
docker compose -p ebook-equipo1-pr -f tests/equipo1/compose.yml down
```

Comprueban las ocho páginas y figuras, las doce cifras financieras contra el
documento, idempotencia, rechazo de candidatos alterados, reversión SQL,
conservación de la publicación ante fallas y ausencia de cambios en una tabla
de otro equipo. Sin `EQUIPO1_INTEGRACION=1`, sólo se ejecutan los controles
unitarios; así está configurado el workflow de PR. La integración usa descargas
reales y requiere acceso a los portales públicos.

## Exportación del capítulo

```bash
python -m pip install -r requirements-equipo1-export.txt
plotly_get_chrome -y
python pipelines/1/exportar.py --salida .test-artifacts/ebook --pdf
```

Requiere Quarto con soporte Typst. Produce PNG, un capítulo Quarto y PDF con la
misma función `figura(datos)` que Dash, a partir de una sola versión de oro.
La salida incluye fuentes y controles y queda fuera de Git. Es el capítulo
del equipo 1; la edición del libro completo corresponde a la integración de
producción.

## Verificación de esta entrega

Probado el 28 de noviembre de 2026 en servicios aislados: descarga de las 25
fuentes, once pruebas aprobadas con datos reales, carga del DAG en la imagen
Airflow 2.10.4, arranque de la aplicación completa y HTTP 200 en el índice y las
ocho rutas del equipo 1. Se exportaron las ocho imágenes y el capítulo PDF con
Quarto/Typst. La instalación en `ingesta/` y su validación productiva quedan
para después de la revisión e integración del PR.
