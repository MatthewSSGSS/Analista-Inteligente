# Informe R10 · rendimiento real de la aplicación

Medición con `herramientas/medir_vistas.py --filas 200000 --modo Analista`, AppTest y
`tests.rendimiento_datos.libro(200_000)`. Cada apertura recorre la vista mediante la barra
«Siguiente». El medidor registra la excepción de cada apertura y continúa.

## Antes de optimizar

La tabla se guardó antes de aplicar las cachés nuevas de vistas y los ajustes de inicio.
El cambio inicial de API de `st.iframe` ya estaba aplicado; las mediciones no incluyen un
error de navegación.

| Momento | Antes |
|---|---:|
| Arranque (perfil + tablero + Inicio) | 10,66 s |
| Clic / rerun de Inicio | 1,14 s |
| 🧾 Descripción | 12,36 / 4,37 s |
| 🔔 Mis alertas | 3,28 / 0,72 s |
| 🔎 Seguimiento de un caso | 2,90 / 2,97 s |
| 📊 Cómo va cada uno | 2,32 / 2,01 s |
| 🧭 Tablero del mes | 1,27 / 0,62 s |
| 🚨 Anomalías | 1,95 / 2,00 s |
| 💵 Finanzas | 1,96 / 1,98 s |
| 🔮 Proyección | 1,53 / 1,44 s |
| 🧪 Simulador | 1,44 / 1,32 s |
| 📐 Metas del próximo mes | 1,83 / 0,69 s |
| 🗺️ Georreferenciación | 1,40 / 0,81 s |
| 🔬 Analítica | 1,13 / 1,07 s |
| 🗓️ Comparar periodos | 1,09 / 0,62 s |
| 📅 Mes a mes | 5,17 / 0,57 s |
| ✅ Compromisos | 1,99 / 2,00 s |
| ✂️ Qué usar del archivo | 1,59 / 1,46 s |
| 🧮 Datos | 1,03 / 1,02 s |
| 🔎 Columnas | 1,01 / 1,01 s |
| 🧹 Ordenar y corregir | 2,09 / — |
| ✅ Calidad del dato | 0,48 / 0,53 s |
| 🔍 A fondo | 0,51 / 0,56 s |
| 📆 Avance del mes | 1,00 / 0,79 s |
| 🧲 Clientes | 1,52 / 0,89 s |
| 📨 Mensajes del día | 1,72 / 0,64 s |
| 🧩 Brechas de mezcla | 0,85 / 0,69 s |
| 📈 Canales | 0,83 / 0,87 s |
| 🎯 Qué atacar | 0,73 / 0,78 s |
| Asistente (barra superior) | 1,31 / 0,58 s |
| Exportar (barra superior) | 0,48 / 0,61 s |
| Preparar Excel | 43,45 s |
| Preparar PowerPoint | 10,27 s |
| Preparar PDF de la semana | 2,74 s |
| Preparar fichas 1 a 1 | 3,02 s |

No hubo un archivo de comparación cargado; «Comparar archivos» no se pudo medir en este
recorrido. `libro()` contiene una sola hoja, por lo que las vistas que aparecen solo al unir
archivos o al cargar varias hojas no forman parte de este caso.

## Después de optimizar

Medición final con 200.000 filas, modo Analista. Las vistas se abren con `nav_sig`; el
rerun y las aperturas están separados. La tabla está ordenada por el tiempo de primera
apertura, de mayor a menor.

| Momento | Después 1.ª / 2.ª |
|---|---:|
| Arranque (perfil + tablero + Inicio) | 9,84 s |
| Clic / rerun de Inicio | 0,57 s |
| 🧾 Descripción | 11,34 / 2,67 s |
| 🔔 Mis alertas | 3,28 / 0,56 s |
| 🔎 Seguimiento de un caso | 2,93 / 0,84 s |
| 📊 Cómo va cada uno | 2,22 / 1,54 s |
| 🧩 Ordenar y corregir | 2,12 / 0,48 s |
| 📋 Mes a mes | 4,68 / 0,57 s |
| ✅ Compromisos | 1,88 / 1,93 s |
| 📨 Mensajes del día | 1,76 / 0,64 s |
| 📐 Metas del próximo mes | 1,71 / 0,72 s |
| 🧲 Clientes | 1,58 / 0,87 s |
| 🔮 Proyección | 1,53 / 0,65 s |
| 🧪 Simulador | 1,38 / 0,67 s |
| ✂️ Qué usar del archivo | 1,36 / 1,44 s |
| 🗺️ Georreferenciación | 1,21 / 0,80 s |
| 🔬 Analítica | 1,08 / 1,07 s |
| 🗓️ Comparar periodos | 1,05 / 0,68 s |
| 🟡 Columnas | 1,01 / 0,99 s |
| 📆 Avance del mes | 1,00 / 0,73 s |
| 🧮 Datos | 0,97 / 0,96 s |
| 🧩 Brechas de mezcla | 0,94 / 0,82 s |
| 📈 Canales | 0,80 / 0,90 s |
| 🎯 Qué atacar | 0,73 / 0,90 s |
| 🧭 Tablero del mes | 0,59 / 0,63 s |
| 🔍 A fondo | 0,54 / 0,58 s |
| ✅ Calidad del dato | 0,51 / 0,49 s |
| Asistente (barra superior) | 1,39 / 0,59 s |
| Exportar (barra superior) | 0,68 / 0,58 s |
| Preparar Excel | 39,22 s |
| Preparar PowerPoint | 9,58 s |
| Preparar PDF de la semana | 2,76 s |
| Preparar fichas 1 a 1 | 2,87 s |

Metas que no se alcanzan: el arranque queda en 9,84 s (meta 7 s); la primera apertura de
Descripción y Mes a mes supera 3 s; la segunda apertura supera 1 s en Descripción, Cómo
va cada uno, Compromisos, Qué usar del archivo y Analítica. El Excel supera ampliamente
10 s; su perfil registra 2.207.119 celdas y 18 hojas, con unos 22 s en la escritura XML
de `openpyxl`. PowerPoint queda bajo 10 s en esta corrida. El clic repetido (0,57 s) sí
cumple la meta de 0,8 s. La vista Comparar archivos no se mide porque `libro()` solo trae
una hoja y no se carga un segundo archivo.

## Cambios

- `core/simulador.py` convierte la métrica a `float64` antes de agrupar y comparar; también
  vectoriza la extracción de año. `tests/simulador_test.py` cubre `Int64` y `Float64`.
- `core/resumen_dia.py` agrupa semanas por periodos únicos. `tests/rendimiento_test.py`
  verifica la equivalencia exacta con la referencia por fila y mide el resumen a 60.000 filas.
- `core/semantic_engine.py` reutiliza tasas calculadas para email y coordenadas;
  `core/registro_largo.py` cuenta valores normalizados sin recorrer cada registro;
  `core/numeric.py` quita el uso obsoleto de `pd.api.extensions.take`.
- `ui/cache_datos.py` centraliza cálculos puros cacheados con firma completa. Se conectaron
  Inicio, descripción, alertas, finanzas, proyección, columnas filtrables, comparación,
  seguimiento y simulador. Las claves de fichas incluyen firma de los compromisos en memoria.
- `app.py`, `ui/inicio.py`, `ui/dashboard.py`, `ui/anomalies.py`, `ui/forecast.py`,
  `ui/filtros.py`, `ui/person_profile.py`, `ui/cuadro_comparativo.py`, `ui/simulador.py`,
  `ui/memoria.py` y `ui/report_excel.py`: cachés, imports diferidos y reutilización de
  motores de análisis.
- `ui/exports.py` e `ui/report_excel.py`: imports de Excel/PPT diferidos y uso del análisis
  profundo cacheado para la exportación.
- `ui/layouts/tabs.py` usa `st.iframe` y mantiene fallback para versiones sin esa API.
  `app.py`, `ui/` y `visualization/` migran `use_container_width` a `width="stretch"` o
  `width="content"`; `requirements.txt` fija `streamlit>=1.61`.
- `herramientas/medir_vistas.py` recorre la app, registra errores sin detener el resto y
  ordena las mediciones. `herramientas/INFORME_R10.md` conserva antes y después.

## Pruebas

`tests/rendimiento_test.py`, `tests/simulador_test.py` y todos los `tests/*_test.py`
terminan correctamente. Para `tests/informe_programado_test.py` se dirigió
`TemporaryDirectory` a una carpeta del workspace, porque el aislamiento de Windows denegó
crear `SharePoint Ventas` bajo `%TEMP%`. `tests/territorio_mapa_test.py` se ejecutó con
`PYTHONPATH=.;tests` para resolver su import relativo de `territorio_plan_test`.

La búsqueda de `use_container_width` y `components.v1.html` en `app.py`, `ui/` y
`visualization/` no encontró usos activos fuera del fallback. El arranque de AppTest no
imprime avisos `Please replace ...` de Streamlit. No se hizo commit.

# R11 — segunda pasada (16 dic 2026)

Antes = versión 9.69, después = R11, medidos el mismo día en el mismo equipo con
`herramientas/medir_vistas.py --filas 200000`. Ese día el equipo iba cerca de la mitad de rápido que
en R10: comparar las columnas entre sí, no con las tablas de arriba.

| Pantalla o archivo | Antes (s) | Después (s) |
|---|---:|---:|
| Excel | 92,9 | 16,5 |
| Descripción (primera vez) | 30,8 | 1,4 |
| Descripción (segunda vez) | 5,9 | 1,1 |
| Arranque | 23,6 | 17,8 |
| PowerPoint | 20,9 | 2,7 |
| Mes a mes | 10,6 | 6,9 |
| Seguimiento de un caso | 7,3 | 6,3 |
| Mis alertas | 6,7 | 4,1 |
| Fichas 1 a 1 | 6,5 | 5,2 |
| PDF de la semana | 6,2 | 4,7 |
| Cómo va cada uno | 5,2 | 2,5 |
| Compromisos (segunda vez) | 4,4 | 0,6 |
| Finanzas | 4,5 | 1,4 |
| Anomalías | 4,4 | 1,3 |
| Georreferenciación (primera vez) | 2,7 | 4,0 |
| Clic en Inicio | 1,25 | 0,68 |

Georreferenciación sube porque ahora paga el cálculo geográfico que antes hacía Descripción; las dos
juntas pasan de 33,5 a 5,4 s.

**Metas sin alcanzar** en este equipo: Excel ≤ 12 s, arranque ≤ 7 s, Mes a mes ≤ 3 s y Mis alertas ≤ 3 s.

## Cambios

- `core/etiquetas.recortar`: los textos se limpian una vez por valor distinto, no por fila.
- `ui/report_excel.py`: la hoja «Datos» con 50.000 celdas o más se escribe directo en XML.
- `ui/dashboard.py`: «Detalle» y «Explorar a fondo» se calculan solo al abrirlos.
- `core/geo_engine._asignar_ubicaciones`: ubicaciones por grupo (200 mil filas: 22,9 → 1,5 s).
- `ui/cache_datos.lectura_de_vista`: la firma del panel se reutiliza mientras se dibuja la vista.
- `visualization/charts.scatter`: puntos exactos hasta 2.500 registros, celdas por encima.
- `core/explorador.py`: «(sin cruce)» sale de los siete lentes y sigue en los totales.

## Comprobaciones

- Mismas cifras que la 9.69: tablero, análisis a fondo, jerarquías y grupos en 4 archivos de prueba, y
  geografía en 6 formas de archivo, sin diferencias.
- Los libros de 6 mil y 60 mil filas abren en Excel con la misma tabla, filas, sumas y tablas dinámicas.
- Descripción recorrida en el navegador: todas las pestañas de «Detalle» y «Explorar a fondo» sin errores.
