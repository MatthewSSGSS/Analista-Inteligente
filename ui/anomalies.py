"""«🚨 Anomalías» y «💵 Finanzas» del modo Analista, con la plantilla de lectura
(ui/components/plantilla.py): conclusión, cifras, gráficos con su «qué dice», qué hacer y el
detalle (las tablas) plegado.

`render_anomalies` recibe las anomalías DETECTADAS (`dashboard["anomalies"]`, de
core/anomalies.detect) y los datos para dar contexto a cada caso (antes la vista decía «684
posibles anomalías»: todos los registros). La lectura vive en core/anomalies.lectura_anomalias.

`render_finanzas` lee la plata del archivo (core/finanzas.lectura_financiera): ingresos,
margen, costos, ticket, dónde se gana y dónde se pierde. Sin cifras de plata, la tabla de
estadística de siempre.
"""
from core.diagnostics import miles
import pandas as pd
import streamlit as st

from ui.components import graficos_svg as G
from ui.components import plantilla as P
from core.gramatica import cantidad_de
from core.idioma import fecha_larga, idioma, pct, t, unir_lista


def _fmt(v) -> str:
    from core.diagnostics import _fmt as fmt
    try:
        return fmt(float(v))
    except (TypeError, ValueError):
        return str(v)


def _contexto(datos, fila: int, schema: dict, columna: str) -> str:
    """Fecha y un par de datos del registro, para saber de quién es el valor."""
    if datos is None or fila not in datos.index:
        return t("Fila {fila} del archivo", fila=fila + 1)
    reg = datos.loc[fila]
    partes = []
    for d in (schema or {}).get("dates", []):
        if d in datos.columns and d != columna:
            fecha = pd.to_datetime(reg.get(d), errors="coerce")
            if pd.notna(fecha):
                partes.append(fecha_larga(fecha) if idioma() == "en" else f"{fecha:%d/%m/%Y}")
                break
    for c in (schema or {}).get("categorical", []) or []:
        valor = str(reg.get(c)).strip() if c in datos.columns and c != columna and pd.notna(reg.get(c)) else ""
        # Sin repetir lo que ya dice otro dato («Ximena Díaz Ortiz · Ximena»).
        if valor and not any(valor.lower() in x.lower() or x.lower() in valor.lower() for x in partes):
            partes.append(valor)
        if len(partes) >= 3:
            break
    return " · ".join(partes) or t("Fila {fila} del archivo", fila=fila + 1)


def _datos_anomalias(anomalias, schema, datos) -> dict:
    a = anomalias if isinstance(anomalias, pd.DataFrame) else pd.DataFrame()
    n = len(a)
    datos_n = len(datos) if datos is not None else 0
    columnas, casos = [], []
    if n:
        conteo = a.groupby("columna").size().sort_values(ascending=False)
        tope = int(conteo.max()) or 1
        for col, cuantos in conteo.items():
            tipos = a[a["columna"] == col]["tipo"].value_counts()
            columnas.append({"n": str(col), "cuantos": int(cuantos), "ancho": round(cuantos / tope * 100, 1),
                             "tipos": " · ".join(f"{t(tipo).lower()}: {k}" for tipo, k in tipos.items())})
        # Los más alejados de lo normal primero (en rangos intercuartílicos).
        rangos = {}
        for col in a["columna"].unique():
            if datos is not None and col in datos.columns:
                v = pd.to_numeric(datos[col], errors="coerce").dropna()
                if len(v):
                    q1, q3 = v.quantile([.25, .75])
                    rangos[col] = (float(v.min()), float(v.max()), float(q1), float(q3), float(v.median()))
        def distancia(f):
            r = rangos.get(f["columna"])
            val = pd.to_numeric(pd.Series([f["valor"]]), errors="coerce").iloc[0]
            if r is None or pd.isna(val):
                return 0.0
            iqr = (r[3] - r[2]) or 1
            return abs(float(val) - r[4]) / iqr
        ordenadas = sorted(a.to_dict("records"), key=distancia, reverse=True)[:12]
        for f in ordenadas:
            col = f["columna"]
            caso = {"col": str(col), "tipo": t(f["tipo"]), "contexto": _contexto(datos, int(f["fila"]), schema, col),
                    "x": None}
            val = pd.to_numeric(pd.Series([f["valor"]]), errors="coerce").iloc[0]
            if pd.isna(val):
                caso["valor"] = t("Vacía") if f["tipo"] == "Fecha sospechosa" else str(f["valor"])
            else:
                caso["valor"] = _fmt(val)
                r = rangos.get(col)
                if r:
                    lo_v, hi_v, q1, q3, _ = r
                    ancho = (hi_v - lo_v) or 1
                    normal_lo, normal_hi = max(lo_v, q1 - 1.5 * (q3 - q1)), min(hi_v, q3 + 1.5 * (q3 - q1))
                    pos = lambda v: round(max(0.0, min(100.0, (v - lo_v) / ancho * 100)), 1)  # noqa: E731
                    caso.update({"x": pos(float(val)), "lo": pos(normal_lo), "hi": pos(normal_hi),
                                 "rango": f"{_fmt(normal_lo)} – {_fmt(normal_hi)}",
                                 "fuera": "arriba" if val > normal_hi else "abajo" if val < normal_lo else ""})
            casos.append(caso)
        principal = columnas[0]
        titular = t(
            "{cantidad} valores fuera de lo normal en {columnas}; la que más tiene es {principal} ({casos}).",
            cantidad=miles(n), columnas=cantidad_de(len(columnas), "columna"),
            principal=principal["n"], casos=principal["cuantos"],
        )
    else:
        titular = t("Ningún valor se sale de lo normal con los filtros actuales.")
    return {"total": miles(n), "total_n": n, "registros": miles(datos_n), "titular": titular,
            "columnas": columnas, "casos": casos}


def _item_caso(c: dict) -> dict:
    fuera = {"arriba": t(
        "Por encima de lo normal",
    ), "abajo": t(
        "Por debajo de lo normal",
    )}.get(c.get("fuera"), c["tipo"])
    texto = c["contexto"] + (t(" · lo normal: {rango}", rango=c['rango']) if c.get("rango") else "")
    return {"chip": fuera, "titulo": t(
        "**{valor}** en {columna}",
        valor=c['valor'],
        columna=c['col'],
    ), "texto": texto,
            "tono": "mal" if c.get("fuera") else "alerta"}


def tabla_descarga_anomalias(anomalias):
    if idioma() == "es":
        return anomalias
    return anomalias.assign(tipo=anomalias["tipo"].map(t)).rename(columns=t)


def render_anomalies(anomalias, schema=None, datos=None):
    from ui import cache_datos as CD
    P.estilos()
    esquema = schema or {}
    metrica = esquema.get("primary_metric")
    fecha = next(iter(esquema.get("dates", []) or []), None)
    clave = CD.firma(datos, esquema, metrica, fecha, "anomalias")
    L = CD.lectura_anomalias(clave, anomalias, datos, esquema)
    D = _datos_anomalias(anomalias, schema, datos)
    st.markdown(P.conclusion(t(
        "Anomalías · valores fuera de lo normal",
    ), L["titular"], L["texto"], L["estado"],
                             lado_html=P.numero(miles(L['n']), t("fuera de lo normal")) if L["n"] else ""),
                unsafe_allow_html=True)
    if not L["n"]:
        return
    st.markdown(P.cifras(L["cifras"]), unsafe_allow_html=True)
    tarjetas = [P.tarjeta(t("Los casos más extremos"), P.items([_item_caso(c) for c in D["casos"][:8]]),
                          sub=t("los más lejos de lo normal de su columna · con de quién son"), ancha=True)]
    if L["acciones"]:
        tarjetas.append(P.tarjeta(t("Qué hacer"), P.acciones(L["acciones"])))
    tarjetas.append(P.tarjeta(t(
        "En qué columnas",
    ), G.barras_h(L["por_columna"]), sub=t("cuántos valores fuera de lo normal tiene cada una"),
                              lectura=[t(
                                  "Tipos: {tipos}.",
                                  tipos=", ".join(L["tipos"]) if idioma() == "es" else unir_lista(L["tipos"]),
                              )]))
    if L["donde"]:
        tarjetas.append(P.tarjeta(t(
            "De quién son · por {dimension}",
            dimension=L['donde']['dim'],
        ), G.barras_h(L["donde"]["filas"]),
                                  sub=t(
                                      "en rojo, quien tiene más anomalías de las que le tocan por su "
                                      "tamaño",
                                  ),
                                  lectura=L["donde"]["lectura"]))
    P.grilla(tarjetas)
    with P.detalle(t("📋 Todas las anomalías, en tabla")):
        rotulos = {"fila": t("fila"), "columna": t("columna"), "tipo": t("tipo"), "valor": t("valor")}
        st.dataframe(anomalias.assign(tipo=anomalias["tipo"].map(t)), column_config=rotulos, width="stretch")
        st.download_button(t(
            "⬇️ Descargar (CSV)",
        ), tabla_descarga_anomalias(anomalias).to_csv(index=False).encode("utf-8-sig"),
                           t("anomalias.csv"), "text/csv", key="anom_csv")


def render_finanzas(estadisticas, schema=None, datos=None, dashboard=None):
    """La plata del archivo (vista «💵 Finanzas» del modo Analista)."""
    from ui import cache_datos as CD
    from core.diagnostics import _fmt as fmt
    P.estilos()
    esquema = schema or {}
    metrica = (dashboard or {}).get("primary_metric")
    fecha = next(iter(esquema.get("dates", []) or []), None)
    clave = CD.firma(datos, esquema, metrica, fecha, "finanzas")
    L = CD.lectura_financiera(clave, datos, esquema, dashboard) if datos is not None else None
    if L is None:
        st.markdown(P.conclusion(t("Finanzas"), t("Este archivo no trae cifras de plata (ingresos, costos o utilidad)."),
                                 t(
                                     "Abajo, cómo se reparte cada cifra numérica.",
                                 ), "neutro"), unsafe_allow_html=True)
        _tabla_estadistica(estadisticas)
        return
    lado = P.numero(pct(L["margen"] * 100, 0), t("de margen")) if L.get("margen") is not None else ""
    st.markdown(P.conclusion(t(
        "Finanzas · {mes}",
        mes=L['mes'],
    ), L["titular"], L["texto"], L["estado"], lado_html=lado),
                unsafe_allow_html=True)
    st.markdown(P.cifras(L["cifras"]), unsafe_allow_html=True)
    tarjetas = []
    if L["ingresos"]:
        tarjetas.append(P.tarjeta(t(
            "{metrica} mes a mes",
            metrica=L['columnas']['ingreso'],
        ), G.columnas_meses(L["ingresos"], fmt),
                                  sub=t(
                                      "el mes a medias va en punto hueco",
                                  ), ancha=True, lectura=L["lectura_ingresos"]))
    if L["acciones"]:
        tarjetas.append(P.tarjeta(t("Qué hacer"), P.acciones(L["acciones"])))
    if L["margen_meses"]:
        tarjetas.append(P.tarjeta(t(
            "El margen mes a mes",
        ), G.columnas_meses(L["margen_meses"], lambda v: pct(v, 0)),
                                  sub=t("utilidad sobre ingreso, cada mes"), ancha=True))
    if L["por_dim"]:
        pdim = L["por_dim"]
        tarjetas.append(P.tarjeta(pdim["titulo"], G.barras_h(pdim["filas"], pdim.get("marca"), pdim["texto_marca"]),
                                  sub=pdim["sub"], lectura=pdim["lectura"]))
    if L["concentracion"]:
        c = L["concentracion"]
        tarjetas.append(P.tarjeta(t(
            "De cuántos depende el ingreso · {dimension}",
            dimension=c['dim'],
        ), G.pareto(c["puntos"], c["parte"]),
                                  sub=t(
                                      "los {cantidad} que movieron algo",
                                      cantidad=c['n'],
                                  ), lectura=c["lectura"]))
    if L["reparto"]:
        tarjetas.append(P.tarjeta(t("Cómo se reparten los montos"), G.que_dice(L["reparto"])))
    P.grilla(tarjetas)
    with P.detalle(t("📋 La estadística de cada cifra (media, mediana, cuartiles)")):
        _tabla_estadistica(estadisticas)
    st.caption(t(
        "Las cifras se reconocen por su papel (ingreso, costo, utilidad, cantidad): no se presupone que el "
        "archivo sea de ventas.",
    ))


def _tabla_estadistica(estadisticas) -> None:
    if isinstance(estadisticas, pd.DataFrame) and not estadisticas.empty:
        rotulos = {"Columna": t("Columna"), "Media": t("Media"), "Mediana": t("Mediana")}
        st.dataframe(estadisticas, column_config=rotulos, width="stretch", hide_index=True)
    else:
        st.info(t("No hay métricas numéricas para resumir."))
