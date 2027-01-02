# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A Streamlit app ("Datorbit", formerly "Analista Inteligente" — the name lives in `core/marca.NOMBRE_APP`; keep it brand-neutral,
no company names or logos) that turns an uploaded Excel/CSV workbook into an
interactive analytics dashboard — KPIs, findings, alerts, comparisons, forecasting, georeferencing,
OCR of embedded images, executive reports — without assuming any fixed schema (sales, HR,
inventory, catalogs, etc. all work through the same engine). Keep code, comments and source UI
copy in Spanish. The panel can show an English interface.

There is deliberately **one single `app.py`** at the repo root. Do not create a second entry point.

The app had two earlier names, «Analista Inteligente» and «ClearSift»: neither may appear on screen
(`core/guardados.py` keeps the old folder name on purpose, so saved reports are not lost).

## Running the app

```powershell
pip install -r requirements.txt
streamlit run app.py
```

`packages.txt` lists apt packages needed on Linux/Streamlit Cloud (`libgl1`, `libglib2.0-0`) for the
OCR dependency (`rapidocr_onnxruntime`) — irrelevant on Windows dev machines.

## Tests

There is no pytest/unittest runner — every file in `tests/` is a standalone script with a `main()`
that calls a local `check(label, condition)` helper (raises `AssertionError` on failure, prints `OK`
on success). Run one directly:

```powershell
python tests/smoke_test.py
python tests/filtros_test.py
```

or with explicit path setup (needed if imports fail):

```bash
PYTHONPATH=. python tests/smoke_test.py
```

To run everything, iterate over `tests/*_test.py` — there is no single aggregate command. Some
tests self-skip when an optional dependency is missing (e.g. `imagen_ocr_test.py` skips without
RapidOCR). `tests/smoke_test.py` is the broadest sanity check (load → profile → dashboard → charts
→ comparison). Each test file's module docstring documents the specific bug/regression it exists
to catch — read it before changing the code it covers, since these tests encode hard-won behavior
(zero-base growth, missing-vs-zero semantics, month-column ordering, etc.).

## Idioma / Language

The app is bilingual (Spanish default, English). The five phases covered the frame and settings,
the core management readings, the remaining dashboard views, the downloads and scheduled email,
and finally English headers, the assistant, Commercial Structure, Territorial and Logistics.
The same uploaded data is read in either display language. English file vocabulary lives in
`core/encabezados.py` and the semantic aliases. Match whole words. Ambiguous fields such as State,
Department and Account need evidence from values and other headers. A goal repeated on every
record is attributed to its owner and month through `core/contexto.metas_de`.

`core/idioma.py` keeps the active language in a ContextVar; app.py sets it on every run (`?lang=en`, the
«ES | EN» switch on the landing/login, or ⚙️ Ajustes; default Spanish). `t("texto en español", **campos)` is
gettext-style: the SPANISH text is the key and must reproduce the previous Spanish output byte for byte (the existing
tests are the guard). Built sentences use ONE whole template with named fields — never glue translated words.
Figures go in already formatted with `_fmt`, `miles`, `pct`, `puntos` (they switch format with the language:
«1.6B», «1,088», «5.7%», «pts»), dates with `mes_corto`, `mes_largo`, `mes_y_anio`, `fecha_larga`; plurals with
`tn()`, lists with `unir_lista()`, dimension nouns inside sentences with `core/gramatica`. File column names and
values are data and are never translated; widget keys, dict keys and internal states («bien», «mal») stay stable,
and engine decisions use data/codes, never words searched in a visible sentence.

Write count templates in the plural («{n} registros están…»): when the count is exactly 1, `t()` makes the words next to
it agree in the display language (`core/singulares.py`; any other count is untouched). A sentence whose second verb
is far from the count goes whole into its `FRASES`. A new noun or verb next to a count must be in its word lists.
`tests/singulares_test.py`.

Each area keeps its English templates in `core/textos/<area>.py` (merged in `core/textos/__init__`) using the
terms of `core/textos/GLOSARIO.md`. `ui/web/` JavaScript receives its labels translated from Python. Anything cached
that produces text must carry the language in its key (`ui.cache_datos.firma` does); `preparar_y_descargar` puts
language and color in its firma and builds the bytes inside both contexts. AppTest calls widget `format_func`s from
the TEST thread, so a test must `fijar_idioma()` there too.

`herramientas/textos_sin_traducir.py` lists Spanish candidates per phase (`--solo-totales`; `--en-vivo` walks the app
in English with AppTest); `# idioma: no` marks an internal key the inventory can't tell from a label.
`tests/idioma_test.py` (engine, formats, cache keys, the frame in both languages) and
`tests/idioma_lecturas_test.py` (same figures in both languages, zero Spanish in the phase-2 readings and views)
and `tests/idioma_vistas_test.py` (phase-3 engines and Analyst and Executive views). Monthly snapshots and
suggested commitments store codes and parameters. Load and cleaning notices use `core.idioma.aviso` so saved
reports can render them in the display language. Previously saved free text and notices remain readable.
The inventory only sees strings missing from the catalog, so `sin_envolver()` (same tool, run by
`idioma_vistas_test.py`) also fails when a catalog string is drawn without `t()`. A translation must keep the leading
and trailing spaces of its key, except the units « M», « mil», « mil M». The assistant chooses tools
from questions in either language and replies in the display language. Changing languages starts a
fresh chat and rebuilds its context. The optional model receives summaries and column names only.
Commercial Structure keeps generated column keys in Spanish and translates their display labels.
Its saved join notices use `aviso`. Territorial keeps strategy codes and place names unchanged.
Its maps resolve locations from local assets. No view forces the display language.

Reports import it as `t as traducir`. Never call it at import time (module constants, default arguments): it would
freeze the language of the first import; store the Spanish text and translate where it is used. Dates in numbers go
through `fecha_corta` (dd/mm/yyyy or mm/dd/yyyy). In the interactive HTML the JavaScript writes `T("texto",{campos})`
and `_textos_js()` embeds only the translations it finds there. Sheet names, Excel Table names and file names are
translated too (Table names stay unique and without spaces), except the headers «Mes»/«Meta» of the goals file, which
the panel reads back. The scheduled report takes `idioma = es|en` from its .ini or `--idioma`.
`tests/idioma_exportar_test.py` (Excel, small downloads, the Exportar screen) and `tests/idioma_informes_test.py`
(HTML, interactive HTML walked with node, PDF, PowerPoint, email: zero Spanish, same figures, nothing overflows).
Phase 5 is covered by `tests/encabezados_ingles_test.py`, `tests/idioma_asistente_test.py` and
`tests/idioma_fase5_test.py`. The fixtures are synthetic. The tests cover equivalent column roles
and figures, English display output, language switching, and the structure of the territorial and
commercial structure workbooks. The phase 5 inventory must report zero.

## Architecture

Three layers, strictly separated (see `DESIGN.md` for the full rationale):

```
core/            Data engine: load, profile, semantic schema detection, filters, KPIs,
                 insights, alerts, comparison, geography, forecasting, tracking, auth.
                 No Streamlit dependency except auth_engine.py/db_engine.py (st.secrets only).
visualization/   Plotly chart engine (charts.py) + chart type selector (chart_selector.py)
                 + the shared pydeck territorial map (mapa_territorial.py).
                 Reused by all of ui/. No business logic.
ui/              Presentation only, layered further (see below).
app.py           Orchestrator/router only: session bootstrap, login gate, sidebar
                 (upload + filters + tools), tab selection based on detected capabilities.
                 No business logic, minimal inline HTML/CSS.
```

Inside `ui/`:
- `ui/styles/theme.py` — the **only** source of injected `<style>`/theme tokens (light/dark). Never
  add a second theme system; a view-local `<style>` block may only *add* classes on top of these
  tokens, never redefine `:root` colors.
- Phones/tablets: `theme.adaptable_css()` (≤1024 px tablet, ≤640 px phone) compacts the brand strip and the
  «Analizando» card and turns the nav bar into ONE horizontally scrollable row; `tabs._centrar_vista_activa` (a tiny
  `st.iframe` script, `components.html` only as fallback) scrolls the open view into the middle of that row. On tablets Streamlit columns wrap
  (`min-width:170px`) instead of shrinking; the nav bar is excluded from that rule. Shadow-DOM screens (`ui/web/*.css`)
  need their own media queries. `.streamlit/config.toml` sets `toolbarMode = "minimal"` (no «Deploy»).
  The column-wrap rule is tablet-only (641–1024 px): on phones Streamlit stacks columns itself, and the rule pushed the
  login card next to its spacer columns. Phone pass (390 px, every view + Territorial, R14): the top bar is two rows (question, then
  Filtros · Asistente · Exportar); wide SVG charts (`graficos_svg._desliza` → `.rd-desliza`) keep a 620 px minimum and
  scroll sideways opened on the latest month; KPI badges go above the label; Plotly month ticks are ≤ 8 with the year
  only where it changes; inputs are 16 px (iOS zoom); `tabs._AYUDA_AL_TOCAR` (installed once in the page from the
  centering iframe) shows any `title`/SVG `<title>` in a bubble on tap on touch screens (`hover:none`), so copy may say
  «pasa el cursor o toca». Territorial's console stacks with the map first (its 860 px container rule needs
  `:nth-child(n)` to beat the fixed-width column rules). On phones maps are capped at min(520px, 64vh) (element container,
  `stFullScreenFrame` and deck, incl. `flex-basis:auto` — Streamlit sizes the container with `flex:0 0 <height>`;
  «Mapa grande» keeps full height), and «🎬 Modo presentación» stacks its card, hides the map header and scrolls to the
  card once (`territorial._ir_a_presentacion`, ≤ 860 px). Walk it again with Playwright at 390 px after layout changes. `docs/` is the installable app (PWA: manifest, icons, service worker) meant
  for GitHub Pages: it frames `<app>/~/+/?embed=true` (the inner app; framing the Cloud wrapper `?embed=true` from
  another page shrinks the app to 150 px, and without `embed` Cloud refuses to be framed).
- `ui/components/` — pure, reusable render helpers (`cards.py`, `charts.py`, `section.py`, `descarga.py` →
  `preparar_y_descargar`, the two-step «Preparar → Descargar» used by Exportar and Territorial). No
  business logic, no reading `core/` directly, no reading business `session_state` keys.
- `ui/web/` + `ui/components/escena.py` — the landing, mode-choice and login header are HTML/CSS/JS screens mounted
  with `st.components.v2` (inline in the page, so they inherit the theme tokens). JavaScript only draws and reports
  clicks via `setTriggerValue("accion", ...)`; Python decides what happens. `escena()` returns `NO_DISPONIBLE` when v2
  is missing or fails, and each view then draws its classic Streamlit version — keep both paths working
  (`tests/pantallas_js_test.py`). Login fields stay Streamlit widgets so the password never passes through JS.
  Inicio (`ui/home._datos_parte` → `ui/web/parte.*`) and Resumen (`ui/executive._datos_resumen` → `ui/web/resumen.*`)
  use the same pattern: a `_datos_*` builder computes plain-text data in Python, the JS only draws it; clicks go
  through hidden native buttons (`escena.botones_ocultos`, with `on_click=ir_a` for navigation).
  Every other view starts with `escena.cabecera(...)` (animated header, with
  the view's old header as `respaldo_html`). Screens that reuse parte.css are listed in `escena._CSS_EXTRA`.
  Cómo va cada uno, Seguimiento de un caso and Comparar personas now draw their `_datos_cuadro` / `_datos_caso` /
  `_datos_duelo` with the reading template (no JS screens). Calidad, Anomalías and
  Finanzas (`ui/anomalies.py`) use the reading template; `render_anomalies` takes the DETECTED anomalies
  (`dashboard["anomalies"]`), not df.
  «🔬 Analítica» (`ui/explorer.py` → `ui/web/analitica.*`): the lens picker (`_elegir_lente`, cards + hidden buttons)
  and each lens's reading (`_en_js`: base, KPIs, chart — barras/lineas/calor/puntos/cajas — and «Qué dice»);
  controls and the downloadable table stay Streamlit widgets, and without v2 each lens draws its Plotly version.
- «Tablero de control» look (9.90): `theme.tecno_css()` is the LAST css layer (after `consola_css`): white text on primary
  buttons, mono labels (`--font-mono`, system fonts), navy dark palette, HUD grids. Cyan `#22d3ee` is only a light
  accent, never a state. Section color used as TEXT must be `var(--vista-txt,var(--vista))` (lightened in dark by
  `--aclara`). `chart_card`'s header and its Plotly chart are joined into one card by CSS. Finding a screen: the search box of
  the top bar (next section), each section lists its views, and Inicio has «Ir directo a» (`ini_atajos`). `top_tema` (🌙/☀️, top bar) toggles the theme together with the Ajustes
  radio. `ui/components/carga.py` covers the first run after loading a file (always emptied in `finally`).
  Charts must be BIG (9.91): `rd-fila` is a 2-column grid (1 on phones), any card holding a time chart (`rd-desliza`) takes
  the full width, `lectura.sin_huecos` stretches a card left alone in its row, Plotly charts are ≥ `ALTO_MINIMO` (440 px).
  Bars are thick and smooth (never segmented «LED» bars: the user rejected them), their rows share columns (subgrid), and
  a 0 draws no bar. «Quién empuja y quién frena» = `graficos_svg.empujan_y_frenan` (one scale for both groups). Being last is not being bad:
  «Va último» takes ITS compliance tone and the comparison lines use identity colors, not the traffic light.
  «Is the last month half-done?» = `lectura_comun.mes_a_medias` (same rule as `como_vamos.corte`: a monthly file dated on
  day 1 is complete). `tests/diseno_tecnologico_test.py`.
- Section colors: `ui/components/colores.py` maps each view to a color; `navegar` sets `--vista` on the page
  (used by theme.py's `pulido_css` and section/chart accents) and `escena()` passes it to screens as `acento`.
  Green/red are never section colors (they mean good/bad). Nav keys are `nav_btn_<slug>`, not positional.
  «Color del panel» (⚙️ Ajustes, `st.session_state["color_panel"]`, `colores.PALETAS`) is purely aesthetic: a chosen
  color makes `color_de` return it for EVERY section and `theme.inject_theme` passes the theme CSS through
  `theme.tenir`, which swaps the brand's indigo family (#4f46e5, #6366f1, #818cf8, #4338ca, #3730a3, #7c3aed,
  soft/dark tokens, rgba 79,70,229, the slider's hue-rotate) for shades of it. The traffic light (green/amber/red)
  is never touched. New brand-colored CSS must use those hexes or `var(--vista)` so it follows the choice.
  `tests/color_panel_test.py`. `tenir` replaces in ONE pass (chained replacements re-darkened «🍇 Morado»).
  Downloads follow the same color: `preparar_y_descargar` builds every file inside
  `colores.informe_en_color(color_elegido())` (a ContextVar, per session thread) and puts the color in the
  firma; reports ask for brand shades with `colores.tono("4F46E5")` (PPT, PDF, Excel, territorial Excel),
  tint their CSS/JS with `tenir_informe` (report_base, interactive) and Plotly/territorial HTML with `tenir_hex`
  (only `#rrggbb`, never data). The case ficha PDF (`person_profile`) wraps its cached call and keys on the
  color. New report brand colors must go through `tono`. `tests/color_informes_test.py`.
  Plotly charts are built with `charts.PRIMARY` (indigo) and tinted at DRAW time by `colores.tenir_figura` (the
  chosen color, else the section's; lighter in dark mode; data and traffic light untouched), so a cached figure never
  keeps an old color; every new `st.plotly_chart` must go through it, and non-Plotly series through `color_grafico`.
  `CATEGORY_PALETTE` has no green/amber/red; a slot too close to the panel color is swapped for a spare (OKLab
  distance). Single-series charts use PRIMARY. Red (`charts.MALO`, `RED`) only means bad. `tests/color_graficos_test.py`.
- Animated panel background («fondo vivo», end of `pulido_css`): two fixed pseudo-elements on `stAppViewContainer`
  (light blobs; a node network from `_red_svg()` + dot grid) that only animate `transform`, switched on by
  `--fondo-vivo:block` (set by `navegar`, `:has(.app-hero)` before a file is loaded, and `theme.fondo_vivo()`
  on the landing and mode choice) — login/Territorial/Logística don't get it. On wide screens the sidebar is
  translucent so the same background shows through (no second animation); it stays opaque on phones.
  The nav bar's travelling border light uses `@property --giro`. Keep it transform-only (no `filter:blur`).
- `ui/layouts/` — reusable page structures (`hero.py`, `tabs.py` → `navegar`/`ir_a`, `columns.py`).
  Top-level navigation is built so a manager never gets lost: `navegar(secciones, utilidades, rail=, fila=, inicio=)`.
  «🏠 Inicio» (`ui/inicio.py` ← `core/inicio.lo_que_tienes_que_saber`) is the cover, outside the sections: up to five
  numbered points (cómo vamos, quién, por qué, cómo cerramos, qué hacer), each with its chart and a button to the view
  that shows it in full, then «¿Qué quieres revisar?», a map of the sections (`ini_abrir_<id>` → `abrir_seccion`).
  Seven sections (six when the file has no geography), each a manager question in the order it's asked — 📍 ¿Cómo vamos? › 👥 ¿Quién va bien? (incl.
  Clientes) › 🗺️ ¿Dónde pasa? (Georreferenciación, its own section) › 🔍 ¿Por qué pasó? › 🎯 ¿Qué hacemos? › 📋 ¿Se está haciendo? (Mensajes, Compromisos, Mes a mes) › 🗂️ Tus
  datos (ids hoy/equipo/donde/porque/hacer/seguir/datos; `semaforo_secciones(d, df=, compromisos=)` gives «seguir» its
  status from the memoria's compromisos) — are buttons in the dark sidebar
  (`nav_inicio`, `nav_sec_<id>`, with their description visible underneath via `p::after`); the active section's views
  are the sticky tabs (`nav_btn_<slug>`); on phones the sections repeat in a scrollable row (`nav_secciones_movil`).
  Above the tabs, the route «🏠 Inicio › section › view · the question it answers» (`nav_ruta`, questions in
  `tabs._PREGUNTAS`); after every view, «← previous · paso i de N · next →» (`nav_pie`) walks the whole panel in order.
  Asistente and Exportar are «utilidades» opened from the top bar (`app_mando`: the search box, a «🎚️ Filtros» popover,
  Asistente, Exportar); their «← Volver» returns to the view you were on (`nav_previa`). `ir_a(vista)` opens a view and
  its section; returning to a section reopens the last view seen in it. Ejecutivo/Analista only trims the views
  inside each section. **Only the active view is executed** (unlike `st.tabs`). Consequence: Streamlit
  drops the state of widgets that weren't drawn, so anything that must survive switching views has to be
  mirrored outside the widget (see `ui/planes.py::_pasos_guardados`). The nivel-de-detalle radio is drawn at the
  END of app.py (under the sections) but decided at the top by `view_mode` (changed only by the radio's `on_change`: a rerun fired before drawing it, e.g. changing the color, resets the radio to «Ejecutivo»), so uploading several files can
  still set it. `barra_de_vistas` remains for compatibility. Brand color is a neutral indigo (#4F46E5): the app is
  for any company; red/green mean bad/good only. `tests/consola_test.py` walks the panel with «Siguiente →» and
  every view of every section. Two `<style>` blocks must go in separate `st.markdown` calls (a `</style><style>`
  on one line ends the HTML block and the second CSS shows up as text).
- «🧭 Tablero del mes» (formerly «Resumen del día»; `core/resumen_dia.py` → `ui/resumen_dia.py`, first view of «¿Cómo vamos?»;
  shared pieces in `ui/components/lectura.py`): dark hero (headline, ring of compliance vs «lo normal hoy»), KPIs, and one dense
  grid of blocks, each with its chart (animated SVG from `ui/components/graficos_svg.py`) and «qué dice»: month
  curve, each day, breakdown with traffic light (whole group), who pushes/brakes vs the previous month at the same
  day, mix donut, weekday pattern, concentration (and who stopped moving), last 13 months, «qué hacer hoy»
  (`dashboard["gerencia"]` opportunities). Figures come from `core/como_vamos.como_vamos`; goals from
  `resumen_dia.metas_disponibles` (shared with «📆 Avance del mes»). Without a date it returns False and the old
  `render_home` is drawn (catalogs keep «🏠 Inicio»). Alerts that compare a half month against a full one are
  dropped there (the screen already compares at the same day).
  «🆚 Año contra año» (`ui/anio_contra_anio.py`, its own tab after the Tablero when the FILE has ≥ 2 years; it used to be the end
  of the Tablero and nobody found it), from `core/anio_vs_anio.comparar_anios` (→ `resumen_dia` `bloques["anio"]` for the Tablero):
  execution and goal compliance of this year vs the previous one, month by month (`graficos_svg.anios_columnas`,
  `cumplimiento_anios`) and accumulated over the SAME complete months of both years (the half month striped, never
  judged nor accumulated; a previous-year month without rows is «sin dato», not 0); each element of the breakdown
  vs ITS goal of each year (`anios_por_elemento`, worst first). The hero chip and the «Año vs meta» KPI use those same
  months. Year, «contra» and «acumulado hasta» are chosen above it (`rd_aa_*`, kept in `rd_aa_preferencias`, which
  Exportar passes to the Excel «Año contra año» sheet and the PPT slides as `anio_vs`); everyone goes through
  `comparar_tabla`. «¿Cómo cerraría 2026?» = `forecast.proyeccion_cierre(anio_objetivo=)` + `como_vamos` for the month in
  progress; with a goal missing for some month it says so (`nota_meta`) instead of a compliance, and it never compares
  a 12-month close with a previous year that lacks months. Per element (HTML) it uses `proyeccion="ritmo"` (same
  month last year × this year's growth): the model took 1.5 s per element and the HTML minutes. The interactive HTML
  can carry several sheets (`hojas=`, «Hojas en el mismo HTML»): `_repartir_filas` gives small sheets all their rows,
  and a sheet over its quota keeps its MOST RECENT rows. `tests/anio_vs_anio_test.py`, `tests/informe_interactivo_test.py`.
- Charts (`ui/components/graficos_svg.py`): `medidor` is the speedometer gauge for compliance — fill in ONE color,
  the state's (green ≥ 100 %, amber 90–99 %, red < 90 % of what's due: «lo normal hoy» or the goal), the traffic
  light only as a thin outer band, a line across the arc at what's due, the needle turning from 0 and the number
  BELOW the pivot (the needle must never cross it). It replaced the ring wherever a compliance is shown (Tablero
  hero, Inicio point 1, Avance, Simulador, Estructura, Cómo va cada uno; `anillo` stays for the quality score).
  `columnas_meses` (month-by-month evolution): a luminous line whose nodes (`rd-nodo bien/alerta/mal`) carry the
  goal compliance (the half month is a hollow node, never judged), the goal as steps, a strip of cells with each month's
  compliance or change, average line, zoomed axis when it applies (the legend says where it starts), optional `anio_pasado` dot
  (filled by `resumen_dia._tendencia` and `lectura_comun.Meses.columnas`), hover with the change vs the previous
  COMPLETE month, and a legend listing only what's drawn. `linea_acumulada`: per-chart unique gradient id, end
  labels, «faltan X» / «+X sobre la meta». `tests/graficos_test.py`.
- Gauge vs chart — each answers ONE question. Gauge = «¿dónde estamos frente a lo que toca?»: one figure against
  ITS yardstick (goal or «lo normal hoy»), never without one; one big gauge per view (conclusion side) plus an optional
  row of `medidor_mini` (`fila_medidores`, only 2–6 peers, each vs its own goal; "" otherwise). Charts = how we got
  here (time: `columnas_meses`, `linea_acumulada`, `proyeccion`), who (many: `barras_h` with the line), what it's made
  of (`dona`, `pareto`), when (`barras_semana`, `barras_diarias`) — never a gauge for those. A gauge sits next to the
  chart that explains it. Where: Tablero «Cada X contra su meta» (`resumen_dia._con_medidores` finds a 2–6 level with
  goals when the main breakdown has more, e.g. supervisors while bars show asesores); Inicio point 4 = projected close
  vs goal + the month curve (`core/inicio._grafico_cierre`); Proyección's conclusion; Seguimiento de un caso (its goal
  via `contexto.metas_de`/`real_y_meta`, and with a goal its STATE is judged against it, not vs the previous month
  or the average). `tests/medidores_test.py` (with the real demo data, not a hand-made dict).
- Reading template (`ui/components/plantilla.py`): analysis views tell their story in a fixed order — conclusion
  (one sentence + state + context), key figures, charts with «qué dice», «Qué hacer», and the detail (tables, settings,
  downloads) folded at the end (`P.detalle`). The plain-text reading comes from core: `resumen_dia.lectura_del_avance`
  (📆 Avance del mes), `historial.lectura_mes_a_mes` (📅 Mes a mes), `profundo.lectura_a_fondo` (🔍 A fondo),
  `mis_alertas.lectura_alertas` (🔔 Mis alertas), `descripcion.lectura_descriptiva` (🧾 Descripción: the whole period; the old detail tabs folded, the interactive explorer below), `anomalies.lectura_anomalias` (🚨 Anomalías: who they belong to vs their share of records, a one-day load when ≥30 % fall on one date) and `finanzas.lectura_financiera` (💵 Finanzas: income, cost, margin, ticket by semantic role; margin vs the WHOLE group; without costs it says so). Also `forecast.lectura_proyeccion` (🔮 Proyección: history = COMPLETE months; the month in progress closes with `como_vamos`, the same figure as Inicio/Avance; without enough history it says so; SVG `graficos_svg.proyeccion`) and `comercial.lectura_canales` (📈 Canales: `matriz_comercial` compares the last two COMPLETE months and uses the panel's main metric). Qué atacar (`ui/planes._lectura_atacar`: conclusion, plan figures, opportunities by value, where the change started, volume vs ticket; the board, assignment and detailed plan below) and Georreferenciación (`territorio.lectura_mapa`: conclusion with the traffic light of ALL zones; settings in «⚙️ Ajustar el mapa»; the plays, heaviest zones and where to grow under the map). Analítica keeps its lens engine but opens with a conclusion = the chosen lens's first finding (`ui/explorer._conclusion`, filled from `_en_js`) and its controls in «⚙️ Ajustar»; Calidad del dato is fully on the template (`ui/quality.render_quality`); Datos, Columnas, Ordenar y corregir, Archivos unidos and Varias hojas open with a conclusion and figures, their editing tools below. Estructura opens with a conclusion (total vs goal and «lo normal hoy», how many of the first level are behind); Asistente and Exportar open with a conclusion. Seguimiento compares COMPLETE months (opens on who fell most month-over-month, never on «(sin cruce)», and the half month is striped and doesn't count as «peor mes»). Shared pieces: `core/lectura_comun.py`. New or redesigned views should use it. `tests/plantilla_vistas_test.py`.
- Traffic light (the colors must speak): green = bien, amber = en riesgo, red = mal, with ONE rule for every figure
  measured against what it should be (goal or «lo normal hoy»): ≥ 100 % green, ≥ 90 % amber (`CV.UMBRAL_CERCA`),
  below red (`core/resumen_dia._tono_meta`, `core/inicio.tono_cumplimiento`). A team is green when all are on track,
  red when more than a third are behind (`core/inicio.tono_equipo`). KPI cards and conclusions tint and label
  themselves by tone («● Bien / En riesgo / Mal», `ui/components/lectura.py`, `plantilla.py`); Inicio's points and
  section cards carry their tone in the container key (`ini_p_<i>_<tono>`, `ini_s_<id>_<tono>`) and each section
  shows its status line (`core/inicio.semaforo_secciones`). `tests/consola_test.py`.
- Number formatting: use `core/diagnostics._fmt` (short Spanish figures, «1.6 mil M») in new code; several
  views still carry older local `_fmt` copies (there is no `ui/format.py`).
- Column names inside sentences go through `core/gramatica` (`etiqueta_columna`, `singular` → «por unidad»,
  `plural(col, articulo=True)` → «los clientes», `cantidad_de(n, col)` → «entre 3 regiones»); never paste a raw
  `col.lower()` after «los»/«por». Unknown nouns fall back to «registros de «x»», never a broken agreement.
- `ui/*.py` (the rest) — one file per screen/tab, combining `core/` + `visualization/` +
  `components/` + `layouts/`. `ui/dashboard.py` is the largest and most delicate (temporal chart
  comparison, executive panels, geo panel) and still mixes several concerns internally per
  `DESIGN.md` §5 Fase E — a documented, not-yet-executed follow-up.

Contract: `ui/*` views must not import private helpers from other `ui/*` views (import from
`core/`, `visualization/`, `ui/components/`, `ui/layouts/`, `ui/format.py` instead). `core/`
functions never receive Streamlit objects.

### Data flow (core/)

`core/loader.load_workbook` reads every sheet of the uploaded file (openpyxl/xlrd/pyxlsb depending
on extension) and calls `core/profile.profile_sheet` per sheet, which cleans the data
(`core/cleaner.py`) and calls `core/schema.detect_schema` to classify every column — dates,
metrics, categorical, text, geography, ids — including semantic typing
(`core/semantic_engine.interpret_dataframe`, e.g. `revenue` vs `quantity` vs `percentage`) and
identifier detection (`ID_RE`/`DOC_ID_RE` in `core/schema.py`, which keeps cédulas/NIT/SKU out of
numeric aggregation even when they repeat). Column names are read through `core/abreviaturas.nombre_legible`
(VLR_NETO → valor, Mpio → municipio, Obj → objetivo; «Valor»/«Valor neto» alone is revenue — `semantic_engine.ALIASES` —
so it is the main metric and finds its goal instead of «Unidades») and, when the name says nothing (Col1…), `core/por_valores`
recognizes dates in serial/AAAAMM, persons, cédulas and places by their values (`schema["por_valores"]` keeps why);
meta/percentage are never guessed by value. The user can correct any column's role in «🔎 Columnas»
(`core/columnas.aplicar_papeles` → `ui/columnas.py`, stored on the loaded sheet; `schema["meta_declarada"]` wins in
`columna_meta`). `tests/nombres_columnas_test.py`, `tests/columnas_test.py`. «🧹 Ordenar y corregir» (`core/organizar.py` → `ui/organizar.py`;
sidebar button + «➕ Más») proposes fixes with a reason each — misspelled values, misspelled/blank headers, dates the load
rejected, duplicate rows, order — and on approval re-reads the corrected table with `profile_sheet` (keeping «🔎 Columnas»
roles); it shares `item["antes_de_corregir"]` with Columnas. `tests/organizar_test.py`. The engines that write conclusions
(`build_dashboard`, `diagnostics.diagnosticar`, `gerencia.analisis_gerencial`, `planes.generar`,
`cuadro_comparativo`, `profundo`, the Excel analysis sheets) read through `organizar.lectura_corregida`: clear
misspellings («Santa Martha») count under their correct name, so a plan never says «the best is Santa Martha». The
data itself is untouched (Datos, Columnas, Calidad, Ordenar and the Excel «Datos» sheet show the file as is).
`tests/lectura_corregida_test.py`. `core/gerencia.analisis_gerencial` adds the sales-manager reading on top of the diagnostics: root cause of the
change across every groupable column (two levels, e.g. region → channel), volume-vs-ticket lever, and
opportunities valued in money. It is computed once inside `build_dashboard` (`dashboard["gerencia"]`) and
reused by the plans, alerts, Resumen, «🎯 Qué atacar» and the HTML reports; `tests/gerencia_test.py`.
`core/profundo.analisis_profundo` («🔍 A fondo», `ui/a_fondo.py`, in the main nav) runs over EVERY useful dimension
and metric (diagnostics looks at one dimension and month-vs-previous only): month vs previous, same month last year,
YTD vs last year, last 3 months; who stopped reporting (even for several months), who falls/rises over the group for
3 months (seasonality-free vs last year), sustained below-goal, «team meets the goal only thanks to one person»,
excess of bad metrics (quejas, devoluciones) with a Poisson z-test, volume/mix/price decomposition (exact sum) per
segment, new/recovered, concentration, and data-quality first (still reported first; clear misspellings are READ with their correct name, doubtful ones excluded).
Anti-noise rules matter as much as detection: stopped-reporting needs regular reporting or a Bonferroni-adjusted
Poisson silence; sustained moves must be ≥2σ from the segment's own history (with a 3-month buffer); hierarchy dedupe
(`_sin_repetir`) hides a child under its flagged parent unless it stands out (or is the only child → «Cesar
(Valledupar)»); 1:1 dimensions (Región↔Jefe) are analysed once. `tests/profundo_test.py` (stories found, random data
silent, figures = hand calculation). The exported Excel (`ui/report_excel.build_excel_report`) reuses ONE
`analisis_profundo` for its analyst sheets (A fondo, Indicadores, Por dimensión, Movimientos, Fichas, Volumen,
precio y mezcla, Proyección, Calidad del dato, Diccionario), each table an Excel Table with filters
(`_como_tabla`: unique names and text headers or Excel deletes them); `tests/excel_a_fondo_test.py`.
«Por grupos» (`core/grupos.py`): finds the file's hierarchies by VALUES (each asesor in one region; aliases like Región ↔ Supervisor shown side by side, «Norte · Ana Toro»), the most useful chain first (zones/people before products), falling back to two dimensions when there is none; `por_grupos` gives each group with its subtotal and members (month, previous, last year, YTD, goal, share of its group/total, rank among siblings, reading vs ITS group). Goals: `por_grupos(..., metas=)` takes the goals of a separate file (`resumen_dia.metas_disponibles`, cut by the same filters) or a goal column (once per element and month); each row sums ITS elements' goals, a level the goal isn't set by (product, when goals are per asesor) gets none instead of a guessed split, YTD vs goal counts only months with a goal, and the month in progress is measured against «lo normal hoy» (same `como_vamos` ritmo as «📆 Avance del mes»); `build_excel_report(..., workbook=, filtros=)` passes them (Exportar and the scheduled report do). The Excel uses it for the «Por grupos» sheet (second, Excel outline levels 1·2·3, no frozen panes), the cover («Por Región» + «El mes en curso» from `core/inicio`) and to sort «Datos». The cover's «Cambio del último mes completo» uses complete months (`dashboard["gerencia"]`), never a half month against a full one; `core/planes` drops «caída» findings that compare an incomplete period. `tests/grupos_test.py`. «📅 Mes a mes» (`ui/mes_a_mes.py` → `core/historial.py`) compares this month's analysis with the previous one:
new / resolved («vigilar» when it left the list but is still far from goal) / still open with its streak of
consecutive months, and «¿Sirvió lo que se hizo?». Previous months come from the data itself (re-running
`analisis_profundo` with the data cut at each month) and from the saved «memoria» (snapshots + alert rules):
in the team DB if `DATABASE_URL` is set (`core/db_engine.cargar_memoria/guardar_memoria`), else a downloadable
`memoria_analista.json`; a saved month wins over the same month re-computed. «🔔 Mis alertas» (`ui/mis_alertas.py`
→ `core/mis_alertas.py`) evaluates user rules («supervisor below 90 % of goal») on the same analysis; Inicio shows a
banner when one fires (`ui/memoria.aviso_alertas`). `ui/memoria.py` holds the shared cached `analisis()` used by
A fondo, Mes a mes and Mis alertas. Exportar also builds a committee PowerPoint (`ui/report_pptx.py`, native editable charts): every slide's title is its CONCLUSION, built from the same readings as the app — resumen ejecutivo (`core/inicio`), el mes en curso (`resumen_del_dia`), cifras clave, tendencia, por grupos (`core/grupos` with the separate-file goals via `build_pptx_report(..., workbook=, filtros=)`), cómo va cada uno, canales (`lectura_canales`), quién se movió, por qué cambió, hallazgos, finanzas, mes a mes, alertas, proyección (`lectura_proyeccion`) and qué hacer; `PPT_DEPURAR=1` prints a slide that failed instead of silently skipping it;
projection for Excel and PPT is `core/forecast.proyeccion_cierre`.
Both exports are designed like the interactive HTML (R13): the Excel opens on «Inicio», a board (band with the month's
conclusion, 6 cards with traffic light, month-vs-goal and «best vs its goal» charts, «Lo que hay que saber», an index
with a hyperlink and the question each sheet answers — `ui/report_estilo_excel.inicio`/`PREGUNTAS`), one visual system
for every sheet (`preparar_hojas`: 3 tab families, landscape print fitted to width, footer), solid data bars (x14,
`barras_solidas`) only on a share column, never over a figure to read; chart axes with 4–6 lines (`_escala`); the half
month labelled «feb 2026*» with its note and never judged; plan rows with «quién» = a PERSON of the file or
«Responsable de Región 4» (`personas_del_archivo`/`responsable`, never an invented name); data-quality items go to
«Calidad del dato», not the plan (`separar_plan`). The deck (see «Presentation styles» below; `ui/report_estilo_pptx`: `ajustar`/`cabe` shrink or cut
text so nothing overflows, `narrar` writes the speaker notes, `terminar` the charts' alt text): every title is the
slide's conclusion, cover with 4 key cards, figures in Spanish format (`espanol`: «5,7 %», «3,4 mil»), bars from zero,
ranking by compliance vs ITS goal with the 100 % mark (volume only as «Pesa X %»), groups with the member furthest
behind, movers as a diverging bar chart, at most 3 forecast months, «Anexo · Calidad del dato» and a closing
«Decisiones para el comité». `tests/excel_diseno_test.py`, `tests/pptx_diseno_test.py`. `herramientas/informe_programado.py` (see
`herramientas/LEEME.md`) builds the report from a file, a synced SharePoint/OneDrive folder or SQL and emails it
(Windows Task Scheduler/cron) — a CLI, not a second app entry point. `tests/historial_alertas_test.py`,
`tests/informe_programado_test.py`.

The resulting `{df, schema}` (called `item["processed"]`
/ `item["profile"]`) feeds `core/dashboard_engine.build_dashboard`, which is the expensive
aggregate step (KPIs, insights, alerts, anomalies, performance, growth) and is wrapped in
`st.cache_data` in `app.py` because Streamlit reruns the whole script on every interaction.

The mode-choice screen (`ui/mode_choice.py`) offers three routes: **Análisis Completo** (the main
panel above; `analysis_mode == "completo"`, the default path with no `if` of its own),
**Territorial** (`ui/territorial.py`, geography-first view: 3D pydeck map — columns per municipio,
extruded departments, hexagons, heatmap, points — colored by volume/variation/goal/penetration, laid out as a three-column console — layer panel ·
HUD + map · reading rail with selected zone, Top 10 and alerts — with zone detail on click (fly-to + highlight),
a green/amber/red traffic light by default and «why it rose/fell» per zone (`core/territorio.motivos`; a
half-loaded last month is compared against the previous month cut at the same day, `corte_dia`), downloadable
Excel/HTML reports (`ui/report_territorial.py`, both built from `core/territorio.informe`, the same dict the
on-screen traffic-light board uses), a «🎯 Plan de acción» turning the diagnosis into decisions
(`core/territorio_plan.plan`: per-zone strategy Rescatar/Recuperar/Desarrollar/Replicar/Sostener valued per month,
«las jugadas del mes» ranked by expected value, a playbook per sales agent when the file has an asesor/vendedor/agente
column, lost clients to visit, and «Dónde abrir» with the nearest base zone; also in the Excel/HTML reports),
numbered plan pins, expansion arcs, a rich hover tooltip on every pickable layer (Streamlit escapes tooltip field
values, so all HTML/styling lives in the `_tooltip` template and fields carry plain text/colors) and a «🎬 Modo
presentación» that flies through the plan's plays, The map itself lives in `visualization/mapa_territorial.py` and is shared with the
main panel's «🗺️ Georreferenciación» tab (`ui/georeferencing.py`, a compact version over the panel's filtered data with a
button to the full console; the old plotly map remains only as a fallback for places outside Colombia), timeline playback and «Dónde crecer»; the engine is
`core/territorio.py` over the bundled Colombia data in `assets/geo/`: DIVIPOLA's 1,122 municipios
with coordinates and DANE 2026 population, plus the 33 department polygons) and **Seguimiento de Logística**
(`ui/logistica.py`, `analysis_mode == "logistica"`; still a scaffold — upload + data preview — whose
analysis is being defined incrementally). Territorial and Logística run as standalone full-screen
pages, stopping the main script with `st.stop()`, each with its own file uploader and
`session_state` keys (`territorial_*`, `logistica_*`) so they don't collide with the main workbook
state. A former third route, **Práctico**
(quick summary + Q&A), was removed as redundant with the main panel's search and
Asistente IA; `app.py` maps any stale `analysis_mode` value to `"completo"`.

### Several files at once (any company, any shape)

The main sidebar uploader accepts several files. With 2+ files, `ui/archivos.unir_archivos` loads each one
(a file that fails is skipped and reported), `core/consolidar.consolidar` classifies every sheet (hechos /
metas / maestro / aparte / ignorar — by shape and name; a small sheet that sums like the base is its pivot and is
ignored), stacks pieces of the same table (headers unified by `canon`, period taken from the file name when there
is no date: «corte 18-11-2026», «NOV-26», «202611»; a repeated month is taken once only when it is the same data
or two cuts — different data of the same month, e.g. Norte/Sur, is summed; devoluciones/anulaciones/bajas are never
pieces of sales), joins masters by VALUES and in chain (`estructura.clave`: 1001 = «0001001»), and joins goals at
their own grain, guessing which figure each goal measures (name, then scale). `libro_consolidado` returns a
load_workbook-shaped book («Consolidado», «Metas vs real», «Maestro · …») with `wb["consolidado"]` = the result;
the user can change roles / what a goal measures in «🧩 Archivos unidos» (`ajustes`). Uniting switches to the
Analista level. «📆 Avance del mes» (formerly «📍 Cómo vamos»; `core/como_vamos.py` → `ui/como_vamos.py`, Analista view of the «Cómo vamos» section; the
executive nav is unchanged) is the daily report: month to date vs goal and vs the expected share at the cut
(median of previous months' share at the same day, or calendar/business days), projection, per-day gap, vs previous
month / last year at the same day, per dimension with traffic light, and «Cómo van las metas» (month, last closed,
YTD vs goal to date, months met, streak). Goals come from `metas_para` (multi-file) or `metas_de_tabla` (a goal
column, even repeated on every row). The scheduled report can unite a whole folder (`todos_los_archivos`).
`tests/varios_archivos_test.py`, `tests/como_vamos_test.py` (data in `tests/varios_archivos_datos.py`).

### Estructura comercial (several files crossed inside Análisis Completo)

«🧰 Herramientas avanzadas › 🏢 Estructura comercial» takes several uploads (structure, PDVs, goals, daily
sales…) and `core/estructura.cruzar` crosses them over the hierarchy Región › Jefe › Supervisor › Agente › PDV
(«Código M.» = the PDV code/cédula): it classifies each column by header and by values, recognizes the same
person/PDV across files (numeric vs text codes, leading zeros, accents), builds a **network** (an agent may report
to several supervisors/jefes → row value «A / B», counted fully for each and flagged as shared) and returns one
unified table that `libro_unificado` turns into the active workbook (`wb["estructura"] = True`), so the whole panel
and the sidebar filters work on it. The extra view «🏢 Estructura» (`ui/estructura.py`) navigates it level by level
(chain of command upward, goal vs real vs «should be at today», children with traffic light). Who reports to whom
always comes from the network (`res["red"]`), never from crossing the columns of a row. Goals: one row per node of
the base level in the table; higher-level goals live in `res["declaradas"]` (a jefe without its own goal = sum of its
supervisors'). «Metas sugeridas» (`E.metas_sugeridas`, Fase 3) splits a level's goal by potential — 60 % what it
sold (last 3 complete months), 25 % its PDVs, 15 % the DANE population of its cities — dropping a factor that
doesn't distinguish and renormalizing; ±15 % vs the current goal reads «meta alta/baja». The Excel report
(`ui/report_estructura.build_estructura_excel`, Fase 4): Resumen, one sheet per level worst-first with traffic
light, Metas sugeridas and «Lo que no cruzó». `tests/estructura_test.py`.

### Manager-facing presentation

Inicio is a manager briefing (`ui/home.render_home(..., df=, schema=)`): month headline put in perspective against
the year, key figures from `core/executive.indicadores_gerente` (month vs previous, same month last year, YTD vs last
year, goal compliance, margin, ticket — shared with the Resumen cards), the top opportunities from
`dashboard["gerencia"]` with their monthly value, and high alerts; file details are folded at the bottom. Charts go
through `visualization/charts.en_espanol` when drawn (Spanish axis ticks «1.5 mil M», «ene 2025»; plotly's «1G»/«Jan»
can't be localized otherwise), and short numbers use «mil M» for 10^9 (never «B», which reads as *billones*).
Don't set `height:auto` on `.stPlotlyChart` (the chart grows unbounded and gets clipped). See FEATURES.md 2.29–2.36
and `tests/presentacion_test.py`.

### «Informe HTML interactivo» (the panel a manager opens without the app)

`ui/interactive_report.build_interactive_html_report` (Exportar) is ONE offline `.html` with the data inside (no
Plotly, no external script; hand-drawn SVG, ~90 KB plus data) laid out as an executive board: indigo band, sticky
controls (métrica, «Ver por», elemento with «Todos», año foco, «corte acumulado hasta» = last COMPLETE month by
default), 6 KPIs, one card per metric (bar with the goal mark), ranking per metric (ordered by compliance vs ITS goal,
else by its own growth — each metric's `ranking` in the config; volume only as «pesa X %»; top 10 + «Ver los N»), «Cuánto pesa cada
uno» (all when ≤ 8, else 6 + «Otros»), evolución (meta vs real, año vs año, variación, acumulado; the month in progress
striped, never judged), participación mensual, heatmaps element × month and metric × month, conclusions, tables, fixed
full-file diagnosis («No cambia con los filtros»). Without a goal the traffic light measures against its own history:
≥ 0 bien, down to −10 % en riesgo, worse mal (`semCrec`). Numbers in the same format as `_fmt` («6.4K», «243.8M»).
`tests/informe_interactivo_test.py` runs the JS with node and a minimal DOM (no `querySelectorAll`/`getComputedStyle`).

### Filters

One filter engine only: `core/filter_engine.apply_filters`/`cascading_options`. It is shared by the
sidebar, the tracking/seguimiento cross-file matching, and export summaries — do not add a
parallel filtering path. `apply_filters` returns a single DataFrame (not a tuple); unpacking it as
`df, meta = apply_filters(...)` is a regression `tests/filtros_test.py` guards against.

The sidebar date selector always leaves a `__date__` rule, even over the whole file. Trim by period only through
`filter_engine.recortar_periodo`: rows without a date stay until someone chooses a shorter period (Structure's points
without sales carry a goal but no date). `tests/periodo_sin_fecha_test.py`.

### Domain rule: comparisons reference the full group

When comparing a subset of elements (e.g. 3 of 30 people, top-N of a ranking), any reference value
— average, participation %, rank/position, group compliance — must be computed over the **full
visible group** (all values of that dimension under the current sidebar filters), never over just
the selected subset. The selection only decides what's *displayed*; state the group size on screen
(e.g. "promedio de los 30", "5.º de 30"). This applies to `ui/cuadro_comparativo.py`,
`ui/person_compare.py`, ranking/top-N views, and any new comparison feature.

### «✂️ Qué usar del archivo» (columns that don't count, records that don't add up)

`core/depurar.py` → `ui/depurar.py` (first view of «🗂️ Tus datos»). Two decisions about the data that are NOT
filters: columns the analysis must not use (dropped with the same «No usar» of `core/columnas.aplicar_papeles`) and
records that must not add up (rules «column ∈ values»: anuladas, devoluciones, pruebas, total rows). Nothing is
deleted: the decision lives in `item["depuracion"]` ({columnas, filas}) and app.py applies it in ONE place
(`_depurar.aplicar`, both in the sidebar — so filters don't offer what isn't used — and before the main
`df`/`schema`), so the whole panel, filters and reports (`full_df=_df_en_uso`) respect it, «Limpiar filtros»
doesn't undo it and it's reversible in the view. A «✂️» chip in the context line says what is out. Suggestions
with their reason: almost empty, constant, «Archivo de origen», a code that repeats a name (code→name unique,
name→code ≥80 %), a column that is the sum of 2–3 others; records whose values read as anulación/devolución/
prueba (`FUERA_RE`) or total rows (`TOTAL_RE`). Removing the main metric, the only date or the goal warns its
effect first. `tests/depurar_test.py`.

### A projected last month is not a close

`core/mes_sin_cerrar.py` → `ui/mes_sin_cerrar.py`. A MONTHLY file dates every month on day 1, so the date can't tell whether the
last one closed. A real history had whole numbers in every month and decimals in December (a projection): the app added it up and
didn't match another report of the same base. `revisar(libro)` (app.py, scheduled report) looks once per sheet for that signal and
stores the month in `item["depuracion"]["mes"]`, applied like the rest of «✂️ Qué usar» (`depurar.aplicar`; reports that walk several
sheets use `depurar.libro_en_uso`). What it contained travels in `schema["mes_fuera"]`: every report says it (`nota`) and says up to
where it adds up (`que_incluye`), and its GOAL still measures the year's close (`con_meta_del_mes`). The person can count it again
(`mes_decidir` on Inicio, Tablero, Año contra año, Exportar) or mark a whole-number projection in «✂️ Qué usar del archivo». Daily
files are not touched (`como_vamos.corte`). The interactive HTML doesn't offer a per-row compliance column (real ÷ goal) as a metric:
its average contradicted the real compliance. `tests/mes_sin_cerrar_test.py` (synthetic data).

### «🧪 Simulador» (¿cómo cerraría el mes si…?)

`core/simulador.py` → `ui/simulador.py` (section «🎯 ¿Qué hacemos?», after Proyección). It starts from the SAME
projection as the panel (`como_vamos`: what each one has ÷ «lo normal hoy») and only moves what is LEFT of the month
(what was sold never changes): ± % per person or for all, «terminar como» a previous month (what they sold from the
equivalent day to the close, scaled to the days left), laggards to the group's median compliance AGAINST THEIR OWN
goal, reactivating clients that bought ≥2 of the last 3 months and not this one (their average × the part of the
month left), operations × ticket. `simular` attributes the change per lever (`pasos`). Realism: what the scenario
asks each one vs the best known for them — their best real month close or the pace they already have this month;
> 100 % exigente, > 125 % improbable, nothing ever sold → «sin historia». Confidence: the same day-N projection
re-run on previous months (leave-one-out) gives the typical error → the band. «necesario» = the even % on the rest
of the month that reaches the goal exactly. Closed month → nothing to simulate, said so. The scenario is mirrored
in `st.session_state["sim_escenario"]` (only the active view runs). Sliders: Streamlit paints them with `primaryColor` (indigo);
`theme.py` hue-rotates `[data-testid=stSlider] [role=group]` only when a panel color is chosen (0° otherwise). `tests/simulador_test.py`.

### Domain rule: judge performance by context, never by size

Selling 100k against a 200k goal is doing WORSE than selling 15k against a 10k goal. Volume says how much someone
weighs; performance is measured against their own yardstick: (1) their goal/budget, (2) without a goal, their own
history (vs their previous period), (3) volume only as «cuánto pesa», never as «quién va mejor». One place decides
where the goal comes from: `core/contexto.metas_de` — separate-file goals travel in `schema["metas_externas"]`
({metric: table with «_mes», «Meta» and attributes}, already cut by the filters; app.py and the scheduled report put
them there with `metas_externas`), else a goal column taken ONCE per element and month (`como_vamos.metas_de_tabla`;
summing a goal repeated on every row multiplied it by the number of rows). `real_y_meta` compares real and goal in
the SAME months (`meses_completos` drops the half month; `real_y_meta_ultimo_mes` = the last COMPLETE month). Used by
`performance.base_comparativa` (ranking and seguimiento: the visible period without the half month; the plan's líder
and rezagados and the «Cumplimiento de meta» finding: `ultimo_mes=True`, so the plan names one leader), `cuadro_comparativo`,
`gerencia` (goal gap with the best-by-compliance as referente; with goals no volume-median «nivelar»), and the
readings (`contraste_meta`: «quien mejor va es Y… X vende más pero va en el 50 %»; `contraste_historia` without
goals) in the Tablero/Avance/Inicio (`resumen_dia._por_dim`), Descripción and the Asistente fallback. «🔍 A fondo»
(`profundo._meta_por_mes`: rank by compliance, «cumple gracias a uno» star = whoever beats their own goal most) and
Territorial (`territorio.zonas` goal per zone via `meta_por_grupo` — an owner selling in several zones has the goal
split by sales —, puesto by compliance, `lectura_mapa` contrast; `territorio_plan._agentes` profiles vs goal, else per
client, volume only as last resort and said so). «Meta ventas» / «Sales Target» is the goal of the revenue column whatever its
name (Valor neto, Net Amount), unless another column carries that word (`performance.PALABRAS_VENTA`, also for goals in a
separate file). `tests/meta_ventas_test.py`. The column-goal grain is chosen BY SCALE among every candidate
owner (asesor, cliente, región, row by row): a cliente column used to multiply the asesor's goal. New rankings,
«best/worst/leader/referente» sentences must go through it. `tests/contexto_test.py`.

### «🧲 Clientes» (who to win back, who to look after)

`core/clientes.py` → `ui/clientes.py`, section «¿Qué hacemos?» after Qué atacar, only when `columna_cliente` finds a
client/PDV/account column (CUENTA_RE, ≥ 12 values, with a date). Each client is judged against ITS OWN history over
COMPLETE months (`m0` = last complete month; the month in progress only keeps someone who already bought from being
«dormido»): nuevo › recuperado (bought in m0 after ≥ 2 months without) › dormido (≥ 2 of the 3 months before m0, nothing
in m0 nor so far) › en_riesgo (< 50 % of its 6-month average) › perdido (nothing in 3 complete months) › fiel (≥ 5 of
6) › activo. `valor_mensual` = what they stop buying per month. «A quién llamar» (value-ordered, with responsible and
what to say), per responsible, concentration (`lectura_comun.concentracion`), active clients per month.
`tests/clientes_test.py` with `tests/clientes_datos.py` (seeded stories; `libro()` for AppTest).
Retention by cohort (`clientes.retencion` / `lectura_retencion`, card «¿Se quedan los nuevos?»): cohort = month of first purchase, the file's FIRST month is never a cohort (those clients may be older); % still buying at +1/+2/+3/+6 only when that month is complete (else None, never 0); «lo de siempre» = size-weighted average; the 3 newest cohorts vs it (≥ 0 bien, to −10 pts alerta, worse mal); «Nuevos sin segunda compra» = first purchase in the 2 complete months before m0 and no purchase since (the month in progress counts as coming back).

### «📨 Mensajes del día» (what to tell each one today)

`core/mensajes.mensajes_del_dia` → `ui/mensajes.py` (section «¿Qué hacemos?» after Clientes; agent tool `mensaje`):
one short plain-text message per element of the dimension (the WHOLE group, from `como_vamos` — the same figures as
the Tablero) plus one for the group, ready to copy (`st.code(..., wrap_lines=True)`) or download (.txt/.xlsx).
Nothing is sent anywhere. Tone rules: the group message names who goes ahead, never who is behind (each gets their
own); someone behind gets what is missing per day and their pace vs what they need, not their rank; someone ahead
gets their projected close and rank. Without a goal: vs their own history. Clients to call when the file has them.
`tests/mensajes_test.py`.

### «Ficha 1 a 1» (one PDF page per person for the one-to-one meeting)

`core/ficha_persona.datos_ficha`/`datos_fichas` (plain data from the same engines: compliance vs ITS goal, else its
last two closed months; puesto «de N» over the WHOLE group; last closed months with % of goal; clients to call;
product gap; open compromisos; «Para acordar hoy») → `ui/report_pdf.build_pdf_ficha`/`build_pdf_fichas` (one page
each). Offered in Exportar (`exp_btn_fichas`, all of them) and in Seguimiento de un caso (`caso_ficha_pdf`).
`tests/ficha_persona_test.py`.

### Performance (200 mil filas)

`herramientas/medir_rendimiento.py` times every engine over `tests/rendimiento_datos.ventas(filas)` (deterministic
synthetic file: 14 months, ~3 000 clients, 40 asesores, goal column repeated per row). Goal: no engine > 3 s at 200k
rows. Views call the expensive engines through `ui/cache_datos.py` (`st.cache_data` keyed by `firma(df, schema, …)`:
shape, dtypes, metric sum, date range, a hash of ALL rows — a sample missed «Ordenar y corregir» fixes — and the
schema/external goals; extra arguments go in the key). `build_dashboard` and `ui/memoria.analisis` use the same
firma. Never cache something that depends on the memoria (compromisos) without putting it in the key. Engines share
work instead of recomputing (`resumen_del_dia(_cv=)`, `mensajes_del_dia(_resumen=, _analisis_clientes=)`, the
agent's `Contexto.como_vamos_por`, `organizar._errores` once per `analisis_profundo`). `tests/rendimiento_test.py`
(60k rows < 6 s each, results equal to the reference).
`herramientas/medir_vistas.py --filas 200000` walks the REAL app (AppTest): startup, a plain rerun, every view 1st/2nd
open, Asistente/Exportar and each download; a view that raises is reported and the walk goes on (last run in
`herramientas/INFORME_R10.md`). Inicio, Descripción, Anomalías, Finanzas, Proyección, filters' columns, Cuadro,
Seguimiento (`CD.calculo(clave, motor, args)`: the motor's name is part of the key) and Simulador go through
`ui/cache_datos`; memoria-dependent keys use `CD.firma_registros(compromisos)`. Export/login modules are imported
lazily (inside the function — a module-level name used elsewhere must be imported there too, e.g. «🚪 Salir»).
Streamlit ≥ 1.61: `width="stretch"/"content"`, never `use_container_width` (removed upstream); `st.iframe`, not
`st.components.v1.html`. Metrics can arrive as nullable `Int64`/`Float64`: cast to `float64` before
unstack/compare (the Simulador crashed on it).
Second pass (R11, figures in the same report). Rules that keep it fast: trim/normalize labels once per UNIQUE value
(`core/etiquetas.recortar`), never row by row; never `iterrows`/`.at` over the records
(`geo_engine._asignar_ubicaciones` assigns by group: 200k rows 22.9 s → 1.5 s); while a view draws,
`CD.lectura_de_vista` reuses the panel's hash instead of hashing again. The Excel «Datos» sheet with ≥
`UMBRAL_DATOS_XML` (50,000) cells is written straight as XML into the openpyxl workbook
(`report_excel._escribir_datos_xml`); if that fails it RAISES, never delivers a book without records. In Descripción,
«📋 Detalle» and «🔬 Explorar a fondo» are folded and computed only when opened (`on_change="rerun"` + `.open`).
`visualization/charts.scatter` draws the exact points up to `MAX_PUNTOS_DISPERSION` (2,500) and groups into cells only
above that. When measuring, compare EVERY view: a cost removed from one can reappear in another (geography moved from
Descripción to Georreferenciación).

### «📄 Informe de la semana» (one-page PDF for the committee)

`core/informe_semanal.datos_informe` (plain data from the SAME readings: resumen_dia, clientes, mensajes) →
`ui/report_pdf.build_pdf_semanal` (reportlab, native drawing, A4, 1 page — 2 at most). Offered in Exportar
(`exp_btn_semana`). The gauge mirrors `graficos_svg.medidor` (fill from the left in ONE state color, line at what's
due, number under the pivot); «Cómo va cada uno» only when there's a goal or a comparable previous month; empty blocks
are not drawn; card text is cut to width with «…» (`_corta`). Helvetica lacks «≈ « »»: `_limpio` swaps them.
`requirements.txt` has `reportlab`. `tests/informe_semanal_test.py` (uncompressed PDF to search the text).

### «📐 Metas del próximo mes» (suggested goals per person)

`core/metas_sugeridas.sugerir` → `ui/metas_sugeridas.py` (Analista, «¿Qué hacemos?» after Simulador; agent tool
`metas_sugeridas`). Target month = the one after the last with data. Each one's share of the potential: history (avg
of the last 3 complete months; the month in progress counts as its projected close only past mid-month, seasonality
of the group vs last year clipped to [0.7, 1.4]) 60 %, own trend (needs 6 complete months, ±30 %) 25 %, active
clients 15 % — factors missing or not distinguishing anyone are dropped and the rest renormalized. The group = who
sells ∪ who has a goal; someone with no sales starts at the group median (others scaled so the total holds), never 0.
Total to split: the user's, else the goals already set for that month, else KEEP what today's goals add up to, else
potential × (1 + growth) rounded to 3 figures. Realism vs the best they've done (best closed month or this month's
projected close): ≤ 100 % alcanzable, ≤ 125 % exigente, else improbable. `tabla_para_cargar` = a goals file the panel
reads back. `tests/metas_sugeridas_test.py`.

### «🧩 Brechas de mezcla», «✅ Compromisos», «🗓️ Comparar periodos»

- `core/brechas.brechas` → `ui/brechas.py` («¿Qué hacemos?»): person × product shares over the last COMPLETE months vs
  the WHOLE group; a gap = product weighing ≥ 5 % in the group that the person (with ≥ 25 % of the median sales) sells
  at < 60 % of the group's share; value = half the gap × their monthly sales; «quién enseña» = the highest share.
  A code column (Cod Asesor) is swapped for its 1:1 name column (`_con_nombre`). `tests/brechas_test.py`.
- `core/compromisos` → `ui/compromisos.py` («¿Qué hacemos?»): what was agreed (client to call, person to push, a play
  or free text) with its baseline from the SAME engine; `evaluar` with the new file: client bought after `creado` →
  cumplido (value), person's pace after vs before ≥ +10 % → cumplido, past `vence` → vencido, no later days → sin
  datos. Stored in the memoria (`historial.memoria_vacia()["compromisos"]`, merged by id on upload). Suggestions skip
  what's already noted (`sin_repetir`). `tests/compromisos_test.py`.
- `core/periodos` → `ui/periodos.py` («¿Por qué pasó?»): presets anchored to the file's last date, offered ONLY when
  both periods have data and the file covers the whole reference period (a cumulative cut dated on one day can't do
  «this week vs last»; a file starting in August can't do last quarter); per-day = per CALENDAR day; contributions per
  dimension add up to the change («empujan» = in the direction of the total change); volume × ticket exact.
  `tests/periodos_test.py`.

### Places are resolved locally (nothing leaves the app)

`core/lugares.py` is the only place-name → coordinates engine (used by `core/geo_engine`; Territorial has its own over the
same DANE data): DIVIPOLA municipios, `assets/geo/ciudades_mundo.csv` (GeoNames ≥ 15,000 inhabitants, CC BY 4.0) and
`paises.csv` (both regenerated with `herramientas/generar_ciudades.py`). NEVER add an online geocoder: a «Zona» column can
hold point-of-sale names. Names repeat across countries (Madrid, Sevilla are also Colombian municipios), so
`pais_dominante` first decides the FILE's country; unknown places are «unresolved» and said so, never drawn at the
country's center; commercial zones («Norte», «Centro») are not places. `tests/lugares_test.py` (blocks the network).

### Informes guardados (an analysis reopened without its file)

`core/guardados.py` → `ui/guardados.py`: «💾 Guardar este análisis» (sidebar, under the sheet) saves the loaded book —
data, «🔎 Columnas» roles, «✂️ Qué usar», «Ordenar y corregir» fixes, the «Archivos unidos» pieces (`varios_*`) and the
sheet — with a name; «🗂️ Informes guardados» (sidebar) and cards on the empty welcome screen reopen it with the filters
FREE (`filters` and the `filter_/person_filter_/period_filter_` widgets cleared). Stored on the COMPUTER running the app
(the user chose it: nothing goes to a server): `ANALISTA_INFORMES` or `~/Analista Inteligente/informes` (the folder keeps the old name so saved reports are not lost), one gzip
pickle `.informe` (with a header; only the app's own folder is ever opened, never an upload) + a `.json` card for the
list. The same name replaces; delete asks twice. On Streamlit Cloud the folder is wiped on restart and the list says so
(`en_la_nube`). `tests/guardados_test.py` (never the user's real folder).

### «(sin cruce)» is not an actor

Rows a master couldn't match keep `consolidar.SIN_CRUCE` in the master's columns. They still add up in every total
(month, year, group compliance) but are never a region/person: `core/sin_cruce.sin_actor` (reading copy, marker → NA,
same rows and sum) runs in `organizar.lectura_corregida` and at the entry of como_vamos, resumen_dia, grupos,
performance and the agent's `Contexto`; so no ranking, «de N», empujan/frenan, cause, «lo compensó», opportunity,
plan or finding names it. `sin_cruce.nota(df_TAL_CUAL, …)` says it once when it weighs ≥ 2 % («N registros (X) no
cruzaron con el maestro de …»): Tablero breakdown, first «A fondo» finding, agent's `datos_usados`. Don't store
per-row masks in `df.attrs` (pandas deep-copies attrs on every operation). Raw-data views are untouched.
Also in `comercial.matriz_comercial` (Canales, PPT) and the seven lenses of Analítica (`core/explorador`: out of the rows, in the totals). «Por grupos» (`core/grupos`) adds a last top-level row «Sin asignar» (`sin_asignar: True`, no rank/reading) so subtotals still add up to the total. pd.NA as text is «<NA>», not «nan»: the segment filters drop both.
`tests/sin_cruce_test.py` walks every reading of the demo data looking for the literal.

### «📘 Guía», guided tour and sample data

`core/textos/guia.py` holds the content with both languages side by side (`VISTAS` = {view: (what it is, steps, what to
try with the sample, sample that opens it)}, `TEMAS`, `EJEMPLOS`); `core/guia.py` serves it in the display language.
`ui/guia.py` draws the full screen (📘 in the top bar and the sidebar, and on the empty start screen) and opens the samples:
the click only leaves a request and `cargar_pendiente` handles it at the top of app.py behind the loading screen.
`ui/components/guia.py` draws «❓ ¿Cómo se usa?» next to the route of every view and the guided-tour card
(`CLAVE_RECORRIDO`), which walks `orden` of `navegar`: a view must live in ONE section or the tour (and «Siguiente →»)
loops. **A new view needs its entry in `VISTAS` and in `ui/guia._SECCIONES`**, and every quoted name must exist on screen.

`assets/ejemplo/{es,en}` is invented data from `herramientas/generar_ejemplo.py` (deterministic, same figures in both
languages; needs Windows fonts for the pasted-image table): sales, several files, structure, compare, tracking,
logistics. The guide promises what that data shows, so change both together. `core/ejemplo.py` serves files and the .zip.
`tests/guia_test.py` checks the promises with the engines and walks the whole tour.

«✅ Calidad del dato» ends with `home.render_lectura` (reading notes and OCR of pasted tables): `render_home` is no longer
drawn for files with a date, so anything shown only there is unreachable. «Quién responde» for a client or a mix gap comes
from `territorio_plan.primero_quien_vende` (names before codes, bosses last).

### «🔗 ¿De dónde sale?» and «⚖️ ¿Por qué no cuadra?» (trusting the figures)

**Where a figure comes from.** Figures carry `data-origen` (a urlencoded request built with `procedencia.texto_pedido`; marked by
`ui/components/origen.py` on KPI cards, bars and months). `ui/web/origen.js` is an invisible listener mounted by
`ui/procedencia.activar(contexto(...))` at the END of Inicio, Tablero, Avance and Año contra año; a click opens an `st.dialog`.
`core/procedencia.explicar` adds up the RECORDS on its own, apart from the engines, and must give what the card shows
(`cuadra`; `tests/procedencia_test.py` checks every card, bar and month: a new KPI `clave` needs its account there and in
`DEL_MES`/`DE_ANIOS`). Inside the dialog never call `st.rerun()` for something that must stay open (the Excel has its own two
steps). Dialogs live outside `stMain`: section color and theme background are set on `stDialog`.
The view «🔗 ¿De dónde sale?» builds any other figure (metric, months, whose).

**Why two figures differ.** With only the other person's figure, `core/cuadre.buscar` tries periods × elements × sets of records
(`universos`: as shown, without filters, with what «✂️ Qué usar» left out, without repeated rows, without negatives), keeps only the
SIMPLEST matches (cost), then looks in the other sheets (`en_otras_hojas`). It never sounds certain with few digits. With their file,
`core/cuadre_archivos.comparar` splits the difference into causes that add up EXACTLY to it (scale, months, cut, repeated rows,
missing elements, changed values, records, rest); columns are paired by meaning and by values, codes last, calendar columns never.
The result lives in the session (`cuadre_*`), never on disk; a visitor can only use the sample («cuadre», generated alone with
`python herramientas/generar_ejemplo.py cuadre`). `ui/report_cuadre.py` writes both Excels; the account uses live formulas.
`tests/cuadre_test.py`.

### Menu, icons, «Ampliar» and the guide that points

`ui/styles/orbita.py` is the LAST theme layer: the side menu as a tree, line icons, the expand window (`.amp*`) and the guide's
spotlight (`.sen*`). Icons come only from `ui/components/iconos.py` (Material Symbols bundled by Streamlit, nothing online):
a button draws `iconos.nombre(t(...))` (label without its emoji) plus `icon=iconos.de(view)`. View NAMES keep their emoji
everywhere in the code (`nav_vista`, catalog keys): only the drawing changes. Streamlit's AppTest lists an `st.expander` with
`icon=` under `at.status`, not `at.expander`.

Menu (`tabs.navegar`): the open section unfolds its screens (`nav_sub_<slug>`), each section shows its figure and a light.
`encender(semaforo)` leaves the lights (Inicio and Tablero, which already computed the month) and they only count while
`nav_clave` — the sha1 of the panel's firma; the firma itself may hold DataFrames, never compare it — and the language are the same.

«Ampliar»: every card with a chart drawn by `lectura.card` carries `ampliar.boton()`; `ui/web/ampliar.js` copies the SVG card to a
full window (arrows, Esc). Plotly charts use `charts.CONFIG_PLOTLY`, whose only button is Streamlit's own full screen; Analítica has
its own (`an-ampliar`). A new `st.plotly_chart` must pass `CONFIG_PLOTLY`.

Guide: `core/textos/guia.CAMINOS` = {view: what a person NEEDS, in both languages} draws «¿Qué necesitas?» (`guia_va_<slug>`);
`SENALES` = [(selectors, title, text)] is the tour that points at each part of the real screen (`ui/web/senalar.js`; a part that
isn't on screen is skipped). **A new view needs its icon in `iconos._VISTAS` and its line in `CAMINOS`** besides `VISTAS`.
Labels at the end of several lines go through `graficos_svg._sin_pisarse`. `tests/menu_y_diseno_test.py`.

### Presentation styles

`build_pptx_report(..., estilo=, extension=)`. `ui/report_diseno_pptx.py` is the design engine: three styles (tecnologico, ejecutivo,
editorial: background, title font, cards) and, inside each, several frames (title on top, side panel, big figure), chosen per
slide key in `_ESTILO`; `Mazo.area` says where the content goes, so `ui/report_pptx.py` never uses fixed coordinates or assumes which
chart comes first. «automatico» advances one style per month (`elegir_estilo(estilo, semilla, turno)`): the same report always
comes out the same and never looks like last month's. «corta» keeps 7–8 slides. The styles only change the look: titles and
figures are the same. Names and previews live in `ui/report_estilos.py` (no pptx import; Exportar draws them); the scheduled
report reads `presentacion_estilo` / `presentacion_extension`. The title is the slide's real title placeholder
(`s.shapes.title`). `tests/pptx_diseno_test.py`.

### «⏰ Automático» (data that opens itself, alerts that arrive)

`core/fuentes.py` is the ONE reader of «a file or a folder» (newest file, or all of them united) for the panel, the alerts
and `informe_programado.py`. `core/automatico.py` keeps the configuration and the last good reading in `ANALISTA_AUTOMATICO` or
`~/Analista Inteligente/automatico` (tests must ALWAYS set that variable; never the user's real folder). `ui/automatico.py`:
`atender` (top of app.py) opens the source by itself, `avisar_cambio` is a fragment that looks at the file's fingerprint every
minute, `render_automatico` is the view (first of «Tus datos»). A damaged or half-synced file keeps the last good reading and
says so (`info["problema"]`). On an update, range filters that covered the whole old file are released (`_soltar_rangos`) or the new days would stay hidden; a
period the person chose is kept.

What the person corrected must survive the new file: «Columnas» and «Ordenar y corregir» record each step with
`core/receta.dar_paso` (`item["receta"]`), and `receta.repetir` replays them. A new correcting tool must record its step.

`core/avisos.correr` measures «🔔 Mis alertas» on the UNFILTERED data in use, plus the main sheet for rules that don't apply to
the open one, and sends only what is new: each case once a month PER CHANNEL (`avisados.json`; a channel that failed retries
alone), a reading failure once. Only the alert's text leaves. `core/envios.py` sends (SMTP, Teams Workflows webhook, Meta Cloud
API template with one field); secrets live only in environment variables (on Windows, the user's) and are masked in every
error. `core/tarea_windows.py` creates the scheduled task from XML, without admin. Only someone at the computer that runs the
app can configure it (`es_el_computador`), never a visitor nor Streamlit Cloud. AppTest must patch `es_el_computador` and
point every sender to a local fake server. `tests/automatico_test.py` (its parts run by name: `python tests/automatico_test.py envio`).

### Trying the app without an account

The landing comes BEFORE the login (it used to be the other way round and newcomers thought they could not get in) and
offers «Probar con datos de ejemplo»; the login repeats it. `ui/visita.py` opens the sales sample with the guided tour.
A visitor has NOT signed in: `es_visita()` must guard anything that belongs to the team (shared tracking, the DB memoria,
saved reports, the installation's AI key, uploads) — add the check to any new feature of that kind. Starting or leaving the
demo clears the session. Without `DATABASE_URL` there is no login and the button just opens the sample.
The login (`ui/login.py`, always dark) is two halves: the brand's orbit drawn by `ui/web/acceso.*` from `_datos_escena()` (example
figures, and it says so) and the access panel with Streamlit fields. On tablet/phone the orbit shrinks to a strip on top. Every
rule hangs from `.st-key-acceso_tarjeta` so nothing leaks to other screens. The scene survives reruns (same data → same DOM).
The brand mark on the landing, the mode choice and the login is `iconos.LOGO` (`.ai-logo`).
`tests/visita_test.py` fakes the database and fails if a visitor touches it.

### «¿Qué quieres ver?» (the search box of the top bar)

`core/textos/buscador.py` (`ASUNTOS` = {view: [(Spanish phrase, English phrase, other words people use)]}, `POPULARES`) →
`core/buscador.opciones` → `ui/components/buscador.py` + `ui/web/buscador.*`. People search for what they WANT («año pasado»,
«quién va mal»), not for a view's name. `buscar()` in the JS ranks while typing: accents, plurals, one wrong letter, both languages, a
year («2025») = the year comparison. Text that is no view offers «Ver solo los datos con «x»» (fills `natural_query_search`, now
inside Filtros) or asking the Asistente (`agente_pendiente`). A click presses a hidden native button (`bus_<slug>`); only free
text travels through `setTriggerValue`, handled in the component's callback (`escena(..., al_cambiar=)`). Without v2: a selectbox
(`nav_buscar`) with the same phrases. It is drawn late (`_hueco_buscador`) because it needs the file's views. In Ejecutivo it
also offers the Analista views: `ir_a` switches the level for `tabs.SOLO_ANALISTA`. A word search with no rows clears itself and
says so, never an empty panel. **A new view needs its line in `ASUNTOS`.** With a chat on the page Streamlit names the main
container `stAppScrollToBottomContainer`, not `stMain`: theme rules for the Asistente need both. `tests/buscador_test.py`.

### Agente del panel (questions in Spanish or English)

Three layers, no Streamlit: `core/agente_entidades.entender` (who/what/when the question names: values of the file's
columns, dimensions, months, a percentage), `core/agente_herramientas` (12 tools over the panel's OWN engines —
como_vamos, quien_va, por_que, hallazgos, que_hacer, proyeccion, simular, ficha, tendencia, comparar, total,
datos_usados — each `{herramienta, titulo, lineas, cifras, vista, ok}`, protected: a failure is `ok=False` with a
user-facing reason, the technical `detalle` is never shown nor sent to an AI) and `core/agente.responder`. Without AI
(`planear`: rules → ≤3 tools; a follow-up «¿y por qué?» inherits the previous person only when the question names no
one, no month, no dimension) it is free and private. With AI (`Cerebro` from `cerebro_desde_config`: Azure OpenAI,
OpenAI, Ollama or any compatible endpoint, from env/secrets) the model only CHOOSES tools and writes; every figure
comes from the tools and it never receives DataFrame rows (only tool outputs and column names); any AI error falls
back to the rule mode with a one-line `aviso`. HTML tags are stripped from AI text. «Archivo de origen» is never a
cause (`diagnostics.dimensiones_candidatas`). `tests/agente_entidades_test.py`, `tests/agente_herramientas_test.py`,
`tests/agente_test.py`.

The screen is «🤖 Asistente IA» (`ui/assistant.render_assistant`, opened from the top bar): conclusion with the active mode (private / with AI, provider · model), `agente.sugerencias(ctx)` as buttons (`ag_sug_<i>`), the conversation in `st.session_state["agente_chat"]` (survives switching views; reset when file/sheet/filters change, with the `Contexto` cached in `agente_ctx`), «Consulté: …» and «Ver en el panel» buttons (`ag_ver_<i>_<clave>` → `ir_a`, only views present in the nav). «⚙️ Conectar una IA (opcional)» keeps provider/model/key/URL ONLY in `agente_config` (session); otherwise env vars / `st.secrets` via `cerebro_desde_config`. The old sidebar «OpenAI API key» is gone; `core/assistant_engine` is no longer used by the view. `tests/asistente_ui_test.py` (AppTest).
Answers carry up to 2 charts: tools add `grafico` ({tipo: medidor|barras|meses|curva|dona, …} in the exact shape of `graficos_svg`, built from the same engine blocks as their lines), `Respuesta.graficos`, drawn by `ui/assistant._dibujar_grafico` (never sent to the AI). Tools also cover `clientes` (core/clientes), `vs_anio_pasado` and `mezcla`. If the first planned tool can't answer, its reason is the conclusion.

### Known gotchas worth knowing before touching related code

- `ui/login.py` has `BYPASS_AUTH_TEMPORARY = True` — login currently passes through without
  validating a real password against the DB, and signup is disabled while this flag is on. Don't
  "fix" this silently; it's a deliberate temporary product decision.
- `core/version.py` reads `.git/HEAD` directly (no `git` subprocess) to show which commit is
  actually deployed, because Streamlit Cloud deploys had silently served stale code before.
- Stale code on Streamlit Cloud: a new commit reaches the disk and app.py is re-read, but imported modules
  (core/, ui/, visualization/) stay in memory. The top of app.py compares the disk commit with
  `sys._analista_commit` and, once per commit, drops those modules from `sys.modules` and reruns. Keep that
  block self-contained in app.py (a stale module can't be trusted to carry the check — that took prod down once).
- Missing values in numeric columns are treated as 0 for normal sheets, but **not** for
  report-style tables read via `core/informe.py` (`faltantes_son_cero=False`) — there, a blank
  month means "not yet reported," not zero, otherwise variance calculations show false 100% drops.
- `FEATURES.md` is a regression checklist generated from an audit — each row names the file/function
  implementing a behavior and the specific real-world failure it prevents. Check it before
  refactoring anything it lists, especially items marked 🔴.
