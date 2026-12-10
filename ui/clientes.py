"""Vista gerencial de clientes: recuperación, riesgo y concentración."""
from __future__ import annotations

import html
import io

import pandas as pd
import streamlit as st

from core import clientes as C
from core.diagnostics import _fmt
from ui.components import graficos_svg as G
from ui.components import plantilla as P


_TONO = {"dormido": "mal", "perdido": "mal", "en_riesgo": "alerta", "nuevo": "bien",
         "recuperado": "bien", "fiel": "bien", "activo": "neutro"}


def _barras(filas, valor, nombre, tono=None):
    maximo = max((float(f.get(valor, 0) or 0) for f in filas), default=0) or 1.0
    return [{"nombre": str(f[nombre]), "valor": _fmt(f.get(valor, 0)),
             "w": max(2.0, float(f.get(valor, 0) or 0) / maximo * 100),
             "tono": tono(f) if tono else ""} for f in filas]


def _excel(tabla):
    salida = io.BytesIO()
    with pd.ExcelWriter(salida, engine="openpyxl") as escritor:
        tabla.to_excel(escritor, index=False, sheet_name="Clientes")
    return salida.getvalue()


def _lectura_concentracion(a) -> str:
    c = a.get("concentracion") or {}
    if not c.get("puntos"):
        return f"Los 10 clientes más grandes de {a['m0_txt']} y su parte de la venta."
    return (f"El 20 % de los clientes ({c['top_n']} de {c['n']}) hace el {c['parte']:.0%} de la venta de "
            f"{a['m0_txt']}; el más grande, {c['lider']}, el {c['lider_parte']:.0%}.")


def render_clientes(df, schema, dashboard):
    P.estilos()
    metrica = dashboard.get("primary_metric") if dashboard else None
    cliente = C.columna_cliente(df, schema)
    if not cliente:
        return
    responsable = C.columna_responsable(df, schema, cliente)
    a = C.analisis_clientes(df, schema, metrica, cliente, responsable)
    if not a:
        return
    lectura = C.lectura_clientes(a)
    st.markdown(P.conclusion("Clientes · recuperación y cuidado", lectura["titular"], lectura["texto"],
                             lectura["estado"], lado_html=P.numero(_fmt(sum(
                                 a["segmentos"].get(s, {}).get("valor_mensual", 0) for s in ("dormido", "en_riesgo"))),
                                 "al mes en juego")), unsafe_allow_html=True)
    st.markdown(P.cifras(lectura["cifras"]), unsafe_allow_html=True)

    act = [{"mes": m["mes"], "valor": m["valor"], "parcial": m["parcial"],
            "valor_txt": str(m["valor"])} for m in a["activos_por_mes"]]
    filas_seg = []
    orden = ("dormido", "en_riesgo", "perdido", "nuevo", "recuperado", "fiel", "activo")
    for segmento in orden:
        fila = a["segmentos"].get(segmento, {"clientes": 0, "valor_mensual": 0})
        filas_seg.append({"nombre": segmento.replace("_", " "), "clientes": fila["clientes"],
                          "valor": fila["valor_mensual"], "tono": _TONO[segmento]})
    # La barra es cuántos clientes hay en cada segmento; el valor al mes solo donde hay algo en juego.
    max_seg = max((f["clientes"] for f in filas_seg), default=0) or 1
    bars_seg = [{"nombre": f["nombre"],
                 "valor": f"{f['clientes']}" + (f" · {_fmt(f['valor'])} al mes" if f["valor"] else ""),
                 "w": max(2, f["clientes"] / max_seg * 100), "tono": f["tono"]} for f in filas_seg]
    llamadas = a["llamar"][:10]
    cuerpo_llamadas = "<div class='pl-items'>" + "".join(
        "<div class='pl-item mal'><div class='top'><span class='chip'>" + html.escape(c["segmento"].replace("_", " "))
        + "</span><span class='t'>" + html.escape(c["cliente"])
        + "</span></div><p>" + html.escape(c["responsable"] or "Sin responsable") + " · "
        + html.escape(_fmt(c["valor_mensual"])) + " al mes · " + html.escape(c["que_decirle"]) + "</p></div>"
        for c in llamadas) + "</div>"
    if not llamadas:
        cuerpo_llamadas = "<div class='pl-vacio'>No hay clientes dormidos, en riesgo o perdidos.</div>"
    br = _barras(a["por_responsable"], "valor_mensual", "responsable")
    grandes = a["tabla"].nlargest(10, "valor_m0")
    total = a["total_m0"] or 1
    top_barras = [{"nombre": r["cliente"], "valor": f"{_fmt(r['valor_m0'])} · {r['valor_m0']/total:.1%}",
                   "w": max(2, r["valor_m0"] / max(float(grandes["valor_m0"].max()), 1) * 100), "tono": ""}
                  for _, r in grandes.iterrows()]
    P.grilla([
        P.tarjeta("Clientes activos mes a mes", G.columnas_meses(act, _fmt),
                  lectura=[f"Clientes con al menos una compra cada mes; {a['m0_txt']} es el último mes completo."]),
        P.tarjeta("Cómo están tus clientes", G.barras_h(bars_seg),
                  lectura=["Cada cliente va en un solo segmento (la barra es cuántos). En dormidos, en riesgo y "
                           "perdidos, la cifra es lo que dejan de comprar al mes."]),
        P.tarjeta("A quién llamar primero", cuerpo_llamadas, toda=True,
                  lectura=["Dormidos y en riesgo van primero por valor mensual; después, los perdidos recientes."]),
        P.tarjeta("Por responsable", G.barras_h(br),
                  lectura=["Valor mensual en juego que corresponde a cada responsable."]),
        P.tarjeta("De quién depende el negocio", G.pareto((a["concentracion"] or {}).get("puntos", []),
                  (a["concentracion"] or {}).get("parte", 0)) if (a["concentracion"] or {}).get("puntos")
                  else G.barras_h(top_barras),
                  lectura=[_lectura_concentracion(a)]),
        P.tarjeta("Qué hacer", P.acciones(lectura["que_hacer"]), toda=True),
    ])
    with P.detalle():
        opciones_cliente = [c for c in C._candidatas(df, schema) if C.CUENTA_RE.search(str(c))
                            and df[c].nunique(dropna=True) >= 12]
        elegido = st.selectbox("Columna de cliente", opciones_cliente, index=opciones_cliente.index(cliente),
                               key="clientes_col_cliente")
        opciones_resp = [""] + [c for c in df.columns if c != elegido]
        actual_resp = responsable if responsable in opciones_resp else ""
        elegido_resp = st.selectbox("Columna de responsable", opciones_resp,
                                    index=opciones_resp.index(actual_resp), key="clientes_col_responsable")
        if elegido != cliente or elegido_resp != (responsable or ""):
            a = C.analisis_clientes(df, schema, metrica, elegido, elegido_resp)
        tabla = a["tabla"].copy()
        st.dataframe(tabla, use_container_width=True, hide_index=True)
        st.download_button("Descargar Excel", _excel(tabla), "clientes.xlsx",
                           "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                           key="clientes_descargar_excel")
