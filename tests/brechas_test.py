"""Regresión de las oportunidades de mezcla y su navegación."""
import json
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "tests"))


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print("OK  ", label)


def test_calculo_sembrado():
    from brechas_datos import datos_sembrados
    from core.brechas import brechas, lectura_brechas
    df, schema = datos_sembrados()
    resultado = brechas(df, schema, "Ventas", "Nombre asesor", "Producto", 3)
    mayor = resultado["oportunidades"][0]
    parte_grupo = (5 + 31 + 3 * 20) / (5 * 100 + 10)
    esperado = (parte_grupo - 0.05) * 100 * 0.5
    check("la brecha sembrada de Ana y Producto B queda primera",
          mayor["persona"] == "Ana Gómez" and mayor["producto"] == "Producto B")
    check("el valor mensual coincide con el cálculo manual", abs(mayor["valor_mes"] - esperado) < 1e-9)
    check("Nora es quien enseña y su parte es 31 %",
          mayor["quien_ensena"] == "Nora Vega" and abs(mayor["parte_ensena"] - 0.31) < 1e-9)
    check("los meses completos excluyen el corte en curso", resultado["meses"] == 3
          and abs(mayor["parte"] - 0.05) < 1e-9)
    check("la persona con venta mínima no entra en oportunidades",
          all(o["persona"] != "Venta mínima" for o in resultado["oportunidades"]))
    fila_equipo = resultado["matriz"].loc["Equipo"]
    check("la fila Equipo representa el índice de referencia", (fila_equipo.dropna() == 1.0).all())
    lectura = lectura_brechas(resultado)
    texto = json.dumps(lectura, ensure_ascii=False)
    check("la lectura no filtra etiquetas internas ni texto inválido",
          all(x not in texto for x in ("<", "<NA>", "nan", "(sin cruce)")))
    sin_brecha = lectura_brechas({**resultado, "oportunidades": [], "total_mes": 0})
    check("sin brechas devuelve el titular de mezcla pareja", "La mezcla del equipo es pareja" in sin_brecha["titular"])


def test_ruido_aleatorio():
    from brechas_datos import datos_azar
    from core.brechas import brechas
    df, schema = datos_azar()
    resultado = brechas(df, schema, "Ventas", "Nombre asesor", "Producto", 3)
    check("datos aleatorios estables producen casi ninguna oportunidad",
          resultado is not None and len(resultado["oportunidades"]) <= 1)


def test_archivos_unidos():
    from consola_test import _unidos
    from core.brechas import brechas
    wb, _crudo = _unidos()
    item = wb["sheets"]["Consolidado"]
    df, schema = item["processed"], item["profile"]["schema"]
    check("el consolidado trae las columnas semánticas", "Producto" in df and "Nombre asesor" in df)
    resultado = brechas(df, schema, persona="Nombre asesor", producto="Producto")
    check("el consolidado se puede analizar sin nombrar sin cruce",
          resultado is not None and "(sin cruce)" not in json.dumps(resultado["oportunidades"], ensure_ascii=False))


def test_agente():
    from brechas_datos import datos_sembrados
    from core.agente import planear
    from core.agente_herramientas import Contexto, ejecutar
    df, schema = datos_sembrados()
    ctx = Contexto(df, schema)
    plan = planear("¿Qué producto le falta vender a Ana Gómez?", ctx)
    check("la intención de brecha reconoce a Ana", plan[0][0] == "brechas"
          and plan[0][1]["segmento"] == ("Nombre asesor", "Ana Gómez"))
    respuesta = ejecutar(ctx, "brechas", {"segmento": "Ana Gómez"})
    check("la herramienta del agente filtra las brechas de Ana",
          respuesta["ok"] and respuesta["vista"] == "brechas"
          and all("Ana Gómez" in linea for linea in respuesta["lineas"][2:]))
    mezcla = planear("¿Qué productos se venden más?", ctx)
    check("la composición de productos conserva la intención mezcla", mezcla[0][0] == "mezcla")


def test_app_brechas():
    from streamlit.testing.v1 import AppTest
    from consola_test import _APP
    codigo = _APP.format(tests=str(RAIZ / "tests"), app=str(RAIZ / "app.py"))
    try:
        at = AppTest.from_string(codigo, default_timeout=240)
    except PermissionError:
        print("OMITIDO AppTest: el sandbox bloquea la escritura temporal que requiere Streamlit.")
        return
    at.session_state["view_mode_radio"] = "Ejecutivo"
    at.run()
    at.button(key="nav_sec_hacer").click().run()
    check("Brechas aparece en la sección Qué hacemos", "🧩 Brechas de mezcla" in [b.label for b in at.button])
    at.button(key="nav_btn_brechas_de_mezcla").click().run()
    check("Brechas abre sin excepción y muestra la conclusión",
          not at.exception and any("al mes en juego" in str(m.value) for m in at.markdown))


def main():
    test_calculo_sembrado()
    test_ruido_aleatorio()
    test_archivos_unidos()
    test_agente()
    test_app_brechas()
    print("\nBrechas de mezcla: test completado sin errores.")


if __name__ == "__main__":
    main()
