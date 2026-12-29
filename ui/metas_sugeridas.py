"""📐 Metas del próximo mes: propuesta explicada, ajustable y descargable."""
from __future__ import annotations

from io import BytesIO

import pandas as pd
import streamlit as st

from core import metas_sugeridas as M
from core.diagnostics import _fmt
from ui.components import graficos_svg as G
from ui.components import plantilla as P
from ui import cache_datos as CD
from visualization.charts import metric_candidates
from core.idioma import t


def _excel(tabla):
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        tabla.to_excel(writer, index=False, sheet_name=t("Metas"))
    return buffer.getvalue()


def _marcar_total_manual():
    guardado = st.session_state.setdefault("metas_sug", {})
    guardado["total_manual"] = True
    guardado["total"] = float(st.session_state["metas_sug_total"])


def render_metas_sugeridas(df, schema, dashboard, workbook=None, sheet=None, filtros=None):
    P.estilos()
    metrica = schema.get("metrica_preferida") or (dashboard or {}).get("primary_metric")
    metricas = [m for m in metric_candidates(df, schema) if m in df.columns]
    if metrica not in metricas:
        metrica = metricas[0] if metricas else None
    from core.explorador import columna_fecha
    from core.resumen_dia import metrica_principal, metas_disponibles
    fecha = columna_fecha(df, schema)
    metrica = metrica or metrica_principal(df, schema, dashboard or {})
    if not fecha or not metrica:
        st.markdown(P.conclusion(t(
            "Metas del próximo mes",
        ), t(
            "Para repartir metas hacen falta una fecha y una cifra.",
        ),
                                 t(
                                     "Este archivo no trae ambas columnas reconocidas.",
                                 ), "alerta"), unsafe_allow_html=True)
        return
    metas, _origen, _aviso = metas_disponibles(df, schema, metrica, fecha, workbook, sheet, filtros)
    from core.como_vamos import dimension_sugerida
    guardado = st.session_state.setdefault("metas_sug", {})
    dim_inicial = st.session_state.get("metas_sug_dim", guardado.get("dim"))
    dim_inicial = dim_inicial or dimension_sugerida(df, schema, metas)
    crudas = M.metas_consolidadas(workbook, metrica, dim_inicial, filtros) if dim_inicial else None
    if crudas is not None:
        metas = crudas
    clave = CD.firma(df, schema, metrica, fecha, dim_inicial, CD.firma_tabla(metas))
    base = CD.metas_sugeridas(clave, df, schema, metrica, dim_inicial, metas, None, None, None)
    if not base:
        st.markdown(P.conclusion(t(
            "Metas del próximo mes",
        ), t(
            "No encontré una dimensión de personas para repartir.",
        ),
                                 t(
                                     "Elige un archivo con personas y ventas asociadas.",
                                 ), "alerta"), unsafe_allow_html=True)
        return
    firma = (str(metrica), str(fecha), str(base["dim"]))
    if guardado.get("firma") != firma:
        guardado.clear()
        guardado.update(firma=firma)
    dim = st.session_state.get("metas_sug_dim", guardado.get("dim", base["dim"]))
    crudas = M.metas_consolidadas(workbook, metrica, dim, filtros)
    if crudas is not None:
        metas = crudas
    total_manual = bool(guardado.get("total_manual", False))
    total = guardado.get("total", base["total"]) if total_manual else base["total"]
    if not total_manual:
        st.session_state["metas_sug_total"] = float(base["total"])
    crecimiento = st.session_state.get("metas_sug_crecimiento", int(round(
        guardado.get("crecimiento", 0.05) * 100))) / 100
    pesos = guardado.get("pesos", {"historia": .60, "tendencia": .25, "clientes": .15})
    sliders = [st.session_state.get(k) for k in ("metas_sug_wh", "metas_sug_wt", "metas_sug_wc")]
    if all(v is not None for v in sliders):
        suma_sliders = sum(sliders) or 1
        pesos = {k: v / suma_sliders for k, v in zip(("historia", "tendencia", "clientes"), sliders)}
    clave = CD.firma(df, schema, metrica, fecha, dim, CD.firma_tabla(metas),
                     total if total_manual else None, crecimiento, pesos)
    propuesta = CD.metas_sugeridas(clave, df, schema, metrica, dim, metas,
                                   total if total_manual else None, crecimiento, pesos)
    lectura = M.lectura(propuesta)
    st.markdown(P.conclusion(t(
        "Metas del próximo mes",
    ), lectura["titular"], lectura["texto"], lectura["estado"],
                              lado_html=P.numero(_fmt(propuesta["total"]),
                                                  t("a repartir en {mes}", mes=propuesta['objetivo_txt']))),
                unsafe_allow_html=True)
    st.markdown(P.cifras(lectura["cifras"]), unsafe_allow_html=True)
    filas = propuesta["filas"]
    escala = max([r["sugerida"] for r in filas] + [1])
    tono = {"alcanzable": "bien", "exigente": "alerta", "improbable": "mal", "sin historia": "neutro"}
    barras = []
    for r in filas:
        antes = r["meta_actual"]
        detalle = (t(
            " · era {anterior} ({signo}{cambio})",
            anterior=_fmt(antes),
            signo='+' if r['sugerida'] >= antes else '−',
            cambio=_fmt(abs(r['sugerida'] - antes)),
        )
                   if antes is not None else t(" · sin meta antes"))
        barras.append({"nombre": r["nombre"], "valor": _fmt(r["sugerida"]) + detalle,
                       "w": r["sugerida"] / escala * 100, "tono": tono[r["realismo"]],
                       "nota": f"{t(r['realismo'].capitalize())}: {r['por_que']}"})
    tarjetas = [P.tarjeta(t("Cuánto pedirle a cada uno"), G.barras_h(barras), toda=True,
                          sub=t("El color dice qué tan realista es frente a lo mejor que ha hecho: verde alcanzable, ámbar exigente, rojo improbable.")),
                P.tarjeta(t(
                    "Por qué a cada uno",
                ), G.que_dice([f"**{r['nombre']}**: {r['por_que']}" for r in filas]),
                          toda=True)]
    P.grilla(tarjetas)
    st.markdown(P.titulo(t("Qué hacer")), unsafe_allow_html=True)
    st.markdown(P.acciones(lectura["que_hacer"]), unsafe_allow_html=True)
    with P.detalle(t("📋 Ver la tabla completa y descargar las metas")):
        tabla = M.tabla_para_cargar(propuesta)
        completa = pd.DataFrame([{"Nombre": r["nombre"], "Historia promedio": r["historia"],
                                  "Tendencia": r["tendencia"], "Parte del potencial": r["potencial_parte"],
                                  "Meta actual": r["meta_actual"], "Sugerida": r["sugerida"],
                                  "Cambio": r["cambio"], "Mejor mes": r["mejor_mes"],
                                  "Realismo": t(r["realismo"]), "Por qué": r["por_que"]} for r in filas])
        rotulos = {columna: t(columna) for columna in completa.columns}
        st.dataframe(completa, hide_index=True, width="stretch", column_config=rotulos)
        st.download_button(t("Metas para cargar (.xlsx)"), data=_excel(tabla),
                           file_name=t("Metas {metrica} {mes}.xlsx", metrica=metrica, mes=propuesta["mes_objetivo"]),
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                           key="metas_sug_descarga")
    with P.detalle(t("⚙️ Ajustar"), abierto=False):
        dimensiones = [c for c in df.columns if c in set(schema.get("categorical", [])) | set(schema.get("ids", []))
                       and 2 <= df[c].nunique(dropna=True) <= 200]
        opciones = list(dict.fromkeys([base["dim"]] + dimensiones))
        elegido = st.selectbox(t(
            "Repartir por",
        ), opciones, index=opciones.index(dim) if dim in opciones else 0,
                               key="metas_sug_dim")
        nuevo_total = st.number_input(t(
            "Total a repartir",
        ), min_value=0.0, value=float(total), step=100000.0,
                                      key="metas_sug_total", on_change=_marcar_total_manual)
        nuevo_crec = st.slider(t(
            "Crecimiento si no hay meta fijada",
        ), -30, 50, int(round(crecimiento * 100)), 1,
                               format="%d %%", key="metas_sug_crecimiento") / 100
        a, b, c = st.columns(3)
        w_hist = a.slider(t(
            "Historia",
        ), 0, 100, int(round(pesos.get("historia", .6) * 100)), key="metas_sug_wh")
        w_tend = b.slider(t(
            "Tendencia",
        ), 0, 100, int(round(pesos.get("tendencia", .25) * 100)), key="metas_sug_wt")
        w_cli = c.slider(t(
            "Clientes activos",
        ), 0, 100, int(round(pesos.get("clientes", .15) * 100)), key="metas_sug_wc")
        suma = w_hist + w_tend + w_cli or 1
        guardado.update(dim=elegido, total=nuevo_total, crecimiento=nuevo_crec,
                        pesos={"historia": w_hist / suma, "tendencia": w_tend / suma, "clientes": w_cli / suma})
