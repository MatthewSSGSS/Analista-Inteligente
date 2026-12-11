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



def test_retencion_cohortes():
    from clientes_datos import ventas, ventas_cohortes
    from core.clientes import lectura_retencion, retencion
    df, sembrado = ventas_cohortes()
    schema = {"dates": ["Fecha"], "categorical": ["Cliente", "Asesor"], "text": [], "ids": [],
              "metrics": ["Valor"], "numeric": ["Valor"], "geography": []}
    r = retencion(df, schema, "Valor")
    check("la camada del primer mes queda excluida", len(r["camadas"]) == 15 and
          r["camadas"][0]["mes"] == "2025-02")
    indexadas = {c["mes"]: c for c in r["camadas"]}
    check("la retención +1 coincide con lo sembrado", indexadas["2025-12"]["mas_1"] == .6 and
          indexadas["2026-01"]["mas_1"] == .3)
    check("la retención +3 coincide con lo sembrado", indexadas["2025-12"]["mas_3"] == .4)
    check("el valor a +3 se compara con el del primer mes",
          abs(indexadas["2025-12"]["valor_3_frente_primero"] - .1) < 1e-9)
    check("los saltos futuros son None, no cero", indexadas["2026-03"]["mas_3"] is None and
          indexadas["2026-04"]["mas_1"] is None and indexadas["2026-04"]["mas_6"] is None)
    check("el típico ponderado coincide con el cálculo manual",
          abs(r["tipico"]["mas_1"] - (11 * .6 + 3 * .3) / 14) < 1e-9 and
          abs(r["tipico"]["mas_3"] - .4) < 1e-9)
    check("las tres camadas recientes caen cerca de 30 puntos y quedan mal",
          abs(r["diferencia_recientes"] + .30) <= .07 and lectura_retencion(r)["estado"] == "mal")
    esperados = {f"Nuevo 13-{i:02d}" for i in range(4, 10)} | {f"Nuevo 14-{i:02d}" for i in range(4, 10)}
    encontrados = {c["cliente"] for c in r["sin_segunda"]}
    check("sin segunda contiene los sembrados sin vuelta y excluye quien volvió en el mes parcial",
          encontrados == esperados and sembrado["clientes"]["2026-03"][3] not in encontrados)
    check("sin segunda incluye responsable, valor inicial y texto de llamada",
          all(c["responsable"] and c["valor_primera_compra"] == 1_200_000 and
              "compró" in c["que_decirle"] and "no ha vuelto" in c["que_decirle"] for c in r["sin_segunda"]))
    llamadas = json.dumps(r["sin_segunda"], ensure_ascii=False)
    check("los textos de llamada no contienen HTML, NA, nan ni sin cruce",
          all(t not in llamadas.lower() for t in ("<", "nan", "(sin cruce)")))
    lectura = json.dumps(lectura_retencion(r), ensure_ascii=False)
    check("la lectura está limpia de HTML, NA, nan y sin cruce",
          all(t not in lectura.lower() for t in ("<", "nan", "(sin cruce)")))
    from core.agente import planear
    from core.agente_herramientas import Contexto
    contexto = Contexto(df, schema, {"primary_metric": "Valor"})
    frases = (chr(191) + "Se quedan los nuevos?", "quienes vuelven", "retencion",
              "segunda compra", "recompra")
    check("el agente dirige preguntas de retencion a clientes",
          all(planear(pregunta, contexto)[0][0] == "clientes" for pregunta in frases))
    df_ventas, _ = ventas()
    check("la cartera original con camadas pequeñas no se cae",
          retencion(df_ventas, schema, "Valor") is None or isinstance(retencion(df_ventas, schema, "Valor"), dict))
    check("sin columna de cliente no hay retención", retencion(df.drop(columns="Cliente"), schema, "Valor") is None)


def test_app_test():
    from streamlit.testing.v1 import AppTest
    from clientes_datos import libro, libro_cohortes
    codigo = "\r\n".join([
        "import sys", f"sys.path.insert(0, {str(RAIZ / 'tests')!r})", "import streamlit as st",
        "if 'workbook' not in st.session_state:", "    from clientes_datos import libro",
        "    st.session_state.workbook = libro()", "    st.session_state.app_started = True",
        "    st.session_state.analysis_mode = 'completo'",
        f"exec(open({str(RAIZ / 'app.py')!r}, encoding='utf-8').read())", ""])
    at = AppTest.from_string(codigo, default_timeout=240)
    at.session_state["view_mode_radio"] = "Analista"
    at.run()
    check("el panel abre sin excepción", not at.exception)
    at.button(key="nav_sec_equipo").click().run()
    check("Clientes está en la sección ¿Quién va bien?", any(b.label == "🧲 Clientes" for b in at.button))
    next(b for b in at.button if b.label == "🧲 Clientes").click().run()
    check("la vista abre y muestra la conclusión", not at.exception and
          any("se dejaron de mover" in str(m.value).lower() for m in at.markdown))
    at_cohortes = AppTest.from_string(codigo, default_timeout=240)
    at_cohortes.session_state["workbook"] = libro_cohortes()
    at_cohortes.session_state["app_started"] = True
    at_cohortes.session_state["analysis_mode"] = "completo"
    at_cohortes.session_state["view_mode_radio"] = "Analista"
    at_cohortes.run()
    at_cohortes.button(key="nav_sec_equipo").click().run()
    next(b for b in at_cohortes.button if b.label == chr(129522) + " Clientes").click().run()
    check("la vista cohortes muestra " + chr(191) + "Se quedan los nuevos?", not at_cohortes.exception and
          any(chr(191) + "Se quedan los nuevos?" in str(m.value) for m in at_cohortes.markdown))
    from consola_test import _unidos
    at2 = AppTest.from_string(codigo, default_timeout=240)
    at2.session_state["workbook"] = _unidos()[0]
    at2.session_state["app_started"] = True
    at2.session_state["analysis_mode"] = "completo"
    at2.run()
    at2.button(key="nav_sec_equipo").click().run()
    check("sin columna de cliente la vista no aparece", not any(b.label == "🧲 Clientes" for b in at2.button))


def main():
    test_historias_sembradas()
    test_sin_cliente_y_sin_ruido()
    test_retencion_cohortes()
    test_app_test()
    print("\r\nClientes: pruebas de motor completadas.")


if __name__ == "__main__":
    main()
