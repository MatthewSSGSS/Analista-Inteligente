"""Preferencia de idioma de la sesión y controles de Streamlit."""
from __future__ import annotations

import streamlit as st

from core.idioma import IDIOMAS, fijar_idioma, idioma

ROTULO = "🌐 Idioma · Language"


def iniciar() -> None:
    codigo = st.query_params.get("lang", "es")
    fijar_idioma(codigo)
    st.session_state["idioma"] = idioma()


def elegir(codigo: str | None) -> None:
    if codigo in IDIOMAS and codigo != idioma():
        st.session_state["idioma"] = codigo
        st.query_params["lang"] = codigo
        st.rerun()


def seleccionar(clave: str, compacto: bool = False) -> None:
    opciones = list(IDIOMAS)
    codigo = st.radio(
        ROTULO, opciones, index=opciones.index(idioma()), horizontal=True, key=clave,
        format_func=str.upper if compacto else IDIOMAS.__getitem__,
        label_visibility="collapsed" if compacto else "visible",
    )
    elegir(codigo)


def datos_selector() -> dict:
    return {"actual": idioma(), "etiqueta": ROTULO, "opciones": list(IDIOMAS)}
