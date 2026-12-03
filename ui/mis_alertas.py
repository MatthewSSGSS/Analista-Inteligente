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

from core.mis_alertas import INDICADORES, TOTAL, describir, evaluar, lectura_alertas, nueva_regla, sugerencias
from ui.components import plantilla as P
from ui.memoria import analisis, guardar, memoria, panel_memoria

_CSS = """<style>
[class*="st-key-ma_sugeridas"]{background:var(--panel);border:1px solid var(--line);border-radius:18px;padding:8px 16px!important;
  box-shadow:var(--shadow-md)}
.ma-sug{font-size:13.5px;color:var(--text)!important;padding:4px 0}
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
    P.estilos()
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
    sug = [s for s in sugerencias(r) if not any(_mismas(s, x) for x in reglas)]
    L = lectura_alertas(resultados, reglas, len(sug))
    ctx = r.get("contexto")

    # 1. Conclusión y 2. cifras
    st.markdown(P.conclusion("Mis alertas · tus reglas, con tu criterio", L["titular"],
                             (f"{ctx['texto']} " if ctx else "") + "Se evalúa lo que deja el filtro de la barra lateral. "
                             "Inicio te avisa cuando alguna salta.", L["estado"],
                             lado_html=P.numero(str(L["n_saltaron"]), "saltaron") if reglas else ""),
                unsafe_allow_html=True)
    if st.session_state.get("ma_msg"):
        st.success(st.session_state.pop("ma_msg"))
    st.markdown(P.cifras(L["cifras"]), unsafe_allow_html=True)

    # 3. Lo que saltó y 4. qué hacer
    etiquetas = {i["dimension"]: i["etiqueta"] for i in r.get("dimensiones") or []}
    if reglas:
        tarjetas = [P.tarjeta("🔔 Lo que saltó", P.items(L["saltaron"], "Ninguna de tus alertas saltó."),
                              sub="cada alerta con los casos que la hicieron saltar", ancha=True)]
        if L["acciones"]:
            tarjetas.append(P.tarjeta("Qué hacer", P.acciones(L["acciones"]), sub="a quién revisar primero"))
        if L["sin_novedad"]:
            tarjetas.append(P.tarjeta("✅ Sin novedad", P.items(L["sin_novedad"])))
        if L["no_aplican"]:
            tarjetas.append(P.tarjeta("No aplican a este archivo", P.items(L["no_aplican"])))
        P.grilla(tarjetas)

    # Sugeridas: un clic y quedan
    if sug:
        st.markdown(P.titulo("💡 Sugeridas para este archivo", "un clic y quedan guardadas"), unsafe_allow_html=True)
        with st.container(key="ma_sugeridas"):
            for k, s in enumerate(sug):
                c1, c2 = st.columns([6, 1.3], vertical_alignment="center")
                c1.markdown(f'<div class="ma-sug">{html.escape(describir(s, etiquetas))}</div>', unsafe_allow_html=True)
                c2.button("➕ Agregar", key=f"ma_sug_{k}_{s['dimension']}_{s['indicador']}", on_click=_agregar, args=(s,),
                          use_container_width=True)

    # 5. Administrar: tus alertas, una nueva y la memoria
    with P.detalle("⚙️ Tus alertas: crear, pausar o quitar", abierto=not reglas):
        if reglas:
            st.markdown("**Tus alertas**")
            for a in reglas:
                c1, c2, c3 = st.columns([6, 1.3, 1], vertical_alignment="center")
                estado = "" if a.get("activa", True) else " · (pausada)"
                c1.markdown(f"{html.escape(describir(a, etiquetas))}{estado}")
                c2.button("Pausar" if a.get("activa", True) else "Activar", key=f"ma_alt_{a['id']}", on_click=_alternar,
                          args=(a["id"],), use_container_width=True)
                c3.button("Quitar", key=f"ma_del_{a['id']}", on_click=_quitar, args=(a["id"],), use_container_width=True)
        st.markdown("**➕ Nueva alerta**")
        _nueva(r, etiquetas)
        panel_memoria("ma_memoria")


def _nueva(r: dict, etiquetas: dict) -> None:
    tablero = r.get("tablero") or []
    opciones_dim = ([TOTAL] if tablero else []) + [i["dimension"] for i in r.get("dimensiones") or []]
    if not opciones_dim:
        st.caption("Este archivo no tiene fechas con al menos dos meses: no hay sobre qué poner alertas.")
        return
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
