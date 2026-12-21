"""«✂️ Qué usar del archivo» (core/depurar.py): qué columnas entran al análisis y qué registros no cuentan.

La decisión se guarda en la hoja cargada (`item["depuracion"]`) sin tocar sus datos; app.py la aplica
en un solo lugar, antes de los filtros, así que vale para todo el panel y los informes y se puede
deshacer aquí. Esta vista muestra el archivo COMPLETO (no el ya depurado) para poder decidir.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from core import depurar as D
from core.diagnostics import _fmt, miles
from core.performance import columna_meta
from ui.components import plantilla as P

_CSS = """<style>
.st-key-dep_columnas,.st-key-dep_filas{background:var(--panel);border:1px solid var(--line);border-radius:18px;
  padding:16px 18px!important;box-shadow:var(--shadow-md);margin:4px 0 14px}
.dep-h{font-family:var(--font-display,"Sora",sans-serif);font-size:16px;font-weight:800;color:var(--text)!important;margin:0 0 2px}
.dep-s{font-size:12.5px;color:var(--muted)!important;margin:0 0 8px}
</style>"""


def _guardar(item: dict, dep: dict) -> None:
    item["depuracion"] = {"columnas": list(dict.fromkeys(dep.get("columnas") or [])), "filas": list(dep.get("filas") or [])}
    item["version_depurar"] = item.get("version_depurar", 0) + 1
    st.rerun()


def render_depurar(item: dict, hoja: str, metrica=None) -> None:
    P.estilos()
    st.markdown(_CSS, unsafe_allow_html=True)
    df, schema = item["processed"], item["profile"]["schema"]
    dep = item.get("depuracion") or D.vacia()
    if metrica not in df.columns:
        metrica = schema.get("metrica_preferida") if schema.get("metrica_preferida") in df.columns else None
    meta = columna_meta(df, schema, metrica) if metrica else None
    from ui import cache_datos as CD
    clave = CD.firma(df, schema, metrica, None, None, "depuracion", dep, meta)
    L = CD.calculo(clave, D.lectura, (df, schema, dep, metrica, meta))
    version = item.get("version_depurar", 0)

    st.markdown(P.conclusion("Tus datos · qué usar del archivo", L["titular"], L["texto"], L["estado"]),
                unsafe_allow_html=True)
    st.markdown(P.cifras(L["cifras"]), unsafe_allow_html=True)

    # ── Lo que el panel sugiere, aplicable de un clic ──
    if L["sugeridas"] or L["filas_sugeridas"]:
        items = [{"chip": "Columna", "titulo": str(f["columna"]), "texto": f["sugerencia"], "tono": "alerta"}
                 for f in L["sugeridas"]]
        items += [{"chip": "Registros", "titulo": f"{miles(s['n'])} en «{s['columna']}»",
                   "texto": s["motivo"] + (f" Aportan {_fmt(s['aporte'])} de {metrica}." if s.get("aporte") else ""),
                   "tono": "alerta"} for s in L["filas_sugeridas"]]
        P.grilla([P.tarjeta("Lo que te sugiero dejar fuera", P.items(items), ancha=True,
                            sub="revísalo: solo tú sabes si de verdad no sirve")])
        if st.button(f"✂️ Dejar fuera lo sugerido ({len(items)})", key=f"dep_todo_{hoja}_{version}", type="primary"):
            nuevo = {"columnas": list(dep.get("columnas") or []) + [f["columna"] for f in L["sugeridas"]],
                     "filas": list(dep.get("filas") or []) + [{"columna": s["columna"], "valores": s["valores"]}
                                                              for s in L["filas_sugeridas"]]}
            _guardar(item, nuevo)

    # ── Columnas ──
    with st.container(key="dep_columnas"):
        st.markdown('<p class="dep-h">🧱 Columnas</p><p class="dep-s">Desmarca «Usar» en las que no quieres en el '
                    "análisis. Siguen en «🧮 Datos» y en el archivo; el panel simplemente no las mira.</p>",
                    unsafe_allow_html=True)
        tabla = pd.DataFrame([{"Usar": f["usar"], "Columna": str(f["columna"]), "Para qué la usa el panel": f["uso"],
                               "Ejemplos": f["ejemplos"], "Con dato": f"{f['con_dato'] * 100:.0f} %",
                               "Distintos": f["distintos"], "Sugerencia": f["sugerencia"] or ""} for f in L["ficha"]])
        editada = st.data_editor(
            tabla, key=f"dep_editor_{hoja}_{version}", hide_index=True, width="stretch",
            disabled=["Columna", "Para qué la usa el panel", "Ejemplos", "Con dato", "Distintos", "Sugerencia"],
            column_config={"Usar": st.column_config.CheckboxColumn(help="Desmarcada: el análisis no usa esta columna."),
                           "Sugerencia": st.column_config.TextColumn(width="large")})
        nombres = {str(f["columna"]): f["columna"] for f in L["ficha"]}
        fuera_nuevas = [nombres[c] for c, u in zip(editada["Columna"], editada["Usar"]) if not u]
        cambio = set(fuera_nuevas) != set(dep.get("columnas") or [])
        efectos = [e for e in (D.efecto_de_quitar(c, df, schema, metrica, meta) for c in fuera_nuevas
                               if c not in (dep.get("columnas") or [])) if e]
        for e in efectos:
            st.warning(e)
        a, b = st.columns(2)
        if a.button("Aplicar" if not cambio else f"Aplicar ({len(fuera_nuevas)} fuera)", type="primary",
                    disabled=not cambio, key=f"dep_aplicar_{hoja}_{version}", width="stretch"):
            _guardar(item, {**dep, "columnas": fuera_nuevas})
        if dep.get("columnas") and b.button("Volver a usar todas", key=f"dep_todas_{hoja}_{version}", width="stretch"):
            _guardar(item, {**dep, "columnas": []})

    # ── Registros que no cuentan ──
    with st.container(key="dep_filas"):
        st.markdown('<p class="dep-h">🚫 Registros que no cuentan</p><p class="dep-s">Anuladas, devoluciones, '
                    "pruebas, un canal interno… No suman en ninguna cifra del panel ni de los informes. A diferencia "
                    "de un filtro, «Limpiar filtros» no los devuelve.</p>", unsafe_allow_html=True)
        for i, r in enumerate(L["resumen_filas"]):
            c1, c2 = st.columns([5, 1], vertical_alignment="center")
            c1.markdown(f"**{r['columna']}** = {', '.join('«' + str(v) + '»' for v in r['valores'][:6])}"
                        f"{'…' if len(r['valores']) > 6 else ''} · {miles(r['n'])} registros"
                        + (f" · {_fmt(r['aporte'])} de {metrica}" if r.get("aporte") else ""))
            if c2.button("Volver a contar", key=f"dep_quitar_{hoja}_{version}_{i}", width="stretch"):
                filas = [x for j, x in enumerate(dep.get("filas") or []) if j != i]
                _guardar(item, {**dep, "filas": filas})
        if not L["resumen_filas"]:
            st.caption("Ahora cuentan todos los registros.")
        candidatas = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])
                      and not pd.api.types.is_datetime64_any_dtype(df[c]) and 2 <= df[c].nunique(dropna=True) <= 300]
        if candidatas:
            c1, c2, c3 = st.columns([2, 4, 1.4], vertical_alignment="bottom")
            col = c1.selectbox("Columna", candidatas, key=f"dep_col_{hoja}")
            conteo = df[col].dropna().astype(str).str.strip().value_counts()
            valores = c2.multiselect("Que no cuenten los registros con…", list(conteo.index), key=f"dep_val_{hoja}_{col}",
                                     format_func=lambda v: f"{v} ({miles(conteo[v])})", placeholder="Elige uno o varios valores")
            if c3.button("🚫 No contar", key=f"dep_agregar_{hoja}_{version}", disabled=not valores, width="stretch"):
                _guardar(item, {**dep, "filas": list(dep.get("filas") or []) + [{"columna": col, "valores": valores}]})
    st.caption("Vale mientras este archivo siga abierto. Los datos no se borran: lo que dejas fuera se puede volver a usar aquí.")
