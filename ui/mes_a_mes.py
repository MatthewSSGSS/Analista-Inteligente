"""«📅 Mes a mes»: qué cambió frente al informe anterior.

Lo que el área de analítica hacía a mano cada mes: poner el informe nuevo al lado del anterior y
marcar lo nuevo, lo resuelto y lo que sigue igual. El cálculo vive en core/historial.py; las fotos
de los meses anteriores salen de los propios datos (si el archivo los trae) y de la memoria
guardada (ui/memoria.py). La vista recibe la tabla YA filtrada por la barra lateral.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from core import historial as H
from core.diagnostics import _fmt
from core.idioma import idioma, t, unir_lista
from ui.components import graficos_svg as G
from ui.components import plantilla as P
from ui.memoria import analisis, fotos_de_los_datos, guardar, memoria, panel_memoria

_CSS = """<style>
.st-key-mm_guardar{margin:4px 0 10px}
</style>"""


def _historial_svg(fotos: list[dict]) -> tuple[str, list[str]]:
    """El indicador principal mes a mes (columnas) y cuántos problemas tuvo cada mes (en la lectura)."""
    orden = sorted(fotos, key=lambda f: f["mes"])[-13:]
    principal = orden[-1]["indicadores"][0]["metrica"] if orden[-1].get("indicadores") else None
    meses = []
    for f in orden:
        v = next((i.get("mes") for i in f.get("indicadores") or [] if i["metrica"] == principal), None)
        meses.append({"mes": H.mes_txt(f["mes"], True), "valor": float(v or 0), "valor_txt": _fmt(v) if v is not None else "—",
                      "parcial": False, "meta": None})
    if not principal or not any(m["valor"] for m in meses):
        return "", []
    problemas = [sum(1 for h in f.get("hallazgos") or [] if h["tipo"] in H.PROBLEMAS and h["tipo"] != "calidad")
                 for f in orden]
    partes = [f"{m['mes']} **{n}**" for m, n in zip(meses, problemas)]
    lectura = [t("Problemas abiertos cada mes: {meses}.",
                 meses=unir_lista(partes) if idioma() == "en" else ", ".join(partes))]
    return G.columnas_meses(meses, _fmt), lectura


def render_mes_a_mes(df: pd.DataFrame, schema: dict, dashboard: dict | None, archivo: str, hoja: str) -> None:
    P.estilos()
    st.markdown(_CSS, unsafe_allow_html=True)
    metrica = (dashboard or {}).get("primary_metric")
    with st.spinner(t("Rehaciendo el análisis de los meses anteriores para compararlos…")):
        try:
            r = analisis(df, schema, metrica)
            de_datos = fotos_de_los_datos(df, schema, r.get("metrica"), str(archivo), str(hoja))
        except Exception as e:
            st.error(t("No se pudo armar la comparación: {error}", error=e))
            return
    mem = memoria()
    fotos = H.juntar(de_datos, mem)
    c = H.comparar(fotos)

    if not de_datos:
        st.markdown(P.conclusion(t("Mes a mes"), t("Todavía no hay meses que comparar."),
                                 r.get("aviso") or t("Este archivo no tiene una fecha con al menos dos meses."), "alerta"),
                    unsafe_allow_html=True)
        panel_memoria("mm_memoria")
        return
    if not c:
        st.markdown(P.conclusion(t("Mes a mes"), t("Solo hay un mes para mirar: {mes}.", mes=H.mes_txt(de_datos[0]["mes"])),
                                 t("El archivo no trae el mes anterior y la memoria no tiene ese mes guardado. Guarda este "
                                 "mes abajo y, el mes que viene, al subir el archivo nuevo, aquí verás qué cambió."),
                                 "alerta"), unsafe_allow_html=True)
        otras = H.otras_series(mem, de_datos[0])
        if otras:
            st.caption(t("La memoria tiene meses de otra métrica u hoja, que no se mezclan con esta: {series}",
                         series=unir_lista(otras) if idioma() == "en" else "; ".join(otras)))
        _guardar(de_datos[0], mem)
        panel_memoria("mm_memoria")
        return

    act, ant = c["actual"], c["anterior"]
    textos = {H.clave_hallazgo(h): h["texto"] for h in r.get("hallazgos") or []}
    L = H.lectura_mes_a_mes(c, textos)

    # 1. Conclusión y 2. cifras
    st.markdown(P.conclusion(t("Mes a mes · {mes} frente a {anterior}",
                               mes=H.mes_txt(act["mes"]), anterior=H.mes_txt(ant["mes"])), L["titular"],
                             L["texto"] + t(" Se analiza lo que deja el filtro de la barra lateral."), L["estado"],
                             lado_html=P.numero(str(L["n_nuevos"]), t("problemas nuevos"))), unsafe_allow_html=True)
    st.markdown(P.cifras(L["cifras"]), unsafe_allow_html=True)

    # 3. Los temas, 4. qué hacer
    tarjetas = [
        P.tarjeta(t("🆕 Nuevo este mes"), P.items(L["nuevos"][:10], t("Nada nuevo: todo lo que aparece ya estaba el mes pasado.")),
                  sub=t(t("{n} tema(s) que no estaban en {mes} · los 10 primeros (el resto, en «🔍 A fondo»)")
                        if len(L["nuevos"]) > 10 else t("{n} tema(s) que no estaban en {mes}"),
                        n=len(L["nuevos"]), mes=H.mes_txt(ant["mes"]))),
        P.tarjeta(t("⏳ Siguen abiertos"), P.items(L["siguen"][:10], t("Ningún problema del mes pasado sigue en la lista.")),
                  sub=t("cuántos meses seguidos lleva cada uno en la lista")),
        P.tarjeta(t("✅ Ya no aparecen"), P.items(L["resueltos"], t("Ningún problema del mes pasado salió de la lista.")),
                  sub=t("«Vigilar»: salió de la lista pero sigue lejos de su meta")),
    ]
    if L["acciones"]:
        tarjetas.append(P.tarjeta(t("Qué hacer"), P.acciones(L["acciones"]),
                                  sub=t("lo que lleva meses sin moverse y lo nuevo que es grave")))
    if L["sirvio"]:
        tarjetas.append(P.tarjeta(t("¿Sirvió lo que se hizo?"), P.items(L["sirvio"]),
                                  sub=t("cada problema de {mes}, siga o no en la lista", mes=H.mes_txt(ant["mes"])),
                                  lectura=[L["sirvio_resumen"]]))
    if L["indicadores"]:
        tarjetas.append(P.tarjeta(t("Los indicadores, este mes y el anterior"), P.items(L["indicadores"])))
    svg, lectura = _historial_svg(fotos) if len(fotos) >= 3 else ("", [])
    if svg:
        tarjetas.append(P.tarjeta(t("El historial"), svg, sub=t("el indicador principal en cada informe guardado o rehecho"),
                                  ancha=True, lectura=lectura))
    P.grilla(tarjetas)
    if L["buenas"]:
        partes = [t("{segmento} ({n} meses)", segmento=h["segmento"], n=h["meses"]) for h in L["buenas"][:8]]
        st.caption(t("Siguen yendo bien: {casos}.",
                     casos=unir_lista(partes) if idioma() == "en" else "; ".join(partes)))

    # 5. Detalle: guardar el mes y la memoria
    with P.detalle(t("💾 Guardar este mes y la memoria del análisis"), abierto=False):
        _guardar(act, mem)
        panel_memoria("mm_memoria")


def _guardar(actual: dict, mem: dict) -> None:
    ya = any(f["mes"] == actual["mes"] and f.get("metrica") == actual.get("metrica")
             and (f.get("hoja") or "") == (actual.get("hoja") or "") for f in mem.get("fotos") or [])
    st.caption(t("Guarda la foto de este informe (lo que se encontró y cómo iba cada uno). El mes que viene, aunque el "
               "archivo nuevo traiga solo ese mes, la comparación sale de aquí.")
               + (t(" Este mes ya está guardado; guardarlo otra vez lo reemplaza.") if ya else ""))
    if st.button(t("💾 Guardar {mes} en la memoria", mes=H.mes_txt(actual["mes"])), key="mm_guardar",
                 type="secondary" if ya else "primary"):
        donde = guardar(H.guardar_foto(mem, actual))
        st.success(t("Guardado en la base del equipo.") if donde == "base" else
                   t("Guardado en esta sesión. Descarga la memoria abajo para tenerlo el mes que viene."))
