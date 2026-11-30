"""«📅 Mes a mes»: qué cambió frente al informe anterior.

Lo que el área de analítica hacía a mano cada mes: poner el informe nuevo al lado del anterior y
marcar lo nuevo, lo resuelto y lo que sigue igual. El cálculo vive en core/historial.py; las fotos
de los meses anteriores salen de los propios datos (si el archivo los trae) y de la memoria
guardada (ui/memoria.py). La vista recibe la tabla YA filtrada por la barra lateral.
"""
from __future__ import annotations

import html

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import historial as H
from core.diagnostics import _fmt
from ui.components.escena import cabecera
from ui.memoria import analisis, fotos_de_los_datos, guardar, memoria, panel_memoria
from visualization.charts import en_espanol

_CSS = """<style>
.mm-card{background:var(--panel);border:1px solid var(--line);border-left:5px solid var(--c);border-radius:14px;
  padding:10px 14px;margin:0 0 8px;box-shadow:0 2px 10px rgba(15,23,42,.04)}
.mm-top{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.mm-chip{font-size:10.5px;font-weight:800;letter-spacing:.05em;text-transform:uppercase;color:var(--c)!important;
  background:color-mix(in srgb,var(--c) 12%,transparent);border-radius:999px;padding:2px 9px}
.mm-tit{font-weight:700;font-size:14.5px;color:var(--text)!important}
.mm-txt{font-size:13px;color:var(--muted)!important;margin:3px 0 0;line-height:1.45}
.mm-res{font-size:15px;font-weight:650;color:var(--text)!important;margin:2px 0 14px;line-height:1.45}
.mm-ctx{font-size:13px;color:var(--muted)!important;margin:-4px 0 10px}
</style>"""


def _tarjeta(titulo: str, texto: str, chip: str, color: str) -> str:
    return (f'<div class="mm-card" style="--c:{color}"><div class="mm-top"><span class="mm-chip">{html.escape(chip)}</span>'
            f'<span class="mm-tit">{html.escape(titulo)}</span></div>'
            + (f'<p class="mm-txt">{html.escape(texto)}</p>' if texto else "") + "</div>")


def _pct(v):
    return None if v is None or pd.isna(v) else float(v) * 100


def _grafico_historial(fotos: list[dict]):
    """Valor del indicador principal y problemas abiertos, mes a mes (lo guardado + lo de los datos)."""
    orden = sorted(fotos, key=lambda f: f["mes"])
    meses = [pd.Period(f["mes"], "M").to_timestamp() for f in orden]
    principal = orden[-1]["indicadores"][0]["metrica"] if orden[-1].get("indicadores") else None
    valores = [next((i.get("mes") for i in f.get("indicadores") or [] if i["metrica"] == principal), None) for f in orden]
    problemas = [sum(1 for h in f.get("hallazgos") or [] if h["tipo"] in H.PROBLEMAS and h["tipo"] != "calidad")
                 for f in orden]
    fig = go.Figure()
    fig.add_bar(x=meses, y=problemas, name="Problemas abiertos", yaxis="y2", marker_color="rgba(234,88,12,.35)",
                hovertemplate="%{x|%b %Y}: %{y} problemas<extra></extra>")
    fig.add_scatter(x=meses, y=valores, name=principal or "Indicador", mode="lines+markers",
                    line=dict(color="#2A78D6", width=3), hovertemplate="%{x|%b %Y}: %{y:,.0f}<extra></extra>")
    fig.update_layout(height=320, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.18),
                      yaxis=dict(tickformat="~s", title=None), xaxis=dict(tickformat="%b %Y"),
                      yaxis2=dict(overlaying="y", side="right", showgrid=False, rangemode="tozero", title=None),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    return en_espanol(fig)


def render_mes_a_mes(df: pd.DataFrame, schema: dict, dashboard: dict | None, archivo: str, hoja: str) -> None:
    st.markdown(_CSS, unsafe_allow_html=True)
    metrica = (dashboard or {}).get("primary_metric")
    with st.spinner("Rehaciendo el análisis de los meses anteriores para compararlos…"):
        try:
            r = analisis(df, schema, metrica)
            de_datos = fotos_de_los_datos(df, schema, r.get("metrica"), str(archivo), str(hoja))
        except Exception as e:
            st.error(f"No se pudo armar la comparación: {e}")
            return
    mem = memoria()
    fotos = H.juntar(de_datos, mem)
    c = H.comparar(fotos)
    cifras = []
    if c:
        cifras = [(str(len([h for h in c["nuevos"] if h["tipo"] in H.PROBLEMAS])), "problemas nuevos"),
                  (str(len([h for h in c["resueltos"] if h["estado"] == "resuelto"])), "resueltos"),
                  (str(len([h for h in c["siguen"] if h["tipo"] in H.PROBLEMAS])), "siguen igual"),
                  (str(len(fotos)), "meses en el historial")]
    cabecera("Mes a mes", "Qué cambió frente al informe anterior: lo nuevo, lo resuelto y lo que sigue igual "
                          "(y desde cuándo).", ceja="Mes a mes", icono="📅", cifras=cifras, clave="cab_mes_a_mes",
             respaldo_html="<h3>📅 Mes a mes</h3>")

    if not de_datos:
        st.info(r.get("aviso") or "Este archivo no tiene una fecha con al menos dos meses: no hay meses que comparar.")
        panel_memoria("mm_memoria")
        return
    if not c:
        st.info(f"Solo hay un mes para mirar ({H.mes_txt(de_datos[0]['mes'])}): el archivo no trae el mes anterior y "
                "la memoria no tiene ese mes guardado. Guarda este mes abajo y, el mes que viene, al subir el archivo "
                "nuevo, aquí verás qué cambió.")
        otras = H.otras_series(mem, de_datos[0])
        if otras:
            st.caption("La memoria tiene meses de otra métrica u hoja, que no se mezclan con esta: " + "; ".join(otras))
        _guardar(de_datos[0], mem)
        panel_memoria("mm_memoria")
        return

    act, ant = c["actual"], c["anterior"]
    origen = "de los datos del archivo" if ant.get("origen") == "datos" else "de la memoria guardada"
    contexto = (f"Se compara el análisis de {H.mes_txt(act['mes'])} con el de {H.mes_txt(ant['mes'])} ({origen}). "
                "Se analiza lo que deja el filtro de la barra lateral.")
    if c["salto"] > 1:
        contexto += f" Ojo: entre uno y otro hay {c['salto'] - 1} mes(es) sin informe."
    st.markdown(f'<p class="mm-ctx">{html.escape(contexto)}</p><p class="mm-res">{html.escape(c["resumen"])}</p>',
                unsafe_allow_html=True)

    textos = {H.clave_hallazgo(h): h["texto"] for h in r.get("hallazgos") or []}
    izquierda, derecha = st.columns(2)
    with izquierda:
        st.markdown("#### 🆕 Nuevo este mes")
        nuevos = c["nuevos"]
        if not nuevos:
            st.caption("Nada nuevo: todo lo que aparece ya estaba el mes pasado.")
        st.markdown("".join(_tarjeta(h["titulo"], textos.get(h["clave"], ""), "Buena noticia" if h["tipo"] in H.BUENAS
                                     else H.nombre_tipo(h["tipo"]), "var(--green)" if h["tipo"] in H.BUENAS
                                     else "var(--red)" if h["severidad"] == "alta" else "var(--amber)")
                            for h in nuevos[:10]), unsafe_allow_html=True)
        if len(nuevos) > 10:
            st.caption(f"…y {len(nuevos) - 10} más (en «🔍 A fondo»).")
    with derecha:
        st.markdown("#### ✅ Ya no aparece")
        if not c["resueltos"]:
            st.caption("Ningún problema del mes pasado salió de la lista.")
        st.markdown("".join(_tarjeta(h["titulo"], h["nota"].capitalize(),
                                     "Resuelto" if h["estado"] == "resuelto" else "Vigilar",
                                     "var(--green)" if h["estado"] == "resuelto" else "var(--amber)")
                            for h in c["resueltos"]), unsafe_allow_html=True)

    st.markdown("#### ⏳ Sigue igual")
    siguen = [h for h in c["siguen"] if h["tipo"] in H.PROBLEMAS]
    if not siguen:
        st.caption("Ningún problema del mes pasado sigue en la lista.")
    else:
        filas = [{"Desde hace": f"{h['meses']} meses" + (" o más" if h["meses"] >= len(fotos) else ""),
                  "Qué pasa": h["titulo"], "Prioridad": {"alta": "Alta", "media": "Media"}.get(h["severidad"], "—"),
                  "Qué hacer": h.get("accion") or ""} for h in siguen]
        st.dataframe(pd.DataFrame(filas), hide_index=True, use_container_width=True)
        largos = [h for h in siguen if h["meses"] >= 3]
        if largos:
            st.caption(f"⚠️ {len(largos)} lleva(n) 3 meses o más en la lista: lo que se viene haciendo no está "
                       "funcionando, toca cambiar de estrategia.")
    buenas = [h for h in c["siguen"] if h["tipo"] in H.BUENAS]
    if buenas:
        st.caption("Siguen yendo bien: " + "; ".join(f"{h['segmento']} ({h['meses']} meses)" for h in buenas[:8]) + ".")

    if c["seguimiento"]:
        st.markdown("#### ¿Sirvió lo que se hizo?")
        st.caption(f"Cada problema de {H.mes_txt(ant['mes'])}: cómo le fue este mes, siga o no en la lista.")
        filas = []
        for s in c["seguimiento"]:
            filas.append({"Quién": s["segmento"], "Problema del mes pasado": H.nombre_tipo(s["tipo"]).capitalize(),
                          f"Cumplimiento {H.mes_txt(ant['mes'], True)}": _pct(s["cumplimiento_antes"]),
                          f"Cumplimiento {H.mes_txt(act['mes'], True)}": _pct(s["cumplimiento_ahora"]),
                          f"Valor {H.mes_txt(ant['mes'], True)}": _fmt(s["mes_antes"]) if s["mes_antes"] is not None else "—",
                          f"Valor {H.mes_txt(act['mes'], True)}": _fmt(s["mes_ahora"]) if s["mes_ahora"] is not None else "—",
                          "Puesto": (f"{s['posicion_antes']}.º → {s['posicion_ahora']}.º"
                                     if s["posicion_antes"] and s["posicion_ahora"] else "—"),
                          "¿Sigue en la lista?": "Sí" if s["sigue"] else "No"})
        tabla = pd.DataFrame(filas)
        for c_ in [c_ for c_ in tabla.columns if c_.startswith("Cumplimiento")]:
            tabla[c_] = pd.to_numeric(tabla[c_], errors="coerce")     # sin meta: vacío, no «None»
        config = {c_: st.column_config.NumberColumn(c_, format="%.1f%%") for c_ in tabla.columns if c_.startswith("Cumplimiento")}
        st.dataframe(tabla, hide_index=True, use_container_width=True, column_config=config)

    st.markdown("#### Indicadores: este informe y el anterior")
    filas = [{"Indicador": i["metrica"] + (" ↓ mejor" if i.get("peor_si_sube") else ""),
              H.mes_txt(ant["mes"], True): _fmt(i["antes"]) if i["antes"] is not None else "—",
              H.mes_txt(act["mes"], True): _fmt(i["ahora"]) if i["ahora"] is not None else "—",
              "Cambio": (i["ahora"] / i["antes"] - 1) * 100 if i["antes"] and i["ahora"] is not None else None}
             for i in c["indicadores"]]
    tabla_ind = pd.DataFrame(filas)
    tabla_ind["Cambio"] = pd.to_numeric(tabla_ind["Cambio"], errors="coerce")
    st.dataframe(tabla_ind, hide_index=True, use_container_width=True,
                 column_config={"Cambio": st.column_config.NumberColumn("Cambio", format="%+.1f%%")})

    if len(fotos) >= 3:
        st.markdown("#### El historial")
        st.plotly_chart(_grafico_historial(fotos), use_container_width=True, config={"displayModeBar": False},
                        key="mm_historial")

    _guardar(act, mem)
    panel_memoria("mm_memoria")


def _guardar(actual: dict, mem: dict) -> None:
    ya = any(f["mes"] == actual["mes"] and f.get("metrica") == actual.get("metrica")
             and (f.get("hoja") or "") == (actual.get("hoja") or "") for f in mem.get("fotos") or [])
    st.markdown("#### 💾 Guardar este mes")
    st.caption("Guarda la foto de este informe (lo que se encontró y cómo iba cada uno). El mes que viene, aunque el "
               "archivo nuevo traiga solo ese mes, la comparación sale de aquí."
               + (" Este mes ya está guardado; guardarlo otra vez lo reemplaza." if ya else ""))
    if st.button("💾 Guardar " + H.mes_txt(actual["mes"]) + " en la memoria", key="mm_guardar",
                 type="secondary" if ya else "primary"):
        donde = guardar(H.guardar_foto(mem, actual))
        st.success("Guardado en la base del equipo." if donde == "base" else
                   "Guardado en esta sesión. Descarga la memoria abajo para tenerlo el mes que viene.")
