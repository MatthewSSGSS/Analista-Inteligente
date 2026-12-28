"""«🔮 Proyección»: hacia dónde va la cifra, con la plantilla de lectura.

Todo el cálculo vive en `core/forecast.lectura_proyeccion`:

- El pronóstico se arma con los meses COMPLETOS. Antes la historia incluía el mes a medias como
  si fuera un dato y la tendencia se doblaba hacia abajo (18 días de noviembre parecían una caída).
- El cierre del mes en curso es el de `core/como_vamos` (cómo se llenaron los meses anteriores
  al mismo día): la misma cifra del Inicio, del tablero y de «Avance del mes».
- Si el archivo no da para pronosticar los meses siguientes, se dice por qué en vez de dibujar
  una línea inventada.

Orden: conclusión, cifras, el gráfico (lo real lleno, lo estimado rayado con su rango), qué
hacer, mes por mes, quién empuja la tendencia y, plegado, en qué se basa y la tabla.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from core.diagnostics import _fmt, miles
from core.explorador import columna_fecha
from core.forecast import NOMBRES_METODO, explicar_atribucion
from core.resumen_dia import metas_disponibles
from ui import cache_datos as CD
from ui.components import graficos_svg as G
from ui.components import plantilla as P
from visualization.charts import _label, metric_candidates
from core.idioma import idioma, mes_corto, pct as porcentaje, t as traducir

_CSS = """<style>
.st-key-pr_acciones{margin:-4px 0 6px}
.pr-leg{display:flex;flex-wrap:wrap;gap:14px;font-size:11.5px;color:var(--muted)!important}
.pr-leg i{display:inline-block;width:14px;height:10px;border-radius:2px;margin-right:5px;vertical-align:middle}
.pr-leg i.real{background:color-mix(in srgb,var(--vista) 70%,var(--panel))}
.pr-leg i.est{background:repeating-linear-gradient(45deg,var(--purple,#7c3aed) 0 3px,transparent 3px 6px);opacity:.7}
.pr-leg i.rango{width:2px;height:12px;background:var(--purple,#7c3aed)}
</style>"""


def _leyenda() -> str:
    return (traducir("<div class=\"pr-leg\"><span><i class=\"real\"></i>real</span><span><i class=\"est\"></i>estimado (el mes en curso: lo que lleva, lleno; lo que le falta, rayado)</span><span><i class=\"rango\"></i>lo más probable</span></div>"))


def _impulsores(atribucion: dict) -> list[dict]:
    baja = atribucion.get("direccion") == "baja"
    salida = []
    for i in atribucion.get("impulsores") or []:
        nivel = (f"{_fmt(i['ultimo'])} → {_fmt(i['proyectado'])}" if i.get("ultimo") else f"→ {_fmt(i['proyectado'])}")
        texto = traducir("**{peso}** de la tendencia · nivel {nivel}",
                    peso=porcentaje(i['peso'], 0),
                    nivel=nivel)
        if i.get("motivo"):
            texto += f". {i['motivo']}"
        if i.get("periodos_sin_actividad"):
            texto += traducir(" · sin actividad hace {periodos}", periodos=i['periodos_sin_actividad'])
        elif i.get("periodos_bajando", 0) >= 2:
            texto += traducir(" · {periodos} periodos seguidos a la baja", periodos=i['periodos_bajando'])
        salida.append({"chip": traducir("Empuja hacia abajo") if baja else traducir("Empuja hacia arriba"), "titulo": str(i["nombre"]),
                       "texto": texto, "tono": "mal" if baja else "bien"})
    return salida


def render_forecast(df: pd.DataFrame, schema: dict, dashboard: dict | None = None, workbook: dict | None = None,
                    sheet: str | None = None, filtros: dict | None = None) -> None:
    P.estilos()
    st.markdown(_CSS, unsafe_allow_html=True)
    metricas = [m for m in metric_candidates(df, schema) if m in df.columns]
    fecha = columna_fecha(df, schema)
    if not metricas or not fecha:
        st.markdown(P.conclusion(traducir("Proyección"), traducir("Para proyectar hacen falta una cifra numérica y una columna de fecha."),
                                 traducir("Este archivo no tiene las dos cosas que el motor haya podido reconocer."), "alerta"),
                    unsafe_allow_html=True)
        return
    principal = schema.get("metrica_preferida") or (dashboard or {}).get("primary_metric")
    hueco_conclusion, hueco_cifras = st.empty(), st.empty()
    with st.container(key="pr_acciones", horizontal=True, gap="small", vertical_alignment="center"):
        ajustes = st.popover(traducir("⚙️ Ajustar la lectura"))
    metrica = ajustes.selectbox(traducir("Cifra a proyectar"), metricas,
                                index=metricas.index(principal) if principal in metricas else 0,
                                format_func=lambda c: _label(schema, c), key="forecast_metric")
    metas, _origen, _aviso = metas_disponibles(df, schema, metrica, fecha, workbook, sheet, filtros)
    clave = CD.firma(df, schema, metrica, fecha, None, "proyeccion", CD.firma_tabla(metas))
    L = CD.lectura_proyeccion(clave, df, schema, metrica, metas)
    if L is None:
        hueco_conclusion.markdown(P.conclusion(traducir("Proyección"), traducir("No hay meses con fecha para proyectar."), tono="alerta"),
                                  unsafe_allow_html=True)
        return

    curso, res = L["curso"], L["res"]
    lado = ""
    if curso and curso.get("estimado") is not None:
        if curso.get("meta") and curso.get("cumplimiento") is not None:
            texto = f"≈ {porcentaje(curso['cumplimiento'] * 100, 0)}"
            lado = P.medidor(curso["cumplimiento"], None, texto, traducir("de la meta al cierre"))
        else:
            lado = P.numero(f"≈ {_fmt(curso['estimado'])}", traducir("cierre de {mes}",
                            mes=mes_corto(curso["periodo"].month) if idioma() == "en" else curso["periodo"].strftime("%b").lower()))
    elif L["puntos"] and L["puntos"][-1]["tipo"] == "futuro":
        siguiente = next(p for p in L["puntos"] if p["tipo"] == "futuro")
        lado = P.numero(f"≈ {_fmt(siguiente['valor'])}", siguiente["mes"])
    hueco_conclusion.markdown(P.conclusion(traducir("Proyección · {metrica}", metrica=_label(schema, metrica)), L["titular"], L["texto"],
                                           L["estado"], lado_html=lado), unsafe_allow_html=True)
    hueco_cifras.markdown(P.cifras(L["cifras"]), unsafe_allow_html=True)

    tarjetas = []
    if len(L["puntos"]) >= 2:
        lectura = []
        if curso and curso.get("como"):
            lectura.append(traducir("El cierre del mes en curso sale de cómo se llenaron los meses anteriores a esta "
                            "altura ({ritmo}).",
                            ritmo=curso['como']))
        if not L["viable"]:
            lectura.append(traducir("Sin historia suficiente, no se dibujan meses siguientes: sería una suposición disfrazada de dato."))
        tarjetas.append(P.tarjeta(traducir("Hacia dónde va"), G.proyeccion(L["puntos"], _fmt) + _leyenda(), ancha=True,
                                  sub=traducir("los últimos meses reales y lo que viene"), lectura=lectura))
    if L["acciones"]:
        tarjetas.append(P.tarjeta(traducir("Qué hacer"), P.acciones(L["acciones"])))
    if L["meses"]:
        tarjetas.append(P.tarjeta(traducir("Mes por mes"), P.items(L["meses"]), sub=traducir("el estimado, lo más probable y los extremos")))
    atrib = L.get("atribucion")
    if atrib and atrib.get("impulsores"):
        tarjetas.append(P.tarjeta(traducir("Quién empuja la tendencia · por {dimension}",
                            dimension=_label(schema, atrib['dimension'])),
                                  P.items(_impulsores(atrib)), lectura=[explicar_atribucion(atrib)]))
    P.grilla(tarjetas)

    with P.detalle("📋 En qué se basa y la tabla de estimados"):
        if res.get("viable"):
            st.markdown(traducir(
                "- **Cifra proyectada:** {metrica}, sumada por mes\n"
                "- **Columna de fecha:** `{fecha}`\n"
                "- **Historia usada:** {meses} meses completos (el mes en curso no cuenta como historia)\n"
                "- **Registros considerados:** {registros} (los que pasan los filtros)\n"
                "- **Método:** {metodo}\n\n"
                "**Cómo se calculó el rango:** se esconden los últimos meses del histórico, se predicen como si no se "
                "conocieran y se compara con lo que pasó. Ese error medido con **tus** datos define el rango.",
                metrica=_label(schema, metrica), fecha=res.get("columna_fecha") or fecha, meses=res["periodos"],
                registros=miles(res.get("filas_usadas", len(df))),
                metodo=traducir(NOMBRES_METODO.get(res["metodo"], res["metodo"])),
            ))
            pred = res["prediccion"]
            st.dataframe(pd.DataFrame({traducir("Mes"): [pd.Period(p, "M").strftime("%m/%Y") for p in pred["periodo"]],
                                       traducir("Estimado"): [_fmt(v) for v in pred["estimado"]],
                                       traducir("Si va mal"): [_fmt(v) for v in pred["minimo"]],
                                       traducir("Si va bien"): [_fmt(v) for v in pred["maximo"]]}),
                         hide_index=True, width="stretch")
        else:
            st.markdown(traducir("**Por qué no se proyectan los meses siguientes:** {motivo}",
                            motivo=L['motivo']))
        st.caption(traducir("La proyección supone que se mantiene el comportamiento del histórico. No incorpora hechos que el archivo no contenga —una campaña, un cierre, un cambio de precio—: contrástala con lo que sabes del negocio."))
