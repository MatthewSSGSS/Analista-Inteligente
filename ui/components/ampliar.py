"""«⤢ Ampliar»: cualquier gráfica, a pantalla completa y con las demás de la misma vista a una flecha.

`boton()` es la marca que llevan las tarjetas (`lectura.card` la pone sola cuando adentro hay una gráfica); quien la
escucha es `ui/web/ampliar.js`, que `tabs.navegar` monta una vez por página. Sin JavaScript el botón no se ve.
"""
from __future__ import annotations

import html

import streamlit as st

from core.idioma import t
from ui.components.escena import escena


def es_grafica(cuerpo: str) -> bool:
    return "<svg" in cuerpo or "rd-hbarras" in cuerpo


def boton() -> str:
    rotulo = html.escape(t("Ampliar la gráfica"), quote=True)
    return (f'<span class="rd-ampliar" data-ampliar="1" role="button" tabindex="0" title="{rotulo}" aria-label="{rotulo}">'
            f'<span class="ic-m" aria-hidden="true" translate="no">open_in_full</span></span>')


def activar() -> None:
    with st.container(key="amp_oyente"):
        escena("ampliar", {"rotulos": {"cerrar": t("Cerrar"), "anterior": t("Gráfica anterior"), "siguiente": t("Gráfica siguiente"),
                                       "pista": t("Flechas para pasar de gráfica · Esc para cerrar")}}, clave="ampliar_js")
