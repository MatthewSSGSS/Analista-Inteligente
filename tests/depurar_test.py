"""«✂️ Qué usar del archivo» (core/depurar.py): columnas que no se usan y registros que no cuentan.

Lo que se protege:

- las sugerencias dicen por qué: una columna casi vacía, una constante, «Archivo de origen», un
  código que repite a un nombre (aunque un «(sin cruce)» junte dos códigos) y una columna que es la
  suma de otras (un «Total» que contaría dos veces);
- registros que no deben sumar: anulados, devoluciones, pruebas y filas de total;
- aplicar deja fuera columnas y registros SIN tocar la hoja cargada (se puede deshacer);
- antes de quitar la cifra principal, la única fecha o la meta, se avisa el efecto;
- en la app: lo excluido no suma en ninguna cifra, se ve como ficha «✂️» y «Limpiar filtros» no lo
  devuelve (no es un filtro).

PYTHONPATH=. python tests/depurar_test.py
"""
from core.diagnostics import miles
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from core import depurar as D
from core.profile import profile_sheet

warnings.filterwarnings("ignore")
RAIZ = Path(__file__).resolve().parents[1]


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print("OK  ", label)


def _archivo():
    rng = np.random.default_rng(3)
    filas = []
    asesores = {101: "Ana", 102: "Beto", 103: "Carla"}
    for i, dia in enumerate(pd.date_range("2026-08-01", "2026-10-31", freq="D")):
        for cod, nombre in asesores.items():
            contado, credito = float(rng.integers(50, 150)), float(rng.integers(10, 60))
            estado = "Anulada" if i % 17 == 0 and cod == 101 else ("Devolución" if i % 23 == 0 else "Facturada")
            filas.append({"Fecha": dia, "Cod asesor": cod, "Asesor": nombre, "Estado": estado,
                          "Contado": contado, "Crédito": credito, "Total venta": contado + credito,
                          "País": "Colombia", "Observación": None, "Archivo de origen": f"ventas_{dia:%m}.xlsx"})
    filas.append({"Fecha": pd.Timestamp("2026-10-31"), "Cod asesor": None, "Asesor": "Total general", "Estado": "",
                  "Contado": 99_999.0, "Crédito": 0.0, "Total venta": 99_999.0, "País": "Colombia", "Observación": None,
                  "Archivo de origen": "ventas_10.xlsx"})
    item = profile_sheet(pd.DataFrame(filas), {"sheet_name": "V", "workbook_name": "v.xlsx"})
    return item


def test_sugerencias_de_columnas():
    item = _archivo()
    df, schema = item["processed"], item["profile"]["schema"]
    s = D.sugerencias_columnas(df, schema)
    check("una columna casi vacía", "Observación" in s and "vacía" in s["Observación"] if "Observación" in df.columns
          else True)
    check("una constante («País» siempre Colombia)", "País" in s and "mismo valor" in s["País"])
    check("el archivo de origen", "Archivo de origen" in s)
    check("el código que repite al nombre", "Cod asesor" in s and "«Asesor»" in s["Cod asesor"])
    check("el total que es la suma de otras", "Total venta" in s and "Contado" in s["Total venta"]
          and "Crédito" in s["Total venta"])


def test_sugerencias_de_registros():
    item = _archivo()
    df, schema = item["processed"], item["profile"]["schema"]
    s = {x["columna"]: x for x in D.sugerencias_filas(df, schema, "Contado")}
    check("anuladas y devoluciones en «Estado»", "Estado" in s and set(s["Estado"]["valores"]) == {"Anulada", "Devolución"})
    check("con cuántos registros y cuánto aportan", s["Estado"]["n"] > 0 and s["Estado"]["aporte"] > 0)
    check("la fila de «Total general»", "Asesor" in s and s["Asesor"]["valores"] == ["Total general"])


def test_aplicar_sin_tocar_la_hoja():
    item = _archivo()
    df, schema = item["processed"], item["profile"]["schema"]
    antes = (len(df), list(df.columns))
    dep = {"columnas": ["Total venta", "Cod asesor"], "filas": [{"columna": "Estado", "valores": ["Anulada", "Devolución"]},
                                                                {"columna": "Asesor", "valores": ["Total general"]}]}
    d2, s2 = D.aplicar(df, schema, dep)
    check("las columnas quedan fuera del análisis", "Total venta" not in d2.columns and "Total venta" not in s2["metrics"])
    check("los registros no cuentan", not d2["Estado"].isin(["Anulada", "Devolución"]).any()
          and not (d2["Asesor"] == "Total general").any())
    fuera = D.mascara_fuera(df, dep["filas"])
    check("la suma excluye exactamente su aporte",
          abs(pd.to_numeric(d2["Contado"]).sum() - (pd.to_numeric(df["Contado"]).sum()
                                                    - pd.to_numeric(df.loc[fuera, "Contado"]).sum())) < 1e-6)
    check("la hoja cargada no cambia (se puede deshacer)", (len(df), list(df.columns)) == antes)
    check("sin decisiones, no se toca nada", D.aplicar(df, schema, D.vacia())[0] is df)
    check("la ficha de contexto lo dice", "registros fuera" in D.frase_ficha(dep, df) and "2 columnas" in D.frase_ficha(dep, df))


def test_avisa_el_efecto():
    item = _archivo()
    df, schema = item["processed"], item["profile"]["schema"]
    check("quitar la cifra principal avisa cuál queda",
          "cifra principal" in (D.efecto_de_quitar("Contado", df, schema, "Contado") or ""))
    check("quitar la única fecha avisa que se pierde el mes en curso",
          "única fecha" in (D.efecto_de_quitar("Fecha", df, schema, "Contado") or ""))
    check("quitar una columna cualquiera no avisa nada", D.efecto_de_quitar("País", df, schema, "Contado") is None)


def test_en_la_app():
    from streamlit.testing.v1 import AppTest
    sys.path.insert(0, str(RAIZ / "tests"))
    from consola_test import _APP
    at = AppTest.from_string(_APP.format(tests=str(RAIZ / "tests"), app=str(RAIZ / "app.py")), default_timeout=240)
    at.session_state["view_mode_radio"] = "Analista"
    at.run()
    item = at.session_state["workbook"]["sheets"]["Consolidado"]
    total = len(item["processed"])
    item["depuracion"] = {"columnas": ["Archivo de origen"], "filas": [{"columna": "Región", "valores": ["Centro"]}]}
    at.run()
    check("la app abre con lo excluido, sin errores", not at.exception)
    html = " ".join(str(m.value) for m in at.markdown)
    n_centro = int((item["processed"]["Región"].astype(str) == "Centro").sum())
    check("la ficha «✂️» dice cuántos registros quedan fuera", f"{miles(n_centro)} registros fuera" in html)
    check("y el conteo de registros ya los descuenta", f"{miles(total - n_centro)} registros" in html)
    at.session_state["filters"] = {}
    at.run()
    html = " ".join(str(m.value) for m in at.markdown)
    check("«Limpiar filtros» no los devuelve (no es un filtro)", f"{miles(n_centro)} registros fuera" in html)
    at.session_state["nav_vista"] = "✂️ Qué usar del archivo"
    at.session_state["nav_seccion"] = "datos"
    at.run()
    check("la vista abre", not at.exception)


def main():
    test_sugerencias_de_columnas()
    test_sugerencias_de_registros()
    test_aplicar_sin_tocar_la_hoja()
    test_avisa_el_efecto()
    test_en_la_app()
    print("\nQué usar del archivo: todo en orden.")


if __name__ == "__main__":
    main()
