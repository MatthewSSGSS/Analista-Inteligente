"""Los íconos del panel: una sola familia de línea (Material Symbols, la que ya trae Streamlit: no se descarga nada).

Cada vista y cada sección tiene el suyo. Las etiquetas internas («🧲 Clientes») siguen llevando su emoji porque son la
clave de la navegación; en pantalla se dibuja `nombre()` (sin emoji) con `de()` al lado.
"""
from __future__ import annotations

import html
import re

# (palabra clave de la etiqueta, ícono). Se busca en orden, como los colores (ui/components/colores.py).
_VISTAS = (
    ("inicio", "home"), ("tablero del mes", "speed"), ("año contra año", "compare_arrows"), ("avance del mes", "trending_up"),  # idioma: no
    ("mis alertas", "notifications_active"), ("cómo va cada uno", "leaderboard"), ("clientes", "handshake"),  # idioma: no
    ("estructura", "account_tree"), ("seguimiento de un caso", "person_search"), ("seguimiento consolidado", "pin_drop"),  # idioma: no
    ("comparar personas", "compare"), ("comparar archivos", "difference"), ("comparar periodos", "date_range"), ("georref", "map"),
    ("a fondo", "troubleshoot"), ("canales", "hub"), ("resumen", "summarize"), ("descripci", "description"),
    ("anomal", "crisis_alert"), ("finanzas", "payments"), ("qué atacar", "ads_click"), ("brechas de mezcla", "extension"),  # idioma: no
    ("proyecci", "query_stats"), ("simulador", "science"), ("metas del próximo mes", "flag"), ("analítica", "biotech"),  # idioma: no
    ("mensajes del día", "forum"), ("compromisos", "task_alt"), ("mes a mes", "calendar_month"), ("archivos unidos", "join_inner"),  # idioma: no
    ("automático", "sync"), ("de dónde sale", "receipt_long"), ("no cuadra", "balance"), ("qué usar", "content_cut"),  # idioma: no
    ("ordenar", "cleaning_services"), ("calidad", "verified"), ("columnas", "view_column"), ("varias hojas", "layers"),  # idioma: no
    ("datos", "table_rows"), ("vista principal", "menu_book"), ("asistente", "smart_toy"), ("exportar", "ios_share"),
    ("guía", "explore"),  # idioma: no
)
_SECCIONES = {"hoy": "speed", "equipo": "groups", "donde": "public", "porque": "manage_search", "hacer": "bolt",
              "seguir": "checklist", "datos": "database"}
# La marca: barras dentro de una órbita.
LOGO = ('<svg viewBox="0 0 40 40" aria-hidden="true"><g fill="#fff"><rect x="12.5" y="20" width="4" height="8" rx="1.6"/>'
        '<rect x="18" y="15.5" width="4" height="12.5" rx="1.6"/><rect x="23.5" y="11" width="4" height="17" rx="1.6"/></g>'
        '<ellipse cx="20" cy="20" rx="18" ry="8.4" fill="none" stroke="#22d3ee" stroke-width="1.7" transform="rotate(-28 20 20)"/>'
        '<circle cx="35.6" cy="11.1" r="2.9" fill="#22d3ee"/></svg>')
_EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2190-\u21FF\u2300-\u27BF\u2B00-\u2BFF\uFE0F\u200D]+\\s*")


def clave(etiqueta: str | None, seccion: str | None = None) -> str:
    """El nombre del ícono («speed»)."""
    if seccion in _SECCIONES:
        return _SECCIONES[seccion]
    texto = str(etiqueta or "").lower()
    return next((i for palabra, i in _VISTAS if palabra in texto), "chevron_right")


def de(etiqueta: str | None, seccion: str | None = None) -> str:
    """Para `st.button(icon=...)`."""
    return f":material/{clave(etiqueta, seccion)}:"


def nombre(etiqueta: str) -> str:
    """«🗺️ Georreferenciación» → «Georreferenciación»."""
    return re.sub(r"^[^\w¿¡]+", "", str(etiqueta))


def sin_emoji(texto: str) -> str:
    """Un texto que cita pantallas («abre «🧲 Clientes»») sin los emojis: en el menú van con su ícono de línea."""
    return _EMOJI.sub("", str(texto))


def html_de(etiqueta: str | None, seccion: str | None = None, clase: str = "") -> str:
    """El mismo ícono dentro de HTML propio (los estilos de `.ic-m` están en el tema)."""
    return f'<span class="ic-m {html.escape(clase)}" aria-hidden="true" translate="no">{clave(etiqueta, seccion)}</span>'
