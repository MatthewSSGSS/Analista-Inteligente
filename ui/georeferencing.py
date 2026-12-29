from __future__ import annotations

from core.idioma import t

from core.idioma import en_idioma, idioma

from core.diagnostics import miles
import html
import re
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from ui.components.escena import cabecera

from core.geo_engine import geographic_summary
from ui.components.colores import tenir_figura
from visualization.charts import PRIMARY, metric_candidates, dimension_candidates, _label, _compact_number, chart_text_color
from visualization.charts import formato_globito, globito_px
from ui.components.charts import chart_card
from ui.components.section import banner_header
from core import territorio as T
from core import territorio_plan as P
from visualization import mapa_territorial as M


def _fmt(v):
    if pd.isna(v):
        return "—"
    try:
        v = float(v)
    except Exception:
        return str(v)
    if abs(v) >= 1_000_000_000:
        return f"{v/1_000_000_000:.1f} mil M"
    if abs(v) >= 1_000_000:
        return f"{v/1_000_000:.1f}M"
    if abs(v) >= 1_000:
        return f"{v/1_000:.1f}K"
    return miles(v)


def _safe_name(v):
    if pd.isna(v) or str(v).strip() == "":
        return "Sin dato"
    return str(v).strip()


def _person_column(df: pd.DataFrame, schema: dict):
    """Find a usable person/agent label without assuming a fixed workbook layout."""
    full = schema.get("full_name") if isinstance(schema.get("full_name"), dict) else {}
    col = full.get("column") if full else None
    if col and col in df.columns:
        return col
    # Prefer semantic employee/customer/name fields.
    for item in schema.get("semantic", {}).get("columns", []):
        if item.get("column") not in df.columns:
            continue
        if item.get("semantic_type") in {"employee", "customer", "person", "name"}:
            return item.get("column")
    aliases = {"nombre completo", "nombre", "nombres", "name", "agente", "asesor", "vendedor", "empleado", "cliente"}
    normalized = {re.sub(r"[^a-z0-9]+", "", str(c).casefold()): c for c in df.columns}
    for alias in aliases:
        key = re.sub(r"[^a-z0-9]+", "", alias.casefold())
        if key in normalized:
            return normalized[key]
    return None


def _performance_class(series: pd.Series) -> pd.Series:
    """Classify locations into high/medium/low value bands for the map."""
    if series.empty:
        return pd.Series(dtype=str)
    q1, q2 = series.quantile([0.33, 0.67]).tolist()
    if q1 == q2:
        return pd.Series([t("Nivel alto") if v >= q2 else t("Nivel bajo") for v in series], index=series.index)
    return series.map(lambda v: t("Nivel alto") if v >= q2 else (t("Nivel medio") if v >= q1 else t("Nivel bajo")))


def _map_figure(summary: dict, metric: str | None):
    table = summary.get("table")
    if table is None or table.empty:
        return None
    x = table.copy()
    for c in ("_geo_lat", "_geo_lon", "_geo_metric", "share_pct"):
        if c in x.columns:
            x[c] = pd.to_numeric(x[c], errors="coerce")
    x = x.dropna(subset=["_geo_lat", "_geo_lon"]).copy()
    if x.empty:
        return None

    x["_geo_metric"] = x["_geo_metric"].fillna(0).clip(lower=0)
    x["share_pct"] = x["share_pct"].fillna(0)
    x["_geo_label"] = x["_geo_label"].astype(str)

    # Small, precise points. The metric controls only a modest size range so a
    # large city/value can never cover half the map. Color communicates the
    # relative level at a glance: high / medium / low.
    if len(x) == 1:
        x["marker_size"] = 8
    else:
        ranks = x["_geo_metric"].rank(method="average", pct=True)
        x["marker_size"] = (5 + ranks * 6).clip(5, 11)
    x["nivel"] = _performance_class(x["_geo_metric"])
    x = x.sort_values("_geo_metric", ascending=False).reset_index(drop=True)

    # Labels are intentionally sparse; every point still exposes its complete
    # context on hover/click.
    x["label"] = ""
    n_labels = min(6, len(x))
    x.loc[:n_labels - 1, "label"] = x.loc[:n_labels - 1, "_geo_label"]

    center_lat = float(x["_geo_lat"].mean())
    center_lon = float(x["_geo_lon"].mean())
    lat_span = max(float(x["_geo_lat"].max() - x["_geo_lat"].min()), 0.15)
    lon_span = max(float(x["_geo_lon"].max() - x["_geo_lon"].min()), 0.15)
    span = max(lat_span, lon_span)
    zoom = 5.2
    if span < 0.5: zoom = 10.5
    elif span < 1.2: zoom = 9.0
    elif span < 3: zoom = 7.0
    elif span < 7: zoom = 5.5
    elif span < 15: zoom = 4.0
    else: zoom = 2.7

    if -5.5 <= center_lat <= 13.5 and -80.5 <= center_lon <= -66:
        center_lat, center_lon = 4.57, -74.30
        if span < 1.2: zoom = 7.2
        elif span < 4: zoom = 5.8
        else: zoom = 4.4

    x["_valor_hover"] = x["_geo_metric"].map(formato_globito(summary.get("schema", {}), metric))
    hover = (
        "<b>%{customdata[0]}</b><br>"
        + (_label(summary.get("schema", {}), metric) if metric else t("Registros"))
        + ": <b>%{customdata[4]}</b><br>"
        f'{t("Participación")}: <b>%{{customdata[2]:.1f}}%</b><br>'
        f'{t("Nivel")}: <b>%{{customdata[3]}}</b><br>'
        f'Lat: %{{lat:.5f}} · Lon: %{{lon:.5f}}<extra>{t("Haz clic para ver el detalle")}</extra>'
    )

    # Azul por TAMAÑO, no verde/amarillo/rojo: en el resto de la app ese
    # trío es el semáforo (subió / estable / bajó) y aquí significaba «vende
    # mucho / poco». Una misma zona salía roja aquí y verde en el semáforo.
    color_map = {t("Nivel alto"): PRIMARY, t("Nivel medio"): "#818CF8", t("Nivel bajo"): "#C7D2FE"}
    fig = px.scatter_map(
        x, lat="_geo_lat", lon="_geo_lon", size="marker_size", size_max=11,
        text="label", color="nivel",
        custom_data=["_geo_label", "_geo_metric", "share_pct", "nivel", "_valor_hover"],
        color_discrete_map=color_map,
        category_orders={"nivel": list(color_map)},
        zoom=zoom, center={"lat": center_lat, "lon": center_lon},
        map_style="open-street-map",
    )
    fig.update_traces(
        marker=dict(opacity=0.92),
        hovertemplate=hover,
        textposition="top center",
        textfont=dict(size=10, color="#1A2233"),
    )
    fig.update_layout(
        height=590, margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, Segoe UI, sans-serif", color="#1A2233"),
        dragmode="pan", clickmode="event+select",
        legend=dict(orientation="h", yanchor="bottom", y=0.01, xanchor="left", x=0.01,
                    bgcolor="#FFFFFF", bordercolor="#344153", borderwidth=1,
                    font=dict(size=10, color="#1A2233")),
    )
    return fig


def _map_figure_3d(summary: dict, metric: str | None, schema: dict):
    """Mapa 3D estilo deck.gl: columnas que se elevan según el valor de cada
    ubicación. Usa un degradado frío→caliente (no solo tonos de rojo) para
    que se entienda de un vistazo qué punto es mejor y cuál es peor, con
    una leyenda visible debajo del mapa. No requiere API key de Mapbox (usa
    tiles de Carto, gratis). El clic-para-detalle sigue viviendo en el mapa
    clásico porque pydeck no ofrece ese mismo evento de selección en
    Streamlit todavía.
    """
    import pydeck as pdk

    table = summary.get("table")
    if table is None or table.empty:
        return None, None
    x = table.copy()
    for c in ("_geo_lat", "_geo_lon", "_geo_metric", "share_pct"):
        if c in x.columns:
            x[c] = pd.to_numeric(x[c], errors="coerce")
    x = x.dropna(subset=["_geo_lat", "_geo_lon"]).copy()
    if x.empty:
        return None, None

    x["_geo_metric"] = x["_geo_metric"].fillna(0).clip(lower=0)
    x["_geo_label"] = x["_geo_label"].astype(str)
    min_val = float(x["_geo_metric"].min())
    max_val = float(x["_geo_metric"].max()) or 1.0

    # Degradado frío → caliente, en tonos neón vívidos (no colores apagados)
    # para que el mapa se sienta con más energía: cian brillante para lo
    # más bajo, ámbar en medio, rojo intenso para lo más alto.
    _LOW = (0, 224, 209)    # cian neón
    _MID = (255, 176, 32)   # ámbar vívido
    _HIGH = (255, 23, 68)   # rojo intenso (más vívido que el rojo de marca plano)

    def _color(v):
        span = (max_val - min_val) or 1.0
        ratio = min(max(((v - min_val) / span), 0.0), 1.0)
        if ratio < 0.5:
            t = ratio / 0.5
            r = int(_LOW[0] + (_MID[0] - _LOW[0]) * t)
            g = int(_LOW[1] + (_MID[1] - _LOW[1]) * t)
            b = int(_LOW[2] + (_MID[2] - _LOW[2]) * t)
        else:
            t = (ratio - 0.5) / 0.5
            r = int(_MID[0] + (_HIGH[0] - _MID[0]) * t)
            g = int(_MID[1] + (_HIGH[1] - _MID[1]) * t)
            b = int(_MID[2] + (_HIGH[2] - _MID[2]) * t)
        return [r, g, b, 225]

    x["color"] = x["_geo_metric"].apply(_color)
    x["glow_color"] = x["_geo_metric"].apply(lambda v: _color(v)[:3] + [70])
    x["glow_color_soft"] = x["_geo_metric"].apply(lambda v: _color(v)[:3] + [30])
    # La altura de cada columna es relativa al máximo, para que el mapa se
    # vea proporcionado sin importar la magnitud real de los números.
    x["elevation"] = (x["_geo_metric"] / max_val * 40000).clip(lower=500)
    base_radius = max(1200, 22000 / max(len(x), 1))
    x["halo_radius_1"] = base_radius * 2.6
    x["halo_radius_2"] = base_radius * 1.6
    metric_label = _label(schema, metric) if metric else "Registros"

    center_lat, center_lon = float(x["_geo_lat"].mean()), float(x["_geo_lon"].mean())
    lat_span = max(float(x["_geo_lat"].max() - x["_geo_lat"].min()), 0.15)
    lon_span = max(float(x["_geo_lon"].max() - x["_geo_lon"].min()), 0.15)
    span = max(lat_span, lon_span)
    zoom = 9.5
    if span >= 15: zoom = 3.2
    elif span >= 7: zoom = 4.3
    elif span >= 3: zoom = 5.8
    elif span >= 1.2: zoom = 7.2
    elif span >= 0.5: zoom = 8.5
    if -5.5 <= center_lat <= 13.5 and -80.5 <= center_lon <= -66:
        center_lat, center_lon = 4.57, -74.30
        zoom = 6.6 if span >= 3 else 7.8

    records = x.to_dict("records")

    # Dos capas de "halo" apiladas (una más ancha y tenue, otra más chica y
    # concentrada) debajo de cada columna — simulan el resplandor/glow que
    # una sola capa plana no logra, dándole ese aire "futurista" real.
    halo_outer = pdk.Layer(
        "ScatterplotLayer", data=records, get_position="[_geo_lon, _geo_lat]",
        get_radius="halo_radius_1", get_fill_color="glow_color_soft",
        stroked=False, filled=True, pickable=False,
    )
    halo_inner = pdk.Layer(
        "ScatterplotLayer", data=records, get_position="[_geo_lon, _geo_lat]",
        get_radius="halo_radius_2", get_fill_color="glow_color",
        stroked=False, filled=True, pickable=False,
    )
    layer = pdk.Layer(
        "ColumnLayer",
        data=records,
        get_position="[_geo_lon, _geo_lat]",
        get_elevation="elevation",
        elevation_scale=1,
        radius=base_radius,
        disk_resolution=6,  # columnas hexagonales: se ve más "data-viz", menos genérico
        get_fill_color="color",
        pickable=True,
        auto_highlight=True,
        highlight_color=[255, 255, 255, 160],
        material={"ambient": 0.4, "diffuse": 0.55, "shininess": 45, "specularColor": [255, 255, 255]},
    )
    view_state = pdk.ViewState(latitude=center_lat, longitude=center_lon, zoom=zoom, pitch=55, bearing=18)
    tooltip = {
        "html": "<b>{_geo_label}</b><br/>" + metric_label + ": <b>{_geo_metric}</b>",
        "style": {"backgroundColor": "#171c29", "color": "#ffffff", "fontSize": "12px", "borderRadius": "8px", "padding": "8px 10px"},
    }
    # Mapa base oscuro (con calles/nombres visibles) para que el resplandor
    # de las columnas contraste de verdad — un mapa demasiado claro apaga el
    # efecto "glow"; uno completamente negro sin ninguna referencia se
    # sentía plano. CARTO_DARK es el punto medio: oscuro y con contexto.
    try:
        deck = pdk.Deck(
            layers=[halo_outer, halo_inner, layer], initial_view_state=view_state,
            map_style=pdk.map_styles.CARTO_DARK, map_provider="carto", tooltip=tooltip,
        )
    except Exception:
        try:
            deck = pdk.Deck(layers=[halo_outer, halo_inner, layer], initial_view_state=view_state, map_style="dark", map_provider="carto", tooltip=tooltip)
        except Exception:
            deck = pdk.Deck(layers=[layer], initial_view_state=view_state, tooltip=tooltip)

    legend = {
        "metric_label": metric_label,
        "min_label": _fmt(min_val),
        "max_label": _fmt(max_val),
        "low": _LOW, "mid": _MID, "high": _HIGH,
    }
    return deck, legend


def _selection_label(event, labels):
    """Recover the clicked map label even when Plotly split points into color traces."""
    try:
        selection = event.selection
    except Exception:
        try:
            selection = event.get("selection", {})
        except Exception:
            selection = {}

    # Preferred path: Streamlit/Plotly exposes selected points with customdata.
    try:
        points = selection.points
    except Exception:
        try:
            points = selection.get("points", [])
        except Exception:
            points = []
    for point in points or []:
        try:
            custom = point.customdata
        except Exception:
            try:
                custom = point.get("customdata")
            except Exception:
                custom = None
        if custom is not None:
            if isinstance(custom, (list, tuple)) and custom:
                return str(custom[0])
            if hasattr(custom, "__len__") and not isinstance(custom, str) and len(custom):
                return str(custom[0])
            return str(custom)

    # Fallback for older Streamlit event shapes. With multiple color traces, a
    # raw point index is only safe when there is one trace, so use it cautiously.
    try:
        indices = selection.point_indices
    except Exception:
        try:
            indices = selection.get("point_indices", [])
        except Exception:
            indices = []
    if indices:
        try:
            idx = int(indices[0])
            return labels.iloc[idx] if 0 <= idx < len(labels) else None
        except Exception:
            return None
    return None


def _geo_card(title, subtitle, fig, key):
    chart_card(title, subtitle, fig, key=key, badge_text=t("Datos de la zona"))


def _geo_semantic(schema, col):
    return next((x.get("semantic_type", "") for x in schema.get("semantic", {}).get("columns", []) if x.get("column") == col), "")


def _geo_business_dimension(rows, schema, person_col=None):
    sem_priority = {"product": 0, "category": 1, "channel": 2, "brand": 3, "segment": 4}
    candidates = []
    for item in schema.get("semantic", {}).get("columns", []):
        c, t = item.get("column"), item.get("semantic_type", "")
        if c in rows.columns and c != person_col and t in sem_priority:
            nun = rows[c].dropna().astype(str).str.strip().replace("", pd.NA).dropna().nunique()
            if 1 < nun <= 30:
                candidates.append((sem_priority[t], c))
    if candidates:
        return sorted(candidates)[0][1]
    for c in schema.get("categorical", []):
        if c in rows.columns and c != person_col and not str(c).startswith("__"):
            nun = rows[c].dropna().astype(str).str.strip().replace("", pd.NA).dropna().nunique()
            if 1 < nun <= 20:
                return c
    return None


def _detail_panel(enriched: pd.DataFrame, summary: dict, label: str, schema: dict, metric: str | None):
    if not label:
        return
    meta = summary.get("meta", {})
    label_col = meta.get("city_column") or meta.get("dimension")
    geo_label = enriched.get("_geo_label", pd.Series(index=enriched.index, dtype=str)).astype(str).str.strip()
    if label_col and label_col in enriched.columns:
        mask = enriched[label_col].astype(str).str.strip().eq(str(label).strip()) | geo_label.eq(str(label).strip())
    else:
        mask = geo_label.eq(str(label).strip())
    rows = enriched[mask & (enriched["_geo_status"] == "ok")].copy()
    if rows.empty:
        st.info(t("No encontramos registros asociados a ese punto."))
        return

    st.markdown(f"### 📍 {label}")
    person_col = _person_column(rows, schema)
    metric_value = None
    if metric and metric in rows.columns:
        vals = pd.to_numeric(rows[metric], errors="coerce").dropna()
        sem = _geo_semantic(schema, metric)
        additive = sem in {"revenue", "profit", "cost", "quantity", "discount", "tax"}
        metric_value = float(vals.sum()) if additive else float(vals.mean()) if len(vals) else None

    # KPI row: answer the questions users actually need first.
    c1, c2, c3, c4 = st.columns(4)
    c1.metric(t("Registros"), miles(len(rows)))
    c2.metric(_label(schema, metric) if metric else t(
        "Valor",
    ), _fmt(metric_value) if metric_value is not None else "—")
    c3.metric(t(
        "Personas / agentes",
    ), miles(rows[person_col].nunique()) if person_col and person_col in rows.columns else "—")

    # Benchmark against the other geographic groups.
    benchmark = None
    zone_total = metric_value
    if metric and metric in enriched.columns:
        valid = enriched[enriched["_geo_status"] == "ok"].copy()
        valid["_geo_metric"] = pd.to_numeric(valid[metric], errors="coerce").fillna(0)
        by_zone = valid.groupby("_geo_label")["_geo_metric"].sum().sort_values(ascending=False)
        others = by_zone.drop(index=label, errors="ignore")
        if len(others):
            benchmark = float(others.mean())
    if benchmark is not None and zone_total is not None:
        diff_pct = ((zone_total - benchmark) / abs(benchmark) * 100) if benchmark else None
        c4.metric(t(
            "Vs. otras zonas",
        ), _fmt(zone_total - benchmark), f"{diff_pct:+.1f}%" if diff_pct is not None else "—")
    else:
        c4.metric(t("Vs. otras zonas"), "—")

    formato = formato_globito(schema, metric)

    # 1) Zone vs benchmark: grouped bars answer "¿le fue mejor o peor?".
    if metric and metric in enriched.columns:
        valid = enriched[enriched["_geo_status"] == "ok"].copy()
        valid["_geo_metric"] = pd.to_numeric(valid[metric], errors="coerce").fillna(0)
        by_zone = valid.groupby("_geo_label", as_index=False)["_geo_metric"].sum().sort_values("_geo_metric", ascending=False)
        others = by_zone.loc[by_zone["_geo_label"].astype(str) != str(label), "_geo_metric"]
        if not others.empty:
            other_avg = float(others.mean())
            comp = pd.DataFrame({"Referencia": [str(label), t(
                "Promedio otras zonas",
            )], "Valor": [float(zone_total or 0), other_avg]})
            fig = px.bar(comp, x="Referencia", y="Valor", color="Referencia", text_auto=".3s",
                         color_discrete_sequence=[PRIMARY, "#7D8794"])
            globito_px(fig, "y", formato)
            fig.update_layout(height=320, margin=dict(l=10,r=10,t=10,b=10), showlegend=False,
                              paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color=chart_text_color()))
            fig.update_yaxes(title=_label(schema, metric), showgrid=True, gridcolor="rgba(96,112,132,.16)")
            # Visual comparativo: barras limpias y colores semánticos.
            fig.update_traces(marker_line_width=0)
            _geo_card(t(
                "Zona vs. promedio de otras zonas",
            ), t(
                "¿{zona} está por encima o por debajo del resto?",
                zona=label,
            ), fig, "geo_zone_benchmark_v45")

            # Participación: responde cuánto pesa realmente la zona dentro del total.
            zone_abs = float(zone_total or 0)
            other_total = float(others.sum())
            if zone_abs + other_total > 0:
                share_df = pd.DataFrame({"Parte": [str(label), t(
                    "Resto de zonas",
                )], "Valor": [zone_abs, other_total]})
                share_fig = go.Figure(go.Pie(
                    labels=share_df["Parte"], values=share_df["Valor"], hole=.72,
                    marker=dict(colors=[PRIMARY, "#94A3B8"], line=dict(color="#FFFFFF", width=2)),
                    textinfo="percent",
                    customdata=[[formato(v)] for v in share_df["Valor"]],
                    hovertemplate=(f'<b>%{{label}}</b><br>{t("Valor")}: %{{customdata[0]}}<br>'
                                   f'{t("Participación")}: %{{percent}}<extra></extra>'),
                ))
                share_fig.add_annotation(text=t(
                    "<b>{parte}%</b><br><span style='font-size:10px'>participación</span>",
                    parte=f"{zone_abs/(zone_abs+other_total)*100:.1f}",
                ),
                                          x=.5,y=.5,showarrow=False,font=dict(size=17,color=chart_text_color()))
                share_fig.update_layout(height=300, margin=dict(l=10,r=10,t=8,b=8), showlegend=True,
                                        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                                        font=dict(color=chart_text_color()), legend=dict(orientation="h",y=-.05,x=.1))
                _geo_card(t(
                    "Peso de la zona",
                ), t(
                    "Qué porcentaje del resultado total representa {zona}",
                    zona=label,
                ), share_fig, "geo_zone_share_v45")

    # 2) Evolution of the selected zone.
    date_cols = [c for c in schema.get("dates", []) if c in rows.columns]
    if metric and metric in rows.columns and date_cols:
        d = date_cols[0]
        tmp = rows[[d, metric]].copy()
        tmp[d] = pd.to_datetime(tmp[d], errors="coerce")
        tmp[metric] = pd.to_numeric(tmp[metric], errors="coerce")
        tmp = tmp.dropna().sort_values(d)
        if not tmp.empty:
            tmp["_period"] = tmp[d].dt.to_period("M").dt.start_time
            sem = _geo_semantic(schema, metric)
            if sem in {"revenue", "profit", "cost", "quantity", "discount", "tax"}:
                trend_df = tmp.groupby("_period", as_index=False)[metric].sum()
            else:
                trend_df = tmp.groupby("_period", as_index=False)[metric].mean()
            if len(trend_df) >= 2:
                fig = go.Figure(go.Scatter(x=trend_df["_period"], y=trend_df[metric], mode="lines+markers",
                    line=dict(color=PRIMARY, width=3, shape="spline"), marker=dict(size=7),
                    customdata=[[formato(v)] for v in trend_df[metric]],
                    hovertemplate=("%{x|%b %Y}<br>" + _label(schema, metric)
                                   + ": <b>%{customdata[0]}</b><extra></extra>")))
                fig.update_layout(height=320, margin=dict(l=10,r=10,t=10,b=10), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color=chart_text_color()))
                fig.update_yaxes(showgrid=True, gridcolor="rgba(96,112,132,.16)"); fig.update_xaxes(showgrid=False)
                _geo_card(t(
                    "Evolución de la zona",
                ), t(
                    "Cómo se comportó {metrica} en {zona}",
                    metrica=_label(schema, metric).lower(),
                    zona=label,
                ), fig, "geo_zone_trend_v45")

    # 3) Agent/person ranking inside the selected zone.
    if person_col and person_col in rows.columns and metric and metric in rows.columns:
        agents = rows[[person_col, metric]].copy()
        agents[person_col] = agents[person_col].map(_safe_name)
        agents[metric] = pd.to_numeric(agents[metric], errors="coerce")
        agents = agents.dropna(subset=[metric])
        sem = _geo_semantic(schema, metric)
        agg = agents.groupby(person_col)[metric].sum() if sem in {"revenue", "profit", "cost", "quantity", "discount", "tax"} else agents.groupby(person_col)[metric].mean()
        agent_df = agg.sort_values(ascending=False).head(12).reset_index()
        if not agent_df.empty:
            agent_df["nivel"] = agent_df[metric].apply(lambda v: t(
                "Sobre promedio zona",
            ) if v >= float(agg.mean()) else t(
                "Bajo promedio zona",
            ))
            fig = px.bar(agent_df.sort_values(metric), x=metric, y=person_col, orientation="h", color="nivel", text_auto=".3s",
                         color_discrete_map={"Sobre promedio zona": PRIMARY, "Bajo promedio zona": "#94A3B8"})
            globito_px(fig, "x", formato)
            fig.update_traces(marker_line_width=0)
            fig.update_layout(height=max(360, 35*len(agent_df)+100), margin=dict(l=10,r=35,t=10,b=10),
                              paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color=chart_text_color()),
                              legend=dict(orientation="h", y=1.05, x=0))
            fig.update_xaxes(title=_label(schema, metric), showgrid=True, gridcolor="rgba(96,112,132,.16)"); fig.update_yaxes(title=None)
            _geo_card(t(
                "Rendimiento de agentes",
            ), t(
                "Quién está por encima o por debajo del promedio de la zona · {zona}",
                zona=label,
            ), fig, "geo_agents_v45")

    # 4) Product/category mix: useful for understanding what is driving the zone.
    dim_col = _geo_business_dimension(rows, schema, person_col)
    if dim_col:
        z = rows[[dim_col] + ([metric] if metric and metric in rows.columns else [])].copy()
        z[dim_col] = z[dim_col].fillna("Sin dato").astype(str).str.strip().replace("", "Sin dato")
        if metric and metric in z.columns:
            z[metric] = pd.to_numeric(z[metric], errors="coerce")
            z = z.dropna(subset=[metric])
            sem = _geo_semantic(schema, metric)
            agg = z.groupby(dim_col)[metric].sum() if sem in {"revenue", "profit", "cost", "quantity", "discount", "tax"} else z.groupby(dim_col)[metric].mean()
            mix = agg.sort_values(ascending=False).head(10).reset_index()
            val_col = metric
        else:
            mix = z[dim_col].value_counts().head(10).rename("Registros").reset_index()
            mix.columns = [dim_col, "Registros"]
            val_col = "Registros"
        if not mix.empty:
            fig = px.bar(mix.sort_values(val_col), x=val_col, y=dim_col, orientation="h", text_auto=".3s")
            globito_px(fig, "x", miles if val_col == "Registros" else formato)
            fig.update_traces(marker_color=PRIMARY, marker_line_width=0)
            fig.update_layout(height=max(340, 34*len(mix)+100), margin=dict(l=10,r=35,t=10,b=10), showlegend=False,
                              paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color=chart_text_color()))
            fig.update_xaxes(title=_label(schema, val_col) if val_col in rows.columns else t(
                "Registros",
            ), showgrid=True, gridcolor="rgba(96,112,132,.16)"); fig.update_yaxes(title=None)
            _geo_card(t(
                "Qué mueve la zona: {dimension}",
                dimension=_label(schema, dim_col),
            ), t(
                "Top elementos que explican el resultado de {zona}",
                zona=label,
            ), fig, "geo_zone_mix_v45")

    # Keep the raw detail available, but place it after the analytical visuals.
    with st.expander(t("Ver registros de la zona"), expanded=False):
        display_cols = [c for c in rows.columns if not str(c).startswith("_geo_") and not str(c).startswith("__")]
        st.dataframe(rows[display_cols].head(100), width="stretch", hide_index=True)
        if len(rows) > 100:
            st.caption(t(
                "Mostrando 100 de {cantidad} registros de esta ubicación.",
                cantidad=miles(len(rows)),
            ))


def _render_generico(df: pd.DataFrame, schema: dict):
    """El mapa de respaldo, para lugares que no son municipios ni coordenadas
    de Colombia (países, ciudades de otros países): KPIs compactos, mapa a
    todo el ancho, detalle y comparación de dos zonas."""
    st.caption(t("Los lugares de este archivo no son de Colombia: se muestra el mapa general. El color dice el tamaño (azul más intenso = más alto). Haz clic en un punto para ver su información."))

    # ── Controles compactos: métrica y estilo de mapa en la misma fila,
    # para que no le resten protagonismo al mapa con dos filas completas.
    ctrl1, ctrl2 = st.columns([2, 1])
    with ctrl1:
        metrics = metric_candidates(df, schema)
        metric = st.selectbox(
            t("Métrica del mapa"),
            [None] + metrics,
            format_func=lambda x: t("Número de registros") if x is None else _label(schema, x),
            key="geo_metric_selector_v43",
        )
    with ctrl2:
        map_mode = st.radio(
            t("Estilo de mapa"), ["🗺️ Clásico", "🌐 3D"], horizontal=True,
            key="geo_map_mode_v60", format_func=t,
            help=t(
                "El mapa 3D es más vistoso; el clásico permite hacer clic en un punto para ver su detalle "
                "completo abajo.",
            ),
        )

    summary = geographic_summary(df, schema, metric)
    summary["schema"] = schema
    meta = summary.get("meta", {})
    table = summary.get("table")
    if table is None or table.empty:
        reason = meta.get("reason", "No se detectaron coordenadas, ciudad, región o país utilizables.")
        st.info(t("No hay ubicaciones suficientes para construir el mapa. {razon}", razon=t(reason)))
        return

    enriched = summary.get("data", pd.DataFrame())
    labels = table.sort_values("_geo_metric", ascending=False).reset_index(drop=True)["_geo_label"].astype(str)

    # ── KPIs geográficos compactos: contexto rápido antes de entrar al mapa,
    # sin gráficos ni tarjetas grandes que compitan con él.
    k1, k2, k3, k4 = st.columns(4)
    k1.metric(t("Ubicaciones"), miles(len(table)))
    k2.metric(t("Ubicación líder"), str(table.iloc[0]["_geo_label"]))
    k3.metric(t("Valor líder"), _fmt(table.iloc[0]["_geo_metric"]))
    k4.metric(t(
        "Puntos sin resolver",
    ), miles(sum(meta.get(k, 0) for k in ('unresolved_places','ambiguous_places'))))

    # Cuando la ciudad no venía en su propia columna sino dentro de un texto,
    # hay que decirlo: el usuario tiene que poder juzgar si le creemos bien.
    if meta.get("mode") == "embedded_text":
        detalle = [t(
            "se leyó la ubicación dentro de la columna \"{columna}\"",
            columna=meta.get("source_column"),
        )]
        if meta.get("approximate_places"):
            detalle.append(t(
                "{cantidad} nombre(s) se reconocieron pese a estar mal escritos",
                cantidad=meta['approximate_places'],
            ))
        if meta.get("department_only_places"):
            detalle.append(t(
                "{cantidad} solo llegaron al departamento",
                cantidad=meta['department_only_places'],
            ))
        st.caption("📍 " + " · ".join(detalle) + ".")
        sin_resolver = meta.get("unresolved_examples") or []
        if sin_resolver:
            with st.expander(t(
                "Ver {cantidad} valor(es) donde no se reconoció ningún lugar",
                cantidad=meta.get('unresolved_places', 0),
            )):
                st.write(", ".join(str(v) for v in sin_resolver))
                st.caption(t(
                    "No se ubicaron en el mapa. Si alguno es un municipio real, escribirlo completo en el "
                    "archivo basta para que aparezca.",
                ))

    # ── Mapa: el elemento principal, a todo el ancho disponible ─────────────
    if map_mode == "🌐 3D":
        try:
            deck, legend = _map_figure_3d(summary, metric, schema)
        except Exception as exc:
            deck, legend = None, None
            st.warning(t("No se pudo construir el mapa 3D ({error}); mostrando el mapa clásico.", error=exc))
            map_mode = "🗺️ Clásico"
        if deck is not None:
            st.pydeck_chart(deck, width="stretch", height=560)
            if legend:
                low, mid, high = legend["low"], legend["mid"], legend["high"]
                grad = f"rgb{low}, rgb{mid}, rgb{high}"
                st.markdown(
                    f'''<div style="display:flex;align-items:center;gap:10px;margin-top:8px;padding:10px 14px;
                    background:var(--panel-2);border:1px solid var(--line);border-radius:10px;font-size:12px;color:var(--muted)">
                    <span style="font-weight:700;color:var(--text)">{legend["metric_label"]}:</span>
                    <span>{legend["min_label"]}</span>
                    <div style="flex:1;height:10px;border-radius:999px;background:linear-gradient(90deg,{grad})"></div>
                    <span>{legend["max_label"]}</span>
                    <span style="color:var(--muted);margin-left:6px;">← menor &nbsp;&nbsp; mayor →</span>
                    </div>''',
                    unsafe_allow_html=True,
                )
            st.caption(t(
                "Arrastra para rotar, rueda del mouse para acercar/alejar. Para ver el detalle de una "
                "zona, cambia a \"🗺️ Clásico\" y haz clic sobre el punto.",
            ))

    fig = None
    if map_mode == "🗺️ Clásico":
        fig = _map_figure(summary, metric)
        if fig is None:
            st.info(t("No se pudo construir el mapa con las ubicaciones disponibles."))
            return

    selected = st.session_state.get("geo_selected_location_v43")
    if selected and selected not in set(labels):
        st.session_state.geo_selected_location_v43 = None
        selected = None

    if fig is not None:
        event = st.plotly_chart(
            tenir_figura(fig),
            width="stretch",
            config={"displayModeBar": True, "scrollZoom": True, "displaylogo": False},
            key="geo_interactive_map_v43",
            on_select="rerun",
            selection_mode=["points"],
        )
        clicked = _selection_label(event, labels)
        if clicked:
            st.session_state.geo_selected_location_v43 = str(clicked)
            selected = str(clicked)

    # ── Comparación de dos zonas: herramienta secundaria y opcional — se
    # deja colapsada por defecto para que el mapa siga siendo lo primero
    # que se ve, sin renunciar a la funcionalidad.
    if len(labels) >= 2 and metric and metric in table.columns:
        with st.expander(t("⚔️ Comparar dos zonas"), expanded=False):
            z1, z2 = st.columns(2)
            with z1:
                zone_a = st.selectbox(t("Zona A"), labels.tolist(), key="geo_zone_a_v52")
            with z2:
                zone_b_options = [x for x in labels.tolist() if x != zone_a] or labels.tolist()
                zone_b = st.selectbox(t("Zona B"), zone_b_options, key="geo_zone_b_v52")
            va = float(table.loc[table["_geo_label"].astype(str).eq(str(zone_a)), "_geo_metric"].iloc[0])
            vb = float(table.loc[table["_geo_label"].astype(str).eq(str(zone_b)), "_geo_metric"].iloc[0])
            delta = va - vb
            pct = (delta / abs(vb) * 100) if vb else None
            a,b,c = st.columns(3)
            a.metric(str(zone_a), _fmt(va))
            b.metric(str(zone_b), _fmt(vb))
            c.metric(t("Diferencia A vs B"), _fmt(delta), f"{pct:+.1f}%" if pct is not None else None)
            comp = pd.DataFrame({"Zona": [str(zone_a), str(zone_b)], "Valor": [va, vb]})
            fig_cmp = px.bar(comp, x="Zona", y="Valor", color="Zona", text_auto=".3s", color_discrete_sequence=[PRIMARY, "#818CF8"])
            fig_cmp.update_layout(height=330, margin=dict(l=10,r=10,t=10,b=20), showlegend=False, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color=chart_text_color()))
            fig_cmp.update_yaxes(title=_label(schema, metric), showgrid=True, gridcolor="rgba(96,112,132,.16)")
            _geo_card(t(
                "Comparación directa de zonas",
            ), t(
                "¿Cuál de las dos zonas tiene mejor resultado en {metrica}?",
                metrica=_label(schema, metric).lower(),
            ), fig_cmp, "geo_zone_compare_v52")

    if selected:
        _detail_panel(enriched, summary, selected, schema, metric)
    else:
        st.info(t(
            "Selecciona un punto del mapa para ver sus datos, indicadores, categorías relacionadas y "
            "registros.",
        ))


# ── Mapa territorial compacto (Colombia) ──────────────────────────────────
# El mismo mapa de la consola de Análisis Territorial (visualization/
# mapa_territorial), sobre los datos y filtros del panel: mismo semáforo,
# mismo corte del mes a medias, misma ficha al pasar el cursor, mismos pines
# del plan. Lo de fondo (capas, presentación, agentes, descargas) queda en la
# consola, a un clic.

_CONTEO = "__conteo__"


def _esc(v) -> str:
    return html.escape(str(v))


@st.cache_data(show_spinner=False, max_entries=6, ttl=1800)
def _ubicar(df: pd.DataFrame, schema: dict):
    return T.ubicar(df, schema)


@st.cache_data(show_spinner=False, max_entries=6, ttl=1800)
def _plan(lengua, ub, metrica, calculo, fecha_col, z, dims, etiquetas, agente, cuenta, meta_col=None):
    with en_idioma(lengua):
        return P.plan(ub, metrica, calculo, fecha_col, z, list(dims), etiquetas,
                      agente=agente, cuenta=cuenta, meta_col=meta_col)


def _calculo(df, schema, metrica) -> str:
    if metrica is None:
        return "Conteo"
    try:
        from core.explorador import calculo_automatico
        return calculo_automatico(df, schema, metrica)
    except Exception:
        return "Suma"


def _columna_meta(df, schema, metrica):
    if metrica is None:
        return None
    try:
        from core.performance import columna_meta
        meta = columna_meta(df, schema, metrica)
        return meta if meta in df.columns else None
    except Exception:
        return None


def _abrir_consola(workbook, sheet, metrica, color, zona: dict | None = None) -> None:
    """Lleva el mismo archivo, hoja, métrica y color a la consola de Análisis Territorial."""
    st.session_state["territorial_workbook"] = workbook
    st.session_state["territorial_sheet"] = sheet
    st.session_state["territorial_metrica"] = metrica if metrica is not None else _CONTEO
    st.session_state["territorial_color"] = color
    if zona:
        st.session_state["territorial_zona_sel"] = zona
    else:
        st.session_state.pop("territorial_zona_sel", None)
    st.session_state.analysis_mode = "territorial"


def _zona_elegida(evento) -> dict | None:
    seleccion = getattr(evento, "selection", None)
    if seleccion is None and isinstance(evento, dict):
        seleccion = evento.get("selection")
    try:
        objetos = (seleccion.get("objects") if seleccion else None) or {}
    except Exception:
        return None
    for capa in ("jugadas_pin", "rutas", "mpios", "zonas", "deptos"):
        elegido = (objetos.get(capa) or [None])[0]
        if elegido:
            props = elegido.get("properties", elegido)
            return {"zona": str(props.get("zona")), "nivel": props.get("nivel") or ("departamento" if capa == "deptos" else "municipio"),
                    "nombre": props.get("nombre", ""), "valor": props.get("valor_txt", ""), "var": props.get("var_txt", ""),
                    "plan": props.get("plan_tit", "")}
    return None


_ETIQUETA_REGION = {"Caribe": (10.0, -74.6), "Andina": (6.6, -74.4), "Pacífica": (2.6, -77.9),
                    "Orinoquía": (4.4, -70.6), "Amazonía": (-0.8, -71.6), "Insular": (12.2, -80.6)}
_COLOR_REGION = {"Caribe": "#0EA5E9", "Andina": "#7C3AED", "Pacífica": "#0D9488", "Orinoquía": "#D97706",
                 "Amazonía": "#16A34A", "Insular": "#DB2777"}


def _render_regiones(df: pd.DataFrame, schema: dict, info: dict) -> None:
    """Mapa por REGIÓN NATURAL (Caribe, Andina, Pacífica…): cada departamento
    pintado con el valor de su región. Antes estos archivos caían en el mapa
    general, que decía «no son de Colombia» y ubicaba «Caribe» como un punto."""
    from core.diagnostics import _fmt
    col = info["columna"]
    metricas = [m for m in metric_candidates(df, schema) if m in df.columns]
    c1, c2 = st.columns([2, 1])
    with c1:
        metrica = st.selectbox(t("Métrica del mapa"), metricas + [None], key="geo_reg_metrica",
                               format_func=lambda x: t(
                                   "Número de registros",
                               ) if x is None else _label(schema, x))
    calculo = _calculo(df, schema, metrica)
    with c2:
        st.markdown(t(
            "<div class=\"chart-reading\" style=\"margin-top:28px\">Por región natural, desde la columna "
            "<b>{columna}</b></div>",
            columna=_esc(col),
        ), unsafe_allow_html=True)

    region = df[col].astype(str).str.strip().map(info["mapa"])
    datos = df.assign(_region=region)
    ubicados = datos[datos["_region"].notna()]
    if metrica is None:
        por_region = ubicados.groupby("_region").size().astype(float)
    else:
        valores = pd.to_numeric(ubicados[metrica], errors="coerce")
        g = valores.groupby(ubicados["_region"])
        por_region = (g.mean() if calculo == "Promedio" else g.sum()).dropna()
    if por_region.empty:
        st.info(t("Ninguna región natural tiene datos con los filtros actuales."))
        return
    por_region = por_region.sort_values(ascending=False)
    total = float(por_region.sum()) or 1.0
    etiqueta = t("Registros") if metrica is None else _label(schema, metrica)

    # Variación del último mes contra el anterior, si hay fechas.
    variacion = {}
    fecha_col = next((c for c in schema.get("dates", []) if c in df.columns), None)
    if fecha_col and metrica is not None:
        meses = pd.to_datetime(ubicados[fecha_col], errors="coerce").dt.to_period("M")
        tabla = pd.to_numeric(ubicados[metrica], errors="coerce").groupby([ubicados["_region"], meses]).sum().unstack()
        if tabla.shape[1] >= 2:
            a, b = tabla.columns[-2], tabla.columns[-1]
            for r in tabla.index:
                if pd.notna(tabla.at[r, a]) and tabla.at[r, a]:
                    variacion[r] = (tabla.at[r, b] - tabla.at[r, a]) / abs(tabla.at[r, a]) * 100

    sin = datos["_region"].isna().sum()
    k = st.columns(4)
    k[0].metric(t("Regiones con datos"), t("{cantidad} de 6", cantidad=len(por_region)))
    k[1].metric(t("Región líder"), por_region.index[0])
    k[2].metric(t(
        "{metrica} de la líder",
        metrica=etiqueta,
    ), _fmt(por_region.iloc[0]), t(
        "{parte}% del total",
        parte=f"{por_region.iloc[0] / total * 100:.0f}",
    ),
                delta_color="off")
    k[3].metric(t(
        "Registros sin región",
    ), miles(sin), ", ".join(info["sin_ubicar"][:3]) or None, delta_color="off")

    # Mapa: cada departamento con el valor de su región.
    filas = []
    for r, codigos in T.REGIONES_NATURALES.items():
        for cod in codigos:
            filas.append({"cod": cod, "region": r, "valor": float(por_region.get(r, float("nan")))})
    mapa = pd.DataFrame(filas)
    deptos = T.departamentos().set_index("cod_dpto")["departamento"]
    mapa["depto"] = mapa["cod"].map(deptos)
    con = mapa["valor"].notna()
    texto = chart_text_color()
    fig = go.Figure()
    fig.add_trace(go.Choropleth(
        geojson=T.departamentos_geojson(), featureidkey="properties.cod_dpto",
        locations=mapa.loc[~con, "cod"], z=[0] * int((~con).sum()), showscale=False,
        colorscale=[[0, "rgba(148,163,184,.18)"], [1, "rgba(148,163,184,.18)"]],
        marker_line_color="rgba(148,163,184,.55)", marker_line_width=0.6,
        hovertext=[t("<b>{departamento}</b><br>Región {region}: sin datos", departamento=d, region=r) for d, r in zip(mapa.loc[~con, "depto"], mapa.loc[~con, "region"])],
        hoverinfo="text"))
    fig.add_trace(go.Choropleth(
        geojson=T.departamentos_geojson(), featureidkey="properties.cod_dpto",
        locations=mapa.loc[con, "cod"], z=mapa.loc[con, "valor"],
        colorscale=[[0, "#C7D2FE"], [0.5, PRIMARY], [1, "#1E1B4B"]],
        marker_line_color="rgba(255,255,255,.75)", marker_line_width=0.8,
        showscale=False,  # la lista de la derecha ya dice la cifra de cada región
        hovertext=[t("<b>Región {region}</b><br>{departamento}<br>{metrica} de la región: {valor}",
                     region=r, departamento=d, metrica=etiqueta, valor=_fmt(v))
                   for r, d, v in zip(mapa.loc[con, "region"], mapa.loc[con, "depto"], mapa.loc[con, "valor"])],
        hoverinfo="text"))
    # El nombre y la cifra de cada región en un punto fijo de su zona (el
    # centro de sus departamentos dejaba «Andina» encima de «Orinoquía»).
    for r, v in por_region.items():
        lat, lon = _ETIQUETA_REGION[r]
        fig.add_trace(go.Scattergeo(lat=[lat], lon=[lon], mode="text", text=[f"<b>{r}</b><br>{_fmt(v)}"],
                                    textfont=dict(size=13, color="#ffffff"), hoverinfo="skip", showlegend=False))
    fig.update_geos(fitbounds="locations", visible=False, bgcolor="rgba(0,0,0,0)")
    fig.update_layout(height=620, margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor="rgba(0,0,0,0)",
                      font=dict(color=texto), dragmode=False)
    izq, der = st.columns([1.6, 1])
    with izq:
        chart_card(t("Mapa por región natural"),
                   t("Cada departamento lleva el color de su región · {metrica} {calculo} por región",
                     metrica=etiqueta, calculo=t("promedio" if calculo == "Promedio" else "total")),
                   fig, key="geo_regiones_mapa", visual_type=t(
                       "MAPA",
                   ), badge_text=t(
                       "{cantidad} regiones",
                       cantidad=len(por_region),
                   ))
    with der:
        st.markdown('<div class="geo-reg-lista">' + "".join(
            f'<div class="geo-reg"><i style="background:{_COLOR_REGION.get(r, "#64748b")}"></i>'
            f'<div><b>{_esc(r)}</b><small>{t("{cantidad} departamentos", cantidad=len(T.REGIONES_NATURALES[r]))}</small>'
            f'<div class="geo-reg-barra"><span style="width:{v / por_region.iloc[0] * 100:.0f}%;'
            f'background:{_COLOR_REGION.get(r, "#64748b")}"></span></div></div>'
            f'<div class="geo-reg-cifra"><b>{_fmt(v)}</b><small>{v / total * 100:.1f}%'
            + (f' · <em class="{"pos" if variacion[r] >= 0 else "neg"}">{variacion[r]:+.1f}%</em>' if r in variacion else "")
            + '</small></div></div>' for r, v in por_region.items()) + "</div>", unsafe_allow_html=True)
        if info["sin_ubicar"]:
            st.caption(t(
                "Sin región natural en el mapa: {nombres}. Son nombres propios del archivo (no una región del "
                "país), así que no se ubican para no inventar.",
                nombres=", ".join(info["sin_ubicar"]),
            ))
    st.markdown("""<style>
.geo-reg-lista{display:flex;flex-direction:column;gap:10px;margin-top:6px}
.geo-reg{display:grid;grid-template-columns:12px 1fr auto;gap:12px;align-items:center;padding:12px 14px;border-radius:14px;
  background:var(--panel);border:1px solid var(--line);box-shadow:var(--shadow-sm);animation:fadeUp .4s ease both}
.geo-reg>i{width:12px;height:38px;border-radius:6px}
.geo-reg b{font-size:14px;color:var(--text)}
.geo-reg small{display:block;font-size:11.5px;color:var(--muted)}
.geo-reg-barra{height:6px;border-radius:999px;background:var(--panel-2);margin-top:6px;overflow:hidden}
.geo-reg-barra span{display:block;height:100%;border-radius:999px}
.geo-reg-cifra{text-align:right}
.geo-reg-cifra em{font-style:normal;font-weight:700}
.geo-reg-cifra em.pos{color:var(--green-strong)}
.geo-reg-cifra em.neg{color:var(--red)}
</style>""", unsafe_allow_html=True)


def render_georeferencing(df: pd.DataFrame, schema: dict, workbook: dict | None = None, sheet: str | None = None):
    """Mapa del panel: el mapa territorial sobre los datos filtrados, con un
    clic a la consola completa. Si los lugares no son de Colombia, el mapa general."""
    from ui.components import plantilla as PL
    from ui.components import graficos_svg as G
    PL.estilos()
    # La conclusión va arriba aunque dependa del mapa, que se calcula abajo.
    hueco_conclusion = st.empty()

    def _cabecera_clasica():
        with hueco_conclusion.container():
            cabecera(t("Georreferenciación"), t("Mapa interactivo: dónde está pasando cada cosa y qué hacer."),
                     ceja=t("Mapa"), icono="🗺️", clave="cab_geo",
                     respaldo_html=banner_header(t("Georreferenciación"), t("Mapa interactivo · dónde está pasando cada cosa "
                                                 "y qué hacer."), "ciudad_red.jpg"))
    try:
        ub, meta = _ubicar(df, schema)
    except Exception:
        ub, meta = None, {"ubicadas": 0}
    if ub is None or not meta.get("ubicadas") or not meta.get("en_colombia", True):
        # Antes del mapa general: ¿son regiones naturales de Colombia?
        regiones = T.regiones_naturales(df, schema)
        _cabecera_clasica()
        if regiones:
            _render_regiones(df, schema, regiones)
        else:
            _render_generico(df, schema)
        return
    st.markdown("<style>" + M.CSS_MAPA + "</style>", unsafe_allow_html=True)

    metricas = [m for m in metric_candidates(df, schema) if m in df.columns]
    fecha_col = next((c for c in schema.get("dates", []) if c in df.columns), None)
    meses = T.meses_disponibles(ub[ub["_t_ok"]], fecha_col)

    acciones = st.container(key="geo_acciones", horizontal=True, gap="small", vertical_alignment="center")
    ajustes = acciones.popover(t("⚙️ Ajustar el mapa"))
    c1 = c2 = c3 = ajustes
    c4 = acciones
    with c1:
        metrica = st.selectbox(t("Métrica del mapa"), metricas + [None], key="geo_t_metrica",
                               format_func=lambda x: t(
                                   "Número de registros",
                               ) if x is None else _label(schema, x))
    calculo = _calculo(df, schema, metrica)
    meta_col = _columna_meta(df, schema, metrica)
    solo_departamento = meta["origen"] == "departamento"
    por_municipio = not solo_departamento
    with c2:
        colores = (
            (["variacion"] if len(meses) >= 2 else []) + (["meta"] if meta_col else []) + ["volumen"]  # idioma: no
        ) \
            + (["penetracion"] if calculo in {"Suma", "Conteo"} else [])
        color = st.selectbox(t("Color según"), colores, key="geo_t_color", format_func=lambda valor: t(M.COLORES[valor]))
    with c3:
        en_3d = st.toggle("3D", key="geo_t_3d", help=t(
            "Levanta cada zona como una columna: altura = volumen.",
        ))

    metrica_label = t("Registros") if metrica is None else _label(schema, metrica)
    zm = T.zonas(ub, metrica, calculo, "municipio", fecha_col, None, meta_col) if por_municipio else {"tabla": pd.DataFrame(), "n": 0}
    zd = T.zonas(ub, metrica, calculo, "departamento", fecha_col, None, meta_col)
    z = zd if solo_departamento else zm
    if z["tabla"].empty:
        _cabecera_clasica()
        _render_generico(df, schema)
        return
    crecer = T.donde_crecer(zm) if por_municipio else {}
    cob = T.cobertura(zm) if por_municipio else {}

    dims = [d for d in dimension_candidates(df, schema) if d in df.columns][:5]
    etiquetas = {d: _label(schema, d) for d in dims}
    dims_neg = [d for d in dims if d != meta.get("columna")
                and not re.search(r"depart|municip|ciudad|latit|longit|coord", str(d), re.I)]
    columnas_texto = [c for c in df.columns if c not in set(metricas) | set(schema.get("dates", []))]
    agente = P.columna_agente(df, columnas_texto)
    cuenta = P.columna_cuenta(df, columnas_texto, excluir=(agente,))
    dims_plan = dims_neg + ([agente] if agente and agente not in dims_neg else [])
    pl = _plan(idioma(), ub, metrica, calculo, fecha_col, z, tuple(dims_plan), etiquetas, agente, cuenta, meta_col)

    with c4:
        if workbook is not None:
            st.button(t(
                "🗺️ Abrir la consola completa →",
            ), type="primary", width="stretch", key="geo_t_consola",
                      on_click=_abrir_consola, args=(workbook, sheet, metrica, color),
                      help=t(
                          "Análisis Territorial: todas las capas, modo presentación, plan por agente y "
                          "descargas.",
                      ))

    L = T.lectura_mapa(z, pl, crecer, metrica_label)
    hueco_conclusion.markdown(PL.conclusion(t(
        "Georreferenciación · {metrica} · {cuando}",
        metrica=metrica_label,
        cuando=L['cuando'],
    ), L["titular"],
                                            L["texto"], L["estado"]), unsafe_allow_html=True)
    cobertura = t(
        "📍 Ubicados <b>{ubicadas} de {total}</b> registros con los filtros del panel · "
        "el mismo mapa y los mismos cálculos de Análisis Territorial.",
        ubicadas=miles(meta["ubicadas"]), total=miles(meta["total"]),
    )
    st.markdown(f'<div class="terr-estado">{cobertura}</div>', unsafe_allow_html=True)
    st.markdown(M.hud(z, T.serie_total(ub, metrica, calculo, fecha_col), metrica_label, cob), unsafe_allow_html=True)

    oscuro = st.session_state.get("theme_mode") == "dark"
    if solo_departamento:
        capas_on = {"deptos": True, "jugadas": True, "etiquetas": True}
    else:
        capas_on = {"mpios": not en_3d, "columnas": en_3d, "jugadas": True, "rutas": True, "etiquetas": True}
    deck, leyendas = M.construir_mapa(capas_on, zm["tabla"], zd["tabla"], pd.DataFrame(), pd.DataFrame(), crecer, color,
                                      "Rojo intenso", "Oscuro" if oscuro else "Claro", 1.0, 8.0, metrica_label, plan=pl)
    etiqueta = (t(
        "Todo el periodo · {inicio} – {fin}",
        inicio=T.etiqueta_mes(meses[0], True),
        fin=T.etiqueta_mes(meses[-1], True),
    )
                if meses else t("Todos los registros"))
    st.markdown(M.cabecera_mapa(metrica_label, color, z, etiqueta, capas_on, pl), unsafe_allow_html=True)
    if deck is None:
        st.info(t("No se pudo construir el mapa con las ubicaciones disponibles."))
        return
    evento = st.pydeck_chart(deck, height=680, width="stretch", on_select="rerun",
                             selection_mode="single-object", key="geo_t_deck")
    capa_ley = "deptos" if solo_departamento else ("columnas" if en_3d else "mpios")  # idioma: no
    st.markdown(M.leyenda_linea(leyendas.get(capa_ley, [])), unsafe_allow_html=True)

    # Clic en una zona: lo esencial y el atajo a su ficha completa en la consola.
    elegida = _zona_elegida(evento)
    if elegida:
        partes = [x for x in (elegida["valor"], elegida["var"], elegida["plan"]) if x]
        a, b = st.columns([4, 1.4])
        with a:
            st.markdown(f'<div class="terr-jugada estable" style="margin-top:10px"><h4>📍 {_esc(elegida["nombre"])}</h4>'
                        f'<p class="que">{" · ".join(_esc(x) for x in partes)}</p></div>', unsafe_allow_html=True)
        with b:
            st.write("")
            if workbook is not None:
                st.button(t("Abrir su ficha en la consola →"), width="stretch", key="geo_t_ficha",
                          on_click=_abrir_consola, args=(workbook, sheet, metrica, color,
                                                         {"zona": elegida["zona"], "nivel": elegida["nivel"]}))

    # Debajo del mapa, la plantilla de lectura: las jugadas (los números de los pines), las zonas que más
    # pesan y dónde crecer.
    tarjetas = []
    if L["acciones"]:
        tarjetas.append(PL.tarjeta(t("Qué hacer · las jugadas del plan"), PL.acciones(L["acciones"]),
                                   sub=t(
                                       "los números de los pines del mapa, en orden de lo que valen",
                                   ), ancha=True))
    if L["zonas"]:
        tarjetas.append(PL.tarjeta(t("Las zonas que más pesan"), G.barras_h(L["zonas"]),
                                   sub=t(
                                       "participación sobre las {cantidad} zonas · cambio de {mes}",
                                       cantidad=miles(z['n']),
                                       mes=L['cuando'],
                                   )))
    if L["crecer"]:
        tarjetas.append(PL.tarjeta(t("Dónde crecer"), PL.items(L["crecer"]),
                                   sub=t(
                                       "rezagados y municipios sin presencia, con lo que valdría cerrar la"
                                       " mitad de la brecha",
                                   )))
    PL.grilla(tarjetas)
    if (pl or {}).get("jugadas"):
        st.caption(t(
            "El plan completo ({cantidad} jugadas, plan por agente y dónde abrir), el modo presentación y "
            "las descargas en Excel y HTML están en la consola de Análisis Territorial.",
            cantidad=len(pl['jugadas']),
        ))
