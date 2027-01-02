"""La guía dentro de cada pantalla: «❓ ¿Cómo se usa?» y la tarjeta del recorrido guiado.

Solo dibuja lo que da `core/guia.py`. La pantalla completa «📘 Guía» y los ejemplos viven en `ui/guia.py`.
"""
from __future__ import annotations

import html

import streamlit as st

from core.guia import guia_de, senales
from core.idioma import t
from ui.components import iconos
from ui.components.escena import escena

CLAVE_RECORRIDO = "guia_recorrido"
CLAVE_SENALAR = "guia_senalar"

CSS = """<style>
.gu-que{font-size:15px;line-height:1.55;color:var(--text)!important;margin:0 0 8px;font-weight:600}
.gu-pasos{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:7px}
.gu-pasos li{display:grid;grid-template-columns:24px minmax(0,1fr);gap:9px;align-items:start;font-size:14px;line-height:1.5;
  color:var(--text)!important;margin:0;padding:0}
.gu-pasos i{font-style:normal;width:24px;height:24px;border-radius:8px;display:flex;align-items:center;justify-content:center;
  font-weight:800;font-size:12px;color:#fff!important;background:var(--vista,#4f46e5)}
.gu-prueba{margin-top:10px;padding:9px 12px;border-radius:12px;font-size:13.6px;line-height:1.5;color:var(--text)!important;
  background:color-mix(in srgb,var(--vista,#4f46e5) 9%,var(--panel));border:1px solid color-mix(in srgb,var(--vista,#4f46e5) 25%,transparent)}
.gu-pasos li+li{margin-top:7px!important}
.gu-prueba{margin-bottom:12px}
[data-testid="stPopoverBody"] .gu-prueba b{color:color-mix(in srgb,var(--vista,#4f46e5) 55%,var(--text))!important}
[class*="st-key-guia_ej_"]:not([class*="guia_ej_ir"]),[class*="st-key-guia_v_"]{background:var(--panel)}
.gu-prueba b{color:var(--vista-txt,var(--vista,#4f46e5))!important}
.gu-ceja{font-size:11.5px;font-weight:800;letter-spacing:.06em;color:var(--vista-txt,var(--vista,#4f46e5))!important;margin:0 0 4px}
.gu-tit{font-size:18px;font-weight:800;line-height:1.3;color:var(--text)!important;margin:0 0 6px}
.st-key-guia_recorrido_tarjeta{border:1.5px solid color-mix(in srgb,var(--vista,#4f46e5) 45%,var(--line));border-radius:18px;
  padding:16px 18px;margin:2px 0 12px;background:var(--panel);box-shadow:var(--shadow-md)}
.st-key-nav_ruta [data-testid="stPopover"] button{min-height:28px!important;padding:0 10px!important;border-radius:999px!important}
.st-key-nav_ruta [data-testid="stPopover"] button p{font-size:12.5px!important;font-weight:700!important;white-space:nowrap}
</style>"""


def cuerpo(g: dict, con_ejemplo: bool = True) -> str:
    """El HTML de una guía: qué es, los pasos y qué probar con el ejemplo."""
    pasos = "".join(f"<li><i>{i}</i><span>{html.escape(iconos.sin_emoji(p))}</span></li>" for i, p in enumerate(g["pasos"], 1))
    prueba = (f'<div class="gu-prueba"><b>{t("Pruébalo con el ejemplo")}</b><br>{html.escape(iconos.sin_emoji(g["prueba"]))}</div>'
              if con_ejemplo else "")
    return f'<p class="gu-que">{html.escape(iconos.sin_emoji(g["que"]))}</p><ul class="gu-pasos">{pasos}</ul>{prueba}'


def ayuda(vista: str, abrir_guia) -> None:
    """El botón «❓ ¿Cómo se usa?» de la ruta: la guía de ESTA pantalla sin salir de ella."""
    g = guia_de(vista)
    if not g:
        return
    es_ejemplo = bool((st.session_state.get("workbook") or {}).get("ejemplo"))
    with st.popover(iconos.nombre(t("❓ ¿Cómo se usa?")), icon=":material/help:"):
        st.markdown(cuerpo(g, es_ejemplo), unsafe_allow_html=True)
        st.button(t("Enséñame dónde está cada cosa"), key="guia_senalar_aqui", icon=":material/near_me:", type="primary", on_click=senalar)
        st.button(iconos.nombre(t("📘 Ver toda la guía")), key="guia_ver_toda", icon=iconos.de("📘 Guía"), on_click=abrir_guia)


def senalar() -> None:
    """Pide que la guía señale las partes de la pantalla (en la próxima ejecución)."""
    st.session_state[CLAVE_SENALAR] = True


def senalar_si_toca() -> None:
    if not st.session_state.get(CLAVE_SENALAR):
        return

    def _fin():
        st.session_state.pop(CLAVE_SENALAR, None)

    with st.container(key="sen_oyente"):
        escena("senalar", {"pasos": senales(), "rotulos": {"siguiente": t("Siguiente"), "anterior": t("Anterior"),
                                                           "listo": t("Listo"), "cerrar": t("Cerrar")}},
               clave="senalar_js", al_cambiar=_fin)


def terminar_recorrido() -> None:
    st.session_state.pop(CLAVE_RECORRIDO, None)


def tarjeta_recorrido(vista: str, orden: list[str], elegir) -> None:
    """En el recorrido guiado, arriba de cada pantalla: qué es, cómo se usa y a dónde seguir."""
    g = guia_de(vista) if st.session_state.get(CLAVE_RECORRIDO) and vista in orden else None
    if not g:
        return
    i = orden.index(vista)
    with st.container(key="guia_recorrido_tarjeta"):
        ceja = t("Recorrido guiado · pantalla {paso} de {total}", paso=i + 1, total=len(orden))
        es_ejemplo = bool((st.session_state.get("workbook") or {}).get("ejemplo"))
        st.markdown(f'<div class="gu-ceja">{html.escape(ceja)}</div><div class="gu-tit">{html.escape(iconos.nombre(t(vista)))}</div>'
                    + cuerpo(g, es_ejemplo), unsafe_allow_html=True)
        with st.container(key="guia_recorrido_botones", horizontal=True, gap="small"):
            if i + 1 < len(orden):
                st.button(f"{iconos.nombre(t(orden[i + 1]))} →", key="guia_siguiente", type="primary", on_click=elegir, args=(orden[i + 1],))
            if i:
                st.button(f"← {iconos.nombre(t(orden[i - 1]))}", key="guia_anterior", on_click=elegir, args=(orden[i - 1],))
            st.button(t("Terminar el recorrido"), key="guia_terminar", type="primary" if i + 1 == len(orden) else "secondary",
                      on_click=terminar_recorrido)
