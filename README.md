# Datorbit

Subes un archivo de Excel o CSV y la app te muestra qué pasó, dónde, por qué y qué conviene revisar. No hay que preparar una plantilla: reconoce sola las fechas, las cifras, las personas y los lugares del archivo.

**[Abrir la app](https://dashboard-seguimiento-inteligente.streamlit.app/)** (toca «Probar con datos de ejemplo»: no pide cuenta. Para usar tus archivos, toca «Comenzar» y luego «Seguir», sin llenar nada por ahora)

![Panel de inicio con indicadores de ventas](imagenes/panel.png)

*Las imágenes usan archivos de ventas inventados.*

## Por qué la hice

Revisar un Excel grande a mano toma horas: filtrar, armar tablas, comparar meses y pasar todo a una presentación. Quería que esa primera revisión saliera en minutos y que se entendiera sin saber de análisis de datos.

## Qué hace

- **Indicadores y alertas:** compara cada mes con la meta, el mes anterior y el mismo mes del año pasado.
- **Explicaciones:** señala quién o qué hizo subir o bajar el resultado.
- **Proyecciones:** estima cómo pueden seguir los próximos periodos.
- **Mapas:** ubica municipios de Colombia y ciudades del mundo sin enviar los nombres a internet.
- **Preguntas:** puedes buscar en los datos con tus palabras. El asistente con IA es opcional y necesita una clave propia.
- **Informes:** descarga en PDF, Excel, PowerPoint o una página HTML interactiva.
- **Guía y datos de ejemplo:** cada pantalla explica cómo se usa. Un recorrido guiado abre ventas inventadas y las recorre paso a paso.

![Hallazgos principales del mes](imagenes/hallazgos.png)

![Mapa de ventas por municipio](imagenes/mapa.png)

## Cómo correrla

```bash
git clone https://github.com/MatthewSSGSS/Analista-Inteligente.git
cd Analista-Inteligente
pip install -r requirements.txt
streamlit run app.py
```

Lee archivos `.xlsx`, `.xlsm`, `.xls`, `.xlsb` y `.csv`.

## Pruebas

La carpeta `tests` tiene 87 archivos de prueba. Cada uno se ejecuta por separado:

```bash
PYTHONPATH=. python tests/smoke_test.py
```

## Con qué está hecha

Python, Streamlit, pandas, Plotly, pydeck, statsmodels y RapidOCR (para leer imágenes pegadas en el Excel).

| Carpeta | Qué hay |
|---|---|
| `core/` | Lectura de archivos, cálculos, proyecciones y mapas |
| `ui/` | Pantallas e informes |
| `tests/` | Pruebas |

## Lo que falta

- Seguimiento de Logística sigue en construcción.
- El ingreso con usuario y contraseña está pausado.

Los cambios de versiones anteriores están en [HISTORIAL.md](HISTORIAL.md).

## In English

Datorbit turns an Excel or CSV file into KPIs, charts, maps, forecasts and reports. It needs no template: it detects dates, figures, people and places on its own. Built with Python and Streamlit. The interface is available in Spanish and English.
