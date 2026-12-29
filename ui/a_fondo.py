"""«🔍 A fondo»: lo que no se le debe escapar a un analista.

Todo el cálculo vive en core/profundo.py; aquí solo se muestra. La vista recibe
la tabla YA filtrada por la barra lateral, así que el análisis se rehace sobre
lo que la persona está mirando (una región, un canal…).
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from core.diagnostics import _fmt
from core.profundo import item_hallazgo, lectura_a_fondo
from ui.components import graficos_svg as G
from ui.components import plantilla as P
from ui.layouts.tabs import ir_a, VISTA_ORGANIZAR
from core.idioma import t


_GRUPOS = {
    "Todo": None,
    "Alertas": {"calidad", "dejo", "cae", "depende", "negativa"},
    "Metas": {"meta", "depende"},  # idioma: no
    "Precio y mezcla": {"palanca"},
    "Lo que va bien": {"sube"},
}


def _calcular(df: pd.DataFrame, schema: dict, metrica) -> dict:
    # La misma caché que «📅 Mes a mes» y «🔔 Mis alertas» (ui/memoria.py): abrir una tras otra no recalcula.
    from ui.memoria import analisis
    return analisis(df, schema, metrica)


def _pct(v):
    return None if v is None or pd.isna(v) else float(v) * 100


def _tabla_tablero(r: dict) -> pd.DataFrame:
    filas = []
    for f in r["tablero"]:
        cumple = f.get("cumplimiento_mes")
        filas.append({
            t("Métrica"): f["metrica"] + (t(" ↓ mejor") if f.get("peor_si_sube") else ""),
            t("Mes"): _fmt(f["mes"]) if f["mes"] is not None else "—",
            "vs mes anterior": _pct(f["vs_mes_anterior"]),
            "vs año pasado": _pct(f["vs_anio_pasado"]),
            t("Acumulado año"): _fmt(f["acumulado"]) if f.get("acumulado") is not None else "—",
            "Acum. vs año pasado": _pct(f["acumulado_vs"]),
            "Últimos 3 meses vs 3 previos": _pct(f["ultimos3_vs"]),
            "Cumplimiento meta": _pct(cumple),
        })
    return pd.DataFrame(filas)


def _tabla_dimension(info: dict) -> pd.DataFrame:
    tabla = info["tabla"]
    # Con meta, el puesto es por cumplimiento (core/profundo): se dice en el encabezado.
    puesto = t("Puesto por cumplimiento") if info.get("posicion_por") == "cumplimiento" else t("Posición")
    out = pd.DataFrame({puesto: [t(
        "{puesto}.º de {total}",
        puesto=p,
        total=info["n"],
    ) for p in tabla["posicion"]],
                        info["etiqueta"]: tabla["segmento"],
                        t("Mes"): tabla["mes"].map(_fmt),
                        "vs mes anterior": tabla["vs_mes_anterior"].map(_pct)})
    for col, nombre in (("vs_anio_pasado", "vs año pasado"), ("acumulado", "Acumulado año"),
                        ("acumulado_vs", "Acum. vs año pasado"), ("cumplimiento_mes", "Cumplimiento mes"),
                        ("cumplimiento_acumulado", "Cumplimiento acumulado"), ("participacion", "Participación")):
        if col in tabla.columns:
            rotulo = t(nombre) if col == "acumulado" else nombre
            out[rotulo] = tabla[col].map(_fmt) if col == "acumulado" else tabla[col].map(_pct)
    return out


_PORCENTAJES = ["vs mes anterior", "vs año pasado", "Acum. vs año pasado", "Últimos 3 meses vs 3 previos",
                "Cumplimiento meta", "Cumplimiento mes", "Cumplimiento acumulado", "Participación"]


def _config(df: pd.DataFrame) -> dict:
    """Porcentajes con formato; lo que no aplica (sin meta, sin año pasado) queda vacío y no «None»."""
    for c in _PORCENTAJES:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return {c: st.column_config.NumberColumn(t(c), format="%.1f%%") for c in _PORCENTAJES if c in df.columns}


def _movimientos(r: dict, clave: str, columnas: dict) -> pd.DataFrame:
    etiquetas = {i["dimension"]: i["etiqueta"] for i in r["dimensiones"]}
    filas = []
    for d, items in (r["movimientos"].get(clave) or {}).items():
        for it in items:
            fila = {t("Dónde"): etiquetas.get(d, str(d)), t("Quién"): it["segmento"]}
            for k, (nombre, fmt) in columnas.items():
                v = it.get(k)
                fila[nombre] = fmt(v) if v is not None else "—"
            filas.append(fila)
    return pd.DataFrame(filas)


def render_a_fondo(df: pd.DataFrame, schema: dict, dashboard: dict | None = None) -> None:
    P.estilos()
    metrica = (dashboard or {}).get("primary_metric")
    with st.spinner(t("Revisando cada dimensión y cada métrica…")):
        try:
            r = _calcular(df, schema, metrica)
        except Exception as e:  # el análisis nunca debe tumbar el panel
            st.error(t("No se pudo hacer el análisis a fondo: {error}", error=e))
            return
    hallazgos = r["hallazgos"]
    L = lectura_a_fondo(r)

    # 1. Conclusión y 2. cifras
    st.markdown(P.conclusion(t("A fondo · todas las dimensiones y todos los indicadores"), L["titular"],
                             L["texto"] + t(
                                 " Se analiza lo que deja el filtro de la barra lateral.",
                             ), L["estado"],
                             lado_html=P.numero(str(L["n_alta"]), t(
                                 "para atender ya",
                             ))), unsafe_allow_html=True)
    st.markdown(P.cifras(L["cifras"]), unsafe_allow_html=True)
    if r.get("aviso"):
        st.info(r["aviso"])

    # 3. Lo que no se te debe escapar (con su filtro) y 4. qué hacer
    st.markdown(P.titulo(t(
        "Lo que no se te debe escapar",
    ), t(
        "mes contra mes anterior, mismo mes del año pasado, año corrido y últimos 3 meses · solo lo que se "
        "sale del ruido",
    )), unsafe_allow_html=True)
    if hallazgos:
        with st.container(key="af_filtro", horizontal=True, gap="small", vertical_alignment="center"):
            grupo = st.radio(t(
                "Ver",
            ), list(_GRUPOS), format_func=t, horizontal=True, key="af_grupo", label_visibility="collapsed")
            if any(h["tipo"] == "calidad" for h in hallazgos):
                st.button(t(
                    "🧹 Corregir el archivo",
                ), key="af_ir_organizar", on_click=ir_a, args=(VISTA_ORGANIZAR,))
        tipos = _GRUPOS[grupo]
        visibles = [h for h in hallazgos if tipos is None or h["tipo"] in tipos]
    else:
        visibles = []
    limite = 8
    tarjetas = [P.tarjeta(t(
        "Hallazgos · {cantidad}",
        cantidad=len(visibles),
    ), P.items([item_hallazgo(h) for h in visibles[:limite]],
                                                                 t(
                                                                     "Nada en este grupo: ningún segmento "
                                                                     "se aparta del grupo de forma "
                                                                     "sostenida.",
                                                                 )),
                          sub=(t(
                              "los {cantidad} más importantes · el resto, abajo",
                              cantidad=limite,
                          ) if len(visibles) > limite
                               else t("ordenados por importancia")), ancha=True)]
    if L["acciones"]:
        tarjetas.append(P.tarjeta(t("Qué hacer"), P.acciones(L["acciones"]), sub=t("lo urgente primero")))
    elif L["movimientos"]:
        tarjetas.append(P.tarjeta(t("Movimientos"), P.items(L["movimientos"]), sub=t("cuántos y quiénes, por tipo")))
    P.grilla(tarjetas)
    if len(visibles) > limite:
        with st.expander(t("Ver los otros {cantidad} hallazgos", cantidad=len(visibles) - limite)):
            st.markdown(P.items([item_hallazgo(h) for h in visibles[limite:]]), unsafe_allow_html=True)

    # Indicadores, por qué cambió, de cuántos depende, movimientos
    tarjetas = []
    if L["indicadores"]:
        tarjetas.append(P.tarjeta(t("Cómo va cada indicador"), P.items(L["indicadores"]),
                                  sub=t(
                                      "el mes contra el anterior; debajo, contra el año pasado, el año "
                                      "corrido, los últimos 3 meses y la meta",
                                  )))
    if L["mezcla"]:
        tarjetas.append(P.tarjeta(t(
            "Por qué cambió · {base}",
            base=L['mezcla']['base'],
        ), G.barras_h(L["mezcla"]["filas"]),
                                  sub=t(
                                      "volumen, mezcla y precio: las tres partes del cambio",
                                  ), lectura=L["mezcla"]["lectura"]))
    if L["concentracion"]:
        tarjetas.append(P.tarjeta(t("De cuántos depende el negocio"), G.que_dice(L["concentracion"])))
    if L["acciones"] and L["movimientos"]:
        tarjetas.append(P.tarjeta(t("Movimientos"), P.items(L["movimientos"]), sub=t("cuántos y quiénes, por tipo")))
    P.grilla(tarjetas)

    if not r["tablero"]:
        return

    # 5. Detalle
    with P.detalle(t("📋 Detalle para revisar las cifras: indicadores, dimensiones, movimientos y mezcla")):
        st.markdown(t("**Cómo va cada indicador**"))
        st.caption(t(
            "«↓ mejor» marca los indicadores donde bajar es bueno (quejas, devoluciones…). El cumplimiento "
            "solo aparece cuando el archivo trae la meta de ese indicador.",
        ))
        tb = _tabla_tablero(r)
        st.dataframe(tb, hide_index=True, width="stretch", column_config=_config(tb))
        if r["dimensiones"]:
            st.markdown(t("**Cada dimensión, segmento por segmento**"))
            opciones = {f"{i['etiqueta']} ({i['n']})": i for i in r["dimensiones"]}
            elegida = st.selectbox(t("Dimensión"), list(opciones), key="af_dimension")
            info = opciones[elegida]
            st.caption(t(
                "Los {cantidad} valores de «{dimension}», del mayor al menor en el mes. La posición y la "
                "participación se miden sobre los {total}.",
                cantidad=info['n'],
                dimension=info['etiqueta'],
                total=info['n'],
            ))
            td = _tabla_dimension(info)
            st.dataframe(td, hide_index=True, width="stretch", height=min(420, 38 + 35 * len(td)),
                         column_config=_config(td))
        st.markdown(t("**Movimientos**"))
        pestanas = st.tabs([t("Dejaron de registrar"), t("Caen más que el resto"), t("Crecen más que el resto"), t("Bajo la meta"),
                            t("Nuevos"), t("Recuperados")])
        pct = lambda v: f"{v * 100:+.0f}%"
        especificaciones = [
            ("dejaron", {"meses_sin": (t("Meses sin registrar"), str), "aporte_mes": (t("Aportaba al mes"), _fmt)}),
            ("caen", {"vs_anio_pasado": (t("vs año pasado"), pct), "exceso": (t("Diferencia con el grupo"), pct),
                      "brecha_3m": (t("Brecha 3 meses"), _fmt)}),
            ("suben", {"vs_anio_pasado": (t("vs año pasado"), pct), "exceso": (t("Diferencia con el grupo"), pct),
                       "brecha_3m": (t("Por encima de su ritmo"), _fmt)}),
            ("bajo_meta", {"cumplimiento_3m": (t("Cumplimiento 3 meses"), lambda v: f"{v:.0%}"),
                           "grupo_3m": (t("Grupo"), lambda v: f"{v:.0%}"), "faltante_3m": (t("Faltante"), _fmt)}),
            ("nuevos", {"desde": (t("Desde"), str), "mes": (t("Último mes"), _fmt)}),
            ("recuperados", {"mes": (t("Último mes"), _fmt)}),
        ]
        for pestana, (clave, columnas) in zip(pestanas, especificaciones):
            with pestana:
                tabla = _movimientos(r, clave, columnas)
                if tabla.empty:
                    st.caption(t("Nada en este grupo."))
                else:
                    st.dataframe(tabla, hide_index=True, width="stretch")
        mx = r.get("mezcla")
        if mx and mx["segmentos"]:
            st.markdown(t("**Volumen, precio y mezcla por segmento**"))
            seg = pd.DataFrame([{t(
                "Dónde",
            ): s["etiqueta"], t(
                "Quién",
            ): s["segmento"], t(
                "Cambio",
            ): _fmt(s["cambio"]),
                                 t(
                                     "Volumen",
                                 ): _fmt(s["volumen"]), t(
                                     "Mezcla",
                                 ): _fmt(s["mezcla"]), t(
                                     "Precio",
                                 ): _fmt(s["precio"]),
                                 f"{mx['unidades']} %": (s["unidades_vs"] or 0) * 100,
                                 t(
                                     "Valor por unidad %",
                                 ): (s["precio_unidad_vs"] or 0) * 100} for s in mx["segmentos"]])
            st.dataframe(seg, hide_index=True, width="stretch",
                         column_config={f"{mx['unidades']} %": st.column_config.NumberColumn(format="%+.1f%%"),
                                        t("Valor por unidad %"): st.column_config.NumberColumn(format="%+.1f%%")})
