"""El color de cada sección del panel.

Cada vista tiene su color: la pestaña activa de la barra, los acentos de la
página (cejas de sección, franja de la tarjeta «Analizando», bordes de los
gráficos) y las pantallas animadas se tiñen con él, así se sabe dónde se
está de un vistazo. Verde y rojo NO se usan como color de sección: quedan
reservados para «va bien» y «va mal».
"""
from __future__ import annotations

import re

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
