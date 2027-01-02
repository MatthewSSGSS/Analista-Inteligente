"""«¿Qué quieres ver?»: un solo buscador, arriba, para ubicarse en el panel.

Se escribe lo que uno quiere con sus palabras («año pasado», «mapa», «quién va mal») y se abre la pantalla. Lo que no es una
pantalla se puede usar para filtrar los datos o preguntárselo al Asistente. Las opciones salen de `core/buscador.py`; la lista
y el orden, de `ui/web/buscador.js`. Sin componentes de JavaScript se dibuja una lista normal con las mismas frases.
"""
from __future__ import annotations

import streamlit as st

from core.idioma import t
from ui.components import iconos
from ui.components.colores import color_de, slug
from ui.components.escena import NO_DISPONIBLE, escena

CLAVE = "buscador_js"
VISTA_ANIOS = "🆚 Año contra año"          # la misma de ui/layouts/tabs.py
CLAVE_TEXTO = "natural_query_search"      # «Buscar en los datos», dentro de Filtros


def _filtrar(texto: str) -> None:
    st.session_state[CLAVE_TEXTO] = texto


def _comparar_anios(abrir, texto: str) -> None:
    """«2024 2023»: abre Año contra año con esos dos años ya elegidos."""
    partes = texto.split()
    if len(partes) != 2 or not all(p.isdigit() for p in partes):
        return
    a, aa = map(int, partes)
    st.session_state["rd_aa_preferencias"] = {"anio": a, "contra": aa}
    for clave, valor in (("rd_aa_anio", a), ("rd_aa_contra", aa)):
        if clave in st.session_state:      # la vista ya está abierta: manda el control que está en pantalla
            st.session_state[clave] = valor
    st.session_state.pop("rd_aa_hasta", None)
    abrir(VISTA_ANIOS)


def _al_elegir(abrir, preguntar) -> None:
    valor = getattr(st.session_state.get(CLAVE), "accion", None)
    if not isinstance(valor, dict):
        return
    texto = str(valor.get("texto") or "").strip()[:300]
    accion = {"ir": abrir, "filtrar": _filtrar, "preguntar": preguntar,
              "anios": lambda x: _comparar_anios(abrir, x)}.get(valor.get("tipo"))
    if texto and accion:
        accion(texto)


def buscador(opciones: list[dict], abrir, preguntar, anios=()) -> None:
    """`opciones` de `core/buscador.opciones`. `abrir(vista)` y `preguntar(texto)` corren antes de volver a dibujar.
    `anios`: los del archivo, para que «2024 vs 2023» abra la comparación con esos dos."""
    datos = {
        "opciones": [{**o, "icono": iconos.clave(o["vista"]), "color": color_de(o["vista"]), "boton": f"bus_{slug(o['vista'])}"} for o in opciones],
        "anios": [int(a) for a in anios],
        "vista_anios": VISTA_ANIOS,
        "rotulos": {
            "anios": t("Comparar [a] contra [b]"),
            "sin_anio": t("Tu archivo solo trae: [x]"),
            "etiqueta": t("Buscar en el panel"),
            "pista": t("¿Qué quieres ver? Escribe: año pasado, mapa, clientes…"),
            "pista_corta": t("¿Qué quieres ver?"),
            "populares": t("Lo más buscado"),
            "resultados": t("Esto es lo que encontré"),
            "nada": t("Ninguna pantalla se llama así, pero puedes:"),
            "filtrar": t("Ver solo los datos con «[x]»"),
            "filtrar_sub": t("Filtra todo el panel"),
            "preguntar": t("Preguntarle al Asistente: «[x]»"),
            "preguntar_sub": t("Responde con las cifras de tu archivo"),
        },
    }
    if escena("buscador", datos, clave=CLAVE, al_cambiar=lambda: _al_elegir(abrir, preguntar)) is NO_DISPONIBLE:
        _clasico(opciones, abrir)
        return
    # El clic pulsa un botón normal de Streamlit, escondido: funciona igual en todos los despliegues.
    with st.container(key="bus_botones"):
        for vista in dict.fromkeys(o["vista"] for o in opciones):
            st.button(t(vista), key=f"bus_{slug(vista)}", on_click=abrir, args=(vista,))


def _clasico(opciones: list[dict], abrir) -> None:
    def _ir():
        elegida = st.session_state.get("nav_buscar")
        if elegida is not None:
            abrir(opciones[elegida]["vista"])
            st.session_state["nav_buscar"] = None

    st.selectbox(t("Buscar en el panel"), range(len(opciones)), index=None, key="nav_buscar", on_change=_ir,
                 format_func=lambda i: f"{opciones[i]['icono']} {opciones[i]['texto']} · {opciones[i]['donde']}",
                 placeholder=t("¿Qué quieres ver? Escribe: año pasado, mapa, clientes…"), label_visibility="collapsed")
