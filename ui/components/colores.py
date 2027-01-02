"""El color de cada sección del panel.

Cada vista tiene su color: la pestaña activa de la barra, los acentos de la
página (cejas de sección, franja de la tarjeta «Analizando», bordes de los
gráficos) y las pantallas animadas se tiñen con él, así se sabe dónde se
está de un vistazo. Verde y rojo NO se usan como color de sección: quedan
reservados para «va bien» y «va mal».
"""
from __future__ import annotations

import re
from contextlib import contextmanager
from contextvars import ContextVar
from functools import lru_cache

# (palabra clave de la etiqueta, color). Se busca por palabra clave porque
# las etiquetas llevan emoji («📋 Resumen») y algunas cambian con el modo.
_COLORES = (
    ("inicio", "#4F46E5"),          # índigo de marca: la portada del panel
    ("tablero del mes", "#4F46E5"),  # el tablero del mes: el mismo índigo de la portada
    ("año contra año", "#0E7490"),  # azul verdoso: este año al lado del anterior
    ("avance del mes", "#1D4ED8"),  # azul profundo: el avance contra la meta
    ("resumen", "#2563EB"),         # azul
    ("descripci", "#2563EB"),
    ("qué atacar", "#EA580C"),      # naranja: acción
    ("brechas de mezcla", "#7C3AED"),  # violeta: oportunidades de producto
    ("cómo vamos", "#1D4ED8"),      # azul profundo: el informe del día
    ("archivos unidos", "#57534E"),  # piedra: de dónde salió la base
    ("de dónde sale", "#4338CA"),   # índigo profundo: la cuenta detrás de una cifra
    ("no cuadra", "#9333EA"),       # púrpura: dos cifras frente a frente
    ("automático", "#0E7490"),      # cian petróleo: lo que pasa sin nadie mirando
    ("qué usar", "#64748B"),        # gris azulado: depurar la base
    ("cómo va", "#7C3AED"),         # morado
    ("analítica", "#7C3AED"),
    ("canales", "#0D9488"),         # verde azulado
    ("proyecci", "#0369A1"),        # azul petróleo
    ("metas del próximo mes", "#0E7490"),  # azul verdoso: metas sugeridas
    ("simulador", "#6D28D9"),       # violeta: probar escenarios
    ("clientes", "#7C3AED"),        # morado: cartera de clientes
    ("mensajes del día", "#0E7490"),  # azul verdoso: mensajes listos para el equipo
    ("compromisos", "#7C5A9E"),  # violeta apagado: seguimiento de acciones
    ("georref", "#0891B2"),         # cian
    ("seguimiento", "#0284C7"),     # azul cielo
    ("asistente", "#C026D3"),       # fucsia
    ("exportar", "#475569"),        # pizarra
    ("estructura", "#B45309"),      # ámbar oscuro
    ("comparar personas", "#DB2777"),
    ("comparar archivos", "#0E7490"),
    ("varias hojas", "#D97706"),
    ("datos", "#475569"),
    ("calidad", "#0F766E"),
    ("columnas", "#854D0E"),       # café: corregir la lectura
    ("ordenar", "#A16207"),
    ("a fondo", "#BE185D"),         # frambuesa: el análisis a fondo        # ocre: ordenar y corregir el archivo
    ("comparar periodos", "#0D9488"),
    ("mes a mes", "#9A3412"),       # óxido: el informe anterior al lado
    ("mis alertas", "#CA8A04"),     # dorado: la campana
    ("anomal", "#BE123C"),
    ("finanzas", "#047857"),
    ("vista principal", "#2563EB"),
)
POR_DEFECTO = "#4F46E5"

# «Color del panel» (⚙️ Ajustes): solo estético. Un color elegido tiñe la marca y TODAS las secciones;
# el semáforo (verde, ámbar, rojo = bien, en riesgo, mal) no cambia nunca.
POR_SECCION = "🎨 Un color por sección (el de siempre)"
PALETAS = {
    POR_SECCION: None,
    "🟣 Índigo": "#4F46E5",
    "🔵 Azul": "#2563EB",
    "🔷 Celeste": "#0284C7",
    "🌊 Turquesa": "#0D9488",
    "🟢 Verde": "#16A34A",
    "🍇 Morado": "#7C3AED",
    "🌸 Rosa": "#DB2777",
    "🔴 Rojo": "#DC2626",
    "🟠 Naranja": "#EA580C",
    "🟡 Ámbar": "#D97706",
    "⚫ Grafito": "#475569",
}
CLAVE_ESTADO = "color_panel"


def color_elegido() -> str | None:
    """El color único que la persona eligió para el panel, o None (un color por sección)."""
    try:
        import streamlit as st
        return PALETAS.get(st.session_state.get(CLAVE_ESTADO) or POR_SECCION)
    except Exception:
        return None


def color_de(etiqueta: str | None) -> str:
    elegido = color_elegido()
    if elegido:
        return elegido
    t = str(etiqueta or "").lower()
    return next((c for clave, c in _COLORES if clave in t), POR_DEFECTO)


def slug(etiqueta: str) -> str:
    """Clave estable y válida para CSS a partir de la etiqueta («📋 Resumen» → «resumen»)."""
    import unicodedata
    t = unicodedata.normalize("NFKD", str(etiqueta)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", t).strip("_") or "vista"


def color_activo() -> str:
    """El color de la vista que se está mirando (para las pantallas y cabeceras)."""
    try:
        import streamlit as st
        return color_de(st.session_state.get("nav_vista"))
    except Exception:
        return POR_DEFECTO


# ── El color de los informes descargados ────────────────────────────────────
# Con un «Color del panel» elegido, los HTML, el interactivo, la presentación, los PDF y el Excel salen en ese
# color: `preparar_y_descargar` arma cada archivo dentro de `informe_en_color(color_elegido())` y los informes
# piden sus tonos de marca con `tono` (o tiñen su CSS con `tenir_informe`). Sin color elegido no cambia nada
# (el índigo de siempre). Es una ContextVar: cada sesión de Streamlit corre en su hilo y no pisa la de otra.
# El semáforo (verde, ámbar, rojo) no se toca nunca.
_COLOR_INFORME: ContextVar[str | None] = ContextVar("color_informe", default=None)
_HEX_RE = re.compile(r"#[0-9a-fA-F]{6}(?![0-9a-fA-F])")


@contextmanager
def informe_en_color(color: str | None):
    """Lo que se arme dentro sale con `color` como marca (None = el índigo de siempre)."""
    token = _COLOR_INFORME.set(color or None)
    try:
        yield
    finally:
        _COLOR_INFORME.reset(token)


def color_informe() -> str | None:
    return _COLOR_INFORME.get()


def _extras(color: str) -> list[tuple[str, str]]:
    """Tonos de marca que usan los informes y no el tema: el índigo claro de las barras sin meta, la serie azul
    de los gráficos de PowerPoint y Excel, el violeta de comparación y el verde azulado del informe
    territorial. El rojo no está: en un informe, como en el panel, rojo es «va mal»."""
    from ui.styles.theme import _mezcla
    c = color.lower()
    blanco, negro = "#ffffff", "#000000"
    return [
        ("#a5b4fc", _mezcla(c, blanco, .55)), ("#c4b5fd", _mezcla(c, blanco, .6)), ("#eef2ff", _mezcla(c, blanco, .92)),
        ("#2a78d6", _mezcla(c, negro, .2)), ("#bfd6f3", _mezcla(c, blanco, .7)),
        ("#c7d2fe", _mezcla(c, blanco, .7)), ("#e0e7ff", _mezcla(c, blanco, .85)), ("#1e1b4b", _mezcla(c, negro, .65)),
        ("#0f8a85", c), ("#13324a", _mezcla(c, "#0f172a", .7)),
    ]


def _equivalentes(color: str) -> dict[str, str]:
    """{hex de marca en minúsculas: su equivalente} (solo los hex: sirve en textos con datos)."""
    from ui.styles.theme import reemplazos_de_color
    pares = [p for p in reemplazos_de_color(color) if p[0].startswith("#")] + _extras(color)
    return {viejo.lower(): nuevo.lower() for viejo, nuevo in pares}


def tono(hex_defecto: str) -> str:
    """`hex_defecto` (un tono de la marca) en el color del informe en curso, con el mismo formato
    («4F46E5» o «#4f46e5»). Sin color elegido, o si no es un tono de la marca, vuelve igual."""
    color = _COLOR_INFORME.get()
    if not color:
        return hex_defecto
    limpio = str(hex_defecto).lstrip("#")
    nuevo = _equivalentes(color).get("#" + limpio.lower())
    if not nuevo:
        return hex_defecto
    nuevo = nuevo.lstrip("#")
    if any(ch.isupper() for ch in limpio):
        nuevo = nuevo.upper()
    return ("#" if str(hex_defecto).startswith("#") else "") + nuevo


def tenir_hex(texto: str) -> str:
    """Cambia solo los «#rrggbb» de la marca: seguro en HTML que lleva datos (un gráfico con sus números)."""
    color = _COLOR_INFORME.get()
    if not color or not texto:
        return texto
    tabla = _equivalentes(color)

    def cambio(m):
        nuevo = tabla.get(m.group(0).lower())
        if not nuevo:
            return m.group(0)
        return nuevo.upper() if any(ch.isupper() for ch in m.group(0)[1:]) else nuevo
    return _HEX_RE.sub(cambio, texto)


def tenir_informe(css: str) -> str:
    """CSS o JS de un informe (sin datos adentro) con la marca en el color del informe en curso."""
    color = _COLOR_INFORME.get()
    if not color:
        return css
    from ui.styles.theme import tenir
    return tenir(css, color, extra=_extras(color))


# ── El color de los gráficos ────────────────────────────────────────────────
# Plotly no lee variables CSS: sus figuras se arman con el índigo de la marca (`charts.PRIMARY`) y se tiñen justo
# antes de dibujarlas, así un gráfico guardado en caché nunca se queda con el color anterior.
# Claves con datos de la persona: ahí no se cambia nada aunque un texto parezca un color.
_DATOS_DE_FIGURA = {"x", "y", "z", "customdata", "text", "hovertext", "labels", "parents", "ids", "values", "locations",
                    "lat", "lon", "name", "ticktext", "tickvals", "template", "meta", "legendgroup"}
_PARECIDOS = 17          # distancia (OKLab × 100) por debajo de la cual dos colores de una serie se confunden
_REPUESTOS = ("#4F46E5", "#92400E", "#F97316", "#475569")


def _oklab(color: str) -> tuple[float, float, float]:
    r, g, b = (c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
               for c in (int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)))
    l, m, s = (v ** (1 / 3) for v in (.4122214708 * r + .5363325363 * g + .0514459929 * b,
                                      .2119034982 * r + .6806995451 * g + .1073969566 * b,
                                      .0883024619 * r + .2817188376 * g + .6299787005 * b))
    return (.2104542553 * l + .793617785 * m - .0040720468 * s, 1.9779984951 * l - 2.428592205 * m + .4505937099 * s,
            .0259040371 * l + .7827717662 * m - .808675766 * s)


def _distancia(a: str, b: str) -> float:
    return 100 * sum((p - q) ** 2 for p, q in zip(_oklab(a), _oklab(b))) ** .5


@lru_cache(maxsize=128)
def _mapa_graficos(color: str, oscuro: bool = False) -> dict[str, str]:
    """{color con que se arma el gráfico: color con que se dibuja}.

    El primer color de las series es el del panel; si otro de la paleta se le parece, entra uno de repuesto."""
    from ui.styles.theme import _mezcla
    from visualization.charts import CATEGORY_PALETTE, PRIMARY
    c = (_mezcla(color, "#ffffff", .3) if oscuro else color).lower()
    blanco, negro = "#ffffff", "#000000"
    mapa = {PRIMARY.lower(): c, "#6366f1": _mezcla(c, blanco, .12), "#818cf8": _mezcla(c, blanco, .35),
            "#a5b4fc": _mezcla(c, blanco, .55), "#c7d2fe": _mezcla(c, blanco, .72), "#e0e7ff": _mezcla(c, blanco, .85),
            "#eef2ff": _mezcla(c, blanco, .92), "#1e1b4b": _mezcla(c, negro, .65)}
    usados = [c]
    for base in CATEGORY_PALETTE[1:]:
        elegido = base.lower()
        if _distancia(elegido, c) < _PARECIDOS:
            elegido = next((r.lower() for r in _REPUESTOS if all(_distancia(r, u) >= _PARECIDOS for u in usados)), elegido)
            mapa[base.lower()] = elegido
        usados.append(elegido)
    return mapa


def color_grafico(hex_defecto: str) -> str:
    """Un color de `CATEGORY_PALETTE` como se ve en pantalla (para los gráficos que no son de Plotly)."""
    return _mapa_graficos(color_activo(), _oscuro()).get(str(hex_defecto).lower(), hex_defecto)


def _oscuro() -> bool:
    try:
        import streamlit as st
        return st.session_state.get("theme_mode") == "dark"
    except Exception:
        return False


def tenir_figura(fig, color: str | None = None, oscuro: bool | None = None):
    """La figura de Plotly con la marca en el color del panel, o en el de la sección si no se eligió ninguno.

    Solo cambia colores de marca: los datos y el semáforo (verde, ámbar, rojo) quedan igual. Devuelve otra figura y
    nunca rompe un gráfico: si algo falla, sale como estaba."""
    if fig is None:
        return None
    try:
        import plotly.graph_objects as go
        mapa = _mapa_graficos(color or color_activo(), _oscuro() if oscuro is None else oscuro)
        marca = re.compile(r"(rgba?\()\s*79\s*,\s*70\s*,\s*229\b")
        c = mapa["#4f46e5"]
        rgb = ",".join(str(int(c[i:i + 2], 16)) for i in (1, 3, 5))

        def cambiar(valor):
            if isinstance(valor, str):
                if "#" in valor:
                    valor = _HEX_RE.sub(lambda m: mapa.get(m.group(0).lower(), m.group(0)), valor)
                return marca.sub(lambda m: m.group(1) + rgb, valor) if "79" in valor else valor
            if isinstance(valor, dict):
                return {k: (v if k in _DATOS_DE_FIGURA else cambiar(v)) for k, v in valor.items()}
            if isinstance(valor, (list, tuple)):
                return [cambiar(v) for v in valor]
            if getattr(valor, "dtype", None) is not None and valor.dtype == object:
                return [cambiar(v) for v in valor]
            return valor

        partes = fig.to_plotly_json()
        # Las anotaciones llevan su texto en «text», con colores de marca dentro del HTML: sí se tiñen.
        diseno = cambiar(partes.get("layout", {}))
        for nota in diseno.get("annotations") or []:
            if isinstance(nota.get("text"), str):
                nota["text"] = cambiar(nota["text"])
        return go.Figure(data=[cambiar(t) for t in partes.get("data", [])], layout=diseno, frames=partes.get("frames"))
    except Exception:
        return fig
