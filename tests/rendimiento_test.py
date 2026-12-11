"""Límites generosos de rendimiento y referencias pequeñas del panel."""
from __future__ import annotations

import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "tests"))


def check(etiqueta, condicion):
    if not condicion:
        raise AssertionError(etiqueta)
    print(f"OK  {etiqueta}")


def medir(etiqueta, funcion):
    inicio = time.perf_counter()
    resultado = funcion()
    segundos = time.perf_counter() - inicio
    check(f"{etiqueta} en {segundos:.2f} s (< 6 s)", segundos < 6)
    return resultado


def test_rendimiento_y_referencias():
    import pandas as pd
    from rendimiento_datos import libro
    from clientes_datos import ventas as ventas_clientes
    from core.como_vamos import como_vamos
    from core.dashboard_engine import build_dashboard
    from core.resumen_dia import resumen_del_dia
    from core.profundo import analisis_profundo
    from core.clientes import analisis_clientes, retencion
    from core.mensajes import mensajes_del_dia
    from core.brechas import brechas
    from core import periodos, metas_sugeridas, informe_semanal, ficha_persona
    from core.agente import sugerencias, responder_sin_ia
    from core.agente_herramientas import Contexto

    datos = libro(60_000)
    item = datos["sheets"]["Ventas"]
    df, perfil = item["processed"], item["profile"]
    schema = perfil["schema"]
    dashboard = medir("build_dashboard", lambda: build_dashboard(df, perfil))
    metrica = dashboard.get("primary_metric") or "Valor"
    fecha = next((c for c in schema.get("dates", []) if c in df), "Fecha")
    dim = "Asesor"
    metas = None
    cv = medir("como_vamos", lambda: como_vamos(df, fecha, metrica, metas, dim))
    medir("resumen_del_dia", lambda: resumen_del_dia(df, schema, dashboard, metas, metrica, dim))
    profundo = medir("analisis_profundo", lambda: analisis_profundo(df, schema, metrica, dashboard))
    medir("analisis_clientes", lambda: analisis_clientes(df, schema, metrica))
    medir("retencion", lambda: retencion(df, schema, metrica))
    medir("mensajes_del_dia", lambda: mensajes_del_dia(df, schema, metas, metrica, dim, dashboard))
    medir("brechas", lambda: brechas(df, schema, metrica))
    presets = medir("periodos.presets", lambda: periodos.presets(df, schema))
    if presets:
        medir("periodos.comparar", lambda: periodos.comparar(
            df, schema, metrica, presets[0]["a"], presets[0]["b"], dim))
    medir("metas_sugeridas.sugerir", lambda: metas_sugeridas.sugerir(df, schema, metrica, dim, metas))
    medir("informe_semanal.datos_informe", lambda: informe_semanal.datos_informe(
        df, schema, dashboard, metas, metrica, datos, "Ventas"))
    medir("ficha_persona.datos_fichas", lambda: ficha_persona.datos_fichas(
        df, schema, dashboard, metas, dim, metrica))
    contexto = Contexto(df, schema, dashboard, workbook=datos, sheet="Ventas", profundo=lambda: profundo)
    medir("agente.sugerencias", lambda: sugerencias(contexto))
    for pregunta in ("¿Cómo vamos?", "¿Quién va peor?", "¿Por qué cayó?", "¿Qué hacemos?", "¿Cómo va Asesor 01?"):
        medir(f"agente.responder_sin_ia: {pregunta}", lambda p=pregunta: responder_sin_ia(p, contexto))

    hoy = cv["corte"]["mes"]
    actual = pd.to_datetime(df[fecha], errors="coerce").dt.to_period("M").eq(hoy)
    esperado = df.loc[actual].groupby(dim)[metrica].sum()
    observado = cv["por_dim"].set_index("nombre")["real"]
    check("desglose de como_vamos coincide con groupby de referencia",
          all(abs(float(observado.get(k, 0)) - float(v)) < 1e-8 for k, v in esperado.items()))

    from consola_test import _unidos
    from core.resumen_dia import metas_disponibles
    libro_pequeno, _ = _unidos()
    muestra = libro_pequeno["sheets"]["Consolidado"]
    df_pequeno, schema_pequeno = muestra["processed"], muestra["profile"]["schema"]
    fecha_pequena, metrica_pequena, dim_pequena = "Fecha", "Valor venta", "Supervisor"
    metas_pequenas = metas_disponibles(
        df_pequeno, schema_pequeno, metrica_pequena, fecha_pequena, libro_pequeno, "Consolidado", {}
    )[0]
    cv_pequeno = como_vamos(
        df_pequeno, fecha_pequena, metrica_pequena, metas_pequenas, dim_pequena
    )
    mes_pequeno = cv_pequeno["corte"]["mes"]
    fechas_pequenas = pd.to_datetime(df_pequeno[fecha_pequena], errors="coerce").dt.to_period("M")
    from core.sin_cruce import sin_actor
    df_referencia = sin_actor(df_pequeno)
    referencia = df_referencia.loc[fechas_pequenas.eq(mes_pequeno)].groupby(
        dim_pequena, dropna=True
    )[metrica_pequena].sum()
    salida = cv_pequeno["por_dim"].set_index("nombre")["real"]
    check("desglose de como_vamos igual al groupby de consola_test._unidos()",
          all(abs(float(salida.get(k, 0)) - float(v)) < 1e-8 for k, v in referencia.items()))

    df_clientes, verdad = ventas_clientes()
    schema_clientes = {"dates": ["Fecha"], "categorical": ["Cliente", "Asesor", "Región", "Producto"],
                       "ids": [], "metrics": ["Valor"], "numeric": ["Valor"]}
    cartera = medir("referencia analisis_clientes", lambda: analisis_clientes(
        df_clientes, schema_clientes, "Valor"))
    tabla = cartera["tabla"].set_index("cliente")
    check("segmentos de clientes coinciden con la verdad sembrada",
          all(tabla.loc[n, "segmento"] == segmento for n, segmento in verdad.items()))



def test_firma_ve_un_valor_corregido():
    """«Ordenar y corregir» cambia un valor sin cambiar forma, suma ni fechas: la firma debe cambiar igual."""
    from rendimiento_datos import ventas
    from ui.cache_datos import firma
    df = ventas(5_000)
    schema = {"dates": ["Fecha"], "metrics": ["Valor"]}
    corregido = df.copy()
    fila = len(df) // 3
    corregido.loc[fila, "Región"] = str(df.loc[fila, "Región"]) + " corregida"
    check("la firma cambia al corregir un valor de una fila del medio",
          firma(df, schema, "Valor", "Fecha") != firma(corregido, schema, "Valor", "Fecha"))
    check("la firma es estable con los mismos datos",
          firma(df, schema, "Valor", "Fecha") == firma(df.copy(), schema, "Valor", "Fecha"))

if __name__ == "__main__":
    test_rendimiento_y_referencias()
    test_firma_ve_un_valor_corregido()
