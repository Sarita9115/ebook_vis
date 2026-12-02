# Equipo 1: seis estaciones editoriales restantes

Base: `00fa053c4354e0b25bc1621a12b7fbb2aa9e2af9`, con el PR #32 integrado.
Rama de entrega: `codex/equipo1-seis-vistas-editoriales`.

Se rediseñan únicamente las vistas 1, 4, 5, 6, 7 y 8, usando oro existente:

| Ruta /1/ | Presentación |
| --- | --- |
| gobierno_universitario | Fichas cronológicas de documentos y registros de rectoría |
| carreras_modalidades | Cuatro rutas de TSU a ingeniería, modalidad e hitos desplegables |
| investigacion_aplicada | Fichas de laboratorio, anuncio y colaboración |
| vinculacion_empleo | Convenio y feria documentados, con su alcance |
| movilidad_internacional | Selector por país, origen/destino y grupo de cada evento |
| participacion_estudiantil | Galería de experiencias, premios y estudiantes distinguidos |

Cada página tiene ilustración SVG conceptual, cifras destacadas, registros,
fuentes/validación y una síntesis Plotly desplegable. Las funciones
`figura(datos)` siguen sirviendo para exportar el ebook; `vista(datos)` omite
el título repetido en la web. El recorrido anterior/siguiente es circular
entre la primera y la última estación.

## Datos y precisión

- No se dibujan periodos completos de rectoría a partir de fechas documentales.
- Se conservan la discrepancia mixta/presencial de Ciberseguridad y los enlaces
  secundarios para los hitos de apertura/acreditación.
- El anuncio de Misty no se presenta como centro terminado ni como empleos
  creados. Los 88 nodos no se interpretan como proyectos.
- Los cinco días de la feria no acreditan entrevistas ni contrataciones.
- Las conexiones internacionales son esquemas, no mapas con coordenadas
  supuestas. Los grupos pueden incluir otras universidades o profesores;
  no se suman como estudiantes UPY. Una carta de intención no es un viaje.
- Los dos premios y los 23 estudiantes de RoboKaan son magnitudes distintas.
  Las ausencias se muestran como no publicadas, nunca como cero.
- Las fechas con precisión mes/año no muestran un día inventado. El lector de
  fechas admite los Timestamp de PostgreSQL y epoch milisegundos de la captura
  real de pruebas.

No cambian ingestas, DAG, SQL, fuentes, catálogo, dependencias o configuración.
La app sólo usa la lectura de oro existente. El archivo de captura de pruebas
no se importa como respaldo de la web.

## Aislamiento de matrícula, finanzas y otros equipos

El marco existente se extrae a `marco()` para reutilizarlo. Las configuraciones
y figuras de las vistas 2 y 3 se conservan; su árbol de componentes se comparó
con el PR #32 usando la misma captura y resultó idéntico.

El CSS nuevo está limitado a `.e1-paneles.e1-restantes`, una clase que no tienen
las vistas 2 y 3 ni las páginas de otros equipos. El CSS anterior no cambia.
No se modifica ningún archivo de otros equipos.

## Comprobaciones

```bash
python -m pip install -r requirements-equipo1-test.txt
python -m compileall -q figures/1 app/pages/1 app/historias/equipo1_paneles.py app/historias/equipo1_estaciones.py
python -m pytest tests/equipo1 -q
git diff --check
```

Resultado: 25 passed y 7 skipped. Los siete omitidos son las pruebas de
integración existentes, que requieren servicios aislados. No se ejecutaron
ingestas ni escrituras sobre producción para este cambio de presentación.
Se comprobaron las ocho rutas mediante el callback real de Dash, las seis
estaciones en navegador de escritorio y celular (390 px), sus desplegables,
el selector por país y la exportación PNG de las seis figuras.

## Archivos que requiere el despliegue después del PR

Son 17 archivos runtime:

- `app/pages/1/visualizacion.py`
- `app/historias/equipo1_paneles.py`
- `app/historias/equipo1_estaciones.py`
- `app/assets/equipo1_estaciones.css`
- Los seis SVG `app/assets/equipo1/e1-{gobierno,carreras,investigacion,vinculacion,movilidad,participacion}.svg`
- `figures/1/diseno_editorial.py`
- Los seis `figures/1/<subtema>/figura.py` de la tabla anterior.

El ZIP incluye también pruebas, una captura real de oro para pruebas,
documentación y el ajuste del workflow de CI.

Producción debe integrar el commit en una rama nueva mediante el bundle
entregado y abrir PR hacia main. Después de aprobarlo, sincronizar estos 17
archivos en ingesta y reiniciar sólo la web. No requiere reejecutar el DAG ni
recrear volúmenes. Las tablas de oro actuales son suficientes.

Revisar las seis rutas, abrir los registros y su síntesis visual, comprobar
fuentes/validación y navegar por los países en movilidad. Repetir matrícula y
finanzas y una muestra de otros equipos, incluida la figura 8 del equipo 4.
Para revertir, revertir el commit mediante un PR y volver a desplegar sus
archivos; no hay migraciones ni tablas que restaurar.
