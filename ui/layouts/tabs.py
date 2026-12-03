"""Navegación entre vistas.

`barra_de_vistas()` es la navegación de nivel superior de la app. Antes era
una sola fila de `st.tabs` con 11 a 16 pestañas, y tenía dos problemas:

- **Lenta**: `st.tabs` ejecuta TODAS las pestañas en cada interacción, se
  vean o no. Cambiar un filtro recalculaba las predicciones, armaba los
  cuatro informes HTML de Exportar, etc., aunque se estuviera mirando el
  Inicio.
- **Incómoda**: con tantas pestañas la fila se desplazaba de lado, lo usado
  todos los días quedaba mezclado con herramientas ocasionales y, al bajar
  por una vista larga, había que volver arriba para cambiar.

Ahora las vistas importantes van en una barra que queda fija arriba —la
activa, en píldora roja— y las herramientas ocasionales en «➕ Más». Solo
se dibuja la vista activa.

Como Streamlit borra el estado de los widgets que no se dibujan, lo que
tenga que sobrevivir al cambio de vista (por ejemplo, los pasos marcados de
un plan) debe guardarse fuera del widget; ver `ui/planes.py`.

`named_tabs()` sigue sirviendo para pestañas DENTRO de una vista.
"""
from __future__ import annotations

from typing import Callable

import streamlit as st

from ui.components.colores import color_de, slug

Vista = tuple[str, Callable[[], None]]

_CLAVE = "nav_vista"

# Nombres de las vistas a las que otras vistas pueden mandar con `ir_a()`.
# Viven aquí para que el botón y la barra usen exactamente el mismo texto.
VISTA_RESUMEN = "📋 Resumen"
VISTA_ATACAR = "🎯 Qué atacar"
VISTA_SEGUIMIENTO = "🔎 Seguimiento de un caso"
VISTA_ESTRUCTURA = "🏢 Estructura"
VISTA_ORGANIZAR = "🧹 Ordenar y corregir"
VISTA_A_FONDO = "🔍 A fondo"
VISTA_MES_A_MES = "📅 Mes a mes"
VISTA_ALERTAS = "🔔 Mis alertas"
VISTA_COMO_VAMOS = "📆 Avance del mes"
VISTA_ARCHIVOS = "🧩 Archivos unidos"
VISTA_RESUMEN_DIA = "🏠 Resumen del día"
VISTA_CUADRO = "📊 Cómo va cada uno"
VISTA_ASISTENTE = "🤖 Asistente IA"
VISTA_EXPORTAR = "⬇️ Exportar"


def named_tabs(names: list[str]) -> dict:
    """`st.tabs(names)` + acceso por nombre. Devuelve `{nombre: tab}` en
    vez de la lista posicional que da Streamlit."""
    tabs = st.tabs(names)
    return {name: tabs[i] for i, name in enumerate(names)}


def ir_a(vista: str) -> None:
    """Pide abrir una vista en la próxima ejecución (para botones del tipo
    «Ver qué atacar →» dentro de otra vista). Úsese en un `on_click`."""
    st.session_state[_CLAVE] = vista


def vista_activa() -> str | None:
    return st.session_state.get(_CLAVE)


def barra_de_vistas(principales: list[Vista], secundarias: list[Vista] | None = None) -> None:
    """Dibuja la barra y la vista activa (solo esa).

    `principales` van siempre a la vista; `secundarias`, dentro de «➕ Más».
    Si la vista guardada ya no existe (se cambió de modo o de hoja), se abre
    la primera principal.

    Cada vista es un botón, y la activa es un botón primario: la píldora roja
    de siempre. Se hizo así y no con `st.segmented_control` porque la marca de
    "seleccionado" de ese control cambia entre versiones de Streamlit, y en la
    versión de Streamlit Cloud la pestaña activa quedaba sin indicador; el
    botón primario se ve igual en todas.
    """
    secundarias = [v for v in (secundarias or []) if v[0] not in {p[0] for p in principales}]
    if not principales:
        return
    etiquetas_p = [v[0] for v in principales]
    todas = dict(principales + secundarias)

    activa = st.session_state.get(_CLAVE)
    if activa not in todas:
        activa = etiquetas_p[0]
        st.session_state[_CLAVE] = activa

    def _elegir(etiqueta: str):
        st.session_state[_CLAVE] = etiqueta

    # Cada vista con su color (ui/components/colores.py): la pestaña activa
    # se pinta con él, y la página entera toma ese acento (--vista), que usan
    # la franja de «Analizando», las cejas de sección y los gráficos.
    # --fondo-vivo enciende el fondo animado del panel (ui/styles/theme.py,
    # pulido_css): solo existe donde hay barra de vistas.
    reglas = [f"[data-testid=stMain],section[data-testid=stSidebar]{{--vista:{color_de(activa)}}}",
              f"[data-testid=stAppViewContainer]{{--vista:{color_de(activa)};--fondo-vivo:block}}"]
    for etiqueta in etiquetas_p + [e for e, _ in secundarias]:
        c = color_de(etiqueta)
        for prefijo in ("nav_btn_", "nav_mas_"):
            reglas.append(f".st-key-{prefijo}{slug(etiqueta)}{{--c:{c}}}")
    st.markdown(f"<style>{''.join(reglas)}</style>", unsafe_allow_html=True)

    with st.container(key="nav_barra", horizontal=True, gap="small", vertical_alignment="center"):
        for etiqueta in etiquetas_p:
            st.button(etiqueta, key=f"nav_btn_{slug(etiqueta)}", type="primary" if etiqueta == activa else "secondary",
                      on_click=_elegir, args=(etiqueta,))
        if secundarias:
            activa_mas = activa if activa not in etiquetas_p else None
            with st.popover(f"➕ {activa_mas}" if activa_mas else "➕ Más"):
                for etiqueta, _ in secundarias:
                    st.button(etiqueta, key=f"nav_mas_{slug(etiqueta)}", use_container_width=True,
                              type="primary" if etiqueta == activa else "secondary",
                              on_click=_elegir, args=(etiqueta,))
    _centrar_vista_activa(activa)

    todas[activa]()


def seccion_de(secciones: list[dict], vista: str | None) -> dict | None:
    """La sección a la que pertenece una vista (o None si es una utilidad)."""
    return next((s for s in secciones if vista in {e for e, _ in s["vistas"]}), None)


def navegar(secciones: list[dict], utilidades: list[Vista] | None = None, rail=None, fila=None) -> None:
    """La navegación del panel: secciones en el menú lateral y sus vistas arriba.

    `secciones`: [{"id", "titulo", "icono", "desc", "vistas": [(etiqueta, función)]}],
    en el orden en que se usan (Cómo vamos › Equipo y metas › Por qué pasó ›
    Qué viene › Tus datos). Cada sección es un botón del menú lateral (`rail`,
    un contenedor de la barra lateral reservado arriba) y sus vistas son las
    pestañas de arriba (`fila`). `utilidades` (Asistente, Exportar…) no van en
    ninguna sección: se abren desde los botones de la barra superior o con
    `ir_a()`, y mientras están abiertas la fila muestra solo esa vista.

    Al volver a una sección se abre la última vista que se miró en ella. Solo se
    ejecuta la vista activa, igual que en `barra_de_vistas`. En el celular la
    barra lateral queda escondida, así que las secciones se repiten en una fila
    que se desliza arriba (theme.consola_css la muestra solo en pantallas chicas).
    """
    secciones = [s for s in secciones if s["vistas"]]
    if not secciones:
        return
    todas: dict = {}
    for s in secciones:
        todas.update(dict(s["vistas"]))
    for etiqueta, fn in utilidades or []:
        todas.setdefault(etiqueta, fn)

    activa = st.session_state.get(_CLAVE)
    if activa not in todas:
        activa = secciones[0]["vistas"][0][0]
        st.session_state[_CLAVE] = activa
    sec = seccion_de(secciones, activa)
    if sec:
        st.session_state[f"nav_ultima_{sec['id']}"] = activa

    def _elegir(etiqueta: str):
        st.session_state[_CLAVE] = etiqueta

    def _abrir_seccion(sid: str):
        s = next(x for x in secciones if x["id"] == sid)
        etiquetas = [e for e, _ in s["vistas"]]
        ultima = st.session_state.get(f"nav_ultima_{sid}")
        st.session_state[_CLAVE] = ultima if ultima in etiquetas else etiquetas[0]

    reglas = [f"[data-testid=stMain],section[data-testid=stSidebar]{{--vista:{color_de(activa)}}}",
              f"[data-testid=stAppViewContainer]{{--vista:{color_de(activa)};--fondo-vivo:block}}"]
    for etiqueta in todas:
        reglas.append(f".st-key-nav_btn_{slug(etiqueta)}{{--c:{color_de(etiqueta)}}}")
    st.markdown(f"<style>{''.join(reglas)}</style>", unsafe_allow_html=True)

    with (rail if rail is not None else st.sidebar):
        with st.container(key="nav_secciones"):
            for s in secciones:
                st.button(f"{s['icono']}  {s['titulo']}", key=f"nav_sec_{s['id']}", use_container_width=True,
                          type="primary" if s is sec else "secondary", help=s.get("desc"),
                          on_click=_abrir_seccion, args=(s["id"],))

    with (fila if fila is not None else st.container()):
        with st.container(key="nav_secciones_movil", horizontal=True, gap="small"):
            for s in secciones:
                st.button(f"{s['icono']} {s['titulo']}", key=f"nav_secm_{s['id']}",
                          type="primary" if s is sec else "secondary", on_click=_abrir_seccion, args=(s["id"],))
        with st.container(key="nav_barra", horizontal=True, gap="small", vertical_alignment="center"):
            for etiqueta in ([e for e, _ in sec["vistas"]] if sec else [activa]):
                st.button(etiqueta, key=f"nav_btn_{slug(etiqueta)}", type="primary" if etiqueta == activa else "secondary",
                          on_click=_elegir, args=(etiqueta,))
            if not sec:
                st.button("← Volver", key="nav_volver", on_click=_abrir_seccion, args=(secciones[0]["id"],))
    _centrar_vista_activa(activa)

    todas[activa]()


def _centrar_vista_activa(activa: str) -> None:
    """En el celular la barra es UNA fila que se desliza (theme.adaptable_css) y
    conserva su desplazamiento entre clics: la vista recién abierta quedaba
    cortada en un borde. Este script la centra. Solo mueve la barra si de verdad
    se desborda (en el PC no hace nada) y no toca nada más de la página. El
    nombre de la vista va en el HTML para que se vuelva a ejecutar al cambiar."""
    import html as _html

    import streamlit.components.v1 as components
    with st.container(key="nav_centrar"):
        components.html(
            "<script>(function(){var d=window.parent.document,n=0;"
            "function centrar(){var barra=d.querySelector('.st-key-nav_barra');"
            "var b=barra&&barra.querySelector('button[kind=\"primary\"]');if(!b)return false;"
            "if(barra.scrollWidth>barra.clientWidth+2){var r=b.getBoundingClientRect(),rb=barra.getBoundingClientRect();"
            "barra.scrollTo({left:barra.scrollLeft+(r.left-rb.left)-(rb.width-r.width)/2,behavior:'smooth'});}return true;}"
            "var t=setInterval(function(){if(centrar()||++n>25)clearInterval(t);},120);})();</script>"
            f"<!-- {_html.escape(activa)} -->",
            height=0,
        )
