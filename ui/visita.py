"""Probar la app sin cuenta: la visita que entra con los datos de ejemplo.

Con una base de datos configurada, la app pide iniciar sesión. Quien solo quiere conocerla no tiene por qué pasar por
ahí: «Probar con datos de ejemplo» (portada y acceso) abre el ejemplo de ventas con el recorrido guiado.

Una visita NO ha iniciado sesión, así que nunca toca lo del equipo: ni el seguimiento compartido, ni la memoria de la
base, ni los informes guardados, ni la clave de IA de la instalación, ni puede subir archivos. Cada uno de esos sitios
pregunta aquí (`es_visita`). Sin base de datos no hay acceso que saltarse: el mismo botón solo abre el ejemplo.
"""
from __future__ import annotations

import streamlit as st

from core.idioma import t

_CLAVE = "visita"
# Lo único que pasa de una sesión a la otra: cómo se ve la app, nunca datos.
_CONSERVAR = {"idioma", "theme_mode", "theme_mode_radio", "color_panel"}


def pide_acceso() -> bool:
    """¿Esta instalación exige iniciar sesión y la persona todavía no lo ha hecho?"""
    from core import db_engine
    return db_engine.is_configured() and not st.session_state.get("authenticated")


def es_visita() -> bool:
    return bool(st.session_state.get(_CLAVE)) and pide_acceso()


def _limpiar() -> None:
    """Nada de lo que hubiera en la sesión (por ejemplo, de quien acaba de salir) pasa a la siguiente."""
    for clave in [k for k in st.session_state if k not in _CONSERVAR]:
        st.session_state.pop(clave, None)


def probar() -> None:
    """Abre el ejemplo de ventas con el recorrido guiado, sin pedir cuenta."""
    from ui.guia import pedir_ejemplo
    _limpiar()
    st.session_state[_CLAVE] = pide_acceso()
    st.session_state["app_started"] = True
    st.session_state["analysis_mode"] = "completo"
    pedir_ejemplo("ventas", True)


def entrar() -> None:
    """De la prueba al inicio de sesión."""
    _limpiar()
    st.session_state["app_started"] = True


def volver_al_inicio() -> None:
    _limpiar()


def franja() -> None:
    """Arriba del panel, solo en una visita: qué está viendo y cómo usar sus archivos."""
    if not es_visita():
        return
    st.markdown("""<style>
.st-key-visita_franja{padding:8px 10px 8px 16px;border-radius:14px;background:color-mix(in srgb,#4f46e5 10%,var(--panel));
  border:1px solid color-mix(in srgb,#4f46e5 30%,transparent);margin:0 0 4px}
.st-key-visita_franja p{font-size:13.5px!important;color:var(--text)!important;margin:0}
.st-key-visita_franja [data-testid="stMarkdownContainer"]{margin-bottom:0!important}
@media (max-width:640px){.st-key-visita_franja{padding:10px 12px}}
</style>""", unsafe_allow_html=True)
    with st.container(key="visita_franja", horizontal=True, vertical_alignment="center", gap="small"):
        st.markdown(t("🧪 **Estás probando con datos inventados.** Para usar tus archivos, entra."))
        st.button(t("Usar mis archivos →"), key="visita_entrar", on_click=entrar)


def en_vez_de_subir(clave: str) -> bool:
    """En una visita, ocupa el lugar del cargador de archivos. Devuelve True si lo reemplazó."""
    if not es_visita():
        return False
    st.caption(t("Estás probando con datos inventados. Para subir tus archivos, entra."))
    st.button(t("Usar mis archivos →"), key=clave, on_click=entrar, type="primary", width="stretch")
    return True
