"""«🔔 Mis alertas»: reglas del área, con su criterio («avísame si un supervisor baja del 90 %»).

El cálculo vive en core/mis_alertas.py y usa el mismo análisis a fondo que el resto de la app
(ui/memoria.analisis). Las reglas se guardan en la memoria del análisis: en la base del equipo si
está configurada, si no en el archivo de memoria que se descarga. Inicio avisa cuando alguna se
dispara (ui/memoria.aviso_alertas).
"""
from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from core.mis_alertas import INDICADORES, TOTAL, describir, evaluar, nueva_regla, sugerencias
from ui.components.escena import cabecera
from ui.memoria import analisis, guardar, memoria, panel_memoria

_CSS = """<style>
.ma-card{background:var(--panel);border:1px solid var(--line);border-left:5px solid var(--c);border-radius:14px;
  padding:10px 14px;margin:0 0 6px}
.ma-tit{font-weight:750;font-size:14.5px;color:var(--text)!important}
.ma-n{font-size:12px;font-weight:800;color:var(--c)!important;margin-left:6px}
.ma-lista{font-size:13px;color:var(--text)!important;margin:4px 0 0;line-height:1.55}
.ma-lista span{display:inline-block;background:color-mix(in srgb,var(--c) 9%,transparent);border-radius:8px;
  padding:1px 8px;margin:2px 4px 2px 0}
</style>"""


def _mismas(a: dict, b: dict) -> bool:
    return all(a.get(k) == b.get(k) for k in ("dimension", "indicador", "operador", "umbral", "metrica"))


def _agregar(regla: dict) -> None:
    mem = dict(memoria())
    if any(_mismas(regla, x) for x in mem.get("alertas") or []):
        st.session_state["ma_msg"] = "Esa alerta ya estaba."
        return
    mem["alertas"] = (mem.get("alertas") or []) + [regla]
    donde = guardar(mem)
    st.session_state["ma_msg"] = ("Alerta agregada y guardada para todo el equipo." if donde == "base" else
                                  "Alerta agregada. Descarga la memoria (abajo) para tenerla la próxima vez.")


def _quitar(rid: str) -> None:
    mem = dict(memoria())
    mem["alertas"] = [a for a in mem.get("alertas") or [] if a["id"] != rid]
    guardar(mem)


def _alternar(rid: str) -> None:
    mem = dict(memoria())
    mem["alertas"] = [dict(a, activa=not a.get("activa", True)) if a["id"] == rid else a
                      for a in mem.get("alertas") or []]
    guardar(mem)


def render_mis_alertas(df: pd.DataFrame, schema: dict, dashboard: dict | None = None) -> None:
    st.markdown(_CSS, unsafe_allow_html=True)
    metrica = (dashboard or {}).get("primary_metric")
    with st.spinner("Revisando tus alertas…"):
        try:
            r = analisis(df, schema, metrica)
        except Exception as e:
            st.error(f"No se pudo hacer el análisis: {e}")
            return
    reglas = memoria().get("alertas") or []
    resultados = evaluar(reglas, r)
    disparadas = [x for x in resultados if x["disparos"]]
    cabecera("Mis alertas", "Tus reglas, con tu criterio: «avísame si un supervisor baja del 90 % de la meta». "
                            "Inicio te avisa cuando alguna se dispara.", ceja="Alertas", icono="🔔",
             cifras=[(str(sum(1 for a in reglas if a.get("activa", True))), "alertas activas"),
                     (str(len(disparadas)), "se dispararon"),
                     (str(sum(len(x["disparos"]) for x in disparadas)), "casos")],
             clave="cab_mis_alertas", respaldo_html="<h3>🔔 Mis alertas</h3>")
    if st.session_state.get("ma_msg"):
        st.success(st.session_state.pop("ma_msg"))
    ctx = r.get("contexto")
    if ctx:
        st.caption(f"{ctx['texto']} Se evalúa lo que deja el filtro de la barra lateral.")

    etiquetas = {i["dimension"]: i["etiqueta"] for i in r.get("dimensiones") or []}
    # ── Lo que se disparó ─────────────────────────────────────────────────
    if reglas:
        st.markdown("### Este mes")
        if not disparadas:
            st.success("Ninguna de tus alertas se disparó.")
        for x in disparadas:
            casos = x["disparos"]
            chips = "".join(f"<span>{html.escape(d['segmento'])}{(' · ' + html.escape(d['cifra'])) if d['cifra'] else ''}"
                            f"</span>" for d in casos[:40])
            mas = f" <i>…y {len(casos) - 40} más</i>" if len(casos) > 40 else ""
            st.markdown(f'<div class="ma-card" style="--c:var(--amber)"><span class="ma-tit">🔔 {html.escape(x["texto"])}'
                        f'</span><span class="ma-n">{len(casos)} caso{"s" if len(casos) != 1 else ""}</span>'
                        f'<div class="ma-lista">{chips}{mas}</div></div>', unsafe_allow_html=True)
        no_aplican = [x for x in resultados if not x["aplica"]]
        if no_aplican:
            st.caption("No aplican a este archivo: " + "; ".join(f"«{x['texto']}» ({x['motivo']})" for x in no_aplican))

        st.markdown("### Tus alertas")
        for a in reglas:
            c1, c2, c3 = st.columns([6, 1.3, 1])
            estado = "" if a.get("activa", True) else " · (pausada)"
            c1.markdown(f"**{html.escape(describir(a, etiquetas))}**{estado}")
            c2.button("Pausar" if a.get("activa", True) else "Activar", key=f"ma_alt_{a['id']}", on_click=_alternar,
                      args=(a["id"],), use_container_width=True)
            c3.button("Quitar", key=f"ma_del_{a['id']}", on_click=_quitar, args=(a["id"],), use_container_width=True)
    else:
        st.info("Todavía no tienes alertas. Crea una abajo o agrega una de las sugeridas para este archivo.")

    # ── Nueva alerta ──────────────────────────────────────────────────────
    st.markdown("### Nueva alerta")
    tablero = r.get("tablero") or []
    opciones_dim = ([TOTAL] if tablero else []) + [i["dimension"] for i in r.get("dimensiones") or []]
    if not opciones_dim:
        st.caption("Este archivo no tiene fechas con al menos dos meses: no hay sobre qué poner alertas.")
    else:
        c1, c2 = st.columns(2)
        dim = c1.selectbox("¿Sobre quién?", opciones_dim, key="ma_dim",
                           format_func=lambda d: "El total" if d == TOTAL else f"Cada {etiquetas.get(d, d).lower()}")
        if dim == TOTAL:
            validos = [k for k, (_, t, c) in INDICADORES.items() if t != "marca" and c != "participacion"]
        else:
            tabla = next(i["tabla"] for i in r["dimensiones"] if i["dimension"] == dim)
            validos = [k for k, (_, t, c) in INDICADORES.items()
                       if t == "marca" or (c in tabla.columns and tabla[c].notna().any())]
        indicador = c2.selectbox("¿Qué mirar?", validos, key="ma_ind", format_func=lambda k: INDICADORES[k][0].capitalize())
        tipo = INDICADORES[indicador][1]
        metrica_total = None
        if dim == TOTAL:
            metrica_total = st.selectbox("Indicador", [t["metrica"] for t in tablero], key="ma_met")
        umbral, operador = None, "<"
        if tipo != "marca":
            c3, c4 = st.columns(2)
            operador = c3.radio("Avisar si queda", ["<", ">"], horizontal=True, key="ma_op",
                                format_func=lambda o: "por debajo de" if o == "<" else "por encima de")
            if tipo == "pct":
                umbral = c4.number_input("Umbral (%)", value=90.0 if "cumplimiento" in indicador else -10.0, step=1.0,
                                         key="ma_umbral") / 100
            else:
                umbral = c4.number_input("Umbral", value=0.0, step=1.0, key="ma_umbral_v", format="%.2f")
        nombre = st.text_input("Nombre (opcional)", key="ma_nombre", placeholder="p. ej. Supervisores en riesgo")
        if st.button("➕ Agregar alerta", key="ma_agregar", type="primary"):
            _agregar(nueva_regla(dim, indicador, operador, umbral, metrica_total, nombre))
            st.rerun()

    sug = [s for s in sugerencias(r) if not any(_mismas(s, x) for x in reglas)]
    if sug:
        st.markdown("### Sugeridas para este archivo")
        for k, s in enumerate(sug):
            c1, c2 = st.columns([6, 1.3])
            c1.markdown(describir(s, etiquetas))
            c2.button("➕ Agregar", key=f"ma_sug_{k}_{s['dimension']}_{s['indicador']}", on_click=_agregar, args=(s,),
                      use_container_width=True)

    panel_memoria("ma_memoria")
