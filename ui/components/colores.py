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

# (palabra clave de la etiqueta, color). Se busca por palabra clave porque
# las etiquetas llevan emoji («📋 Resumen») y algunas cambian con el modo.
_COLORES = (
    ("inicio", "#4F46E5"),          # índigo de marca: la portada del panel
    ("tablero del mes", "#4F46E5"),  # el tablero del mes: el mismo índigo de la portada
    ("avance del mes", "#1D4ED8"),  # azul profundo: el avance contra la meta
    ("resumen", "#2563EB"),         # azul
    ("descripci", "#2563EB"),
    ("qué atacar", "#EA580C"),      # naranja: acción
    ("brechas de mezcla", "#7C3AED"),  # violeta: oportunidades de producto
    ("cómo vamos", "#1D4ED8"),      # azul profundo: el informe del día
    ("archivos unidos", "#57534E"),  # piedra: de dónde salió la base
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
    de los gráficos de PowerPoint y Excel, el violeta de comparación, el rojo de Plotly y el verde azulado
    del informe territorial."""
    from ui.styles.theme import _mezcla
    c = color.lower()
    blanco, negro = "#ffffff", "#000000"
    return [
        ("#a5b4fc", _mezcla(c, blanco, .55)), ("#c4b5fd", _mezcla(c, blanco, .6)), ("#eef2ff", _mezcla(c, blanco, .92)),
        ("#2a78d6", _mezcla(c, negro, .2)), ("#bfd6f3", _mezcla(c, blanco, .7)),
        ("#e4002b", c), ("#a80e1f", _mezcla(c, negro, .3)), ("#ee5a72", _mezcla(c, blanco, .3)),
        ("#f28fa0", _mezcla(c, blanco, .5)), ("#f8c4cd", _mezcla(c, blanco, .72)),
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
