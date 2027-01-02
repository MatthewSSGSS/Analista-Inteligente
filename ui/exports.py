from core.diagnostics import miles
from core.idioma import t
import hashlib
import html as _html
import json
import re
from functools import cache
import pandas as pd
import streamlit as st
from core.contexto import metas_externas
from core.dashboard_engine import build_dashboard
from core.depurar import libro_en_uso
from ui.components.descarga import preparar_y_descargar as _preparar_y_descargar
from ui.report_html import build_html_report, build_workbook_html_report
from ui.interactive_report import build_interactive_html_report


def _firma_tabla(df):
    """Identifica columnas, tipos y filas por su contenido, incluso después de un rerun."""
    columnas = json.dumps([(c, str(t)) for c, t in df.dtypes.items()], default=str)
    filas = pd.util.hash_pandas_object(df).to_numpy()
    firma = hashlib.sha256(columnas.encode("utf-8"))
    firma.update(filas.tobytes())
    return firma.hexdigest()


def _firma_exportacion(df, schema, *contexto):
    esquema = {**schema}
    metas = esquema.pop("metas_externas", {})
    firmas_metas = {m: _firma_tabla(tabla) for m, tabla in metas.items()}
    detalle = json.dumps((esquema, firmas_metas, contexto), default=str)
    return (_firma_tabla(df), hashlib.sha256(detalle.encode("utf-8")).hexdigest())


# Solo agrega clases sobre los tokens del tema (ui/styles/theme.py); no
# redefine colores. Las tarjetas son contenedores con `key`, que Streamlit
# expone como la clase `.st-key-<key>`.
_CSS = """
<style>
.st-key-exp_destacado,.st-key-exp_semana,.st-key-exp_fichas,.st-key-exp_libro,.st-key-exp_hoja,
.st-key-exp_interactivo,.st-key-exp_datos,.st-key-exp_pptx{
  background:var(--panel);border:1px solid var(--line);border-radius:var(--radius-lg);
  padding:18px 20px;box-shadow:var(--shadow-sm);gap:.6rem}
.st-key-exp_destacado{border-left:5px solid var(--blue);
  background:linear-gradient(120deg,var(--blue-soft) 0%,var(--panel) 55%);padding:22px 24px}
.st-key-exp_semana,.st-key-exp_fichas{border-left:5px solid var(--blue);background:var(--panel);padding:18px 20px}
.exp-eyebrow{font-size:10.5px;font-weight:800;letter-spacing:.12em;text-transform:uppercase;color:var(--blue)}
.exp-head{display:flex;gap:12px;align-items:flex-start}
.exp-icon{font-size:22px;line-height:1;width:40px;height:40px;flex:0 0 40px;display:flex;align-items:center;
  justify-content:center;border-radius:12px;background:var(--panel-2);border:1px solid var(--line-soft)}
.exp-title{font-size:16px;font-weight:800;color:var(--text);line-height:1.25}
.st-key-exp_destacado .exp-title{font-size:21px;margin-top:4px}
.exp-desc{font-size:13px;color:var(--muted);line-height:1.5;margin-top:3px}
.st-key-exp_libro .exp-desc,.st-key-exp_hoja .exp-desc,.st-key-exp_interactivo .exp-desc{min-height:40px}
.exp-head{margin-bottom:8px}
/* Las tres tarjetas del medio, del mismo alto y con el botón abajo. */
.st-key-exp_libro,.st-key-exp_hoja,.st-key-exp_interactivo{min-height:278px}
.st-key-exp_libro [data-testid="stElementContainer"]:has(:is([data-testid="stButton"],
  [data-testid="stDownloadButton"])),
.st-key-exp_hoja [data-testid="stElementContainer"]:has([data-testid="stSelectbox"]),
.st-key-exp_interactivo [data-testid="stElementContainer"]:has(:is([data-testid="stButton"],
  [data-testid="stDownloadButton"])){margin-top:auto}
/* El tema muestra siempre las etiquetas de los widgets; aquí el selector se explica solo. */
.st-key-exp_hoja [data-testid="stWidgetLabel"]{display:none}
.exp-chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}
.exp-chip{font-size:11px;font-weight:600;color:var(--muted);background:var(--panel-2);
  border:1px solid var(--line-soft);border-radius:999px;padding:3px 10px;max-width:100%;
  overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.exp-chip.on{color:var(--blue-strong);background:var(--blue-soft);border-color:transparent}
.exp-size{font-size:11.5px;color:var(--soft);text-align:center;margin-top:-2px}
.exp-subhead{font-size:11px;font-weight:800;letter-spacing:.1em;text-transform:uppercase;
  color:var(--muted);margin:14px 0 2px}
.exp-tip{font-size:12.5px;color:var(--muted);padding:10px 14px;border-radius:var(--radius-md);
  background:var(--panel-2);border:1px dashed var(--line)}
.exp-tip b{color:var(--text)}
.exp-muestra{display:flex;gap:10px;flex-wrap:wrap}
.exp-muestra svg{width:min(190px,30%);height:auto;border-radius:8px;border:1px solid var(--line);box-shadow:var(--shadow-sm)}
</style>
"""


def _cabecera(icono: str, titulo: str, descripcion: str, chips: list = (), eyebrow: str = "") -> str:
    chips_html = "".join(
        f'<span class="exp-chip{" on" if activo else ""}" title="{_html.escape(str(texto))}">'
        f'{_html.escape(str(texto))}</span>'
        for texto, activo in chips
    )
    return (
        f'<div class="exp-head"><div class="exp-icon">{icono}</div><div style="min-width:0">'
        + (f'<div class="exp-eyebrow">{eyebrow}</div>' if eyebrow else "")
        + f'<div class="exp-title">{titulo}</div><div class="exp-desc">{descripcion}</div>'
        + (f'<div class="exp-chips">{chips_html}</div>' if chips_html else "")
        + "</div></div>"
    )


def _armar_pptx(df, schema, dashboard, filename, sheet, alcance, workbook=None, filtros=None, anio_vs=None,
                estilo="automatico", extension="completa") -> bytes:
    """La presentación con el historial y las alertas propias, si los hay (ui/memoria.py)."""
    from ui.report_pptx import build_pptx_report
    from core import historial as H
    from ui.memoria import alertas_disparadas, fotos_de_los_datos, memoria
    metrica = (dashboard or {}).get("primary_metric")
    resultados, comparacion = None, None
    try:
        resultados = alertas_disparadas(df, schema, metrica)
    except Exception:
        resultados = None
    try:
        from ui.memoria import analisis
        r = analisis(df, schema, metrica)
        comparacion = H.comparar(H.juntar(fotos_de_los_datos(df, schema, r.get("metrica"), str(filename), str(sheet)),
                                          memoria()))
    except Exception:
        comparacion = None
    return build_pptx_report(df, schema, dashboard, filename, sheet, alcance, resultados, comparacion,
                             workbook=workbook, filtros=filtros, anio_vs=anio_vs, estilo=estilo, extension=extension)


def _construir_excel(df, schema, dashboard, filename, sheet, alcance, workbook, filtros, anio_vs=None):
    from ui.report_excel import build_excel_report
    return build_excel_report(df, schema, dashboard, filename, sheet, alcance,
                              workbook=workbook, filtros=filtros, anio_vs=anio_vs)


def _nombre_excel(sheet):
    from ui.report_excel import nombre_archivo
    return nombre_archivo(sheet)


def _elegir_presentacion() -> tuple[str, str]:
    """Con qué diseño y qué tan larga sale la presentación. Se recuerda al cambiar de pantalla."""
    from ui.components.colores import color_elegido
    from ui.report_estilos import DESCRIPCIONES, ESTILOS, EXTENSIONES, muestra, opciones
    gustos = st.session_state.setdefault("exp_ppt_gustos", {"estilo": "automatico", "extension": "completa"})
    for campo, nombre, textos in (("estilo", t("Diseño"), opciones(ESTILOS)), ("extension", t("Extensión"), opciones(EXTENSIONES))):
        gustos[campo] = st.radio(nombre, list(textos), index=list(textos).index(gustos[campo]), format_func=textos.get, horizontal=True,
                                 key=f"exp_ppt_{campo}")
        if campo == "estilo":
            st.markdown(f'{muestra(gustos["estilo"], color_elegido() or "#4f46e5")}<div class="exp-size" style="text-align:left;margin:8px 0 6px">{t(DESCRIPCIONES[gustos["estilo"]])}</div>',
                        unsafe_allow_html=True)
    return gustos["estilo"], gustos["extension"]


def _nombre_pptx(sheet):
    from ui.report_pptx import nombre_archivo
    return nombre_archivo(sheet)


def render_exports(df, dashboard, filename, sheet, *, full_df, schema, workbook, seleccion, filtros):
    st.markdown(_CSS, unsafe_allow_html=True)
    # ── Destacado: el informe con lo que se ve ahora en el panel ──────────
    has_active_filters = seleccion["filtrado"]
    filters_summary = " · ".join(seleccion["frases"])
    if not filters_summary:
        filters_summary = (t("{visibles} de {total} registros", visibles=miles(seleccion["visibles"]),
                             total=miles(seleccion["total"]))
                           if has_active_filters else t("Sin filtros aplicados (vista completa)"))
    metrica = dashboard.get("primary_metric")

    anio_vs = st.session_state.get("rd_aa_preferencias") or {
        campo: st.session_state.get(f"rd_aa_{campo}") for campo in ("anio", "contra", "hasta")
    }

    @cache
    def firma_seleccion():
        return _firma_exportacion(df, schema, filename, sheet, metrica, filtros, filters_summary, anio_vs)

    from ui.components import plantilla as P
    P.estilos()
    st.markdown(
        P.conclusion(
            t("Exportar · lleva el análisis"),
            t("Exporta **{cantidad}** registros en Excel, PowerPoint, HTML o CSV.", cantidad=miles(len(df))),
            t("Se arma con lo que ves ahora ({filtros}). Excel y PowerPoint traen las mismas lecturas del panel, "
              "con títulos que dicen la conclusión.", filtros=filters_summary), "neutro",
        ),
        unsafe_allow_html=True,
    )
    with st.container(key="exp_destacado"):
        izquierda, derecha = st.columns([2.4, 1], vertical_alignment="center")
        with izquierda:
            st.markdown(_cabecera(
                "🎯", t("Informe de lo que estás viendo"),
                t("{cantidad} registros de «{hoja}» con tus filtros actuales. Abre con el resumen "
                  "para decidir, sigue con el plan de acción y deja el detalle técnico al final.",
                  cantidad=miles(len(df)), hoja=_html.escape(str(sheet))),
                [(t("Filtros: {filtros}", filtros=filters_summary), has_active_filters)],
                eyebrow=t("Recomendado para presentar"),
            ), unsafe_allow_html=True)
        with derecha:
            _preparar_y_descargar(
                "exp_btn_filtrado", firma_seleccion,
                lambda: build_html_report(df, schema, dashboard, filename, sheet, filters_summary).encode("utf-8"),
                t("informe_filtrado.html"), "text/html", preparar="⚙️ Preparar informe", descargar="⬇ Descargar informe",
                ayuda=t("Usa los datos que ves ahora mismo en el panel, con tus filtros aplicados."), primario=True,
                nota="HTML",
            )

    # ── Informe semanal para imprimir o enviar ───────────────────────────
    safe_sheet = re.sub(r"[^A-Za-z0-9_-]+", "_", str(sheet)).strip("_") or t("hoja")
    with st.container(key="exp_semana"):
        izquierda, derecha = st.columns([2.4, 1], vertical_alignment="center")
        with izquierda:
            st.markdown(_cabecera(
                "📄", t("Informe de la semana (PDF)"),
                t("Una hoja para el comité: conclusión, avance, equipo, acciones, clientes en juego y alertas."),
                [(t("Filtros: {filtros}", filtros=filters_summary), has_active_filters), (t("A4 · una página"), False)],
                eyebrow=t("Listo para imprimir o enviar"),
            ), unsafe_allow_html=True)
        with derecha:
            def construir_semana():
                from core.informe_semanal import datos_informe
                from core.explorador import columna_fecha
                from core.resumen_dia import metas_disponibles
                from ui.report_pdf import build_pdf_semanal
                fecha = columna_fecha(df, schema)
                if not fecha:
                    raise ValueError(t("Esta hoja no tiene una fecha para armar el informe semanal."))
                metas_semana, _origen, _aviso = metas_disponibles(
                    df, schema, metrica, fecha, workbook, sheet, filtros
                )
                datos = datos_informe(df, schema, dashboard, metas_semana, metrica, workbook, sheet, filtros)
                return build_pdf_semanal(datos)

            _preparar_y_descargar(
                "exp_btn_semana", firma_seleccion, construir_semana,
                t("informe_semana_{hoja}.pdf", hoja=safe_sheet), "application/pdf",
                preparar="⚙️ Preparar PDF", descargar="⬇ Descargar PDF",
                ayuda=t("Una hoja A4 con las cifras y lecturas del panel, con los filtros actuales."),
                primario=True, nota="PDF · A4",
            )

    with st.container(key="exp_fichas"):
        izquierda, derecha = st.columns([2.4, 1], vertical_alignment="center")
        with izquierda:
            st.markdown(_cabecera(
                "📇", t("Fichas para las reuniones 1 a 1 (PDF)"),
                t("Una página por persona: avance frente a su meta, clientes, mezcla y acuerdos concretos."),
                [(t("Filtros: {filtros}", filtros=filters_summary), has_active_filters),
                 (t("A4 · una página por persona"), False)],
                eyebrow=t("Preparar reuniones"),
            ), unsafe_allow_html=True)
        with derecha:
            def construir_fichas():
                from core import ficha_persona
                from core.explorador import columna_fecha
                from core.resumen_dia import metas_disponibles, resumen_del_dia
                from ui import memoria
                from ui.report_pdf import build_pdf_fichas
                fecha = columna_fecha(df, schema)
                if not fecha:
                    raise ValueError(t("Esta hoja no tiene fecha para preparar las fichas."))
                metas_fichas, _origen, _aviso = metas_disponibles(
                    df, schema, metrica, fecha, workbook, sheet, filtros
                )
                resumen = resumen_del_dia(df, schema, dashboard, metas_fichas, metrica)
                dim_fichas = resumen.get("dim") if resumen else None
                fichas = ficha_persona.datos_fichas(
                    df, schema, dashboard, metas_fichas, dim_fichas, metrica,
                    compromisos=(memoria.memoria().get("compromisos") or []),
                )
                if not fichas:
                    raise ValueError(t("No hay personas con datos para preparar fichas."))
                return build_pdf_fichas(fichas)

            _preparar_y_descargar(
                "exp_btn_fichas", firma_seleccion, construir_fichas,
                t("fichas_1_a_1_{hoja}.pdf", hoja=safe_sheet), "application/pdf",
                preparar="⚙️ Preparar fichas", descargar="⬇ Descargar fichas",
                ayuda=t("Una página A4 por cada persona del grupo visible, ordenadas desde quien más necesita atención."),
                primario=True, nota="PDF · A4",
            )

    # ── Otros informes ───────────────────────────────────────────────────
    st.markdown(f'<div class="exp-subhead">{t("Otros informes")}</div>', unsafe_allow_html=True)

    sheet_reports = {}
    # Las otras hojas también van sin lo que se dejó fuera en cada una: el informe suma lo mismo que el panel.
    workbook_en_uso = libro_en_uso(workbook) if workbook is not None else None
    if workbook is not None:
        for sheet_name, item in (workbook_en_uso.get("sheets", {}) or {}).items():
            if not isinstance(item, dict):
                continue
            frame = item.get("processed")
            if isinstance(frame, pd.DataFrame) and not frame.empty:
                profile = item.get("profile")
                sheet_reports[sheet_name] = (frame, profile if isinstance(profile, dict) else {})
    available_sheets = list(sheet_reports.keys())

    col_libro, col_hoja, col_inter = st.columns(3)

    # Todo el Excel: recorre todas las hojas, sin filtros.
    with col_libro, st.container(key="exp_libro"):
        st.markdown(_cabecera(
            "📚", t("Todo el Excel"),
            t("Un tablero con cómo va cada hoja y las prioridades de todo el libro."),
            [(t("{cantidad} hoja(s)", cantidad=len(available_sheets) or 1), False), (t("Sin filtros"), False)],
        ), unsafe_allow_html=True)
        if workbook is not None:
            def firma_libro():
                firmas_hojas = tuple(_firma_exportacion(frame, profile.get("schema", {}), nombre)
                                     for nombre, (frame, profile) in sheet_reports.items())
                return (workbook.get("filename", "Excel"), firmas_hojas)

            _preparar_y_descargar(
                "exp_btn_libro", firma_libro,
                lambda: build_workbook_html_report(workbook_en_uso).encode("utf-8"),
                t("informe_general_todo_el_excel.html"), "text/html", preparar="⚙️ Preparar", descargar="⬇ Descargar",
                ayuda=t("Analiza todas las hojas con datos del libro cargado, sin filtros."), nota="HTML",
            )

    # Una sola hoja: más corto y enfocado que el del libro completo.
    with col_hoja, st.container(key="exp_hoja"):
        st.markdown(_cabecera(
            "📄", t("Una hoja"),
            t("Informe dedicado a una sola hoja, más corto que el del libro completo."),
            [(t("Sin filtros"), False)],
        ), unsafe_allow_html=True)
        if available_sheets:
            default_index = available_sheets.index(sheet) if sheet in available_sheets else 0
            selected_report_sheet = st.selectbox(
                t("Hoja"), available_sheets, index=default_index,
                key="export_html_sheet_selector_v59", label_visibility="collapsed",
            )
            selected_df, selected_profile = sheet_reports[selected_report_sheet]
            selected_schema = selected_profile.get("schema", {})
            safe_sheet = re.sub(r"[^A-Za-z0-9_-]+", "_", str(selected_report_sheet)).strip("_") or t("hoja")
            _preparar_y_descargar(
                "exp_btn_hoja",
                lambda: _firma_exportacion(selected_df, selected_schema, filename, selected_report_sheet),
                lambda: build_html_report(
                    selected_df, selected_schema, build_dashboard(selected_df, selected_profile), filename,
                    selected_report_sheet, t("Hoja completa (sin filtros)")
                ).encode("utf-8"),
                t("informe_{hoja}.html", hoja=safe_sheet), "text/html", preparar="⚙️ Preparar", descargar="⬇ Descargar",
                ayuda=t("Genera un informe de la hoja seleccionada, sin filtros."), nota="HTML",
            )
        else:
            st.caption(t("No hay hojas con datos para este informe."))

    # Interactivo: lleva los datos adentro y todo se recalcula en el archivo.
    # Se prepara a pedido (ver _preparar_y_descargar): además de los datos
    # calcula el diagnóstico del archivo completo, y hacerlo en cada rerun
    # volvía lenta la vista.
    with col_inter, st.container(key="exp_interactivo"):
        st.markdown(_cabecera(
            "🧭", t("Interactivo"),
            t(
                "Un tablero que se usa sin la app ni internet: con cada filtro se recalculan el veredicto, qué atacar, "
                "las alertas, los gráficos y cómo va cada uno."
            ),
            [(t("Hasta 60.000 filas"), False), (t("Toda la hoja"), False)],
        ), unsafe_allow_html=True)
        # El interactivo incluye toda la hoja y necesita las metas de ese mismo alcance.
        schema_completo = {k: v for k, v in schema.items() if k != "metas_externas"}
        metas_completas = metas_externas(workbook, sheet)
        if metas_completas:
            schema_completo["metas_externas"] = metas_completas
        # Con el mismo alcance, se puede reutilizar el diagnóstico del panel.
        analisis = (dashboard if not has_active_filters and not metas_completas
                    and not schema.get("metas_externas") else None)
        from core.explorador import columna_fecha
        candidatas = [n for n, (tabla, perfil) in sheet_reports.items()
                      if n != sheet and columna_fecha(tabla, perfil.get("schema", {}))]
        principal_html = (sheet, full_df, schema_completo)
        adicionales = []
        if candidatas and columna_fecha(full_df, schema_completo):
            elegidas = st.multiselect(t("Hojas en el mismo HTML"), [sheet, *candidatas],
                                      default=[sheet], key="exp_html_hojas")
            seleccion_html = []
            for nombre in elegidas or [sheet]:
                if nombre == sheet:
                    seleccion_html.append(principal_html)
                else:
                    tabla, perfil = sheet_reports[nombre]
                    esquema = dict(perfil.get("schema", {}), metas_externas=metas_externas(workbook, nombre))
                    seleccion_html.append((nombre, tabla, esquema))
            principal_html, *adicionales = seleccion_html
        nombre_html, tabla_html, esquema_html = principal_html
        _preparar_y_descargar(
            "exp_btn_interactivo", lambda: (_firma_exportacion(tabla_html, esquema_html, filename, nombre_html, metrica),
                                           tuple(_firma_exportacion(t, s, n) for n, t, s in adicionales)),
            lambda: build_interactive_html_report(tabla_html, esquema_html, filename, nombre_html,
                                                  dashboard=analisis if nombre_html == sheet else None,
                                                  hojas=adicionales).encode("utf-8"),
            t("informe_interactivo.html"), "text/html",
            preparar="⚙️ Preparar", descargar="⬇ Descargar",
            ayuda=t("Incluye los datos de toda la hoja (hasta 60.000 filas) para que los filtros funcionen sin la app."),
            nota=t("HTML · pesa más porque lleva los datos"),
        )

    # ── Excel ejecutivo y CSV, con lo que se ve ahora ────────────────────
    # El Excel se prepara a pedido (ver _preparar_y_descargar): con gráficos,
    # planes y tablas dinámicas es más pesado que un volcado, y armarlo en
    # cada rerun de la vista la haría lenta aunque nadie lo descargue.
    st.markdown(f'<div class="exp-subhead">{t("Excel y datos")}</div>', unsafe_allow_html=True)
    with st.container(key="exp_datos"):
        izquierda, derecha = st.columns([2.4, 1], vertical_alignment="center")
        with izquierda:
            st.markdown(_cabecera(
                "📊", t("Excel ejecutivo"),
                t("Los {cantidad} registros que ves ahora, en un libro listo para enviar: portada con indicadores y "
                  "gráficos, plan de acción, el análisis a fondo (quién dejó de registrar, quién cae o crece más que "
                  "el grupo, fichas de cada persona, volumen·precio·mezcla, cierre del año), matrices, tablas "
                  "dinámicas, calidad del dato y un diccionario de cómo se calcula cada cifra.",
                  cantidad=miles(len(df))),
                [(t("Gráficos"), False), (t("Tablas dinámicas"), False),
                 (t("Plan de acción"), False), (t("A fondo"), False),
                 (t("Filtros: {filtros}", filtros=filters_summary), has_active_filters)],
            ), unsafe_allow_html=True)
        with derecha:
            _preparar_y_descargar(
                "exp_btn_xlsx", firma_seleccion,
                lambda: _construir_excel(df, schema, dashboard, filename, sheet, filters_summary,
                                          workbook, filtros, anio_vs),
                _nombre_excel(sheet), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                preparar="⚙️ Preparar Excel", descargar="⬇ Descargar Excel", primario=True,
                ayuda=t("Se arma con tus filtros actuales. Las tablas dinámicas se actualizan al abrirlo."),
            )
            st.download_button(
                t("CSV (solo datos)"), lambda: df.to_csv(index=False).encode("utf-8-sig"),
                t("datos_filtrados.csv"),
                "text/csv", width="stretch", key="exp_btn_csv",
                help=t("Los datos planos, para cruzar con otras fuentes o cargarlos en otro sistema."),
            )


    # ── PowerPoint del comité ────────────────────────────────────────────
    # Las láminas salen del mismo análisis que la app (ui/report_pptx.py); si hay historial
    # («📅 Mes a mes») o alertas propias («🔔 Mis alertas») van también.
    with st.container(key="exp_pptx"):
        izquierda, derecha = st.columns([2.4, 1], vertical_alignment="center")
        with izquierda:
            st.markdown(_cabecera(
                "📽️", t("Presentación para el comité"),
                t(
                    "Cuenta el mes en orden: cómo vamos, quién, por qué y qué sigue. Cada lámina se acomoda a lo que tiene "
                    "para decir, y los gráficos son de PowerPoint: se pueden editar."
                ),
                [("PowerPoint", False), (t("Gráficos editables"), False),
                 (t("Filtros: {filtros}", filtros=filters_summary), has_active_filters)],
            ), unsafe_allow_html=True)
            estilo, extension = _elegir_presentacion()
        with derecha:
            _preparar_y_descargar(
                "exp_btn_pptx", lambda: (firma_seleccion(), estilo, extension),
                lambda: _armar_pptx(df, schema, dashboard, filename, sheet, filters_summary,
                                    workbook, filtros, anio_vs, estilo, extension),
                _nombre_pptx(sheet),
                "application/vnd.openxmlformats-officedocument.presentationml.presentation",
                preparar="⚙️ Preparar presentación", descargar="⬇ Descargar PowerPoint", primario=True,
                ayuda=t("Se arma con tus filtros actuales, en unos segundos."),
            )

    consejo = t(
        "💡 Los informes se abren en Chrome o Edge sin internet. Dentro del archivo, "
        "<b>▶ Presentar</b> lo muestra sección por sección a pantalla completa (flechas para avanzar) y "
        "<b>Ctrl + P</b> lo guarda en PDF con todo desplegado."
    )
    st.markdown(f'<div class="exp-tip">{consejo}</div>', unsafe_allow_html=True)
