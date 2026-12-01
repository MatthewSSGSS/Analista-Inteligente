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
from ui.styles.theme import inject_theme
from ui.layouts.hero import hero_app
from ui.layouts.tabs import barra_de_vistas, ir_a, VISTA_ATACAR, VISTA_RESUMEN, VISTA_SEGUIMIENTO, VISTA_ESTRUCTURA
from ui.layouts.tabs import VISTA_ORGANIZAR as V_ORGANIZAR, VISTA_A_FONDO as V_A_FONDO
from ui.layouts.tabs import VISTA_MES_A_MES as V_MES_A_MES, VISTA_ALERTAS as V_ALERTAS
from ui.layouts.tabs import VISTA_COMO_VAMOS as V_COMO_VAMOS, VISTA_ARCHIVOS as V_ARCHIVOS
from ui.components.section import section_header
from core.loader import load_workbook
from core.dashboard_engine import build_dashboard
from core.version import etiqueta_version
from core.marca import NOMBRE_APP
from core.dates import format_month_year


@st.cache_data(show_spinner=False, max_entries=12, ttl=1800)
def _cached_build_dashboard(df, profile):
    # build_dashboard es lo más pesado de la app (KPIs, hallazgos, anomalías,
    # estadísticas). Streamlit vuelve a ejecutar TODO el script en cada clic
    # (cambiar de pestaña, aplicar un filtro), así que sin este caché se
    # recalculaba desde cero cada vez, aunque los datos visibles no hubieran
    # cambiado. Streamlit reconoce cuándo df/profile son iguales a una
    # llamada anterior y reutiliza el resultado en vez de recalcular.
    return build_dashboard(df, profile)
from core.dataset_mode import detect_dataset_mode
import html as _html
from core.filter_engine import apply_filters, natural_filter, describir_regla, resumen_seleccion
from ui.filtros import render_filtros_por_columna
from visualization.charts import metric_candidates
from ui.dashboard import render_dashboard
from ui.explorer import render_explorer
from ui.quality import render_quality
from ui.georeferencing import render_georeferencing
from core.geo_engine import supports_georeferencing
from ui.anomalies import render_anomalies, render_finanzas
from ui.data_table import render_data_table
from ui.exports import render_exports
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
from ui.home import render_home
from ui.landing import render_landing
from ui.login import render_login
import core.auth_engine as auth_engine
from ui.mode_choice import render_mode_choice
from ui.territorial import render_territorial_page
from ui.logistica import render_logistica_page
from ui.tracking import render_tracking
from ui.estructura import render_cargador_estructura, render_estructura
from ui.multi_sheet import render_multi_sheet
from ui.columnas import render_columnas
from ui.organizar import render_organizar
from ui.a_fondo import render_a_fondo
from ui.mes_a_mes import render_mes_a_mes
from ui.mis_alertas import render_mis_alertas
from ui.como_vamos import render_como_vamos
from ui.archivos import render_archivos, unir_archivos, olvidar as olvidar_varios
from ui.memoria import aviso_alertas
from core.tracking_engine import ingest_file, sources_to_long, merge_long, read_consolidated
import core.db_engine as db_engine

if "view_mode" not in st.session_state:
    st.session_state.view_mode = "Ejecutivo"
if "app_started" not in st.session_state:
    st.session_state.app_started = False
if "theme_mode" not in st.session_state:
    st.session_state.theme_mode = "light"  # el jefe pidió blanco por defecto; oscuro es opcional, elegido por cada quien

st.set_page_config(
    page_title=NOMBRE_APP, page_icon="📊", layout="wide",
    initial_sidebar_state="collapsed" if not st.session_state.app_started else "auto",
)

_DARK = st.session_state.theme_mode == "dark"

inject_theme(_DARK)

if "authenticated" not in st.session_state: st.session_state.authenticated=False
if "auth_user" not in st.session_state: st.session_state.auth_user=None

# El login solo se activa si hay base de datos configurada (ahí es donde se
# guardan los usuarios de forma persistente). Sin eso, no hay dónde guardar
# cuentas entre sesiones, así que la app sigue funcionando sin login, igual
# que antes.
if auth_engine.is_available() and not st.session_state.authenticated:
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
if db_engine.is_configured() and st.session_state.tracking_data is None:
    try:
        loaded = db_engine.load_from_db()
        if not loaded.empty:
            st.session_state.tracking_data = loaded
    except Exception as e:
        st.session_state.tracking_error = f"No se pudo conectar a la base de datos compartida: {e}"
if "focus_dimension" not in st.session_state: st.session_state.focus_dimension=None
if "focus_metric" not in st.session_state: st.session_state.focus_metric=None
if "focus_view" not in st.session_state: st.session_state.focus_view=None

if not st.session_state.app_started:
    started = render_landing()
    if started:
        st.session_state.app_started = True
        st.rerun()
    st.stop()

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

hero_app(NOMBRE_APP, "De Excel crudo a decisiones: qué pasó, dónde pasó, qué lo explica y qué conviene revisar.",
         ["Qué pasó", "Dónde pasó", "Por qué", "Qué hacer"], compacto=bool(st.session_state.get("workbook")))

with st.sidebar:
    # ── Estructura del menú ───────────────────────────────────────────────
    # Tres bloques y nada más: DATOS (qué estoy viendo), FILTROS (qué recorte
    # miro) y un pie con todo lo que casi nunca se toca.
    #
    # Antes había veintiún elementos permanentes, todos con el mismo peso
    # visual: el selector de tema, la tarjeta de sesión, el modo detectado al
    # 93% y la versión del código ocupaban tanto espacio —y tanto contraste—
    # como la hoja activa o el periodo, que son los que se usan a diario.
    # Todo lo secundario baja al pie, plegado.
    st.markdown(f'<div class="sidebar-logo"><div class="sidebar-logo-mark">📊</div><div class="sidebar-logo-text">{NOMBRE_APP}<small>Panel analítico universal</small></div></div>', unsafe_allow_html=True)

    st.markdown('<p class="sidebar-group-header">Datos</p>', unsafe_allow_html=True)
    # Los otros modos, uno al lado del otro y con el nombre corto (un botón
    # largo se partía en dos renglones).
    _modo_a, _modo_b = st.columns(2)
    if _modo_a.button("🗺️ Territorial", use_container_width=True, key="switch_to_territorial",
                      help="Análisis Territorial: el mismo archivo leído por zonas."):
        st.session_state.analysis_mode = "territorial"
        st.rerun()
    if _modo_b.button("🚚 Logística", use_container_width=True, key="switch_to_logistica",
                      help="Seguimiento de Logística: una sección propia, con su propio archivo."):
        st.session_state.analysis_mode = "logistica"
        st.rerun()
    # Una vez hay un archivo cargado, subir uno nuevo pasa a ser la acción
    # menos frecuente de esta sección (se hace una vez, luego se trabaja
    # sobre "Hoja activa" el resto de la sesión) — así que el cargador
    # completo (caja de arrastrar y soltar) se colapsa detrás de un resumen
    # de una línea con el nombre del archivo, en vez de ocupar ese espacio
    # siempre. Sigue expandido por defecto mientras no haya ningún archivo.
    _wb_before = st.session_state.workbook
    # El nombre se recorta en la CABECERA del desplegable: los archivos
    # reales se llaman "INFORMACION PARA DASH BOARD NUEVO EJECUTIVO DE CALLE
    # SEPTIEMBRE 2026.xlsx" y ahí se partía en tres renglones, empujando
    # todo el menú hacia abajo. El nombre completo sigue disponible: en la
    # tarjeta de abajo (recortado con puntos suspensivos) y en el tooltip.
    _nombre_corto = ""
    if _wb_before:
        _n = str(_wb_before["filename"])
        _nombre_corto = _n if len(_n) <= 26 else _n[:24].rstrip() + "…"
    with st.expander(
        f'📄 {_nombre_corto}' if _wb_before else "📤 Cargar Excel / CSV",
        expanded=(_wb_before is None),
    ):
        # Uno o varios: con varios (las ventas de cada mes, la estructura, las
        # metas…) se reconocen, se ordenan, se limpian y se unen en una base
        # (core/consolidar.py); la vista «🧩 Archivos unidos» muestra cómo.
        uploads=st.file_uploader("Cargar Excel / CSV",type=["xlsx","xls","xlsb","xlsm","csv"], key="single_upload",
                                 accept_multiple_files=True, label_visibility="collapsed",
                                 help="Puedes subir varios a la vez: se reconocen (resultados, metas, estructura, "
                                      "catálogos), se ordenan, se limpian y se unen en una sola base.")
        _varios = len(uploads or []) > 1
        if uploads and st.button(f"Unir y analizar {len(uploads)} archivos" if _varios else "Analizar archivo",
                                 type="primary",use_container_width=True):
            with st.spinner("Leyendo cada archivo, reconociendo qué es y uniéndolos..." if _varios
                            else "Analizando estructura, fechas, calidad y relaciones..."):
                try:
                    if _varios:
                        st.session_state.workbook=unir_archivos(uploads)
                        # Unir varios archivos es trabajo de analista: se abre ese nivel de detalle
                        # (el radio se dibuja más abajo, así que todavía se puede fijar su valor).
                        st.session_state["view_mode_radio"]="Analista"
                        ir_a(V_ARCHIVOS)
                    else:
                        st.session_state.workbook=load_workbook(uploads[0])
                        olvidar_varios()
                    st.session_state.filters={}
                except Exception as e:
                    st.error(f"No pudimos procesar este archivo: {e}")
                    # Detalle técnico plegado. Streamlit Cloud censura el
                    # mensaje real de los errores no capturados, así que
                    # cuando algo falla aquí no queda rastro de DÓNDE ocurrió
                    # y hay que adivinar. Con esto, el usuario copia el bloque
                    # y se ve el punto exacto del código en un solo paso, en
                    # vez de ir descartando hipótesis de a un intento por vez.
                    import traceback as _tb
                    _frames = [f for f in _tb.extract_tb(e.__traceback__)
                               if "site-packages" not in str(f.filename)]
                    _detalle = "\n".join(
                        f"{str(f.filename).split(chr(92))[-1].split('/')[-1]}:{f.lineno} en {f.name}()"
                        for f in _frames[-6:]
                    )
                    with st.expander("Ver detalle técnico (cópialo si necesitas reportarlo)"):
                        st.code(f"{type(e).__name__}: {e}\n\nRecorrido:\n{_detalle}", language="text")
        if _wb_before:
            st.caption("¿Otro archivo? Súbelo aquí para reemplazar el actual.")

    wb=st.session_state.workbook
    if wb:
        st.markdown('<p class="sidebar-section-label">Hoja activa</p>', unsafe_allow_html=True)
        # Las hojas ocultas en Excel quedan fuera del selector salvo que se
        # pidan: son las de trabajo de quien armó el archivo (bases sin
        # depurar, copias, tablas de apoyo) y hacían que el panel abriera en
        # una de ellas. Se cargan igual, así que el interruptor es inmediato.
        _ocultas = wb.get("ocultas") or set()
        _visibles = [h for h in wb["sheets"] if h not in _ocultas] or list(wb["sheets"])
        _ver_ocultas = False
        if _ocultas and len(_visibles) < len(wb["sheets"]):
            _ver_ocultas = st.checkbox(f"Ver también las hojas ocultas ({len(_ocultas)})",
                                       key="ver_hojas_ocultas")
        _opciones = list(wb["sheets"]) if _ver_ocultas else _visibles
        sheet=st.selectbox("Hoja", _opciones, label_visibility="collapsed",
                           format_func=lambda h: f"{h} (oculta)" if h in _ocultas else h)
        item=wb["sheets"][sheet]
        st.session_state.active_sheet = sheet
        df=item["processed"]
        schema=item["profile"]["schema"]
        mode_info=detect_dataset_mode(df, schema)

        # Qué archivo y qué tamaño, en UNA línea. Antes eran dos `st.caption`
        # sueltos al final del menú ("archivo.xlsx · 0.52 MB" y "25 registros
        # · 5 columnas"), lejos del selector de hoja al que pertenecen.
        st.markdown(
            f'<div class="sidebar-file" title="{_html.escape(str(wb["filename"]))}">'
            f'<span class="sidebar-file-name">{_html.escape(str(wb["filename"]))}</span>'
            f'<span class="sidebar-file-meta">{len(df):,} registros · {len(df.columns)} columnas · {wb["size_mb"]:.1f} MB</span></div>',
            unsafe_allow_html=True,
        )
        # Nombres mal escritos, fechas que no se leían, filas repetidas: a la
        # mano, junto al archivo, porque es lo primero que se hace con uno nuevo.
        st.button("🧹 Ordenar y corregir el archivo", key="ir_a_organizar", use_container_width=True,
                  on_click=ir_a, args=(V_ORGANIZAR,),
                  help="Corrige nombres de columnas, fechas que no se leen, palabras mal escritas y filas "
                       "repetidas, y descarga el Excel ordenado.")

        st.markdown('<p class="sidebar-section-label">Nivel de detalle</p>', unsafe_allow_html=True)
        st.session_state.view_mode = st.radio(
            "Nivel de detalle",
            ["Ejecutivo", "Analista"],
            horizontal=True,
            key="view_mode_radio",
            help="Ejecutivo prioriza conclusiones y visualizaciones. Analista muestra todas las herramientas y controles.",
            label_visibility="collapsed",
        )

        st.markdown('<p class="sidebar-group-header">Filtros</p>', unsafe_allow_html=True)

        # ── Búsqueda principal de persona ────────────────────────────────
        # Si el archivo tiene Nombre + Apellidos, el usuario trabaja con una
        # sola identidad completa. No debe tener que combinar tres filtros.
        full_name = schema.get("full_name", {})
        full_name_col = full_name.get("column") if isinstance(full_name, dict) else None
        hidden_name_parts = set(full_name.get("parts", [])) if isinstance(full_name, dict) else set()

        if full_name_col and full_name_col in df.columns:
            names = (df[full_name_col].dropna().astype(str).str.strip())
            names = sorted([x for x in names.unique().tolist() if x], key=str.casefold)
            name_key = f"person_filter_{sheet}"
            # El selector es searchable: el usuario puede escribir unas letras
            # para encontrar el nombre, pero siempre selecciona un nombre real
            # existente en el Excel.
            current_name = st.session_state.get(name_key)
            if current_name not in names:
                current_name = None
            selected_name = st.selectbox(
                "Buscar persona",
                names,
                index=(names.index(current_name) if current_name in names else None),
                key=name_key,
                placeholder="Busca y selecciona un nombre completo…",
                help="Empieza a escribir para encontrar un nombre. Al seleccionarlo, todos los datos relacionados se filtran automáticamente.",
            )
            if selected_name:
                st.session_state.filters[full_name_col] = {"op":"in", "value":[selected_name]}
                st.success(f"Mostrando todo lo relacionado con **{selected_name}**")
            elif full_name_col in st.session_state.filters:
                st.session_state.filters.pop(full_name_col, None)

        # ── Periodo ───────────────────────────────────────────────────────
        # Antes vivía dentro de un expander que siempre arrancaba abierto
        # (expanded=True): un solo widget no necesita esa envoltura, solo
        # ocupaba espacio extra (icono, borde, padding) sin ofrecer un
        # colapso real. Un rótulo compacto cumple la misma función.
        if schema["dates"]:
            st.markdown('<p class="sidebar-section-label">📅 Periodo</p>', unsafe_allow_html=True)
            dc=schema["dates"][0]
            vals=df[dc].dropna()
            if len(vals):
                lo,hi=vals.min().date(),vals.max().date()
                dr=st.date_input("Periodo",value=(lo,hi),min_value=lo,max_value=hi, key=f"period_filter_{sheet}", label_visibility="collapsed")
                if isinstance(dr,tuple) and len(dr)==2:
                    # st.date_input devuelve fechas sin hora: pd.Timestamp(dr[1])
                    # cae a medianoche del día final. Si la columna tiene además
                    # una hora (p.ej. "2026-01-31 14:23:00"), comparar con <= esa
                    # medianoche excluía todo lo registrado después de las 00:00
                    # del último día — el día final quedaba prácticamente fuera
                    # del rango. Se extiende el límite superior al final de ese
                    # día (23:59:59.999999) para que el rango sea inclusivo de
                    # verdad, sin importar si la columna trae hora o no.
                    end_of_day = pd.Timestamp(dr[1]) + pd.Timedelta(days=1) - pd.Timedelta(microseconds=1)
                    st.session_state.filters["__date__"]={"column":dc,"start":pd.Timestamp(dr[0]),"end":end_of_day}

        # ── Filtros por columna ──────────────────────────────────────────
        # Antes solo se podían filtrar las columnas clasificadas como
        # categoría. Ahora cualquier columna del archivo tiene su filtro,
        # según su tipo; ver ui/filtros.py.
        # La fecha también participa en la cascada.
        filter_source=df
        date_rule=st.session_state.filters.get("__date__")
        if isinstance(date_rule,dict) and date_rule.get("column") in df.columns:
            try:
                dcol=date_rule["column"]
                filter_source=df[(df[dcol]>=date_rule["start"]) & (df[dcol]<=date_rule["end"])].copy()
            except Exception:
                filter_source=df
        render_filtros_por_columna(df, schema, sheet, full_name_col, filter_source)

        # ── Métrica a analizar ────────────────────────────────────────────
        # Antes el panel analizaba siempre la métrica que el motor elegía solo:
        # filtrar por "Altas Eje" dejaba el análisis en "ALTAS". Ahora se elige
        # aquí, y agregar una columna numérica en "Más columnas" la elige sola
        # (ver ui/filtros.metrica_recien_elegida).
        _metricas_hoja=metric_candidates(df, schema)
        if len(_metricas_hoja)>1:
            _clave_metrica=f"metrica_{sheet}"
            if st.session_state.get(_clave_metrica) not in _metricas_hoja:
                st.session_state.pop(_clave_metrica, None)
            st.markdown('<p class="sidebar-section-label">📊 Métrica a analizar</p>', unsafe_allow_html=True)
            st.selectbox("Métrica a analizar", _metricas_hoja, key=_clave_metrica, label_visibility="collapsed",
                         help="Todas las pestañas —resumen, comparaciones, planes y predicciones— se calculan sobre esta métrica.")

        active_count=sum(1 for c in st.session_state.filters if not str(c).startswith("__")) + (1 if "__date__" in st.session_state.filters else 0)
        if active_count:
            if st.button("✕ Limpiar filtros", use_container_width=True, key=f"clear_filters_{sheet}"):
                # Limpia reglas y valores de widgets de la hoja actual.
                st.session_state.filters={}
                for k in list(st.session_state.keys()):
                    if str(k).startswith("filter_") or str(k).startswith("person_filter_") or str(k).startswith("period_filter_"):
                        st.session_state.pop(k, None)
                st.rerun()
            # Qué recorte está activo, en palabras: con filtros en cualquier
            # columna, un contador solo no alcanza para saber qué se dejó
            # fuera. El contador suelto ("1 filtro(s) activo(s)") sí sobraba:
            # las líneas de abajo ya se ven y se cuentan solas.
            for _linea in [describir_regla(c, r) for c, r in st.session_state.filters.items()
                           if not str(c).startswith("__")][:8]:
                if _linea:
                    st.caption("· " + _linea)

    # ── Pie: lo que casi nunca se toca ────────────────────────────────────
    # Tema, sesión, versión, asistente y herramientas. Todo esto estaba
    # repartido por el menú y con el mismo peso visual que los controles de
    # trabajo; aquí abajo sigue estando a un clic, sin competir por la
    # atención con la hoja activa o el periodo.
    # Streamlit renderiza cada elemento en su propio contenedor, así que un
    # <div> abierto aquí NO envolvería los expanders de abajo: sería un
    # contenedor falso. Se usa entonces como lo que de verdad puede ser —una
    # línea separadora con su espacio— y la jerarquía la da el orden.
    st.markdown('<div class="sidebar-foot"></div>', unsafe_allow_html=True)
    if wb:
        with st.expander("🤖 Asistente IA", expanded=False):
            st.caption("Opcional: conecta una API key para habilitar conversación y análisis asistido.")
            st.session_state.assistant_api_key = st.text_input("OpenAI API key", value=st.session_state.get("assistant_api_key", ""), type="password", key="sidebar_assistant_key")
            st.session_state.assistant_model = st.text_input("Modelo", value=st.session_state.get("assistant_model", "gpt-5.5"), key="sidebar_assistant_model")

    with st.expander("⚙️ Ajustes", expanded=False):
        theme_choice = st.radio(
            "Tema", ["☀️ Claro", "🌙 Oscuro"], horizontal=True,
            index=0 if st.session_state.theme_mode == "light" else 1, key="theme_mode_radio",
        )
        new_theme = "light" if theme_choice == "☀️ Claro" else "dark"
        if new_theme != st.session_state.theme_mode:
            st.session_state.theme_mode = new_theme
            st.rerun()
        if st.session_state.get("auth_user"):
            u = st.session_state.auth_user
            name = u.get("display_name") or u.get("username") or "Invitado"
            st.markdown(
                f'<div class="sidebar-account"><div class="sidebar-account-avatar">👤</div>'
                f'<div class="sidebar-account-info"><span class="sidebar-account-label">Sesión activa</span>'
                f'<span class="sidebar-account-name">{name}</span></div></div>',
                unsafe_allow_html=True,
            )
            if st.button("🚪 Salir", key="logout_btn", use_container_width=True):
                auth_engine.logout()
                st.rerun()
        # El tipo de datos detectado explica por qué aparecen unas pestañas y
        # no otras. Es una explicación, no un control: vivía como un recuadro
        # rojo a media altura del menú, compitiendo con los filtros.
        if wb:
            st.caption(f"Tipo de datos detectado: **{mode_info['label']}** ({mode_info['confidence']*100:.0f}% de confianza)")
        # Versión desplegada: cuando un cambio "no aparece", responde en un
        # vistazo si la app corre el código nuevo o uno anterior.
        st.caption(f"Código en ejecución: {etiqueta_version()}")

    with st.expander("🧰 Herramientas avanzadas", expanded=False):
        st.markdown('<p class="sidebar-section-label" style="margin-top:0;">⚖️ Comparar periodos o archivos</p>', unsafe_allow_html=True)
        compare_uploads=st.file_uploader(
            "Selecciona 2 o más archivos",
            type=["xlsx","xls","xlsb","xlsm","csv"],
            accept_multiple_files=True,
            key="compare_uploads",
            help="Ej.: Enero 2024, Enero 2025. También puedes cargar varios periodos."
        )
        if compare_uploads and st.button("Comparar archivos", use_container_width=True):
            if len(compare_uploads) < 2:
                st.warning("Selecciona al menos dos archivos para comparar.")
            else:
                with st.spinner("Buscando variables equivalentes y calculando cambios..."):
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
            st.success(f"Comparativa lista · {len(cr['files'])} archivos")
        if st.session_state.comparison_error:
            st.error(f"No pudimos crear la comparativa: {st.session_state.comparison_error}")

        st.divider()
        st.markdown('<p class="sidebar-section-label">📍 Seguimiento consolidado</p>', unsafe_allow_html=True)
        if db_engine.is_configured():
            st.caption("🟢 Conectado a la base de datos compartida — todo el equipo ve la misma información con este link.")
        else:
            st.caption("🟡 Sin base de datos conectada todavía — modo manual: exporta el consolidado y vuelve a subirlo la próxima vez.")
        tracking_new_files = st.file_uploader(
            "Excel nuevos a procesar",
            type=["xlsx", "xls", "xlsb", "xlsm", "csv"],
            accept_multiple_files=True,
            key="tracking_new_uploads",
        )
        tracking_consolidated_file = None
        if not db_engine.is_configured():
            tracking_consolidated_file = st.file_uploader(
                "Historial consolidado (opcional, el que descargaste la vez anterior)",
                type=["xlsx"],
                accept_multiple_files=False,
                key="tracking_consolidated_upload",
                help="Si no lo subes, se parte de cero solo con los archivos nuevos.",
            )
        if tracking_new_files and st.button("Procesar seguimiento", use_container_width=True, key="tracking_process_btn"):
            with st.spinner("Cruzando funcionarios entre archivos..."):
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
                            st.warning(f"'{f.name}' no tiene una columna de ID o nombre reconocible; se omitió del cruce.")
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
            st.success(f"Seguimiento listo · {td['person_key'].nunique()} funcionarios · {td['source_file'].nunique()} archivos")
        if st.session_state.tracking_error:
            st.error(f"No pudimos procesar el seguimiento: {st.session_state.tracking_error}")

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
    st.info("Carga un archivo para comenzar, o selecciona varios archivos en la sección Comparar periodos o archivos, o usa Seguimiento consolidado en la barra lateral.")
    st.stop()

# Se vuelven a tomar aquí y no de la barra lateral: allá nacen dentro de
# `if wb:`, y aunque el `st.stop()` de arriba garantiza que existen, el editor
# no lo sabe y marcaba `sheet`/`item` como posiblemente sin definir. Son los
# mismos valores: la barra lateral acaba de guardar la hoja en active_sheet.
wb=st.session_state.workbook
sheet=st.session_state.active_sheet
item=wb["sheets"][sheet]
df=item["processed"].copy()
schema=item["profile"]["schema"]
# La métrica elegida en el menú viaja dentro del esquema: así todas las vistas
# la toman como principal sin cambiar la firma de cada una.
_metrica_elegida=st.session_state.get(f"metrica_{sheet}")
if _metrica_elegida and _metrica_elegida in df.columns:
    schema={**schema,"metrica_preferida":_metrica_elegida}
perfil_vista={**item["profile"],"schema":schema}

# Apply filters globally and defensively.
# A filter must never be able to crash the dashboard if its column
# no longer exists (for example after changing sheets).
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
        # Remove stale filters from previous sheets/files.
        st.session_state.filters.pop(c, None)

if "__date__" in valid_filters:
    f=valid_filters["__date__"]
    date_col=f["column"]
    df=df[(df[date_col]>=f["start"]) & (df[date_col]<=f["end"])]

# Todas las reglas por columna pasan por el mismo motor que usan las demás
# vistas. Antes aquí se desempaquetaba `df,_meta=apply_filters(...)`, pero la
# función devuelve una sola tabla: cualquier filtro que no fuera una lista de
# valores habría tumbado la app en cuanto existiera uno.
reglas_por_columna={c:r for c,r in valid_filters.items() if not str(c).startswith("__")}
if reglas_por_columna:
    df=apply_filters(df,reglas_por_columna)

# ── Tarjeta «Analizando»: qué se está viendo y el buscador, en una sola pieza ──
# Antes eran tres cosas sueltas —una etiqueta, un campo y una franja gris con
# todo el contexto en una línea de texto—. Ahora es una tarjeta: arriba qué
# tabla y métrica se analiza (con registros, periodo y hoja en fichas), a la
# derecha si es el archivo completo o una vista filtrada (con su porcentaje),
# y abajo el buscador. La cabecera se dibuja al final, cuando ya se sabe
# cuántos registros deja la búsqueda, pero queda arriba gracias al hueco.
with st.container(key="app_contexto"):
    _cabecera = st.empty()
    query=st.text_input(
        "Pregúntale al Excel",
        placeholder="🔎  Pregúntale al Excel: mayores a 100000, Bogotá, producto X...",
        key="natural_query_search",
        label_visibility="collapsed",
    )
if query:
    df,_=natural_filter(df,query,schema)

# Qué se está viendo, en palabras y contra el total. Antes esta franja solo
# decía "N registros visibles": al filtrar no quedaba claro qué había cambiado
# ni contra qué, y parecía que el filtro no hacía nada.
_fechas_hoja=None
if "__date__" in valid_filters:
    _serie_fecha=pd.to_datetime(item["processed"][valid_filters["__date__"]["column"]],errors="coerce").dropna()
    if len(_serie_fecha):
        _fechas_hoja=(_serie_fecha.min(),_serie_fecha.max())
seleccion=resumen_seleccion(valid_filters,len(df),len(item["processed"]),_fechas_hoja,query)

_titulo_hoja=item["profile"].get("titulo")
_fichas=[]
if schema.get("metrica_preferida"):
    _fichas.append(("📊", "Métrica", str(schema["metrica_preferida"])))
_fichas.append(("🧾", "Registros", f'{seleccion["visibles"]:,}'))
_periodo_hoja=None
for _col_fecha in schema.get("dates", []):
    if _col_fecha in df.columns:
        _f=pd.to_datetime(df[_col_fecha],errors="coerce").dropna()
        if len(_f):
            _periodo_hoja=f"{format_month_year(_f.min())} – {format_month_year(_f.max())}"
            break
if _periodo_hoja:
    _fichas.append(("📅", "Periodo", _periodo_hoja))
_fichas.append(("📄", "Hoja", str(sheet)))
_fichas_html="".join(f'<span class="ctx-ficha">{i}<small>{_html.escape(k)}</small><b>{_html.escape(v)}</b></span>'
                     for i, k, v in _fichas)
if seleccion["filtrado"]:
    _frases=" · ".join(_html.escape(str(f)) for f in seleccion["frases"][:4])
    if len(seleccion["frases"])>4:
        _frases+=f' · y {len(seleccion["frases"])-4} más'
    _estado=(f'<div class="ctx-estado filtrado"><b>🎯 Vista filtrada</b>'
             f'<div class="ctx-barra"><i style="width:{max(seleccion["porcentaje"], 1):.0f}%"></i></div>'
             f'<small>{seleccion["visibles"]:,} de {seleccion["total"]:,} registros · {seleccion["porcentaje"]:.0f}%</small></div>')
    _nota=(f'<div class="ctx-nota filtrado"><b>Filtros:</b> {_frases or "búsqueda activa"} · '
           'Todas las vistas se recalculan sobre esta selección.</div>')
else:
    _estado=(f'<div class="ctx-estado"><b>✅ Archivo completo</b>'
             f'<div class="ctx-barra"><i style="width:100%"></i></div>'
             f'<small>{seleccion["total"]:,} registros · 100%</small></div>')
    # Sin filtros no hace falta explicarlo en cada vista: la tarjeta de estado
    # ya dice «Archivo completo» y el buscador está justo debajo.
    _nota=""
_cabecera.markdown(
    f'<div class="ctx-top"><div class="ctx-main"><div class="ctx-kicker">Analizando</div>'
    f'<div class="ctx-titulo">{_html.escape(str(_titulo_hoja or sheet))}</div>'
    f'<div class="ctx-fichas">{_fichas_html}</div></div>{_estado}</div>{_nota}',
    unsafe_allow_html=True,
)

mode_info=detect_dataset_mode(df, schema)
dashboard=_cached_build_dashboard(df,perfil_vista)
geo_enabled, geo_meta = supports_georeferencing(df, schema)

# "Tipo detectado" ya no se repite aquí encima de cada pestaña: esta misma
# información (label + confianza + por qué + herramientas activadas), con
# el mismo `mode_info["classification"]`, ya la muestra 🏠 Inicio — que es
# donde alguien nuevo la ve primero, una sola vez, no arriba de Datos,
# Exportar, etc. donde no aporta nada. El resumen corto sigue siempre
# visible en la barra lateral ("MODO DETECTADO").

if st.session_state.get("focus_view"):
    st.info(f"Análisis enfocado: {st.session_state.focus_view}. Revisa los gráficos y filtros visibles para profundizar.")

# Capacidades individuales: solo aparecen si el Excel realmente contiene una identidad.
full_name_info = schema.get("full_name", {}) if isinstance(schema.get("full_name"), dict) else {}
profile_enabled = bool(full_name_info.get("column") and full_name_info.get("column") in df.columns)

# "Varias hojas" (buscar/combinar/comparar hojas del mismo Excel) solo
# aparece con 2+ hojas que de verdad tengan datos — con una sola hoja no
# hay nada que buscar en varias, combinar ni comparar.
usable_sheet_count = sum(
    1 for _s in wb["sheets"].values()
    if isinstance(_s, dict) and isinstance(_s.get("processed"), pd.DataFrame) and not _s["processed"].empty
)
multi_sheet_enabled = usable_sheet_count >= 2

# ── Navegación ─────────────────────────────────────────────────────────────
# En la barra van las vistas importantes, en el orden en que se usan: cómo va,
# por qué y qué atacar, quién va bien y quién no, canales, hacia dónde va,
# dónde (mapa), un caso concreto, preguntar y exportar. Las que dependen del
# archivo (mapa, seguimiento, comparar archivos) solo aparecen si aplican. En
# «➕ Más» quedan las herramientas de soporte. Solo se ejecuta la vista
# abierta (ver ui/layouts/tabs.py): antes se ejecutaban todas en cada clic.
V_INICIO, V_RESUMEN, V_ATACAR = "🏠 Inicio", VISTA_RESUMEN, VISTA_ATACAR
V_CUADRO, V_CANALES, V_PROYECCION, V_EXPORTAR = "📊 Cómo va cada uno", "📈 Canales", "🔮 Proyección", "⬇️ Exportar"

def _render_inicio():
    # Si alguna alerta propia («🔔 Mis alertas») se disparó, Inicio lo dice primero.
    if mode_info["mode"] not in {"catalog", "reference"}:
        aviso_alertas(df, schema, dashboard.get("primary_metric"), V_ALERTAS)
    render_home(wb, sheet, mode_info, dashboard, seleccion=seleccion, df=df, schema=schema)


inicio = (V_INICIO, _render_inicio)
exportar = (V_EXPORTAR, lambda: render_exports(df,dashboard,wb["filename"],sheet,full_df=item["processed"],schema=schema,workbook=wb))
asistente = ("🤖 Asistente IA", lambda: render_assistant(df, schema, item["profile"], mode_info, dashboard))
geo = [("🗺️ Georreferenciación", lambda: render_georeferencing(df, schema, wb, sheet))] if geo_enabled else []
comparar_archivos = ([("⚖️ Comparar archivos", lambda: render_comparison(st.session_state.comparison_result))]
                     if st.session_state.comparison_result else [])
soporte = [
    ("🧮 Datos", lambda: render_data_table(df)),
    (V_ORGANIZAR, lambda: render_organizar(item, sheet, wb["filename"])),
    ("✅ Calidad del dato", lambda: render_quality(item["profile"])),
    ("🔎 Columnas", lambda: render_columnas(item, sheet)),
]
if multi_sheet_enabled:
    soporte.append(("🗂️ Varias hojas", lambda: render_multi_sheet(wb)))
if profile_enabled:
    soporte.append(("⚔️ Comparar personas", lambda: render_person_compare(df, schema)))
if st.session_state.tracking_data is not None and not st.session_state.tracking_data.empty:
    soporte.append(("📍 Seguimiento consolidado", lambda: render_tracking(st.session_state.tracking_data)))
# La vista de la Estructura comercial solo existe mientras el archivo activo es
# un cruce de varios archivos (ver ui/estructura.py). Recibe `df` ya filtrado.
estructura = ([(VISTA_ESTRUCTURA, lambda: render_estructura(df, st.session_state.get("estructura_resultado")))]
              if wb.get("estructura") else [])
# Varios archivos unidos (core/consolidar.py): de dónde salió la base y cómo se cruzó.
archivos_unidos = [(V_ARCHIVOS, lambda: render_archivos(wb))] if wb.get("consolidado") else []
seguimiento = ([(VISTA_SEGUIMIENTO, lambda: render_person_profile(df, schema, dashboard))]
               if mode_info["mode"] not in {"catalog", "reference"} and has_entity(df, schema) else [])

if mode_info["mode"] in {"catalog", "reference"}:
    st.markdown(f'<div class="mode-banner"><b>{mode_info["label"]}</b> · {mode_info["reason"]}</div>', unsafe_allow_html=True)
    # Casi siempre se llega aquí porque no se encontró una fecha: si el archivo
    # sí la trae (con un nombre que no lo dice), se corrige en «🔎 Columnas».
    if not schema.get("dates"):
        _aviso, _boton = st.columns([4, 1])
        _aviso.caption("No encontré una columna de fecha, así que muestro el contenido para consultarlo. "
                       "Si el archivo sí trae fechas con otro nombre, «🧹 Ordenar y corregir» las busca.")
        _boton.button("🧹 Ordenar y corregir", key="ir_a_columnas", on_click=ir_a, args=(V_ORGANIZAR,))
    # Un catálogo o lista de referencia no tiene desempeño que atacar ni
    # personas que comparar: su vista principal es explorar el contenido.
    principales = ([inicio] + archivos_unidos + estructura + [("📚 Vista principal", lambda: render_catalog(df, schema, mode_info))] + geo
                   + comparar_archivos + [asistente, soporte[0], exportar])
    secundarias = [v for v in soporte[1:] if v[0] != "⚔️ Comparar personas"]
    barra_de_vistas(principales, secundarias)
else:
    atacar = (V_ATACAR, lambda: render_planes(df, schema, dashboard))
    cuadro = (V_CUADRO, lambda: render_cuadro_comparativo(df, schema))
    # Todas las dimensiones y métricas contra el mes anterior, el año pasado y el acumulado (core/profundo.py).
    a_fondo = (V_A_FONDO, lambda: render_a_fondo(df, schema, dashboard))
    # Qué cambió frente al informe anterior y las alertas propias del área (core/historial, core/mis_alertas).
    mes_a_mes = (V_MES_A_MES, lambda: render_mes_a_mes(df, schema, dashboard, wb["filename"], sheet))
    alertas = (V_ALERTAS, lambda: render_mis_alertas(df, schema, dashboard))
    canales = (V_CANALES, lambda: render_comercial(df, schema, dashboard))
    proyeccion = (V_PROYECCION, lambda: render_forecast(df, schema, dashboard))
    # El informe del día: el mes en curso contra la meta y lo esperado a hoy (core/como_vamos.py).
    como_vamos = (V_COMO_VAMOS, lambda: render_como_vamos(df, schema, dashboard, wb, sheet, valid_filters))
    if st.session_state.get("view_mode", "Ejecutivo") == "Ejecutivo":
        principales = ([inicio] + estructura + [(V_RESUMEN, lambda: render_executive(df, schema, dashboard)), atacar, cuadro,
                        a_fondo, mes_a_mes, alertas, canales, proyeccion] + geo + seguimiento + comparar_archivos
                       + [asistente, exportar])
        # Lo ejecutivo queda igual; si la base viene de varios archivos, cómo se armó está en «➕ Más».
        secundarias = archivos_unidos + soporte
    else:
        def _render_finanzas():
            render_finanzas(dashboard.get("statistics"), schema)

        # Modo analista: además, las herramientas de análisis fino.
        principales = ([inicio, como_vamos] + archivos_unidos + estructura + [("🧾 Descripción", lambda: render_dashboard(df,dashboard)), atacar, cuadro,
                        a_fondo, mes_a_mes, alertas, ("🔬 Analítica", lambda: render_explorer(df,schema)), canales,
                        proyeccion] + geo + seguimiento
                       + comparar_archivos + [asistente, exportar])
        secundarias = [("🚨 Anomalías", lambda: render_anomalies(dashboard.get("anomalies"), schema, datos=df)), ("💵 Finanzas", _render_finanzas)] + soporte
    barra_de_vistas(principales, secundarias)
