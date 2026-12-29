from core.idioma import en_idioma, idioma, t
from core.comparison_engine import texto_senal

from core.diagnostics import _fmt as monto, miles
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from ui.components.escena import cabecera
from ui.components.colores import tenir_figura
from visualization.charts import PRIMARY, en_espanol, formato_globito, globito_px
from ui.labels import pretty_technical
from ui.components.cards import kpi_card, insight_card
from ui.components.section import section_header, banner_header
from visualization.charts import chart_text_color
from core.comparison_engine import (
    common_dimension_map,
    dimension_filter_options,
    apply_dimension_filters,
    build_comparison,
    combined_records_table,
)


def _fmt(v):
    if v is None or pd.isna(v): return "—"
    if idioma() == "en":
        return monto(v)
    x = float(v)
    ax = abs(x)
    if ax >= 1_000_000_000: return f"{x/1_000_000_000:.2f} mil M"
    if ax >= 1_000_000: return f"{x/1_000_000:.2f} M"
    if ax >= 1_000: return f"{x/1_000:.1f} mil"
    return f"{x:.2f}"


def _pct(v):
    if v is None or pd.isna(v): return "—"
    return f"{'+' if v > 0 else ''}{v:.1f}%"


def _rotulo_tabla(columna):
    if columna == "Variación" and idioma() == "en":
        return t("Variación %")
    return t(columna)


def _tone(v):
    if v is None or pd.isna(v) or abs(v) < 0.05: return "neutral"
    return "positive" if v > 0 else "negative"


def _render_filter_panel(key_prefix: str = "cmp"):
    """Filtro que se aplica a los N archivos comparados a la vez, usando la
    columna equivalente de cada uno aunque el nombre no sea idéntico entre
    archivos. Recalcula la comparación completa cuando cambia la selección.
    """
    raw_files = st.session_state.get("comparison_raw_files")
    if not raw_files:
        return
    dim_maps = common_dimension_map(raw_files)
    if not dim_maps:
        return
    active = st.session_state.get("comparison_filters") or {}
    with st.expander(t("🎚️ Filtrar todos los archivos a la vez"), expanded=bool(active)):
        st.caption(
            t("Se aplica a los {cantidad} archivos comparados usando la columna equivalente de cada uno, aunque se llame distinto (ej. 'Región' vs 'REGION_'). Los archivos que no tengan esa dimensión quedan sin filtrar en vez de vaciarse por error.", cantidad=len(raw_files))
        )
        cols = st.columns(min(3, len(dim_maps)))
        picked = {}
        for i, (label, mapping) in enumerate(dim_maps.items()):
            options = dimension_filter_options(raw_files, mapping)
            with cols[i % len(cols)]:
                sel = st.multiselect(label, options, default=active.get(label, []), key=f"{key_prefix}_filter_{label}")
                if sel:
                    picked[label] = sel
        c1, c2 = st.columns([1, 1])
        if c1.button(t(
            "Aplicar filtros",
        ), width="stretch", type="primary", key=f"{key_prefix}_apply_filters"):
            st.session_state.comparison_filters = picked
            filtered = apply_dimension_filters(raw_files, picked, dim_maps)
            try:
                st.session_state.comparison_result = build_comparison({"files": filtered})
            except Exception as exc:
                st.error(t("No se pudo recalcular la comparación con ese filtro: {error}", error=exc))
            st.rerun()
        if active and c2.button(t("Quitar filtros"), width="stretch", key=f"{key_prefix}_clear_filters"):
            st.session_state.comparison_filters = {}
            st.session_state.comparison_result = build_comparison({"files": raw_files})
            st.rerun()
    if active:
        summary = " · ".join(f"{k}: {', '.join(v)}" for k, v in active.items())
        st.markdown(t(
            "<div class=\"data-badge\" style=\"display:inline-block;margin-bottom:8px;\">Filtros activos en la"
            " comparativa: {filtros}</div>",
            filtros=summary,
        ), unsafe_allow_html=True)


def _direct_comparison_chart(metrics, first_label, last_label, schema=None):
    """Barras agrupadas horizontales: primero vs. último por indicador, en
    la misma escala visual — la forma más directa de ver de un vistazo
    dónde hay una diferencia grande y dónde los archivos se parecen."""
    if not metrics:
        return None
    rows = []
    for m in metrics:
        anterior, actual = m.get("anterior"), m.get("actual")
        if pd.isna(anterior) and pd.isna(actual):
            continue
        rows.append({"Indicador": m["nombre"], "Periodo": first_label, "Valor": 0 if pd.isna(anterior) else anterior})
        rows.append({"Indicador": m["nombre"], "Periodo": last_label, "Valor": 0 if pd.isna(actual) else actual})
    if not rows:
        return None
    long_df = pd.DataFrame(rows)
    fig = px.bar(
        long_df, x="Valor", y="Indicador", color="Periodo", orientation="h",
        labels={c: t(c) for c in long_df},
        barmode="group", text_auto=".3s",
        color_discrete_sequence=["#7D8794", PRIMARY],
    )
    for traza in fig.data:
        traza.hovertext = [miles(v) if formato_globito(schema or {}, nombre) is miles else _fmt(v)
                           for nombre, v in zip(traza.y, traza.x)]
        traza.hovertemplate = traza.hovertemplate.replace("%{x}", "%{hovertext}")
    fig.update_traces(marker_line_width=0)
    fig.update_layout(
        height=max(240, 70 * long_df["Indicador"].nunique() + 80),
        margin=dict(l=10, r=20, t=20, b=20),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", y=1.05, x=0),
        font=dict(color=chart_text_color()),
    )
    fig.update_xaxes(showgrid=True, gridcolor="rgba(96,112,132,.16)", title=None)
    fig.update_yaxes(title=None)
    return fig


def render_comparison(result, show_filter_panel: bool = True, key_prefix: str = "cmp"):
    """`show_filter_panel=False` y `key_prefix` distinto de "cmp" los usa
    `ui/multi_sheet.py` (comparar 2 hojas de un mismo Excel):

    - `_render_filter_panel()` lee y escribe
      `st.session_state.comparison_raw_files/comparison_result` — las
      mismas claves globales que usa "Comparar archivos" en el sidebar. Si
      alguien ya había comparado archivos en esa sesión y luego usa
      "Comparar hojas", mostrar ese panel aquí filtraría con los archivos
      equivocados y sobrescribiría el resultado de la otra comparación.
    - La navegación principal ahora es una sola fila de pestañas
      (`grouped_nav`), y Streamlit calcula el contenido de TODAS las
      pestañas en cada rerun, no solo la visible — así que si hay una
      comparación de archivos activa Y esta vista también está en la
      misma fila, `render_comparison()` se llama dos veces en el mismo
      ciclo. Sin un prefijo distinto, los `key=` fijos (`cmp_selected_metrics`,
      etc.) chocarían y Streamlit tronaría con un ID de widget duplicado.

    Los 4 llamados existentes (comparación de archivos) no pasan ninguno
    de los dos argumentos, así que siguen exactamente igual que antes."""
    files = result["files"]
    cabecera(t("Qué cambió entre los archivos"), t("Último contra el anterior y primero contra el último."),
             ceja=t("Comparar archivos"), icono="⚖️", cifras=[(f"{len(files)}", t("archivos"))], clave=f"cab_{key_prefix}",
             respaldo_html=banner_header(t("Qué cambió entre los archivos"), t("Último vs. anterior · primero vs. último."), "ciudad_red.jpg"))
    st.caption(" · ".join(f"{i+1}. {f['label']}" for i, f in enumerate(files)))
    if show_filter_panel:
        _render_filter_panel(key_prefix)

    # ── Selección de elementos: por defecto se destacan los primeros 5
    # indicadores comparables (mismo comportamiento que antes), pero ahora
    # el usuario puede elegir exactamente cuáles quiere ver en las tarjetas
    # y en el gráfico de abajo.
    all_names = [m["nombre"] for m in result["metrics"]]
    selected_names = st.multiselect(
        t("Métricas a comparar"), all_names, default=all_names[:5],
        key=f"{key_prefix}_selected_metrics",
        help=t(
            "Elige qué indicadores destacar en las tarjetas y el gráfico. El resto de las pestañas de "
            "abajo siguen mostrando la comparación completa.",
        ),
    ) if all_names else []

    recent_metrics = [m for m in result["recent_metrics"] if not selected_names or m["nombre"] in selected_names]
    span_metrics = [m for m in result["metrics"] if not selected_names or m["nombre"] in selected_names]

    if all_names and not selected_names:
        st.info(t(
            "Selecciona al menos una métrica para ver las tarjetas y el gráfico de comparación directa.",
        ))
    else:
        if recent_metrics:
            cols = st.columns(min(5, len(recent_metrics)))
            for col, m in zip(cols, recent_metrics[:5]):
                tone = _tone(m["cambio_pct"])
                arrow = "↑" if tone == "positive" else "↓" if tone == "negative" else "→"
                delta_text = f"{_pct(m['cambio_pct'])} · {t(m['etiqueta_operacion'])}"
                col.markdown(kpi_card(m['nombre'], _fmt(m['actual']), delta=delta_text, tone=tone, icon=arrow), unsafe_allow_html=True)

        # ── Comparación visual directa: primero vs. último, mismos
        # indicadores seleccionados arriba.
        direct_fig = _direct_comparison_chart(span_metrics, result["first"]["label"], result["last"]["label"],
                                              result["first"]["schema"])
        if direct_fig is not None:
            st.markdown(section_header(t("Comparación directa"), compact=True), unsafe_allow_html=True)
            st.plotly_chart(tenir_figura(en_espanol(direct_fig)), width="stretch", key=f"{key_prefix}_direct_chart")

    if result["signals"]:
        titulo = t("Lectura ejecutiva")
        subtitulo = t("Cambios detectados automáticamente a partir de variables comparables.")
        st.markdown(
            f'<div class="decision-panel"><div class="decision-panel-title">{titulo}</div>'
            f'<div class="decision-panel-subtitle">{subtitulo}</div></div>',
            unsafe_allow_html=True,
        )
        for s in result["signals"][:5]:
            icon = "↑" if s["tipo"] == "positive" else "↓" if s["tipo"] == "warning" else "i"
            st.markdown(insight_card(texto_senal(s), label=t(
                "HALLAZGO COMPARATIVO",
            ), kind=s["tipo"], icon=icon), unsafe_allow_html=True)

    tabs = st.tabs([t("Resumen"), t("Ganadores y caídas"), t("Evolución"), t("📋 Registros"), t("Variables comparables")])
    with tabs[0]:
        rows=[]
        for m in result["metrics"]:
            rows.append({t("Indicador"): m["nombre"], result["first"]["label"]: _fmt(m["anterior"]), result["last"]["label"]: _fmt(m["actual"]), t("Cambio"): _pct(m["cambio_pct"])})
        if rows:
            st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
        else:
            st.warning(t("No se encontraron métricas compatibles para comparar."))

        if result["dimension_results"]:
            st.markdown(t("### Cambios por dimensión"))
            for dr in result["dimension_results"][:4]:
                st.markdown(t(
                    "**{dimension}** · usando **{metrica}**",
                    dimension=dr['dimension'],
                    metrica=dr['metric'],
                ))
                tabla = dr["table"].copy()
                tabla["Cambio"] = tabla["cambio"].map(lambda x: f"{'+' if x>0 else ''}{_fmt(x)}")
                tabla["anterior"] = tabla["anterior"].map(_fmt)
                tabla["actual"] = tabla["actual"].map(_fmt)
                tabla["Variación"] = tabla["cambio_pct"].map(_pct)
                tabla = tabla.rename(columns={"categoria": "Categoría", "anterior": "Periodo anterior",
                                             "actual": "Periodo actual"})
                show = tabla[["Categoría", "Periodo anterior", "Periodo actual", "Cambio", "Variación"]].head(10)
                st.dataframe(show.rename(columns=_rotulo_tabla), width="stretch", hide_index=True)
    with tabs[1]:
        for dr in result["dimension_results"][:4]:
            tabla = dr["table"]
            up=tabla.sort_values("cambio", ascending=False).head(5).copy()
            down=tabla.sort_values("cambio", ascending=True).head(5).copy()
            c1,c2=st.columns(2)
            with c1:
                st.markdown(t("#### 🟢 Mayor mejora · {dimension}", dimension=dr['dimension']))
                tabla_subidas = up[["categoria", "cambio", "cambio_pct"]].rename(
                    columns={"categoria": "Categoría", "cambio": "Cambio", "cambio_pct": "Variación"}
                ).rename(columns=_rotulo_tabla).style.format({t("Cambio"): _fmt, _rotulo_tabla("Variación"): "{:+.1f}%"})
                st.dataframe(tabla_subidas, width="stretch", hide_index=True)
            with c2:
                st.markdown(t("#### 🔴 Mayor caída · {dimension}", dimension=dr['dimension']))
                tabla_bajadas = down[["categoria", "cambio", "cambio_pct"]].rename(
                    columns={"categoria": "Categoría", "cambio": "Cambio", "cambio_pct": "Variación"}
                ).rename(columns=_rotulo_tabla).style.format({t("Cambio"): _fmt, _rotulo_tabla("Variación"): "{:+.1f}%"})
                st.dataframe(tabla_bajadas, width="stretch", hide_index=True)
    with tabs[2]:
        for history_index, h in enumerate(result["history"]):
            series=h["serie"]
            fig=px.line(series,x="periodo",y="valor",markers=True,title=f"{h['metrica']} · {t(h['operacion'])}",  # idioma: no
                       labels={"periodo": t("Periodo"), "valor": t("Valor")})  # idioma: no
            formato = formato_globito(result["first"]["schema"], h["metrica"], h["operacion"])
            globito_px(fig, "y", miles if formato is miles else _fmt)
            fig.update_layout(height=360,margin=dict(l=20,r=20,t=50,b=20),paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",xaxis_title=t(
                "Periodo",
            ),yaxis_title=t(
                "Valor",
            ),font=dict(color=chart_text_color()))
            st.plotly_chart(tenir_figura(en_espanol(fig)),width="stretch",key=f"{key_prefix}_history_{history_index}")
    with tabs[3]:
        st.caption(
            t("Cada fila real de los archivos comparados (ya con tus filtros aplicados), no un agregado. Las columnas que coinciden entre archivos (como una dimensión o una métrica compartida) quedan bajo un mismo nombre; el resto conserva su nombre original.")
        )
        records = combined_records_table(files)
        if records.empty:
            st.info(t("No hay registros para mostrar con la selección actual."))
        else:
            st.dataframe(records, width="stretch", hide_index=True)
            st.caption(t("{cantidad} registros mostrados (de los {total} totales en los archivos comparados).", cantidad=miles(len(records)), total=miles(sum(len(f['df']) for f in files))))
            st.download_button(
                t("⬇️ Descargar estos registros en CSV"),
                records.to_csv(index=False).encode("utf-8-sig"),
                "registros_comparados.csv",
                "text/csv",
                width="stretch",
                key=f"{key_prefix}_records_csv",
            )
    with tabs[4]:
        matches=result["matches"]
        if matches:
            table=pd.DataFrame([{"Archivo base":t(
                "Primero",
            ),"Columna":""+m["a"],"Archivo final":t(
                "Último",
            ),"Columna equivalente":m["b"],"Coincidencia":f"{m['score']*100:.0f}%","Tipo":pretty_technical(m["concept"])} for m in matches])
            st.dataframe(table.rename(columns=t),width="stretch",hide_index=True)
        else:
            st.info(t("No se encontraron variables equivalentes."))

    st.divider()
    st.markdown(t("#### 🌐 Informe HTML de esta comparación"))
    active_filters = st.session_state.get("comparison_filters") or {}
    filters_summary = " · ".join(f"{k}: {', '.join(v)}" for k, v in active_filters.items()) or t(
        "Sin filtros aplicados",
    )
    st.caption(t(
        "Genera un HTML listo para compartir con exactamente lo que ves aquí — {cantidad} archivos, "
        "filtros: {filtros}.",
        cantidad=len(files),
        filtros=filters_summary,
    ))
    try:
        from ui.report_html import build_comparison_html_report
        with en_idioma("es"):
            resumen_es = " · ".join(f"{k}: {', '.join(v)}" for k, v in active_filters.items())
            html_comparativo = build_comparison_html_report(result, resumen_es or t("Sin filtros aplicados"))
        st.download_button(
            t("🌐 Exportar informe comparativo"),
            html_comparativo.encode("utf-8"),
            "informe_comparativo.html",
            "text/html",
            width="stretch",
            type="primary",
        )
    except Exception as exc:
        st.error(t("No se pudo preparar el informe comparativo: {error}", error=exc))
