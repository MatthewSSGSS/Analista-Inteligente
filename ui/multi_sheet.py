"""Herramientas para trabajar con VARIAS hojas del mismo Excel a la vez —
sin tener que cambiar "Hoja activa" en el sidebar una por una:

- Buscar algo (un cliente, un producto, un ID) en todas las hojas.
- Combinar hojas parecidas en una nueva hoja que funciona con TODAS las
  herramientas ya existentes (KPIs, gráficos, filtros).
- Comparar 2 hojas directamente (qué cambió entre una y otra).

No todas las hojas de un Excel son necesariamente comparables entre sí —
algunas pueden traer información extra sin relación con las demás. Por eso
`recommend_multi_sheet_tool()` explica su recomendación en vez de forzar
una sola herramienta: la persona sigue eligiendo.
"""
from __future__ import annotations

from core.idioma import t

from core.diagnostics import miles
import streamlit as st

from core.comparison_engine import (
    recommend_multi_sheet_tool,
    prepare_sheet_comparison,
    build_comparison,
    combined_records_table,
)
from core.filter_engine import search_across_sheets
from core.profile import profile_sheet
from ui.components.section import section_header, decision_strip
from ui.comparison import render_comparison

_TOOLS = [
    ("buscar", "🔎 Buscar en todas"),
    ("combinar", "🔗 Combinar hojas"),
    ("comparar", "⚖️ Comparar 2 hojas"),
]


def render_multi_sheet(workbook: dict) -> None:
    rec = recommend_multi_sheet_tool(workbook)
    names = rec["sheet_names"]
    from ui.components import plantilla as P
    P.estilos()
    st.markdown(P.conclusion(t("Tus datos · varias hojas"), t('El archivo trae **{n}** hojas con datos.', n=len(names)),
                             t("Busca, combina o compara información repartida en distintas hojas del mismo archivo."),
                             "neutro"), unsafe_allow_html=True)
    if len(names) < 2:
        st.info(t("Necesitas al menos 2 hojas con datos utilizables para usar estas herramientas."))
        return

    labels = {key: t(label) for key, label in _TOOLS}
    st.markdown(
        decision_strip(t('<b>Recomendado: {herramienta}.</b> {razon}',
                           herramienta=labels[rec['tool']],
                           razon=rec['reason']), dot=True),
        unsafe_allow_html=True,
    )
    default_index = [k for k, _ in _TOOLS].index(rec["tool"])
    choice = st.radio(
        t("Herramienta"), list(labels), horizontal=True, format_func=labels.__getitem__,
        label_visibility="collapsed", index=default_index, key="multi_sheet_tool",
    )

    if choice == "buscar":
        _render_search(workbook, names)
    elif choice == "combinar":
        _render_combine(workbook, names)
    else:
        _render_compare(workbook, names)


def _render_search(workbook: dict, names: list[str]) -> None:
    st.markdown(section_header(t("Buscar en todas las hojas"), compact=True), unsafe_allow_html=True)
    query = st.text_input(
        t("Buscar"), placeholder=t("Ej.: nombre de cliente, producto, ID..."),
        label_visibility="collapsed", key="multi_sheet_search_query",
    )
    if not query:
        st.caption(t('Escribe algo para buscarlo en las {n} hojas a la vez.', n=len(names)))
        return
    results = search_across_sheets(workbook, query)
    if not results:
        st.info(t('«{consulta}» no aparece en ninguna de las {n} hojas con datos.', consulta=query, n=len(names)))
        return
    total = sum(len(df) for df in results.values())
    st.caption(t('{n} fila(s) coinciden, repartidas en {hojas} de {total} hoja(s).',
                   n=miles(total),
                   hojas=len(results),
                   total=len(names)))
    for name, matches in results.items():
        with st.expander(t('📄 {hoja} · {n} coincidencia(s)', hoja=name, n=miles(len(matches))), expanded=len(results) == 1):
            st.dataframe(matches, width="stretch", hide_index=True)


def _render_combine(workbook: dict, names: list[str]) -> None:
    st.markdown(section_header(t("Combinar hojas en una sola vista"), compact=True), unsafe_allow_html=True)
    st.caption(
        t("Apila las hojas elegidas en una hoja nueva y la analiza desde cero — queda disponible "
        "en \"Hoja activa\" (barra lateral), con sus propios KPIs, gráficos y filtros, igual que "
        "cualquier otra hoja. Las columnas que se reconocen como equivalentes entre hojas (misma "
        "fecha, categoría o métrica, aunque el nombre varíe) quedan unificadas; el resto conserva "
        "su nombre original.")
    )
    selected = st.multiselect(t("Hojas a combinar"), names, default=names, key="multi_sheet_combine_pick")
    if len(selected) < 2:
        st.info(t("Elige al menos 2 hojas para combinar."))
        return
    if st.button(t("🔗 Combinar estas hojas"), type="primary", key="multi_sheet_combine_btn"):
        new_name = _combine_sheets(workbook, selected)
        st.session_state["_multi_sheet_combined_name"] = new_name
        st.rerun()

    combined_flag = st.session_state.pop("_multi_sheet_combined_name", None)
    if combined_flag:
        st.success(
            t('Listo — se creó la hoja **\'{hoja}\'**. Selecciónala en "Hoja activa" (barra lateral) para verla con '
                'KPIs, gráficos y filtros, igual que cualquier otra hoja.',
                hoja=combined_flag)
        )


def _combine_sheets(workbook: dict, sheet_names: list[str]) -> str:
    """Combina las hojas elegidas en una nueva hoja DENTRO del mismo
    workbook (no un archivo aparte), reutilizando `profile_sheet()` — el
    mismo perfilado que corre al cargar cualquier Excel — para que la hoja
    combinada tenga su propio schema/calidad válidos y funcione con todas
    las herramientas existentes sin código de análisis nuevo.
    """
    # combined_records_table() necesita también "label" por archivo (lo usa
    # para la columna "Periodo" del resultado) — se usa el nombre de la
    # hoja tal cual, igual que ya hace prepare_sheet_comparison() más abajo.
    files = [
        {"filename": n, "df": workbook["sheets"][n]["processed"], "schema": workbook["sheets"][n]["profile"]["schema"], "label": n}
        for n in sheet_names
    ]
    combined_df = combined_records_table(files, max_rows=20000)
    new_name = t("🔗 Combinado: {hojas}", hojas=" + ".join(sheet_names))
    workbook["sheets"][new_name] = profile_sheet(combined_df)
    return new_name


def _render_compare(workbook: dict, names: list[str]) -> None:
    st.markdown(section_header(t("Comparar 2 hojas"), compact=True), unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    with c1:
        sheet_a = st.selectbox(t("Hoja A"), names, key="multi_sheet_compare_a")
    with c2:
        candidates_b = [n for n in names if n != sheet_a]
        sheet_b = st.selectbox(t("Hoja B"), candidates_b or names, key="multi_sheet_compare_b")
    if st.button(t("⚖️ Comparar estas 2 hojas"), type="primary", key="multi_sheet_compare_btn"):
        prepared = prepare_sheet_comparison(workbook, [sheet_a, sheet_b])
        if len(prepared["files"]) < 2:
            st.error(t("No se pudo preparar la comparación con esas 2 hojas."))
        else:
            st.session_state["_multi_sheet_comparison_prepared"] = prepared

    prepared = st.session_state.get("_multi_sheet_comparison_prepared")
    if prepared:
        result = build_comparison(prepared)
        # show_filter_panel=False y un key_prefix propio: esta comparación
        # NO debe leer/escribir las claves de sesión de "Comparar archivos"
        # (sidebar) ni chocar con sus widgets si ambas vistas están activas
        # a la vez — ver el docstring de render_comparison() para el detalle.
        render_comparison(result, show_filter_panel=False, key_prefix="cmp_sheet")
