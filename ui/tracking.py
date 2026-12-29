"""Pestaña "Análisis Seguimiento": perfil consolidado por funcionario y por
supervisor, cruzando varios Excel de distinta estructura por ID/nombre.
"""
from __future__ import annotations

from core.idioma import idioma, t, tn

from core.diagnostics import miles
from datetime import datetime
import html

import pandas as pd
import streamlit as st
from ui.components.escena import cabecera
from ui.components.section import section_header

from core.tracking_engine import (
    export_consolidated,
    person_directory,
    person_profile,
    project_metric,
    supervisor_directory,
    team_roster,
)


def _confidence_badge(level: str) -> str:
    color = "green" if level == "alta" else "amber"
    etiqueta = t("Cruce por ID · alta confianza" if level == "alta" else "Cruce por nombre · revisar")
    return (f'<span style="font-size:10.5px;font-weight:800;color:var(--{color}-strong);'
            f'background:var(--{color}-soft);border-radius:999px;padding:3px 9px;">{etiqueta}</span>')


def _month_end(d: datetime) -> pd.Timestamp:
    ts = pd.Timestamp(d)
    return (ts + pd.offsets.MonthEnd(0))


def _download_consolidated_button(long_df: pd.DataFrame):
    data = export_consolidated(long_df)
    st.download_button(
        t("⬇️ Descargar historial consolidado"),
        data=data,
        file_name=f"historial_consolidado_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        width="stretch",
        key="tracking_download_consolidated",
    )
    st.caption(t("Guarda este archivo. La próxima vez que subas un Excel nuevo, súbelo junto con este consolidado "
                 "para seguir acumulando el historial — sin él, la herramienta no recuerda lo que ya se procesó."))


def _kpi(etiqueta, valor, estilo=""):
    return (f'<div class="kpi-card"><span class="kpi-label">{html.escape(etiqueta)}</span>'
            f'<div class="kpi-value"{estilo}>{html.escape(valor)}</div></div>')


def _render_metric_card(name: str, data: dict, target_date):
    timeline = data.get("timeline")
    has_series = timeline is not None and len(timeline) >= 2
    c1, c2, c3 = st.columns([1, 1, 1.4])
    c1.markdown(_kpi(t("{metrica} · último valor", metrica=name), miles(data["latest"])), unsafe_allow_html=True)
    c2.markdown(_kpi(t("{metrica} · promedio", metrica=name), miles(data["avg"])), unsafe_allow_html=True)

    if has_series:
        proj = project_metric(timeline, target_date)
        if proj["status"] == "ok":
            trend_word = {"creciente": t("↑ creciente"), "decreciente": t("↓ decreciente"), "estable": t("→ estable")}[proj["trend"]]
            confianza = t("alta" if proj["r2"] >= 0.7 else "media" if proj["r2"] >= 0.4 else
                          "baja — pocos puntos o comportamiento irregular")
            fecha = pd.Timestamp(target_date).strftime("%m/%d/%Y" if idioma() == "en" else "%d/%m/%Y")
            titulo = t("Proyección a {fecha}", fecha=fecha)
            nota = t("{tendencia} · confianza {confianza}", tendencia=trend_word, confianza=confianza)
            c3.markdown(
                f'<div class="kpi-card"><span class="kpi-label">{titulo}</span>'
                f'<div class="kpi-value" style="font-size:18px;">{miles(proj["projected"])}</div>'
                f'<div class="kpi-delta neutral">{nota}</div></div>',
                unsafe_allow_html=True,
            )
        else:
            nota = tn(proj["points"], "Insuficientes datos ({n} punto, se necesitan al menos 3)",
                      "Insuficientes datos ({n} puntos, se necesitan al menos 3)")
            c3.markdown(_kpi(t("Proyección"), nota, ' style="font-size:13px;color:var(--muted);"'),
                        unsafe_allow_html=True)
    else:
        c3.markdown(_kpi(t("Proyección"), t("Se necesita historial en más de un periodo"),
                         ' style="font-size:13px;color:var(--muted);"'), unsafe_allow_html=True)

    if has_series:
        periodo = t("Periodo")
        chart_df = timeline.rename(columns={"period": periodo, "_num": name}).set_index(periodo)
        st.line_chart(chart_df, width="stretch")


def _render_employee_view(long_df: pd.DataFrame):
    directory = person_directory(long_df)
    if directory.empty:
        st.info(t("No se detectaron personas identificables en los archivos procesados."))
        return

    labels = {row.person_key: f"{row.person_name} ({row.person_id})" if row.person_id else row.person_name for row in directory.itertuples()}
    low_conf = directory[directory["match_confidence"] != "alta"]
    if not low_conf.empty:
        st.warning(t('{n} persona(s) se identificaron solo por nombre (sin ID en ningún archivo) — el cruce entre archivos'
                       ' para ellas es menos confiable. Revísalas si algo se ve raro.',
                       n=len(low_conf)))

    selected_key = st.selectbox(
        t("Busca y selecciona un funcionario"),
        options=list(labels.keys()),
        format_func=lambda k: labels.get(k, k),
        key="tracking_person_select",
    )
    if not selected_key:
        return

    profile = person_profile(long_df, selected_key)
    if not profile:
        st.info(t("No se encontró información para esta persona."))
        return

    identity = profile["identity"]
    detalle = t("ID: {id} · Supervisor: {supervisor} · Fuentes: {fuentes}", id=identity["id"] or "—",
                supervisor=identity["supervisor"] or t("No detectado"), fuentes=", ".join(identity["sources"]) or "—")
    st.markdown(
        f'<div class="hero" style="border-bottom:none;padding-bottom:6px;">'
        f'<div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px;">'
        f'<div><h1 style="margin:0;">{identity["name"]}</h1>'
        f'<p style="margin:4px 0 0;">{html.escape(detalle)}</p></div>'
        f'{_confidence_badge(identity["match_confidence"])}'
        f'</div></div>',
        unsafe_allow_html=True,
    )

    target = st.date_input(t("Proyectar desempeño hasta"), value=_month_end(datetime.now()).date(), key="tracking_target_date")

    if profile["locations"]:
        st.markdown(section_header(t("Puestos, puntos de venta y ubicaciones"), eyebrow=t("COBERTURA"), compact=True),
                    unsafe_allow_html=True)
        for col, vals in profile["locations"].items():
            st.markdown(f'<div class="mini-list"><b>{col}</b> ({len(vals)}): {", ".join(vals)}</div>', unsafe_allow_html=True)
            st.write("")

    if profile["metrics"]:
        st.markdown(section_header(t("Indicadores y proyección"), eyebrow=t("DESEMPEÑO"), compact=True),
                    unsafe_allow_html=True)
        for name, data in profile["metrics"].items():
            _render_metric_card(name, data, target)
            st.write("")

    if profile["other"]:
        st.markdown(section_header(t("Otros datos encontrados"), eyebrow=t("CONTEXTO"), compact=True),
                    unsafe_allow_html=True)
        rows = [{"Campo": k, "Valores encontrados": ", ".join(v)} for k, v in profile["other"].items()]
        st.dataframe(pd.DataFrame(rows).rename(columns=t), width="stretch", hide_index=True)

    with st.expander(t("🗂️ Ver todos los registros originales de esta persona"), expanded=False):
        raw = profile["raw"][["source_file", "source_sheet", "period", "column", "value"]].copy()
        raw["value"] = raw["value"].astype(str)
        raw = raw.rename(columns={"source_file": "Archivo", "source_sheet": "Hoja", "period": "Periodo", "column": "Campo", "value": "Valor"})
        st.dataframe(raw.rename(columns=t), width="stretch", hide_index=True)


def _render_supervisor_view(long_df: pd.DataFrame):
    supervisors = supervisor_directory(long_df)
    if not supervisors:
        st.info(t("No se detectó ninguna columna de supervisor en los archivos procesados."))
        return

    selected_sup = st.selectbox(t("Busca y selecciona un supervisor"), options=supervisors, key="tracking_supervisor_select")
    if not selected_sup:
        return

    roster = team_roster(long_df, selected_sup)
    if roster.empty:
        st.info(t("No se encontraron funcionarios a cargo de este supervisor."))
        return

    titulo = tn(len(roster), "{supervisor} · {n} funcionario a cargo", "{supervisor} · {n} funcionarios a cargo",
                supervisor=selected_sup)
    st.markdown(section_header(titulo, eyebrow=t("EQUIPO"), compact=True), unsafe_allow_html=True)
    table = roster[["person_name", "person_id", "sources", "match_confidence"]].rename(
        columns={"person_name": "Nombre", "person_id": "ID", "sources": "Aparece en", "match_confidence": "Confianza del cruce"}
    )
    table["Aparece en"] = table["Aparece en"].apply(lambda x: ", ".join(x) if isinstance(x, list) else x)
    table["Confianza del cruce"] = table["Confianza del cruce"].map(t)
    st.dataframe(table.rename(columns=t), width="stretch", hide_index=True)

    st.markdown(section_header(t("Perfil de un funcionario del equipo"), eyebrow=t("DETALLE"), compact=True),
                    unsafe_allow_html=True)
    labels = {row.person_key: f"{row.person_name} ({row.person_id})" if row.person_id else row.person_name for row in roster.itertuples()}
    pick = st.selectbox(t("Selecciona a quién revisar"), options=list(labels), format_func=labels.__getitem__,
                        key="tracking_supervisor_pick_person")
    if pick:
        profile = person_profile(long_df, pick)
        if profile:
            identity = profile["identity"]
            st.markdown(f'**{identity["name"]}** · ID {identity["id"] or "—"}')
            target = st.date_input(t("Proyectar hasta"), value=_month_end(datetime.now()).date(), key="tracking_supervisor_target_date")
            for name, data in profile["metrics"].items():
                _render_metric_card(name, data, target)
                st.write("")


def render_tracking(long_df: pd.DataFrame):
    cabecera(t("Seguimiento y proyección por funcionario"), t("Varios archivos de seguimiento combinados en una sola historia."),
             ceja=t("Seguimiento consolidado"), icono="📍", clave="cab_tracking",
             respaldo_html=(f'<div class="section-intro"><div><span class="eyebrow">{t("ANÁLISIS SEGUIMIENTO")}</span>'
                            f'<h2>{t("Seguimiento y proyección por funcionario")}</h2></div></div>'))
    if long_df is None or long_df.empty:
        st.info(t("Sube uno o más Excel en la sección \"📍 Análisis de seguimiento\" de la barra lateral para empezar."))
        return

    n_people = long_df["person_key"].nunique()
    n_sources = long_df["source_file"].nunique()
    c1, c2 = st.columns(2)
    c1.markdown(_kpi(t("Funcionarios detectados"), miles(n_people)), unsafe_allow_html=True)
    c2.markdown(_kpi(t("Archivos combinados"), miles(n_sources)), unsafe_allow_html=True)
    st.write("")
    _download_consolidated_button(long_df)
    st.divider()

    tabs = st.tabs([t("👤 Empleado"), t("🧑‍💼 Supervisor")])
    with tabs[0]:
        _render_employee_view(long_df)
    with tabs[1]:
        _render_supervisor_view(long_df)
