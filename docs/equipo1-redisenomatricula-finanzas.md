# Equipo 1: rediseño de matrícula y finanzas

Este cambio presenta dos tablas de oro ya publicadas con una lectura editorial
y vistas independientes. Conserva las rutas:

- `/1/trayectoria_estudiantil`
- `/1/financiamiento_infraestructura`

Parte de `main` en `705c6062d7bbec65280a22d0f8d1c14369bf4ac8`, que ya
incluye el ciclo del equipo 1 (PR #29) y la figura 8 del equipo 4 (PR #31).
La entrega está en `codex/equipo1-rediseno-matricula-finanzas`.

## Comportamiento

Matrícula tiene tres vistas: evolución ANUIES, distribución por programas y
composición por sexo. Las tarjetas distinguen matrícula, cambio entre los
extremos de la serie y egreso. Gaceta se conserva como contexto aparte: no se
concatena con ANUIES. El egreso no se interpreta como tasa de graduación.

Finanzas separa recursos de enero-marzo 2026, la columna comparativa 2025 y
patrimonio al 31-mar-2026. Se conservan las doce cifras originales. Las cantidades
exactas en pesos aparecen en el cursor y las tablas desplegables; tarjetas y
ejes usan millones de pesos redondeados. No se equiparan los periodos, no se
suman gastos de funcionamiento con gastos totales y la depreciación mantiene
su signo negativo.

Las pestañas cambian en el navegador sobre la misma captura leída por
`lectura.leer()`. No agregan consultas, callbacks de escritura ni fuentes.
Las tablas de datos y fuentes/controles son desplegables. Las ilustraciones
SVG son conceptuales y no codifican cantidades ni representan edificios reales.

La entrada `figura(datos)` sigue disponible para el ebook y ahora apila las
vistas para conservar su contenido en la exportación estática.

## Alcance de archivos

Los siete archivos necesarios para la app son:

1. `app/pages/1/visualizacion.py`
2. `app/historias/equipo1_paneles.py`
3. `app/assets/equipo1_paneles.css`
4. `app/assets/equipo1/e1-campus.svg`
5. `app/assets/equipo1/e1-finanzas.svg`
6. `figures/1/trayectoria_estudiantil/figura.py`
7. `figures/1/financiamiento_infraestructura/figura.py`

La página dirige sólo esos dos subtemas al diseño nuevo. Las otras seis
conservan el layout anterior. Todos los selectores CSS están dentro de
`.e1-paneles`; no se modifican estilos globales, menú, catálogo ni otros equipos.
No hay cambios en DAG, ingestas, SQL, dependencias o credenciales.

Se incluyen además pruebas, una captura real para pruebas y ajustes al
workflow del equipo 1. `tests/equipo1/fixtures/paneles_publicados.json` documenta
su origen y fecha: es evidencia de pruebas, nunca respaldo de producción.
La aplicación no importa ese archivo.

## Verificación local

Con las dependencias del proyecto:

```bash
python -m pip install -r requirements-equipo1-test.txt
python -m compileall -q figures/1 app/pages/1 app/historias/equipo1_paneles.py
python -m pytest tests/equipo1 -q
git diff --check
```

Resultado de esta entrega: 11 passed y 7 skipped. Los siete omitidos son las
pruebas de integración existentes, que requieren servicios aislados y
`EQUIPO1_INTEGRACION=1`. Para este cambio de presentación no se ejecutaron
ingestas ni pruebas que escriban sobre los servicios compartidos.

La revisión visual usó una captura real de oro y un servidor de vista previa
separado, sin conexión SQL. Se probaron las tres pestañas de cada página, tablas,
fuentes y diseño de escritorio/celular. Las otras seis páginas del equipo 1
produjeron el mismo árbol de componentes que la versión base con esos datos.

## Integración y publicación

Importar el único commit del bundle entregado en una rama creada desde
`origin/main`, ejecutar las comprobaciones y abrir PR hacia `main`. El ZIP
incluye instrucciones exactas y un parche como alternativa: usar un método,
sin aplicar también los otros.

Después de aprobar el PR, sincronizar los siete archivos de la lista en
`ingesta/`, conservando las personalizaciones ajenas de producción, y reiniciar
únicamente la web con su configuración habitual. En
`app/pages/1/visualizacion.py`, conservar la lectura de oro y la rama condicional
de los dos subtemas. El rediseño aprovecha las tablas ya publicadas; no requiere
volver a ejecutar el DAG ni reinstalar dependencias.

Abrir las dos rutas, probar las tres pestañas y sus tablas, expandir fuentes y
validación y revisar escritorio/celular. Probar también las otras seis rutas del
equipo 1 y una muestra de otros equipos, incluida `/v/4/apertura_exterior`.
Actualizar la pestaña del navegador para cargar el CSS nuevo.

Si se necesita revertir, revertir el commit del rediseño en una rama y volver
a desplegar sus archivos. No hay migraciones ni tablas que restaurar.
