"""Regresión de las comparaciones entre rangos de días, meses, trimestres y año."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "tests"))


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print(f"OK  {label}")


def _unidos():
    from consola_test import _unidos as unidos
    return unidos()


def test_solo_periodos_con_datos():
    """El consolidado de demostración trae noviembre como un corte acumulado SIN días (todo fechado el 18): no
    se puede comparar «esta semana vs la anterior», así que ese periodo no se ofrece; el mes a la fecha sí."""
    from core import periodos
    wb, _ = _unidos()
    item = wb["sheets"]["Consolidado"]
    ids = {p["id"] for p in periodos.presets(item["processed"], item["profile"]["schema"])}
    check("sin días en la semana anterior no se ofrece «esta semana»", "semana" not in ids and "mes" in ids)
    for p in periodos.presets(item["processed"], item["profile"]["schema"]):
        check(f"«{p['nombre']}» se puede comparar", periodos.comparar(
            item["processed"], item["profile"]["schema"], "Valor venta", p["a"], p["b"]) is not None)


def test_presets_y_contribuciones():
    from core import periodos
    wb, crudo = _unidos()
    item = wb["sheets"]["Consolidado"]
    df, schema = pd.concat(crudo.values(), ignore_index=True), item["profile"]["schema"]
    lista = periodos.presets(df, schema)
    por_id = {p["id"]: p for p in lista}
    semana = por_id["semana"]
    check("semana: lunes 16 al miércoles 18 vs lunes 9 al miércoles 11",
          semana["b"] == (pd.Timestamp("2026-11-16"), pd.Timestamp("2026-11-18"))
          and semana["a"] == (pd.Timestamp("2026-11-09"), pd.Timestamp("2026-11-11")))
    check("los otros rangos quedan alineados con la última fecha",
          por_id["7_dias"]["a"] == (pd.Timestamp("2026-11-05"), pd.Timestamp("2026-11-11"))
          and por_id["7_dias"]["b"] == (pd.Timestamp("2026-11-12"), pd.Timestamp("2026-11-18"))
          and por_id["30_dias"]["a"] == (pd.Timestamp("2026-09-20"), pd.Timestamp("2026-10-19"))
          and por_id["30_dias"]["b"] == (pd.Timestamp("2026-10-20"), pd.Timestamp("2026-11-18"))
          and por_id["mes"]["a"] == (pd.Timestamp("2026-10-01"), pd.Timestamp("2026-10-18"))
          and "trimestre" not in por_id)  # el archivo empieza en agosto: el trimestre anterior no está completo
    check("el año pasado solo sale si el archivo contiene esas fechas", "anio" not in por_id)
    metrica = "Valor venta"
    c = periodos.comparar(df, schema, metrica, semana["a"], semana["b"])
    fechas_nov = pd.to_datetime(crudo["nov"]["Fecha"])
    total_a = float(crudo["nov"].loc[fechas_nov.between("2026-11-09", "2026-11-11"), metrica].sum())
    total_b = float(crudo["nov"].loc[fechas_nov.between("2026-11-16", "2026-11-18"), metrica].sum())
    check("totales de ambos rangos cuadran con la suma diaria", abs(c["total_a"]-total_a) < 1e-6
          and abs(c["total_b"]-total_b) < 1e-6)
    check("cada dimensión suma exactamente el cambio total",
          c["dimensiones"] and all(abs(d["suma"]-c["cambio"]) < 1e-6
                                    for d in c["dimensiones"]))
    lectura = periodos.lectura_periodos({**c, "preset": "semana"})
    check("lectura en español con las fechas exactas", "Esta semana" in lectura["titular"]
          and "del 16 al 18 de noviembre de 2026" in lectura["texto"])
    texto = repr((c, lectura)).casefold()
    check("las causas no nombran marcas de cruce ni valores vacíos", all(x not in texto for x in
          ("(sin cruce)", "<na>", "'nan'")))


def test_duracion_y_por_dia():
    from core.periodos import comparar
    df = pd.DataFrame({"Fecha": pd.to_datetime(["2026-11-10", "2026-11-11", "2026-11-12",
                                                "2026-11-16", "2026-11-17", "2026-11-18"]),
                       "Ventas": [10, 20, 30, 20, 40, 60], "Zona": ["N", "N", "S", "N", "S", "S"]})
    schema = {"dates": ["Fecha"], "metrics": ["Ventas"], "categorical": ["Zona"], "ids": [],
              "semantic": {"columns": [{"column": "Ventas", "semantic_type": "revenue"}]}}
    c = comparar(df, schema, "Ventas", ("2026-11-10", "2026-11-15"),
                 ("2026-11-16", "2026-11-18"))
    check("distinta longitud agrega advertencia y comparación diaria", c["advertencia_dias"]
          and c["por_dia_a"] == 10 and c["por_dia_b"] == 40 and c["dias_a"] == 3 and c["dias_b"] == 3)
    # Por día del PERIODO (6 días del 10 al 15, aunque solo 3 tengan ventas): un día sin ventas es un día en cero.


def test_promedio_no_aditivo():
    from core.periodos import comparar
    filas = []
    for fecha, grupo, valores in (("2026-11-10", "Norte", [1, 3, 5]),
                                  ("2026-11-10", "Sur", [5, 7, 9]),
                                  ("2026-11-16", "Norte", [3, 5, 7]),
                                  ("2026-11-16", "Sur", [9, 11, 13])):
        filas.extend({"Fecha": fecha, "Zona": grupo, "Índice": valor} for valor in valores)
    df = pd.DataFrame(filas)
    schema = {"dates": ["Fecha"], "metrics": ["Índice"], "categorical": ["Zona"], "ids": [],
              "semantic": {"dimensions": ["Zona"],
                           "columns": [{"column": "Índice", "semantic_type": "percentage"}]}}
    c = comparar(df, schema, "Índice", ("2026-11-10", "2026-11-10"),
                 ("2026-11-16", "2026-11-16"))
    check("para una métrica promedio, las contribuciones ponderadas suman el cambio de la media",
          c["total_a"] == 5 and c["total_b"] == 8
          and abs(c["dimensiones"][0]["suma"] - c["cambio"]) < 1e-9)


def test_nuevos_que_cesan_y_palanca():
    from core.periodos import comparar
    filas = []
    for dia, valores in (("2026-11-10", {"Fijo": 100, "Se fue": 50}),
                         ("2026-11-11", {"Fijo": 100, "Se fue": 50}),
                         ("2026-11-12", {"Fijo": 100, "Se fue": 50}),
                         ("2026-11-16", {"Fijo": 100, "Nuevo": 120}),
                         ("2026-11-17", {"Fijo": 100, "Nuevo": 120}),
                         ("2026-11-18", {"Fijo": 100, "Nuevo": 120})):
        for producto, valor in valores.items():
            filas.append({"Fecha": dia, "Producto": producto, "Ventas": valor, "Unidades": valor / 10})
    df = pd.DataFrame(filas)
    schema = {"dates": ["Fecha"], "metrics": ["Ventas", "Unidades"], "categorical": ["Producto"],
              "ids": [], "semantic": {"dimensions": ["Producto"], "columns": [
                  {"column": "Ventas", "semantic_type": "revenue", "display_name": "Ventas"},
                  {"column": "Unidades", "semantic_type": "quantity"}]}}
    c = comparar(df, schema, "Ventas", ("2026-11-10", "2026-11-12"),
                 ("2026-11-16", "2026-11-18"))
    elementos = c["dimensiones"][0]
    check("se detecta el elemento nuevo y el que dejó de aparecer",
          "Nuevo" in [x["nombre"] for x in elementos["nuevos"]]
          and "Se fue" in [x["nombre"] for x in elementos["dejaron"]])
    p = c["palanca"]
    check("volumen y ticket explican exactamente el cambio", p is not None
          and abs(p["efecto_volumen"] + p["efecto_ticket"] - c["cambio"]) < 1e-8)


def test_agente():
    from core.agente import planear
    from core.agente_herramientas import Contexto, ejecutar
    wb, _ = _unidos()
    item = wb["sheets"]["Consolidado"]
    df = pd.concat((_[key] for key in ("ago", "sep", "oct", "nov")), ignore_index=True)
    ctx = Contexto(df, item["profile"]["schema"], {"primary_metric": "Valor venta"})
    plan = planear("¿Cómo nos fue esta semana?", ctx)
    check("el agente elige comparar_periodos para esta semana",
          plan and plan[0] == ("comparar_periodos", {"preset": "semana"}))
    r = ejecutar(ctx, "comparar_periodos", {"preset": "semana"})
    check("la herramienta responde con lectura, vista y barras listas", r["ok"] and r["vista"] == "periodos"
          and r.get("grafico") and all("w" in f for f in r["grafico"]["filas"]))


def test_app_periodos():
    from ui.layouts.tabs import VISTA_PERIODOS
    codigo = f"""
import sys
sys.path.insert(0, {str(RAIZ / 'tests')!r})
import streamlit as st
from consola_test import _unidos
if "workbook" not in st.session_state:
    st.session_state.workbook = _unidos()[0]
    st.session_state.app_started = True
    st.session_state.analysis_mode = 'completo'
    st.session_state.nav_vista = {VISTA_PERIODOS!r}
exec(open({str(RAIZ / 'app.py')!r}, encoding='utf-8').read())
"""
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_string(codigo, default_timeout=240).run()
    check("Comparar periodos aparece dentro de ¿Por qué pasó?",
          any(b.key == "nav_btn_comparar_periodos" for b in at.button))
    check("la vista Comparar periodos abre y muestra una conclusión", not at.exception
          and any("van " in str(x.value) and "<style" not in str(x.value) for x in at.markdown))
    anterior = next(x.value for x in at.markdown if "van " in str(x.value) and "<style" not in str(x.value))
    control = at.radio(key="periodos_control")
    from core import periodos as _P
    ids = [x["id"] for x in _P.presets(_unidos()[0]["sheets"]["Consolidado"]["processed"],
                                        _unidos()[0]["sheets"]["Consolidado"]["profile"]["schema"])]
    otro = next(i for i in ids if i != control.value)
    control.set_value(otro).run()
    nuevo = next(x.value for x in at.markdown if "van " in str(x.value) and "<style" not in str(x.value))
    check("cambiar el preset cambia el titular", not at.exception and nuevo != anterior)


def main():
    test_solo_periodos_con_datos()
    test_presets_y_contribuciones()
    test_duracion_y_por_dia()
    test_promedio_no_aditivo()
    test_nuevos_que_cesan_y_palanca()
    test_agente()
    test_app_periodos()
    print("\nComparación de periodos: prueba completada.")


if __name__ == "__main__":
    main()
