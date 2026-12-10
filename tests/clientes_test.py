"""Pruebas del motor de lectura de clientes y su navegación."""
from __future__ import annotations

import json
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


def test_historias_sembradas():
    from clientes_datos import ventas
    from core.clientes import analisis_clientes
    df, verdad = ventas()
    schema = {"dates": ["Fecha"], "categorical": ["Cliente", "Asesor", "Región", "Producto"],
              "text": [], "ids": [], "metrics": ["Valor"], "numeric": ["Valor"], "geography": []}
    a = analisis_clientes(df, schema, "Valor")
    tabla = a["tabla"].set_index("cliente")
    check("cada cliente sembrado cae en su segmento esperado",
          all(tabla.loc[n, "segmento"] == s for n, s in verdad.items()))
    check("el valor dormido es su promedio mensual activo", abs(
        a["segmentos"]["dormido"]["valor_mensual"] - sum(
            tabla.loc[f"Cliente {i:03d}", "promedio_mensual"] for i in range(3, 9))) < 1e-6)
    esperado = sum(tabla.loc[f"Cliente {i:03d}", "promedio_mensual"] -
                   tabla.loc[f"Cliente {i:03d}", "valor_m0"] for i in range(23, 27))
    check("el valor en riesgo es promedio menos lo vendido en m0",
          abs(a["segmentos"]["en_riesgo"]["valor_mensual"] - esperado) < 1e-6)
    check("llamar empieza por el dormido de mayor valor",
          a["llamar"][0]["segmento"] == "dormido" and a["llamar"][0]["valor_mensual"] == max(
              tabla.loc[f"Cliente {i:03d}", "promedio_mensual"] for i in range(3, 9)))
    vals = tabla.loc[tabla["valor_m0"].gt(0), "valor_m0"].sort_values(ascending=False)
    parte = vals.iloc[:round(len(vals) * .2)].sum() / vals.sum()
    check("concentración top 20 % contra cálculo manual", abs(a["concentracion"]["parte"] - parte) < 1e-9)
    check("los dos que compraron en el mes actual no salen dormidos",
          all(tabla.loc[f"Cliente {i:03d}", "segmento"] != "dormido" for i in (1, 2)))
    check("la suma por responsable cuadra con dormidos y riesgo",
          abs(sum(x["valor_mensual"] for x in a["por_responsable"]) -
              a["segmentos"]["dormido"]["valor_mensual"] -
              a["segmentos"]["en_riesgo"]["valor_mensual"]) < 1e-6)
    texto = json.dumps(a["llamar"] + tabla.head(2).to_dict("records"), ensure_ascii=False, default=str)
    check("los textos no incluyen HTML, sin cruce ni NA textual",
          "<" not in texto and "(sin cruce)" not in texto.lower() and "<NA>" not in texto)


def test_sin_cliente_y_sin_ruido():
    from core.clientes import analisis_clientes
    rng = np.random.default_rng(42)
    filas = []
    for mes in pd.period_range("2025-01", "2026-02", freq="M"):
        for i in range(40):
            if rng.random() < .8:
                filas.append({"Fecha": mes.to_timestamp() + pd.Timedelta(days=9), "Cliente": f"C{i}",
                              "Valor": 100.0})
    df = pd.DataFrame(filas)
    schema = {"dates": ["Fecha"], "categorical": ["Cliente"], "ids": [], "metrics": ["Valor"]}
    check("sin cliente no hay análisis", analisis_clientes(df.drop(columns="Cliente"), schema, "Valor") is None)
    a = analisis_clientes(df, schema, "Valor")
    check("ventas aleatorias sin historias producen pocos dormidos",
          a["segmentos"].get("dormido", {}).get("clientes", 0) < 5)


def test_app_test():
    from streamlit.testing.v1 import AppTest
    from clientes_datos import libro
    codigo = "\n".join([
        "import sys", f"sys.path.insert(0, {str(RAIZ / 'tests')!r})", "import streamlit as st",
        "if 'workbook' not in st.session_state:", "    from clientes_datos import libro",
        "    st.session_state.workbook = libro()", "    st.session_state.app_started = True",
        "    st.session_state.analysis_mode = 'completo'",
        f"exec(open({str(RAIZ / 'app.py')!r}, encoding='utf-8').read())", ""])
    at = AppTest.from_string(codigo, default_timeout=240)
    at.session_state["view_mode_radio"] = "Analista"
    at.run()
    check("el panel abre sin excepción", not at.exception)
    at.button(key="nav_sec_hacer").click().run()
    check("Clientes está en la sección Qué hacemos", any(b.label == "🧲 Clientes" for b in at.button))
    next(b for b in at.button if b.label == "🧲 Clientes").click().run()
    check("la vista abre y muestra la conclusión", not at.exception and
          any("se dejaron de mover" in str(m.value).lower() for m in at.markdown))
    from consola_test import _unidos
    at2 = AppTest.from_string(codigo, default_timeout=240)
    at2.session_state["workbook"] = _unidos()[0]
    at2.session_state["app_started"] = True
    at2.session_state["analysis_mode"] = "completo"
    at2.run()
    at2.button(key="nav_sec_hacer").click().run()
    check("sin columna de cliente la vista no aparece", not any(b.label == "🧲 Clientes" for b in at2.button))


def main():
    test_historias_sembradas()
    test_sin_cliente_y_sin_ruido()
    test_app_test()
    print("\nClientes: pruebas de motor completadas.")


if __name__ == "__main__":
    main()
