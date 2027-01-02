import streamlit as st
import pandas as pd

# Streamlit Cloud baja el commit nuevo al disco y vuelve a leer app.py, pero
# los módulos importados (core/, ui/, visualization/) se quedan con la versión
# que tenía en memoria: la app se veía igual que antes hasta un «Reboot app».
# Aquí se detecta (commit del disco distinto del commit con que se cargaron
# los módulos) y se descartan para volver a leerlos. Va escrito aquí y no en un módulo, porque el módulo
# en memoria puede ser justo el viejo.
import sys as _sys
import core.version as _version
# El commit con que se cargaron los módulos se guarda en `sys` (que no se
# descarta), así se recarga una sola vez por commit y nunca en bucle.
try:
    _disco = _version.commit_actual() or ""
except Exception:
    _disco = ""
if getattr(_sys, "_analista_commit", None) != _disco:
    _sys._analista_commit = _disco
    for _m in list(_sys.modules):
        if _m.split(".")[0] in ("core", "ui", "visualization"):
            _sys.modules.pop(_m, None)
    st.cache_data.clear()
    st.rerun()

from datetime import datetime
from core.idioma import idioma, t
from ui.idioma import iniciar as iniciar_idioma, seleccionar as seleccionar_idioma

iniciar_idioma()
from ui.styles.theme import inject_theme
from ui.layouts.hero import hero_app
from ui.layouts.tabs import navegar, ir_a, VISTA_ATACAR, VISTA_RESUMEN, VISTA_SEGUIMIENTO, VISTA_ESTRUCTURA
from ui.layouts.tabs import VISTA_RESUMEN_DIA, VISTA_CUADRO, VISTA_ASISTENTE as V_ASISTENTE, VISTA_EXPORTAR as V_EXPORTAR, VISTA_GUIA as V_GUIA
from ui.layouts.tabs import VISTA_ORGANIZAR as V_ORGANIZAR, VISTA_A_FONDO as V_A_FONDO
from ui.layouts.tabs import VISTA_MES_A_MES as V_MES_A_MES, VISTA_ALERTAS as V_ALERTAS
from ui.layouts.tabs import VISTA_COMO_VAMOS as V_COMO_VAMOS, VISTA_ARCHIVOS as V_ARCHIVOS
from ui.layouts.tabs import VISTA_INICIO, VISTA_PROYECCION, VISTA_CANALES, VISTA_SIMULADOR, VISTA_CLIENTES
from ui.layouts.tabs import VISTA_MENSAJES, VISTA_METAS, VISTA_COMPROMISOS
from ui.layouts.tabs import VISTA_AUTOMATICO, VISTA_BRECHAS, VISTA_PERIODOS, VISTA_ANIOS, VISTA_ORIGEN, VISTA_CUADRE, SOLO_ANALISTA, pregunta_de
from core.loader import load_workbook
from core.dashboard_engine import build_dashboard
from core.diagnostics import miles
from core.como_vamos import dimension_sugerida
from core.contexto import metas_externas
from core import depurar as _depurar
from core import mes_sin_cerrar as _mes_sin_cerrar
from core.version import etiqueta_version
from core.marca import NOMBRE_APP
from core.dates import format_month_year
from ui.cache_datos import firma as _firma_cache, lectura_de_vista


@st.cache_data(show_spinner=False, max_entries=12, ttl=1800)
def _cached_build_dashboard(firma, _df, _profile):
    # build_dashboard es lo más pesado de la app (KPIs, hallazgos, anomalías,
    # estadísticas). Streamlit vuelve a ejecutar TODO el script en cada clic
    # (cambiar de pestaña, aplicar un filtro), así que sin este caché se
    # recalculaba desde cero cada vez, aunque los datos visibles no hubieran
    # cambiado. Streamlit reconoce cuándo df/profile son iguales a una
    # llamada anterior y reutiliza el resultado en vez de recalcular.
    return build_dashboard(_df, _profile)
from core.dataset_mode import detect_dataset_mode
import html as _html
from core.filter_engine import apply_filters, natural_filter, periodo_recorta, recortar_periodo, resumen_seleccion
from ui.filtros import render_filtros_por_columna
from visualization.charts import metric_candidates
from ui.dashboard import render_dashboard
from ui.explorer import render_explorer
from ui.quality import render_quality
from ui.georeferencing import render_georeferencing
from ui.clientes import render_clientes
from core.clientes import columna_cliente
from ui.mensajes import render_mensajes
from ui.compromisos import render_compromisos
from ui.brechas import render_brechas
from core.brechas import puede_brechas
from core.explorador import columna_fecha
from core.resumen_dia import metas_disponibles, metrica_principal
from core.geo_engine import supports_georeferencing
from ui.anomalies import render_anomalies, render_finanzas
from ui.data_table import render_data_table
from ui.catalog import render_catalog
from ui.assistant import render_assistant
from core.comparison_engine import prepare_comparison, build_comparison
from ui.comparison import render_comparison
from ui.person_profile import render_person_profile, has_entity
from ui.planes import render_planes
from ui.comercial import render_comercial
from ui.person_compare import render_person_compare
from ui.cuadro_comparativo import render_cuadro_comparativo
from ui.executive import render_executive
from ui.forecast import render_forecast
from ui.simulador import render_simulador
from ui.metas_sugeridas import render_metas_sugeridas
from ui.home import render_home, render_lectura
from ui.resumen_dia import render_resumen_dia
from ui.anio_contra_anio import render_anios
from core.anio_vs_anio import años_disponibles
from core.buscador import opciones as opciones_buscador
from ui.components.buscador import buscador
from ui.inicio import render_inicio
from ui.components.carga import mostrar as pantalla_de_carga
from ui.components import iconos as _iconos
from ui import automatico as _automatico
from ui import guia as _guia
from ui import visita as _visita
from ui.landing import render_landing
from ui.mode_choice import render_mode_choice
from ui.territorial import render_territorial_page
from ui.logistica import render_logistica_page
from ui.tracking import render_tracking
from ui.estructura import render_cargador_estructura, render_estructura
from ui.multi_sheet import render_multi_sheet
from ui.columnas import render_columnas
from ui.depurar import render_depurar
from ui.procedencia import render_procedencia
from ui.cuadre import render_cuadre
from ui.mes_sin_cerrar import aviso_mes
from ui.organizar import render_organizar
from ui.a_fondo import render_a_fondo
from ui.periodos import render_periodos
from ui.mes_a_mes import render_mes_a_mes
from ui.mis_alertas import render_mis_alertas
from ui.como_vamos import render_como_vamos
from ui.archivos import render_archivos, unir_archivos, olvidar as olvidar_varios
from ui.memoria import aviso_alertas
from core.tracking_engine import ingest_file, sources_to_long, merge_long, read_consolidated
import core.db_engine as db_engine

if "view_mode" not in st.session_state:
    st.session_state.view_mode = st.session_state.get("view_mode_radio", "Ejecutivo")
if "app_started" not in st.session_state:
    st.session_state.app_started = False
if "theme_mode" not in st.session_state:
    st.session_state.theme_mode = "light"  # el jefe pidió blanco por defecto; oscuro es opcional, elegido por cada quien

st.set_page_config(
    page_title=NOMBRE_APP, page_icon="docs/iconos/favicon-64.png", layout="wide",
    initial_sidebar_state="collapsed" if not st.session_state.app_started else "auto",
)

_DARK = st.session_state.theme_mode == "dark"

inject_theme(_DARK)

if "authenticated" not in st.session_state: st.session_state.authenticated=False
if "auth_user" not in st.session_state: st.session_state.auth_user=None

# La portada va antes que el acceso: con el acceso primero, quien llegaba a conocer la app se encontraba con un
# usuario y una contraseña y creía que no podía entrar.
if not st.session_state.app_started:
    _eleccion = render_landing()
    if _eleccion == "ejemplo":
        _visita.probar()
        st.rerun()
    if _eleccion:
        st.session_state.app_started = True
        st.rerun()
    st.stop()

# El login solo se activa si hay base de datos configurada (ahí es donde se
# guardan los usuarios de forma persistente). Sin eso, no hay dónde guardar
# cuentas entre sesiones, así que la app sigue funcionando sin login, igual
# que antes. Quien prueba con el ejemplo pasa sin cuenta, y sin nada del equipo (ui/visita.py).
if _visita.pide_acceso() and not _visita.es_visita():
    from ui.login import render_login
    render_login()
    st.stop()

if "workbook" not in st.session_state: st.session_state.workbook=None
if "filters" not in st.session_state: st.session_state.filters={}
if "comparison_result" not in st.session_state: st.session_state.comparison_result=None
if "comparison_error" not in st.session_state: st.session_state.comparison_error=None
if "comparison_raw_files" not in st.session_state: st.session_state.comparison_raw_files=None
if "comparison_filters" not in st.session_state: st.session_state.comparison_filters={}
if "tracking_data" not in st.session_state: st.session_state.tracking_data=None
if "tracking_error" not in st.session_state: st.session_state.tracking_error=None

# Si hay una base de datos compartida configurada (ver core/db_engine.py),
# cualquiera que abra la app ve automáticamente el historial más reciente
# que haya guardado cualquier otra persona del equipo — sin subir nada.
if db_engine.is_configured() and not _visita.es_visita() and st.session_state.tracking_data is None:
    try:
        loaded = db_engine.load_from_db()
        if not loaded.empty:
            st.session_state.tracking_data = loaded
    except Exception as e:
        st.session_state.tracking_error = t("No se pudo conectar a la base de datos compartida: {error}", error=e)
if "focus_dimension" not in st.session_state: st.session_state.focus_dimension=None
if "focus_metric" not in st.session_state: st.session_state.focus_metric=None
if "focus_view" not in st.session_state: st.session_state.focus_view=None

if "analysis_mode" not in st.session_state:
    st.session_state.analysis_mode = None
# «Práctico» ya no existe (era una segunda puerta al mismo panel) y «avanzado»
# pasó a llamarse «completo»: una sesión abierta con un modo viejo entra al
# panel en vez de quedar en una pantalla que ya no está.
if st.session_state.analysis_mode not in (None, "completo", "territorial", "logistica"):
    st.session_state.analysis_mode = "completo"

if st.session_state.analysis_mode is None:
    choice = render_mode_choice()
    if choice:
        st.session_state.analysis_mode = choice
        st.rerun()
    st.stop()

# Territorial y Logística son rutas propias: pantalla completa, su propio
# cargador y su propio layout. Se detienen aquí para no dibujar además el
# panel completo por debajo.
if st.session_state.analysis_mode == "logistica":
    render_logistica_page()
    st.stop()

if st.session_state.analysis_mode == "territorial":
    render_territorial_page()
    st.stop()


# ── Estructura de la pantalla ──────────────────────────────────────────────
# Menú lateral oscuro (la «consola»): la marca, la base abierta, las cinco
# secciones en el orden en que se usan y el nivel de detalle; abajo, plegado,
# el archivo y las herramientas. Arriba del contenido: «Pregúntale», los
# filtros (en un desplegable, con fichas que dicen qué se está viendo), el
# Asistente y Exportar; debajo, las pestañas de la sección abierta.
#
# Antes había cuatro franjas antes del contenido (marca, «Analizando», 17
# pestañas en dos o tres filas y la cabecera de la vista) y la barra lateral
# tenía más de 20 controles con el mismo peso. La portada grande (hero_app)
# queda solo mientras no hay archivo.
# La pantalla de carga (ui/components/carga.py): cubre la lectura del archivo y el primer cálculo.
with st.container(key="carga"):
    _carga = st.empty()
if st.session_state.get("armando"):
    pantalla_de_carga(_carga, st.session_state["armando"])
# Un ejemplo pedido desde la guía se abre aquí, antes de dibujar nada, como si se acabara de subir.
try:
    _guia.cargar_pendiente(lambda nombre: pantalla_de_carga(_carga, nombre))
except Exception as _error_ejemplo:
    _carga.empty()
    st.error(t("No pudimos procesar este archivo: {error}", error=_error_ejemplo))

# La carpeta automática se abre sola al entrar y se vuelve a leer cuando cambia (ui/automatico.py).
_automatico.atender(lambda nombre: pantalla_de_carga(_carga, nombre) if nombre else _carga.empty())
_automatico.avisar_cambio()

if not st.session_state.get("workbook"):
    hero_app(NOMBRE_APP, t("De Excel crudo a decisiones: qué pasó, dónde pasó, qué lo explica y qué conviene revisar."),
             [t("Qué pasó"), t("Dónde pasó"), t("Por qué"), t("Qué hacer")], compacto=False)

# El nivel de detalle se dibuja al final (dentro del menú, debajo de las
# secciones) pero se necesita desde ya para armar las secciones. Manda `view_mode`, que solo cambia cuando la
# persona pulsa el selector (`_elegir_nivel`) o al cargar varios archivos. No se lee del propio selector: cambiar el
# tema o el color recarga antes de llegar a dibujarlo y Streamlit lo devuelve a su primera opción, así que un Analista
# terminaba en Ejecutivo y de vuelta en Inicio.
st.session_state["view_mode_radio"] = st.session_state.view_mode


def _cambiar_tema():
    nuevo = "light" if st.session_state.theme_mode == "dark" else "dark"
    st.session_state.theme_mode = st.session_state["theme_mode_radio"] = nuevo


def _elegir_nivel():
    st.session_state.view_mode = st.session_state["view_mode_radio"]


with st.sidebar:
    st.markdown(f'<div class="sidebar-logo"><div class="sidebar-logo-mark">{_iconos.LOGO}</div><div class="sidebar-logo-text">{NOMBRE_APP}'
                f'<small>{t("Analítica para decidir")}</small></div></div>', unsafe_allow_html=True)
    _tarjeta_base = st.container()
    _estado_auto = st.container()
    _rail = st.container()
    _rail_secciones = _rail.container()
    _rail_modo = _rail.container()

    _wb_before = st.session_state.workbook
    _nombre_corto = ""
    if _wb_before:
        _n = str(_wb_before["filename"])
        _nombre_corto = _n if len(_n) <= 26 else _n[:24].rstrip() + "…"
    if _wb_before:
        st.markdown(f'<div class="sidebar-grupo">{t("Archivo y ajustes")}</div>', unsafe_allow_html=True)
    with st.expander(
        _iconos.nombre(t("📂 Cambiar archivos") if _wb_before else t("📤 Cargar Excel / CSV")),
        expanded=(_wb_before is None), icon=":material/folder_open:" if _wb_before else ":material/upload_file:",
    ):
        # Uno o varios: con varios (las ventas de cada mes, la estructura, las
        # metas…) se reconocen, se ordenan, se limpian y se unen en una base
        # (core/consolidar.py); la vista «🧩 Archivos unidos» muestra cómo.
        uploads=None if _visita.en_vez_de_subir("visita_entrar_menu") else st.file_uploader(t("Cargar Excel / CSV"),type=["xlsx","xls","xlsb","xlsm","csv"], key="single_upload",
                                 accept_multiple_files=True, label_visibility="collapsed",
                                 help=t("Puedes subir varios a la vez: se reconocen (resultados, metas, estructura, "
                                      "catálogos), se ordenan, se limpian y se unen en una sola base."))
        _varios = len(uploads or []) > 1
        if uploads and st.button(t("Unir y analizar {n} archivos", n=len(uploads)) if _varios else t("Analizar archivo"),
                                 type="primary",width="stretch"):
            _abierto = False
            pantalla_de_carga(_carga, uploads[0].name if not _varios else t("{n} archivos", n=len(uploads)))
            with st.spinner(t("Leyendo cada archivo, reconociendo qué es y uniéndolos...") if _varios
                            else t("Analizando estructura, fechas, calidad y relaciones...")):
                try:
                    if _varios:
                        st.session_state.workbook=unir_archivos(uploads)
                        # Unir varios archivos es trabajo de analista: se abre ese nivel de detalle
                        # (el selector se dibuja más abajo, así que todavía se puede fijar su valor).
                        st.session_state["view_mode_radio"]="Analista"
                        st.session_state.view_mode="Analista"
                        ir_a(V_ARCHIVOS)
                    else:
                        st.session_state.workbook=load_workbook(uploads[0])
                        olvidar_varios()
                    st.session_state.filters={}
                    st.session_state.pop("selector_hoja", None)
                    _abierto = True
                except Exception as e:
                    _carga.empty()
                    st.error(t("No pudimos procesar este archivo: {error}", error=e))
                    # Detalle técnico plegado: Streamlit Cloud censura el
                    # mensaje real de los errores no capturados; con esto se ve
                    # el punto exacto del código en un solo paso.
                    import traceback as _tb
                    _frames = [f for f in _tb.extract_tb(e.__traceback__)
                               if "site-packages" not in str(f.filename)]
                    _detalle = "\n".join(
                        t("{ubicacion} en {funcion}()",
                          ubicacion=f"{str(f.filename).split(chr(92))[-1].split('/')[-1]}:{f.lineno}",
                          funcion=f.name)
                        for f in _frames[-6:]
                    )
                    with st.expander(t("Ver detalle técnico (cópialo si necesitas reportarlo)")):
                        st.code(f"{type(e).__name__}: {e}\n\n{t('Recorrido:')}\n{_detalle}", language="text")
            if _abierto:
                # Se dibuja todo de nuevo, ya con el archivo abierto: el menú y el panel salen completos de una vez.
                st.session_state["armando"] = st.session_state.workbook["filename"]
                st.rerun()
        if _wb_before and not _visita.es_visita():
            _guardado = _wb_before.get("guardado") or {}
            st.caption(t("Abierto: informe guardado «{informe}» ({archivo}). Sube un archivo para reemplazarlo.",
                         informe=_guardado["nombre"], archivo=_nombre_corto) if _guardado else
                       t("Abierto: {archivo}. Sube otro (o varios) para reemplazarlo.", archivo=_nombre_corto))
        # Los otros modos, uno al lado del otro y con el nombre corto.
        _modo_a, _modo_b = st.columns(2)
        if _modo_a.button(t("🗺️ Territorial"), width="stretch", key="switch_to_territorial",
                          help=t("Análisis Territorial: el mismo archivo leído por zonas.")):
            st.session_state.analysis_mode = "territorial"
            st.rerun()
        if _modo_b.button(t("🚚 Logística"), width="stretch", key="switch_to_logistica",
                          help=t("Seguimiento de Logística: una sección propia, con su propio archivo.")):
            st.session_state.analysis_mode = "logistica"
            st.rerun()

    # Informes guardados: se abren sin el archivo (core/guardados, en una carpeta del computador).
    from ui import guardados as _guardados
    if not _visita.es_visita():
        _guardados.lista(abierto=_wb_before is None)

    wb=st.session_state.workbook
    # Un último mes que es una proyección no se suma como si hubiera cerrado (core/mes_sin_cerrar.py).
    _mes_sin_cerrar.revisar(wb)
    if wb:
        # Las hojas ocultas en Excel quedan fuera del selector salvo que se
        # pidan: son las de trabajo de quien armó el archivo. Con una sola hoja
        # el selector no aparece (no hay nada que elegir).
        _ocultas = wb.get("ocultas") or set()
        _visibles = [h for h in wb["sheets"] if h not in _ocultas] or list(wb["sheets"])
        _ver_ocultas = False
        if _ocultas and len(_visibles) < len(wb["sheets"]):
            _ver_ocultas = st.checkbox(t("Ver también las hojas ocultas ({n})", n=len(_ocultas)), key="ver_hojas_ocultas")
        _opciones = list(wb["sheets"]) if _ver_ocultas else _visibles
        if len(_opciones) > 1:
            st.markdown(f'<p class="sidebar-section-label">{t("Hoja")}</p>', unsafe_allow_html=True)
        if st.session_state.get("selector_hoja") not in _opciones:
            st.session_state.pop("selector_hoja", None)
        sheet=st.selectbox(t("Hoja"), _opciones, label_visibility="collapsed",
                           format_func=lambda h: t("{hoja} (oculta)", hoja=h) if h in _ocultas else h,
                           disabled=len(_opciones) <= 1, key="selector_hoja")
        item=wb["sheets"][sheet]
        st.session_state.active_sheet = sheet
        # Lo que se decidió dejar fuera (columnas y registros, «✂️ Qué usar del archivo»):
        # los filtros no ofrecen lo que el análisis no usa.
        df,schema=_depurar.aplicar(item["processed"],item["profile"]["schema"],item.get("depuracion"))
        mode_info=detect_dataset_mode(df, schema)
        # Nombres mal escritos, fechas que no se leían, filas repetidas: a la
        # mano, porque es lo primero que se hace con un archivo nuevo.
        st.button(_iconos.nombre(t("🧹 Ordenar y corregir el archivo")), key="ir_a_organizar", width="stretch", icon=_iconos.de("ordenar"),
                  on_click=ir_a, args=(V_ORGANIZAR,),
                  help=t("Corrige nombres de columnas, fechas que no se leen, palabras mal escritas y filas "
                       "repetidas, y descarga el Excel ordenado."))
        if not _visita.es_visita():
            _guardados.panel_guardar(wb, sheet)
        # La base abierta, arriba del menú: qué archivo, cuántos registros y hasta qué fecha.
        _hasta = ""
        for _col_fecha in schema.get("dates", []):
            if _col_fecha in df.columns:
                _f = pd.to_datetime(df[_col_fecha], errors="coerce").dropna()
                if len(_f):
                    _hasta = t(" · hasta {fecha}", fecha=_f.max().strftime("%m/%d/%Y" if idioma() == "en" else "%d/%m/%Y"))
                    break
        _total_base = t("{registros} registros · {columnas} columnas",
                        registros=miles(len(df)), columnas=len(df.columns))
        _tarjeta_base.markdown(
            f'<div class="rail-base" title="{_html.escape(str(wb["filename"]))}"><div class="rail-base-ceja"><i></i>{t("Base lista")}</div>'
            f'<b>{_html.escape(str(item["profile"].get("titulo") or wb["filename"]))}</b>'
            f'<span>{_total_base}{_html.escape(_hasta)}</span></div>',
            unsafe_allow_html=True,
        )

        _automatico.recordar()
        with _estado_auto:
            _automatico.estado_lateral()

    # ── Pie: lo que casi nunca se toca ────────────────────────────────────
    st.markdown('<div class="sidebar-foot"></div>', unsafe_allow_html=True)
    with st.expander(_iconos.nombre(t("⚙️ Ajustes")), expanded=False, icon=":material/settings:"):
        temas = {"light": "☀️ Claro", "dark": "🌙 Oscuro"}
        # El valor sale de theme_mode y no de `index`: el botón 🌙 de la barra también lo cambia.
        st.session_state["theme_mode_radio"] = st.session_state.get("theme_mode_radio") or st.session_state.theme_mode
        new_theme = st.radio(
            t("Tema"), list(temas), horizontal=True,
            format_func=lambda clave: t(temas.get(clave, clave)),
            key="theme_mode_radio",
        )
        if new_theme != st.session_state.theme_mode:
            st.session_state.theme_mode = new_theme
            st.rerun()
        # Solo estético: el color de la marca y de las secciones. El semáforo no cambia.
        from ui.components.colores import CLAVE_ESTADO as _CLAVE_COLOR, PALETAS as _PALETAS, POR_SECCION as _POR_SECCION
        _color_antes = st.session_state.get(_CLAVE_COLOR, _POR_SECCION)
        _color = st.selectbox(t("Color del panel"), list(_PALETAS),
                              index=list(_PALETAS).index(_color_antes) if _color_antes in _PALETAS else 0,
                              key="color_panel_select", format_func=t,
                              help=t("Solo cambia cómo se ve. El verde, el ámbar y el rojo siguen diciendo bien, en "
                                   "riesgo y mal."))
        if _PALETAS.get(_color):
            st.markdown(f'<div style="height:6px;border-radius:99px;margin:-4px 0 8px;background:linear-gradient(90deg,'
                        f'{_PALETAS[_color]},{_PALETAS[_color]}55)"></div>', unsafe_allow_html=True)
        if _color != _color_antes:
            st.session_state[_CLAVE_COLOR] = _color
            st.rerun()
        seleccionar_idioma("idioma_ajustes")
        if st.session_state.get("auth_user"):
            u = st.session_state.auth_user
            name = u.get("display_name") or u.get("username") or t("Invitado")
            st.markdown(
                f'<div class="sidebar-account"><div class="sidebar-account-avatar"><span class="ic-m" translate="no">person</span></div>'
                f'<div class="sidebar-account-info"><span class="sidebar-account-label">{t("Sesión activa")}</span>'
                f'<span class="sidebar-account-name">{name}</span></div></div>',
                unsafe_allow_html=True,
            )
            if st.button(_iconos.nombre(t("🚪 Salir")), key="logout_btn", width="stretch", icon=":material/logout:"):
                from core import auth_engine  # importado aquí: el login se carga solo cuando hace falta
                auth_engine.logout()
                st.rerun()
        # El tipo de datos detectado explica por qué aparecen unas pestañas y no otras.
        if wb:
            st.caption(t("Tipo de datos detectado: **{tipo}** ({confianza}% de confianza)",
             tipo=t(mode_info["label"]), confianza=f'{mode_info["confidence"] * 100:.0f}'))
        # Versión desplegada: cuando un cambio "no aparece", responde en un
        # vistazo si la app corre el código nuevo o uno anterior.
        st.caption(t("Código en ejecución: {version}", version=etiqueta_version()))

    if not _visita.es_visita():      # comparar, seguimiento y estructura parten de subir archivos
        with st.expander(_iconos.nombre(t("🧰 Herramientas avanzadas")), expanded=False, icon=":material/construction:"):
            st.markdown(f'<p class="sidebar-section-label" style="margin-top:0;">{t("⚖️ Comparar periodos o archivos")}</p>', unsafe_allow_html=True)
            compare_uploads=st.file_uploader(
                t("Selecciona 2 o más archivos"),
                type=["xlsx","xls","xlsb","xlsm","csv"],
                accept_multiple_files=True,
                key="compare_uploads",
                help=t("Ej.: Enero 2024, Enero 2025. También puedes cargar varios periodos.")
            )
            if compare_uploads and st.button(t("Comparar archivos"), width="stretch"):
                if len(compare_uploads) < 2:
                    st.warning(t("Selecciona al menos dos archivos para comparar."))
                else:
                    with st.spinner(t("Buscando variables equivalentes y calculando cambios...")):
                        try:
                            workbooks=[load_workbook(f) for f in compare_uploads]
                            prepared=prepare_comparison(workbooks)
                            st.session_state.comparison_raw_files=prepared["files"]
                            st.session_state.comparison_filters={}
                            st.session_state.comparison_result=build_comparison(prepared)
                            st.session_state.comparison_error=None
                        except Exception as e:
                            st.session_state.comparison_result=None
                            st.session_state.comparison_error=str(e)
            if st.session_state.comparison_result:
                cr=st.session_state.comparison_result
                st.success(t("Comparativa lista · {n} archivos", n=len(cr["files"])))
            if st.session_state.comparison_error:
                st.error(t("No pudimos crear la comparativa: {error}", error=st.session_state.comparison_error))

            st.divider()
            st.markdown(f'<p class="sidebar-section-label">{t("📍 Seguimiento consolidado")}</p>', unsafe_allow_html=True)
            if db_engine.is_configured():
                st.caption(t("🟢 Conectado a la base de datos compartida — todo el equipo ve la misma información con este link."))
            else:
                st.caption(t("🟡 Sin base de datos conectada todavía — modo manual: exporta el consolidado y vuelve a subirlo la próxima vez."))
            tracking_new_files = st.file_uploader(
                t("Excel nuevos a procesar"),
                type=["xlsx", "xls", "xlsb", "xlsm", "csv"],
                accept_multiple_files=True,
                key="tracking_new_uploads",
            )
            tracking_consolidated_file = None
            if not db_engine.is_configured():
                tracking_consolidated_file = st.file_uploader(
                    t("Historial consolidado (opcional, el que descargaste la vez anterior)"),
                    type=["xlsx"],
                    accept_multiple_files=False,
                    key="tracking_consolidated_upload",
                    help=t("Si no lo subes, se parte de cero solo con los archivos nuevos."),
                )
            if tracking_new_files and st.button(t("Procesar seguimiento"), width="stretch", key="tracking_process_btn"):
                with st.spinner(t("Cruzando funcionarios entre archivos...")):
                    try:
                        if db_engine.is_configured():
                            existing = db_engine.load_from_db()
                        elif tracking_consolidated_file is not None:
                            existing = read_consolidated(tracking_consolidated_file)
                        else:
                            existing = None
                        batch_label = datetime.now().strftime("%Y-%m-%d %H:%M")
                        new_long_parts = []
                        for f in tracking_new_files:
                            sources = ingest_file(f, batch_label=batch_label)
                            if not sources:
                                st.warning(t("'{archivo}' no tiene una columna de ID o nombre reconocible; se omitió del cruce.", archivo=f.name))
                                continue
                            new_long_parts.append(sources_to_long(sources, upload_batch=batch_label))
                        new_long = pd.concat(new_long_parts, ignore_index=True) if new_long_parts else pd.DataFrame()
                        combined = merge_long(existing, new_long)
                        if db_engine.is_configured():
                            db_engine.save_to_db(combined)
                        st.session_state.tracking_data = combined
                        st.session_state.tracking_error = None
                    except Exception as e:
                        st.session_state.tracking_error = str(e)
            if st.session_state.tracking_data is not None and not st.session_state.tracking_data.empty:
                td = st.session_state.tracking_data
                st.success(t("Seguimiento listo · {personas} funcionarios · {archivos} archivos",
                             personas=td["person_key"].nunique(), archivos=td["source_file"].nunique()))
            if st.session_state.tracking_error:
                st.error(t("No pudimos procesar el seguimiento: {error}", error=st.session_state.tracking_error))

            # Estructura comercial: varios archivos (estructura, puntos, metas,
            # ventas) cruzados en una sola tabla que pasa a ser el archivo activo;
            # todo vive en ui/estructura.py y core/estructura.py.
            st.divider()
            render_cargador_estructura()

if not st.session_state.workbook:
    if st.session_state.comparison_result:
        render_comparison(st.session_state.comparison_result)
        st.stop()
    if st.session_state.tracking_data is not None and not st.session_state.tracking_data.empty:
        render_tracking(st.session_state.tracking_data)
        st.stop()
    st.info(t("Carga uno o varios archivos en el menú de la izquierda para comenzar. También puedes comparar periodos "
            "o usar el seguimiento consolidado en «🧰 Herramientas avanzadas»."))
    if not _visita.es_visita():
        _automatico.tarjeta_inicio()
        _guardados.tarjetas_inicio()
    _guia.render_guia()
    st.stop()

# Se vuelven a tomar aquí y no de la barra lateral: allá nacen dentro de
# `if wb:`, y aunque el `st.stop()` de arriba garantiza que existen, el editor
# no lo sabe. Son los mismos valores: la barra lateral acaba de guardar la hoja.
wb=st.session_state.workbook
sheet=st.session_state.active_sheet
item=wb["sheets"][sheet]
# Columnas que no se usan y registros que no cuentan (core/depurar.py): una decisión sobre los datos,
# no un filtro. Se aplica aquí, antes que todo, y la hoja cargada queda intacta para poder deshacerla.
df,schema=_depurar.aplicar(item["processed"].copy(),item["profile"]["schema"],item.get("depuracion"))
_df_en_uso=df

# ── Barra superior: buscar, filtrar, asistente y exportar ──────────────────
# El periodo solo cuenta como filtro si recorta algo: el selector de fechas
# siempre deja una regla, aunque cubra el archivo completo.
_regla_fecha = st.session_state.filters.get("__date__")
_fecha_recorta = (isinstance(_regla_fecha, dict) and _regla_fecha.get("column") in df.columns
                  and periodo_recorta(df[_regla_fecha["column"]], _regla_fecha))
_n_filtros = (sum(1 for c in st.session_state.filters if not str(c).startswith("__")) + (1 if _fecha_recorta else 0)
              + bool(str(st.session_state.get("natural_query_search") or "").strip()))
_visita.franja()
with st.container(key="app_mando"):
    _c_preg, _c_filtros, _c_asis, _c_exp, _c_guia, _c_tema = st.columns([4.7, 1.45, 1.4, 1.35, 1.1, .55], vertical_alignment="center")
    # El buscador se dibuja más abajo, cuando ya se sabe qué pantallas tiene este archivo.
    _hueco_buscador=_c_preg.container()
    with _c_filtros.popover(_iconos.nombre(t("🎚️ Filtros · {n}", n=_n_filtros) if _n_filtros else t("🎚️ Filtros")), icon=":material/tune:", width="stretch"):
        # Por palabras: también se llena desde el buscador («Ver solo los datos con «Bogotá»»).
        query=st.text_input(t("Buscar en los datos"), key="natural_query_search",
                            placeholder=t("Bogotá, producto X, mayores a 100000…"))

        # ── Búsqueda principal de persona ────────────────────────────────
        # Si el archivo tiene Nombre + Apellidos, el usuario trabaja con una
        # sola identidad completa. No debe tener que combinar tres filtros.
        full_name = schema.get("full_name", {})
        full_name_col = full_name.get("column") if isinstance(full_name, dict) else None
        if full_name_col and full_name_col in df.columns:
            names = (df[full_name_col].dropna().astype(str).str.strip())
            names = sorted([x for x in names.unique().tolist() if x], key=str.casefold)
            name_key = f"person_filter_{sheet}"
            current_name = st.session_state.get(name_key)
            if current_name not in names:
                current_name = None
            selected_name = st.selectbox(
                t("Buscar persona"),
                names,
                index=(names.index(current_name) if current_name in names else None),
                key=name_key,
                placeholder=t("Busca y selecciona un nombre completo…"),
                help=t("Empieza a escribir para encontrar un nombre. Al seleccionarlo, todos los datos relacionados se filtran automáticamente."),
            )
            if selected_name:
                st.session_state.filters[full_name_col] = {"op":"in", "value":[selected_name]}
                st.success(t("Mostrando todo lo relacionado con **{persona}**", persona=selected_name))
            elif full_name_col in st.session_state.filters:
                st.session_state.filters.pop(full_name_col, None)

        # ── Periodo ───────────────────────────────────────────────────────
        if schema["dates"]:
            dc=schema["dates"][0]
            vals=df[dc].dropna()
            if len(vals):
                lo,hi=vals.min().date(),vals.max().date()
                dr=st.date_input(t("📅 Periodo"),value=(lo,hi),min_value=lo,max_value=hi, key=f"period_filter_{sheet}")
                if isinstance(dr,tuple) and len(dr)==2:
                    # El día final entra completo (hasta las 23:59:59.999999): si la
                    # columna trae hora, el último día no queda por fuera.
                    end_of_day = pd.Timestamp(dr[1]) + pd.Timedelta(days=1) - pd.Timedelta(microseconds=1)
                    st.session_state.filters["__date__"]={"column":dc,"start":pd.Timestamp(dr[0]),"end":end_of_day}

        # ── Filtros por columna ──────────────────────────────────────────
        # Cualquier columna del archivo tiene su filtro, según su tipo (ui/filtros.py).
        # La fecha también participa en la cascada.
        filter_source=df
        date_rule=st.session_state.filters.get("__date__")
        if isinstance(date_rule,dict) and date_rule.get("column") in df.columns:
            try:
                filter_source=recortar_periodo(df, date_rule)
            except Exception:
                filter_source=df
        render_filtros_por_columna(df, schema, sheet, full_name_col, filter_source)

        # ── Métrica a analizar ────────────────────────────────────────────
        # Todas las vistas se calculan sobre esta métrica (agregar una columna
        # numérica en «Más columnas» la elige sola: ui/filtros.metrica_recien_elegida).
        _metricas_hoja=metric_candidates(df, schema)
        if len(_metricas_hoja)>1:
            _clave_metrica=f"metrica_{sheet}"
            if st.session_state.get(_clave_metrica) not in _metricas_hoja:
                st.session_state.pop(_clave_metrica, None)
            st.selectbox(t("📊 Métrica a analizar"), _metricas_hoja, key=_clave_metrica,
                         help=t("Todas las pestañas —resumen, comparaciones, planes y predicciones— se calculan sobre esta métrica."))

        if _n_filtros:
            if st.button(t("✕ Limpiar filtros"), width="stretch", key=f"clear_filters_{sheet}"):
                st.session_state.filters={}
                for k in list(st.session_state.keys()):
                    if str(k).startswith("filter_") or str(k).startswith("person_filter_") or str(k).startswith("period_filter_") or k=="natural_query_search":
                        st.session_state.pop(k, None)
                st.rerun()
    _c_asis.button(_iconos.nombre(t("🤖 Asistente")), key="top_asistente", icon=_iconos.de(V_ASISTENTE), width="stretch", on_click=ir_a, args=(V_ASISTENTE,))
    _c_exp.button(_iconos.nombre(t("⬇️ Exportar")), key="top_exportar", icon=_iconos.de(V_EXPORTAR), type="primary", width="stretch",
                  on_click=ir_a, args=(V_EXPORTAR,))
    _c_guia.button(t("Guía"), key="top_guia", icon=_iconos.de(V_GUIA), width="stretch", on_click=ir_a, args=(V_GUIA,), help=t("Guía: cómo se usa cada cosa"))
    _oscuro = st.session_state.theme_mode == "dark"
    _c_tema.button(" ", key="top_tema", icon=":material/light_mode:" if _oscuro else ":material/dark_mode:", width="stretch", on_click=_cambiar_tema,
                   help=t("Pasar a modo claro") if _oscuro else t("Pasar a modo oscuro"))
_contexto = st.empty()
_fila_nav = st.container()

# La métrica elegida viaja dentro del esquema: así todas las vistas la toman
# como principal sin cambiar la firma de cada una.
_metrica_elegida=st.session_state.get(f"metrica_{sheet}")
if _metrica_elegida and _metrica_elegida in df.columns:
    schema={**schema,"metrica_preferida":_metrica_elegida}
perfil_vista={**item["profile"],"schema":schema}

# Los filtros se aplican de forma defensiva: un filtro de una columna que ya
# no existe (se cambió de hoja o de archivo) se descarta, nunca rompe el panel.
valid_filters = {}
if "__date__" in st.session_state.filters:
    f=st.session_state.filters["__date__"]
    date_col=f.get("column")
    if date_col in df.columns:
        valid_filters["__date__"]=f
    else:
        st.session_state.filters.pop("__date__", None)

for c,r in list(st.session_state.filters.items()):
    if str(c).startswith("__"): continue
    if c in df.columns:
        valid_filters[c]=r
    else:
        st.session_state.filters.pop(c, None)

if "__date__" in valid_filters:
    # Con el periodo completo no sale nadie: las filas sin fecha también cuentan.
    df = recortar_periodo(df, valid_filters["__date__"])

# Todas las reglas por columna pasan por el mismo motor que usan las demás
# vistas: `apply_filters` devuelve UNA tabla (no se desempaqueta).
reglas_por_columna={c:r for c,r in valid_filters.items() if not str(c).startswith("__")}
if reglas_por_columna:
    df=apply_filters(df,reglas_por_columna)
if query:
    _encontrados,_=natural_filter(df,query,schema)
    if len(_encontrados):
        df=_encontrados
    else:
        # Un panel con cero registros no dice nada: se borra la búsqueda, se avisa y se deja todo a la vista.
        st.session_state["busqueda_sin_filas"]=query.strip()
        st.session_state.pop("natural_query_search", None)
        st.rerun()
_sin_filas=st.session_state.pop("busqueda_sin_filas", None)
if _sin_filas:
    st.warning(t("No encontré «{consulta}» en los datos, así que sigues viendo todo.", consulta=_sin_filas))

# ── Fichas: qué se está viendo ─────────────────────────────────────────────
# Reemplazan la tarjeta «Analizando»: en una línea, qué tabla, cuántos
# registros (y qué parte del archivo si hay filtros), el periodo, la métrica
# y qué filtros están puestos.
_fechas_hoja=None
if "__date__" in valid_filters:
    _serie_fecha=pd.to_datetime(_df_en_uso[valid_filters["__date__"]["column"]],errors="coerce").dropna()
    if len(_serie_fecha):
        _fechas_hoja=(_serie_fecha.min(),_serie_fecha.max())
seleccion=resumen_seleccion(valid_filters,len(df),len(_df_en_uso),_fechas_hoja,query)
_periodo_hoja=None
for _col_fecha in schema.get("dates", []):
    if _col_fecha in df.columns:
        _f=pd.to_datetime(df[_col_fecha],errors="coerce").dropna()
        if len(_f):
            _periodo_hoja=f"{format_month_year(_f.min())} – {format_month_year(_f.max())}"
            break
_fichas=[("table_rows", str(item["profile"].get("titulo") or sheet))]
_frase_dep=_depurar.frase_ficha(item.get("depuracion"),item["processed"])
if _frase_dep:
    _fichas.append(("content_cut", _frase_dep))
if seleccion["filtrado"]:
    _fichas.append(("filter_alt", t("{visibles} de {total} registros · {porcentaje}%", visibles=miles(seleccion["visibles"]),
                            total=miles(seleccion["total"]), porcentaje=f'{seleccion["porcentaje"]:.0f}')))
else:
    _fichas.append(("receipt_long", t("{n} registros", n=miles(seleccion["total"]))))
if _periodo_hoja:
    _fichas.append(("date_range", _periodo_hoja))
if schema.get("metrica_preferida"):
    _fichas.append(("monitoring", str(schema["metrica_preferida"])))
_fichas += [("tune", str(_frase)) for _frase in seleccion["frases"][:4]]
_contexto.markdown(
    '<div class="ctx-linea">' + "".join(
        f'<span class="ctx-chip{" activo" if _i in ("tune", "content_cut") else ""}"><span class="ic-m" aria-hidden="true">{_i}</span> {_html.escape(_t)}</span>' for _i, _t in _fichas)
    + "</div>",
    unsafe_allow_html=True,
)

mode_info=detect_dataset_mode(df, schema)
# Las metas de un archivo aparte (archivos unidos), ya recortadas por los filtros, viajan en
# el esquema: así el ranking, «Cómo va cada uno», «Qué atacar» y los informes miden a cada
# uno contra SU meta y no por cuánto vende (core/contexto.metas_de).
_metas_ext=metas_externas(wb,sheet,valid_filters)
if _metas_ext:
    schema={**schema,"metas_externas":_metas_ext}
    perfil_vista={**perfil_vista,"schema":schema}
_clave_panel = _firma_cache(df, schema, schema.get("metrica_preferida"),
                            next((c for c in schema.get("dates", []) if c in df), None),
                            perfil_vista.get("quality"), perfil_vista.get("cleaning_log"))
dashboard = _cached_build_dashboard(_clave_panel, df, perfil_vista)


@st.cache_data(show_spinner=False, max_entries=12, ttl=1800)
def _capacidades(clave, _df, _schema, metrica, catalogo):
    geo = supports_georeferencing(_df, _schema)
    if catalogo:
        return geo, False, None, None, False
    return (geo, has_entity(_df, _schema), dimension_sugerida(_df, _schema, None),
            columna_cliente(_df, _schema), puede_brechas(_df, _schema, metrica))


_es_catalogo = mode_info["mode"] in {"catalog", "reference"}
_metrica_vistas = None if _es_catalogo else metrica_principal(df, schema, dashboard)
(geo_enabled, geo_meta), _entidad, _dim_metas, _cliente, _brechas = _capacidades(
    _clave_panel, df, schema, _metrica_vistas, _es_catalogo)

if st.session_state.get("focus_view"):
    st.info(t("Análisis enfocado: {vista}. Revisa los gráficos y filtros visibles para profundizar.",
              vista=t(st.session_state.focus_view)))

# Capacidades individuales: solo aparecen si el Excel realmente contiene una identidad.
full_name_info = schema.get("full_name", {}) if isinstance(schema.get("full_name"), dict) else {}
profile_enabled = bool(full_name_info.get("column") and full_name_info.get("column") in df.columns)

# "Varias hojas" solo aparece con 2+ hojas que de verdad tengan datos.
usable_sheet_count = sum(
    1 for _s in wb["sheets"].values()
    if isinstance(_s, dict) and isinstance(_s.get("processed"), pd.DataFrame) and not _s["processed"].empty
)
multi_sheet_enabled = usable_sheet_count >= 2

# ── Secciones ──────────────────────────────────────────────────────────────
# Inicio (la portada: lo que hay que saber hoy y el mapa del panel) y las
# secciones, cada una una pregunta del gerente, en el orden en que se hacen:
# ¿Cómo vamos? › ¿Quién va bien? › ¿Dónde pasa? › ¿Por qué pasó? › ¿Qué hacemos? › Tus datos.
# Sus vistas son las pestañas de arriba. Las que dependen del archivo (mapa,
# estructura, un caso, comparar archivos, varias hojas) solo aparecen si
# aplican; Analista suma las herramientas finas. Solo se ejecuta la vista abierta.
V_INICIO, V_RESUMEN, V_ATACAR = VISTA_INICIO, VISTA_RESUMEN, VISTA_ATACAR
V_CUADRO, V_CANALES, V_PROYECCION = VISTA_CUADRO, VISTA_CANALES, VISTA_PROYECCION
_ANALISTA = st.session_state.get("view_mode", "Ejecutivo") == "Analista"


def _render_inicio():
    # Si alguna alerta propia («🔔 Mis alertas») se disparó, Inicio lo dice primero.
    if mode_info["mode"] not in {"catalog", "reference"}:
        aviso_alertas(df, schema, dashboard.get("primary_metric"), V_ALERTAS)
    render_home(wb, sheet, mode_info, dashboard, seleccion=seleccion, df=df, schema=schema)


def _render_resumen_dia():
    aviso_mes(item, sheet)
    # El resumen del día necesita una fecha (un «mes en curso»); sin ella, el Inicio de siempre.
    aviso_alertas(df, schema, dashboard.get("primary_metric"), V_ALERTAS)
    if not render_resumen_dia(df, schema, dashboard, wb, sheet, valid_filters):
        render_home(wb, sheet, mode_info, dashboard, seleccion=seleccion, df=df, schema=schema)


def _render_portada(secciones_mapa, destinos):
    aviso_mes(item, sheet)
    # La portada nueva necesita un «mes en curso» (una fecha); sin ella, el Inicio de siempre.
    aviso_alertas(df, schema, dashboard.get("primary_metric"), V_ALERTAS)
    if not render_inicio(df, schema, dashboard, wb, sheet, valid_filters, destinos, secciones_mapa):
        render_home(wb, sheet, mode_info, dashboard, seleccion=seleccion, df=df, schema=schema)


def _render_anios():
    aviso_mes(item, sheet)
    render_anios(df, schema, dashboard, wb, sheet, valid_filters)


def _seccion(sid, icono, titulo, desc, vistas):
    return {"id": sid, "icono": icono, "titulo": titulo, "desc": desc, "vistas": [v for v in vistas if v]}


def _render_exports():
    from ui.exports import render_exports
    aviso_mes(item, sheet)
    seleccion = resumen_seleccion(valid_filters, len(df), len(_df_en_uso), _fechas_hoja, query)
    render_exports(df, dashboard, wb["filename"], sheet, full_df=_df_en_uso,
                   schema=schema, workbook=wb, seleccion=seleccion, filtros=valid_filters)


def _render_asistente():
    render_assistant(
        df, schema, item["profile"], mode_info, dashboard,
        workbook=wb, sheet=sheet, filtros=valid_filters, depuracion=item.get("depuracion"),
        df_completo=_df_en_uso, vistas_disponibles=globals().get("_vistas"))


exportar = (V_EXPORTAR, _render_exports)
asistente = (V_ASISTENTE, _render_asistente)
guia = (V_GUIA, lambda: _guia.render_guia(globals().get("_disponibles") or ()))
geo = ("🗺️ Georreferenciación", lambda: render_georeferencing(df, schema, wb, sheet)) if geo_enabled else None
comparar_archivos = (("⚖️ Comparar archivos", lambda: render_comparison(st.session_state.comparison_result))
                     if st.session_state.comparison_result else None)


def _render_calidad():
    render_quality(item["profile"])
    render_lectura(wb)          # notas de lectura y tablas pegadas como imagen


def _render_automatico():
    # Los avisos miran todos los datos en uso, sin los filtros de quien está mirando: la vista previa también.
    _todo, _esquema = _depurar.aplicar(item["processed"], item["profile"]["schema"], item.get("depuracion"))
    _metas = metas_externas(wb, sheet)
    _automatico.render_automatico(_todo, {**_esquema, "metas_externas": _metas} if _metas else _esquema,
                                  None if schema.get("metrica_preferida") else dashboard.get("primary_metric"))


def _render_origen():
    _fecha = columna_fecha(df, schema)
    aviso_mes(item, sheet)
    render_procedencia(df, schema, dashboard, wb, sheet, valid_filters,
                       lambda m: metas_disponibles(df, schema, m, _fecha, wb, sheet, valid_filters)[:2])


datos = [
    # La carpeta que se abre sola y los avisos que llegan (core/automatico.py, core/avisos.py).
    (VISTA_AUTOMATICO, _render_automatico),
    # De qué registros sale una cifra y en qué se diferencia de la de otra persona (core/procedencia.py, core/cuadre*.py).
    (VISTA_ORIGEN, _render_origen) if columna_fecha(df, schema) else None,
    (VISTA_CUADRE, lambda: render_cuadre(df, schema, dashboard, wb, sheet, valid_filters, _df_en_uso)),
    ("✂️ Qué usar del archivo", lambda: render_depurar(item, sheet, dashboard.get("primary_metric"))),
    ("🧮 Datos", lambda: render_data_table(df)),
    (V_ORGANIZAR, lambda: render_organizar(item, sheet, wb["filename"])),
    ("✅ Calidad del dato", _render_calidad),
    ("🔎 Columnas", lambda: render_columnas(item, sheet)),
]
if multi_sheet_enabled:
    datos.append(("🗂️ Varias hojas", lambda: render_multi_sheet(wb)))
if st.session_state.tracking_data is not None and not st.session_state.tracking_data.empty:
    datos.append(("📍 Seguimiento consolidado", lambda: render_tracking(st.session_state.tracking_data)))
comparar_personas = ("⚔️ Comparar personas", lambda: render_person_compare(df, schema)) if profile_enabled else None
# La vista de la Estructura comercial solo existe mientras el archivo activo es
# un cruce de varios archivos (ver ui/estructura.py). Recibe `df` ya filtrado.
def _render_estructura():
    render_estructura(df, st.session_state.get("estructura_resultado"))


estructura = (VISTA_ESTRUCTURA, _render_estructura) if wb.get("estructura") else None
# Varios archivos unidos (core/consolidar.py): de dónde salió la base y cómo se cruzó.
archivos_unidos = (V_ARCHIVOS, lambda: render_archivos(wb)) if wb.get("consolidado") else None
seguimiento = ((VISTA_SEGUIMIENTO, lambda: render_person_profile(df, schema, dashboard))
               if _entidad else None)
sec_datos = _seccion("datos", "🗂️", "Tus datos", "Los archivos, la tabla, la limpieza y cómo se leyó",
                     [archivos_unidos] + datos + [comparar_archivos])

_anios_archivo = []
if mode_info["mode"] in {"catalog", "reference"}:
    st.markdown(f'<div class="mode-banner"><b>{t(mode_info["label"])}</b> · {t(mode_info["reason"])}</div>', unsafe_allow_html=True)
    # Casi siempre se llega aquí porque no se encontró una fecha: si el archivo
    # sí la trae (con un nombre que no lo dice), «🧹 Ordenar y corregir» la busca.
    if not schema.get("dates"):
        _aviso, _boton = st.columns([4, 1])
        _aviso.caption(t("No encontré una columna de fecha, así que muestro el contenido para consultarlo. "
                       "Si el archivo sí trae fechas con otro nombre, «🧹 Ordenar y corregir» las busca."))
        _boton.button(t("🧹 Ordenar y corregir"), key="ir_a_columnas", on_click=ir_a, args=(V_ORGANIZAR,))
    # Un catálogo o lista de referencia no tiene desempeño que atacar ni
    # personas que comparar: su vista principal es explorar el contenido.
    secciones = [
        _seccion("hoy", "📚", "¿Qué trae?", "El contenido del archivo, para consultarlo",
                 [("📚 Vista principal", lambda: render_catalog(df, schema, mode_info)), geo, estructura]),
        sec_datos,
    ]
    inicio = (V_INICIO, _render_inicio)
else:
    # «Comparar archivos» va en «¿Qué hacemos?»: repetida en dos secciones, «Siguiente →» volvía a la primera y no terminaba.
    sec_datos["vistas"] = [v for v in sec_datos["vistas"] if v is not comparar_archivos]
    atacar = (V_ATACAR, lambda: render_planes(df, schema, dashboard))
    cuadro = (V_CUADRO, lambda: render_cuadro_comparativo(df, schema))
    # Todas las dimensiones y métricas contra el mes anterior, el año pasado y el acumulado (core/profundo.py).
    a_fondo = (V_A_FONDO, lambda: render_a_fondo(df, schema, dashboard))
    # Qué cambió frente al informe anterior y las alertas propias del área (core/historial, core/mis_alertas).
    mes_a_mes = (V_MES_A_MES, lambda: render_mes_a_mes(df, schema, dashboard, wb["filename"], sheet))
    alertas = (V_ALERTAS, lambda: render_mis_alertas(df, schema, dashboard))
    canales = (V_CANALES, lambda: render_comercial(df, schema, dashboard))
    _metrica_periodos = _metrica_vistas
    periodos_vista = ((VISTA_PERIODOS, lambda: render_periodos(df, schema, dashboard))
                      if columna_fecha(df, schema) and _metrica_periodos else None)
    proyeccion = (V_PROYECCION, lambda: render_forecast(df, schema, dashboard, wb, sheet, valid_filters))
    # ¿Cómo cerraríamos si…? Palancas sobre lo que falta del mes, con chequeo de realismo (core/simulador.py).
    simulador = (VISTA_SIMULADOR, lambda: render_simulador(df, schema, dashboard, wb, sheet, valid_filters))
    metas_sugeridas = ((VISTA_METAS, lambda: render_metas_sugeridas(
        df, schema, dashboard, wb, sheet, valid_filters))
        if (_ANALISTA and columna_fecha(df, schema) and _metrica_vistas
                and _dim_metas) else None)
    clientes = ((VISTA_CLIENTES, lambda: render_clientes(df, schema, dashboard))
                if _cliente else None)
    _metrica_mensajes = _metrica_vistas
    mensajes = ((VISTA_MENSAJES, lambda: render_mensajes(df, schema, dashboard, wb, sheet, valid_filters))
                if columna_fecha(df, schema) and _metrica_mensajes else None)
    compromisos = (VISTA_COMPROMISOS, lambda: render_compromisos(
        df, schema, dashboard, wb, sheet, valid_filters))
    brechas = ((VISTA_BRECHAS, lambda: render_brechas(df, schema, dashboard))
               if _brechas else None)
    # Este año contra el anterior. Depende del archivo, no de los filtros: que la pestaña no aparezca y desaparezca.
    _col_fecha_anios = columna_fecha(_df_en_uso, schema)
    if _col_fecha_anios:
        _anios_archivo = años_disponibles(pd.to_datetime(_df_en_uso[_col_fecha_anios], errors="coerce"))
    anios = ((VISTA_ANIOS, _render_anios)
             if _metrica_vistas and len(_anios_archivo) >= 2 else None)
    # El avance del mes contra la meta y lo esperado a hoy, con su tabla y su Excel (core/como_vamos.py).
    como_vamos = (V_COMO_VAMOS, lambda: render_como_vamos(df, schema, dashboard, wb, sheet, valid_filters))
    resumen_dia = (VISTA_RESUMEN_DIA, _render_resumen_dia)

    def _render_finanzas():
        render_finanzas(dashboard.get("statistics"), schema, datos=df, dashboard=dashboard)

    secciones = [
        _seccion("hoy", "📍", "¿Cómo vamos?", "El mes contra la meta y tus alertas",
                 [resumen_dia, anios, como_vamos if _ANALISTA else None, alertas]),
        _seccion("equipo", "👥", "¿Quién va bien?", "Cada persona, cada cliente y cada nivel contra todo el grupo",
                 [cuadro, clientes, estructura, seguimiento, comparar_personas]),
        # El mapa tiene su propia puerta: metido entre las pestañas de «¿Qué hacemos?» nadie lo encontraba.
        _seccion("donde", "🗺️", "¿Dónde pasa?", "El mapa: dónde se vende, cómo va cada zona y dónde crecer", [geo]),
        _seccion("porque", "🔍", "¿Por qué pasó?", "Las causas: qué se movió, dónde y cuánto",
                 [a_fondo, periodos_vista, canales]
                 + ([("🧾 Descripción", lambda: render_dashboard(df, dashboard)),
                     ("🚨 Anomalías", lambda: render_anomalies(dashboard.get("anomalies"), schema, datos=df)),
                     ("💵 Finanzas", _render_finanzas)] if _ANALISTA
                    else [(V_RESUMEN, lambda: render_executive(df, schema, dashboard))])),
        _seccion("hacer", "🎯", "¿Qué hacemos?", "Las jugadas que más valen y cómo cerramos",
                 [atacar, brechas, proyeccion, simulador, metas_sugeridas,
                  ("🔬 Analítica", lambda: render_explorer(df, schema)) if _ANALISTA else None,
                  comparar_archivos]),
        _seccion("seguir", "📋", "¿Se está haciendo?", "Lo que le dices a cada uno, lo acordado y si dio resultado",
                 [mensajes, compromisos, mes_a_mes]),
        sec_datos,
    ]
    _vistas = {e for s in secciones for e, _ in s["vistas"]}
    _destinos = {clave: vista for clave, vista in (("tablero", VISTA_RESUMEN_DIA), ("equipo", V_CUADRO),
                                                    ("porque", V_A_FONDO), ("cierre", V_PROYECCION),
                                                    ("jugadas", V_ATACAR)) if vista in _vistas}
    _mapa = [{"id": s["id"], "icono": s["icono"], "titulo": s["titulo"], "desc": s["desc"],
              "vistas": [e for e, _ in s["vistas"]]} for s in secciones if s["vistas"]]
    inicio = (V_INICIO, lambda: _render_portada(_mapa, _destinos))

# El nivel de detalle, en el menú, debajo de las secciones.
with _rail_modo:
    st.markdown(f'<p class="sidebar-section-label">{t("Nivel de detalle")}</p>', unsafe_allow_html=True)
    st.radio(
        t("Nivel de detalle"),
        ["Ejecutivo", "Analista"],
        horizontal=True, format_func=t,
        key="view_mode_radio",
        on_change=_elegir_nivel,
        help=t("Ejecutivo prioriza conclusiones. Analista suma las herramientas de análisis fino."),
        label_visibility="collapsed",
    )
_disponibles = {inicio[0], V_ASISTENTE, V_EXPORTAR} | {e for s in secciones for e, _ in s["vistas"]}


def _preguntar_al_asistente(pregunta):
    st.session_state["agente_pendiente"] = pregunta
    ir_a(V_ASISTENTE)


# El buscador: por lo que la persona quiere, no por el nombre de la pantalla. En Ejecutivo también encuentra las del
# nivel Analista (abrir una cambia el nivel): si no, buscar «margen» diría que no existe.
_buscables = {inicio[0]: ""} | {e: s["titulo"] for s in secciones for e, _ in s["vistas"]}
if not _ANALISTA and mode_info["mode"] not in {"catalog", "reference"}:
    _de_analista = {"hoy": (V_COMO_VAMOS,), "porque": ("🧾 Descripción", "🚨 Anomalías", "💵 Finanzas"),
                    "hacer": ("🔬 Analítica",) + ((VISTA_METAS,) if columna_fecha(df, schema) and _metrica_vistas and _dim_metas else ())}
    _buscables |= {e: s["titulo"] for s in secciones for e in _de_analista.get(s["id"], ()) if e in SOLO_ANALISTA}
_buscables |= {V_ASISTENTE: "", V_EXPORTAR: "", V_GUIA: ""}
with _hueco_buscador:
    buscador(opciones_buscador(_buscables, {e: pregunta_de(e) for e in _buscables}), ir_a, _preguntar_al_asistente,
             anios=_anios_archivo)
with lectura_de_vista(df, _clave_panel):
    try:
        navegar(secciones, [asistente, exportar, guia], rail=_rail_secciones, fila=_fila_nav, inicio=inicio, clave=_clave_panel)
    finally:
        _carga.empty()
        st.session_state.pop("armando", None)
