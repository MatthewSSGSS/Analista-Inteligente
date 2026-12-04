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


_GRUPOS = {
    "Todo": None,
    "Alertas": {"calidad", "dejo", "cae", "depende", "negativa"},
    "Metas": {"meta", "depende"},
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
            "Métrica": f["metrica"] + (" ↓ mejor" if f.get("peor_si_sube") else ""),
            "Mes": _fmt(f["mes"]) if f["mes"] is not None else "—",
            "vs mes anterior": _pct(f["vs_mes_anterior"]),
            "vs año pasado": _pct(f["vs_anio_pasado"]),
            "Acumulado año": _fmt(f["acumulado"]) if f.get("acumulado") is not None else "—",
            "Acum. vs año pasado": _pct(f["acumulado_vs"]),
            "Últimos 3 meses vs 3 previos": _pct(f["ultimos3_vs"]),
            "Cumplimiento meta": _pct(cumple),
        })
    return pd.DataFrame(filas)


def _tabla_dimension(info: dict) -> pd.DataFrame:
    t = info["tabla"]
    # Con meta, el puesto es por cumplimiento (core/profundo): se dice en el encabezado.
    puesto = "Puesto por cumplimiento" if info.get("posicion_por") == "cumplimiento" else "Posición"
    out = pd.DataFrame({puesto: [f"{p}.º de {info['n']}" for p in t["posicion"]],
                        info["etiqueta"]: t["segmento"],
                        "Mes": t["mes"].map(_fmt),
                        "vs mes anterior": t["vs_mes_anterior"].map(_pct)})
    for col, nombre in (("vs_anio_pasado", "vs año pasado"), ("acumulado", "Acumulado año"),
                        ("acumulado_vs", "Acum. vs año pasado"), ("cumplimiento_mes", "Cumplimiento mes"),
                        ("cumplimiento_acumulado", "Cumplimiento acumulado"), ("participacion", "Participación")):
        if col in t.columns:
            out[nombre] = t[col].map(_fmt) if col == "acumulado" else t[col].map(_pct)
    return out


_PORCENTAJES = ["vs mes anterior", "vs año pasado", "Acum. vs año pasado", "Últimos 3 meses vs 3 previos",
                "Cumplimiento meta", "Cumplimiento mes", "Cumplimiento acumulado", "Participación"]


def _config(df: pd.DataFrame) -> dict:
    """Porcentajes con formato; lo que no aplica (sin meta, sin año pasado) queda vacío y no «None»."""
    for c in _PORCENTAJES:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return {c: st.column_config.NumberColumn(c, format="%.1f%%") for c in _PORCENTAJES if c in df.columns}


def _movimientos(r: dict, clave: str, columnas: dict) -> pd.DataFrame:
    etiquetas = {i["dimension"]: i["etiqueta"] for i in r["dimensiones"]}
    filas = []
    for d, items in (r["movimientos"].get(clave) or {}).items():
        for it in items:
            fila = {"Dónde": etiquetas.get(d, str(d)), "Quién": it["segmento"]}
            for k, (nombre, fmt) in columnas.items():
                v = it.get(k)
                fila[nombre] = fmt(v) if v is not None else "—"
            filas.append(fila)
    return pd.DataFrame(filas)


def render_a_fondo(df: pd.DataFrame, schema: dict, dashboard: dict | None = None) -> None:
    P.estilos()
    metrica = (dashboard or {}).get("primary_metric")
    with st.spinner("Revisando cada dimensión y cada métrica…"):
        try:
            r = _calcular(df, schema, metrica)
        except Exception as e:  # el análisis nunca debe tumbar el panel
            st.error(f"No se pudo hacer el análisis a fondo: {e}")
            return
    hallazgos = r["hallazgos"]
    L = lectura_a_fondo(r)

    # 1. Conclusión y 2. cifras
    st.markdown(P.conclusion("A fondo · todas las dimensiones y todos los indicadores", L["titular"],
                             L["texto"] + " Se analiza lo que deja el filtro de la barra lateral.", L["estado"],
                             lado_html=P.numero(str(L["n_alta"]), "para atender ya")), unsafe_allow_html=True)
    st.markdown(P.cifras(L["cifras"]), unsafe_allow_html=True)
    if r.get("aviso"):
        st.info(r["aviso"])

    # 3. Lo que no se te debe escapar (con su filtro) y 4. qué hacer
    st.markdown(P.titulo("Lo que no se te debe escapar", "mes contra mes anterior, mismo mes del año pasado, año "
                         "corrido y últimos 3 meses · solo lo que se sale del ruido"), unsafe_allow_html=True)
    if hallazgos:
        with st.container(key="af_filtro", horizontal=True, gap="small", vertical_alignment="center"):
            grupo = st.radio("Ver", list(_GRUPOS), horizontal=True, key="af_grupo", label_visibility="collapsed")
            if any(h["tipo"] == "calidad" for h in hallazgos):
                st.button("🧹 Corregir el archivo", key="af_ir_organizar", on_click=ir_a, args=(VISTA_ORGANIZAR,))
        tipos = _GRUPOS[grupo]
        visibles = [h for h in hallazgos if tipos is None or h["tipo"] in tipos]
    else:
        visibles = []
    limite = 8
    tarjetas = [P.tarjeta(f"Hallazgos · {len(visibles)}", P.items([item_hallazgo(h) for h in visibles[:limite]],
                                                                 "Nada en este grupo: ningún segmento se aparta del "
                                                                 "grupo de forma sostenida."),
                          sub=(f"los {limite} más importantes · el resto, abajo" if len(visibles) > limite
                               else "ordenados por importancia"), ancha=True)]
    if L["acciones"]:
        tarjetas.append(P.tarjeta("Qué hacer", P.acciones(L["acciones"]), sub="lo urgente primero"))
    elif L["movimientos"]:
        tarjetas.append(P.tarjeta("Movimientos", P.items(L["movimientos"]), sub="cuántos y quiénes, por tipo"))
    P.grilla(tarjetas)
    if len(visibles) > limite:
        with st.expander(f"Ver los otros {len(visibles) - limite} hallazgos"):
            st.markdown(P.items([item_hallazgo(h) for h in visibles[limite:]]), unsafe_allow_html=True)

    # Indicadores, por qué cambió, de cuántos depende, movimientos
    tarjetas = []
    if L["indicadores"]:
        tarjetas.append(P.tarjeta("Cómo va cada indicador", P.items(L["indicadores"]),
                                  sub="el mes contra el anterior; debajo, contra el año pasado, el año corrido, "
                                      "los últimos 3 meses y la meta"))
    if L["mezcla"]:
        tarjetas.append(P.tarjeta(f"Por qué cambió · {L['mezcla']['base']}", G.barras_h(L["mezcla"]["filas"]),
                                  sub="volumen, mezcla y precio: las tres partes del cambio", lectura=L["mezcla"]["lectura"]))
    if L["concentracion"]:
        tarjetas.append(P.tarjeta("De cuántos depende el negocio", G.que_dice(L["concentracion"])))
    if L["acciones"] and L["movimientos"]:
        tarjetas.append(P.tarjeta("Movimientos", P.items(L["movimientos"]), sub="cuántos y quiénes, por tipo"))
    P.grilla(tarjetas)

    if not r["tablero"]:
        return

    # 5. Detalle
    with P.detalle("📋 Detalle para revisar las cifras: indicadores, dimensiones, movimientos y mezcla"):
        st.markdown("**Cómo va cada indicador**")
        st.caption("«↓ mejor» marca los indicadores donde bajar es bueno (quejas, devoluciones…). "
                   "El cumplimiento solo aparece cuando el archivo trae la meta de ese indicador.")
        tb = _tabla_tablero(r)
        st.dataframe(tb, hide_index=True, width="stretch", column_config=_config(tb))
        if r["dimensiones"]:
            st.markdown("**Cada dimensión, segmento por segmento**")
            opciones = {f"{i['etiqueta']} ({i['n']})": i for i in r["dimensiones"]}
            elegida = st.selectbox("Dimensión", list(opciones), key="af_dimension")
            info = opciones[elegida]
            st.caption(f"Los {info['n']} valores de «{info['etiqueta']}», del mayor al menor en el mes. La posición y "
                       f"la participación se miden sobre los {info['n']}.")
            td = _tabla_dimension(info)
            st.dataframe(td, hide_index=True, width="stretch", height=min(420, 38 + 35 * len(td)),
                         column_config=_config(td))
        st.markdown("**Movimientos**")
        pestanas = st.tabs(["Dejaron de registrar", "Caen más que el resto", "Crecen más que el resto", "Bajo la meta",
                            "Nuevos", "Recuperados"])
        pct = lambda v: f"{v * 100:+.0f}%"
        especificaciones = [
            ("dejaron", {"meses_sin": ("Meses sin registrar", str), "aporte_mes": ("Aportaba al mes", _fmt)}),
            ("caen", {"vs_anio_pasado": ("vs año pasado", pct), "exceso": ("Diferencia con el grupo", pct),
                      "brecha_3m": ("Brecha 3 meses", _fmt)}),
            ("suben", {"vs_anio_pasado": ("vs año pasado", pct), "exceso": ("Diferencia con el grupo", pct),
                       "brecha_3m": ("Por encima de su ritmo", _fmt)}),
            ("bajo_meta", {"cumplimiento_3m": ("Cumplimiento 3 meses", lambda v: f"{v:.0%}"),
                           "grupo_3m": ("Grupo", lambda v: f"{v:.0%}"), "faltante_3m": ("Faltante", _fmt)}),
            ("nuevos", {"desde": ("Desde", str), "mes": ("Último mes", _fmt)}),
            ("recuperados", {"mes": ("Último mes", _fmt)}),
        ]
        for pestana, (clave, columnas) in zip(pestanas, especificaciones):
            with pestana:
                tabla = _movimientos(r, clave, columnas)
                if tabla.empty:
                    st.caption("Nada en este grupo.")
                else:
                    st.dataframe(tabla, hide_index=True, width="stretch")
        mx = r.get("mezcla")
        if mx and mx["segmentos"]:
            st.markdown("**Volumen, precio y mezcla por segmento**")
            seg = pd.DataFrame([{"Dónde": s["etiqueta"], "Quién": s["segmento"], "Cambio": _fmt(s["cambio"]),
                                 "Volumen": _fmt(s["volumen"]), "Mezcla": _fmt(s["mezcla"]), "Precio": _fmt(s["precio"]),
                                 f"{mx['unidades']} %": (s["unidades_vs"] or 0) * 100,
                                 "Valor por unidad %": (s["precio_unidad_vs"] or 0) * 100} for s in mx["segmentos"]])
            st.dataframe(seg, hide_index=True, width="stretch",
                         column_config={f"{mx['unidades']} %": st.column_config.NumberColumn(format="%+.1f%%"),
                                        "Valor por unidad %": st.column_config.NumberColumn(format="%+.1f%%")})
