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
from ui import cache_datos as CD
from core.idioma import idioma, pct, t, unir_lista


_TONO = {"dormido": "mal", "perdido": "mal", "en_riesgo": "alerta", "nuevo": "bien",
         "recuperado": "bien", "fiel": "bien", "activo": "neutro"}


def _segmento(codigo):
    return {
        "dormido": t("dormido"), "en_riesgo": t("en riesgo"), "perdido": t("perdido"),
        "nuevo": t("nuevo"), "recuperado": t("recuperado"), "fiel": t("fiel"), "activo": t("activo"),
    }[codigo]


def _barras(filas, valor, nombre, tono=None):
    maximo = max((float(f.get(valor, 0) or 0) for f in filas), default=0) or 1.0
    return [{"nombre": str(f[nombre]), "valor": _fmt(f.get(valor, 0)),
             "w": max(2.0, float(f.get(valor, 0) or 0) / maximo * 100) if f.get(valor) else 0,
             "tono": tono(f) if tono else ""} for f in filas]


def _tabla_descarga(tabla):
    if idioma() == "es":
        return tabla
    return tabla.assign(segmento=tabla["segmento"].map(_segmento)).rename(columns=t)


def _excel(tabla):
    salida = io.BytesIO()
    with pd.ExcelWriter(salida, engine="openpyxl") as escritor:
        _tabla_descarga(tabla).to_excel(escritor, index=False, sheet_name=t("Clientes"))
    return salida.getvalue()


def _lectura_concentracion(a) -> str:
    c = a.get("concentracion") or {}
    if not c.get("puntos"):
        return t("Los 10 clientes más grandes de {mes} y su parte de la venta.", mes=a['m0_txt'])
    return t(
        "El {quintil} de los clientes ({top} de {total}) hace el {parte} de la venta de {mes}; "
        "el más grande, {lider}, el {parte_lider}.",
        quintil=pct(20, 0), top=c["top_n"], total=c["n"], parte=pct(c["parte"] * 100, 0),
        mes=a["m0_txt"], lider=c["lider"], parte_lider=pct(c["lider_parte"] * 100, 0),
    )



def _tabla_retencion(r):
    if not r:
        return ""
    columnas = (("nuevos", t("Nuevos")), ("mas_1", t("+1 mes")), ("mas_2", t("+2 meses")),
                ("mas_3", t("+3 meses")), ("mas_6", t("+6 meses")))
    titulos = "".join("<th>" + G.e(titulo) + "</th>" for _, titulo in columnas)

    def celda(valor, negrita=False):
        if valor is None:
            return "<td>—</td>"
        estilo = "font-weight:700;" if negrita else ""
        if isinstance(valor, int):
            texto = str(valor)
        else:
            texto = pct(valor * 100, 0)
            nivel = max(0, min(100, round(valor * 100)))
            estilo += f"background:color-mix(in srgb, var(--vista) {nivel}%, var(--panel));"
        atributo = " style=\"" + estilo.rstrip(";") + "\"" if estilo else ""
        return "<td" + atributo + ">" + G.e(texto) + "</td>"

    filas = []
    for c in r["camadas"][-12:]:
        celdas = "".join(celda(c.get(clave)) for clave, _ in columnas)
        filas.append("<tr><th>" + G.e(c["mes_txt"]) + "</th>" + celdas + "</tr>")
    tipico = "".join(celda(r["tipico"].get(clave), negrita=True) for clave, _ in columnas)
    filas.append(f'<tr class="tipico"><th>{G.e(t("Típico"))}</th>' + tipico + "</tr>")
    return ('<div class="retencion-scroll"><table class="retencion-tabla"><thead><tr>'
            + f'<th>{G.e(t("Camada"))}</th>' + titulos + "</tr></thead><tbody>"
            + "".join(filas) + "</tbody></table></div>")


def _tarjeta_sin_segunda(filas):
    primeras = (filas or [])[:10]
    if not primeras:
        cuerpo = "<div class='pl-vacio'>" + G.e(t(
            "No hay clientes recientes esperando su segunda compra.",
        )) + "</div>"
    else:
        cuerpo = "<div class='pl-items'>" + "".join(
            "<div class='pl-item alerta'><div class='top'><span class='chip'>" + G.e(c["primer_mes_txt"])
            + "</span><span class='t'>" + G.e(c["cliente"])
            + "</span></div><p>" + G.e(c["responsable"] or t("Sin responsable")) + " · "
            + G.e(_fmt(c["valor_primera_compra"])) + " · " + G.e(c["que_decirle"]) + "</p></div>"
            for c in primeras) + "</div>"
    return cuerpo

def render_clientes(df, schema, dashboard):
    P.estilos()
    metrica = dashboard.get("primary_metric") if dashboard else None
    cliente = C.columna_cliente(df, schema)
    if not cliente:
        return
    responsable = C.columna_responsable(df, schema, cliente)
    fecha = next((c for c in schema.get("dates", []) if c in df), None)
    clave = CD.firma(df, schema, metrica, fecha, cliente, responsable)
    a = CD.analisis_clientes(clave, df, schema, metrica, cliente, responsable)
    if not a:
        return
    lectura = C.lectura_clientes(a)
    r = CD.retencion(clave, df, schema, metrica, cliente, responsable)
    lectura_r = C.lectura_retencion(r) if r else None
    if r and r.get("diferencia_recientes") is not None and r["diferencia_recientes"] < 0:
        llamar_nuevos = [c["cliente"] for c in r["sin_segunda"][:3]]
        if llamar_nuevos:
            nombres = ", ".join(llamar_nuevos) if idioma() == "es" else unir_lista(llamar_nuevos)
            lectura["que_hacer"].insert(0, {"titulo": t(
                "Llamar para la segunda compra a {clientes}", clientes=nombres),
                                            "texto": t("Priorizar a los nuevos que aún no han vuelto."),
                                            "tono": "mal", "monto": str(len(llamar_nuevos))})
            lectura["que_hacer"] = lectura["que_hacer"][:4]
    st.markdown(P.conclusion(t("Clientes · recuperación y cuidado"), lectura["titular"], lectura["texto"],
                             lectura["estado"], lado_html=P.numero(_fmt(sum(
                                 a["segmentos"].get(s, {}).get("valor_mensual", 0) for s in ("dormido", "en_riesgo"))),
                                 t("al mes en juego"))), unsafe_allow_html=True)
    st.markdown(P.cifras(lectura["cifras"]), unsafe_allow_html=True)

    act = [{"mes": m["mes"], "valor": m["valor"], "parcial": m["parcial"],
            "valor_txt": str(m["valor"])} for m in a["activos_por_mes"]]
    filas_seg = []
    orden = ("dormido", "en_riesgo", "perdido", "nuevo", "recuperado", "fiel", "activo")
    for segmento in orden:
        fila = a["segmentos"].get(segmento, {"clientes": 0, "valor_mensual": 0})
        filas_seg.append({"nombre": _segmento(segmento), "clientes": fila["clientes"],
                          "valor": fila["valor_mensual"], "tono": _TONO[segmento]})
    # La barra es cuántos clientes hay en cada segmento; el valor al mes solo donde hay algo en juego.
    max_seg = max((f["clientes"] for f in filas_seg), default=0) or 1
    bars_seg = [{"nombre": f["nombre"],
                 "valor": (t("{clientes} · {valor} al mes", clientes=f["clientes"], valor=_fmt(f["valor"]))
                           if f["valor"] else str(f["clientes"])),
                 "w": max(2, f["clientes"] / max_seg * 100) if f["clientes"] else 0, "tono": f["tono"]} for f in filas_seg]
    llamadas = a["llamar"][:10]
    cuerpo_llamadas = "<div class='pl-items'>" + "".join(
        "<div class='pl-item mal'><div class='top'><span class='chip'>" + html.escape(_segmento(c["segmento"]))
        + "</span><span class='t'>" + html.escape(c["cliente"])
        + "</span></div><p>" + html.escape(c["responsable"] or t("Sin responsable")) + " · "
        + html.escape(t("{valor} al mes", valor=_fmt(c["valor_mensual"])))
        + " · " + html.escape(c["que_decirle"]) + "</p></div>"
        for c in llamadas) + "</div>"
    if not llamadas:
        cuerpo_llamadas = "<div class='pl-vacio'>" + G.e(t(
            "No hay clientes dormidos, en riesgo o perdidos.",
        )) + "</div>"
    br = _barras(a["por_responsable"], "valor_mensual", "responsable")
    grandes = a["tabla"].nlargest(10, "valor_m0")
    total = a["total_m0"] or 1
    top_barras = [{"nombre": r["cliente"], "valor": f"{_fmt(r['valor_m0'])} · {r['valor_m0']/total:.1%}",
                   "w": max(2, r["valor_m0"] / max(float(grandes["valor_m0"].max()), 1) * 100), "tono": ""}
                  for _, r in grandes.iterrows()]
    st.markdown("<style>.retencion-scroll{overflow-x:auto;max-width:100%;overscroll-behavior-x:contain;"+
                "-webkit-overflow-scrolling:touch}.retencion-tabla{border-collapse:collapse;"+
                "min-width:620px;width:100%;"+
                "font-size:.92rem}.retencion-tabla th,.retencion-tabla td{padding:.62rem .7rem;text-align:right;"+
                "border-bottom:1px solid var(--line)}"+
                ".retencion-tabla th:first-child{text-align:left;white-space:nowrap}"+
                ".retencion-tabla thead{position:sticky;top:0}.retencion-tabla .tipico{font-weight:700}</style>",
                unsafe_allow_html=True)
    P.grilla([
        P.tarjeta(t("Clientes activos mes a mes"), G.columnas_meses(act, _fmt),
                  lectura=[t(
                      "Clientes con al menos una compra cada mes; {mes} es el último mes completo.",
                      mes=a['m0_txt'],
                  )]),
        P.tarjeta(t("Cómo están tus clientes"), G.barras_h(bars_seg),
                  lectura=[t(
                      "Cada cliente va en un solo segmento (la barra es cuántos). En dormidos, en riesgo y "
                      "perdidos, la cifra es lo que dejan de comprar al mes.",
                  )]),
        P.tarjeta(t("A quién llamar primero"), cuerpo_llamadas, toda=True,
                  lectura=[t(
                      "Dormidos y en riesgo van primero por valor mensual; después, los perdidos "
                      "recientes.",
                  )]),
        *([P.tarjeta(t("¿Se quedan los nuevos?"), _tabla_retencion(r), toda=True,
                     lectura=lectura_r["frases"])] if r and lectura_r else []),
        *([P.tarjeta(t("Nuevos sin segunda compra"), _tarjeta_sin_segunda(r["sin_segunda"]), toda=True,
                     lectura=[t(
                         "Los 10 primeros, ordenados por el valor de su primera compra.",
                     )])] if r else []),
        P.tarjeta(t("Por responsable"), G.barras_h(br),
                  lectura=[t("Valor mensual en juego que corresponde a cada responsable.")]),
        P.tarjeta(t("De quién depende el negocio"), G.pareto((a["concentracion"] or {}).get("puntos", []),
                  (a["concentracion"] or {}).get("parte", 0)) if (a["concentracion"] or {}).get("puntos")
                  else G.barras_h(top_barras),
                  lectura=[_lectura_concentracion(a)]),
        P.tarjeta(t("Qué hacer"), P.acciones(lectura["que_hacer"]), toda=True),
    ])
    with P.detalle():
        opciones_cliente = [c for c in C._candidatas(df, schema) if C.es_columna_cliente(c, schema)
                            and df[c].nunique(dropna=True) >= 12]
        elegido = st.selectbox(t(
            "Columna de cliente",
        ), opciones_cliente, index=opciones_cliente.index(cliente),
                               key="clientes_col_cliente")
        opciones_resp = [""] + [c for c in df.columns if c != elegido]
        actual_resp = responsable if responsable in opciones_resp else ""
        elegido_resp = st.selectbox(t("Columna de responsable"), opciones_resp,
                                    index=opciones_resp.index(actual_resp), key="clientes_col_responsable")
        if elegido != cliente or elegido_resp != (responsable or ""):
            clave = CD.firma(df, schema, metrica, fecha, elegido, elegido_resp)
            a = CD.analisis_clientes(clave, df, schema, metrica, elegido, elegido_resp)
        tabla = a["tabla"].copy()
        rotulos = {
            "cliente": t("cliente"), "primer_mes": t("primer_mes"), "ultimo_mes": t("ultimo_mes"),
            "meses_activos_6": t("meses_activos_6"), "promedio_mensual": t("promedio_mensual"),
            "valor_m0": t("valor_m0"), "valor_mes_curso": t("valor_mes_curso"), "segmento": t("segmento"),
            "valor_mensual": t("valor_mensual"), "responsable": t("responsable"), "que_decirle": t("que_decirle"),
        }
        visible = tabla.assign(segmento=tabla["segmento"].map(
            lambda codigo: _segmento(codigo) if idioma() == "en" else codigo))
        st.dataframe(visible, column_config=rotulos, width="stretch", hide_index=True)
        st.download_button(t("Descargar Excel"), _excel(tabla), t("clientes.xlsx"),
                           "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                           key="clientes_descargar_excel")
        st.download_button(
            t("⬇️ Descargar CSV"), _tabla_descarga(tabla).to_csv(index=False).encode("utf-8-sig"),
            t("clientes.csv"), "text/csv", key="clientes_descargar_csv",
        )
