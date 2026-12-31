"""El aviso del último mes sin cerrar (core/mes_sin_cerrar.py) y dónde se decide.

- `aviso_mes`: la franja de Inicio, el Tablero, Año contra año y Exportar, con el botón para cambiar la decisión.
- `elegir_mes`: la misma decisión en «✂️ Qué usar del archivo», también para una proyección en números enteros,
  que la app no puede reconocer sola.
"""
from __future__ import annotations

import html

import streamlit as st

from core import mes_sin_cerrar as M
from core.idioma import t

_CSS = """<style>
.mes-aviso{border:1px solid color-mix(in srgb,var(--amber) 45%,transparent);border-left:5px solid var(--amber);
  background:color-mix(in srgb,var(--amber) 10%,transparent);border-radius:12px;padding:10px 14px;margin:0;
  font-size:14px;line-height:1.5;color:var(--text)}
.mes-aviso b{font-size:15px}
.st-key-mes_franja{margin:0 0 14px}
</style>"""


def _decidir(item: dict, hoja: str, contar: bool) -> None:
    M.contar(item, contar)
    item["version_depurar"] = item.get("version_depurar", 0) + 1
    # El periodo del filtro se quedaba en el mes anterior y volvía a esconder el que se acaba de contar.
    st.session_state.pop(f"period_filter_{hoja}", None)
    (st.session_state.get("filters") or {}).pop("__date__", None)


def aviso_mes(item: dict, hoja: str) -> None:
    a = M.aviso(item)
    if not a:
        return
    st.markdown(_CSS, unsafe_allow_html=True)
    texto, boton = st.container(key="mes_franja").columns([5, 1.5], vertical_alignment="center")
    texto.markdown(f'<div class="mes-aviso"><b>⚠️ {html.escape(a["titulo"])}</b><br>{html.escape(a["texto"])}</div>',
                   unsafe_allow_html=True)
    boton.button(t("Ya cerró: contarlo") if a["fuera"] else t("Dejarlo por fuera"), key="mes_decidir", width="stretch",
                 on_click=_decidir, args=(item, hoja, a["fuera"]))


def elegir_mes(item: dict, hoja: str) -> None:
    meses = M.meses_del_archivo(item["processed"], item["profile"]["schema"])
    if meses is None:
        return
    ultimo = str(meses.max())
    fuera = (item.get("depuracion") or {}).get("mes") == ultimo
    nombre = M.nombre_mes(ultimo)
    with st.container(key="dep_mes"):
        titulo = t("📆 ¿Ya cerró {mes}?", mes=nombre)
        texto = t("Es el último mes del archivo. Si es una proyección o va a medias, déjalo por fuera: los acumulados, "
                  "el cumplimiento y los informes llegan hasta el mes anterior.")
        st.markdown(f'<p class="dep-h">{html.escape(titulo)}</p><p class="dep-s">{html.escape(texto)}</p>',
                    unsafe_allow_html=True)
        a, b = st.columns(2)
        a.button(t("Sí, ya cerró: contarlo"), key="dep_mes_contar", type="secondary" if fuera else "primary",
                 width="stretch", disabled=not fuera, on_click=_decidir, args=(item, hoja, True))
        b.button(t("No, dejarlo por fuera"), key="dep_mes_fuera", type="primary" if fuera else "secondary",
                 width="stretch", disabled=fuera, on_click=_decidir, args=(item, hoja, False))
