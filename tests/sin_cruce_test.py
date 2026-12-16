"""Regresión: las filas sin cruce suman, pero nunca forman un actor."""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "tests"))


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print("OK  ", label)


def texto(valor):
    if isinstance(valor, dict):
        valor = {str(k): v for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        valor = [texto_objeto(v) for v in valor]
    return json.dumps(valor, ensure_ascii=False, default=str)


def texto_objeto(valor):
    if isinstance(valor, dict):
        return {str(k): texto_objeto(v) for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [texto_objeto(v) for v in valor]
    return valor


def main():
    import pandas as pd
    from consola_test import _unidos
    from core import como_vamos as CV
    from core import explorador as EX
    from core.descripcion import lectura_descriptiva
    from core.agente import responder_sin_ia
    from core.agente_herramientas import Contexto, datos_usados
    from core.dashboard_engine import build_dashboard
    from core.cuadro_comparativo import cuadro_comparativo
    from core.diagnostics import diagnosticar
    from core.inicio import lo_que_tienes_que_saber
    from core.planes import generar
    from core.profundo import analisis_profundo
    from core.resumen_dia import metas_disponibles, resumen_del_dia
    from core.sin_cruce import es_sin_cruce, nota, sin_actor

    wb, crudo = _unidos()
    item = wb["sheets"]["Consolidado"]
    df, schema = item["processed"], item["profile"]["schema"]
    metric, dim = "Valor venta", "Supervisor"
    lectura = sin_actor(df)
    check("reconoce espacios y mayúsculas", es_sin_cruce(" (Sin cruce) "))
    check("sin_actor conserva filas y suma", len(lectura) == len(df)
          and pd.to_numeric(lectura[metric]).sum() == pd.to_numeric(df[metric]).sum())

    db = build_dashboard(df, item["profile"])
    metas = metas_disponibles(df, schema, metric, "Fecha", wb, "Consolidado", {})[0]
    cv = CV.como_vamos(df, "Fecha", metric, metas, dim)
    resumen = resumen_del_dia(df, schema, db, metas, metric, dim)
    inicio = lo_que_tienes_que_saber(resumen, db)
    profundo = analisis_profundo(df, schema, metric, db)
    cuadro = cuadro_comparativo(df, schema, dim, metric, ["Sara Ruiz", "Pedro Gil"])
    planes = generar(df, schema, db)
    diagnostico = diagnosticar(df, schema, db.get("anomalies"), metric)
    ctx = Contexto(df, schema, db, workbook=wb, sheet="Consolidado")
    respuestas = [responder_sin_ia(p, ctx).texto for p in (
        "¿Cómo vamos?", "¿Quién va peor?", "¿Por qué cayó Centro?",
        "¿Qué hago esta semana?", "¿Por qué subió el mes?")]
    ranking = EX.ranking(df, schema, dim, metric)
    check("Analítica no trata (sin cruce) como actor", ranking is not None
          and "(sin cruce)" not in texto(ranking["hallazgos"]).lower()
          and "(sin cruce)" not in texto(ranking["tabla"]).lower())
    check("el ranking cuenta tres supervisores y conserva la venta completa",
          ranking["n"] == 3 and ranking["total"] == df[metric].sum())
    datos = pd.DataFrame({
        "Fecha": pd.to_datetime(["2025-01-01", "2025-02-01"] * 4),
        "Persona": ["A", "B", "C", "A", "B", "C", " (Sin cruce) ", "(sin cruce)"],
        "Zona": ["X", "Y", "X", "(sin cruce)", "Y", "X", "Y", "X"],
        "Venta": pd.array(range(1, 9), dtype="Int64"),
        "Meta": pd.array([3, 5, 7, 3, 5, 7, 2, 2], dtype="Float64"),
    })
    args = (datos, {"dates": ["Fecha"], "metrics": ["Venta", "Meta"]}, "Persona")
    periodos = EX.periodo_vs_periodo(*args, "Venta", *datos["Fecha"][:2], "Suma")
    meta = EX.cumplimiento(*args, "Venta", "Meta")
    lentes = [EX.ranking(*args, "Venta", "Suma"), EX.evolucion(*args, "Venta", "Suma"),
              periodos, EX.tabla_cruzada(*args, "Zona", "Venta", "Suma"), meta,
              EX.relacion(*args, "Venta", "Meta", "Suma"), EX.distribucion(*args, "Venta")]
    check("las siete lentes excluyen la marca, incluso del segundo eje",
          all(lentes) and "(sin cruce)" not in texto(lentes).lower() and "<na>" not in texto(lentes).lower())
    cruce = EX.tabla_cruzada(*args, "Zona", "Venta", "Suma", "% del total")
    check("el porcentaje del cruce conserva el denominador completo",
          abs(cruce["valores"].sum().sum() - 17 / 36 * 100) < 1e-9)
    check("los dos periodos suman también las ventas sin supervisor",
          (periodos["total_a"], periodos["total_b"]) == (16, 20))
    check("el cumplimiento incluye toda la venta y toda la meta",
          meta["total_real"] == 36 and meta["total_meta"] == 34)
    descripcion = lectura_descriptiva(df, schema, db)
    salidas = [resumen, inicio, db.get("insights"), db.get("alerts"), db.get("gerencia"), cuadro, ranking, descripcion,
               diagnostico, planes, profundo, datos_usados(ctx), respuestas]
    from core import historial as H
    fotos = H.fotos_desde_datos(df, schema, profundo, 2)
    comparado = H.comparar(fotos)
    salidas.append(H.lectura_mes_a_mes(comparado, {H.clave_hallazgo(h): h["texto"] for h in profundo["hallazgos"]})
                   if comparado else None)
    from core.comercial import lectura_canales, matriz_comercial
    canales = matriz_comercial(df, schema, "Región", metric)
    salidas += [canales, lectura_canales(canales) if canales else None]
    check("ninguna lectura trata la marca como actor", "(sin cruce)" not in texto(salidas).lower())
    # Al quitar la marca queda un vacío: convertido a texto es «<NA>» (no «nan») y salía como segmento
    # («Región: <NA> (<NA>) vende menos unidades…» en Mes a mes).
    check("ni el vacío que la reemplaza («<NA>», «nan»)",
          "<na>" not in texto(salidas).lower() and "nan (" not in texto(salidas).lower())
    check("nota en el desglose del Tablero", any("no cruzaron" in x for x in resumen["bloques"]["por_dim"]["lectura"]))
    check("nota en datos_usados", "no cruzaron" in texto(datos_usados(ctx)).lower())
    check("A fondo empieza con la calidad del cruce", profundo["hallazgos"]
          and profundo["hallazgos"][0]["tipo"] == "calidad")
    peores = responder_sin_ia("¿Quién va peor?", ctx).texto
    check("el grupo de asesores cuenta nueve personas", "de 9" in peores and "de 10" not in peores)
    total_nov = float(crudo["nov"][metric].sum())
    check("el total mensual conserva las filas sin cruce", abs(cv["total"]["real"] - total_nov) < 1e-6)
    mascara_anio = pd.to_datetime(df["Fecha"]).dt.year == 2026
    check("sin_actor no descarta ventas del año",
          pd.to_numeric(lectura.loc[mascara_anio, metric]).sum()
          == pd.to_numeric(df.loc[mascara_anio, metric]).sum())
    check("nota devuelve None bajo el umbral", nota(pd.DataFrame({"x": ["a"], "m": [1]}), "m") is None)


if __name__ == "__main__":
    main()
