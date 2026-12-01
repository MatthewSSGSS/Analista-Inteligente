"""«📍 Cómo vamos»: el informe del día, sobre la base que esté abierta.

Todo el cálculo vive en core/como_vamos.py; aquí se elige qué mirar y se
muestra. Funciona con un archivo (si trae su meta en una columna) y con
varios unidos (`core/consolidar.py`: la meta viene de su propio archivo, al
grano en que se fijó). Recibe la tabla YA filtrada por la barra lateral; a
las metas se les aplican los mismos filtros, y si un filtro no se puede
aplicar a la meta (producto, cuando la meta es por asesor) se dice en vez de
comparar contra la meta completa.
"""
from __future__ import annotations

import html

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import como_vamos as CV
from core.consolidar import HOJA_BASE, metas_para
from core.diagnostics import _fmt
from core.explorador import columna_fecha
from core.performance import META_RE, columna_meta
from ui.components.cards import kpi_card
from ui.components.descarga import preparar_y_descargar
from ui.components.escena import cabecera
from ui.components.section import section_header
from visualization.charts import en_espanol, metric_candidates

_CSS = """<style>
.cv-dice{background:var(--panel);border:1px solid var(--line);border-left:5px solid var(--vista,var(--teal));
  border-radius:14px;padding:12px 18px 6px;margin:6px 0 14px;box-shadow:0 2px 10px rgba(15,23,42,.04)}
.cv-dice-t{font-size:10.5px;font-weight:800;letter-spacing:.09em;text-transform:uppercase;color:var(--muted);margin-bottom:4px}
.cv-dice ul{margin:0 0 6px 18px;padding:0}
.cv-dice li{font-size:13.5px;line-height:1.55 !important;color:var(--text);margin-bottom:5px}
.cv-nota{font-size:12.5px;color:var(--muted);margin:-4px 0 10px}
</style>"""


def _md(texto: str) -> str:
    partes = html.escape(str(texto)).split("**")
    return "".join(f"<b>{p}</b>" if i % 2 else p for i, p in enumerate(partes))


def _que_dice(frases: list[str], titulo: str = "Qué dice") -> None:
    if frases:
        st.markdown(f'<div class="cv-dice"><div class="cv-dice-t">{html.escape(titulo)}</div><ul>'
                    + "".join(f"<li>{_md(f)}</li>" for f in frases) + "</ul></div>", unsafe_allow_html=True)


def _pct(v):
    return None if v is None or pd.isna(v) else float(v) * 100


def _metricas(df: pd.DataFrame, schema: dict) -> list:
    salida = []
    for m in metric_candidates(df, schema):
        nombre = str(m)
        if META_RE.search(nombre.lower()) or "%" in nombre or "cumpl" in nombre.lower():
            continue
        salida.append(m)
    return salida


def _dims(df: pd.DataFrame, schema: dict, metas: pd.DataFrame | None) -> list:
    """Las columnas por las que tiene sentido ver el avance: primero las de la meta, de lo general a lo detallado."""
    fechas = set(schema.get("dates", []))
    candidatas = [c for c in df.columns if c in set(schema.get("categorical", [])) | set(schema.get("ids", []))
                  | set(schema.get("geography", [])) and c not in fechas]
    candidatas = [c for c in candidatas if 2 <= df[c].nunique(dropna=True) <= 400]
    con_meta = [c for c in candidatas if metas is not None and c in metas.columns]
    otras = [c for c in candidatas if c not in con_meta]
    return sorted(con_meta, key=lambda c: df[c].nunique()) + sorted(otras, key=lambda c: df[c].nunique())


def _origen_metas(df, schema, metrica, fecha, workbook, sheet, filtros, dim=None):
    """(metas ya recortadas, de dónde vienen, aviso)."""
    res = (workbook or {}).get("consolidado")
    if res and sheet == HOJA_BASE:
        metas, serie = metas_para(res, metrica, dim)
        if metas is not None:
            recortadas, sin = CV.recortar_metas(metas, filtros)
            if sin:
                return None, None, (f"La meta está fijada por {', '.join(f'«{c}»' for c in serie['claves']) or 'total'}: "
                                    f"no se puede recortar por {', '.join(f'«{c}»' for c in sin)}, así que con ese filtro "
                                    "se muestra lo real sin meta.")
            return recortadas, f"meta de «{serie['tabla']}» ({serie['como']})", None
    meta_col = columna_meta(df, schema, metrica) if metrica != CV.CONTEO else None
    if meta_col:
        dims = [c for c in df.columns if c in set(schema.get("categorical", [])) | set(schema.get("ids", []))]
        metas, como = CV.metas_de_tabla(df, fecha, meta_col, dims)
        if metas is not None:
            return metas, como, None
    return None, None, None


def _grafico(serie: pd.DataFrame, metrica: str, c: dict):
    if serie is None or serie.empty:
        return None
    fig = go.Figure()
    nombres = {"actual": f"{c['mes'].strftime('%m/%Y')} (este mes)", "anterior": "Mes anterior",
               "meta": "Por dónde debería ir la meta"}
    estilos = {"actual": dict(color="#0F766E", width=3.5), "anterior": dict(color="#94A3B8", width=2, dash="dot"),
               "meta": dict(color="#F59E0B", width=2, dash="dash")}
    for s in ("meta", "anterior", "actual"):
        x = serie[serie["serie"] == s]
        if x.empty:
            continue
        modo = "lines+markers" if (s == "actual" and len(x) <= 2) else "lines"
        fig.add_trace(go.Scatter(x=x["dia"], y=x["acumulado"], name=nombres[s], mode=modo, line=estilos[s],
                                 marker=dict(size=11, color=estilos[s]["color"]),
                                 hovertemplate="Día %{x}<br>%{y:,.0f}<extra>" + nombres[s] + "</extra>"))
    fig.update_layout(height=330, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.2),
                      xaxis_title="Día del mes", yaxis_title=f"{metrica} acumulado",
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    fig.update_yaxes(tickformat="~s", gridcolor="rgba(148,163,184,.25)")
    fig.update_xaxes(dtick=5, gridcolor="rgba(148,163,184,.12)")
    fig.add_vline(x=c["dia"], line_width=1, line_dash="dot", line_color="#64748B")
    return en_espanol(fig)


def _tabla_avance(cv: dict) -> pd.DataFrame:
    pdim = cv["por_dim"]
    t = pd.DataFrame({
        str(cv["dim"]): pdim["nombre"].astype(str),
        "Estado": pdim["estado"],
        "Llevamos": pdim["real"],
        "Meta del mes": pdim["meta"],
        "Cumplimiento": pdim["cumplimiento"].map(_pct),
        "Debería llevar": pdim["deberia"],
        "Cierre proyectado": pdim["proyeccion"],
        "Cumpl. proyectado": pdim["cumplimiento_proyectado"].map(_pct),
        "Falta": pdim["falta"],
        "Falta por día": pdim["por_dia"],
        "vs mes anterior": pdim["var_anterior"].map(_pct),
    })
    if not cv["meta_por_dim"]:
        t = t.drop(columns=["Estado", "Meta del mes", "Cumplimiento", "Debería llevar", "Cumpl. proyectado", "Falta",
                            "Falta por día"])
    # Cifras enteras y vacío (no «None») donde no aplica.
    for c in t.columns[2:] if "Estado" in t.columns else t.columns[1:]:
        t[c] = pd.to_numeric(t[c], errors="coerce").round(0 if c not in ("Cumplimiento",) else 1)
    return t


_CONFIG = {
    "Cumplimiento": st.column_config.ProgressColumn("Cumplimiento", format="%.0f%%", min_value=0, max_value=120),
    "Cumpl. proyectado": st.column_config.NumberColumn("Cumpl. proyectado", format="%.0f%%"),
    "vs mes anterior": st.column_config.NumberColumn("vs mes anterior", format="%+.0f%%"),
    "Llevamos": st.column_config.NumberColumn(format="localized"),
    "Meta del mes": st.column_config.NumberColumn(format="localized"),
    "Debería llevar": st.column_config.NumberColumn(format="localized"),
    "Cierre proyectado": st.column_config.NumberColumn(format="localized"),
    "Falta": st.column_config.NumberColumn(format="localized"),
    "Falta por día": st.column_config.NumberColumn(format="localized"),
}


def _tabla_metas(tm: dict) -> pd.DataFrame:
    t = tm["tabla"]
    c = tm["corte"]
    mes = c["mes"].strftime("%m/%Y")
    out = pd.DataFrame({str(tm["dim"] or "Total"): t["nombre"].astype(str),
                        f"Cumpl. {mes}": t["cumplimiento_mes"].map(_pct)})
    uc = tm.get("ultimo_cerrado")
    if uc is not None and uc != c["mes"]:
        out[f"Cumpl. {uc.strftime('%m/%Y')}"] = t["cumplimiento_cerrado"].map(_pct)
    out[f"Cumpl. {c['mes'].year} a la fecha"] = t["cumplimiento_anio"].map(_pct)
    out["Meses cumplidos"] = [f"{a} de {b}" for a, b in zip(t["meses_cumplidos"], t["meses_con_meta"])]
    out["Racha"] = ["" if s is None else (f"✅ {n} cumpliendo" if s else f"🔴 {n} sin cumplir")
                    for n, s in zip(t["racha"], t["racha_cumple"])]
    # Mes a mes, cada mes una columna.
    for m in tm["meses"]:
        out[m.strftime("%m/%Y")] = [(_pct(h.get(str(m))) if h.get(str(m)) is not None else None) for h in t["historia"]]
    for c in out.columns:
        if c.startswith("Cumpl.") or c[:2].isdigit():
            out[c] = pd.to_numeric(out[c], errors="coerce").round(0)
    return out


def render_como_vamos(df: pd.DataFrame, schema: dict, dashboard: dict, workbook: dict | None = None,
                      sheet: str | None = None, filtros: dict | None = None) -> None:
    st.markdown(_CSS, unsafe_allow_html=True)
    fecha = columna_fecha(df, schema)
    metricas = _metricas(df, schema)
    if not fecha or df.empty:
        cabecera("Cómo vamos", "El avance del mes contra la meta necesita una columna de fecha.", ceja="Informe del día",
                 icono="📍", clave="cv_cab")
        st.info("Esta tabla no tiene fechas, así que no hay «mes en curso» que medir. Si las fechas vienen con otro "
                "nombre, corrígelo en «🔎 Columnas»; si el periodo está en el nombre de cada archivo, súbelos juntos.")
        return
    preferida = schema.get("metrica_preferida") or (dashboard or {}).get("primary_metric")
    opciones = metricas + [CV.CONTEO]
    arriba = st.container()        # la cabecera va arriba, aunque sus cifras dependan de los controles
    k1, k2, k3 = st.columns([1.2, 1.2, 1.4])
    metrica = k1.selectbox("Cifra", opciones, index=opciones.index(preferida) if preferida in opciones else 0,
                           key="cv_metrica", help="«Registros» cuenta filas (altas, visitas, pedidos…).")
    metas, origen, aviso = _origen_metas(df, schema, metrica, fecha, workbook, sheet, filtros)
    dims = _dims(df, schema, metas)
    sugerida = CV.dimension_sugerida(df, schema, metas)
    dim = k2.selectbox("Ver por", dims, index=dims.index(sugerida) if sugerida in dims else 0,
                       key="cv_dim") if dims else None
    if dim is not None:
        # Si hay una meta fijada justo a ese nivel (por supervisor), manda esa.
        metas, origen, aviso = _origen_metas(df, schema, metrica, fecha, workbook, sheet, filtros, dim)
    modo = k3.selectbox("Ritmo esperado", list(CV.MODOS), format_func=CV.MODOS.get, key="cv_modo",
                        help="Cuánto se debería llevar a la fecha del corte. «Según cómo se vende normalmente» usa lo "
                             "que pasó en los meses anteriores al mismo día: si el cierre de mes pesa más, lo tiene en cuenta.")
    cv = CV.como_vamos(df, fecha, metrica, metas, dim, modo)
    if cv is None:
        st.info("No hay datos con fecha para medir el avance.")
        return
    c, t, r = cv["corte"], cv["total"], cv["ritmo"]
    cifras = [(_fmt(t["real"]), "llevamos")]
    if t["meta"]:
        cifras.append((f"{t['cumplimiento'] * 100:.0f} %", "de la meta"))
    if c["parcial"] and t["proyeccion"] is not None:
        cifras.append((_fmt(t["proyeccion"]), "cierre proyectado"))
    cifras.append((c["texto"], "corte"))
    with arriba:
        cabecera("Cómo vamos", f"{metrica} del mes en curso contra la meta y contra lo que se debería llevar hoy.",
                 ceja="Informe del día", icono="📍", cifras=cifras, clave="cv_cab")
    if aviso:
        st.warning(aviso)
    elif origen:
        st.markdown(f'<div class="cv-nota">🎯 {html.escape(origen)} · ritmo: {html.escape(r["como"])}</div>',
                    unsafe_allow_html=True)

    tarjetas = [kpi_card("Llevamos", _fmt(t["real"]), c["texto"])]
    if t["meta"]:
        tono = "positive" if t["cumplimiento"] >= r["parte"] else "negative"
        tarjetas.append(kpi_card("Cumplimiento", f"{t['cumplimiento'] * 100:.0f} %",
                                 f"debería ir en {r['parte'] * 100:.0f} %" if c["parcial"] else f"meta {_fmt(t['meta'])}",
                                 tono))
    if c["parcial"] and t["proyeccion"] is not None:
        tono = "neutral" if not t["meta"] else ("positive" if t["proyeccion"] >= t["meta"] else "negative")
        tarjetas.append(kpi_card("Cierre proyectado", _fmt(t["proyeccion"]),
                                 f"{t['cumplimiento_proyectado'] * 100:.0f} % de la meta" if t["meta"] else "a este ritmo",
                                 tono))
    if t["meta"] and t["por_dia"]:
        tarjetas.append(kpi_card("Falta por día", _fmt(t["por_dia"]), f"faltan {_fmt(t['falta'])}"))
    if t["var_anterior"] is not None:
        tarjetas.append(kpi_card("vs mes anterior", f"{t['var_anterior'] * 100:+.0f} %", cv["como_anterior"],
                                 "positive" if t["var_anterior"] >= 0 else "negative"))
    for col, html_ in zip(st.columns(len(tarjetas)), tarjetas):
        col.markdown(html_, unsafe_allow_html=True)

    _que_dice(cv["frases"])
    fig = _grafico(cv.get("serie_diaria"), metrica, c)
    if fig is not None:
        st.markdown(section_header("Así va el mes, día a día", compact=True), unsafe_allow_html=True)
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False}, key="cv_graf")

    if cv["por_dim"] is not None and len(cv["por_dim"]):
        st.markdown(section_header(f"Por {dim}", subtitle=f"Los {len(cv['por_dim'])} del grupo visible.", compact=True),
                    unsafe_allow_html=True)
        tabla = _tabla_avance(cv)
        st.dataframe(tabla, hide_index=True, use_container_width=True, column_config=_CONFIG,
                     height=min(520, 40 + 35 * len(tabla)))

    tm = CV.tablero_metas(df, fecha, metrica, metas, dim, modo) if metas is not None else None
    st.markdown(section_header("🎯 Cómo van las metas", subtitle="Mes a mes: quién cumple, quién no y desde cuándo."),
                unsafe_allow_html=True)
    if tm is None:
        st.caption("No hay metas para esta cifra. Súbelas junto con los archivos (un archivo de metas por persona, "
                   "región o total, con los meses en filas o en columnas) o agrega una columna «Meta» a la tabla.")
    else:
        _que_dice(tm["frases"], "Las metas")
        tabla_m = _tabla_metas(tm)
        config = {k: st.column_config.NumberColumn(k, format="%.0f%%") for k in tabla_m.columns
                  if k.startswith("Cumpl.") or k[:2].isdigit()}
        st.dataframe(tabla_m, hide_index=True, use_container_width=True, column_config=config,
                     height=min(520, 40 + 35 * len(tabla_m)))

    st.markdown(section_header("⬇️ Informe para enviar", compact=True), unsafe_allow_html=True)
    res = (workbook or {}).get("consolidado") if sheet == HOJA_BASE else None
    nombre_archivo = (workbook or {}).get("filename") or "datos"
    firma = (str(nombre_archivo), sheet, metrica, dim, modo, len(df), float(t["real"]), str(filtros))
    preparar_y_descargar(
        "cv_excel", firma,
        lambda: _excel(cv, tm, metrica, nombre_archivo, res),
        f"Como_vamos_{c['fecha'].strftime('%Y-%m-%d')}.xlsx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        preparar="Preparar el Excel «Cómo vamos»", descargar="⬇️ Descargar «Cómo vamos» (Excel)",
        ayuda="Cómo vamos, cómo van las metas" + (", cómo se armó la base y la base consolidada" if res else "") + ".",
        primario=True,
    )


def _excel(cv, tm, metrica, origen, res):
    from ui.report_como_vamos import build_como_vamos_excel
    return build_como_vamos_excel(cv, tm, str(metrica), str(origen), res)
