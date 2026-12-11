"""Mide por separado los motores analíticos con datos sintéticos."""
from __future__ import annotations

import argparse
import time

from tests.rendimiento_datos import ventas
from core.profile import profile_sheet


def medir(nombre, funcion, resultados):
    inicio = time.perf_counter()
    try:
        funcion()
    except Exception as error:
        print(f"Aviso: {nombre}: {type(error).__name__}: {error}")
    resultados.append((nombre, time.perf_counter() - inicio))


def ejecutar(filas=200_000):
    crudo = ventas(filas)
    inicio_perfil = time.perf_counter()
    perfil = profile_sheet(crudo)
    datos = {"filename": "rendimiento_sintetico.xlsx", "size_mb": 0.0,
             "processed_at": "2026-02-17 00:00", "sheets": {"Ventas": perfil}, "ocultas": [],
             "relationships": {}, "avisos": [], "imagenes": []}
    item = datos["sheets"]["Ventas"]
    df, perfil = item["processed"], item["profile"]
    schema = perfil["schema"]
    from core.dashboard_engine import build_dashboard

    resultados = []
    dashboard = {}
    resultados.append(("perfil", time.perf_counter() - inicio_perfil))
    medir("build_dashboard", lambda: dashboard.update(build_dashboard(df, perfil)), resultados)
    metrica = dashboard.get("primary_metric") or "Valor"
    fecha = next((col for col in schema.get("dates", []) if col in df), "Fecha")
    from core.como_vamos import como_vamos
    from core.resumen_dia import resumen_del_dia
    from core.profundo import analisis_profundo
    from core.clientes import analisis_clientes, retencion
    from core.mensajes import mensajes_del_dia
    from core.brechas import brechas
    from core import periodos, metas_sugeridas, informe_semanal, ficha_persona
    from core.agente import sugerencias, responder_sin_ia
    from core.agente_herramientas import Contexto

    metas, dim = None, "Asesor"
    resumen, cv = {}, {}
    medir("como_vamos", lambda: cv.update(como_vamos(df, fecha, metrica, metas, dim) or {}), resultados)
    medir("resumen_del_dia", lambda: resumen.update(
        resumen_del_dia(df, schema, dashboard, metas, metrica, dim) or {}), resultados)
    profundo = []
    medir("analisis_profundo", lambda: profundo.append(
        analisis_profundo(df, schema, metrica, dashboard)), resultados)
    medir("analisis_clientes", lambda: analisis_clientes(df, schema, metrica), resultados)
    medir("retencion", lambda: retencion(df, schema, metrica), resultados)
    medir("mensajes_del_dia", lambda: mensajes_del_dia(df, schema, metas, metrica, dim, dashboard), resultados)
    medir("brechas", lambda: brechas(df, schema, metrica), resultados)
    presets = []
    medir("periodos.presets", lambda: presets.extend(periodos.presets(df, schema)), resultados)
    if presets:
        medir("periodos.comparar", lambda: periodos.comparar(
            df, schema, metrica, presets[0]["a"], presets[0]["b"], dim), resultados)
    medir("metas_sugeridas.sugerir", lambda: metas_sugeridas.sugerir(df, schema, metrica, dim, metas), resultados)
    medir("informe_semanal.datos_informe", lambda: informe_semanal.datos_informe(
        df, schema, dashboard, metas, metrica, datos, "Ventas"), resultados)
    medir("ficha_persona.datos_fichas", lambda: ficha_persona.datos_fichas(
        df, schema, dashboard, metas, dim, metrica), resultados)
    ctx = Contexto(df, schema, dashboard, workbook=datos, sheet="Ventas", profundo=lambda: profundo[0])
    medir("agente.sugerencias", lambda: sugerencias(ctx), resultados)
    for pregunta in ("¿Cómo vamos?", "¿Quién va peor?", "¿Por qué cayó?", "¿Qué hacemos?", "¿Cómo va Asesor 01?"):
        medir(f"agente.responder_sin_ia: {pregunta}", lambda p=pregunta: responder_sin_ia(p, ctx), resultados)
    print(f"\nFilas: {len(df):,}")
    print(f"{'Motor':48} segundos")
    print("-" * 61)
    for nombre, segundos in sorted(resultados, key=lambda dato: dato[1], reverse=True):
        print(f"{nombre:48} {segundos:8.3f}")
    return resultados


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--filas", type=int, default=200_000)
    ejecutar(parser.parse_args().filas)
