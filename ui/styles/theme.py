"""Única fuente de verdad del lenguaje visual (colores, tipografía, radios,
sombras, breakpoints y gradiente de marca) para toda la app.

Sustituye:
- El bloque `<style>` que antes vivía inline en `app.py` (dos `st.markdown`
  consecutivos, construidos a partir de `_theme_vars`/`_bg_gradient`).
- `ui/theme.py` (paleta alternativa que nunca se llegó a conectar a nada).
- `assets/style.css.css` (tema neón 100% oscuro que tampoco estaba conectado
  y que, de haberse cargado, habría roto Light Mode).

El contenido visual (colores exactos, tamaños, sombras) es el mismo que ya
corría en producción vía `app.py`; aquí solo se centraliza y se sustituyen
algunos valores literales repetidos (tipografía, gradiente del isotipo,
breakpoint) por los tokens de abajo, sin cambiar el resultado renderizado.

`app.py` debe llamar únicamente a `inject_theme(dark=...)`. Ningún otro
módulo debe definir un nuevo bloque `<style>` que redefina `:root{--bg:...}`
— los `<style>` locales de `login.py`, `landing.py`, `mode_choice.py` y
`practical.py` siguen siendo válidos porque solo AÑADEN clases nuevas sobre
estos tokens (se inyectan después de este tema), nunca redefinen la paleta
base.
"""
from __future__ import annotations

import streamlit as st

# ---------------------------------------------------------------------------
# Tokens compartidos. Los breakpoints existen como constantes de Python (y no
# solo como texto dentro del CSS) para que cualquier otro `<style>` que
# necesite el mismo punto de corte lo importe de aquí en vez de repetir el
# número mágico — las media queries de CSS no admiten `var()`, así que la
# única forma de tener una fuente única es esta.
BREAKPOINT_CONTENT = 900  # colapso general de layout (sidebar/hero/kpis)
BREAKPOINT_CARDS = 760    # colapso de grillas de 2 tarjetas a 1 columna (mode_choice)

FONT_SANS = "'Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif"
FONT_DISPLAY = "'Sora','Inter',sans-serif"
FONT_MONO = "ui-monospace,'Cascadia Code','SF Mono',Menlo,Consolas,monospace"  # rótulos de instrumento

# Gradiente del isotipo de marca (el círculo rojo). Antes estaba repetido de
# forma idéntica en app.py (.sidebar-logo-mark), ui/home.py (x2) y
# ui/landing.py (.landing-mark).
BRAND_ORB = "radial-gradient(circle at 32% 28%,#818cf8,#4f46e5 55%,#3730a3 100%)"


def _theme_vars(dark: bool) -> str:
    """Paleta de color: superficie, texto, línea y acentos, para claro/oscuro.

    `--*-strong` son variantes de texto pequeño (badges, deltas, tags) que
    se pintan directamente sobre su propio `--*-soft`: el acento base
    (`--blue`/`--green`/`--amber`) ya está afinado para verse bien como
    borde, como texto grande o sobre un panel sólido, pero en texto chico
    sobre su propio fondo tintado (p. ej. `--blue` sobre `--blue-soft`) el
    contraste real medido (WCAG) cae a ~4.0–4.3:1 en ambos temas —
    perceptible sobre todo en Modo Oscuro. `--*-strong` reutiliza tonos que
    ya existían en algún lugar del CSS (nunca colores inventados) elegidos
    para que ese mismo texto llegue a ≥4.5:1.

    `--glow-ring` es un tercer valor de `box-shadow` (se añade con una coma
    al final del que ya tenía cada tarjeta, nunca lo reemplaza) para las
    tarjetas más importantes de leer primero — KPI, gráfico, ejecutivo,
    hallazgo — a pedido de imitar una referencia visual oscura con bordes
    con resplandor. En Oscuro es un halo de color real (así se ve la
    referencia); en Claro es solo un anillo de 1px muy sutil — un glow
    tan fuerte como el de Oscuro sobre fondo blanco se ve sucio, no
    "vivo", así que se afinó por separado en vez de copiar el mismo
    valor en los dos temas.

    Los `--*-soft` de Oscuro eran `rgba(...,.14)` — translúcidos de
    verdad, no un color plano: se mezclaban con lo que hubiera detrás
    (glassmorphism, literal). En Claro esto nunca fue un problema porque
    esos mismos tokens ya eran hex opacos (`#eef0ff` etc.) — la
    inconsistencia era solo de Oscuro. Los valores de abajo son el
    resultado de componer cada rgba(...,.14) sobre `--panel` (#0f1629): el
    mismo tinte de color, a simple vista indistinguible del original, pero
    ahora un color plano — sólido y opaco de verdad, para que cualquier
    tarjeta/panel que lo use quede separada del fondo con texto legible,
    sin importar qué haya detrás (incluida la foto del header)."""
    if dark:
        return """
  --bg:#070b16;--panel:#0f1629;--panel-2:#141c33;--panel-3:#1d2743;
  --text:#e8ecf7;--muted:#a0abc6;--soft:#7f8cab;--line:#263252;--line-soft:#1c2540;
  --blue:#8b83ff;--blue-soft:#25244a;--blue-strong:#a5a0ff;
  --teal:#2dd4c8;--teal-soft:#13313f;
  --green:#3ecf8e;--green-soft:#163037;--green-strong:#3ecf8e;
  --amber:#f0a63e;--amber-soft:#2e2a2c;--amber-strong:#f0a63e;
  --red:#ff5570;--red-soft:#311f33;--purple:#9b8cf2;--purple-soft:#232745;
  --card-solid:#0f1629;
  --glow-ring:0 0 0 1px rgba(139,131,255,.32),0 0 26px rgba(139,131,255,.24);
  --aclara:46%;--brillo:1.45;
  --overlay-veil:rgba(7,11,22,.22);
"""
    return """
  --bg:#f1f4fc;--panel:#ffffff;--panel-2:#f7f9fc;--panel-3:#eef2f8;
  --text:#131826;--muted:#5b6473;--soft:#5f6b80;--line:#d8dce6;--line-soft:#e8ebf1;
  --blue:#4f46e5;--blue-soft:#eef0ff;--blue-strong:#4338ca;
  --teal:#0fa8a0;--teal-soft:#e6f8f6;
  --green:#189a63;--green-soft:#e7f7ef;--green-strong:#0f7a4e;
  --amber:#c8790a;--amber-soft:#fdf2e2;--amber-strong:#a15c04;
  --red:#e0223f;--red-soft:#fdeaee;--purple:#6a5bd8;--purple-soft:#efecfc;
  --card-solid:#ffffff;
  --glow-ring:0 0 0 1px rgba(79,70,229,.15),0 0 12px rgba(79,70,229,.09);
  --aclara:0%;
  --overlay-veil:rgba(255,255,255,.20);
"""


def _sidebar_vars(dark: bool) -> str:
    """Paleta del sidebar (rail de navegación), separada de `_theme_vars`
    porque hasta ahora era fija (siempre navy oscuro, sin importar el
    tema) — ver hallazgo de QA: con el toggle en Claro la app quedaba
    mitad clara/mitad oscura. En oscuro se preservan los valores exactos
    que ya corrían en producción (cero cambio visual); en claro se
    reutilizan los mismos tonos que ya usa `_theme_vars(dark=False)` para
    el resto del contenido, para que el rail se sienta parte de la misma
    paleta en vez de inventar colores nuevos."""
    # La «consola» (diseño 5): el menú lateral es siempre oscuro, también con
    # el tema claro, y el contenido sigue el tema. `dark` se conserva en la
    # firma porque el resto del tema la sigue pasando.
    del dark
    return """
  --sidebar-bg:#0b1020;--sidebar-panel:#151b2e;--sidebar-line:#262e45;
  --sidebar-text:#d7dbe6;--sidebar-text-strong:#ffffff;--sidebar-muted:#8f98ab;
"""


def _bg_gradient(dark: bool) -> str:
    """Resplandor radial de fondo (rojo de marca sobre negro/blanco)."""
    if dark:
        return """
    radial-gradient(ellipse 950px 550px at 100% 0%, rgba(139,131,255,.10), transparent 58%),
    radial-gradient(ellipse 850px 550px at 0% 100%, rgba(139,131,255,.07), transparent 58%),
    radial-gradient(ellipse 700px 500px at 50% 45%, rgba(139,131,255,.04), transparent 65%),
    #070b16!important;
"""
    return """
    radial-gradient(ellipse 950px 550px at 100% 0%, rgba(79,70,229,.065), transparent 58%),
    radial-gradient(ellipse 850px 550px at 0% 100%, rgba(79,70,229,.05), transparent 58%),
    radial-gradient(ellipse 700px 500px at 50% 45%, rgba(79,70,229,.025), transparent 65%),
    #f1f4fc!important;
"""


def base_layer_css(dark: bool) -> str:
    """Tokens (`:root`) + fondo + tipografía base. Es el único bloque que
    depende de `dark`; todo lo demás (`components_css`) es estático y usa
    exclusivamente `var(--...)`."""
    return f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Sora:wght@600;700;800&display=swap');

:root{{
{_theme_vars(dark)}
{_sidebar_vars(dark)}
  --radius-lg:16px;--radius-md:12px;--radius-sm:9px;
  --shadow-sm:0 1px 2px rgba(20,26,43,.04),0 1px 1px rgba(20,26,43,.03);
  --shadow-md:0 2px 6px rgba(20,26,43,.05),0 10px 24px rgba(20,26,43,.055);
  --shadow-lg:0 8px 20px rgba(20,26,43,.08),0 2px 6px rgba(20,26,43,.05);
  --font-sans:{FONT_SANS};
  --font-display:{FONT_DISPLAY};
  --font-mono:{FONT_MONO};
  --brand-orb:{BRAND_ORB};
}}
html,body,[data-testid="stAppViewContainer"],[data-testid="stApp"],[data-testid="stMain"],[data-testid="stMainBlockContainer"],.main,.stAppViewContainer{{
  background:
    {_bg_gradient(dark)}
  color:var(--text)!important;font-family:var(--font-sans)}}
</style>
"""


# Clases de componentes reutilizadas por toda la UI (KPIs, tarjetas, tabs,
# botones, sidebar, expanders, etc.). No depende de dark/light: todo usa
# var(--...), definidas arriba en base_layer_css(). Se mantiene como texto
# literal (idéntico al que corría inline en app.py) y las pocas
# sustituciones de tokens se aplican en components_css() vía .replace(),
# para poder verificar que cada sustitución es un cambio de forma, no de
# valor computado.
_COMPONENTS_CSS_RAW = """
<style>
/* Entrada suave para las tarjetas del panel — ya existía este mismo
   keyframe, pero repetido y solo local a login/mode_choice/practical
   (pantallas de antes de entrar a la app); el dashboard en sí nunca lo
   tenía. Una sola definición aquí, reutilizada por las tarjetas
   compartidas de todo el panel — cada vez que se aplica un filtro o se
   cambia de pestaña, las tarjetas nuevas entran con este mismo gesto en
   vez de aparecer de golpe. */
@keyframes fadeUp{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:translateY(0)}}
[data-testid="stHeader"],[data-testid="stBottomBlockContainer"]{background:var(--bg)!important}
/* Se quitó la foto de fondo general (stAppViewContainer con
   background-image:url("__APP_BG__")) más el velo (::before con
   var(--overlay-veil)) y el forzado a transparente del header nativo de
   Streamlit que existían solo para que esa foto se viera detrás suyo —
   pedido explícito: volver al fondo blanco/degradado rojo sutil de
   siempre (_bg_gradient(), ya puesto por base_layer_css() en
   stAppViewContainer, sin nada más encima). El resto de este bloque
   (stMain/.block-container transparent, más abajo) se deja tal cual: ya
   no tapa ninguna foto, simplemente deja ver el fondo de
   stAppViewContainer sin capas de más.

   LA CAUSA REAL de que la foto solo se viera en la franja de arriba: esta
   MISMA regla (arriba del todo, dentro de base_layer_css()) le pone un
   fondo SÓLIDO Y OPACO — no solo a stAppViewContainer, al mismo tiempo
   también a [data-testid="stMain"], [data-testid="stMainBlockContainer"]
   (= .block-container) y .main — con !important:

     html,body,[data-testid="stAppViewContainer"],[data-testid="stApp"],
     [data-testid="stMain"],[data-testid="stMainBlockContainer"],.main,
     .stAppViewContainer{background:<gradiente rojo>,#ffffff!important;...}

   stMain/.block-container/.main viven DENTRO de stAppViewContainer y
   cubren casi toda el área de contenido de arriba a abajo — aunque a
   stAppViewContainer ya se le puso la foto (regla de más arriba), ese
   fondo opaco de sus hijos la tapaba por completo en cuanto se salía de
   los ~300px de la franja del hero (la única zona con algo pintado
   ENCIMA de ese opaco: el ::before de .block-container:has(.hero-band),
   más abajo en este archivo, que sí se alcanza a ver porque se pinta
   después del propio fondo de .block-container). De ahí para abajo, puro
   blanco/negro opaco — exactamente el síntoma reportado.

   Arreglo: estos 3 selectores (NO stAppViewContainer, ese sí debe quedarse
   con la foto) pasan a transparent!important, para que la foto de
   stAppViewContainer se vea a través suyo en TODA la altura. El sidebar
   tiene su .block-container propio y también queda transparent con esta
   regla — no es un problema: section[data-testid="stSidebar"] ya tiene su
   propio fondo opaco (más abajo, sin tocar), así que se sigue viendo
   sólido igual que antes, nada por detrás lo atraviesa. */
[data-testid="stMain"],[data-testid="stMainBlockContainer"],.main,.block-container{background:transparent!important}
.stApp{background:var(--bg);color:var(--text)}
* {font-family:'Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif}
.block-container{max-width:1540px;padding:1.1rem 1.2rem 4rem;position:relative;z-index:0}
/* ===== Contenedor principal (todo lo que va a la derecha del sidebar):
   antes tenía un tope fijo de 1540px heredado del `.block-container` de
   arriba — en un monitor de escritorio normal (1920px+) eso dejaba
   franjas vacías grandes a los lados y hacía sentir el dashboard como una
   página web angosta, no como una app de escritorio.

   Va en un selector aparte, prefijado con `[data-testid="stMain"]`, en
   vez de tocar la regla `.block-container` de arriba directamente: el
   sidebar TIENE su propio `.block-container` (ver
   `section[data-testid="stSidebar"] .block-container` más abajo, sin
   tocar) y un `max-width:100%`/`min-height:100vh` puesto en el selector
   genérico se habría colado ahí también. Con este prefijo, el tope de
   1540px de la regla de arriba se queda intacto para el sidebar (no le
   afecta en la práctica — su ancho real lo define el propio panel de
   Streamlit, no este max-width — pero así queda explícitamente sin
   tocar) y solo el contenido principal gana el ancho completo. */
[data-testid="stMain"] .block-container{width:100%!important;max-width:100%!important;min-height:100vh}
/* Espacio vertical ENTRE elementos del contenido principal (el "hueco" que
   Streamlit deja por defecto entre cada st.markdown/gráfico/tabla propios,
   no el padding interno de cada tarjeta — eso no se toca aquí). El
   sidebar ya tenía su propia reducción (`gap:.5rem`, ver más abajo); el
   contenido principal no tenía ninguna, así que se apoyaba en el valor
   por defecto de Streamlit, más grande de lo necesario. */
[data-testid="stMain"] [data-testid="stVerticalBlock"]{gap:.75rem}
/* ===== Filas de tarjetas/KPIs (kpi_grid(), y cualquier fila de 3+
   st.columns() usada para tarjetas — Resumen ejecutivo, Descripción,
   Georeferenciación, Inicio, Comparar personas, Calidad...).

   Historial corto: primero se probó flex-wrap (cada tarjeta pide un ancho
   "cómodo" y envuelve a la fila siguiente si no caben todas). Se veía
   bien en el caso fácil, pero rompía la cuadrícula en el caso real: cada
   `st.columns()` de Python es su PROPIA fila independiente — CSS no puede
   fusionar la tarjeta que envuelve de la fila 1 con la fila 2 de al lado,
   así que quedaba sola, con un hueco enorme junto a ella (exactamente el
   reporte: "Mediana" y "Líder · Ciudad" solas, con la foto de fondo
   asomando en el hueco). Ponerle un límite de ancho a esa tarjeta suelta
   evitó que se estirara a lo ancho, pero el hueco (el problema real
   reportado) seguía ahí.

   Arreglo de raíz: se quita el wrap. Vuelven a ser columnas parejas de
   Streamlit — TODAS las tarjetas de una fila con el mismo ancho, en una
   sola línea, sin excepciones ni huérfanas. En pantalla angosta se
   angostan juntas en vez de envolver (comportamiento de fábrica de
   `st.columns()`) — se ven más chicas, pero la cuadrícula queda pareja
   siempre, que es lo que se pidió. El tamaño "cómodo" por tarjeta lo
   siguen resolviendo los clamp() de cada una (arriba, sin tocar). Solo
   apunta a filas de 3 COLUMNAS O MÁS (`:has(> ... :nth-child(3))`) para
   no tocar los layouts de 2 columnas con proporciones intencionales
   (contenido principal + panel lateral, botón + descripción, etc.). */
[data-testid="stMain"] [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(3)){
  align-items:stretch;column-gap:clamp(10px,1vw,20px);
}
[data-testid="stMain"] [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(3)) > [data-testid="stColumn"]{
  display:flex;
}
/* Streamlit le pone margin-bottom:-1rem a todo bloque de markdown. Con una tarjeta adentro eso le
   quitaba 16 px a la fila y la última línea («meta 835.2 M · debería ir en 80 %») salía cortada. */
[data-testid="stMain"] [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(3)) > [data-testid="stColumn"] [data-testid="stMarkdownContainer"]:has(.kpi-card){
  margin-bottom:0;
}
/* La tarjeta (.kpi-card, etc.) es hija directa de este stColumn — que
   estire a la altura completa de la columna (en vez de solo lo que su
   propio contenido mide) es lo que hace que TODAS las tarjetas de una
   misma fila terminen con la misma altura, aunque una tenga más o menos
   texto que la de al lado. */
[data-testid="stMain"] [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(3)) > [data-testid="stColumn"] > div{
  display:flex;flex-direction:column;width:100%;
}
/* Cadena exacta confirmada inspeccionando el DOM real (no adivinada):
   .kpi-card vive dentro de stMarkdownContainer > (div sin testid) >
   stMarkdown > stElementContainer > stVerticalBlock (el "> div" de
   arriba) > stColumn. flex:1 en stElementContainer lo hace crecer hasta
   la altura completa de la columna ya estirada; height:100% en cada
   div intermedio hace que ese alto le siga llegando a .kpi-card en vez
   de quedarse solo en el contenedor de más afuera. */
[data-testid="stMain"] [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(3)) > [data-testid="stColumn"] [data-testid="stElementContainer"]:has(.kpi-card){
  flex:1;display:flex;flex-direction:column;
}
[data-testid="stMain"] [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(3)) > [data-testid="stColumn"] [data-testid="stElementContainer"]:has(.kpi-card) > div,
[data-testid="stMain"] [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(3)) > [data-testid="stColumn"] [data-testid="stElementContainer"]:has(.kpi-card) > div > div,
[data-testid="stMain"] [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(3)) > [data-testid="stColumn"] [data-testid="stElementContainer"]:has(.kpi-card) > div > div > div{
  height:100%;display:flex;flex-direction:column;
}
[data-testid="stMain"] [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(3)) > [data-testid="stColumn"] .kpi-card{
  /* min-height y no height: con height:100% la tarjeta medía lo que el
     contenedor (95 px) aunque su texto pidiera 99, y la última línea
     («+17.1% vs junio de 2026») quedaba cortada por el borde. */
  flex:1;height:auto;min-height:100%;box-sizing:border-box;
}
/* Se quitó la franja oscura (::before de 300px sobre .block-container:has
   (.hero-band)) que degradaba hacia la foto de fondo general — sin foto
   detrás, ya no había nada con qué mezclarla y solo dejaba un tinte
   oscuro sin motivo encima del hero. La barra nativa de Streamlit (arriba
   del todo) se queda con su fondo sólido normal, como ya la deja la regla
   `[data-testid="stHeader"]{background:var(--bg)!important}` de más
   arriba. */
h1,h2,h3,h4,h5,h6{color:var(--text);font-family:'Sora','Inter',sans-serif;letter-spacing:-.01em}
p,span,div,li,label{color:var(--text)}
/* ===== Subtítulos "sueltos" (st.markdown("### ...")/"#### ...", 20
   lugares del código — comparison.py, dashboard.py, exports.py,
   catalog.py, quality.py, practical.py) y etiquetas de controles nativos
   (st.radio/selectbox/etc., p. ej. "Estilo de mapa" en Georeferenciación):
   nunca pasan por section_header() ni por ningún otro componente con caja
   propia, así que quedaban directo sobre la foto de fondo — mismo
   problema que ya se resolvió en KPIs/hero/pestañas, pero en estos dos
   nunca se había tocado.

   Ningún componente con caja propia usa h3 o h4 (.hero/.hero-band son
   h1; .section-intro/.view-banner son h2 — confirmado por grep antes de
   escribir esto), así que apuntar a h3/h4 acá no pisa ni duplica ninguna
   caja ya existente. Con `[data-testid="stMain"]` para no tocar el
   sidebar (que ya tiene su propio fondo opaco, sin este problema).
   `display:inline-block` para que la caja se ajuste solo al texto (una
   "etiqueta", no una barra de ancho completo) — ninguno de estos títulos
   depende de ocupar el 100% del ancho. */
[data-testid="stMain"] [data-testid="stMarkdownContainer"] h3,
[data-testid="stMain"] [data-testid="stMarkdownContainer"] h4{
  background:var(--card-solid);display:inline-block;
  padding:6px 14px;border-radius:var(--radius-sm);border:1px solid var(--line);
  box-shadow:0 1px 2px rgba(20,26,43,.04),0 6px 16px rgba(20,26,43,.05);
  margin:4px 0 8px;
}
[data-testid="stMain"] [data-testid="stWidgetLabel"]{
  background:var(--card-solid);display:inline-flex;align-items:center;gap:5px;width:auto;   /* el «?» va al lado, no en otra línea */
  padding:3px 10px;border-radius:var(--radius-sm);
  margin-bottom:3px;
}

/* ===== Sidebar: nav rail with its own surface tokens (--sidebar-*), navy in
   Dark Mode and off-white in Light Mode — same tokens, values swapped in
   _sidebar_vars() so this block never needs to know which mode is active.

   Ancho: ver el bloque de abajo. Hubo una versión con el ancho clavado a
   270px con !important; se revirtió porque ese candado anulaba el tirador
   de redimensionado de Streamlit y dejaba a quien usa la app sin poder
   ensanchar el menú cuando un nombre de archivo o un filtro no cabían. */
/* ANCHO AJUSTABLE POR EL USUARIO.
   Antes estaba clavado con `width/min-width/max-width: 270px !important`, y
   ese candado es justo lo que impedía arrastrar el borde: Streamlit trae su
   propio tirador de redimensionado, pero el !important le ganaba siempre.
   Aquí solo se fijan los LÍMITES (mínimo legible, máximo razonable) y el
   ancho inicial; entre esos dos valores manda quien usa la app, y Streamlit
   recuerda el ancho elegido durante la sesión.
   El mínimo es 260px porque por debajo los selectores de fecha y los chips
   de los filtros se parten; el máximo evita que el menú se coma la mitad
   de la pantalla de un portátil. */
section[data-testid="stSidebar"]{
  min-width:260px!important;max-width:620px!important;
  background:var(--sidebar-bg)!important;border-right:1px solid var(--sidebar-line)!important}
section[data-testid="stSidebar"]>div{min-width:260px}
/* Ancho de partida, sin !important para no bloquear el arrastre. */
section[data-testid="stSidebar"]:not([style*="width"]){width:310px}
section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"]{
  padding-top:1rem!important;padding-left:1rem!important;padding-right:1rem!important;padding-bottom:1.5rem!important}
/* El tirador de redimensionado, visible al acercarse: sin una pista, nadie
   descubre que el menú se puede ensanchar. */
section[data-testid="stSidebar"] [data-testid="stSidebarResizeHandle"]:hover{
  background:var(--blue)!important;opacity:.55}
/* ===== Compactación pedida ("controles de app profesional, no tarjetas
   gigantes"): el sidebar heredaba el mismo padding/gap generoso pensado
   para el contenido principal (tarjetas de KPI, gráficos). Un rail
   estrecho con puros controles (radios, selects, botones, filtros) no
   necesita ese mismo aire — se reduce el padding del contenedor respecto
   al del contenido principal. El gap entre widgets, en cambio, se subió
   después: ver la nota de abajo, se había apretado de más. */
section[data-testid="stSidebar"] .block-container{padding:.8rem .85rem .9rem}
/* Aire entre controles. Estaba en .35rem —unos 5px— y ahí nace la
   sensación de que "todo está pegado": el rótulo de un campo casi
   tocaba el control de arriba, así que no se veía a cuál pertenecía.
   .7rem separa lo suficiente para que cada rótulo se lea junto a SU
   control, sin estirar el menú a lo largo. */
section[data-testid="stSidebar"] [data-testid="stVerticalBlock"]{gap:.7rem}
section[data-testid="stSidebar"] *{color:var(--sidebar-text)}
section[data-testid="stSidebar"] h1,section[data-testid="stSidebar"] h2,section[data-testid="stSidebar"] h3{color:var(--sidebar-text-strong)!important;font-family:'Sora','Inter',sans-serif;letter-spacing:-.01em}
section[data-testid="stSidebar"] .stCaption,section[data-testid="stSidebar"] [data-testid="stCaptionContainer"]{color:var(--sidebar-muted)!important;font-size:11.5px!important;line-height:1.4!important}
section[data-testid="stSidebar"] hr{border-color:var(--sidebar-line);margin:.5rem 0}
/* Controles nativos (radio Tema/Vista, botones, expanders) venían con el
   mismo tamaño "cómodo" de 40px de alto que usa el contenido principal —
   en un rail angosto se siente sobredimensionado. Un control de ~32px es
   el estándar de barras laterales de apps de escritorio (VS Code, Notion)
   y sigue siendo perfectamente clickeable. */
section[data-testid="stSidebar"] .stButton>button{min-height:36px!important;padding:0 12px!important;font-size:12.5px!important;border-radius:9px!important;white-space:nowrap!important}
section[data-testid="stSidebar"] [data-testid="stExpander"] summary{padding:10px 12px!important;font-size:12.5px!important;min-height:0!important;line-height:1.4!important}
section[data-testid="stSidebar"] [data-testid="stExpander"] summary svg{width:16px;height:16px}
section[data-testid="stSidebar"] [data-testid="stExpanderDetails"]{padding:8px 10px 4px!important}
/* El chevron nativo de colapsar/expandir el sidebar entero (arriba del
   todo) se deja funcionalmente donde Streamlit lo pone, pero se retoca
   para que no rompa la paleta del rail (traía su propio fondo/ícono
   genérico, sin relación con --sidebar-*) y se vea como un control chico
   más, no como un elemento aparte pegado encima. */
[data-testid="stSidebarCollapseButton"] button{
  color:var(--sidebar-muted)!important;background:transparent!important;border-radius:8px!important;
}
[data-testid="stSidebarCollapseButton"] button:hover{
  color:var(--blue)!important;background:var(--sidebar-panel)!important;
}
section[data-testid="stSidebar"] input,section[data-testid="stSidebar"] textarea{background:var(--sidebar-panel)!important;border:1px solid var(--sidebar-line)!important;color:var(--sidebar-text-strong)!important;border-radius:9px!important}
section[data-testid="stSidebar"] [data-baseweb="select"]{background:var(--sidebar-panel)!important}
section[data-testid="stSidebar"] [data-baseweb="select"]>div{background:var(--sidebar-panel)!important;border:1px solid var(--sidebar-line)!important;border-radius:9px!important}
/* Baseweb nests several layers inside the select (value box, indicator
   separator, dropdown-arrow box) that each carry their own background —
   forcing every descendant transparent is the only reliable way to stop the
   two-tone "dark pill with a white patch near the arrow" look. */
section[data-testid="stSidebar"] [data-baseweb="select"] *{color:var(--sidebar-text-strong)!important;background:transparent!important;background-color:transparent!important;fill:var(--sidebar-text-strong)!important}
section[data-testid="stSidebar"] [data-baseweb="select"] input::placeholder{color:var(--sidebar-muted)!important;opacity:1!important}
/* La regla general de inputs del sidebar (borde + fondo + radio) también le
   pegaba al campo de búsqueda INTERNO de cada lista: quedaba una cajita blanca
   con borde al lado de cada etiqueta elegida. Dentro de un select ese campo va
   sin caja, y las etiquetas y los íconos se acomodan en píldoras compactas. */
section[data-testid="stSidebar"] [data-baseweb="select"] input{border:none!important;background:transparent!important;box-shadow:none!important;padding:0 2px!important;min-width:4px!important;border-radius:0!important}
section[data-testid="stSidebar"] [data-baseweb="select"]>div{min-height:36px!important;padding:2px 4px 2px 6px!important;align-items:center!important}
section[data-testid="stSidebar"] [data-baseweb="select"]>div>div:first-child{flex-wrap:wrap!important;gap:4px!important;padding:2px 0!important}
section[data-testid="stSidebar"] .stMultiSelect span[data-baseweb="tag"]{border-radius:999px!important;margin:0!important;padding:0 4px 0 10px!important;height:24px!important;max-width:100%!important;font-size:12px!important;font-weight:600!important}
section[data-testid="stSidebar"] .stMultiSelect span[data-baseweb="tag"] svg{width:12px!important;height:12px!important}
section[data-testid="stSidebar"] [data-baseweb="select"] [role="button"] svg,section[data-testid="stSidebar"] [data-baseweb="select"]>div>div:last-child svg{width:15px!important;height:15px!important}
section[data-testid="stSidebar"] [data-baseweb="select"]>div>div:last-child{gap:2px!important;padding-left:2px!important}
/* var(--blue-soft), no un rgba() propio — mismo motivo que el mode-banner
   de más arriba: mismo tinte, ya opaco. El borde se queda translúcido
   (no afecta legibilidad del texto de adentro). */
section[data-testid="stSidebar"] .stMultiSelect span[data-baseweb="tag"]{background:var(--blue-soft)!important;border:1px solid rgba(79,70,229,.4)!important}
section[data-testid="stSidebar"] .stMultiSelect span[data-baseweb="tag"] span{color:var(--sidebar-text-strong)!important}
section[data-testid="stSidebar"] [data-baseweb="popover"]{background:var(--sidebar-panel)!important;border:1px solid var(--sidebar-line)!important}
section[data-testid="stSidebar"] [data-baseweb="menu"]{background:var(--sidebar-panel)!important}
section[data-testid="stSidebar"] [data-baseweb="menu"] li:hover{background:rgba(79,70,229,.18)!important}
section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"]{background:var(--sidebar-panel)!important;border:1px dashed var(--sidebar-line)!important;border-radius:var(--radius-md)!important}
section[data-testid="stSidebar"] .stFileUploader small{color:var(--sidebar-muted)!important}
section[data-testid="stSidebar"] .stButton>button{background:var(--sidebar-panel);color:var(--sidebar-text-strong);border:1px solid var(--sidebar-muted);border-radius:var(--radius-sm);transition:transform .12s ease,box-shadow .12s ease,border-color .12s ease,color .12s ease,background .12s ease}
section[data-testid="stSidebar"] .stButton>button:hover{border-color:var(--blue);color:var(--blue-strong);background:rgba(79,70,229,.12);transform:translateY(-1px);box-shadow:0 4px 12px rgba(79,70,229,.18)}
section[data-testid="stSidebar"] .stButton>button:active{border-color:var(--blue);color:var(--blue-strong);background:rgba(79,70,229,.18);transform:translateY(0) scale(.98)}
section[data-testid="stSidebar"] button[kind="primary"]{background:linear-gradient(180deg,#6366f1,#4f46e5)!important;border-color:#4338ca!important;color:#fff!important;transition:transform .12s ease,box-shadow .12s ease!important}
section[data-testid="stSidebar"] button[kind="primary"]:hover{transform:translateY(-1px);box-shadow:0 6px 16px rgba(79,70,229,.3)!important}
section[data-testid="stSidebar"] button[kind="primary"]:active{transform:translateY(0) scale(.98)!important}
section[data-testid="stSidebar"] [data-testid="stExpander"]{background:var(--sidebar-panel)!important;border:1px solid var(--sidebar-line)!important}
section[data-testid="stSidebar"] [data-testid="stExpander"] summary{background:var(--sidebar-panel)!important;color:var(--sidebar-text-strong)!important}
section[data-testid="stSidebar"] [data-testid="stExpander"] summary:hover{color:var(--blue)!important}
section[data-testid="stSidebar"] [data-testid="stAlert"]{background:var(--sidebar-panel)!important;border:1px solid var(--sidebar-line)!important;color:var(--sidebar-text)!important}
/* var(--blue-soft), no un rgba() propio: mismo tinte, pero ya sólido y
   opaco (ver la nota sobre los tokens --*-soft en _theme_vars) — el
   borde sí se queda translúcido, un borde con transparencia no afecta
   la legibilidad del texto de adentro como sí lo hace un fondo. */
section[data-testid="stSidebar"] .mode-banner{background:var(--blue-soft);border:1px solid rgba(79,70,229,.4);color:var(--sidebar-text-strong);padding:8px 10px!important;font-size:12px!important}
section[data-testid="stSidebar"] .mode-banner .mode-banner-label{color:var(--sidebar-muted)}
section[data-testid="stSidebar"] .mode-banner b{color:var(--sidebar-text-strong)}
section[data-testid="stSidebar"] .mode-confidence{color:var(--sidebar-muted)!important;background:var(--sidebar-panel)!important}
/* Sidebar logo block, like the reference nav header. Compactado (pedido
   "controles profesionales, no tarjetas gigantes"): 14px de padding
   inferior + 34px de círculo eran proporciones pensadas para respirar
   solo, cuando en realidad es la primera de 8 secciones apiladas. */
.sidebar-logo{display:flex;align-items:center;gap:8px;padding:2px 2px 10px;margin-bottom:6px;border-bottom:1px solid var(--sidebar-line)}
.sidebar-logo-mark{width:28px;height:28px;border-radius:50%;background:radial-gradient(circle at 32% 28%,#818cf8,#4f46e5 55%,#3730a3 100%);box-shadow:inset 0 -3px 6px rgba(0,0,0,.22),inset 0 2px 3px rgba(255,255,255,.35);display:flex;align-items:center;justify-content:center;font-size:14px;flex:0 0 28px}
.sidebar-logo-text{font-size:13px;font-weight:800;font-family:'Sora','Inter',sans-serif;color:var(--sidebar-text-strong);line-height:1.15}
.sidebar-logo-text small{display:block;font-size:10px;font-weight:600;font-family:'Inter',sans-serif;color:var(--sidebar-muted)}
/* IMPORTANTE — por qué estas reglas van prefijadas con el selector del
   sidebar y con !important en cada propiedad:
   una clase suelta (.sidebar-section-label = especificidad 0,1,0) pierde
   contra cualquier regla del tema que apunte al sidebar por atributo
   (section[data-testid="stSidebar"] ... = 0,1,1 o más), y hay varias. El
   resultado era que los rótulos seguían saliendo en MAYÚSCULAS y la
   tarjeta del archivo sin su caja, aunque el CSS estuviera escrito. Con el
   prefijo y el !important, estas reglas no dependen de ganar esa pelea. */

/* Rótulo de un control ("Hoja activa", "Periodo"): es una etiqueta de
   campo, no un título. En MAYÚSCULAS competía con los encabezados de
   bloque y el menú parecía una lista de veinte títulos del mismo rango. */
section[data-testid="stSidebar"] .sidebar-section-label{
  font-size:11.5px!important;font-weight:650!important;letter-spacing:0!important;
  text-transform:none!important;line-height:1.35!important;
  color:var(--sidebar-muted)!important;margin:14px 0 5px!important;padding:0!important}

/* Encabezado de BLOQUE: solo hay dos en todo el menú (Datos y Filtros),
   así que puede permitirse el separador superior sin saturar. */
section[data-testid="stSidebar"] .sidebar-group-header{
  font-size:10px!important;font-weight:800!important;letter-spacing:.11em!important;
  text-transform:uppercase!important;line-height:1.3!important;
  color:var(--sidebar-muted)!important;
  margin:22px 0 8px!important;padding:14px 0 0!important;
  border-top:1px solid var(--sidebar-line);font-family:var(--font-display)}
section[data-testid="stSidebar"] .sidebar-group-header:first-of-type{
  border-top:none;padding-top:0!important;margin-top:4px!important}

/* Separador del pie: todo lo que casi nunca se toca queda por debajo. */
.sidebar-foot{height:1px;margin:26px 0 14px;background:var(--sidebar-line)}

/* Resumen del archivo activo. Las dos líneas se declaran como bloque y con
   su propia altura de línea: sin eso quedaban pegadas una a otra y el
   nombre del archivo se derramaba sobre la siguiente ("…2026.xlsx25
   registros · 5 columnas"). El nombre se recorta con puntos suspensivos en
   vez de envolverse: un nombre largo llegaba a ocupar cuatro renglones. */
section[data-testid="stSidebar"] .sidebar-file{
  display:block!important;padding:10px 11px!important;margin:6px 0 10px!important;
  background:var(--sidebar-panel);border:1px solid var(--sidebar-line);border-radius:10px}
section[data-testid="stSidebar"] .sidebar-file-name{
  display:block!important;font-size:11.5px!important;font-weight:700!important;
  line-height:1.45!important;color:var(--sidebar-text-strong)!important;
  white-space:nowrap!important;overflow:hidden!important;text-overflow:ellipsis!important}
section[data-testid="stSidebar"] .sidebar-file-meta{
  display:block!important;font-size:10.5px!important;line-height:1.5!important;
  margin-top:3px!important;color:var(--sidebar-muted)!important}
/* Fila de sesión (avatar + nombre): antes era una tarjeta propia (fondo +
   borde + radio, mismo lenguaje que .sidebar-logo) con el botón "Salir"
   apilado debajo a todo el ancho — dos elementos de altura completa solo
   para mostrar "quién está conectado". Pasa a ser una fila plana sin caja
   (mismo trato que cualquier otro control del rail, no una tarjeta
   aparte); "Salir" (en app.py) se queda como botón nativo justo debajo,
   ahora ya compacto por la regla general de botones del sidebar de más
   arriba, así que la sección entera ocupa una fracción de la altura de
   antes sin perder ningún dato visible (nombre completo sigue con
   ellipsis si no cabe, avatar sigue con el mismo degradado de marca). */
/* Las dos líneas (rótulo + nombre) se encimaban: `line-height:1.2` sobre
   un contenedor flex sin alto propio, con dos tamaños de fuente distintos,
   dejaba el nombre montado sobre el rótulo. Ahora cada línea declara su
   propia altura y el bloque respira. */
section[data-testid="stSidebar"] .sidebar-account{
  display:flex!important;align-items:center;gap:10px;padding:8px 2px 6px;margin:2px 0 6px}
section[data-testid="stSidebar"] .sidebar-account-avatar{
  width:26px;height:26px;border-radius:50%;flex:0 0 26px;
  background:radial-gradient(circle at 32% 28%,#818cf8,#4f46e5 55%,#3730a3 100%);
  box-shadow:inset 0 -3px 6px rgba(0,0,0,.22),inset 0 2px 3px rgba(255,255,255,.35);
  display:flex;align-items:center;justify-content:center;font-size:13px}
section[data-testid="stSidebar"] .sidebar-account-info{
  display:flex!important;flex-direction:column!important;min-width:0;gap:2px}
section[data-testid="stSidebar"] .sidebar-account-label{
  display:block!important;font-size:9.5px!important;font-weight:800!important;
  letter-spacing:.07em!important;text-transform:uppercase!important;
  line-height:1.4!important;color:var(--sidebar-muted)!important}
section[data-testid="stSidebar"] .sidebar-account-name{
  display:block!important;font-size:12.5px!important;font-weight:700!important;
  line-height:1.4!important;color:var(--sidebar-text-strong)!important;
  white-space:nowrap!important;overflow:hidden!important;text-overflow:ellipsis!important}
/* View-mode selector styled as a dark nav pill row, matching the sidebar */
section[data-testid="stSidebar"] div[role="radiogroup"]{background:var(--sidebar-panel);border:1px solid var(--sidebar-line);border-radius:9px;padding:3px;gap:2px}
section[data-testid="stSidebar"] div[role="radiogroup"] label{border-radius:6px;padding:5px 8px}
section[data-testid="stSidebar"] div[role="radiogroup"] label p{color:var(--sidebar-muted)!important;font-weight:650;font-size:12.5px!important}
section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked){background:linear-gradient(180deg,#6366f1,#4f46e5)}
section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) p{color:#ffffff!important;font-weight:750}

/* ===== Hero / page header =====
   Era transparente + un borde inferior fino (pensado para fondo plano
   normal). Con la foto ahora detrás de TODA la app (.block-container es
   transparent!important en toda vista, no solo en el header), cualquier
   .hero — incluido el de ui/tracking.py, que nunca llevó .hero-band —
   necesita su propia caja opaca igual que las demás. */
.hero{padding:12px 20px;margin:0 0 14px;border:1px solid var(--line);background:var(--card-solid);
  box-shadow:var(--shadow-md);border-radius:var(--radius-lg)}
.hero h1{margin:0;font-size:20px;font-weight:800;letter-spacing:-.01em;color:var(--text)}
.hero p{color:var(--muted);margin:4px 0 0;font-size:12.5px;max-width:900px}
/* El hero que se sienta sobre la franja de foto (.block-container:before)
   pasó por 3 estrategias: texto blanco fijo directo sobre la foto (fallaba
   en zonas brillantes/detalladas de la imagen — el mismo problema que ya
   se vio y se corrigió en la pestañas: un text-shadow solo no alcanza
   contra un fondo sin filtrar y variable) → caja sólida opaca (perdía la
   foto detrás, no era "este formato") → esta: un respaldo oscuro
   semi-translúcido PROPIO (no depende del velo diagonal de la franja,
   que en algunos puntos ya se desvanece) detrás del texto, dejando ver
   la foto a través suyo — mismo principio que ya funcionó en
   .stTabs [role="tablist"] cuando el texto flotaba solo.

   BUG real encontrado después de subir la opacidad y seguir viéndose
   igual de oscuro (no era cuestión de contraste): Streamlit envuelve el
   texto de cualquier h1-h6 en un <span> propio (para el link de anclaje
   que agrega solo, algo que este proyecto no pidió ni usa). Ese <span>
   NO hereda el blanco de `.hero-band h1` — lo pisa la regla genérica
   `p,span,div,li,label{color:var(--text)}` (más abajo), que sin ser
   `!important` igual gana porque apunta DIRECTO al <span> (una regla que
   apunta directo a un elemento siempre le gana a un color heredado del
   padre, sin importar especificidad). El texto SÍ era blanco en el
   `<h1>` — el `<span>` de adentro, que es lo que en verdad se ve, seguía
   en var(--text) (casi negro en Claro). Arreglo: mismo truco que ya se
   usó en las pestañas — el selector también apunta a los descendientes
   (`*`) del h1/p, no solo al h1/p mismo. */
.hero-band{border-bottom:none;background:rgba(6,8,13,.8);border:none;
  padding:10px 16px;border-radius:var(--radius-md);box-shadow:none;backdrop-filter:blur(4px)}
.hero-band h1,.hero-band h1 *{color:#ffffff!important;text-shadow:0 2px 8px rgba(0,0,0,.85)}
.hero-band p,.hero-band p *{color:rgba(255,255,255,.96)!important;text-shadow:0 1px 5px rgba(0,0,0,.85)}
.hero-band-meta{background:rgba(6,8,13,.8);border:none;border-radius:var(--radius-sm);backdrop-filter:blur(4px);
  padding:8px 14px;color:#ffffff!important;text-shadow:0 1px 5px rgba(0,0,0,.85);font-size:13.5px;margin:10px 0}
.hero-band-meta,.hero-band-meta *{color:#ffffff!important}

/* ===== Encabezado de marca de la app (ui/layouts/hero.hero_app) =====
   Reemplaza la franja gris plana con un emoji por logo: degradado oscuro
   azul de noche con luz de marca, el
   isotipo, y lo que hace la herramienta en cuatro pasos. Los colores de
   texto van con !important porque la regla genérica
   `p,span,div,li,label{color:var(--text)}` apunta directo a esos elementos. */
.app-hero{position:relative;overflow:hidden;display:flex;align-items:center;gap:18px;flex-wrap:wrap;
  background:linear-gradient(120deg,#070b18 0%,#0c1330 55%,#070b18 100%);border-radius:var(--radius-lg);
  padding:18px 24px;margin:22px 0 12px;box-shadow:var(--shadow-lg)}
.app-hero:before{content:"";position:absolute;right:-90px;top:-130px;width:340px;height:340px;border-radius:50%;
  background:radial-gradient(circle,rgba(79,70,229,.45),transparent 65%);pointer-events:none}
.app-hero>*{position:relative}
.app-hero-orb{width:48px;height:48px;border-radius:50%;flex:0 0 48px;background:var(--brand-orb);
  box-shadow:0 0 0 5px rgba(255,255,255,.07),inset 0 -3px 6px rgba(0,0,0,.22),inset 0 2px 3px rgba(255,255,255,.35)}
.app-hero-txt{flex:1;min-width:240px}
.app-hero-kicker{font-size:10.5px;font-weight:800;letter-spacing:.16em;text-transform:uppercase;color:#a5b4fc!important}
.app-hero-title{font-family:var(--font-display);font-size:25px;font-weight:800;letter-spacing:-.02em;
  color:#ffffff!important;line-height:1.2;margin-top:2px}
.app-hero p{margin:4px 0 0!important;font-size:13px;color:#cbd3e3!important;max-width:620px}
.app-hero-pasos{display:flex;gap:8px;flex-wrap:wrap}
.app-hero-pasos span{display:inline-flex;align-items:center;gap:7px;font-size:12px;font-weight:700;color:#ffffff!important;
  background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.14);border-radius:999px;padding:5px 12px 5px 5px}
.app-hero-pasos i{font-style:normal;width:20px;height:20px;border-radius:50%;background:#4f46e5;color:#ffffff!important;
  display:inline-grid;place-items:center;font-size:10.5px;font-weight:800}
/* Con un archivo abierto: una franja delgada (ver hero_app(compacto=True)). */
.app-hero.compacto{padding:9px 18px;margin:10px 0 8px;gap:12px;box-shadow:var(--shadow-md);
  background:linear-gradient(110deg,#0d1220 0%,#1a2140 40%,color-mix(in srgb,var(--vista,#4f46e5) 55%,#151a2e) 80%,#0d1220 100%);
  background-size:220% 100%;animation:hero-luz 14s ease-in-out infinite alternate}
@keyframes hero-luz{from{background-position:0% 50%}to{background-position:100% 50%}}
.app-hero.compacto .app-hero-kicker{color:color-mix(in srgb,var(--vista,#818cf8) 55%,#fff)!important}
.app-hero-orb{animation:orb-late 3.4s ease-in-out infinite}
@keyframes orb-late{0%,100%{box-shadow:0 0 0 5px rgba(255,255,255,.07),inset 0 -3px 6px rgba(0,0,0,.22),inset 0 2px 3px rgba(255,255,255,.35)}
  50%{box-shadow:0 0 0 9px rgba(255,255,255,.03),0 0 22px rgba(79,70,229,.55),inset 0 -3px 6px rgba(0,0,0,.22),inset 0 2px 3px rgba(255,255,255,.35)}}
.app-hero.compacto:before{width:200px;height:200px;top:-90px;right:-60px}
.app-hero.compacto .app-hero-orb{width:26px;height:26px;flex:0 0 26px}
.app-hero.compacto .app-hero-txt{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap}
.app-hero.compacto .app-hero-kicker{font-size:9.5px}
.app-hero.compacto .app-hero-title{font-size:17px;margin-top:0}

/* ===== Tarjeta «Analizando» + buscador (app.py, st.container key="app_contexto") =====
   Antes: una etiqueta suelta, el campo y una franja gris con todo el
   contexto en una línea. Ahora una tarjeta: qué tabla y métrica se
   analiza, fichas con registros/periodo/hoja, el estado (archivo completo
   en verde o vista filtrada en rojo, con su porcentaje) y el buscador. */
.st-key-app_contexto{position:relative;overflow:hidden;background:var(--panel);border:1px solid var(--line);
  border-radius:var(--radius-lg);padding:12px 18px 12px 22px;box-shadow:var(--shadow-md);gap:.5rem;margin-bottom:10px}
.st-key-app_contexto:before{content:"";position:absolute;left:0;top:0;bottom:0;width:5px;
  background:linear-gradient(180deg,var(--vista,#6366f1),color-mix(in srgb,var(--vista,#4f46e5) 45%,#7c3aed))}
.st-key-app_contexto:after{content:"";position:absolute;right:-80px;top:-120px;width:300px;height:300px;border-radius:50%;pointer-events:none;
  background:radial-gradient(circle,color-mix(in srgb,var(--vista,#4f46e5) 12%,transparent),transparent 65%)}
.ctx-top{display:flex;gap:18px;align-items:flex-start;justify-content:space-between;flex-wrap:wrap}
.ctx-main{flex:1;min-width:260px}
.ctx-kicker{font-size:10px;font-weight:800;letter-spacing:.14em;text-transform:uppercase;color:var(--vista-txt,var(--vista,var(--blue)))!important}
.ctx-titulo{font-family:var(--font-display);font-size:18px;font-weight:800;color:var(--text)!important;line-height:1.3;margin:2px 0 9px}
.ctx-fichas{display:flex;flex-wrap:wrap;gap:8px}
.ctx-ficha{display:inline-flex;align-items:baseline;gap:6px;background:var(--panel-2);border:1px solid var(--line-soft);
  border-radius:10px;padding:5px 11px;font-size:13px}
.ctx-ficha small{font-size:9.5px;font-weight:800;text-transform:uppercase;letter-spacing:.07em;color:var(--muted)!important}
/* Cada ficha con su color: métrica azul, registros morado, periodo verde azulado, hoja ámbar. */
.ctx-ficha{--f:#64748b;background:color-mix(in srgb,var(--f) 8%,var(--panel))!important;
  border-color:color-mix(in srgb,var(--f) 22%,transparent)!important;transition:transform .18s ease}
.ctx-ficha:hover{transform:translateY(-1px)}
.ctx-ficha:nth-child(1){--f:#2563eb}.ctx-ficha:nth-child(2){--f:#7c3aed}.ctx-ficha:nth-child(3){--f:#0d9488}.ctx-ficha:nth-child(4){--f:#d97706}
.ctx-ficha small{color:color-mix(in srgb,var(--f) 75%,var(--text))!important}
.ctx-ficha b{color:var(--text)!important;font-weight:750}
.ctx-estado{min-width:210px;background:var(--green-soft);border:1px solid color-mix(in srgb,var(--green) 30%,transparent);
  border-radius:12px;padding:9px 13px}
.ctx-estado b{font-size:13px;color:var(--green-strong)!important}
.ctx-estado.filtrado{background:var(--blue-soft);border-color:color-mix(in srgb,var(--blue) 30%,transparent)}
.ctx-estado.filtrado b{color:var(--blue-strong)!important}
.ctx-barra{height:6px;border-radius:999px;background:color-mix(in srgb,var(--text) 10%,transparent);margin:7px 0 4px;overflow:hidden}
.ctx-barra i{display:block;height:100%;border-radius:999px;background:var(--green)}
.ctx-estado.filtrado .ctx-barra i{background:var(--blue)}
.ctx-estado small{font-size:11.5px;color:var(--muted)!important}
.ctx-nota{font-size:12.5px;color:var(--muted)!important;margin-top:10px}
.ctx-nota.filtrado{color:var(--text)!important}
.ctx-nota b{color:var(--blue-strong)!important}

/* ===== Section headers: bold title with a quiet subtitle directly beneath =====
   Antes flotaba suelto sobre el fondo (sin caja) — con la foto detrás de
   TODA la app (no solo el header), un título de sección sin nada opaco
   detrás quedaba directo sobre la imagen. Caja sólida propia, más angosta
   que una tarjeta normal (menos padding vertical) porque es solo un
   título, no un bloque de contenido. */
.section-intro{display:flex;align-items:flex-start;justify-content:space-between;margin:22px 0 10px;flex-wrap:wrap;gap:8px;
  background:var(--card-solid);border:1px solid var(--line);border-radius:var(--radius-md);
  padding:11px 16px;box-shadow:var(--shadow-sm)}
.section-intro.compact{margin-top:22px}
.section-intro h2{margin:0;font-size:17px;font-weight:800;letter-spacing:-.01em;color:var(--text)}
.eyebrow{display:none}
.data-badge{font-size:10.5px;font-weight:700;color:var(--red);background:none;border:none;padding:0;box-shadow:none;text-transform:uppercase;letter-spacing:.05em}

/* ===== View banner: encabezado de vista (ui/components/section.py ::
   banner_header) — usado en Resumen ejecutivo, Georeferenciación,
   Asistente IA, Descripción, Comparativa, Varias hojas.

   ANTES tenía su propia foto (una de las 4 de assets/images/) con un velo
   oscuro y texto blanco fijo encima — un tercer sistema de imagen,
   redundante ahora que TODA la app ya tiene la foto general de fondo
   (stAppViewContainer) detrás. Pedido explícito: "quita la imagen que se
   sobrepone, solo deja el fondo" — banner_header() en Python SIGUE
   pasando `image=...` en cada llamada (no se tocó esa función, para no
   romper nada), pero acá se ignora a propósito: `background-image:none
   !important` le gana al `style="background-image:url(...)"` inline que
   ese Python todavía genera. El resultado es una caja sólida normal,
   igual que .section-intro/.hero — el texto vuelve a var(--text)/
   var(--muted) normales, ya no hace falta blanco fijo ni text-shadow
   porque ya no hay foto directamente detrás. */
.view-banner{position:relative;border-radius:var(--radius-lg);overflow:hidden;margin:4px 0 22px;
  height:112px;background-image:none!important;background:var(--card-solid);
  border:1px solid var(--line);animation:fadeUp .4s ease both;
  box-shadow:0 1px 2px rgba(20,26,43,.04),0 8px 20px rgba(20,26,43,.06),var(--glow-ring)}
.view-banner:before{content:"";position:absolute;inset:0;background:none}
.view-banner-content{position:relative;z-index:1;height:100%;display:flex;flex-direction:column;justify-content:center;padding:0 26px}
.view-banner h2{margin:0;font-size:21px;font-weight:800;letter-spacing:-.01em;color:var(--text);text-shadow:none}
.view-banner p{margin:5px 0 0;font-size:12px;color:var(--muted);max-width:600px;line-height:1.5;text-shadow:none}
@media(max-width:900px){.view-banner{height:130px}.view-banner-content{justify-content:flex-end;padding:0 18px 14px}}

/* ===== ui/home.py — st.container(key="home_hero_band"): agrupaba el hero
   de bienvenida + la fila de 4 tarjetas "Qué se cargó" bajo su PROPIA foto
   (ciudad_red.jpg), aparte de la foto general de toda la app. Pedido
   explícito: "quita toda imagen de la parte analítica, deja solo el
   fondo". Ya no hace falta ningún tratamiento especial acá: el hero()
   de adentro lleva band=True → ya es una caja sólida propia
   (.hero-band, ver arriba) y "Qué se cargó" ya es una caja sólida por
   default (.section-intro, ver arriba) — este contenedor vuelve a ser
   un simple agrupador sin fondo ni padding extra, el fondo general
   (foto tenue + velo) se ve en los huecos como en el resto de la app. */

/* ===== KPI scorecards: light glassmorphism — frosted glass, not flat white =====
   clamp(mínimo, preferido-en-vw, máximo): el mínimo es EXACTAMENTE el
   valor fijo que ya tenía cada propiedad (así en pantallas normales/chicas

/* ===== KPI scorecards: light glassmorphism — frosted glass, not flat white =====
   clamp(mínimo, preferido-en-vw, máximo): el mínimo es EXACTAMENTE el
   valor fijo que ya tenía cada propiedad (así en pantallas normales/chicas
   no cambia nada), el máximo es un tope razonable — entre ambos, crece de
   forma continua con el ancho de la ventana en vez de quedarse siempre en
   el mismo tamaño chico aunque sobre media pantalla vacía alrededor. */
/* Compactadas a pedido: menos aire, mismo número grande. El padding y el
   alto mínimo bajaron bastante (antes hasta 132px de alto en pantallas
   grandes; ahora tope de 84px) — el tamaño del NÚMERO (.kpi-value) no se
   tocó, sigue creciendo igual con la pantalla, así que la tarjeta se ve
   más chica pero la cifra sigue siendo lo más grande que hay en ella. */
.kpi-card{position:relative;background:var(--card-solid);border:1px solid var(--line);border-left:4px solid var(--blue);
  border-radius:12px;padding:clamp(9px,.6vw,14px) clamp(12px,.85vw,18px) clamp(9px,.6vw,14px) clamp(14px,.95vw,20px);
  min-height:clamp(64px,4.5vw,84px);animation:fadeUp .4s ease both;
  box-shadow:0 1px 2px rgba(20,26,43,.04),0 8px 20px rgba(20,26,43,.055),var(--glow-ring);
  transition:transform .18s ease,box-shadow .18s ease,border-color .18s ease}
.kpi-card:hover{transform:translateY(-3px);box-shadow:0 14px 28px rgba(20,26,43,.09),var(--glow-ring)}
.kpi-label{display:block;font-size:clamp(10.5px,.75vw,13px);color:var(--muted);letter-spacing:.02em;font-weight:700;text-transform:uppercase}
.kpi-value{font-size:clamp(22px,1.65vw,34px);font-weight:800;letter-spacing:-.01em;margin-top:4px;color:var(--text);font-variant-numeric:tabular-nums;font-family:'Sora','Inter',sans-serif}
.kpi-card.negative .kpi-value{color:var(--red)}
.kpi-card.positive .kpi-value{color:var(--green)}
/* "Líder · X" (quién encabeza una categoría) es un tipo de dato distinto a
   un total/promedio — antes se veía IGUAL a cualquier otra tarjeta (mismo
   borde rojo, mismo texto negro), lo que hacía fácil confundir "esta es la
   tarjeta que destaca a alguien" con "esta es solo una cifra más". Color
   propio (morado, un tono ya definido en el tema pero sin uso hasta ahora)
   para que se distinga de un vistazo. */
.kpi-card.leader{border-left-color:var(--purple)}
.kpi-card.leader .kpi-value{color:var(--purple)}
.kpi-delta{font-size:clamp(10.5px,.75vw,13px);margin-top:5px;font-weight:700}
.kpi-delta.positive{color:var(--green-strong)}.kpi-delta.negative{color:var(--red)}.kpi-delta.neutral{color:var(--muted)}

/* ===== Decision strips / trend lines ===== */
.decision-strip{margin:10px 0 16px;padding:12px 15px;border:1px solid var(--line);border-radius:var(--radius-sm);background:var(--panel);color:var(--text);box-shadow:var(--shadow-sm);font-size:13px}
.decision-strip.positive{border-left:4px solid var(--green);background:var(--green-soft)}
.decision-strip.negative{border-left:4px solid var(--red);background:var(--red-soft)}
.decision-dot{display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--blue);margin-right:8px}

/* ===== Insight / finding cards ===== */
.insight-card{display:flex;gap:12px;align-items:flex-start;border:1px solid var(--line);border-radius:var(--radius-md);
  padding:clamp(15px,1.1vw,24px);margin:4px 0 8px;background:var(--card-solid);animation:fadeUp .4s ease both;
  min-height:clamp(88px,6.5vw,124px);box-shadow:0 1px 2px rgba(20,26,43,.04),0 8px 20px rgba(20,26,43,.055),var(--glow-ring);
  transition:transform .18s ease,box-shadow .18s ease}
.insight-card:hover{transform:translateY(-2px);box-shadow:0 14px 28px rgba(20,26,43,.09),var(--glow-ring)}
.insight-card.positive{border-left:4px solid var(--green)}
.insight-card.warning{border-left:4px solid var(--amber)}
.insight-card.info{border-left:4px solid var(--blue)}
.insight-icon{width:28px;height:28px;flex:0 0 28px;border-radius:50%;display:flex;align-items:center;justify-content:center;background:var(--panel-3);color:var(--muted);font-weight:800}
.insight-title{font-size:clamp(10px,.7vw,12px);color:var(--soft);text-transform:uppercase;letter-spacing:.09em;margin-bottom:5px;font-weight:800}
.insight-text{font-size:clamp(13px,.95vw,16px);line-height:1.45;color:var(--text)}
.insight-text.secondary{color:var(--muted)}
.insight-card small{display:block;color:var(--soft);margin-top:6px}
.insight-body{flex:1}
.insight-label{font-size:9px;text-transform:uppercase;letter-spacing:.09em;color:var(--soft);font-weight:800;margin-top:7px}
.insight-action{margin-top:9px;padding:9px 10px;background:var(--panel-2);border:1px solid var(--line);border-radius:var(--radius-sm);color:var(--text);font-size:12px;line-height:1.45}

/* ===== Decision panel / action rows ===== */
.decision-panel{margin:14px 0 8px;padding:13px 15px;background:var(--panel-2);border:1px solid var(--line);border-radius:var(--radius-md)}
.decision-panel-title{font-weight:800;color:var(--text);font-size:13px}
.decision-panel-subtitle{font-size:11.5px;color:var(--muted);margin-top:3px}
.action-row{display:flex;gap:11px;align-items:flex-start;padding:10px 12px;border-bottom:1px solid var(--line-soft);font-size:12.5px;line-height:1.5}
.action-number{width:24px;height:24px;border-radius:7px;background:var(--blue-soft);color:var(--blue-strong);display:flex;align-items:center;justify-content:center;font-weight:800;flex:0 0 24px}
.action-row b{color:var(--text)}

/* ===== Chart shells ===== */
.chart-reading{margin:0 3px 10px;padding:9px 11px;border-radius:var(--radius-sm);background:var(--panel-2);border:1px solid var(--line);color:var(--muted);font-size:11.5px;line-height:1.45}
/* Estado vacío ("no hay datos suficientes para este gráfico") — antes era
   un st.info() genérico, la misma caja azul/gris para cualquier mensaje
   informativo. El borde punteado + ícono lo distingue de un aviso real
   (algo que SÍ pasó) de "acá simplemente no hay nada que mostrar todavía". */
.empty-state{display:flex;align-items:center;gap:11px;padding:16px 18px;margin:6px 0;
  border:1px dashed var(--line);border-radius:var(--radius-md);background:var(--panel-2);
  color:var(--muted);font-size:12.5px;line-height:1.5}
.empty-state .empty-icon{font-size:19px;flex:0 0 auto;opacity:.55}
.chart-card{background:var(--card-solid);animation:fadeUp .4s ease both;
  border:1px solid var(--line);border-radius:var(--radius-lg);padding:clamp(15px,1.1vw,24px) clamp(17px,1.25vw,26px) clamp(8px,.6vw,14px);margin:6px 0 16px;
  box-shadow:0 1px 2px rgba(20,26,43,.04),0 8px 22px rgba(20,26,43,.06),var(--glow-ring);overflow:hidden;
  transition:transform .18s ease,box-shadow .18s ease,border-color .18s ease}
.chart-card:hover{box-shadow:0 14px 28px rgba(20,26,43,.09),var(--glow-ring);border-color:rgba(79,70,229,.18)}
.chart-card:before{content:"";display:block;width:26px;height:3px;border-radius:3px;background:linear-gradient(90deg,var(--blue),var(--teal));margin:0 0 10px 2px}
.chart-head{display:flex;justify-content:space-between;align-items:flex-start;padding:2px 3px 0}
.chart-title{font-size:clamp(15px,1.05vw,19px);letter-spacing:-.01em;font-weight:750;color:var(--text)}
.chart-subtitle{font-size:clamp(11px,.8vw,13px);color:var(--muted);margin-top:3px}
/* El gráfico de Plotly (paper_bgcolor/plot_bgcolor transparentes a
   propósito en visualization/charts.py, para mezclarse con lo que sea
   que esté detrás) NUNCA vivió realmente DENTRO de la caja del
   encabezado (.chart-card/.pbi-visual): chart_card() abre el <div> con
   un st.markdown() y lo cierra con OTRO st.markdown() aparte, con
   st.plotly_chart() en medio — Streamlit renderiza cada uno como su
   propio nodo independiente, así que ese <div> nunca envuelve de verdad
   al gráfico (el navegador lo autocierra en el momento). Antes eso no
   se notaba porque detrás solo había blanco/negro liso, igual que el
   fondo de la propia página — ahora que hay una foto de fondo en toda
   la app, el hueco quedaba expuesto: el título en su caja se leía bien,
   pero el gráfico de abajo flotaba directo sobre la imagen.

   Como no se puede envolver el gráfico en el mismo <div> sin reescribir
   chart_card() (y las otras 5 vistas que llaman a st.plotly_chart()
   directo, sin ninguna tarjeta encima — catalog.py, comparison.py x2,
   georeferencing.py, practical.py — mismo problema ahí, arreglado igual
   con esta única regla), la solución que sí es solo CSS: el propio
   contenedor del gráfico se convierte en su caja sólida, separada de la
   del título por un espacio chico en vez de fingir ser una sola pieza. */
/* Sin relleno vertical: Streamlit le fija al contenedor el alto exacto de la
   figura (p. ej. 360 px) y los 14 px de relleno se los quitaba al gráfico, que
   se salía por abajo: las fechas del eje x quedaban cortadas por la mitad en
   todo el panel. El aire de arriba y abajo ya lo dan los márgenes de la figura.
   (Con height:auto el gráfico crecía sin límite y salía recortado.) */
.stPlotlyChart{
  margin:8px 0 10px;background:var(--card-solid);
  border:1px solid var(--line);border-radius:var(--radius-lg);
  padding:0 12px;
  box-shadow:0 1px 2px rgba(20,26,43,.04),0 8px 20px rgba(20,26,43,.055);
}

/* ===== Tabs =====
   BUG RAÍZ encontrado con un navegador real (Playwright + Edge del
   sistema — no había podido probarlo hasta ahora): todo este bloque
   apuntaba a `[data-baseweb="tab-list"]`/`[data-baseweb="tab"]`, atributos
   que YA NO EXISTEN en el DOM de esta versión de Streamlit (1.50 —
   confirmado inspeccionando la página real). Streamlit ahora renderiza
   las pestañas con `[role="tablist"]` y `[data-testid="stTab"]` (con
   `role="tab"`), sin ningún `data-baseweb`. Todas las reglas de abajo
   NUNCA hicieron match — ni una sola vez — así que la pestaña activa se
   veía bien solo porque `[aria-selected="true"]` SÍ es un atributo real
   (no depende de data-baseweb), pero las inactivas dependían 100% de
   selectores muertos: fondo transparente de fábrica + el color de texto
   por defecto de React, nunca `var(--muted)`. Esto explica por qué el
   `!important` "no funcionaba" en las últimas 3 rondas: no es que
   perdiera la pelea de especificidad, es que el selector nunca
   coincidía con nada.

   Las pestañas ANIDADAS (dentro de otra pestaña, p. ej. las internas de
   Descripción) tienen su propio bloque más abajo (".stTabs .stTabs"), sin
   tocar.

   Rediseño pedido explícitamente: fila limpia, sin píldora contenedora,
   texto directo sobre la foto — pero con un respaldo real, no solo
   text-shadow. Ya se probó (con las pestañas Y con el hero) que un
   text-shadow solo no alcanza contra esta foto en particular: tiene
   zonas muy brillantes/detalladas donde cualquier sombra se pierde. Acá
   sí hay margen para hacerlo con texto suelto porque cada pestaña
   INACTIVA lleva su propio fondo casi imperceptible (rgba(10,8,10,.28) —
   "muy leve", tal como se pidió) — un respaldo real, constante, que no
   depende de qué parte de la foto le toque detrás a cada pestaña. Fijo
   (no var(--...)) a propósito, igual que .hero-band: esta franja se ve
   igual de oscura en Claro y en Oscuro (la foto domina en los dos), así
   que un solo valor sirve para ambos temas sin duplicar la regla. */
.stTabs [role="tablist"]{gap:8px;background:transparent!important;border:none!important;
  border-bottom:1px solid rgba(255,255,255,.16);padding:4px 2px 10px;box-shadow:none!important;overflow-x:auto}
.stTabs [data-testid="stTab"]{height:38px;border-radius:999px;padding:0 16px;color:rgba(255,255,255,.88)!important;font-weight:700!important;font-size:13.5px;
  text-shadow:0 1px 4px rgba(0,0,0,.55);
  transition:background .15s ease,color .15s ease,transform .15s ease;
  background:rgba(10,8,10,.28);border:1px solid transparent}
/* El color no se deja solo en `inherit` sobre <p> — se repite explícito en
   TODOS los descendientes (`*`), porque no hay forma de confirmar en este
   entorno qué elemento exacto envuelve el texto en cada versión de
   Streamlit, y un solo selector que no acierte deja el texto invisible sin
   ningún aviso. Esto es más ancho de lo estrictamente necesario a
   propósito — mejor una regla de más que un texto ilegible. */
.stTabs [data-testid="stTab"],.stTabs [data-testid="stTab"] *{color:rgba(255,255,255,.88)!important;font-weight:700!important}
.stTabs [data-testid="stTab"]:hover{background:rgba(255,255,255,.16);transform:translateY(-1px)}
.stTabs [data-testid="stTab"]:hover,.stTabs [data-testid="stTab"]:hover *{color:#ffffff!important}
/* Pestaña seleccionada: no es un rectángulo rojo plano — el radial-gradient
   agrega un brillo/reflejo (como una píldora con volumen, no un color
   sólido) encima del degradado de marca, más el mismo --glow-ring que ya
   usan las tarjetas y los botones, para que se sienta parte del mismo
   lenguaje visual en vez de un elemento aparte. */
.stTabs [aria-selected="true"]{
  background:
    radial-gradient(circle at 28% 22%,rgba(255,255,255,.4),transparent 55%),
    linear-gradient(180deg,#6366f1,#4f46e5)!important;
  border-color:transparent!important;color:#ffffff!important;
  box-shadow:0 4px 14px rgba(79,70,229,.35),var(--glow-ring)!important;
  transform:translateY(-1px);
}
.stTabs [aria-selected="true"]:hover{box-shadow:0 6px 18px rgba(79,70,229,.4),var(--glow-ring)!important}
.stTabs [aria-selected="true"],.stTabs [aria-selected="true"] *{color:#ffffff!important;font-weight:800!important}

/* ===== Barra de vistas (ui/layouts/tabs.barra_de_vistas) =====
   Reemplaza la fila de 11-16 pestañas. Queda fija arriba al bajar por una
   vista larga, para cambiar de vista sin volver al principio. Cada vista
   es un botón y la activa es un botón primario —la píldora roja—; el resto
   de herramientas está en «➕ Más». Fondo
   de panel y texto var(--text): legible en Claro y en Oscuro, a diferencia
   de las píldoras translúcidas con texto blanco de la fila anterior, que
   sobre fondo blanco casi no se leían. */
/* Lo fijo es el envoltorio que Streamlit pone alrededor del contenedor: la
   barra sola no puede quedar pegada porque ese envoltorio mide lo mismo que
   ella, y un elemento sticky no sale de su padre. */
[data-testid="stLayoutWrapper"]:has(> .st-key-nav_barra){position:sticky;top:3.75rem;z-index:990}
/* Barra de vistas con el color de cada sección (--c, ver ui/layouts/tabs.py y
   ui/components/colores.py). Vidrio esmerilado, una línea de color abajo que
   cambia con la sección abierta, pestañas que se tiñen al pasar el cursor y
   la activa en un degradado de su color con brillo. */
.st-key-nav_barra{position:relative;background:color-mix(in srgb,var(--panel) 86%,transparent);
  backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px);border:1px solid var(--line);
  border-radius:20px;padding:7px 9px;box-shadow:var(--shadow-md),0 10px 30px color-mix(in srgb,var(--vista,var(--blue)) 10%,transparent);margin:4px 0 16px}
.st-key-nav_barra::after{content:"";position:absolute;left:18px;right:18px;bottom:-1px;height:2px;border-radius:2px;
  background:linear-gradient(90deg,transparent,var(--vista,var(--blue)),transparent);opacity:.8}
.st-key-nav_barra{flex-wrap:wrap!important;row-gap:5px!important;column-gap:3px!important}
.st-key-nav_barra>[data-testid="stElementContainer"],.st-key-nav_barra>div{flex:0 0 auto!important;width:auto!important}
.st-key-nav_barra .stButton button{position:relative;min-height:38px;padding:0 14px;border-radius:13px!important;
  border:1px solid transparent!important;background:transparent!important;color:var(--text)!important;
  font-weight:650;font-size:13px;box-shadow:none!important;white-space:nowrap;
  transition:background .2s ease,color .2s ease,transform .2s ease,box-shadow .2s ease!important}
.st-key-nav_barra .stButton button p{color:inherit!important;font-weight:inherit!important;font-size:13px!important}
.st-key-nav_barra .stButton button:hover{background:color-mix(in srgb,var(--c,var(--blue)) 11%,transparent)!important;
  color:var(--c,var(--blue))!important;transform:translateY(-1px)}
.st-key-nav_barra .stButton button[kind="primary"]{
  background:radial-gradient(circle at 25% 20%,rgba(255,255,255,.38),transparent 55%),
    linear-gradient(135deg,color-mix(in srgb,var(--c,var(--blue)) 78%,#fff),var(--c,var(--blue)))!important;
  color:#fff!important;font-weight:800!important;
  box-shadow:0 6px 18px color-mix(in srgb,var(--c,var(--blue)) 42%,transparent),inset 0 1px 0 rgba(255,255,255,.3)!important;
  animation:nav-entra .35s cubic-bezier(.2,.8,.2,1) both}
@keyframes nav-entra{from{transform:scale(.92);opacity:.6}to{transform:none;opacity:1}}
.st-key-nav_barra .stButton button[kind="primary"] p{color:#fff!important}
.st-key-nav_barra [data-testid="stPopover"]{margin-left:auto}
.st-key-nav_barra [data-testid="stPopover"] button{border-radius:13px!important;min-height:38px;font-weight:700;
  border:1px dashed color-mix(in srgb,var(--text) 22%,transparent)!important;background:var(--panel-2)!important;color:var(--text)!important;
  box-shadow:none!important;padding:0 16px}
.st-key-nav_barra [data-testid="stPopover"] button p{color:var(--text)!important;font-size:13px!important}
/* El menú «Más»: cada herramienta como una ficha con su color. */
[data-testid="stPopoverBody"]{background:var(--panel)!important;color:var(--text)!important;border:1px solid var(--line)!important;border-radius:18px!important;padding:10px!important;box-shadow:0 24px 60px rgba(15,20,40,.22)!important}
[data-testid="stPopoverBody"] .stButton>button{justify-content:flex-start;text-align:left;border-radius:12px!important;
  border:1px solid var(--line)!important;border-left:4px solid var(--c,var(--blue))!important;background:var(--panel)!important;
  color:var(--text)!important;min-height:42px;transition:background .18s ease,transform .18s ease!important}
[data-testid="stPopoverBody"] .stButton>button p{color:inherit!important}
[data-testid="stPopoverBody"] .stButton>button>div{justify-content:flex-start!important;width:100%}
[data-testid="stPopoverBody"] .stButton>button:hover{background:color-mix(in srgb,var(--c,var(--blue)) 10%,var(--panel))!important;
  transform:translateX(3px)}
[data-testid="stPopoverBody"] .stButton>button[kind="primary"]{background:linear-gradient(135deg,color-mix(in srgb,var(--c,var(--blue)) 78%,#fff),var(--c,var(--blue)))!important;
  color:#fff!important;box-shadow:0 6px 16px color-mix(in srgb,var(--c,var(--blue)) 35%,transparent)!important}
[data-testid="stPopoverBody"] .stButton>button[kind="primary"] p{color:#fff!important}

/* Pestañas anidadas (una barra de pestañas que vive DENTRO de otra, p. ej.
   las pestañas internas de ui/dashboard.py — "📊 Visión general/🔍
   Diagnóstico/🌍 Geografía/🔗 Relaciones y detalle" — dentro de la pestaña
   "Descripción" de la fila principal) se ven más livianas que la barra de
   nivel superior — con el mismo estilo (píldora rellena + gradiente rojo)
   en los dos niveles, dos filas de pestañas apiladas se veían como dos
   elecciones de igual peso y no quedaba claro cuál era la sección y cuál
   la página dentro de ella. El selector ".stTabs .stTabs" alcanza
   cualquier nivel anidado sin tocar el Python de grouped_nav()/
   named_tabs() — es "una barra de pestañas dentro de otra", pase lo que
   pase cuántos niveles haya. La fila principal ya no tiene un segundo
   nivel propio (grouped_nav() ahora aplana sus grupos en una sola fila),
   pero esta regla se queda: sigue aplicando a cualquier vista que anide
   sus propias pestañas internamente. */
/* Fondo transparent original: pensaba que estas pestañas SIEMPRE vivían
   sobre fondo normal del tema, nunca sobre foto — eso dejó de ser cierto
   en cuanto .block-container pasó a transparent!important en TODA vista,
   no solo en el header (ver arriba). Pasa a var(--card-solid), sólido,
   para no quedar flotando sobre la imagen igual que cualquier otra caja
   de texto — sigue siendo más liviana que la barra de nivel superior
   (sin píldora, solo el subrayado inferior) para que se note la
   jerarquía entre las dos filas. */
.stTabs .stTabs [role="tablist"]{
  background:var(--card-solid)!important;border:1px solid var(--line-soft);box-shadow:var(--shadow-sm);border-radius:var(--radius-sm);
  padding:2px 8px 0;gap:20px;border-bottom:1px solid var(--line);
}
.stTabs .stTabs [data-testid="stTab"]{height:34px;padding:0 2px;border-radius:0;font-size:12.5px;font-weight:650;text-shadow:none}
/* Estas viven sobre la caja sólida de arriba (ya no sobre la foto
   directamente) — recuperan var(--muted)/sin sombra de texto por encima
   del texto claro fijo que la regla de nivel superior les habría
   heredado. Doble ".stTabs" pesa más que uno solo, así que esto gana sin
   necesitar tocar la regla de arriba. */
.stTabs .stTabs [data-testid="stTab"],.stTabs .stTabs [data-testid="stTab"] *{color:var(--muted)!important;font-weight:650!important;text-shadow:none}
.stTabs .stTabs [data-testid="stTab"]:hover,.stTabs .stTabs [data-testid="stTab"]:hover *{background:transparent;color:var(--blue-strong)!important}
.stTabs .stTabs [aria-selected="true"]{
  background:transparent!important;box-shadow:none!important;
  border-bottom:2px solid var(--blue)!important;
}
.stTabs .stTabs [aria-selected="true"],.stTabs .stTabs [aria-selected="true"] *{color:var(--text)!important;font-weight:800!important}

/* ===== Buttons: quiet by default, only primary CTAs carry visual weight.
   Border uses --soft (not the fainter --line used for dividers/cards) so a
   secondary button always reads as a button against its own panel-colored
   background, in both themes — not just on hover. Every button now has a
   little real depth at rest (a soft shadow, not "box-shadow:none" like
   before) plus a lift-on-hover/press-on-active motion — the same
   language the KPI/chart cards already use (--glow-ring), so a button
   doesn't feel like a flatter, older element sitting next to them. */
.stButton>button,[data-testid="stDownloadButton"] button,[data-testid="stFormSubmitButton"] button{
  min-height:40px;padding:0 18px;background:var(--panel);color:var(--muted);
  border:1px solid var(--soft);border-radius:11px;font-weight:650;font-size:13.5px;
  box-shadow:0 1px 2px rgba(20,26,43,.05),0 2px 6px rgba(20,26,43,.04);
  transition:border-color .12s ease,color .12s ease,background .12s ease,transform .12s ease,box-shadow .12s ease;
}
.stButton>button:hover,[data-testid="stDownloadButton"] button:hover,[data-testid="stFormSubmitButton"] button:hover{
  border-color:var(--blue);color:var(--blue-strong);background:var(--blue-soft);
  transform:translateY(-1px);box-shadow:0 6px 14px rgba(20,26,43,.09),var(--glow-ring);
}
.stButton>button:active,[data-testid="stDownloadButton"] button:active{transform:translateY(0) scale(.98)}
/* Pressed state for the plain/secondary and form-submit buttons — explicit
   (not just inherited via :hover) so a touch tap without a hover state
   still shows a clear "this was clicked" color, not just the scale. The
   download button keeps its own hover-driven solid-blue treatment below,
   so it's excluded here to avoid the click briefly dimming it back to the
   soft tint. */
.stButton>button:active,[data-testid="stFormSubmitButton"] button:active{
  border-color:var(--blue);color:var(--blue-strong);background:var(--blue-soft);
}
button[kind="primary"],[data-testid="stDownloadButton"] button[kind="primary"]{
  background:linear-gradient(180deg,#6366f1,#4f46e5)!important;border-color:#4f46e5!important;color:#fff!important;
  font-weight:750!important;box-shadow:0 4px 12px rgba(79,70,229,.25),var(--glow-ring)!important;
  transition:transform .12s ease,box-shadow .12s ease,background .12s ease!important;
}
button[kind="primary"]:hover,[data-testid="stDownloadButton"] button[kind="primary"]:hover{
  background:linear-gradient(180deg,#7c74f6,#4f46e5)!important;color:#fff!important;
  transform:translateY(-1px);box-shadow:0 8px 20px rgba(79,70,229,.32),var(--glow-ring)!important;
}
button[kind="primary"]:active,[data-testid="stDownloadButton"] button[kind="primary"]:active{transform:translateY(0) scale(.98)!important}
/* Secondary/download buttons that are still an important action (exports)
   get a subtle brand-tinted outline so they read as "do this" without
   competing with the one true primary action on screen. */
[data-testid="stDownloadButton"] button{border-color:var(--blue);color:var(--blue-strong);background:var(--blue-soft);box-shadow:0 1px 2px rgba(20,26,43,.05),0 2px 8px rgba(79,70,229,.1)}
[data-testid="stDownloadButton"] button:hover{background:var(--blue);color:#fff;border-color:var(--blue);transform:translateY(-1px);box-shadow:0 6px 16px rgba(79,70,229,.22),var(--glow-ring)}
section[data-testid="stSidebar"] [data-testid="stDownloadButton"] button{background:var(--sidebar-panel);color:var(--blue);border-color:rgba(79,70,229,.4)}
section[data-testid="stSidebar"] [data-testid="stDownloadButton"] button:hover{background:rgba(79,70,229,.18);color:var(--sidebar-text-strong);transform:translateY(-1px)}

/* ===== Native inputs: keep readable on a light surface, with a real visible border ===== */
input,textarea{color:var(--text)!important;background:var(--panel)!important;border:1px solid var(--line)!important;transition:border-color .15s ease,box-shadow .15s ease}
input:focus,textarea:focus{border-color:rgba(79,70,229,.45)!important;box-shadow:0 0 0 3px rgba(79,70,229,.08)!important}
input::placeholder,textarea::placeholder{color:var(--soft)!important;opacity:1!important}
[data-baseweb="select"]>div{background:var(--panel)!important;border:1px solid var(--line)!important;color:var(--text)!important;border-radius:9px!important}
[data-baseweb="select"] *{color:var(--text)!important}
/* El desplegable de opciones (selectbox/multiselect) se abre en un
   "portal": React lo saca del árbol normal del documento y lo cuelga
   aparte (típicamente de <body>), así que NO es descendiente de
   [data-baseweb="select"] ni de section[data-testid="stSidebar"] aunque
   visualmente aparezca pegado a ellos — las reglas de arriba (y las del
   sidebar, más abajo) nunca lo alcanzan. Necesita sus propias reglas
   globales, cubriendo varios nombres de contenedor porque BaseWeb no usa
   siempre el mismo atributo para la lista de opciones entre versiones —
   y `!important` en cada uno, porque BaseWeb trae su propio tema por
   defecto (claro) con el peso suficiente para ganarle a una regla sin él;
   sin esto, el desplegable se queda con su blanco de fábrica encima de
   una app en Modo Oscuro, con texto que casi no se distingue. */
[data-baseweb="popover"],[data-baseweb="menu"],ul[role="listbox"]{background:var(--panel)!important;border:1px solid var(--line)!important;box-shadow:var(--shadow-md)!important}
[data-baseweb="popover"] *,[data-baseweb="menu"] *,ul[role="listbox"] *{color:var(--text)!important;background:transparent!important}
[data-baseweb="menu"] li:hover,li[role="option"]:hover{background:var(--panel-2)!important}
.stMultiSelect [data-baseweb="tag"]{background:var(--blue-soft)!important}
.stMultiSelect [data-baseweb="tag"] span{color:var(--blue-strong)!important}
label,p,li,span,div{scrollbar-color:#c7cedb #eef1f6}
[data-testid="stMarkdownContainer"] p,[data-testid="stMarkdownContainer"] li{color:inherit}
[data-testid="stFileUploaderDropzone"]{background:var(--panel-2)!important;border:1px dashed var(--line)!important;border-radius:var(--radius-md)!important}
[data-testid="stMain"] [data-testid="stFileUploaderDropzone"] button{background:var(--panel)!important;border:1px solid var(--line)!important;color:var(--text)!important}
[data-testid="stMain"] [data-testid="stFileUploaderDropzone"] button *,[data-testid="stMain"] [data-testid="stFileUploaderDropzoneInstructions"] *{color:var(--text)!important}
.stFileUploader label{color:var(--text)!important}
.stFileUploader small{color:var(--muted)!important}

/* ===== Expanders: the main progressive-disclosure mechanism ===== */
[data-testid="stExpander"]{background:var(--panel)!important;border:1px solid var(--line)!important;border-radius:var(--radius-md)!important;box-shadow:var(--shadow-sm)!important;margin-bottom:10px}
.streamlit-expanderHeader,[data-testid="stExpander"] summary{color:var(--text)!important;background:var(--panel)!important;font-weight:750!important;border-radius:var(--radius-md)!important}
[data-testid="stExpander"] summary:hover{color:var(--blue)!important}
[data-testid="stExpander"] summary svg{color:var(--blue)!important}

[data-testid="stAlert"]{background:var(--panel)!important;color:var(--text)!important;border:1px solid var(--line)!important;border-radius:var(--radius-sm)!important}
/* Los caption (textos auxiliares chicos — "X registros analizados", avisos
   cortos) no tenían fondo propio, solo color de texto: quedaban sueltos
   sobre la foto igual que cualquier otro texto. Caja mínima, no una
   tarjeta completa — son una línea de texto secundario, no un bloque de
   contenido. */
.stCaption,[data-testid="stCaptionContainer"]{color:var(--muted)!important;background:var(--card-solid);
  border:1px solid var(--line-soft);border-radius:var(--radius-sm);padding:4px 10px;display:inline-block}
/* stDataFrame ya traía borde/radio pero nunca un fondo propio explícito —
   dependía de que la tabla nativa de Streamlit trajera el suyo. Se fuerza
   opaco (--card-solid) para no depender de eso. */
.stDataFrame,[data-testid="stDataFrame"]{background:var(--card-solid)!important;border:1px solid var(--line);border-radius:var(--radius-md);box-shadow:var(--shadow-sm);overflow:hidden}
/* st.metric con la misma cara que las tarjetas del panel (ui/web/parte.css
   .pd-kpi): franja de acento arriba, cifra en la letra de títulos, el cambio
   en una píldora y una leve elevación al pasar el cursor. Antes eran cajas
   planas con texto suelto (Georreferenciación, Calidad, Canales clásico…). */
[data-testid="stMetric"]{position:relative;overflow:hidden;background:var(--panel);border:1px solid var(--line);border-radius:16px;
  padding:16px 18px 14px;box-shadow:var(--shadow-md);animation:fadeUp .45s ease both;transition:transform .2s ease,box-shadow .2s ease}
[data-testid="stMetric"]::before{content:"";position:absolute;left:0;right:0;top:0;height:3px;
  background:linear-gradient(90deg,var(--vista,var(--blue)),color-mix(in srgb,var(--vista,var(--blue)) 25%,transparent))}
[data-testid="stMetric"]:hover{transform:translateY(-2px);box-shadow:var(--shadow-lg)}
[data-testid="stMetricLabel"],[data-testid="stMetricLabel"] p{color:var(--muted)!important;font-size:11.5px!important;font-weight:700!important;
  letter-spacing:.02em}
[data-testid="stMetricValue"]{color:var(--text)!important;font-family:var(--font-display)!important;font-size:26px!important;
  font-weight:800!important;font-variant-numeric:tabular-nums;line-height:1.2!important}
[data-testid="stMetricDelta"]{display:inline-flex!important;width:auto!important;padding:2px 9px!important;border-radius:999px;
  font-size:12px!important;font-weight:700!important;background:var(--panel-2)}
[data-testid="stMetricDelta"] svg{width:14px;height:14px}

/* ===== Executive / alerts / why-changed / factors ===== */
.executive-card{padding:clamp(19px,1.4vw,30px) clamp(21px,1.5vw,32px);border:1px solid var(--line);border-radius:var(--radius-lg);background:var(--panel);box-shadow:var(--shadow-md),var(--glow-ring);border-left:5px solid var(--blue);margin:4px 0 10px;animation:fadeUp .4s ease both}
.executive-card.positive{border-left-color:var(--green)}
.executive-card.negative{border-left-color:var(--red)}
.executive-status{font-size:10px;text-transform:uppercase;letter-spacing:.11em;font-weight:800;color:var(--soft)}
.executive-headline{font-size:clamp(21px,1.55vw,30px);font-weight:800;color:var(--text);margin-top:6px}
.executive-detail{font-size:clamp(12.5px,.9vw,15px);color:var(--muted);margin-top:7px;line-height:1.5}
.mini-list{padding:9px 12px;background:var(--panel-2);border:1px solid var(--line);border-radius:var(--radius-sm);color:var(--text);font-weight:700}
.mini-positive,.mini-warning{margin-top:6px;padding:9px 11px;border-radius:var(--radius-sm);font-size:12.5px}
.mini-positive{color:var(--green-strong);background:var(--green-soft);border-left:3px solid var(--green)}
.mini-warning{color:var(--amber-strong);background:var(--amber-soft);border-left:3px solid var(--amber)}
/* Evidencia de la alerta: los nombres concretos con su cifra. Es lo que
   convierte "164 atípicos" en algo sobre lo que se puede decidir, así que
   se lee como una lista corta y no como más texto corrido. */
.evidence-list{display:flex;flex-direction:column;gap:3px;margin-top:8px;padding:8px 10px;background:var(--panel-2);border:1px solid var(--line);border-radius:var(--radius-sm)}
.evidence-row{display:flex;align-items:baseline;gap:8px;font-size:12px;line-height:1.35}
.evidence-row .evidence-name{font-weight:700;color:var(--text);flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.evidence-row .evidence-value{font-weight:700;color:var(--text);font-variant-numeric:tabular-nums;white-space:nowrap}
.evidence-row .evidence-detail{color:var(--soft);white-space:nowrap}
.insight-card .evidence-list{margin-top:9px}
/* Hallazgo accionable (.finding-card, ver ui/components/cards.py). Sustituye
   al .alert-row de "Qué revisar primero": mismo contenido, pero el nivel es
   una píldora junto al título en vez de una columna a la izquierda, y las
   dos lecturas (qué significa / qué hacer) van en rejilla lado a lado en
   lugar de dos párrafos apilados. Con 4 o 5 hallazgos seguidos eso es la
   diferencia entre una lista legible y una pared de texto. */
.finding-card{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--amber);
  border-radius:var(--radius-md);padding:13px 15px;margin:0 0 10px;box-shadow:var(--shadow-sm);
  transition:transform .18s ease,box-shadow .18s ease}
.finding-card:hover{transform:translateY(-1px);box-shadow:var(--shadow-md)}
.finding-card.positive{border-left-color:var(--green)}
.finding-card.info{border-left-color:var(--blue)}
.finding-head{display:flex;align-items:center;gap:9px;flex-wrap:wrap}
.finding-badge{font-size:9.5px;font-weight:800;text-transform:uppercase;letter-spacing:.08em;
  padding:3px 9px;border-radius:999px;background:var(--amber-soft);color:var(--amber-strong);white-space:nowrap}
.finding-card.positive .finding-badge{background:var(--green-soft);color:var(--green-strong)}
.finding-card.info .finding-badge{background:var(--blue-soft);color:var(--blue-strong)}
.finding-title{font-size:15px;font-weight:800;color:var(--text);line-height:1.25}
.finding-lede{font-size:12.5px;color:var(--muted);line-height:1.45;margin-top:5px}
/* auto-fit + minmax: dos columnas cuando hay ancho, una sola en pantallas
   angostas, sin media query ni saber cuántas notas trae la tarjeta. */
.finding-notes{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:8px;margin-top:9px}
.finding-note{padding:9px 11px;border-radius:var(--radius-sm);background:var(--panel-2);border:1px solid var(--line)}
.finding-note.action{background:var(--blue-soft);border-color:var(--line-soft)}
.finding-note .note-label{display:block;font-size:9.5px;font-weight:800;text-transform:uppercase;
  letter-spacing:.08em;color:var(--soft);margin-bottom:3px}
.finding-note.action .note-label{color:var(--blue-strong)}
.finding-note p{margin:0;font-size:12.5px;line-height:1.45;color:var(--text)}
.finding-card .evidence-list{margin-top:9px}

/* Qué se está viendo y cómo se interpretó, en una sola tarjeta (ui/home.py).
   Las capacidades activadas son chips y no una frase con comas: seis
   nombres separados por comas se leen como texto corrido, y en chips se
   cuentan de un vistazo. */
.context-bar{margin:10px 0 12px;padding:12px 15px;border:1px solid var(--line);border-radius:var(--radius-md);
  background:var(--panel);box-shadow:var(--shadow-sm)}
.context-main{font-size:13px;color:var(--text);line-height:1.4}
.context-meta{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:8px}
.context-tipo{font-size:10.5px;font-weight:800;text-transform:uppercase;letter-spacing:.06em;
  color:var(--blue-strong);background:var(--blue-soft);border-radius:999px;padding:3px 10px}
.context-conf{font-size:11px;color:var(--muted);font-weight:700}
.context-caps{display:flex;flex-wrap:wrap;gap:5px;align-items:center;margin-top:8px;padding-top:8px;
  border-top:1px solid var(--line-soft)}
.context-caps-label{font-size:9.5px;font-weight:800;text-transform:uppercase;letter-spacing:.08em;
  color:var(--soft);margin-right:2px}
.context-chip{font-size:11px;color:var(--text);background:var(--panel-2);border:1px solid var(--line);
  border-radius:999px;padding:2px 9px;white-space:nowrap}

/* Notas de lectura del archivo (.note-group, ver ui/components/cards.py):
   el motivo del grupo una sola vez y los nombres como lista. */
.note-group{margin:2px 0 12px}
.note-group-head{display:flex;align-items:center;gap:8px;font-size:13px;color:var(--text)}
.note-group-icon{font-size:14px}
.note-group-count{font-size:10.5px;font-weight:800;color:var(--muted);background:var(--panel-2);
  border:1px solid var(--line);border-radius:999px;padding:1px 8px}
.note-group-why{font-size:11.5px;color:var(--muted);margin:3px 0 6px;line-height:1.45}
.note-items{margin:0;padding-left:18px;color:var(--text);font-size:12px;line-height:1.6}
.note-items li{margin:2px 0}
.note-item-meta{color:var(--muted)}

.why-card{background:var(--panel-2);border:1px solid var(--line);border-radius:var(--radius-md);padding:15px 18px;margin-bottom:10px}
.why-title{font-size:16px;color:var(--text);font-weight:750}
.why-subtitle{font-size:11px;color:var(--muted);margin-top:4px}
.factor-card{padding:12px;border:1px solid var(--line);border-radius:var(--radius-sm);background:var(--panel);display:flex;flex-direction:column;gap:4px;box-shadow:var(--shadow-sm)}
.factor-card span{font-size:18px;font-weight:800}
.factor-card.positive span{color:var(--green)}
.factor-card.negative span{color:var(--red)}
.factor-card small{color:var(--muted)}

/* ===== Catalog ===== */
.catalog-card{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius-lg);padding:16px 17px;margin:6px 0 14px;box-shadow:var(--shadow-sm);min-height:190px}
.catalog-card-head{display:flex;justify-content:space-between;gap:12px;align-items:flex-start;border-bottom:1px solid var(--line-soft);padding-bottom:10px;margin-bottom:9px}
.catalog-title{font-size:16px;font-weight:800;color:var(--text);line-height:1.25}
.catalog-subtitle{font-size:11px;color:var(--muted);margin-top:5px;line-height:1.4}
.catalog-price{font-size:20px;font-weight:850;color:var(--blue);white-space:nowrap}
.catalog-card ul{margin:0;padding-left:18px;color:var(--text);font-size:12px;line-height:1.55}
.catalog-card li{margin:4px 0}

/* ===== Universal analysis / drill-down ===== */
.drilldown-card{background:var(--card-solid);
  border:1px solid var(--line);border-radius:var(--radius-md);padding:12px 14px;
  box-shadow:0 1px 2px rgba(20,26,43,.04),0 6px 16px rgba(20,26,43,.05);
  transition:transform .18s ease,box-shadow .18s ease,border-color .18s ease}
.drilldown-card:hover{transform:translateY(-2px);box-shadow:0 14px 28px rgba(79,70,229,.10);border-color:rgba(79,70,229,.22)}
.analysis-note{font-size:11.5px;color:var(--muted);margin:4px 0 8px}

/* ===== Comparison panel ===== */
.comparison-panel{margin:10px 0 8px;padding:12px 14px;border:1px solid var(--line);border-left:3px solid var(--blue);border-radius:var(--radius-sm);background:var(--blue-soft);color:var(--text)}
.comparison-panel b{color:var(--text);display:block;margin-bottom:3px}

/* ===== Mode banner: compact two-line block, never wraps awkwardly ===== */
.mode-banner{margin:8px 0 8px;padding:10px 14px;border:1px solid var(--line);border-radius:var(--radius-md);background:var(--blue-soft);color:var(--text);font-size:13px;line-height:1.5}
.mode-banner-label{font-size:9.5px;font-weight:800;letter-spacing:.09em;color:var(--muted)}
.mode-banner b{color:var(--text)}
.mode-confidence{font-size:10.5px;font-weight:700;color:var(--muted);background:var(--panel);border-radius:999px;padding:2px 8px;white-space:nowrap}

/* ===== Accessibility ===== */
button:focus-visible,input:focus-visible,textarea:focus-visible,[role="tab"]:focus-visible{outline:2px solid var(--blue)!important;outline-offset:2px}
button:disabled{color:var(--soft)!important;background:var(--panel-2)!important;border-color:var(--line)!important}

/* ===== Analysis toolbar (Power BI-style report canvas header) ===== */
.analysis-toolbar{
  position:relative;overflow:hidden;display:flex;align-items:flex-end;justify-content:space-between;gap:22px;
  margin:24px 0 14px;padding:18px 20px;border:1px solid var(--line);border-radius:var(--radius-lg);
  background:var(--panel);box-shadow:var(--shadow-md);
}
.analysis-toolbar:before{content:"";position:absolute;left:0;top:0;bottom:0;width:4px;background:linear-gradient(180deg,var(--blue),var(--teal))}
.analysis-toolbar h2{margin:4px 0 3px;font-size:20px;font-weight:800;letter-spacing:-.02em}
.analysis-toolbar p{margin:0;color:var(--muted);font-size:11.5px}
.analysis-toolbar-meta{display:flex;flex-wrap:wrap;justify-content:flex-end;gap:7px}
.analysis-toolbar-meta span{padding:7px 10px;border:1px solid var(--line);border-radius:999px;background:var(--panel-2);color:var(--muted);font-size:10px;font-weight:700}
.analysis-section-title{margin-top:16px}
.analysis-section-title .data-badge{align-self:center}

/* ===== pbi-visual: chart card variant used in the analysis area ===== */
.pbi-visual{background:var(--card-solid);animation:fadeUp .4s ease both;
  border:1px solid var(--line);border-radius:13px;padding:clamp(12px,.9vw,19px) clamp(13px,1vw,20px) clamp(9px,.65vw,14px);
  box-shadow:0 1px 2px rgba(20,26,43,.04),0 8px 20px rgba(20,26,43,.055),var(--glow-ring);
  transition:transform .18s ease,box-shadow .18s ease,border-color .18s ease}
.pbi-visual:hover{box-shadow:0 14px 28px rgba(79,70,229,.10),var(--glow-ring);border-color:rgba(79,70,229,.2)}
.pbi-visual:before{width:22px;height:3px;margin-bottom:8px;background:linear-gradient(90deg,var(--blue),var(--teal))}
/* Acento de la sección abierta (--vista, ver ui/layouts/tabs.py): títulos de
   sección con una barra de su color, gráficos con su raya y su borde al pasar
   el cursor. Verde/rojo siguen reservados para bien/mal dentro de cada vista. */
.section-intro{position:relative;overflow:hidden;padding-left:22px!important}
.section-intro::before{content:"";position:absolute;left:0;top:0;bottom:0;width:4px;
  background:linear-gradient(180deg,var(--vista,var(--blue)),color-mix(in srgb,var(--vista,var(--blue)) 40%,#7c3aed))}
.chart-card:before,.pbi-visual:before{background:linear-gradient(90deg,var(--vista,var(--blue)),color-mix(in srgb,var(--vista,var(--blue)) 35%,#06b6d4))!important}
.chart-card:hover,.pbi-visual:hover{border-color:color-mix(in srgb,var(--vista,var(--blue)) 28%,transparent)!important;
  box-shadow:0 14px 30px color-mix(in srgb,var(--vista,var(--blue)) 12%,transparent),var(--glow-ring)!important}
.pbi-visual .visual-type{color:var(--vista-txt,var(--vista,var(--blue)))!important}
.data-badge{color:var(--vista-txt,var(--vista,var(--red)))!important}
[data-testid="stExpander"] summary svg{color:var(--vista-txt,var(--vista,var(--blue)))!important}
.pbi-visual .chart-head{display:flex;align-items:flex-start;justify-content:space-between;gap:12px;min-height:42px;padding:0 3px 2px}
.pbi-visual .chart-head-main{min-width:0}
.pbi-visual .visual-type{display:block;color:var(--blue);font-size:8px;font-weight:800;letter-spacing:.15em;margin-bottom:4px}
.pbi-visual .chart-title{font-size:clamp(14px,1vw,17px);font-weight:800;line-height:1.2}
.pbi-visual .chart-subtitle{font-size:clamp(10px,.72vw,12px);color:var(--muted);margin-top:3px;line-height:1.35}
.pbi-visual .visual-badge{white-space:nowrap;margin-top:1px;background:var(--panel-2);color:var(--muted);border:1px solid var(--line);border-radius:999px;padding:5px 8px;font-size:8px}
.pbi-visual .chart-reading{margin-top:4px;font-size:10.5px}
[data-testid="stHorizontalBlock"]:has(.pbi-visual){align-items:stretch}

@media (max-width:900px){
 .block-container{padding-left:.8rem;padding-right:.8rem}
 .hero{padding:20px}.hero h1{font-size:23px}
 .analysis-toolbar{align-items:flex-start;flex-direction:column;padding:15px 16px}
 .analysis-toolbar-meta{justify-content:flex-start}
 .pbi-visual .visual-badge{display:none}
 .kpi-card{min-height:100px!important}
}

/* Quien tenga activado "reducir movimiento" a nivel de sistema operativo
   no pidió ver nada moviéndose — ni las animaciones de entrada de arriba
   ni ningún hover/transición de toda la hoja de estilos. Estándar de
   accesibilidad, no algo específico de esta app. */
@media (prefers-reduced-motion:reduce){
  *{animation-duration:.01ms!important;animation-iteration-count:1!important;transition-duration:.01ms!important}
}
</style>
"""


def components_css() -> str:
    """Clases estáticas (no dependen de dark/light). Sustituye, sobre el
    texto literal de arriba, los valores que estaban duplicados en varios
    sitios por los tokens ya definidos en `:root` — mismo resultado
    computado, una sola fuente para cada valor."""
    css = _COMPONENTS_CSS_RAW
    css = css.replace(
        "font-family:'Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif",
        "font-family:var(--font-sans)",
    )
    css = css.replace(
        "font-family:'Sora','Inter',sans-serif",
        "font-family:var(--font-display)",
    )
    css = css.replace(
        "background:radial-gradient(circle at 32% 28%,#818cf8,#4f46e5 55%,#3730a3 100%);",
        "background:var(--brand-orb);",
    )
    css = css.replace(
        "@media (max-width:900px){",
        f"@media (max-width:{BREAKPOINT_CONTENT}px){{",
    )
    # Marcador de texto, no f-string: _COMPONENTS_CSS_RAW tiene decenas de
    # llaves {} de selectores propias (mismo motivo que ui/login.py) — un
    # solo .replace() al final evita escaparlas todas a mano.
    # (ciudad_red.jpg / __HERO_BG__ ya no se usa en ningún selector — se
    # quitó junto con las 2 franjas de foto propias del header/Inicio,
    # pedido explícito de "quita toda imagen de la parte analítica". La
    # foto de fondo general, fondo.jpg vía __APP_BG__, se quitó después
    # por el mismo motivo — ya no queda ningún marcador que sustituir acá.)
    return css


def _red_svg() -> str:
    """Constelación de puntos unidos (mosaico de 600×600) para el fondo vivo,
    como `url("data:image/svg+xml,…")`. Gris neutro, legible en claro y en
    oscuro, con unos pocos nodos de color como los de la portada."""
    from urllib.parse import quote
    nodos = [(60, 80), (190, 40), (310, 120), (450, 60), (540, 170), (120, 220), (260, 260), (400, 250),
             (520, 330), (80, 380), (210, 430), (350, 400), (470, 480), (140, 540), (300, 550), (560, 540)]
    uniones = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (2, 6), (6, 7), (7, 4), (7, 8), (5, 9), (9, 10),
               (6, 10), (10, 11), (7, 11), (11, 12), (8, 12), (9, 13), (13, 14), (10, 14), (14, 12), (12, 15)]
    color = {2: "#4f46e5", 7: "#4f46e5", 12: "#4f46e5", 5: "#14b8a6", 10: "#14b8a6", 3: "#7c3aed"}
    lineas = "".join(f"<path d='M{nodos[a][0]} {nodos[a][1]}L{nodos[b][0]} {nodos[b][1]}'/>" for a, b in uniones)
    puntos = "".join(
        f"<circle cx='{x}' cy='{y}' r='{3.2 if i in color else 2.2}' fill='{color.get(i, '#7b8496')}' "
        f"fill-opacity='{.75 if i in color else .5}'/>" for i, (x, y) in enumerate(nodos))
    svg = (f"<svg xmlns='http://www.w3.org/2000/svg' width='600' height='600' viewBox='0 0 600 600'>"
           f"<g stroke='#7b8496' stroke-opacity='.26' stroke-width='1' fill='none'>{lineas}</g>{puntos}</svg>")
    return f'url("data:image/svg+xml,{quote(svg, safe=chr(39) + " =/:")}")'


def fondo_vivo() -> None:
    """Enciende el fondo animado en una pantalla sin barra de vistas (portada,
    elección de modo). En el panel lo enciende `barra_de_vistas`."""
    st.markdown('<style>[data-testid="stAppViewContainer"]{--fondo-vivo:block}</style>', unsafe_allow_html=True)


def pulido_css() -> str:
    """Capa final de presentación: menú lateral, pestañas internas, controles
    y el chat del asistente, con el color de la sección abierta (--vista, lo
    pone ui/layouts/tabs.py). Va después de las otras capas, así que gana sin
    redefinir los tokens de :root."""
    return """<style>
/* ── Menú lateral ─────────────────────────────────────────────────────── */
section[data-testid="stSidebar"]{
  background:radial-gradient(420px 260px at 0% 0%,color-mix(in srgb,var(--vista,#4f46e5) 9%,transparent),transparent 70%),
             var(--sidebar-bg)!important}
.sidebar-logo{padding:4px 4px 12px!important}
.sidebar-logo-mark{animation:orb-late 3.4s ease-in-out infinite}
.sidebar-logo-text{font-size:14px!important;letter-spacing:-.01em}
section[data-testid="stSidebar"] .sidebar-group-header{display:flex!important;align-items:center;gap:8px;
  color:var(--sidebar-text-strong)!important}
section[data-testid="stSidebar"] .sidebar-group-header::before{content:"";width:16px;height:4px;border-radius:4px;
  background:linear-gradient(90deg,var(--vista,#4f46e5),#7c3aed)}
/* Territorial y Logística: dos fichas con su color, no dos botones grises. */
.st-key-switch_to_territorial button,.st-key-switch_to_logistica button{--t:#0891b2;border-radius:12px!important;
  border:1px solid color-mix(in srgb,var(--t) 35%,transparent)!important;
  background:linear-gradient(135deg,color-mix(in srgb,var(--t) 14%,var(--sidebar-panel)),var(--sidebar-panel))!important;
  color:color-mix(in srgb,var(--t) 70%,var(--sidebar-text-strong))!important;font-weight:750!important}
.st-key-switch_to_logistica button{--t:#d97706}
.st-key-switch_to_territorial button:hover,.st-key-switch_to_logistica button:hover{
  background:linear-gradient(135deg,color-mix(in srgb,var(--t) 26%,var(--sidebar-panel)),var(--sidebar-panel))!important;
  box-shadow:0 6px 16px color-mix(in srgb,var(--t) 25%,transparent)!important;border-color:var(--t)!important}
.st-key-switch_to_territorial button p,.st-key-switch_to_logistica button p{color:inherit!important;font-weight:750!important}
section[data-testid="stSidebar"] [data-baseweb="select"]>div,section[data-testid="stSidebar"] [data-baseweb="input"]{
  border-radius:11px!important;transition:border-color .15s ease,box-shadow .15s ease}
section[data-testid="stSidebar"] [data-baseweb="select"]>div:focus-within,section[data-testid="stSidebar"] [data-baseweb="input"]:focus-within{
  border-color:var(--vista,var(--blue))!important;box-shadow:0 0 0 3px color-mix(in srgb,var(--vista,var(--blue)) 18%,transparent)!important}
section[data-testid="stSidebar"] [data-baseweb="tag"]{background:color-mix(in srgb,var(--vista,var(--blue)) 85%,#000)!important;border-radius:8px!important}

/* ── Controles de la página con el color de la sección ────────────────── */
[data-testid="stMain"] [data-baseweb="select"]>div,[data-testid="stMain"] [data-baseweb="input"]{border-radius:12px!important;
  transition:border-color .15s ease,box-shadow .15s ease}
[data-testid="stMain"] [data-baseweb="select"]>div:focus-within,[data-testid="stMain"] [data-baseweb="input"]:focus-within{
  border-color:var(--vista,var(--blue))!important;box-shadow:0 0 0 3px color-mix(in srgb,var(--vista,var(--blue)) 16%,transparent)!important}
[data-testid="stMain"] [data-baseweb="tag"]{background:var(--vista,var(--blue))!important;border-radius:8px!important}
[data-testid="stMain"] [data-testid="stSlider"] [role="slider"]{background:var(--vista,var(--blue))!important;
  box-shadow:0 0 0 5px color-mix(in srgb,var(--vista,var(--blue)) 20%,transparent)!important}
/* El deslizador y las casillas ya salen en el índigo de la marca (primaryColor de .streamlit/config.toml). El giro de
   tono en 0 es el gancho de «Color del panel» (reemplazos_de_color): Streamlit los pinta con clases internas.
   Antes se giraban 245° desde el rojo de fábrica, y sobre el índigo eso los dejaba verdes («va bien»). */
[data-testid="stSlider"] [role="group"]{filter:hue-rotate(0deg) saturate(1) brightness(var(--brillo,1))}
[data-testid="stCheckbox"] [data-baseweb="checkbox"]>div:first-of-type{filter:hue-rotate(0deg) saturate(1) brightness(var(--brillo,1))}
[data-testid="stMain"] [data-testid="stRadio"] [role="radiogroup"]{gap:6px!important;flex-wrap:wrap}
[data-testid="stMain"] [data-testid="stRadio"] [role="radiogroup"]>label{padding:6px 12px!important;border-radius:999px;
  border:1px solid var(--line);background:var(--panel);transition:background .15s ease,border-color .15s ease}
[data-testid="stMain"] [data-testid="stRadio"] [role="radiogroup"]>label:hover{border-color:var(--vista,var(--blue))}
[data-testid="stMain"] [data-testid="stRadio"] [role="radiogroup"]>label:has(input:checked){
  background:color-mix(in srgb,var(--vista,var(--blue)) 12%,var(--panel));border-color:var(--vista,var(--blue))}
[data-testid="stMain"] [data-testid="stDownloadButton"] button:hover{border-color:var(--vista,var(--blue))!important}

/* Pestañas dentro de una vista: píldoras claras y la activa en el color de la sección. */
[data-testid="stMain"] .stTabs [role="tablist"]{border-bottom:1px solid var(--line)!important}
[data-testid="stMain"] .stTabs [data-testid="stTab"]{background:var(--panel-2)!important;border:1px solid var(--line)!important;text-shadow:none!important}
[data-testid="stMain"] .stTabs [data-testid="stTab"],[data-testid="stMain"] .stTabs [data-testid="stTab"] *{color:var(--text)!important}
[data-testid="stMain"] .stTabs [data-testid="stTab"]:not([aria-selected="true"]):hover{background:color-mix(in srgb,var(--vista,var(--blue)) 10%,var(--panel))!important}
[data-testid="stMain"] .stTabs [aria-selected="true"]{
  background:radial-gradient(circle at 28% 22%,rgba(255,255,255,.35),transparent 55%),
    linear-gradient(135deg,color-mix(in srgb,var(--vista,var(--blue)) 78%,#fff),var(--vista,var(--blue)))!important;
  border-color:transparent!important;box-shadow:0 6px 16px color-mix(in srgb,var(--vista,var(--blue)) 35%,transparent)!important}
[data-testid="stMain"] .stTabs [aria-selected="true"],[data-testid="stMain"] .stTabs [aria-selected="true"] *{color:#fff!important}
[data-testid="stMain"] .stTabs .react-aria-SelectionIndicator,[data-testid="stMain"] .stTabs [data-baseweb="tab-highlight"]{display:none!important}

/* ── Campos con los colores del tema (claro y oscuro) ─────────────────────
   Streamlit envuelve cada campo en una caja con SU tema (config.toml: claro):
   en modo oscuro el buscador, los selectores, las fechas y los números
   quedaban como cajas blancas. Se pintan con los tokens del panel. */
[data-testid="stTextInputRootElement"],[data-testid="stNumberInputContainer"],
[data-testid="stDateInput"] [data-baseweb="input"],[data-testid="stTimeInput"] [data-baseweb="input"],
[data-testid="stSelectbox"] .react-aria-ComboBox>div,[data-testid="stMultiSelect"] .react-aria-ComboBox>div,
[data-testid="stSelectbox"] [data-baseweb="select"]>div,[data-testid="stMultiSelect"] [data-baseweb="select"]>div,
[data-testid="stTextArea"] [data-baseweb="textarea"]{
  background:var(--panel)!important;border-color:var(--line)!important;color:var(--text)!important}
section[data-testid="stSidebar"] [data-testid="stTextInputRootElement"],section[data-testid="stSidebar"] [data-testid="stNumberInputContainer"],
section[data-testid="stSidebar"] [data-testid="stDateInput"] [data-baseweb="input"],
section[data-testid="stSidebar"] [data-testid="stSelectbox"] .react-aria-ComboBox>div,section[data-testid="stSidebar"] [data-testid="stMultiSelect"] .react-aria-ComboBox>div,
section[data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"]>div,section[data-testid="stSidebar"] [data-testid="stMultiSelect"] [data-baseweb="select"]>div{
  background:var(--sidebar-panel)!important;border-color:var(--sidebar-line)!important}
[data-testid="stTextInputRootElement"] input,[data-testid="stNumberInputContainer"] input,[data-testid="stDateInput"] input,
[data-testid="stSelectbox"] input,[data-testid="stMultiSelect"] input,[data-testid="stTextArea"] textarea{
  background:transparent!important;color:var(--text)!important;-webkit-text-fill-color:var(--text)}
section[data-testid="stSidebar"] [data-testid="stTextInputRootElement"] input,section[data-testid="stSidebar"] [data-testid="stDateInput"] input,
section[data-testid="stSidebar"] [data-testid="stSelectbox"] input,section[data-testid="stSidebar"] [data-testid="stMultiSelect"] input{
  color:var(--sidebar-text-strong)!important;-webkit-text-fill-color:var(--sidebar-text-strong)}
/* Un botón con ayuda (help=) queda dentro de otro contenedor y perdía el tema
   (en oscuro salía blanco, p. ej. «Preparar» del informe interactivo). */
[data-testid="stTooltipHoverTarget"]>button[kind="secondary"]{background:var(--panel)!important;color:var(--text)!important;
  border:1px solid var(--line)!important}
[data-testid="stTooltipHoverTarget"]>button[kind="secondary"]:hover{border-color:var(--vista,var(--blue))!important;
  color:var(--vista-txt,var(--vista,var(--blue)))!important}
[data-testid="stTooltipHoverTarget"]>button[kind="secondary"] p{color:inherit!important}
/* Fechas en Streamlit nuevo (la nube): el campo es un div [data-testid=stDateInputField]
   con fondo blanco propio, no un <input> dentro de [data-baseweb=input]. */
div[data-testid="stDateInputField"]{background:var(--panel)!important;color:var(--text)!important;border-color:var(--line)!important}
section[data-testid="stSidebar"] div[data-testid="stDateInputField"]{background:var(--sidebar-panel)!important;
  color:var(--sidebar-text-strong)!important;border-color:var(--sidebar-line)!important}
div[data-testid="stDateInputField"] *{color:inherit!important}
/* La hora (un grupo de react-aria), los botones que abren un enlace y el «?» de ayuda: en oscuro
   quedaban blancos o invisibles. */
[data-testid="stTimeInput"] [data-rac]:has(>[role="group"]),[data-testid="stTimeInput"] [role="group"]{
  background:var(--panel)!important;color:var(--text)!important;border-color:var(--line)!important}
[data-testid="stTimeInput"] [role="group"] *{color:inherit!important}
[data-testid="stMain"] [data-testid="stLinkButton"] a{background:var(--panel)!important;color:var(--text)!important;
  border:1px solid var(--line)!important}
[data-testid="stMain"] [data-testid="stLinkButton"] a:hover{border-color:var(--vista,var(--blue))!important}
[data-testid="stMain"] [data-testid="stLinkButton"] a *{color:inherit!important}
[data-testid="stMain"] [data-testid="stWidgetLabel"] [data-testid="stTooltipIcon"] button,
[data-testid="stMain"] [data-testid="stWidgetLabel"] [data-testid="stTooltipIcon"] button svg{color:var(--muted)!important;stroke:var(--muted)!important}
/* Las listas que se despliegan al abrir un selector. */
.react-aria-Popover,[data-baseweb="popover"] [role="listbox"],[role="listbox"]{background:var(--panel)!important;color:var(--text)!important;
  border:1px solid var(--line)!important;border-radius:12px!important}
[role="listbox"] [role="option"]{color:var(--text)!important;background:transparent}
[role="listbox"] [role="option"]:hover,[role="listbox"] [role="option"][data-focused="true"],[role="listbox"] [role="option"][aria-selected="true"]{
  background:color-mix(in srgb,var(--vista,var(--blue)) 14%,var(--panel))!important}
/* Fichas de los multiselect ([data-tag]): fondo del color de la sección y
   texto siempre blanco (el nombre quedaba oscuro sobre el rojo). */
[data-testid="stMain"] [data-testid="stMultiSelect"] [data-tag]{background:var(--vista,var(--blue))!important}
[data-testid="stMultiSelect"] [data-tag],[data-testid="stMultiSelect"] [data-tag] *{color:#fff!important}

/* ── Asistente: burbujas y sugerencias ────────────────────────────────── */
[data-testid="stChatMessage"]{border-radius:18px!important;padding:14px 16px!important;border:1px solid var(--line);
  background:var(--panel)!important;box-shadow:var(--shadow-sm);animation:fadeUp .35s ease both}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]){
  background:color-mix(in srgb,var(--vista,var(--blue)) 8%,var(--panel))!important;border-color:color-mix(in srgb,var(--vista,var(--blue)) 25%,var(--line))}
[data-testid="stChatInput"]{border-radius:16px!important;border:1.5px solid color-mix(in srgb,var(--vista,var(--blue)) 30%,var(--line))!important;
  box-shadow:0 10px 30px color-mix(in srgb,var(--vista,var(--blue)) 12%,transparent)!important}
[class*="st-key-assistant_suggest_"] button{min-height:64px!important;border-radius:16px!important;text-align:left!important;
  justify-content:flex-start!important;white-space:normal!important;border:1px solid var(--line)!important;background:var(--panel)!important;
  border-left:4px solid var(--s,#c026d3)!important;transition:transform .18s ease,box-shadow .18s ease!important}
[class*="st-key-assistant_suggest_"] button p{color:var(--text)!important;font-weight:650!important;text-align:left}
[class*="st-key-assistant_suggest_"] button:hover{transform:translateY(-2px);
  box-shadow:0 10px 24px color-mix(in srgb,var(--s,#c026d3) 18%,transparent)!important}
.st-key-assistant_suggest_1 button{--s:#2563eb}.st-key-assistant_suggest_2 button{--s:#ea580c}
.st-key-assistant_suggest_3 button{--s:#0d9488}.st-key-assistant_suggest_4 button{--s:#7c3aed}.st-key-assistant_suggest_5 button{--s:#db2777}
.as-intro{display:flex;gap:14px;align-items:flex-start;padding:16px 18px;border-radius:18px;margin:4px 0 12px;
  background:linear-gradient(135deg,color-mix(in srgb,#c026d3 9%,var(--panel)),var(--panel));border:1px solid var(--line)}
.as-intro b{display:block;font-size:15px;color:var(--text)!important}
.as-intro p{margin:4px 0 0!important;font-size:13px;color:var(--muted)!important;line-height:1.5}
.as-intro .as-ico{font-size:26px;line-height:1}

/* ── Fondo vivo del panel ─────────────────────────────────────────────────
   Detrás de TODAS las vistas del panel (solo donde hay barra de vistas:
   ui/layouts/tabs.py pone --fondo-vivo:block; la portada, el acceso y la
   consola Territorial tienen su propio fondo y no lo reciben).
   - ::before: manchas de luz de colores que derivan y giran muy despacio.
   - ::after: una red de puntos unidos + malla fina, que se desliza.
   Rendimiento: las dos capas son fijas y solo animan `transform` (lo mueve
   la tarjeta gráfica, sin repintar la página); nada de filter:blur. Las
   tarjetas son opacas, así que el texto nunca queda sobre el movimiento.
   `isolation` hace que z-index:-1 quede encima del fondo liso del
   contenedor y debajo de todo el contenido. */
[data-testid="stAppViewContainer"]{isolation:isolate}
/* También antes de cargar el archivo (aún no hay barra, pero sí el
   encabezado del panel): ahí es donde la página se veía más vacía. */
[data-testid="stAppViewContainer"]:has(.app-hero){--fondo-vivo:block}
[data-testid="stAppViewContainer"]::before,[data-testid="stAppViewContainer"]::after{content:"";display:var(--fondo-vivo,none);
  position:fixed;z-index:-1;pointer-events:none;will-change:transform}
/* Luces: cuatro manchas grandes (color de la sección, violeta, cian, ámbar). */
[data-testid="stAppViewContainer"]::before{inset:-25vmax;
  background:
    radial-gradient(40vmax 32vmax at 28% 30%,color-mix(in srgb,var(--vista,#4f46e5) 22%,transparent),transparent 70%),
    radial-gradient(36vmax 30vmax at 76% 26%,color-mix(in srgb,#7c3aed 17%,transparent),transparent 70%),
    radial-gradient(42vmax 32vmax at 68% 74%,color-mix(in srgb,#06b6d4 16%,transparent),transparent 70%),
    radial-gradient(32vmax 28vmax at 24% 74%,color-mix(in srgb,#f59e0b 10%,transparent),transparent 70%);
  animation:fondo-deriva 40s ease-in-out infinite alternate}
@keyframes fondo-deriva{
  0%{transform:translate3d(-4%,-3%,0) rotate(0deg) scale(1)}
  50%{transform:translate3d(4%,3%,0) rotate(9deg) scale(1.08)}
  100%{transform:translate3d(5%,-3%,0) rotate(-7deg) scale(1.02)}}
/* Red de datos: la misma constelación de puntos unidos de la portada, en dos
   tamaños superpuestos (para que no se note el mosaico) sobre una malla fina
   de puntos; todo se desliza despacio de ida y vuelta. */
[data-testid="stAppViewContainer"]::after{inset:-90px;
  background-image:__RED__,__RED__,radial-gradient(circle,color-mix(in srgb,var(--text) 13%,transparent) 1px,transparent 1.7px);
  background-size:620px 620px,410px 410px,26px 26px;background-position:0 0,170px 230px,0 0;
  animation:fondo-red 36s ease-in-out infinite alternate}
@keyframes fondo-red{from{transform:translate3d(-70px,-40px,0)}to{transform:translate3d(70px,50px,0)}}
/* Menú lateral: deja ver ese mismo fondo a través suyo (no cuesta nada: no
   hay una segunda animación). Solo en pantallas anchas; en el teléfono el
   menú se abre ENCIMA del contenido y tiene que seguir opaco. */
@media (min-width:900px){
  section[data-testid="stSidebar"]{background:
    linear-gradient(180deg,color-mix(in srgb,var(--vista,#4f46e5) 10%,transparent),transparent 34%,color-mix(in srgb,#7c3aed 8%,transparent)),
    color-mix(in srgb,var(--sidebar-bg) 62%,transparent)!important}
  section[data-testid="stSidebar"] [data-testid="stSidebarContent"],section[data-testid="stSidebar"] [data-testid="stSidebarHeader"]{background:transparent!important}
}

/* ── Bordes en movimiento ─────────────────────────────────────────────────
   Barra de vistas: una luz del color de la sección recorre el borde (el
   ángulo --giro se anima con @property; donde no exista, queda un borde
   fijo), la línea de abajo fluye y la pestaña activa lleva un brillo que
   la cruza. Menú lateral: una luz sube y baja por su borde. */
@property --giro{syntax:"<angle>";inherits:false;initial-value:0deg}
.st-key-nav_barra::before{content:"";position:absolute;inset:-1px;border-radius:inherit;padding:1.5px;pointer-events:none;
  background:conic-gradient(from var(--giro),transparent 0 50%,color-mix(in srgb,var(--vista,var(--blue)) 55%,transparent) 68%,
    var(--vista,var(--blue)) 78%,color-mix(in srgb,var(--vista,var(--blue)) 50%,#7c3aed) 86%,transparent 96%);
  -webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);-webkit-mask-composite:xor;
  mask:linear-gradient(#000 0 0) content-box exclude,linear-gradient(#000 0 0);
  animation:borde-gira 8s linear infinite}
@keyframes borde-gira{to{--giro:360deg}}
.st-key-nav_barra::after{background:linear-gradient(90deg,transparent,var(--vista,var(--blue)),transparent,var(--vista,var(--blue)),transparent) 0 0/200% 100%!important;
  animation:linea-fluye 6s linear infinite}
@keyframes linea-fluye{to{background-position:200% 0}}
.st-key-nav_barra .stButton button[kind="primary"]{overflow:hidden}
.st-key-nav_barra .stButton button[kind="primary"]::after{content:"";position:absolute;top:0;bottom:0;left:0;width:45%;pointer-events:none;
  background:linear-gradient(100deg,transparent,rgba(255,255,255,.36),transparent);transform:translateX(-130%);
  animation:nav-brillo 5s ease-in-out infinite}
@keyframes nav-brillo{0%,60%{transform:translateX(-130%)}100%{transform:translateX(340%)}}
section[data-testid="stSidebar"]::after{content:"";position:absolute;top:0;right:0;width:2px;height:100%;pointer-events:none;z-index:2;
  background:linear-gradient(180deg,transparent,var(--vista,#4f46e5),#7c3aed,transparent) 0 0/100% 38% no-repeat;
  animation:borde-lateral 9s ease-in-out infinite alternate}
@keyframes borde-lateral{to{background-position:0 100%}}
/* Quien pidió menos movimiento en su sistema: todo queda quieto (la regla
   general con `*` no alcanza a los ::before/::after). */
@media (prefers-reduced-motion:reduce){
  [data-testid="stAppViewContainer"]::before,[data-testid="stAppViewContainer"]::after,.st-key-nav_barra::before,.st-key-nav_barra::after,
  .st-key-nav_barra .stButton button[kind="primary"]::after,section[data-testid="stSidebar"]::after{animation:none!important}
}
</style>""".replace("__RED__", _red_svg())


BREAKPOINT_CELULAR = 640   # celulares (de pie): una columna, menú deslizable
BREAKPOINT_TABLETA = 1024  # tabletas y portátiles pequeños


def adaptable_css() -> str:
    """El panel en celular, tableta y PC.

    En un celular (390 px) la franja de marca, la tarjeta «Analizando» y la
    barra de vistas partida en cinco filas ocupaban la primera pantalla entera:
    el contenido de cada vista empezaba debajo del pliegue. Aquí se compactan:
    la barra pasa a UNA fila que se desliza con el dedo (con la vista abierta de
    primera, para que no quede escondida a la derecha) y la tarjeta muestra solo
    qué se analiza. Los toques tienen al menos 40 px de alto. Las pantallas
    animadas (ui/web/*.css) traen sus propias reglas: viven en su componente y
    estos selectores no las alcanzan."""
    c, t = BREAKPOINT_CELULAR, BREAKPOINT_TABLETA
    c1 = c + 1
    return f"""<style>
/* El script que centra la vista abierta en la barra (ui/layouts/tabs.py) no ocupa lugar */
.st-key-nav_centrar{{position:absolute!important;height:0!important;overflow:hidden!important;margin:0!important}}
/* ── Tableta y celular ── */
@media (max-width:{t}px){{
  .block-container{{padding-top:3.2rem!important}}
  .app-hero.compacto{{padding:8px 14px;margin:2px 0 8px;gap:10px;border-radius:16px}}
  .app-hero.compacto .app-hero-orb{{width:28px;height:28px;flex-basis:28px}}
  .app-hero.compacto .app-hero-kicker{{display:none}}
  .app-hero.compacto .app-hero-title{{font-size:17px}}
  .app-hero.compacto .app-hero-txt{{min-width:0}}
  .st-key-app_contexto{{padding:12px 14px 4px!important;border-radius:16px!important}}
  .ctx-top{{gap:8px}}
  .ctx-main{{min-width:0}}
  .ctx-kicker{{display:none}}
  .ctx-titulo{{font-size:16px;margin:0 0 7px}}
  .ctx-estado:not(.filtrado){{display:none}}
  .ctx-estado.filtrado{{min-width:0;width:100%;padding:8px 10px}}
  /* Barra de vistas: UNA fila que se desliza con el dedo; un script centra la vista abierta */
  [data-testid="stMain"] .st-key-nav_barra.st-key-nav_barra{{flex-wrap:nowrap!important;overflow-x:auto!important;overflow-y:hidden!important;
    scrollbar-width:none;border-radius:16px;padding:5px!important;margin:2px 0 12px;-webkit-overflow-scrolling:touch}}
  .st-key-nav_barra::-webkit-scrollbar{{display:none}}
  .st-key-nav_barra::after{{display:none}}
  .st-key-nav_barra [data-testid="stPopover"]{{margin-left:0}}
  .st-key-nav_barra .stButton button{{padding:0 11px}}
  [data-testid="stMain"] .terr-hud{{grid-template-columns:repeat(2,minmax(0,1fr))}}
  [data-testid="stMain"] .terr-hud-tile.principal{{grid-column:1/-1}}
  .modebar-container{{display:none!important}}
}}
/* ── Solo tableta: columnas de Streamlit que no caben pasan a la línea siguiente en vez de quedar
   angostas. En el celular NO: ahí Streamlit ya apila cada columna a lo ancho, y esta regla dejaba
   las columnas de relleno de la pantalla de acceso al lado de la tarjeta (tarjeta corrida y angosta). */
@media (min-width:{c1}px) and (max-width:{t}px){{
  [data-testid="stMain"] [data-testid="stHorizontalBlock"]:not(.st-key-nav_barra){{flex-wrap:wrap!important}}
  [data-testid="stMain"] [data-testid="stHorizontalBlock"]>[data-testid="stColumn"]{{min-width:min(170px,100%)!important}}
  /* La tarjeta de acceso va entre dos columnas de relleno (ui/login.py): en tableta quedaba de ~290 px y
     cortaba «Crear cuenta». Aquí toma un ancho cómodo y el relleno se encoge. */
  [data-testid="stMain"] [data-testid="stHorizontalBlock"]:has(.st-key-acceso_tarjeta)>[data-testid="stColumn"]{{min-width:0!important;flex:1 1 0!important}}
  [data-testid="stMain"] [data-testid="stHorizontalBlock"]>[data-testid="stColumn"]:has(.st-key-acceso_tarjeta){{
    flex:0 0 min(460px,100%)!important;min-width:min(460px,100%)!important}}
}}
/* ── Celular ── */
@media (max-width:{c}px){{
  .block-container{{padding-left:.55rem!important;padding-right:.55rem!important;padding-top:3.1rem!important}}
  .app-hero.compacto{{padding:7px 12px;margin:2px 0 6px;border-radius:14px}}
  .app-hero.compacto .app-hero-orb{{width:24px;height:24px;flex-basis:24px}}
  .app-hero.compacto .app-hero-title{{font-size:16px}}
  .st-key-app_contexto{{padding:10px 12px 4px!important;border-radius:14px!important}}
  .ctx-titulo{{font-size:15px;margin:0 0 6px}}
  .ctx-fichas{{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none;gap:6px;-webkit-overflow-scrolling:touch;
    margin-right:-12px;padding-right:12px}}
  .ctx-fichas::-webkit-scrollbar{{display:none}}
  .ctx-ficha{{flex:0 0 auto}}
  [data-testid="stLayoutWrapper"]:has(> .st-key-nav_barra){{top:2.9rem}}
  .st-key-nav_barra{{border-radius:14px;margin:2px 0 10px}}
  .st-key-nav_barra .stButton button{{min-height:38px;padding:0 10px}}
  .st-key-nav_barra .stButton button p{{font-size:12.5px!important}}
  /* Toques cómodos */
  .stButton button,[data-testid="stDownloadButton"] button,[data-testid="stPopover"] button{{min-height:40px}}
  h1{{font-size:1.5rem!important}} h2{{font-size:1.25rem!important}} h3{{font-size:1.08rem!important}}
  [data-testid="stMain"] .terr-hud{{gap:8px}}
  /* Mapas (Territorial, Georreferenciación): de 900 px en un celular, el dedo quedaba «atrapado» moviendo el
     mapa sin poder bajar la página, y en el modo presentación la zona de la jugada quedaba fuera de la pantalla.
     Especificidad baja a propósito: «Mapa grande» (ui/territorial) conserva su alto de pantalla completa. */
  [data-testid="stElementContainer"]:has([data-testid="stDeckGlJsonChart"]),
  [data-testid="stFullScreenFrame"]:has(>[data-testid="stDeckGlJsonChart"]),
  [data-testid="stDeckGlJsonChart"],[data-testid="stDeckGlJsonChart"]>div{{height:min(520px,64vh)!important;min-height:0!important;flex-basis:auto!important}}
  /* iPhone agranda la página al tocar un campo con letra de menos de 16 px y no la devuelve */
  input,textarea,select,[data-baseweb="select"] *{{font-size:16px!important}}
}}
/* Pantallas táctiles: lo que en el PC aparece al pasar el mouse tiene que verse siempre */
@media (hover:none){{
  [data-testid="stCode"] button,[data-testid="stCodeBlock"] button{{opacity:1!important;visibility:visible!important}}
}}
</style>"""


def consola_css() -> str:
    """La «consola» (diseño 5, aprobado): menú lateral oscuro con las cinco
    secciones, barra superior de preguntar/filtrar y fichas de contexto.

    - Menú: fondo oscuro con luces que derivan (solo `transform`) y las
      secciones como botones grandes; la abierta lleva el color de la vista,
      un halo y un brillo que la cruza.
    - Barra superior (`app_mando`): una tarjeta con un borde de luz que gira.
    - Fichas (`ctx-linea`): qué tabla, cuántos registros, periodo y filtros.
    - En pantallas chicas el menú se esconde: las secciones se repiten en una
      fila que se desliza (`nav_secciones_movil`), invisible en el PC.
    Va al final, así gana sin redefinir los tokens de :root."""
    return """<style>
/* ── Menú lateral oscuro ─────────────────────────────────────────────── */
section[data-testid="stSidebar"]{overflow:hidden;
  background:radial-gradient(360px 300px at 10% 0%,color-mix(in srgb,var(--vista,#4f46e5) 26%,transparent),transparent 70%),
    radial-gradient(320px 320px at 90% 100%,rgba(6,182,212,.13),transparent 70%),
    linear-gradient(170deg,#0d1326 0%,#0a0f1e 60%,#0b1022 100%)!important}
section[data-testid="stSidebar"] [data-testid="stSidebarContent"],
section[data-testid="stSidebar"] [data-testid="stSidebarHeader"]{background:transparent!important}
section[data-testid="stSidebar"]::before{content:"";position:absolute;inset:-30%;pointer-events:none;z-index:0;
  background:radial-gradient(40% 26% at 30% 30%,color-mix(in srgb,var(--vista,#4f46e5) 22%,transparent),transparent 70%),
    radial-gradient(36% 24% at 70% 80%,rgba(124,58,237,.16),transparent 70%);
  animation:fondo-deriva 30s ease-in-out infinite alternate;will-change:transform}
section[data-testid="stSidebar"] [data-testid="stSidebarContent"]{position:relative;z-index:1}
section[data-testid="stSidebar"] p,section[data-testid="stSidebar"] label,section[data-testid="stSidebar"] span,
section[data-testid="stSidebar"] small{color:var(--sidebar-text)}
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p{color:var(--sidebar-muted)!important}
/* La base abierta */
.rail-base{display:block;padding:11px 12px;margin:2px 0 12px;border-radius:14px;background:rgba(255,255,255,.06);
  border:1px solid rgba(255,255,255,.08)}
.rail-base-ceja{display:flex;align-items:center;gap:8px;font-size:10.5px;font-weight:800;letter-spacing:.1em;
  text-transform:uppercase;color:#aeb7c8!important}
.rail-base-ceja i{width:8px;height:8px;border-radius:50%;background:#3ecf8e;animation:rail-pulso 2s infinite}
.rail-base b{display:block;font-size:13px;color:#fff!important;margin:5px 0 2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.rail-base span{display:block;font-size:11.5px;color:#aeb7c8!important;line-height:1.4}
@keyframes rail-pulso{0%{box-shadow:0 0 0 0 rgba(62,207,142,.6)}70%{box-shadow:0 0 0 8px rgba(62,207,142,0)}100%{box-shadow:0 0 0 0 rgba(62,207,142,0)}}
/* Botones del menú sobre el fondo oscuro (el tema de Streamlit los dejaba blancos) */
section[data-testid="stSidebar"] .stButton button:not([kind="primary"]){background:rgba(255,255,255,.06)!important;
  color:#e6e9ef!important;border:1px solid rgba(255,255,255,.14)!important}
section[data-testid="stSidebar"] .stButton button:not([kind="primary"]) p{color:#e6e9ef!important}
section[data-testid="stSidebar"] .stButton button:not([kind="primary"]):hover{background:rgba(255,255,255,.1)!important;
  border-color:color-mix(in srgb,var(--vista,#4f46e5) 60%,transparent)!important}
/* La franja de arriba de Streamlit, transparente: deja ver el fondo del panel */
[data-testid="stHeader"]{background:transparent!important}
/* Las secciones */
.st-key-nav_secciones{gap:4px!important;margin-bottom:10px}
section[data-testid="stSidebar"] .st-key-nav_secciones .stButton button>div{justify-content:flex-start!important;width:100%}
section[data-testid="stSidebar"] .st-key-nav_secciones .stButton button{position:relative;overflow:hidden;justify-content:flex-start!important;text-align:left;
  min-height:48px;padding:0 14px!important;border-radius:14px!important;border:1px solid transparent!important;
  background:transparent!important;color:#c9d0dd!important;box-shadow:none!important;transform:none!important}
.st-key-nav_secciones .stButton button p{font-size:14px!important;font-weight:700!important;color:inherit!important;text-align:left}
.st-key-nav_secciones .stButton button:hover{background:rgba(255,255,255,.06)!important;color:#fff!important}
section[data-testid="stSidebar"] .st-key-nav_secciones .stButton button[kind="primary"]{color:#fff!important;
  background:linear-gradient(135deg,color-mix(in srgb,var(--vista,#4f46e5) 62%,#0b1222),color-mix(in srgb,var(--vista,#4f46e5) 24%,#0b1222))!important;
  border-color:color-mix(in srgb,var(--vista,#4f46e5) 55%,transparent)!important;
  box-shadow:0 8px 26px color-mix(in srgb,var(--vista,#4f46e5) 35%,transparent)!important}
section[data-testid="stSidebar"] .st-key-nav_secciones .stButton button[kind="primary"]::after{content:"";position:absolute;top:0;bottom:0;left:0;width:40%;
  pointer-events:none;background:linear-gradient(100deg,transparent,rgba(255,255,255,.2),transparent);
  transform:translateX(-130%);animation:nav-brillo 5s ease-in-out infinite}
/* Debajo de cada sección, visible, qué trae (el texto lo pone tabs.navegar en p::after) */
section[data-testid="stSidebar"] .st-key-nav_secciones [class*="st-key-nav_sec_"] .stButton button{min-height:60px;padding:8px 14px!important}
.st-key-nav_secciones [class*="st-key-nav_sec_"] button p::after{display:block;margin-top:2px;font-size:11.5px;font-weight:500;
  line-height:1.35;color:#8f98ab;white-space:normal;letter-spacing:0}
.st-key-nav_secciones [class*="st-key-nav_sec_"] button[kind="primary"] p::after{color:rgba(255,255,255,.78)}
.st-key-nav_secciones [class*="st-key-nav_sec_"] button p{white-space:normal!important;line-height:1.25!important}
/* Inicio: arriba de las secciones, separado por una raya */
section[data-testid="stSidebar"] .st-key-nav_inicio{padding-bottom:8px;margin-bottom:4px;border-bottom:1px solid rgba(255,255,255,.08)}
section[data-testid="stSidebar"] .st-key-nav_inicio .stButton button{min-height:44px}
/* La ruta: «🏠 Inicio › sección › vista · la pregunta que responde» */
.st-key-nav_ruta{gap:6px!important;margin:2px 0 2px;flex-wrap:wrap!important;row-gap:0!important}
.st-key-nav_ruta>div{flex:0 1 auto!important;width:auto!important;min-width:0}
.st-key-nav_ruta .stButton button{min-height:28px!important;padding:0 6px!important;font-weight:700!important;color:var(--vista-txt,var(--vista))!important}
.st-key-nav_ruta .stButton button p{font-size:13px!important;color:var(--vista-txt,var(--vista))!important}
.ruta{display:flex;flex-wrap:wrap;align-items:baseline;gap:7px;font-size:13px;line-height:1.5}
.ruta .ruta-sep{color:var(--soft)!important}.ruta .ruta-sec{color:var(--muted)!important;font-weight:600}
.ruta .ruta-vista{color:var(--text)!important;font-weight:750}
.ruta .ruta-preg{color:var(--muted)!important;font-style:italic;padding-left:8px;border-left:2px solid color-mix(in srgb,var(--vista) 45%,transparent)}
/* El recorrido: «← anterior · paso i de N · siguiente →» al pie de cada vista */
.st-key-nav_pie{margin:26px 0 6px;padding:12px 14px;border-radius:16px;background:var(--panel);border:1px solid var(--line);
  justify-content:space-between!important;flex-wrap:wrap!important;box-shadow:var(--shadow-md)}
.st-key-nav_pie>div{flex:0 1 auto!important;width:auto!important}
.st-key-nav_pie .stButton button{border-radius:12px!important;font-weight:700!important;min-height:42px}
.st-key-nav_pie .st-key-nav_sig{margin-left:auto}
.pie-paso{font-size:12px;color:var(--muted)!important;font-weight:650;letter-spacing:.04em}
/* ── Barra superior ───────────────────────────────────────────────────── */
.st-key-app_mando{position:relative;padding:8px 10px;margin:0 0 8px;border-radius:18px;background:var(--panel);
  box-shadow:0 6px 20px rgba(20,26,43,.07)}
.st-key-app_mando::before{content:"";position:absolute;inset:-1.5px;border-radius:inherit;padding:1.5px;pointer-events:none;
  background:conic-gradient(from var(--giro),var(--line) 0 50%,var(--vista,#4f46e5) 72%,#22d3ee 86%,var(--line) 98%);
  -webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);-webkit-mask-composite:xor;
  mask:linear-gradient(#000 0 0) content-box exclude,linear-gradient(#000 0 0);animation:borde-gira 7s linear infinite}
.st-key-app_mando [data-testid="stTextInputRootElement"]{border:0!important;background:transparent!important;min-height:42px}
.st-key-app_mando input{font-size:14px!important}
.st-key-app_mando .stButton button,.st-key-app_mando [data-testid="stPopover"] button{min-height:42px;border-radius:12px!important;font-weight:700}
/* Fichas de contexto */
.ctx-linea{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 6px}
.ctx-chip{display:inline-flex;align-items:center;gap:5px;min-height:28px;padding:0 11px;border-radius:999px;font-size:12px;
  font-weight:600;color:var(--muted);background:var(--panel-2);border:1px solid var(--line-soft);
  max-width:100%;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ctx-chip.activo{color:var(--text);background:color-mix(in srgb,var(--vista,#4f46e5) 10%,var(--panel));
  border-color:color-mix(in srgb,var(--vista,#4f46e5) 35%,var(--line))}
/* Secciones repetidas arriba: solo en pantallas chicas (el menú lateral se esconde) */
.st-key-nav_secciones_movil{display:none!important}
@media (max-width:900px){
  .st-key-nav_secciones_movil{display:flex!important;flex-wrap:nowrap!important;overflow-x:auto;scrollbar-width:none;margin:0 0 6px}
  .st-key-nav_secciones_movil::-webkit-scrollbar{display:none}
  .st-key-nav_secciones_movil>div{flex:0 0 auto!important;width:auto!important}
  .st-key-nav_secciones_movil .stButton button{min-height:40px;border-radius:999px!important;padding:0 14px;white-space:nowrap}
  .st-key-app_mando{padding:6px 8px}
}
/* Celular: la barra superior en dos renglones —la pregunta arriba y Filtros · Asistente · Exportar en una sola
   fila— en vez de cuatro bloques apilados que se comían un tercio de la pantalla antes de cada vista. */
@media (max-width:640px){
  .st-key-app_mando>div>[data-testid="stHorizontalBlock"],.st-key-app_mando [data-testid="stHorizontalBlock"]{
    flex-direction:row!important;flex-wrap:wrap!important;gap:6px!important}
  .st-key-app_mando [data-testid="stHorizontalBlock"]>[data-testid="stColumn"]{flex:1 1 0!important;min-width:0!important;
    width:auto!important;max-width:none!important}
  .st-key-app_mando [data-testid="stHorizontalBlock"]>[data-testid="stColumn"]:first-child{flex:1 1 100%!important}
  .st-key-app_mando .stButton button,.st-key-app_mando [data-testid="stPopover"] button{min-height:38px;padding:0 6px!important;
    font-size:13px!important}
  .st-key-app_mando .stButton button p,.st-key-app_mando [data-testid="stPopover"] button p{font-size:13px!important;white-space:nowrap}
  .st-key-app_mando [data-testid="stTextInputRootElement"]{min-height:38px}
  .st-key-app_mando input{font-size:16px!important}
}
/* ── Lo de adentro del menú, legible sobre el fondo oscuro ──────────────
   El tema general pinta notas (st.caption) como fichas blancas, Streamlit deja
   blanco el botón «Upload» y la ficha del archivo, y los avisos traen su
   fondo claro: con la letra clara del menú no se leía nada. */
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"]{background:transparent!important;border:none!important;
  padding:0 2px!important;opacity:1!important;display:block!important;margin-bottom:0!important}
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p,
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] *{color:#9aa3b5!important}
section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"]{background:rgba(255,255,255,.04)!important;
  border:1px dashed rgba(255,255,255,.18)!important}
section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button,
section[data-testid="stSidebar"] [data-testid="stFileUploader"] section+div button,
section[data-testid="stSidebar"] [data-testid="stFileUploader"] button[data-testid="stBaseButton-secondary"]{
  background:color-mix(in srgb,var(--vista,#4f46e5) 22%,#141a2e)!important;color:#fff!important;
  border:1px solid color-mix(in srgb,var(--vista,#4f46e5) 55%,transparent)!important}
section[data-testid="stSidebar"] [data-testid="stFileUploader"] button *{color:#fff!important}
section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzoneInstructions"] *,
section[data-testid="stSidebar"] [data-testid="stFileUploader"] small{color:#9aa3b5!important}
section[data-testid="stSidebar"] [data-testid="stFileChip"]{background:rgba(255,255,255,.08)!important;
  border:1px solid rgba(255,255,255,.14)!important}
section[data-testid="stSidebar"] [data-testid="stFileChipName"],
section[data-testid="stSidebar"] [data-testid="stFileChipName"] *{color:#f1f3f8!important;opacity:1!important}
section[data-testid="stSidebar"] [data-testid="stFileChip"] *:not([data-testid="stFileChipName"]):not(svg):not(path){color:#9aa3b5!important}
section[data-testid="stSidebar"] [data-testid="stFileChip"] button,section[data-testid="stSidebar"] [data-testid="stFileChip"] button *{
  color:#c9cfdb!important;background:transparent!important;border-color:transparent!important}
section[data-testid="stSidebar"] [data-testid="stFileUploaderFile"]{background:rgba(255,255,255,.07)!important;
  border:1px solid rgba(255,255,255,.12)!important;border-radius:10px!important}
section[data-testid="stSidebar"] [data-testid="stFileUploaderFile"] *{background-color:transparent!important}
section[data-testid="stSidebar"] [data-testid="stFileUploaderFileName"]{color:#f1f3f8!important;opacity:1!important}
section[data-testid="stSidebar"] [data-testid="stFileUploaderFile"] small,
section[data-testid="stSidebar"] [data-testid="stFileUploaderFile"] [data-testid="stFileUploaderFileData"] *{color:#9aa3b5!important}
section[data-testid="stSidebar"] [data-testid="stFileUploaderFile"] svg{color:#c7ccff!important;fill:currentColor}
section[data-testid="stSidebar"] [data-testid="stFileUploader"] [data-testid="stFileUploaderPagination"] *,
section[data-testid="stSidebar"] [data-testid="stFileUploader"] [data-testid="stFileUploaderDeleteBtn"] *{color:#c9cfdb!important}
/* Avisos (st.info/warning/error/success): fondo oscuro teñido del color del aviso */
section[data-testid="stSidebar"] [data-testid="stAlert"]{background:transparent!important;border:none!important}
section[data-testid="stSidebar"] [data-testid="stAlertContainer"]{--a:#60a5fa;background:color-mix(in srgb,var(--a) 12%,#111729)!important;
  border:1px solid color-mix(in srgb,var(--a) 40%,transparent)!important;border-radius:10px!important}
section[data-testid="stSidebar"] [data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]){--a:#f87171}
section[data-testid="stSidebar"] [data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]){--a:#fbbf24}
section[data-testid="stSidebar"] [data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]){--a:#34d399}
section[data-testid="stSidebar"] [data-testid="stAlertContainer"] *{color:#e6e9ef!important;font-size:12.5px!important;line-height:1.45!important}
section[data-testid="stSidebar"] [data-testid="stAlertContainer"]{padding:10px 12px!important}
/* Territorial y Logística conservan su color propio (la regla general de botones del menú los dejaba grises) */
section[data-testid="stSidebar"] .st-key-switch_to_territorial button,
section[data-testid="stSidebar"] .st-key-switch_to_logistica button{
  background:color-mix(in srgb,var(--t) 16%,#111729)!important;border:1px solid color-mix(in srgb,var(--t) 45%,transparent)!important;
  padding:0 6px!important}
section[data-testid="stSidebar"] .st-key-switch_to_territorial button p,
section[data-testid="stSidebar"] .st-key-switch_to_logistica button p{color:color-mix(in srgb,var(--t) 45%,#fff)!important;
  white-space:nowrap!important;font-size:12px!important}
/* Selector Claro/Oscuro y demás radios del menú */
section[data-testid="stSidebar"] div[role="radiogroup"]{background:rgba(255,255,255,.05)!important;border-color:rgba(255,255,255,.1)!important}
section[data-testid="stSidebar"] code{background:rgba(255,255,255,.08)!important;color:#c7ccff!important}
@media (prefers-reduced-motion:reduce){
  section[data-testid="stSidebar"]::before,.st-key-app_mando::before,.rail-base-ceja i,
  .st-key-nav_secciones .stButton button[kind="primary"]::after{animation:none!important}
}
</style>"""


def tecno_css() -> str:
    """La capa «instrumento»: lo que hace que el panel se lea como un tablero de control.

    - Botones principales con letra blanca siempre y un brillo de la sección.
    - Rótulos en letra monoespaciada (`--font-mono`, del sistema: no descarga nada).
    - La página empieza arriba: sin la franja vacía de Streamlit encima.
    - El menú lateral con más ancho útil, el buscador de pantallas y, bajo cada sección, los nombres
      de sus vistas.
    - La pantalla de carga (ui/components/carga.py).
    Va de última y no redefine los tokens de :root. Los colores de marca son los índigos de siempre
    (así «Color del panel» los tiñe); el cian #22d3ee es solo una luz, nunca un estado."""
    return """<style>
/* ── Botones principales ─────────────────────────────────────────────── */
.stButton>button[kind="primary"],.stButton>button[kind="primary"] p,.stButton>button[kind="primary"] span,
[data-testid="stTooltipHoverTarget"]>button[kind="primary"],[data-testid="stTooltipHoverTarget"]>button[kind="primary"] p,
[data-testid="stDownloadButton"] button[kind="primary"],[data-testid="stDownloadButton"] button[kind="primary"] p,
[data-testid="stFormSubmitButton"] button[kind="primary"] p{color:#fff!important}
[data-testid="stMain"] .stButton>button[kind="primary"]{
  background:linear-gradient(115deg,#4338ca 0%,#4f46e5 45%,#6366f1 100%)!important;
  box-shadow:0 8px 22px rgba(79,70,229,.32),inset 0 1px 0 rgba(255,255,255,.28)!important}
[data-testid="stMain"] .st-key-nav_barra .stButton>button[kind="primary"]{
  background:linear-gradient(115deg,color-mix(in srgb,var(--c,#4f46e5) 88%,#000),var(--c,#4f46e5) 55%,color-mix(in srgb,var(--c,#4f46e5) 74%,#22d3ee))!important;
  box-shadow:0 8px 20px color-mix(in srgb,var(--c,#4f46e5) 38%,transparent),inset 0 1px 0 rgba(255,255,255,.3)!important}

/* Ventanas (st.dialog): van fuera del panel, así que toman el fondo y la letra del tema aquí */
[data-testid="stDialog"] [role="dialog"]{background:var(--panel)!important;color:var(--text)!important}
[data-testid="stDialog"] [role="dialog"]>button,[data-testid="stDialog"] button[aria-label="Close"]{color:var(--text)!important}
/* El color de la sección cuando es LETRA: en oscuro se aclara (el índigo sobre azul noche no se leía) */
[data-testid="stAppViewContainer"],[data-testid="stMain"],[data-testid="stDialog"]{--vista-txt:color-mix(in srgb,var(--vista,var(--blue)),#fff var(--aclara,0%))}
[class*="st-key-ini_p_"][class*="_neutro"] .ini-tit b{color:var(--vista-txt)!important}

/* ── El gráfico, pegado a su encabezado: una sola tarjeta ────────────── */
[data-testid="stElementContainer"]:has(.pbi-visual):has(+[data-testid="stElementContainer"] .stPlotlyChart) .pbi-visual{
  margin-bottom:0!important;border-bottom:0!important;border-radius:var(--radius-lg) var(--radius-lg) 0 0!important}
[data-testid="stElementContainer"]:has(.pbi-visual)+[data-testid="stElementContainer"]:has(.stPlotlyChart){margin-bottom:.6rem}
[data-testid="stElementContainer"]:has(.pbi-visual)+[data-testid="stElementContainer"] .stPlotlyChart{margin:0!important;border-top:0!important;
  border-radius:0 0 var(--radius-lg) var(--radius-lg)!important}

/* ── Rótulos de instrumento ──────────────────────────────────────────── */
.pl-ceja,.rail-base-ceja,.sidebar-section-label,.app-hero-kicker,.pie-paso,.rd-mov .rd-h4{font-family:var(--font-mono)!important}
.pl-conc{overflow:hidden}
.pl-conc::before{content:"";position:absolute;inset:0;pointer-events:none;
  background:linear-gradient(color-mix(in srgb,var(--pl-c,var(--vista)) 13%,transparent) 1px,transparent 1px) 0 0/100% 26px,
    linear-gradient(90deg,color-mix(in srgb,var(--pl-c,var(--vista)) 13%,transparent) 1px,transparent 1px) 0 0/26px 100%;
  -webkit-mask-image:linear-gradient(270deg,#000,transparent 55%);mask-image:linear-gradient(270deg,#000,transparent 55%)}
.pl-conc>*{position:relative}

/* ── Encabezado de marca (antes de abrir un archivo) ─────────────────── */
.app-hero{background:radial-gradient(620px 320px at 96% -30%,rgba(79,70,229,.6),transparent 62%),
    radial-gradient(480px 320px at -6% 130%,rgba(34,211,238,.24),transparent 60%),linear-gradient(150deg,#070b18,#0c1330 55%,#070b18)!important;
  border-radius:22px;padding:26px 30px;margin:4px 0 12px}

/* ── La página empieza arriba (pantallas anchas) ─────────────────────── */
[data-testid="stHeader"]{pointer-events:none}
[data-testid="stHeader"] button,[data-testid="stHeader"] a,[data-testid="stHeader"] [data-testid="stStatusWidget"]{pointer-events:auto}
@media (min-width:901px){
  [data-testid="stMain"] .block-container{padding-top:1.1rem!important}
  /* Con el menú cerrado, su botón para abrirlo queda arriba a la izquierda: se le deja el lugar */
  [data-testid="stApp"]:has(section[data-testid="stSidebar"][aria-expanded="false"]) [data-testid="stMain"] .block-container{padding-top:3.3rem!important}
  [data-testid="stLayoutWrapper"]:has(> .st-key-nav_barra){top:.5rem}
  section[data-testid="stSidebar"] [data-testid="stSidebarHeader"]{height:2.1rem!important;min-height:0!important;margin:0!important;padding:6px 10px 0!important}
}
/* Los `<style>` sueltos ocupaban una fila con su espacio cada uno: el hueco sobre el contenido */
[data-testid="stMain"] [data-testid="stElementContainer"]:has(>.stMarkdown style:only-child),
[data-testid="stMain"] [data-testid="stElementContainer"]:has([data-testid="stMarkdownContainer"]>style:only-child){display:none}
.st-key-carga{position:absolute!important;height:0!important;min-height:0!important;overflow:visible}

/* ── Menú lateral ────────────────────────────────────────────────────── */
section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"]{padding:0 0 28px!important}
section[data-testid="stSidebar"] [data-testid="stSidebarContent"]{padding-left:0!important;padding-right:0!important}
section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"]>div{padding-left:16px!important;padding-right:16px!important}
/* El buscador de arriba: su lista cae por encima de todo; los botones que pulsa no se ven ni reciben el foco */
.st-key-app_mando{z-index:995}
.st-key-bus_botones{position:absolute!important;width:1px!important;height:1px!important;overflow:hidden!important;visibility:hidden!important}
[data-testid="stElementContainer"]:has(>.st-key-bus_botones),[data-testid="stLayoutWrapper"]:has(>.st-key-bus_botones){position:absolute!important}
section[data-testid="stSidebar"] .st-key-nav_secciones .stButton button{border-radius:10px!important}
section[data-testid="stSidebar"] .st-key-nav_secciones .stButton button[kind="primary"]::before{content:"";position:absolute;left:0;top:9px;bottom:9px;
  width:3px;border-radius:0 3px 3px 0;background:#22d3ee;box-shadow:0 0 12px #22d3ee}
.st-key-nav_secciones [class*="st-key-nav_sec_"] button p::after{color:#9aa6c4}
section[data-testid="stSidebar"] .st-key-switch_to_territorial button,
section[data-testid="stSidebar"] .st-key-switch_to_logistica button{min-width:0}
.sidebar-grupo{display:flex;align-items:center;gap:10px;margin:14px 0 2px;font-family:var(--font-mono);font-size:10.5px;font-weight:700;
  letter-spacing:.12em;text-transform:uppercase;color:#8f98ab!important}
.sidebar-grupo::after{content:"";flex:1;height:1px;background:linear-gradient(90deg,rgba(148,163,255,.35),transparent)}

[data-testid="stMain"] .st-key-nav_ruta .stButton button{border:0!important;background:transparent!important;box-shadow:none!important}
.st-key-nav_barra{margin-bottom:2px!important}
.st-key-nav_ruta [data-testid="stMarkdownContainer"],.st-key-nav_pie [data-testid="stMarkdownContainer"]{margin-bottom:0!important}
section[data-testid="stSidebar"] .sidebar-section-label{letter-spacing:.12em;text-transform:uppercase;font-size:10.5px}
/* Los desplegables («Filtros», «Ajustar la lectura»): con el tema del panel, también en oscuro. Con un
   chat en la página (el Asistente) Streamlit no usa `stMain`, sino `stAppScrollToBottomContainer` */
:is([data-testid="stMain"],[data-testid="stAppScrollToBottomContainer"]) [data-testid="stPopover"] button{background:var(--panel)!important;color:var(--text)!important;border:1px solid var(--line)!important}
:is([data-testid="stMain"],[data-testid="stAppScrollToBottomContainer"]) [data-testid="stPopover"] button *{color:var(--text)!important}
:is([data-testid="stMain"],[data-testid="stAppScrollToBottomContainer"]) [data-testid="stPopover"] button:hover{border-color:var(--vista,var(--blue))!important}

[data-testid="stChatInput"]>div{background:var(--panel)!important}
[data-testid="stChatInput"] textarea{border:0!important;box-shadow:none!important;outline:0!important;background:transparent!important;color:var(--text)!important}
/* Los años por comparar: en el celular van de a dos por renglón */
@media (max-width:640px){.st-key-aa_controles [data-testid="stHorizontalBlock"]{flex-direction:row!important;flex-wrap:wrap!important;gap:8px!important}
  .st-key-aa_controles [data-testid="stColumn"]{flex:1 1 calc(50% - 8px)!important;min-width:0!important;width:auto!important}}

/* ── Atajos del Inicio ───────────────────────────────────────────────── */
.st-key-ini_atajos{flex-wrap:wrap!important;gap:8px!important;margin:0 0 6px;align-items:center}
.st-key-ini_atajos>div{flex:0 0 auto!important;width:auto!important}
.st-key-ini_atajos .stButton button{min-height:38px;border-radius:10px!important;padding:0 14px;background:var(--panel)!important;
  border:1px solid color-mix(in srgb,var(--c,var(--vista)) 40%,var(--line))!important;box-shadow:inset 3px 0 0 var(--c,var(--vista)),var(--shadow-sm)!important}
.st-key-ini_atajos .stButton button p{color:var(--text)!important;font-weight:700;font-size:13px!important}
.st-key-ini_atajos .stButton button:hover{background:color-mix(in srgb,var(--c,var(--vista)) 12%,var(--panel))!important}
.atajos-t{font-family:var(--font-mono);font-size:11px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:var(--muted)!important}

/* ── Pantalla de carga ───────────────────────────────────────────────── */
.carga{position:fixed;inset:0;z-index:1000000;display:grid;place-items:center;pointer-events:none;color:#eef1f7;
  background:radial-gradient(900px 520px at 82% 0,rgba(79,70,229,.5),transparent 62%),radial-gradient(700px 520px at 8% 100%,rgba(34,211,238,.2),transparent 60%),
    linear-gradient(rgba(148,163,255,.07) 1px,transparent 1px) 0 0/100% 36px,linear-gradient(90deg,rgba(148,163,255,.07) 1px,transparent 1px) 0 0/36px 100%,#070b18;
  animation:carga-entra .3s ease both,carga-sale .5s ease 90s forwards}
.carga-caja{display:flex;flex-direction:column;align-items:center;gap:8px;text-align:center;padding:20px}
.carga svg{width:210px;height:210px}
.carga .aro{fill:none;stroke:rgba(148,163,255,.25);stroke-width:1}
.carga .marcas line{stroke:#22d3ee;stroke-width:2.6;stroke-linecap:round;animation:carga-marca 2.4s ease-in-out infinite}
.carga .aguja{transform-box:view-box;transform-origin:110px 110px;animation:carga-aguja 2.4s cubic-bezier(.45,.05,.3,1) infinite alternate}
.carga .aguja line{stroke:#fff;stroke-width:3.4;stroke-linecap:round}.carga .eje{fill:#fff}
.carga-tit{font-family:var(--font-display);font-size:24px;font-weight:800;color:#fff!important}
.carga-arch{font-family:var(--font-mono);font-size:12.5px;color:#9fb0ff!important;max-width:80vw;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.carga ol{list-style:none;margin:10px 0 0!important;padding:0!important;display:grid;gap:5px}
.carga li{font-size:13.5px!important;color:#cdd6ee!important;opacity:.35;animation:carga-paso 6s ease-in-out calc(var(--i) * 1.5s) infinite}
@keyframes carga-entra{from{opacity:0}}
@keyframes carga-sale{to{opacity:0;visibility:hidden}}
@keyframes carga-aguja{from{transform:rotate(150deg)}to{transform:rotate(390deg)}}
@keyframes carga-marca{0%,100%{opacity:.18}50%{opacity:1}}
@keyframes carga-paso{0%,40%,100%{opacity:.35}8%,26%{opacity:1}}
@media (max-width:900px){.app-hero{padding:18px 18px}}
@media (max-width:640px){
  /* Los atajos, en una fila que se desliza; el botón del tema, solo el ícono */
  .st-key-ini_atajos{flex-wrap:nowrap!important;overflow-x:auto;scrollbar-width:none;padding-bottom:4px}
  .st-key-ini_atajos::-webkit-scrollbar{display:none}
  .st-key-nav_secciones_movil{margin-top:6px}
  .st-key-app_mando [data-testid="stHorizontalBlock"]>[data-testid="stColumn"]:has(.st-key-top_tema){flex:0 0 44px!important;order:3}
  /* La guía sube junto a la pregunta: abajo dejaba sin espacio a «Exportar» */
  .st-key-app_mando [data-testid="stHorizontalBlock"]>[data-testid="stColumn"]:not(:first-child){order:2}
  .st-key-app_mando [data-testid="stHorizontalBlock"]>[data-testid="stColumn"]:first-child{flex:1 1 calc(100% - 54px)!important;order:0}
  .st-key-app_mando [data-testid="stHorizontalBlock"]>[data-testid="stColumn"]:has(.st-key-top_guia){flex:0 0 44px!important;order:1}
  .st-key-app_mando [data-testid="stHorizontalBlock"]>[data-testid="stColumn"]:has(.st-key-top_asistente){flex:1.25 1 0!important}}
@media (prefers-reduced-motion:reduce){.carga *,.carga{animation:none!important}.carga li{opacity:1}}
</style>"""


def _mezcla(hex_a: str, hex_b: str, t: float) -> str:
    a = [int(hex_a.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    b = [int(hex_b.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


def _rgb(hex_c: str) -> str:
    return ",".join(str(int(hex_c.lstrip("#")[i:i + 2], 16)) for i in (0, 2, 4))


def reemplazos_de_color(color: str | None) -> list[tuple[str, str]]:
    """Los tonos de la marca (la familia índigo del tema) y su equivalente en el color elegido.
    Solo la marca: el verde, el ámbar y el rojo del semáforo no se tocan."""
    if not color:
        return []
    import colorsys
    c = color.lower()
    r, g, b = (int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))
    h, _l, s = colorsys.rgb_to_hls(r, g, b)
    blanco, negro, fondo_oscuro = "#ffffff", "#000000", "#070b16"
    claro, mas_claro, oscuro, mas_oscuro = (_mezcla(c, blanco, .18), _mezcla(c, blanco, .4), _mezcla(c, negro, .15),
                                            _mezcla(c, negro, .3))
    claro_dark, mas_claro_dark = _mezcla(c, blanco, .3), _mezcla(c, blanco, .5)
    return [
        ("#4f46e5", c), ("#6366f1", claro), ("#818cf8", mas_claro), ("#4338ca", oscuro), ("#3730a3", mas_oscuro),
        ("#7c3aed", _mezcla(c, negro, .25)), ("#7c74f6", claro), ("#eef0ff", _mezcla(c, blanco, .92)),
        ("#c7ccff", _mezcla(c, blanco, .7)), ("#8b83ff", claro_dark), ("#a5a0ff", mas_claro_dark),
        ("#25244a", _mezcla(c, fondo_oscuro, .75)), ("79,70,229", _rgb(c)), ("139,131,255", _rgb(claro_dark)),
        # El deslizador sale en el índigo del tema (tono 243°): se gira hasta el color elegido, con su saturación.
        ("hue-rotate(0deg) saturate(1)", f"hue-rotate({(h * 360 - 243) % 360:.0f}deg) saturate({max(.15, s) / .76:.2f})"),
    ]


def tenir(css: str, color: str | None, extra: list[tuple[str, str]] | None = None) -> str:
    """El CSS del tema con la marca en el color elegido (sin distinguir mayúsculas).

    Una sola pasada: reemplazar tono por tono encadenaba los cambios (con «🍇 Morado» el #7c3aed recién
    puesto se volvía a oscurecer). `extra` suma equivalencias propias de los informes."""
    import re as _re
    pares = reemplazos_de_color(color) + list(extra or [])
    if not pares:
        return css
    tabla = {viejo.lower(): nuevo for viejo, nuevo in pares}
    patron = _re.compile("|".join(_re.escape(v) for v in sorted(tabla, key=len, reverse=True)), _re.I)
    return patron.sub(lambda m: tabla[m.group(0).lower()], css)


def inject_theme(dark: bool) -> None:
    """Punto de entrada único: inyecta el tema completo (tokens + clases).
    Sustituye a los dos `st.markdown(...)` que antes vivían inline en
    `app.py`. Con un «Color del panel» elegido (⚙️ Ajustes), la marca se tiñe de ese color."""
    from ui.components.colores import color_elegido
    from ui.styles.orbita import orbita_css
    color = color_elegido()
    for css in (base_layer_css(dark), components_css(), pulido_css(), adaptable_css(), consola_css(), tecno_css(), orbita_css()):
        st.markdown(tenir(css, color), unsafe_allow_html=True)
    if dark:
        # Las tablas (st.dataframe) se dibujan en un lienzo con el tema propio
        # de Streamlit, que es el claro (config.toml): en modo oscuro salían
        # blancas. Se invierten los colores del lienzo (y se gira el tono para
        # conservar los colores de las barras de progreso).
        st.markdown('<style>[data-testid="stDataFrame"]{filter:invert(.9) hue-rotate(180deg);'
                    'background:#ffffff!important;border-color:#d8dce6!important}</style>', unsafe_allow_html=True)
