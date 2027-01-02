"""«📘 Guía»: cómo se usa cada cosa, y los ejemplos que se abren con un clic.

- `render_guia`: la pantalla completa (también sin archivo abierto, con `bienvenida`).
- `pedir_ejemplo` / `cargar_pendiente`: el clic solo deja el pedido; `app.py` lo atiende arriba, con la pantalla de
  carga puesta, igual que cuando se sube un archivo.
- La ayuda de cada pantalla y la tarjeta del recorrido están en `ui/components/guia.py`.

El contenido está en `core/textos/guia.py`; los archivos, en `core/ejemplo.py` (datos inventados).
"""
from __future__ import annotations

import html

import streamlit as st

from core import ejemplo as E
from core.guia import camino, ejemplos, guia_de, temas
from core.idioma import idioma, t
from ui.components import guia as C
from ui.components import iconos
from ui.components import plantilla as P
from ui.components.colores import color_de, slug
from ui.layouts.tabs import VISTA_ARCHIVOS, VISTA_CUADRE, VISTA_GUIA, VISTA_INICIO, ir_a

_PEDIDO = "guia_ejemplo_pedido"
_COMPARAR, _SEGUIMIENTO = "⚖️ Comparar archivos", "📍 Seguimiento consolidado"


# ── Abrir un ejemplo ──────────────────────────────────────────────────────
def pedir_ejemplo(clave: str, recorrido: bool = False) -> None:
    st.session_state[_PEDIDO] = (clave, recorrido)


def empezar_recorrido() -> None:
    """Desde Inicio, con el archivo que esté abierto."""
    st.session_state[C.CLAVE_RECORRIDO] = True
    ir_a(VISTA_INICIO)


def _nivel(nombre: str) -> None:
    st.session_state["view_mode"] = st.session_state["view_mode_radio"] = nombre


def _abrir_ventas() -> None:
    from core.loader import load_workbook
    from ui.archivos import olvidar
    libro = load_workbook(E.archivos("ventas")[0])
    libro["ejemplo"] = "ventas"
    st.session_state.workbook = libro
    olvidar()


def _limpiar_filtros() -> None:
    st.session_state.filters = {}
    for k in list(st.session_state.keys()):
        if str(k).startswith(("filter_", "person_filter_", "period_filter_", "metrica_")):
            st.session_state.pop(k, None)
    st.session_state.pop("selector_hoja", None)


def cargar_pendiente(pantalla_de_carga) -> None:
    """Si alguien pidió un ejemplo, lo abre y vuelve a dibujar. `pantalla_de_carga(nombre)` cubre la espera."""
    pedido = st.session_state.pop(_PEDIDO, None)
    if not pedido:
        return
    clave, recorrido = pedido
    titulo = next((x["titulo"] for x in ejemplos() if x["clave"] == clave), "")
    pantalla_de_carga(titulo)
    from core.loader import load_workbook
    _limpiar_filtros()
    st.session_state.pop(C.CLAVE_RECORRIDO, None)
    if clave == "ventas":
        _abrir_ventas()
        ir_a(VISTA_INICIO)
        if recorrido:
            _nivel("Analista")          # el recorrido muestra todas las pantallas
            st.session_state[C.CLAVE_RECORRIDO] = True
    elif clave == "varios":
        from ui.archivos import unir_archivos
        libro = unir_archivos(E.archivos("varios"))
        libro["ejemplo"] = "varios"
        st.session_state.workbook = libro
        _nivel("Analista")
        ir_a(VISTA_ARCHIVOS)
    elif clave == "estructura":
        from ui.estructura import cruzar_libros
        cruzar_libros([load_workbook(f) for f in E.archivos("estructura")], {})
        st.session_state.workbook["ejemplo"] = "estructura"
    elif clave == "cuadre":
        # El otro informe se compara contra el de ventas: si hay otro archivo abierto, se cambia.
        from ui.cuadre import abrir_otro
        if (st.session_state.get("workbook") or {}).get("ejemplo") != "ventas":
            _abrir_ventas()
        otro = E.archivos("cuadre")[0]
        abrir_otro(otro.name, load_workbook(otro))
        ir_a(VISTA_CUADRE)
    else:
        # Estas dos se miran junto a un archivo abierto: si no hay ninguno, el de ventas.
        if not st.session_state.get("workbook"):
            _abrir_ventas()
        if clave == "comparar":
            from core.comparison_engine import build_comparison, prepare_comparison
            listos = prepare_comparison([load_workbook(f) for f in E.archivos("comparar")])
            st.session_state.comparison_raw_files = listos["files"]
            st.session_state.comparison_filters = {}
            st.session_state.comparison_result = build_comparison(listos)
            st.session_state.comparison_error = None
            ir_a(_COMPARAR)
        else:
            import pandas as pd
            from core.tracking_engine import ingest_file, merge_long, sources_to_long
            partes = [sources_to_long(ingest_file(f), upload_batch=f.name) for f in E.archivos("seguimiento")]
            # Solo en esta sesión: el ejemplo nunca se guarda en la base compartida.
            st.session_state.tracking_data = merge_long(None, pd.concat(partes, ignore_index=True))
            st.session_state.tracking_error = None
            ir_a(_SEGUIMIENTO)
    st.session_state["armando"] = titulo
    st.rerun()


# ── La pantalla ───────────────────────────────────────────────────────────
@st.cache_data(show_spinner=False)
def _zip(lengua: str) -> bytes:
    return E.zip_todo()


def _tarjetas_ejemplo() -> None:
    lista = ejemplos()
    st.markdown(P.titulo(iconos.nombre(t("▶️ Practica con datos de ejemplo")),
                         t("Todo es inventado: la empresa, las personas y las cifras")), unsafe_allow_html=True)
    if st.session_state.get("workbook") and not st.session_state.workbook.get("ejemplo"):
        st.caption(t("Abrir un ejemplo reemplaza el archivo que tienes abierto. Si quieres conservarlo, usa antes "
                     "«💾 Guardar este análisis» en el menú."))
    for desde, cuantas in ((0, 3), (3, 3)):
        for col, x in zip(st.columns(cuantas, gap="medium"), lista[desde:desde + cuantas]):
            with col.container(border=True, key=f"guia_ej_{x['clave']}"):
                st.markdown(f'<div class="gu-tit">{html.escape(x["titulo"])}</div><p class="gu-que" style="font-weight:500">'
                            f'{html.escape(x["texto"])}</p>', unsafe_allow_html=True)
                st.button(t("Abrir este ejemplo"), key=f"guia_abrir_{x['clave']}", width="stretch",
                          type="primary" if x["clave"] == "ventas" else "secondary", on_click=pedir_ejemplo, args=(x["clave"],))
    st.download_button(t("⬇️ Descargar los archivos de ejemplo (.zip)"), _zip(idioma()),
                       t("archivos_de_ejemplo.zip"), "application/zip", key="guia_zip",
                       help=t("Los mismos archivos, para practicar cómo se suben y se unen."))


def _tema(tema: dict) -> None:
    puntos = "".join(f'<div class="pl-item"><div class="top"><span class="t">{html.escape(iconos.sin_emoji(que))}</span></div>'
                     f'<p>{html.escape(iconos.sin_emoji(como))}</p></div>' for que, como in tema["puntos"])
    st.markdown(P.titulo(iconos.nombre(tema["titulo"])) + f'<div class="pl-items">{puntos}</div>', unsafe_allow_html=True)


_CSS_MAPA = """<style>
.st-key-guia_mapa{display:grid!important;grid-template-columns:repeat(auto-fill,minmax(min(400px,100%),1fr));gap:16px!important;align-items:start}
.st-key-guia_mapa>*{width:100%!important}
[class*="st-key-guia_s_"]{background:var(--panel);border:1px solid var(--line);border-radius:18px;padding:16px 14px 12px!important;gap:2px!important;
  box-shadow:var(--shadow-md);position:relative}
.gm-cab{display:grid;grid-template-columns:44px minmax(0,1fr);gap:12px;align-items:center;padding:0 4px 10px}
.gm-cab .ic{display:grid;place-items:center;width:44px;height:44px;border-radius:13px;color:#fff!important;background:linear-gradient(145deg,#4f46e5,#22d3ee)}
.gm-cab .ic .ic-m{font-size:24px;vertical-align:0;color:#fff!important}
.gm-cab b{display:block;font-family:var(--font-display,"Sora",sans-serif);font-size:17px;font-weight:800;color:var(--text)!important}
.gm-cab span.d{font-size:12.5px;line-height:1.35;color:var(--muted)!important}
[class*="st-key-guia_s_"] [data-testid="stMarkdownContainer"]:has(.gm-cab){margin-bottom:0!important}[class*="st-key-guia_s_"]>[data-testid="stElementContainer"]:has(.gm-cab){margin-bottom:12px}
.st-key-guia_mapa [class*="st-key-guia_c_"] .stButton button{justify-content:flex-start!important;text-align:left;min-height:50px!important;padding:5px 10px!important;
  border-radius:11px!important;border:1px solid transparent!important;background:transparent!important;box-shadow:none!important}
.st-key-guia_mapa [class*="st-key-guia_c_"] .stButton button>div{justify-content:flex-start!important;width:100%}
.st-key-guia_mapa [class*="st-key-guia_c_"] .stButton button:hover{background:color-mix(in srgb,var(--c,#4f46e5) 10%,var(--panel))!important;
  border-color:color-mix(in srgb,var(--c,#4f46e5) 40%,transparent)!important}
.st-key-guia_mapa [class*="st-key-guia_c_"] .stButton button [data-testid="stIconMaterial"]{font-size:21px!important;margin-right:6px;color:var(--c,#4f46e5)!important;filter:brightness(var(--brillo,1))}
.st-key-guia_mapa [class*="st-key-guia_c_"] .stButton button p{font-size:14px!important;font-weight:650!important;line-height:1.3!important;color:var(--text)!important;white-space:normal!important}
.st-key-guia_mapa [class*="st-key-guia_c_"] .stButton button p::after{content:var(--v);display:block;font-size:12px;font-weight:500;color:var(--muted)}
.st-key-guia_mapa [class*="_falta"] .stButton button{opacity:.62}
.st-key-guia_mapa [class*="_aqui"] .stButton button{background:color-mix(in srgb,#22d3ee 12%,var(--panel))!important;border-color:#22d3ee!important}
.st-key-guia_salidas{margin:2px 0 6px}
</style>"""


def _css_valor(texto: str) -> str:
    return str(texto).replace("\\", "").replace('"', "'").replace("<", "").replace(">", "").replace("\n", " ")


def _mapa(secciones: list[dict], disponibles: set[str]) -> None:
    """«¿Qué necesitas?»: cada renglón es una necesidad y abre su pantalla. Lo que el archivo abierto no permite sale
    apagado y dice por qué, en vez de no salir: quien lo busca tiene que poder encontrarlo."""
    abierto, estabas = bool(st.session_state.get("workbook")), st.session_state.get("nav_previa")
    estilos, renglones = [], []
    for s in secciones:
        for v in s["vistas"]:
            if not camino(v):
                continue
            estado = "aqui" if v == estabas and v in disponibles else "" if v in disponibles else "falta"
            clave = f"guia_c_{slug(v)}" + (f"_{estado}" if estado else "")
            donde = iconos.nombre(t(v))
            if estado == "aqui":
                donde = t("{pantalla} · estabas aquí", pantalla=donde)
            elif estado and abierto:
                donde = t("{pantalla} · tu archivo no la activa", pantalla=donde)
            estilos.append(f'.st-key-{clave}{{--c:{color_de(v)};--v:"{_css_valor(donde)}"}}')
            renglones.append((s["id"], v, clave, estado))
    st.markdown(_CSS_MAPA, unsafe_allow_html=True)
    st.markdown(f"<style>{''.join(estilos)}</style>", unsafe_allow_html=True)
    with st.container(key="guia_mapa"):
        for s in secciones:
            with st.container(key=f"guia_s_{s['id']}"):
                st.markdown(f'<div class="gm-cab"><span class="ic">{_icono_seccion(s)}</span><div><b>{html.escape(t(s["titulo"]))}</b>'
                            f'<span class="d">{html.escape(t(s["desc"]))}</span></div></div>', unsafe_allow_html=True)
                for sid, v, clave, estado in renglones:
                    if sid != s["id"]:
                        continue
                    ejemplo = (guia_de(v) or {}).get("ejemplo") or "ventas"
                    hacer = (ir_a, (v,)) if v in disponibles else (pedir_ejemplo, (ejemplo,))
                    with st.container(key=clave):
                        st.button(camino(v), key=f"guia_va_{slug(v)}", icon=iconos.de(v), width="stretch", on_click=hacer[0], args=hacer[1],
                                  help=None if v in disponibles else t("Se abre con los datos de ejemplo"))


def _icono_seccion(s: dict) -> str:
    return iconos.html_de(s["titulo"], s["id"]) if s["id"] != "utiles" else iconos.html_de("⬇️ Exportar")


def _ensenar() -> None:
    """Señala las partes del panel sobre Inicio, que las tiene casi todas."""
    C.senalar()
    ir_a(VISTA_INICIO)


def _pantallas(secciones: list[dict], disponibles: set[str]) -> None:
    st.caption(t("Las pantallas dependen de lo que traiga tu archivo: sin costos no hay margen y sin ciudades no hay mapa."))
    for s in secciones:
        with st.expander(f"{t(s['titulo'])} · {t(s['desc'])}", expanded=s["id"] == "hoy",
                         icon=iconos.de(s["titulo"], s["id"]) if s["id"] != "utiles" else iconos.de("⬇️ Exportar")):
            vistas = [(v, guia_de(v)) for v in s["vistas"]]
            vistas = [(v, g) for v, g in vistas if g]
            for k in range(0, len(vistas), 2):
                for col, (v, g) in zip(st.columns(2, gap="medium"), vistas[k:k + 2]):
                    with col.container(border=True, key=f"guia_v_{slug(v)}"):
                        st.markdown(f'<div class="gu-tit">{iconos.html_de(v)} {html.escape(iconos.nombre(t(v)))}</div>' + C.cuerpo(g), unsafe_allow_html=True)
                        if v in disponibles:
                            st.button(t("Abrir esta pantalla →"), key=f"guia_ir_{slug(v)}", on_click=ir_a, args=(v,))
                        elif g["ejemplo"] != "ventas":
                            st.button(t("Abrir con el ejemplo →"), key=f"guia_ej_ir_{slug(v)}",
                                      on_click=pedir_ejemplo, args=(g["ejemplo"],))


# Todas las pantallas por sección, estén o no en el archivo abierto.
_SECCIONES = [
    ("hoy", "📍", "¿Cómo vamos?", "El mes contra la meta y tus alertas",  # idioma: no
     ["🏠 Inicio", "🧭 Tablero del mes", "🆚 Año contra año", "📆 Avance del mes", "🔔 Mis alertas"]),
    ("equipo", "👥", "¿Quién va bien?", "Cada persona, cada cliente y cada nivel contra todo el grupo",
     ["📊 Cómo va cada uno", "🧲 Clientes", "🔎 Seguimiento de un caso", "⚔️ Comparar personas", "🏢 Estructura"]),
    ("donde", "🗺️", "¿Dónde pasa?", "El mapa: dónde se vende, cómo va cada zona y dónde crecer", ["🗺️ Georreferenciación"]),
    ("porque", "🔍", "¿Por qué pasó?", "Las causas: qué se movió, dónde y cuánto",
     ["🔍 A fondo", "🗓️ Comparar periodos", "📈 Canales", "📋 Resumen", "🧾 Descripción", "🚨 Anomalías", "💵 Finanzas"]),
    ("hacer", "🎯", "¿Qué hacemos?", "Las jugadas que más valen y cómo cerramos",
     ["🎯 Qué atacar", "🧩 Brechas de mezcla", "🔮 Proyección", "🧪 Simulador", "📐 Metas del próximo mes", "🔬 Analítica",
      "⚖️ Comparar archivos"]),
    ("seguir", "📋", "¿Se está haciendo?", "Lo que le dices a cada uno, lo acordado y si dio resultado",
     ["📨 Mensajes del día", "✅ Compromisos", "📅 Mes a mes"]),
    ("datos", "🗂️", "Tus datos", "Los archivos, la tabla, la limpieza y cómo se leyó",
     ["🧩 Archivos unidos", "⏰ Automático", "🔗 ¿De dónde sale?", "⚖️ ¿Por qué no cuadra?", "✂️ Qué usar del archivo", "🧮 Datos", "🧹 Ordenar y corregir", "✅ Calidad del dato", "🔎 Columnas",
      "🗂️ Varias hojas", "📍 Seguimiento consolidado"]),
    ("utiles", "✨", "Asistente y descargas", "Pregunta con tus palabras y llévate el resultado",
     ["🤖 Asistente IA", "⬇️ Exportar"]),
]


def render_guia(disponibles=()) -> None:
    """La guía completa. `disponibles`: las pantallas que el archivo abierto permite (para el botón «Abrir»)."""
    P.estilos()
    st.markdown(C.CSS, unsafe_allow_html=True)
    abierto = bool(st.session_state.get("workbook"))
    if not abierto:      # sin archivo no hay navegación que ponga el color de la vista
        st.markdown(f"<style>[data-testid=stMain]{{--vista:{color_de(VISTA_GUIA)}}}</style>", unsafe_allow_html=True)
    st.markdown(P.conclusion(
        t("Guía de uso"), t("¿Qué necesitas? Búscalo aquí y te llevo"),
        t("Cada renglón abre la pantalla que lo responde. Si es tu primera vez, pide que te enseñe dónde está cada cosa.")),
        unsafe_allow_html=True)
    with st.container(key="guia_salidas", horizontal=True, gap="small"):
        if abierto:
            st.button(t("Enséñame dónde está cada cosa"), key="guia_ensenar", type="primary", icon=":material/near_me:", on_click=_ensenar)
            st.button(iconos.nombre(t("▶️ Empezar el recorrido guiado")), key="guia_empezar", icon=":material/route:", on_click=empezar_recorrido)
        else:
            st.button(iconos.nombre(t("▶️ Abrir el ejemplo y empezar el recorrido")), key="guia_empezar", type="primary",
                      icon=":material/route:", on_click=pedir_ejemplo, args=("ventas", True))
    lista = temas()
    todas = [dict(zip(("id", "icono", "titulo", "desc", "vistas"), s)) for s in _SECCIONES]
    nombres = [t("¿Qué necesitas?"), *(iconos.nombre(x) for x in (
        t("🚀 Empezar"), t("📚 Pantalla por pantalla"), t("🧰 Herramientas y modos")))]
    mapa, empezar, pantallas, herramientas = st.tabs(nombres)
    with mapa:
        _mapa(todas, set(disponibles))
    with empezar:
        _tema(lista[0])
        _tarjetas_ejemplo()
        _tema(lista[1])
    with pantallas:
        _pantallas(todas, set(disponibles))
    with herramientas:
        for tema in lista[2:]:
            _tema(tema)
