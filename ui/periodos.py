"""Vista para comparar dos periodos y sus causas."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from core import periodos
from core.diagnostics import _fmt
from ui.components import graficos_svg as G
from ui.components import plantilla as P
from ui import cache_datos as CD
from ui.layouts.tabs import VISTA_PERIODOS
from core.idioma import idioma, t, unir_lista


def _nombre(preset_id, lista):
    return next((p["nombre"] for p in lista if p["id"] == preset_id), t("Periodo elegido"))


def _seleccion(df, schema):
    fecha = next((c for c in schema.get("dates", []) if c in df), None)
    clave = CD.firma(df, schema, fecha=fecha)
    lista = CD.presets_periodos(clave, df, schema)
    if not lista:
        return None, None
    opciones = [p["id"] for p in lista] + ["elegir"]
    nombres = {p["id"]: p["nombre"] for p in lista}
    nombres["elegir"] = t("Elegir fechas")
    actual = st.session_state.get("periodos_sel", "semana")
    if actual not in opciones:
        actual = opciones[0]
    elegido = st.radio(t("Periodo"), opciones, index=opciones.index(actual), horizontal=True,
                       format_func=lambda x: nombres[x], key="periodos_control",
                       label_visibility="collapsed")
    st.session_state["periodos_sel"] = elegido
    if elegido != "elegir":
        return next(p for p in lista if p["id"] == elegido), lista
    fechas = pd.to_datetime(df[next(c for c in schema.get("dates", []) if c in df.columns)],
                            errors="coerce").dropna()
    minimo, maximo = fechas.min().date(), fechas.max().date()
    guardados = st.session_state.get("periodos_rangos", {})
    valor_a = guardados.get("a", (minimo, maximo))
    valor_b = guardados.get("b", (minimo, maximo))
    valor_a = tuple(pd.Timestamp(x).date() for x in valor_a)
    valor_b = tuple(pd.Timestamp(x).date() for x in valor_b)
    col_a, col_b = st.columns(2)
    rango_a = col_a.date_input(t("Referencia: desde y hasta"), value=valor_a,
                               min_value=minimo, max_value=maximo, key="periodos_rango_a")
    rango_b = col_b.date_input(t("Periodo actual: desde y hasta"), value=valor_b,
                               min_value=minimo, max_value=maximo, key="periodos_rango_b")
    if not isinstance(rango_a, tuple) or len(rango_a) != 2 or not isinstance(rango_b, tuple) or len(rango_b) != 2:
        return None, lista
    st.session_state["periodos_rangos"] = {"a": rango_a, "b": rango_b}
    return {"id": "elegir", "nombre": t("Periodo elegido"),
            "a": (rango_a[0], rango_a[1]), "b": (rango_b[0], rango_b[1])}, lista


def _grafico_dia(c) -> str:
    """Acumulado día a día de los dos periodos, alineados por el día del periodo (1, 2, 3…)."""
    def acumulado(serie, desde):
        x = pd.DataFrame(serie)
        if x.empty:
            return []
        x["dia"] = (pd.to_datetime(x["fecha"]) - pd.Timestamp(desde)).dt.days + 1
        x = x.groupby("dia")["valor"].sum().sort_index().cumsum()
        return [(int(d), float(v)) for d, v in x.items()]

    actual, referencia = acumulado(c["serie_b"], c["b"][0]), acumulado(c["serie_a"], c["a"][0])
    if not actual and not referencia:
        return ""
    curva = {"dias_mes": max(c["dias_cal_a"], c["dias_cal_b"], 2), "actual": actual, "anterior": referencia,
             "meta_curva": [], "meta": None, "proyeccion": None, "nombre_anterior": t("referencia")}
    return G.linea_acumulada(curva, _fmt)


def _tabla_dim(dimension):
    filas = dimension.get("elementos", [])
    if not filas:
        st.caption(t("No hay elementos con movimiento para mostrar."))
        return
    tabla = pd.DataFrame(filas)
    for columna in ("a", "b", "cambio"):
        tabla[columna] = tabla[columna].map(_fmt)
    tabla["porcentaje"] = tabla["porcentaje"].map(lambda x: t("{numero} %", numero=f"{x:+.1f}"))
    rotulos = {"nombre": t("Elemento"), "a": t("Referencia"), "b": t("Periodo actual"),
               "cambio": t("Cambio"), "porcentaje": t("% del cambio")}
    st.dataframe(tabla, column_config=rotulos, hide_index=True, width="stretch")


def render_periodos(df, schema, dashboard):
    """Muestra la lectura de dos rangos, con los detalles al final."""
    P.estilos()
    st.markdown(f"### {t(VISTA_PERIODOS)}")
    seleccionado, lista = _seleccion(df, schema)
    if not seleccionado:
        st.info(t("No hay fechas suficientes para comparar periodos."))
        return
    metrica = dashboard.get("primary_metric") or schema.get("metrica_preferida")
    if metrica not in df.columns:
        metrica = next((c for c in schema.get("metrics", []) if c in df.columns), None)
    if not metrica:
        st.info(t("No encontré una métrica para comparar."))
        return
    fecha = next((c for c in schema.get("dates", []) if c in df), None)
    clave = CD.firma(df, schema, metrica, fecha, seleccionado["a"], seleccionado["b"])
    c = CD.comparar_periodos(clave, df, schema, metrica, seleccionado["a"], seleccionado["b"], None)
    if not c:
        st.info(t("Los rangos elegidos no tienen datos en ambos periodos."))
        return
    c["preset"] = seleccionado.get("id")
    lectura = periodos.lectura_periodos(c)
    st.markdown(P.conclusion(t("Comparación de periodos"), lectura["titular"], lectura["texto"],
                             lectura["tono"]), unsafe_allow_html=True)
    st.markdown(P.cifras(lectura["cifras"]), unsafe_allow_html=True)
    prim = c["dimensiones"][0] if c["dimensiones"] else None
    lectura_dia = [t("Lo acumulado de cada periodo, día por día del periodo (día 1, 2, 3…).")]
    if c.get("dias_b", 0) < c.get("dias_cal_b", 0) * 0.5:
        lectura_dia.append(t(
            "El periodo actual tiene pocos días con datos (p. ej. un corte acumulado con una sola fecha): "
            "mira el total más que la forma de la curva.",
        ))
    P.grilla([P.tarjeta(t("Día a día"), _grafico_dia(c), lectura=lectura_dia, toda=True)])
    if prim:
        movimientos = prim["empujan"][:3] + prim["frenan"][:3]
        tope = max((abs(e["cambio"]) for e in movimientos), default=1) or 1
        lineas = [{"nombre": e["nombre"], "valor": _fmt(e["cambio"]),
                   "w": abs(e["cambio"]) / tope * 100,
                   "tono": "bien" if e["cambio"] >= 0 else "mal"} for e in movimientos]
        st.markdown(P.titulo(t("Quién empujó y quién frenó"), prim["etiqueta"]), unsafe_allow_html=True)
        st.markdown(G.barras_h(lineas, texto_marca=t("cambio")), unsafe_allow_html=True)
        raiz = c.get("causa_raiz") or {}
        if raiz.get("nodos"):
            detalles = []
            for nodo in raiz["nodos"][:2]:
                detalle = nodo.get("detalle") or {}
                partes = ", ".join(f"{x['nombre']} ({_fmt(x['delta'])})"
                                    for x in detalle.get("segmentos", [])[:2])
                if partes:
                    etiqueta = detalle.get("etiqueta", detalle.get("dimension"))
                    detalles.append({"titulo": nodo["nombre"],
                                     "texto": t(
                                         "Dentro de {dimension}: {partes}.",
                                         dimension=etiqueta,
                                         partes=partes,
                                     )})
            if detalles:
                st.markdown(P.titulo(t("Dónde empezó el cambio")), unsafe_allow_html=True)
                st.markdown(P.acciones(detalles), unsafe_allow_html=True)
        nuevos = prim["nuevos"]
        dejaron = prim["dejaron"]
        def nombres(filas):
            valores = [x["nombre"] for x in filas[:8]]
            return (", ".join(valores) if idioma() == "es" else unir_lista(valores)) or t("ninguno")

        cuerpo = ("<p><b>" + G.e(t("Nuevos:")) + "</b> " + G.e(nombres(nuevos))
                  + "</p><p><b>" + G.e(t("No aparecieron:")) + "</b> " + G.e(nombres(dejaron)) + "</p>")
        st.markdown(P.tarjeta(t("Nuevos y que no aparecieron"), cuerpo), unsafe_allow_html=True)
    if c.get("palanca"):
        p = c["palanca"]
        st.markdown(P.tarjeta(t("Volumen o ticket"),
                              t(
                                  "Volumen: <b>{volumen}</b> · ticket: <b>{ticket}</b>. La suma es "
                                  "{total}.",
                                  volumen=G.e(_fmt(p['efecto_volumen'])),
                                  ticket=G.e(_fmt(p['efecto_ticket'])),
                                  total=_fmt(p['efecto_volumen'] + p['efecto_ticket']),
                              )),
                    unsafe_allow_html=True)
    st.markdown(P.titulo(t("Qué hacer")), unsafe_allow_html=True)
    st.markdown(P.acciones(lectura["que_hacer"]), unsafe_allow_html=True)
    with P.detalle(t("Detalle por dimensión")):
        for dimension in c["dimensiones"][1:]:
            with st.expander(dimension["etiqueta"]):
                _tabla_dim(dimension)
        if prim:
            with st.expander(t("Tabla completa · {dimension}", dimension=prim['etiqueta'])):
                _tabla_dim(prim)
