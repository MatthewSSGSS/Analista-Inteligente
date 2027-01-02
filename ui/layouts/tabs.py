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

import hashlib
import json
import re

import streamlit as st

from core.idioma import idioma, t

from ui.components.colores import color_de, slug
from ui.components import ampliar as _ampliar
from ui.components import guia as _guia
from ui.components import iconos as _iconos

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
VISTA_RESUMEN_DIA = "🧭 Tablero del mes"
VISTA_INICIO = "🏠 Inicio"
VISTA_ANIOS = "🆚 Año contra año"
VISTA_PROYECCION = "🔮 Proyección"
VISTA_METAS = "📐 Metas del próximo mes"
VISTA_BRECHAS = "🧩 Brechas de mezcla"
VISTA_SIMULADOR = "🧪 Simulador"
VISTA_CLIENTES = "🧲 Clientes"
VISTA_MENSAJES = "📨 Mensajes del día"
VISTA_COMPROMISOS = "✅ Compromisos"
VISTA_CANALES = "📈 Canales"
VISTA_PERIODOS = "🗓️ Comparar periodos"
VISTA_CUADRO = "📊 Cómo va cada uno"
VISTA_ASISTENTE = "🤖 Asistente IA"
VISTA_EXPORTAR = "⬇️ Exportar"
VISTA_GUIA = "📘 Guía"
VISTA_ORIGEN = "🔗 ¿De dónde sale?"
VISTA_CUADRE = "⚖️ ¿Por qué no cuadra?"
VISTA_AUTOMATICO = "⏰ Automático"


def named_tabs(names: list[str]) -> dict:
    """`st.tabs(names)` + acceso por nombre. Devuelve `{nombre: tab}` en
    vez de la lista posicional que da Streamlit."""
    tabs = st.tabs(names)
    return {name: tabs[i] for i, name in enumerate(names)}


# Las que solo aparecen en el nivel Analista. Quien las pide desde el buscador o un botón estando en Ejecutivo
# quiere verlas: se cambia el nivel (antes el clic lo dejaba en Inicio, sin explicación).
SOLO_ANALISTA = (VISTA_COMO_VAMOS, "🧾 Descripción", "🚨 Anomalías", "💵 Finanzas", VISTA_METAS, "🔬 Analítica")


def ir_a(vista: str) -> None:
    """Pide abrir una vista en la próxima ejecución (para botones del tipo
    «Ver qué atacar →» dentro de otra vista). Úsese en un `on_click`."""
    if vista in SOLO_ANALISTA and st.session_state.get("view_mode") == "Ejecutivo":
        st.session_state["view_mode"] = "Analista"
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
    reglas = [f"[data-testid=stMain],[data-testid=stDialog],section[data-testid=stSidebar]{{--vista:{color_de(activa)}}}",
              f"[data-testid=stAppViewContainer]{{--vista:{color_de(activa)};--fondo-vivo:block}}"]
    for etiqueta in etiquetas_p + [e for e, _ in secundarias]:
        c = color_de(etiqueta)
        for prefijo in ("nav_btn_", "nav_mas_"):
            reglas.append(f".st-key-{prefijo}{slug(etiqueta)}{{--c:{c}}}")
    st.markdown(f"<style>{''.join(reglas)}</style>", unsafe_allow_html=True)

    with st.container(key="nav_barra", horizontal=True, gap="small", vertical_alignment="center"):
        for etiqueta in etiquetas_p:
            st.button(t(etiqueta), key=f"nav_btn_{slug(etiqueta)}", type="primary" if etiqueta == activa else "secondary",
                      on_click=_elegir, args=(etiqueta,))
        if secundarias:
            activa_mas = activa if activa not in etiquetas_p else None
            with st.popover(f"➕ {t(activa_mas)}" if activa_mas else t("➕ Más")):
                for etiqueta, _ in secundarias:
                    st.button(t(etiqueta), key=f"nav_mas_{slug(etiqueta)}", width="stretch",
                              type="primary" if etiqueta == activa else "secondary",
                              on_click=_elegir, args=(etiqueta,))
    _centrar_vista_activa(activa)

    todas[activa]()


# La pregunta que responde cada vista. Va en la ruta de arriba («Inicio ›
# ¿Quién va bien? › Cómo va cada uno · ¿Quién va adelante…?»): un gerente que
# llega a una pantalla sabe para qué sirve antes de leerla. Se busca por
# palabra clave, como los colores, porque las etiquetas llevan emoji.
_PREGUNTAS = (
    ("inicio", "Lo que tienes que saber hoy, en cinco puntos"),
    ("tablero del mes", "¿Cómo va el mes frente a la meta y a lo normal a esta altura?"),
    ("año contra año", "¿Vamos mejor o peor que el año pasado?"),
    ("avance del mes", "¿Cuánto llevamos, cuánto falta y cuánto hay que hacer por día?"),
    ("mes a mes", "¿Qué cambió frente al mes pasado y sirvió lo que se hizo?"),
    ("mis alertas", "¿Saltó alguna de las reglas que definiste?"),
    ("cómo va cada uno", "¿Quién va adelante y quién atrás, frente a todo el grupo?"),
    ("estructura", "¿Cómo va cada nivel, de la región al punto de venta?"),
    ("seguimiento de un caso", "¿Cómo va una persona o un punto en particular?"),
    ("comparar personas", "¿En qué se diferencian dos o más personas?"),
    ("qué atacar", "¿Qué hacer primero y cuánto vale cada jugada?"),
    ("brechas de mezcla", "¿Qué producto empujar con quién?"),
    ("clientes", "¿Qué clientes recuperar y cuáles cuidar?"),
    ("mensajes del día", "¿Qué le digo hoy a cada uno?"),
    ("compromisos", "¿Lo que se acordó dio resultado?"),
    ("a fondo", "¿Qué se salió de lo normal, en todas las dimensiones?"),
    ("comparar periodos", "¿Cómo nos fue frente a otro periodo?"),
    ("canales", "¿Qué canal crece, cuál cae y cuánto pesa cada uno?"),
    ("proyecci", "¿Cómo cerramos si seguimos así?"),
    ("metas del próximo mes", "¿Cuánto pedirle a cada uno el próximo mes?"),
    ("simulador", "¿Cómo cerraríamos si cambia algo? ¿Es realista?"),
    ("georref", "El mapa: ¿dónde se vende y dónde crecer?"),
    ("resumen", "¿Qué debe saber la gerencia, en una página?"),
    ("descripci", "¿Qué dicen las cifras principales del archivo?"),
    ("anomal", "¿Hay días o registros fuera de lo normal?"),
    ("finanzas", "¿Cómo van márgenes, costos y rentabilidad?"),
    ("analítica", "¿Qué muestran los datos mirados desde otro ángulo?"),
    ("comparar archivos", "¿Qué cambió entre dos archivos o periodos?"),
    ("archivos unidos", "¿Cómo se unieron los archivos que subiste?"),
    ("de dónde sale", "¿Qué registros forman esta cifra?"),
    ("no cuadra", "¿Por qué a la otra persona le da distinto?"),
    ("automático", "¿Y si los datos se actualizan solos y el panel te avisa?"),
    ("qué usar", "¿Qué columnas y qué registros entran al análisis?"),
    ("ordenar", "¿Hay errores en el archivo que convenga corregir?"),
    ("calidad", "¿Qué tan confiables son los datos?"),
    ("columnas", "¿Cómo se leyó cada columna?"),
    ("varias hojas", "¿Qué trae cada hoja del archivo?"),
    ("seguimiento consolidado", "¿Cómo va cada funcionario entre archivos?"),
    ("datos", "¿Qué trae la tabla, fila por fila?"),
    ("vista principal", "¿Qué contiene el archivo?"),
    ("asistente", "Pregunta lo que quieras, con tus palabras"),
    ("exportar", "Lleva el análisis a Excel, PowerPoint o HTML"),
    ("guía", "¿Cómo se usa cada cosa?"),
)


def pregunta_de(etiqueta: str | None) -> str:
    nombre = str(etiqueta or "").lower()
    return next((t(p) for clave, p in _PREGUNTAS if clave in nombre), "")


def seccion_de(secciones: list[dict], vista: str | None) -> dict | None:
    """La sección a la que pertenece una vista (o None si es Inicio o una utilidad)."""
    return next((s for s in secciones if vista in {e for e, _ in s["vistas"]}), None)


def abrir_seccion(sid: str) -> None:
    """Abre una sección en la última vista que se miró en ella (o la primera).
    Úsese en un `on_click`; el mapa de secciones lo deja `navegar()`."""
    etiquetas = (st.session_state.get("nav_mapa") or {}).get(sid) or []
    if not etiquetas:
        return
    ultima = st.session_state.get(f"nav_ultima_{sid}")
    st.session_state[_CLAVE] = ultima if ultima in etiquetas else etiquetas[0]


def sin_icono(etiqueta: str) -> str:
    """«🗺️ Georreferenciación» → «Georreferenciación»."""
    return _iconos.nombre(etiqueta)


_LUCES = "nav_luces"
_TONO_LUZ = {"bien": "#3ecf8e", "alerta": "#f0a63e", "mal": "#ff5b6c"}


def encender(semaforo: dict) -> None:
    """Las luces del menú: {id de sección → {"tono", "texto"}} de `core/inicio.semaforo_secciones`. Las deja quien ya
    calculó el mes (Inicio, Tablero); valen mientras no cambien los datos ni los filtros (`navegar(clave=)`)."""
    st.session_state[_LUCES] = {"clave": st.session_state.get("nav_clave"), "idioma": idioma(),
                                "secciones": {k: (v.get("tono"), v.get("texto")) for k, v in (semaforo or {}).items()}}


def _luces() -> dict:
    guardadas = st.session_state.get(_LUCES) or {}
    vigentes = guardadas.get("clave") == st.session_state.get("nav_clave") and guardadas.get("idioma") == idioma()
    return guardadas.get("secciones") or {} if vigentes else {}


def _css_menu(secciones: list[dict], luces: dict) -> str:
    """El segundo renglón de cada sección: cómo va (con su luz) si ya se sabe; si no, qué pantallas trae."""
    reglas = []
    for s in secciones:
        tono, texto = luces.get(s["id"]) or (None, None)
        linea = texto or " · ".join(sin_icono(t(e)) for e, _ in s["vistas"])
        reglas.append(f'.st-key-nav_sec_{s["id"]} button p::after{{content:"{_css_texto(linea)}"}}')
        if tono in _TONO_LUZ:
            reglas.append(f'.st-key-nav_sec_{s["id"]}{{--luz:{_TONO_LUZ[tono]}}}')
    return f"<style>{''.join(reglas)}</style>"


def _css_texto(t: str) -> str:
    """Texto seguro dentro de `content:"…"` de CSS."""
    return str(t).replace("\\", "").replace('"', "'").replace("<", "").replace(">", "").replace("\n", " ")


def navegar(secciones: list[dict], utilidades: list[Vista] | None = None, rail=None, fila=None,
            inicio: Vista | None = None, clave=None) -> None:
    """La navegación del panel, pensada para que un gerente no se pierda.

    - **Inicio** (`inicio`): la portada, fuera de las secciones; siempre a un
      clic (botón del menú y la ruta de arriba).
    - **Secciones** (`secciones`: [{"id", "titulo", "icono", "desc", "vistas":
      [(etiqueta, función)]}]): cada una es una pregunta del gerente («¿Cómo
      vamos?», «¿Quién va bien?»…). En el menú lleva su ícono, una luz con su
      estado y, debajo, cómo va (o qué pantallas trae). La abierta despliega sus
      pantallas ahí mismo, a un clic; son también las pestañas de arriba.
    - **Ruta**: «🏠 Inicio › sección › vista · la pregunta que responde».
    - **Recorrido**: al final de cada vista, «← anterior» y «siguiente →» en el
      orden de las secciones; se puede leer el panel entero sin usar el menú.
    - **Utilidades** (Asistente, Exportar): fuera de las secciones, se abren
      desde la barra superior o con `ir_a()`; «← Volver» regresa a la vista
      en que se estaba.

    Al volver a una sección se abre la última vista que se miró en ella. Solo
    se ejecuta la vista activa. En el celular el menú queda escondido: las
    secciones se repiten en una fila que se desliza (theme.consola_css).
    """
    secciones = [s for s in secciones if s["vistas"]]
    if not secciones and not inicio:
        return
    todas: dict = {}
    if inicio:
        todas[inicio[0]] = inicio[1]
    for s in secciones:
        todas.update(dict(s["vistas"]))
    utiles = dict(utilidades or [])
    for etiqueta, fn in utiles.items():
        todas.setdefault(etiqueta, fn)
    orden = ([inicio[0]] if inicio else []) + [e for s in secciones for e, _ in s["vistas"]]

    # En texto: la firma del panel puede llevar tablas adentro, y dos tablas no se comparan con «==».
    st.session_state["nav_clave"] = hashlib.sha1(repr(clave).encode("utf-8")).hexdigest()
    activa = st.session_state.get(_CLAVE)
    if activa not in todas:
        activa = orden[0]
        st.session_state[_CLAVE] = activa
    sec = seccion_de(secciones, activa)
    if sec:
        st.session_state[f"nav_ultima_{sec['id']}"] = activa
    if activa not in utiles:
        st.session_state["nav_previa"] = activa
    st.session_state["nav_mapa"] = {s["id"]: [e for e, _ in s["vistas"]] for s in secciones}

    def _elegir(etiqueta: str):
        st.session_state[_CLAVE] = etiqueta

    def _volver():
        previa = st.session_state.get("nav_previa")
        st.session_state[_CLAVE] = previa if previa in todas and previa not in utiles else orden[0]

    reglas = [f"[data-testid=stMain],[data-testid=stDialog],section[data-testid=stSidebar]{{--vista:{color_de(activa)}}}",
              f"[data-testid=stAppViewContainer]{{--vista:{color_de(activa)};--fondo-vivo:block}}"]
    for etiqueta in todas:
        reglas.append(f".st-key-nav_btn_{slug(etiqueta)}{{--c:{color_de(etiqueta)}}}")
    st.markdown(f"<style>{''.join(reglas)}</style>", unsafe_allow_html=True)
    st.markdown(_guia.CSS, unsafe_allow_html=True)

    with (rail if rail is not None else st.sidebar):
        hueco_luces = st.empty()
        antes = _luces()
        hueco_luces.markdown(_css_menu(secciones, antes), unsafe_allow_html=True)
        with st.container(key="nav_secciones"):
            if inicio:
                st.button(sin_icono(t(inicio[0])), key="nav_inicio", width="stretch", icon=_iconos.de(inicio[0]),
                          type="primary" if activa == inicio[0] else "secondary", on_click=_elegir, args=(inicio[0],))
            for s in secciones:
                st.button(t(s["titulo"]), key=f"nav_sec_{s['id']}", width="stretch", icon=_iconos.de(s["titulo"], s["id"]),
                          type="primary" if s is sec else "secondary", on_click=abrir_seccion, args=(s["id"],))
                if s is sec:
                    with st.container(key="nav_sub"):
                        for etiqueta, _ in s["vistas"]:
                            st.button(sin_icono(t(etiqueta)), key=f"nav_sub_{slug(etiqueta)}", width="stretch",
                                      icon=_iconos.de(etiqueta), type="primary" if etiqueta == activa else "secondary",
                                      on_click=_elegir, args=(etiqueta,))
            if VISTA_GUIA in utiles:
                st.button(t("Guía: ¿a dónde voy?"), key="nav_guia", width="stretch", icon=_iconos.de(VISTA_GUIA),
                          type="primary" if activa == VISTA_GUIA else "secondary", on_click=_elegir, args=(VISTA_GUIA,))

    with (fila if fila is not None else st.container()):
        with st.container(key="nav_secciones_movil", horizontal=True, gap="small"):
            if inicio:
                st.button(" ", key="nav_secm_inicio", type="primary" if activa == inicio[0] else "secondary",
                          icon=_iconos.de(inicio[0]), on_click=_elegir, args=(inicio[0],))
            for s in secciones:
                st.button(t(s["titulo"]), key=f"nav_secm_{s['id']}", icon=_iconos.de(s["titulo"], s["id"]),
                          type="primary" if s is sec else "secondary", on_click=abrir_seccion, args=(s["id"],))
        _ruta(activa, sec, inicio, _elegir)
        if sec or activa in utiles:
            with st.container(key="nav_barra", horizontal=True, gap="small", vertical_alignment="center"):
                for etiqueta in ([e for e, _ in sec["vistas"]] if sec else [activa]):
                    st.button(sin_icono(t(etiqueta)), key=f"nav_btn_{slug(etiqueta)}", icon=_iconos.de(etiqueta),
                              type="primary" if etiqueta == activa else "secondary", on_click=_elegir, args=(etiqueta,))
                if not sec:
                    st.button(t("← Volver"), key="nav_volver", on_click=_volver)
    _centrar_vista_activa(activa)

    _ampliar.activar()
    _guia.senalar_si_toca()
    _guia.tarjeta_recorrido(activa, orden, _elegir)
    todas[activa]()
    ahora = _luces()
    if ahora != antes:      # Inicio y el Tablero acaban de calcular el mes: se encienden las luces sin esperar otro clic
        hueco_luces.markdown(_css_menu(secciones, ahora), unsafe_allow_html=True)

    if activa in orden:
        _recorrido(orden, activa, secciones, _elegir)


def _ruta(activa: str, sec: dict | None, inicio: Vista | None, elegir) -> None:
    """«🏠 Inicio › ¿Quién va bien? › Cómo va cada uno · la pregunta que responde»."""
    import html as _html
    pregunta = pregunta_de(activa)
    with st.container(key="nav_ruta", horizontal=True, gap="small", vertical_alignment="center"):
        if inicio and activa != inicio[0]:
            st.button(sin_icono(t("🏠 Inicio")), key="nav_ruta_inicio", type="tertiary", icon=_iconos.de(inicio[0]),
                      on_click=elegir, args=(inicio[0],))
            partes = ([f'<span class="ruta-sep">›</span><span class="ruta-sec">{_html.escape(t(sec["titulo"]))}</span>']
                      if sec else [])
            partes.append(f'<span class="ruta-sep">›</span><b class="ruta-vista">{_iconos.html_de(activa)}{_html.escape(sin_icono(t(activa)))}</b>')
        else:
            partes = [f'<b class="ruta-vista">{_iconos.html_de(activa)}{_html.escape(sin_icono(t(activa)))}</b>']
        if pregunta:
            partes.append(f'<span class="ruta-preg">{_html.escape(pregunta)}</span>')
        st.markdown('<div class="ruta">' + "".join(partes) + "</div>", unsafe_allow_html=True)
        _guia.ayuda(activa, lambda: elegir(VISTA_GUIA))


def _recorrido(orden: list[str], activa: str, secciones: list[dict], elegir) -> None:
    """Al pie de cada vista: la anterior y la siguiente en el orden del panel.
    Quien no sabe a dónde ir sigue «Siguiente →» y recorre todo, sección por sección."""
    i = orden.index(activa)
    anterior = orden[i - 1] if i > 0 else None
    siguiente = orden[i + 1] if i + 1 < len(orden) else None
    if not anterior and not siguiente:
        return
    sec_sig = seccion_de(secciones, siguiente) if siguiente else None
    sec_act = seccion_de(secciones, activa)
    with st.container(key="nav_pie", horizontal=True, gap="small", vertical_alignment="center"):
        if anterior:
            st.button(f"← {sin_icono(t(anterior))}", key="nav_ant", on_click=elegir, args=(anterior,))
        paso = t("Paso {paso} de {total}", paso=i + 1, total=len(orden))
        st.markdown(f'<div class="pie-paso">{paso}</div>', unsafe_allow_html=True)
        if siguiente:
            cambio = sec_sig is not None and sec_sig is not sec_act
            nombre = sin_icono(t(siguiente))
            texto = f"{t(sec_sig['titulo'])} · {nombre} →" if cambio else f"{nombre} →"
            st.button(texto, key="nav_sig", type="primary", on_click=elegir, args=(siguiente,))


# En una pantalla táctil no existe «pasar el mouse»: las cifras que los gráficos guardan en `title`
# (barras, meses, días, metas) no se veían nunca en el celular. Este script, instalado UNA vez en la
# página, muestra ese mismo texto en una burbuja al tocar el elemento. Solo en pantallas sin mouse
# (`hover:none`); no toca botones, campos, mapas ni gráficos de Plotly (esos ya responden al toque).
_AYUDA_AL_TOCAR = r"""(function(){
if(window.__ayudaAlTocar)return;window.__ayudaAlTocar=1;
if(!window.matchMedia||!matchMedia('(hover:none)').matches)return;
var b=null,t=null,SVG='http://www.w3.org/2000/svg';
function quitar(){if(b){b.remove();b=null;}}
function texto(n){for(;n&&n!==document.body;n=n.parentNode){
  if(n.namespaceURI===SVG&&n.children){for(var i=0;i<n.children.length;i++){var c=n.children[i];
    if(c.tagName&&c.tagName.toLowerCase()==='title'&&c.textContent.trim())return c.textContent;}}
  if(n.getAttribute&&n.getAttribute('title'))return n.getAttribute('title');}return null;}
document.addEventListener('click',function(ev){var el=ev.target;quitar();
  if(!el||!el.closest||el.closest('button,a,input,select,textarea,label,[data-origen],[data-ampliar],[data-baseweb],[data-testid=stPlotlyChart],[data-testid=stDeckGlJsonChart],[data-testid=stDataFrame]'))return;
  var x=texto(el);if(!x||!x.trim())return;
  b=document.createElement('div');b.textContent=x;b.setAttribute('role','status');
  b.style.cssText='position:fixed;z-index:2147483000;max-width:min(280px,86vw);padding:8px 11px;border-radius:10px;'+
    'background:#111827;color:#fff;font:600 13px/1.4 system-ui,sans-serif;box-shadow:0 10px 30px rgba(0,0,0,.28);pointer-events:none;white-space:pre-line';
  document.body.appendChild(b);var r=b.getBoundingClientRect();
  var left=Math.min(Math.max(8,ev.clientX-r.width/2),innerWidth-r.width-8),top=ev.clientY-r.height-14;
  if(top<8)top=ev.clientY+18;b.style.left=left+'px';b.style.top=top+'px';
  clearTimeout(t);t=setTimeout(quitar,4000);},true);
document.addEventListener('scroll',quitar,true);})();"""


def _centrar_vista_activa(activa: str) -> None:
    """En el celular la barra es UNA fila que se desliza (theme.adaptable_css) y
    conserva su desplazamiento entre clics: la vista recién abierta quedaba
    cortada en un borde. Este script la centra. Solo mueve la barra si de verdad
    se desborda (en el PC no hace nada) y no toca nada más de la página. El
    nombre de la vista va en el HTML para que se vuelva a ejecutar al cambiar."""
    import html as _html

    import streamlit as st
    iframe = getattr(st, "iframe", None)
    if iframe is None:
        import streamlit.components.v1 as components
        montar = components.html
    else:
        montar = iframe
    with st.container(key="nav_centrar"):
        montar(
            "<script>(function(){var d=window.parent.document,n=0;"
            f"d.documentElement.lang={json.dumps(idioma())};"
            "function centrar(){var barra=d.querySelector('.st-key-nav_barra');"
            "var b=barra&&barra.querySelector('button[kind=\"primary\"]');if(!b)return false;"
            "if(barra.scrollWidth>barra.clientWidth+2){var r=b.getBoundingClientRect(),rb=barra.getBoundingClientRect();"
            "barra.scrollTo({left:barra.scrollLeft+(r.left-rb.left)-(rb.width-r.width)/2,behavior:'smooth'});}return true;}"
            "var t=setInterval(function(){if(centrar()||++n>25)clearInterval(t);},120);"
            # La ayuda al tocar se instala en la página (no en este marco, que se borra al cambiar de vista).
            "if(!window.parent.__ayudaAlTocar){var s=d.createElement('script');s.textContent="
            + json.dumps(_AYUDA_AL_TOCAR).replace("</", "<\\/") + ";d.head.appendChild(s);}"
            "})();</script>"
            f"<!-- {_html.escape(activa)} -->",
            height=1,
        )
