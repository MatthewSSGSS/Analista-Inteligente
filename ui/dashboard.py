from core.diagnostics import miles
import streamlit as st
import pandas as pd
import numpy as np
from ui.labels import clean_display_text
from visualization.charts import (
    trend, ranking, donut, histogram, rangos, cascada, scatter, correlation, geo_summary_map, comparison, period_compare_bar,
    concentracion,
    metric_candidates, dimension_candidates, _label, wide_month_chart, formato_globito
)
from core.executive import UMBRAL_CAMBIO
from core.geo_engine import geographic_summary
from core.chart_explainer import explain_chart
from core.universal_analysis import (drilldown_options, drilldown_table, smart_chart_questions,
                                     cobertura_temporal, period_series)
import plotly.graph_objects as go
from ui.person_profile import has_entity
from ui.components.cards import kpi_card, insight_card, finding_card, executive_signals as _shared_executive_signals
from ui.components.charts import chart_card as _shared_chart_card
from ui.layouts.columns import kpi_grid as _kpi_grid_layout, two_column
from ui.layouts.tabs import named_tabs, ir_a, VISTA_SEGUIMIENTO
from core.idioma import idioma, t


def _card(label, value, delta=None, tone="neutral", icon=""):
    return kpi_card(label, value, delta=delta, tone=tone, icon=icon or None)


def _kpi_grid(kpis, growth=None, per_row=4):
    """Cuadrícula de tarjetas KPI, 4 por fila (con salto de línea automático),
    como en un panel tipo Power BI: sin iconos, solo etiqueta/valor/variación."""
    def render(entry):
        global_i, k = entry
        delta = None; tone = "neutral"
        if global_i == 1 and growth is not None:
            delta = t(
                "{flecha} {cambio}% vs. periodo anterior",
                flecha='▲' if growth >= 0 else '▼',
                cambio=f"{abs(growth):.1f}",
            )
            tone = "positive" if growth >= 0 else "negative"
        return _card(k["label"], k["value"], delta, tone)
    _kpi_grid_layout(list(enumerate(kpis)), render, per_row=per_row)


def _display_kpi_value(k):
    value=k.get("value")
    if k.get("kind")=="leader":
        # "Líder · Asesor" debe leerse completo de un vistazo: el nombre Y
        # cuánto vendió/logró, no solo el nombre suelto.
        raw=k.get("raw")
        if k.get("texto"):
            return f"{value} · {k['texto']}"
        if isinstance(raw,(int,float,np.integer,np.floating)) and not isinstance(raw,bool):
            return f"{value} · {_fmt(raw)}"
        return str(value)
    if isinstance(value,(int,float,np.integer,np.floating)) and not isinstance(value,bool):
        if k.get("kind")=="growth": return f"{value:+.1f}%"
        return _fmt(value)
    return str(value)


def _kpi_style(k, schema=None):
    """(etiqueta, tono, ícono) para una tarjeta KPI. Antes "Líder · Ciudad"
    con valor "Bogotá · 61.7M" no decía de qué eran esos 61.7M — ingresos,
    unidades, lo que fuera — y se veía exactamente igual (mismo borde rojo,
    mismo texto) que cualquier total o promedio, aunque es un tipo de dato
    distinto (quién encabeza, no cuánto suma todo). Con el schema a mano se
    agrega el nombre de la métrica a la etiqueta, y se le da un color/ícono
    propios (morado + 🏆) para que se reconozca de un vistazo."""
    label = k.get("label", "Indicador")
    if k.get("kind") == "leader":
        # Con base de comparación la etiqueta ya dice contra qué se mide
        # ("Mejor en cumplimiento de meta"); repetir la métrica la alarga.
        if schema is not None and k.get("metric") and not k.get("base"):
            label = f"{label} · {_label(schema, k['metric'])}"
        return label, "leader", "🏆"
    if k.get("kind") == "growth":
        tone = "positive" if (k.get("value") or 0) >= 0 else "negative"
        return label, tone, None
    return label, "neutral", None


def _drilldown_panel(df,schema,metric,dimension):
    dims=drilldown_options(df,schema)
    if not metric or len(dims)<1: return
    st.markdown(f'<div class="section-intro compact"><div><span class="eyebrow">{t("PROFUNDIZAR")}</span><h2>{t("Del total al detalle")}</h2></div><span class="data-badge">{t("Explora el resultado paso a paso")}</span></div>',unsafe_allow_html=True)
    c1,c2=st.columns([1,2])
    with c1:
        drill_dim=st.selectbox(t(
            "Bajar a",
        ),dims,index=dims.index(dimension) if dimension in dims else 0,format_func=lambda c:_label(schema,c),key="drilldown_dimension_v51")
    table=drilldown_table(df,schema,metric,drill_dim,12)
    if table.empty:
        st.info(t("No hay suficiente información para profundizar en esta dimensión."))
        return
    with c2:
        selected=st.selectbox(t(
            "Selecciona un elemento",
        ),table[drill_dim].astype(str).tolist(),key="drilldown_value_v51")
    row=table[table[drill_dim].astype(str)==str(selected)]
    value=float(row.iloc[0]["Valor"]) if not row.empty else 0
    share=float(row.iloc[0]["Participación"]) if not row.empty else 0
    a,b,c=st.columns(3)
    a.metric(t("Resultado"),_fmt(value)); b.metric(t("Participación"),f"{share:.1f}%"); c.metric(t(
        "Posición",
    ),f"#{int(table.index[table[drill_dim].astype(str)==str(selected)][0])+1}" if not row.empty else "—")
    # Cifras en la forma corta del panel y participación con su %: antes salía
    # «5348772962.0673» y «37.7» a secas.
    vista = table.rename(columns={drill_dim: _label(schema, drill_dim)}).copy()
    if "Valor" in vista.columns:
        vista["Valor"] = vista["Valor"].map(lambda v: _fmt(v) if pd.notna(v) else "—")
    config = ({"Participación": st.column_config.ProgressColumn(t(
        "Participación",
    ), format="%.1f%%", min_value=0,
                                                                max_value=max(1.0, float(vista["Participación"].max() or 0)))}
              if "Participación" in vista.columns else {})
    st.dataframe(vista, width="stretch", hide_index=True, column_config=config)


def _chart_card(title, subtitle, fig, empty=None, insight=None, explain=None, key=None, detalle=None):
    if empty is None:
        empty = t("No hay datos suficientes para este análisis.")
    _shared_chart_card(title, subtitle, fig, empty=empty, insight=insight, explain=explain, key=key, detalle=detalle)


def _detalle_de_grafico(df, schema, kind):
    """Qué registros hay detrás de la barra en la que se hizo clic.

    Devuelve la función que `chart_card` llamará con los `customdata` de la
    barra, o None si ese tipo de gráfico no tiene un detalle con sentido
    (una línea de evolución o un donut no responden "quiénes son" de una
    forma única).

    Vive aquí y no en el módulo de gráficos a propósito: el gráfico sabe qué
    dibujó, pero solo la vista tiene el DataFrame con el que se construyó.
    """
    if kind == "rangos":
        def detalle(custom):
            # customdata = [métrica, límite inferior, límite superior]
            if not custom or len(custom) < 3:
                return None
            metrica, bajo, alto = custom[0], float(custom[1]), float(custom[2])
            if metrica not in df.columns:
                return None
            valores = pd.to_numeric(df[metrica], errors="coerce")
            dentro = (valores >= bajo) & (valores < alto)
            rotulo = custom[3] if len(custom) > 3 else None
            etiqueta = f"{_label(schema, metrica)} · {rotulo}" if rotulo else _label(schema, metrica)
            return etiqueta, df.loc[dentro.fillna(False)]
        return detalle

    if kind == "ranking":
        def detalle(custom):
            # customdata = [columna, valor de la categoría]
            if not custom or len(custom) < 2:
                return None
            columna, valor = custom[0], custom[1]
            if columna not in df.columns:
                return None
            coincide = df[columna].astype(str) == str(valor)
            return f"{_label(schema, columna)}: {valor}", df.loc[coincide]
        return detalle

    return None


def _fmt(v):
    if pd.isna(v): return "—"
    v = float(v)
    if abs(v) >= 1e9: return f"{v/1e9:.1f} mil M"
    if abs(v) >= 1e6: return f"{v/1e6:.1f}M"
    if abs(v) >= 1e3: return f"{v/1e3:.1f}K"
    return miles(v)


def _fmt_number(v):
    return _fmt(v)


def _chart_insight(df, schema, metric, dimension=None):
    if metric not in df.columns: return None
    s = pd.to_numeric(df[metric], errors="coerce").dropna()
    if s.empty: return None
    base = t(
        "{metrica} acumula {valor} en los datos visibles.",
        metrica=_label(schema, metric),
        valor=_fmt(s.sum()),
    )
    if dimension and dimension in df.columns:
        x = df[[dimension, metric]].copy(); x[metric] = pd.to_numeric(x[metric], errors="coerce"); x = x.dropna()
        if not x.empty:
            x = x.groupby(dimension)[metric].sum().sort_values(ascending=False)
            if len(x) >= 2 and x.iloc[0] != 0:
                share = x.iloc[0] / x.sum() * 100
                # Aportar más al total es tamaño, no desempeño: se dice así.
                base += (t(
                    " {nombre} es el que más aporta: {parte}% del total. Mide volumen, no qué tan bien le "
                    "va contra su meta.",
                    nombre=_clean_text(x.index[0]),
                    parte=f"{share:.1f}",
                ))
    return base


def _concept_for(schema, col):
    for item in schema.get("semantic", {}).get("columns", []):
        if item.get("column") == col:
            return item.get("semantic_type", "")
    return ""


def _clean_text(v):
    return t("Sin categoría") if pd.isna(v) or str(v).strip() == "" else str(v)


def _available_chart_types(df, schema, metric, dimension, has_date):
    """Only expose chart types that answer a distinct question for the data."""
    options=[]
    if has_date and metric:
        options += [(t("Línea"), "line"), (t("Barras"), "bar"), (t("Área"), "area")]
    if metric and dimension:
        # «Anterior vs actual» solo si hay dos periodos que comparar (has_date
        # ya lo exige): con un solo corte salía una barra sin contra qué medirse.
        options += [(t("Barras por categoría"), "ranking")]
        if has_date:
            options += [(t("Barras: anterior vs actual"), "period_compare")]
        options += [(t("Dona"), "donut")]
    if metric and not has_date and not dimension:
        options += [(t("Cómo se reparten"), "rangos"), (t("Histograma"), "histogram")]
    metrics=metric_candidates(df,schema)
    if len(metrics)>=2:
        options.append((t("Dispersión"), "scatter"))
    # Preserve order and remove duplicates.
    seen=set(); out=[]
    for label,kind in options:
        if kind not in seen:
            seen.add(kind); out.append((label,kind))
    return out


def _render_selected_chart(df, schema, controls, chart_kind):
    m,d=controls["metric"],controls["dimension"]
    if chart_kind=="line":
        return trend(df,schema,m,controls["grain"],controls["agg"],controls["comparison"])
    if chart_kind=="bar":
        # A temporal bar chart answers period-to-period comparison, unlike the line.
        return ranking(df,schema,m,"__period_analisis_dummy__",controls["top_n"],controls["agg"]) if False else _temporal_bar(df,schema,m,controls["grain"],controls["agg"])
    if chart_kind=="area":
        return _temporal_area(df,schema,m,controls["grain"],controls["agg"])
    if chart_kind=="ranking":
        return ranking(df,schema,m,d,controls["top_n"],controls["agg"])
    if chart_kind=="period_compare":
        return period_compare_bar(df,schema,m,d,controls["grain"],controls["agg"],controls["top_n"])
    if chart_kind=="donut":
        return donut(df,schema,m,d,controls["top_n"])
    if chart_kind=="rangos":
        return rangos(df,schema,m)
    if chart_kind=="histogram":
        return histogram(df,schema,m)
    if chart_kind=="scatter":
        mm=metric_candidates(df,schema)
        return scatter(df,schema,mm[0],mm[1]) if len(mm)>=2 else None
    return None


def _temporal_bar(df,schema,metric,grain,agg):
    dates=[d for d in schema.get("dates",[]) if d in df.columns]
    if not dates or metric not in df.columns: return None
    d=dates[0]; x=df[[d,metric]].copy(); x[d]=pd.to_datetime(x[d],errors="coerce"); x[metric]=pd.to_numeric(x[metric],errors="coerce"); x=x.dropna()
    if x.empty: return None
    p=x[[d]].copy();
    if grain=="Día": p["_period"]=p[d].dt.floor("D")
    elif grain=="Semana": p["_period"]=p[d].dt.to_period("W").dt.start_time
    elif grain=="Trimestre": p["_period"]=p[d].dt.to_period("Q").dt.start_time
    elif grain=="Año": p["_period"]=p[d].dt.to_period("Y").dt.start_time
    else: p["_period"]=p[d].dt.to_period("M").dt.start_time
    x["_period"]=p["_period"]
    g=x.groupby("_period")[metric]
    y={"Promedio":g.mean(),"Máximo":g.max(),"Mínimo":g.min()}.get(agg,g.sum()).sort_index()
    import plotly.graph_objects as go
    formato = formato_globito(schema, metric, agg)
    fig = go.Figure(go.Bar(
        x=y.index, y=y.values, name=_label(schema, metric), marker_line_width=0,
        customdata=[[formato(v)] for v in y],
        hovertemplate=("<b>%{x|%b %Y}</b><br>" + _label(schema, metric)
                       + ": <b>%{customdata[0]}</b><extra></extra>"),
    ))
    return __import__('visualization.charts',fromlist=['_base'])._base(fig,360,show_xgrid=False)


def _temporal_area(df,schema,metric,grain,agg):
    dates=[d for d in schema.get("dates",[]) if d in df.columns]
    if not dates or metric not in df.columns: return None
    # Reuse the clean temporal aggregation from trend, then change the visual encoding.
    fig=trend(df,schema,metric,grain,agg,False)
    if fig is None: return None
    for tr in fig.data:
        tr.update(fill="tozeroy",fillcolor="rgba(47,128,237,0.18)",mode="lines")
    return fig


def _visual_controls(df, schema, key_prefix="main"):
    metrics = metric_candidates(df, schema)
    dims = dimension_candidates(df, schema)
    dates = schema.get("dates", [])
    with st.expander(t("🎛️ Segmentadores y controles"), expanded=False):
        c1, c2, c3, c4 = st.columns(4)
        # Si se cambió de hoja o de archivo, una métrica/dimensión elegida en
        # una sesión anterior puede haber quedado guardada aunque ya no
        # exista en este dataframe nuevo. Sin este chequeo, el selector la
        # sigue mostrando como seleccionada y los gráficos truenan con un
        # KeyError al intentar usar una columna que ya no está.
        if metrics and st.session_state.get(f"{key_prefix}_metric") not in metrics:
            st.session_state.pop(f"{key_prefix}_metric", None)
        if dims and st.session_state.get(f"{key_prefix}_dimension") not in dims:
            st.session_state.pop(f"{key_prefix}_dimension", None)
        if metrics and st.session_state.get("focus_metric") in metrics and f"{key_prefix}_metric" not in st.session_state:
            st.session_state[f"{key_prefix}_metric"] = st.session_state.get("focus_metric")
        if dims and st.session_state.get("focus_dimension") in dims and f"{key_prefix}_dimension" not in st.session_state:
            st.session_state[f"{key_prefix}_dimension"] = st.session_state.get("focus_dimension")
        metric = c1.selectbox(t(
            "Métrica",
        ), metrics, format_func=lambda x: _label(schema, x), key=f"{key_prefix}_metric") if metrics else None
        dimension = c2.selectbox(t(
            "Dimensión",
        ), dims, format_func=lambda x: _label(schema, x), key=f"{key_prefix}_dimension") if dims else None
        grain = c3.selectbox(t("Periodo"), ["Día", "Semana", "Mes", "Trimestre", "Año"],  # idioma: no
            format_func=t, index=2, key=f"{key_prefix}_grain")
        semantic_type = next((x.get("semantic_type") for x in schema.get("semantic", {}).get("columns", []) if x.get("column") == metric), "") if metric else ""
        default_agg = 1 if semantic_type in {"price", "rating", "age", "percentage"} else 0
        agg = c4.selectbox(t("Cálculo"), ["Suma", "Promedio", "Máximo", "Mínimo"],  # idioma: no
            format_func=t, index=default_agg, key=f"{key_prefix}_agg")
        c5, c6, c7 = st.columns(3)
        top_n = c5.slider(t("Elementos a mostrar"), 5, 20, 10, key=f"{key_prefix}_top")
        show_comparison = c6.checkbox(t("Mostrar variación"), value=True, key=f"{key_prefix}_compare")
        normalize = c7.checkbox(t("Ver % del total"), value=False, key=f"{key_prefix}_percent")
    return {"metric": metric, "dimension": dimension, "grain": grain, "agg": agg, "top_n": top_n, "comparison": show_comparison, "percent": normalize, "has_date": bool(dates)}


def _executive_signals(dashboard):
    """Detalle de señales positivas y puntos a vigilar: pensado para vivir dentro de un expander."""
    _shared_executive_signals(dashboard)


def _hallazgos_panel(df, dashboard):
    """Los hallazgos, UNA sola vez, ordenados por lo que exige acción.

    Antes esta pestaña mostraba lo mismo dos veces: "Alertas inteligentes" y,
    más abajo, "Hallazgos y líneas de acción". No eran dos análisis distintos:
    `core/executive.build_alerts` construye las alertas A PARTIR de los
    hallazgos, así que quien leía el panel veía las mismas cuatro tarjetas
    repetidas y no sabía si eran dos cosas o un error. Ahora:

    - arriba, lo que pide acción (los hallazgos que son alerta), con su
      evidencia, qué significa, qué hacer y el botón que abre ese análisis
      justo debajo de su tarjeta —antes vivía en una columna aparte, a la
      derecha del todo, y no se veía de quién era—;
    - abajo, y más discreto, el contexto que no exige acción (nivel de
      actividad, concentración), que antes se mezclaba con lo urgente.
    """
    alertas = dashboard.get("alerts", [])[:5]
    for i, a in enumerate(alertas):
        cls = "warning" if a.get("severity") == "Alta" else "positive"
        st.markdown(
            finding_card(
                clean_display_text(a.get("title")),
                clean_display_text(a.get("text")),
                severity=t(clean_display_text(a.get("severity"))),
                kind=cls,
                evidence=a.get("evidence"),
                meaning=clean_display_text(a.get("implication") or "") or None,
                action=clean_display_text(a.get("action") or "") or None,
            ),
            unsafe_allow_html=True,
        )
        target = a.get("target") or {}
        if target:
            valor = target.get("filter_value")
            dimension = target.get("dimension")
            etiqueta = (t("🔎 Abrir el análisis de {valor}", valor=valor) if valor is not None
                        else t(
                            "🔎 Abrir el análisis por {dimension}",
                            dimension=dimension,
                        ) if dimension else t("🔎 Abrir este análisis"))
            # El botón ocupaba todo el ancho debajo de la tarjeta y pesaba
            # visualmente tanto como el hallazgo. Acotado a un cuarto del
            # ancho sigue siendo el mismo botón, pero se lee como el pie de
            # la tarjeta y no como otra franja más.
            boton_col, _ = st.columns([1, 3])
            if boton_col.button(etiqueta, key=f"alert_focus_{i}", width="stretch"):
                st.session_state["focus_dimension"] = dimension
                st.session_state["focus_metric"] = target.get("metric") or dashboard.get("primary_metric")
                st.session_state["focus_view"] = target.get("view", "análisis")
                if target.get("filter_column") in df.columns and valor is not None:
                    st.session_state["filters"][target["filter_column"]] = {"op": "in", "value": [valor]}
                st.rerun()

    # Contexto: los hallazgos que no llegaron a ser alerta (informativos).
    ya_dicho = {clean_display_text(a.get("title")) for a in alertas}
    otros = [i for i in dashboard.get("insights", [])
             if clean_display_text(i.get("title", "")) not in ya_dicho][:4]
    if otros:
        st.markdown(f'<div class="section-intro compact"><div><h2>{t("Contexto, sin acción inmediata")}</h2>'
                    f'<div class="chart-subtitle">{t("Describe la situación; no hay nada que corregir aquí.")}</div>'
                    '</div></div>', unsafe_allow_html=True)
        columnas = st.columns(2)
        for j, item in enumerate(otros):
            columnas[j % 2].markdown(
                insight_card(clean_display_text(item.get("finding", "")),
                             title=clean_display_text(item.get("title", "Hallazgo")),
                             kind=item.get("kind", "info"), icon="i", compact=True,
                             action=clean_display_text(item.get("action", "")) or None,
                             evidence=item.get("evidence")),
                unsafe_allow_html=True)
    if not alertas and not otros:
        st.success(t("No hay hallazgos que revisar con los datos visibles."))


def _why_changed(df, dashboard):
    change=dashboard.get("change_analysis")
    if not change:
        return
    st.markdown(f'<div class="section-intro compact"><div><span class="eyebrow">{t("EXPLICACIÓN")}</span><h2>{t("¿Por qué cambió?")}</h2></div></div>',unsafe_allow_html=True)
    pct=change.get("pct")
    if pct is None or pd.isna(pct) or not pd.api.types.is_number(pct):
        title = t("{metrica} cambió entre los periodos comparados", metrica=change.get("metric_label"))
    else:
        direction=t("subió") if pct>=0 else t("bajó")
        title = t(
            "{metrica} {direccion} <strong>{cambio}%</strong>",
            metrica=change.get("metric_label"),
            direccion=direction,
            cambio=f"{abs(pct):.1f}",
        )
    st.markdown(f'<div class="why-card"><div class="why-title">{title}</div><div class="why-subtitle">{change.get("period_before")} → {change.get("period_after")}</div></div>',unsafe_allow_html=True)
    factors=change.get("factors",[])
    # La cascada enseña de dónde salió el cambio: se parte del valor
    # anterior, se suman y restan los segmentos que más movieron la aguja y
    # se llega al actual. Las tarjetas de abajo decían lo mismo pero
    # sueltas, y obligaban a sumar de cabeza para saber si esos segmentos
    # explicaban la caída o si había algo compensándola.
    fig_cascada = cascada(change)
    if fig_cascada is not None:
        dim = _label(dashboard.get("schema", {}), change.get("dimension")) if change.get("dimension") else "segmento"
        _chart_card(
            t("De dónde salió el cambio"),
            t("Del valor anterior al actual, paso a paso, por {dimension}", dimension=dim.lower()),
            fig_cascada,
            insight=(t(
                "Las barras verdes empujan hacia arriba y las rojas hacia abajo; «Resto» agrupa todo lo que"
                " no está entre los mayores movimientos.",
            )),
            key="cascada_cambio",
        )
    elif factors:
        # Sin cascada (métricas de promedio o porcentaje, donde los segmentos
        # no suman el total) las tarjetas siguen siendo la explicación.
        cols=st.columns(min(3,len(factors)))
        for i,f in enumerate(factors[:3]):
            tone="positive" if f["delta"]>=0 else "negative"
            with cols[i]:
                st.markdown(f'<div class="factor-card {tone}"><b>{f["label"]}</b><span>{"↑" if f["delta"]>=0 else "↓"} {_fmt(abs(f["delta"]))}</span><small>{_label(dashboard["schema"],f["dimension"])}</small></div>',unsafe_allow_html=True)
    st.caption(t(
        "La explicación identifica los segmentos con mayor cambio absoluto; no implica causalidad por sí "
        "sola.",
    ))



def _profile_panel(df, dashboard):
    schema=dashboard.get("schema", {})
    metrics=metric_candidates(df,schema); dims=dimension_candidates(df,schema); dates=schema.get("dates",[])
    st.markdown(f'<div class="section-intro compact"><div><span class="eyebrow">{t("PERFIL DEL ARCHIVO")}</span><h2>{t("Qué entendió el sistema")}</h2></div></div>',unsafe_allow_html=True)
    c=st.columns(5)
    for col, label, val in zip(c, [t("Registros"), t("Columnas"), t("Métricas"), t("Dimensiones"), t("Fechas")],
                              [len(df), len(df.columns), len(metrics), len(dims), len(dates)]):
        col.metric(label, miles(val))


def _recommendations_panel(df, dashboard):
    recs=[]; ex=dashboard.get("executive",{}); change=dashboard.get("change_analysis"); alerts=dashboard.get("alerts",[])
    if ex.get("status")=="negative": recs.append(t(
        "Revisar primero los segmentos que más contribuyen a la caída antes de tomar decisiones generales.",
    ))
    elif ex.get("status")=="positive": recs.append(t(
        "Identificar qué segmentos impulsan la mejora y comprobar si el comportamiento se repite en los "
        "últimos periodos.",
    ))
    if change and change.get("factors"):
        top=change["factors"][0]; direction=t("cae") if top["delta"]<0 else t("crece")
        recs.append(t(
            "Investigar {nombre}: es el segmento con mayor cambio absoluto y actualmente {direccion} el "
            "indicador analizado.",
            nombre=top['label'],
            direccion=direction,
        ))
    if alerts: recs.append(t(
        "Priorizar las alertas de mayor impacto y abrir el análisis correspondiente desde 'Ver análisis'.",
    ))
    if not recs: recs.append(t(
        "No hay suficiente evidencia para una recomendación específica; conviene explorar los rankings y "
        "distribuciones disponibles.",
    ))
    st.markdown(f'<div class="section-intro compact"><div><span class="eyebrow">{t("DECISIONES")}</span><h2>{t("Qué conviene revisar")}</h2></div></div>',unsafe_allow_html=True)
    for i,r in enumerate(recs[:4],1): st.markdown(f'<div class="decision-strip"><b>{i}.</b> {r}</div>',unsafe_allow_html=True)


def _trend_signal(dashboard):
    growth=dashboard.get("growth")
    if growth is None: return
    # Mismo umbral que el veredicto ejecutivo (core/executive.UMBRAL_CAMBIO):
    # tenía 2% aquí y 2% allá, y al bajar el del veredicto a 1% esta franja
    # habría dicho "estable" justo debajo de un titular que declaraba mejora.
    tone="positive" if growth>=UMBRAL_CAMBIO else "negative" if growth<=-UMBRAL_CAMBIO else "neutral"
    if tone=="neutral" and growth:
        label = t("Estable con tendencia al alza") if growth > 0 else t("Estable con tendencia a la baja")
    else:
        label=t("Tendencia favorable") if tone=="positive" else t("Tendencia a la baja") if tone=="negative" else t("Tendencia estable")
    detalle = t("Variación del último periodo frente al anterior: {cambio}%.", cambio=f"{growth:+.1f}")
    st.markdown(f'<div class="decision-strip {tone}"><b>{label}</b> · {detalle}</div>', unsafe_allow_html=True)


def _performance_por_base(base, schema, dim, result):
    """El ranking contra la base que sí compara, no contra el tamaño.

    Ordenar por total responde "quién es más grande" y se lee como "quién lo
    hace mejor", que son cosas distintas y a veces opuestas: una región que
    vende 10 con meta de 4 lo está haciendo mejor que una que vende 100 con
    meta de 200. Aquí manda `base['clave']`, que dice contra qué se comparó,
    y el total sigue visible al lado para no perder la magnitud.
    """
    ranking=base["ranking"]
    mostrar=ranking[:5] if len(ranking)<=10 else ranking[:5]+ranking[-5:]
    nombres=[f["nombre"] for f in mostrar]
    valores=[f["valor"] for f in mostrar]
    mejor_valor=ranking[0]["valor"]
    peor_valor=ranking[-1]["valor"]
    colores=["#189A63" if f["valor"]>=(mejor_valor+peor_valor)/2 else "#E05252" for f in mostrar]
    fig=go.Figure(go.Bar(
        x=valores, y=nombres, orientation="h",
        marker=dict(color=colores, line=dict(width=0)),
        text=[f["texto"] for f in mostrar], textposition="outside", cliponaxis=False,
        customdata=[[f["detalle"]] for f in mostrar],
        hovertemplate="<b>%{y}</b><br>"+base["etiqueta"]+": <b>%{text}</b><br>%{customdata[0]}<extra></extra>",
    ))
    alto=max(300,38*len(nombres)+80)
    fig.update_layout(showlegend=False,margin=dict(l=10,r=90,t=10,b=10),height=alto)
    fig.update_xaxes(title=None,tickformat="~s")
    fig.update_yaxes(title=None,categoryorder="array",categoryarray=list(reversed(nombres)))
    charts=__import__('visualization.charts',fromlist=['_base','realzar_barras'])
    fig=charts._base(fig,alto,show_xgrid=True)
    # La referencia depende de contra qué se esté comparando: con meta, el
    # 100% es la línea que importa; sin meta, la mediana del grupo.
    if base["clave"]=="meta":
        fig=charts.realzar_barras(fig,referencia=100,referencia_texto=t("meta 100%"))
    else:
        import numpy as _np
        fig=charts.realzar_barras(fig,referencia=float(_np.median([f["valor"] for f in ranking])),
                                  referencia_texto=t("mediana"))

    a,b=two_column(1.65,1)
    with a:
        _chart_card(t("Mejor vs. menor desempeño · {medida}", medida=base['etiqueta']),
                    base["explicacion"], fig, t("No hay datos suficientes."),
                    key="performance_extremes_chart")
    with b:
        mejor,peor=base["mejor"],base["peor"]
        # "Mejor desempeño" solo se afirma cuando hay una base que de verdad
        # mide desempeño. Con un salario promedio o un stock promedio lo
        # honesto es decir "valor más alto": nadie rinde más por cobrar más.
        titulos=((t("Mejor desempeño"),t("Menor desempeño"))
                 if base["clave"] in {"meta","unidad","estado","registro"}
                 else (t("Valor más alto"),t("Valor más bajo")))
        st.markdown(f'<div class="insight-card positive"><div class="insight-body"><div class="insight-title">{titulos[0]}</div><div class="insight-text"><b>{clean_display_text(mejor["nombre"])}</b><br>{mejor["texto"]}<br><small style="color:var(--soft)">{clean_display_text(mejor["detalle"])}</small></div></div></div>',unsafe_allow_html=True)
        st.markdown(f'<div class="insight-card warning"><div class="insight-body"><div class="insight-title">{titulos[1]}</div><div class="insight-text"><b>{clean_display_text(peor["nombre"])}</b><br>{peor["texto"]}<br><small style="color:var(--soft)">{clean_display_text(peor["detalle"])}</small></div></div></div>',unsafe_allow_html=True)
        if not base["justo"]:
            st.warning(t(
                "Esta comparación mide tamaño. Agrega una columna de meta al archivo para que el ranking "
                "mida desempeño.",
            ))

    # El orden por total sigue disponible: responde otra pregunta legítima
    # —de dónde sale el volumen— y perderlo sería cambiar un sesgo por otro.
    orden_total=sorted(ranking,key=lambda f:f["total"],reverse=True)
    if base["clave"] not in {"total","total_parejo"} and orden_total[0]["nombre"]!=base["mejor"]["nombre"]:
        st.caption(t(
            "Por volumen el primero es **{nombre}** ({valor}), pero en {medida} queda {puesto}.º de "
            "{total}.",
            nombre=orden_total[0]['nombre'],
            valor=_fmt(orden_total[0]['total']),
            medida=base['etiqueta'].lower(),
            puesto=[f['nombre'] for f in ranking].index(orden_total[0]['nombre'])+1,
            total=len(ranking),
        ))


def _performance_panel(df, dashboard):
    """Muestra automáticamente dónde está el mejor y peor desempeño.
    La dimensión se elige semánticamente (región/ciudad/producto/etc.) y el
    usuario puede cambiarla si el archivo ofrece varias opciones útiles.
    """
    from core.performance import analyze as analyze_performance
    schema=dashboard["schema"]
    metric=dashboard.get("primary_metric")
    sem={x.get("column"):x.get("semantic_type") for x in schema.get("semantic",{}).get("columns",[])}
    dims=schema.get("semantic",{}).get("dimensions") or schema.get("categorical",[])
    valid=[]
    geo_types={"region","country","city","zone","department","state"}
    business_types={"product","category","brand","customer","employee","segment"}
    for c in dims:
        if c not in df.columns or c in schema.get("dates",[]) or c in schema.get("ids",[]): continue
        n=df[c].dropna().astype(str).nunique()
        if 2<=n<=2000:
            stype=sem.get(c,"")
            priority=0 if stype in geo_types else 1 if stype in business_types else 2
            valid.append((priority,c))
    if not valid:
        return
    valid.sort(key=lambda x:(x[0], str(x[1]).lower()))
    performance_cfg = dashboard.get("performance") or {}
    default_dim=performance_cfg.get("dimension") or valid[0][1]
    options=[c for _,c in valid]
    if default_dim not in options: default_dim=options[0]
    st.markdown(f'<div class="section-intro compact"><div><span class="eyebrow">{t("DESEMPEÑO")}</span><h2>{t("Dónde está el mejor y peor resultado")}</h2></div><span class="data-badge">{t("Calculado con los datos actuales")}</span></div>',unsafe_allow_html=True)
    c1,c2=st.columns([1,3])
    with c1:
        dim=st.selectbox(t(
            "Analizar por",
        ),options,index=options.index(default_dim),format_func=lambda c:_label(schema,c),key="performance_dimension")
    result=analyze_performance(df,schema,metric,dim,top_n=5)
    if not result:
        st.info(t("No hay suficientes datos para comparar grupos."))
        return
    base=result.get("base")
    with c2:
        if base:
            st.caption(t(
                "Comparado por **{medida}** · {dimension}",
                medida=base['etiqueta'],
                dimension=_label(schema,dim),
            ))
        else:
            agg_label=t("Total") if result["aggregation"]=="sum" else t("Promedio")
            st.caption(t(
                "{metrica} por {dimension} · {calculo}",
                metrica=_label(schema,result['metric']),
                dimension=_label(schema,dim).lower(),
                calculo=agg_label,
            ))
    if base:
        _performance_por_base(base, schema, dim, result)
        return
    if result.get("aggregation")!="sum" and not result.get("additive"):
        # Sin base no hay nada que agregar: cada grupo es una fila suelta y
        # ordenarlas por su valor sería la columna ordenada, no un ranking de
        # desempeño. Antes esto coronaba al producto más caro como "el más
        # productivo" de un catálogo.
        st.info(t(
            "Este archivo no permite comparar desempeño entre valores de {dimension}: cada uno aparece una "
            "sola vez, así que no hay nada que agregar. Con una columna de meta, o con varias filas por "
            "grupo, sí se puede.",
            dimension=_label(schema,dim),
        ))
        return
    top=result["top"]; bottom=result["bottom"]
    # Para no duplicar grupos cuando hay pocos, construimos una sola lista
    # ordenada y destacamos extremos en el mismo gráfico.
    names=[]; vals=[]; tones=[]
    seen=set()
    for name,val in list(bottom)+list(reversed(top)):
        if name in seen: continue
        seen.add(name); names.append(name); vals.append(val)
        tones.append("top" if any(name==n for n,_ in top) else "bottom")
    fig=go.Figure()
    formato = formato_globito(schema, result["metric"])
    fig.add_trace(go.Bar(
        x=vals, y=names, orientation="h", marker_color=["#189A63" if t=="top" else "#E05252" for t in tones],
        text=[_fmt(v) for v in vals], textposition="outside", cliponaxis=False,
        customdata=[[formato(v)] for v in vals],
        hovertemplate=f"<b>%{{y}}</b><br>{t('Valor')}: <b>%{{customdata[0]}}</b><extra></extra>",
    ))
    fig.update_layout(showlegend=False,margin=dict(l=10,r=70,t=10,b=10),height=max(300,38*len(names)+80))
    fig.update_xaxes(title=None,tickformat="~s")
    fig.update_yaxes(title=None,categoryorder="array",categoryarray=names)
    fig=__import__('visualization.charts',fromlist=['_base'])._base(fig,max(300,38*len(names)+80),show_xgrid=True)
    a,b=two_column(1.65,1)
    with a:
        _chart_card(t("Mejor vs. menor desempeño"),t(
            "{dimension} · azul = mayor resultado · rojo = menor resultado",
            dimension=_label(schema,dim),
        ),fig,t("No hay datos suficientes."),key="performance_extremes_chart")
    with b:
        best=top[0] if top else ("—",0); worst=bottom[0] if bottom else ("—",0)
        st.markdown(f'<div class="insight-card positive"><div class="insight-body"><div class="insight-title">{t("Más productivo")}</div><div class="insight-text"><b>{best[0]}</b><br>{_fmt(best[1])}</div></div></div>',unsafe_allow_html=True)
        st.markdown(f'<div class="insight-card warning"><div class="insight-body"><div class="insight-title">{t("Menos productivo")}</div><div class="insight-text"><b>{worst[0]}</b><br>{_fmt(worst[1])}</div></div></div>',unsafe_allow_html=True)


def _primary_analysis_section(df, schema, controls, m, d, available_dates):
    """Gráfico principal (según el tipo elegido) + comparación individual +
    comparación temporal de los últimos periodos. Antes vivía inline dentro
    de render_dashboard; se extrajo tal cual (mismo código, mismas claves de
    widget) para que la pestaña "Visión general" del área de análisis sea
    autocontenida. Devuelve el tipo de gráfico elegido (o None) para que
    Diagnóstico no repita el mismo tipo de visual."""
    selected_kind = None
    if m:
        chart_options=_available_chart_types(df,schema,m,d,available_dates)
        labels=[x[0] for x in chart_options]
        kinds=[x[1] for x in chart_options]
        if chart_options:
            default_kind="line" if available_dates and "line" in kinds else kinds[0]
            default_idx=kinds.index(default_kind)
            selected_label=st.selectbox(t(
                "Tipo de gráfico",
            ),labels,index=default_idx,key="primary_chart_type")
            selected_kind=kinds[labels.index(selected_label)]
            fig=_render_selected_chart(df,schema,controls,selected_kind)
            metrica=_label(schema,m).lower()
            dimension=_label(schema,d).lower() if d else t("categoría")
            subtitle={
                "line":t("Evolución de {metrica} por {periodo}", metrica=metrica, periodo=t(controls["grain"]).lower()),
                "bar":t("Comparación de {metrica} por periodo", metrica=metrica),
                "area":t("Volumen de {metrica} a través del tiempo", metrica=metrica),
                "ranking":t("Comparación por {dimension}", dimension=dimension),
                "period_compare":t("Dos periodos en una misma barra · {metrica}", metrica=_label(schema,m)),
                "donut":t("Participación por {dimension}", dimension=dimension),
                "rangos":t("Cómo se reparten los valores de {metrica}", metrica=metrica),
                "histogram":t("Distribución de {metrica}", metrica=metrica),
                "scatter":t("Relación entre dos indicadores"),
            }.get(selected_kind,t("Lectura visual de los datos"))
            _chart_card(t("Visualización principal"),subtitle,fig,t("No hay datos suficientes para este gráfico."),_chart_insight(df,schema,m,d),
                        key=f"primary_visual_{selected_kind}",detalle=_detalle_de_grafico(df,schema,selected_kind))

            # La «Comparación individual» que vivía aquí (elegir una dimensión,
            # hasta 6 elementos y 9 tipos de gráfico, con la ficha de persona
            # embebida) se quitó: la pestaña «📊 Cuadro comparativo» hace lo
            # mismo y mejor —sin tope de elementos, con meta, posición y la
            # referencia del grupo completo—, y «⚔️ Comparar personas» cubre el
            # A vs B. Tenerla también aquí obligaba a mantener dos caminos para
            # la misma pregunta. Con ella se fueron `_individual_trend` y
            # `_person_profile`, que ya no llamaba nadie más.
    else:
        st.info(t(
            "Este archivo no contiene una variable cuantitativa suficiente para generar gráficos de "
            "desempeño.",
        ))

    # Solo una visualización principal por elección del usuario: evitamos repetir
    # automáticamente la misma información en línea, barras, dona, etc.
    if available_dates and m and cobertura_temporal(df, schema, m)["meses"] >= 2:
        _chart_card(t("Comparación temporal"), t(
            "Últimos periodos disponibles · detecta subidas y caídas entre periodos",
        ), comparison(df,schema,m,controls["grain"] if controls["grain"] in {"Mes","Trimestre","Año"} else "Mes"), t(
            "No hay suficientes periodos comparables.",
        ), explain=explain_chart(df,schema,"comparison",m,d,controls["grain"]), key="explain_comparison_main")

    return selected_kind


def _diagnostic_and_smart_charts_section(df, schema, controls, m, d, available_dates, selected_kind):
    """Ranking de contribución / anterior vs. actual, y los "gráficos
    inteligentes" que la estructura del Excel permite responder. Evita
    repetir el mismo tipo de gráfico que ya se eligió en Visión general
    (antes se detectaba con `"selected_kind" in locals()`; ahora
    `selected_kind` es un parámetro explícito con el mismo efecto)."""
    st.markdown(f'<div class="section-intro compact"><div><span class="eyebrow">{t("EXPLORACIÓN")}</span><h2>{t("Más respuestas, menos interpretación manual")}</h2></div></div>', unsafe_allow_html=True)
    # Visuales complementarios: solo aparecen cuando aportan una pregunta distinta.
    # No se repite automáticamente la misma métrica en tres gráficos equivalentes.
    if m and d:
        # Complementos distintos al visual principal: no repetir el mismo tipo de
        # pregunta si el usuario ya lo seleccionó arriba.
        selected_primary = selected_kind if m else None
        diagnostic_specs = []
        if selected_primary != "ranking":
            diagnostic_specs.append((
                t("Ranking de contribución"),
                t("Quién aporta más a {metrica}", metrica=_label(schema,m).lower()),
                ranking(df, schema, m, d, controls["top_n"], controls["agg"]),
                t("No hay categorías suficientes."),
                "diagnostic_ranking",
            ))
        if available_dates and selected_primary != "period_compare":
            diagnostic_specs.append((
                t("Anterior vs. actual"),
                t("Qué grupos mejoraron o empeoraron en {metrica}", metrica=_label(schema,m).lower()),
                period_compare_bar(df, schema, m, d, controls["grain"], controls["agg"], controls["top_n"]),
                t("Se necesitan dos periodos comparables."),
                "diagnostic_period_compare",
            ))
        if diagnostic_specs:
            st.markdown(f'<div class="section-intro compact"><div><span class="eyebrow">{t("DIAGNÓSTICO")}</span><h2>{t("Qué está moviendo el resultado")}</h2></div></div>', unsafe_allow_html=True)
            cols = st.columns(min(2, len(diagnostic_specs)))
            for idx, (title, subtitle, fig, empty, key) in enumerate(diagnostic_specs[:2]):
                with cols[idx]:
                    _chart_card(title, subtitle, fig, empty, key=key)

    # Gráficos inteligentes: cada visual responde una pregunta distinta y solo
    # aparece si el Excel tiene la estructura necesaria.
    if m:
        smart_specs=smart_chart_questions(df,schema,m,d)
        used_smart={selected_kind} if selected_kind else set()
        used_smart.update({"ranking","period_compare"} if d else set())
        smart_specs=[spec for spec in smart_specs if spec[2] not in used_smart]
        rendered=[]
        for title,q,kind in smart_specs:
            if kind=="trend": fig=trend(df,schema,m,controls["grain"],controls["agg"],controls["comparison"])
            elif kind=="trend_dia": fig=trend(df,schema,m,"Día",controls["agg"],False)
            elif kind=="concentracion" and d: fig=concentracion(df,schema,m,d)
            elif kind=="period_compare" and d: fig=period_compare_bar(df,schema,m,d,controls["grain"],controls["agg"],controls["top_n"])
            elif kind=="ranking" and d: fig=ranking(df,schema,m,d,controls["top_n"],controls["agg"])
            elif kind=="donut" and d: fig=donut(df,schema,m,d,controls["top_n"])
            elif kind=="rangos": fig=rangos(df,schema,m)
            elif kind=="histogram": fig=histogram(df,schema,m)
            elif kind=="scatter":
                mm=metric_candidates(df,schema); fig=scatter(df,schema,mm[0],mm[1]) if len(mm)>=2 else None
            else: fig=None
            if fig is not None: rendered.append((title,q,fig,kind))
        if rendered:
            st.markdown(f'<div class="section-intro compact"><div><span class="eyebrow">{t("GRÁFICOS INTELIGENTES")}</span><h2>{t("Las preguntas que este Excel sí puede responder")}</h2></div></div>',unsafe_allow_html=True)
            cols=st.columns(2)
            for i,(title,q,fig,kind) in enumerate(rendered[:4]):
                with cols[i%2]: _chart_card(title,q,fig,key=f"smart_chart_{kind}_{i}",
                                            detalle=_detalle_de_grafico(df,schema,kind))


def _geo_section(df, schema, m):
    """Mapa e indicadores geográficos, cuando el Excel tiene ciudad, región,
    país o coordenadas utilizables."""
    st.markdown(f'<div class="section-intro compact"><div><span class="eyebrow">{t("INTELIGENCIA GEOGRÁFICA")}</span><h2>{t("Dónde se concentra el resultado")}</h2></div></div>', unsafe_allow_html=True)
    geo_summary = geographic_summary(df, schema, m)
    geo_meta = geo_summary.get("meta", {})
    geo_kpis = geo_summary.get("kpis", {})
    if geo_meta.get("mode") in {"coordinates", "city_geocoding", "region_geocoding", "country_geocoding", "embedded_text"} and geo_summary.get("table") is not None and not geo_summary.get("table").empty:
        g1, g2, g3, g4 = st.columns(4)
        g1.metric(t(
            "{lugares} ubicados",
            lugares=geo_meta.get('level','Ubicaciones'),
        ), miles(geo_kpis.get('cities', 0)))
        g2.metric(t("Ciudad líder"), geo_kpis.get("leader", "—"))
        g3.metric(t("Valor líder"), _fmt(geo_kpis.get("leader_value", 0)))
        g4.metric(t("Participación líder"), f"{geo_kpis.get('leader_share', 0):.1f}%")
        if geo_meta.get("mode") in {"city_geocoding", "region_geocoding", "country_geocoding", "embedded_text"}:
            unresolved = geo_meta.get("unresolved_places", 0) + geo_meta.get("ambiguous_places", 0)
            if unresolved:
                st.warning(t(
                    "{cantidad} ubicación(es) no pudieron confirmarse con suficiente confianza. No se "
                    "colocaron en el mapa para evitar errores geográficos.",
                    cantidad=unresolved,
                ))
        a, b = two_column(1.65, 1)
        with a:
            _chart_card(t("Mapa geográfico"), t(
                "El tamaño del punto representa el valor de la métrica seleccionada. Nivel: {nivel}.",
                nivel=geo_meta.get('level','Ubicación'),
            ), geo_summary_map(geo_summary), t(
                "No se pudieron construir ubicaciones suficientes.",
            ), insight=(t(
                "{lugar} concentra {parte}% del valor analizado.",
                lugar=geo_kpis.get('leader','La ciudad líder'),
                parte=f"{geo_kpis.get('leader_share',0):.1f}",
            ) if geo_kpis.get('leader') else None), explain=explain_chart(df, schema, "geo", m, geo_summary.get("meta",{}).get("dimension")), key="explain_geo_main")
        with b:
            table = geo_summary.get("table").copy()
            table["Participación"] = table["share_pct"].map(lambda x: f"{x:.1f}%")
            table["Valor"] = table["_geo_metric"].map(_fmt)
            table = table[["_geo_label", "Valor", "Participación"]].head(10)
            table.columns = [geo_meta.get("level","Ubicación"), "Valor", "Participación"]
            st.markdown(t("**Ranking geográfico**"))
            st.caption(t("Las ubicaciones con mayor contribución a la métrica seleccionada."))
            st.dataframe(table, width="stretch", hide_index=True)
    else:
        reason = geo_meta.get("reason", "No se detectó una ciudad, región o coordenadas utilizables.")
        st.info(t("No hay un análisis geográfico disponible todavía. {razon}", razon=reason))


def _relationships_and_detail_section(df, schema, m, d):
    """Relación entre métricas (dispersión + correlación) y la tabla de
    detalle por dimensión, cuando hay suficientes métricas/dimensión."""
    metrics = metric_candidates(df, schema)
    if len(metrics) >= 2:
        a, b = st.columns(2)
        with a:
            x = st.selectbox(t(
                "Eje X",
            ), metrics, index=0, format_func=lambda c: _label(schema,c), key="scatter_x")
            y_index = 1 if len(metrics) > 1 else 0
            y = st.selectbox(t(
                "Eje Y",
            ), metrics, index=y_index, format_func=lambda c: _label(schema,c), key="scatter_y")
            _chart_card(t("Relación entre métricas"), t(
                "{a} vs {b} · la línea muestra la tendencia general",
                a=_label(schema,x),
                b=_label(schema,y),
            ), scatter(df, schema, x, y), t("Se necesitan al menos dos métricas numéricas."), explain=t(
                "La gráfica compara {a} con {b}. Una nube más alineada con la tendencia indica mayor "
                "asociación; no implica causalidad.",
                a=_label(schema,x),
                b=_label(schema,y),
            ), key="explain_scatter")
        with b:
            _chart_card(t("Mapa de relaciones"), t(
                "1 = relación muy fuerte · 0 = poca relación · -1 = relación inversa",
            ), correlation(df, schema, metrics[:8]), t(
                "Se necesitan al menos tres métricas.",
            ), explain=explain_chart(df, schema, "correlation"), key="explain_correlation")

    if d and m:
        table = df.groupby(d)[m].agg(["sum", "mean", "count"])
        table = table.sort_values("sum", ascending=False).head(15).reset_index()
        table.columns = [_label(schema, d), "Total", "Promedio", "Registros"]
        # Cifras cortas («1.6 mil M»), no «1613564697.544».
        table["Total"] = table["Total"].map(_fmt)
        table["Promedio"] = table["Promedio"].map(_fmt)
        st.markdown(f'<div class="section-intro compact"><div><span class="eyebrow">{t("DETALLE")}</span><h2>{t("Tabla para tomar decisiones")}</h2></div></div>', unsafe_allow_html=True)
        st.dataframe(table, width="stretch", hide_index=True)


def render_dashboard(df, dashboard):
    schema = dashboard["schema"]
    ex = dashboard.get("executive", {})

    # ── La lectura del periodo (plantilla: conclusión, cifras, gráficos con su «qué dice»,
    # qué hacer). El detalle de antes (diagnóstico, desempeño, contexto) queda plegado debajo
    # y el explorador interactivo, al final: nada se perdió, solo dejó de ser lo primero.
    from ui import cache_datos as CD
    from core.sin_cruce import sin_actor
    from core.diagnostics import _fmt as _fmt_corto
    from ui.components import graficos_svg as G
    from ui.components import plantilla as P
    P.estilos()
    metrica = dashboard.get("primary_metric")
    clave = CD.firma(df, schema, metrica, None, None, "descripcion")
    L = CD.descripcion(clave, df, schema, dashboard)
    if L:
        st.markdown(P.conclusion(t("Descripción · todo el periodo"), L["titular"], L["texto"], L["estado"]),
                    unsafe_allow_html=True)
        st.markdown(P.cifras(L["cifras"]), unsafe_allow_html=True)
        if has_entity(df, schema):
            st.button(t("🔎 Ver un punto, asesor o código en concreto"), key="ir_seguimiento_desc",
                      on_click=ir_a, args=(VISTA_SEGUIMIENTO,))
        tarjetas = []
        if L["meses"]:
            tarjetas.append(P.tarjeta(t("Cómo evolucionó · {metrica} por mes", metrica=L['etiqueta']),
                                      G.columnas_meses(L["meses"], _fmt_corto), sub=t(
                                          "el mes a medias va en punto hueco",
                                      ),
                                      ancha=True, lectura=L["lectura_meses"]))
        if L["por_dim"]:
            pd_ = L["por_dim"]
            tarjetas.append(P.tarjeta(t(
                "Cómo se reparte · por {dimension}",
                dimension=pd_['dim'],
            ), G.barras_h(pd_["filas"]), sub=pd_["sub"],
                                      lectura=pd_["lectura"]))
        if L["por_que"]:
            tarjetas.append(P.tarjeta(t(
                "Por qué cambió",
            ), G.que_dice(L["por_que"]), sub=t("último mes completo contra el anterior")))
        if L["mezcla"]:
            tarjetas.append(P.tarjeta(t(
                "La mezcla · por {dimension}",
                dimension=L['mezcla']['dim'],
            ), G.dona(L["mezcla"]["filas"]),
                                      sub=t(
                                          "parte del periodo · cambio del último mes",
                                      ), lectura=L["mezcla"]["lectura"]))
        if L["concentracion"]:
            c = L["concentracion"]
            tarjetas.append(P.tarjeta(t(
                "De cuántos depende · {dimension}",
                dimension=c['dim'],
            ), G.pareto(c["puntos"], c["parte"]),
                                      sub=t(
                                          "los {cantidad} que movieron algo",
                                          cantidad=c['n'],
                                      ), lectura=c["lectura"]))
        if L["acciones"]:
            tarjetas.append(P.tarjeta(t("Qué hacer"), P.acciones(L["acciones"])))
        if L["revisar"]:
            tarjetas.append(P.tarjeta(t("Qué revisar"), P.items(L["revisar"]), sub=t("las alertas del análisis"), ancha=True))
        P.grilla(tarjetas)

    detalle = st.expander(t("📋 Detalle: diagnóstico, desempeño y cómo se leyó el archivo"),
                          key="dashboard_detalle", on_change="rerun")
    if detalle.open:
        with detalle:
            _detalle_dashboard(sin_actor(df), schema, dashboard, ex)

    # Estructura especial: Enero...Diciembre como columnas.
    # Se conserva la navegación original y se añade una lectura automática.
    wide = None if schema.get("dates") else wide_month_chart(df, schema)
    if wide is not None:
        wide_fig, wide_subtitle = wide
        _chart_card(
            t("Evolución mensual detectada"),
            wide_subtitle,
            wide_fig,
            t("Se detectaron columnas mensuales, pero no hay valores suficientes."),
            t(
                "El sistema identificó los meses en las columnas y los convirtió automáticamente en una "
                "lectura temporal.",
            ),
            key="wide_months_main",
        )

    explorar = st.expander(t("🔬 Explorar a fondo"), key="dashboard_explorar", on_change="rerun")
    if explorar.open:
        with explorar:
            _explorar(sin_actor(df), schema)


def _detalle_dashboard(df, schema, dashboard, ex):
    alerts = dashboard.get("alerts", [])
    insights = dashboard.get("insights", [])[:4]
    detail_tabs = named_tabs([t("📌 Diagnóstico"), t("🏆 Desempeño"), t("🗂️ Contexto y acción")])
    with detail_tabs["📌 Diagnóstico"]:
        if alerts or insights:
            urgentes = len([a for a in alerts[:5] if a.get("severity") == "Alta"])
            st.markdown(t("#### 🔔 Qué revisar primero")
                        + (t(" · {cantidad} de atención alta", cantidad=urgentes) if urgentes else ""))
            _hallazgos_panel(df, dashboard)
            st.divider()
        if dashboard.get("change_analysis"):
            st.markdown(t("#### 🔍 ¿Por qué cambió?"))
            _why_changed(df, dashboard)
            st.divider()
        if ex.get("positive") or ex.get("watch"):
            st.markdown(t("#### 📌 Señales positivas y puntos a vigilar"))
            _executive_signals(dashboard)
        if not (ex.get("positive") or ex.get("watch") or alerts or dashboard.get("change_analysis") or insights):
            st.info(t("No hay señales, alertas ni hallazgos suficientes con los datos visibles."))
    with detail_tabs["🏆 Desempeño"]:
        st.markdown(t("#### 🏆 Dónde está el mejor y peor resultado"))
        _performance_panel(df, dashboard)
        st.divider()
        st.markdown(t("#### 🔎 Profundizar en el resultado"))
        # dashboard.get("performance", {}) NO alcanza cuando la clave existe
        # pero su valor es None (analyze_performance() en core/performance.py
        # devuelve None explícitamente si no hay una dimensión categórica
        # válida para desglosar, p. ej. datos ya reducidos a una sola
        # categoría visible) — .get(clave, default) solo usa el default
        # cuando la clave falta, no cuando vale None, así que quedaba
        # ".get(...)" sobre None y tronaba con AttributeError. "or {}"
        # cubre ambos casos; es el mismo patrón que ya usa
        # performance_cfg más arriba en este archivo.
        _drilldown_panel(df, schema, dashboard.get("primary_metric"),
                         (dashboard.get("performance") or {}).get("dimension"))
    with detail_tabs["🗂️ Contexto y acción"]:
        st.caption(dashboard["summary"])
        st.markdown(t("#### 🗂️ Perfil del archivo y cómo se interpretó"))
        _profile_panel(df, dashboard)
        semantic = schema.get("semantic", {})
        interpretations = semantic.get("columns", [])
        if interpretations:
            st.markdown(t("Cómo interpretó el sistema cada columna"))
            rows = []
            for item in interpretations:
                concept = item.get("semantic_type", "unknown")
                from ui.labels import pretty_technical
                rows.append({"Columna original": item["column"], "Interpretación": pretty_technical(concept),
                             "Confianza": f'{item["confidence"]*100:.0f}%',
                             "Revisar": t("⚠ Sí") if item.get("ambiguous") else t("✓ No")})
            st.dataframe(rows, width="stretch", hide_index=True)
        st.divider()
        st.markdown(t("#### ✅ Qué conviene revisar"))
        _recommendations_panel(df, dashboard)


def _explorar(df, schema):
    st.caption(t("elige la cifra, la dimensión y el periodo: los gráficos se recalculan con los filtros"))
    controls = _visual_controls(df, schema)
    m, d = controls["metric"], controls["dimension"]
    # Última capa de seguridad: si por cualquier motivo (cambio de hoja,
    # estado viejo de otra sesión, etc.) la métrica o dimensión seleccionada
    # ya no existe en este dataframe, se descarta en vez de reventar más
    # abajo con un KeyError al intentar graficarla.
    if m is not None and m not in df.columns:
        m = None
    if d is not None and d not in df.columns:
        d = None

    # Hay evolución solo si la métrica tiene al menos dos periodos con dato en
    # el grano elegido. Antes bastaba con que existiera una columna de fecha,
    # y un corte mensual (todas las filas con la misma fecha) abría el panel
    # con una «línea» de un solo punto y una «Comparación temporal» vacía.
    available_dates = bool(schema.get("dates")) and m is not None and len(
        period_series(df, schema, m, controls["grain"], "Automático")) >= 2

    # ── Área de análisis: antes era una única sección larga (visión
    # general + comparación individual + diagnóstico + gráficos
    # inteligentes + geografía + relaciones + tabla de detalle) que se
    # desplazaba siempre entera. Se agrupa en pestañas — mismo patrón que
    # "Profundiza cuando lo necesites" arriba — para que solo una parte se
    # vea a la vez; el contenido y las funciones que lo generan no cambiaron.
    general, diagnostico, geografia, relaciones = st.tabs(
        [t("📊 Visión general"), t("🔍 Diagnóstico"), t("🌍 Geografía"), t("🔗 Relaciones y detalle")],
        key="dashboard_analisis", on_change="rerun")
    if general.open:
        with general:
            tipo = _primary_analysis_section(df, schema, controls, m, d, available_dates)
            st.session_state["dashboard_tipo"] = tipo
    if diagnostico.open:
        with diagnostico:
            tipo = st.session_state.get("dashboard_tipo")
            _diagnostic_and_smart_charts_section(df, schema, controls, m, d, available_dates, tipo)
    if geografia.open:
        with geografia:
            _geo_section(df, schema, m)
    if relaciones.open:
        with relaciones:
            _relationships_and_detail_section(df, schema, m, d)
