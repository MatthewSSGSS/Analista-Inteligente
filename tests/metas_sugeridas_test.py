"""Regresiones del reparto de metas sugeridas por persona."""
from __future__ import annotations

import io
import sys
from pathlib import Path
import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "tests"))


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print("OK  " + label)


def _sinteticos():
    rng = np.random.default_rng(431)
    filas = []
    for i, mes in enumerate(pd.period_range("2026-02", "2026-11", freq="M")):
        fin = 18 if mes == pd.Period("2026-11", "M") else mes.days_in_month
        for dia in range(1, fin + 1):
            for persona, base, mult in (("Ana", 100.0, 1.10 ** i), ("Bruno", 100.0, 1.0),
                                         ("Carla", 100.0, .92 ** i), ("Diego", 0.0, 1.0)):
                venta = (base * mult / fin) if base else 0.0
                filas.append({"Fecha": mes.start_time + pd.Timedelta(days=dia - 1), "Agente": persona,
                              "Venta": venta + (rng.random() * .001 if base else 0.0)})
    df = pd.DataFrame(filas)
    schema = {"dates": ["Fecha"], "categorical": ["Agente"], "metrics": ["Venta"], "numeric": ["Venta"],
              "ids": [], "geography": []}
    return df, schema


def test_con_consolidado():
    from consola_test import _unidos
    from core.metas_sugeridas import sugerir
    from core.resumen_dia import metas_disponibles
    wb, _ = _unidos()
    item = wb["sheets"]["Consolidado"]
    df, schema = item["processed"], item["profile"]["schema"]
    metas, _, _ = metas_disponibles(df, schema, "Valor venta", "Fecha", wb, "Consolidado", {})
    s = sugerir(df, schema, "Valor venta", metas=metas)
    check("objetivo posterior al corte parcial es diciembre de 2026", s["mes_objetivo"] == "2026-12")
    check("suma propuesta igual al total repartido (±1 %)",
          abs(sum(x["sugerida"] for x in s["filas"]) - s["total"]) <= s["total"] * .01)
    check("(sin cruce) nunca recibe meta", all(x["nombre"].casefold() != "(sin cruce)" for x in s["filas"]))
    check("las etiquetas no contienen nulos impresos",
          all(x["nombre"].casefold() not in ("<na>", "nan") for x in s["filas"]))
    fija = metas[metas["_mes"].astype(str).eq("2026-12")]
    esperado_meta = float(fija["Meta"].sum()) if len(fija) else None
    con_meta = sugerir(df, schema, "Valor venta", metas=metas)
    check("total predeterminado usa metas del objetivo si existen",
          con_meta["total"] == esperado_meta if esperado_meta is not None else not con_meta["hay_meta_objetivo"])
    dim = s["dim"]
    nombres = [r["nombre"] for r in s["filas"][:2]]
    metas_obj = pd.DataFrame({dim: nombres, "_mes": pd.PeriodIndex(["2026-12"] * 2, freq="M"),
                              "Meta": [7000.0, 3000.0]})
    meta_objetivo = sugerir(df, schema, "Valor venta", dim=dim, metas=metas_obj)
    check("una meta existente para el objetivo define el total", meta_objetivo["total"] == 10000)
    sin_metas = sugerir(df, schema, "Valor venta", metas=None)
    potencial = sum(r["historia"] * 1.05 for r in sin_metas["filas"])
    check("sin meta objetivo el total predeterminado usa potencial por 1.05 (redondeado a 3 cifras)",
          abs(sin_metas["total"] - float(f"{potencial:.3g}")) < 1e-6)
    check("quien no tiene ventas no queda con meta 0", all(r["sugerida"] > 0 for r in s["filas"]))


def test_historias_y_realismo():
    from core.metas_sugeridas import sugerir, tabla_para_cargar, lectura
    df, schema = _sinteticos()
    s = sugerir(df, schema, "Venta", dim="Agente", total=10000)
    partes = {r["nombre"]: r["potencial_parte"] for r in s["filas"]}
    check("crecimiento supera a estable y caída",
          partes["Ana"] > partes["Bruno"] > partes["Carla"])
    ana = next(r for r in s["filas"] if r["nombre"] == "Ana")
    check("a quien crece se le propone más que su promedio", ana["sugerida"] > ana["historia"])
    diego = next(r for r in s["filas"] if r["nombre"] == "Diego")
    check("persona nueva sin ventas se marca sin historia", diego["realismo"] == "sin historia")
    imposible = sugerir(df, schema, "Venta", dim="Agente", total=1000000)
    check("una meta superior al 125 % del mejor mes sale improbable",
          any(r["realismo"] == "improbable" for r in imposible["filas"]))
    s["filas"][0]["sugerida"] = 2 * (s["filas"][0]["mejor_mes"] or 0)
    s["filas"][0]["realismo"] = "improbable"
    check("lectura alerta ante meta por encima de 125 % del mejor mes",
          lectura(s)["estado"] == "alerta" and "125 %" in lectura(s)["que_hacer"][0]["texto"])
    check("los pesos se renormalizan sin clientes", abs(sum(s["pesos"].values()) - 1) < 1e-9
          and "clientes" not in s["pesos"])
    tabla = tabla_para_cargar(s)
    check("formato de carga tiene dimensión, Mes y Meta", list(tabla.columns) == ["Agente", "Mes", "Meta"])


def test_excel_se_reconoce_como_meta():
    from varios_archivos_datos import archivos
    from core.consolidar import consolidar, libro_consolidado, metas_para
    from core.loader import load_workbook
    from core.metas_sugeridas import sugerir, tabla_para_cargar
    origenes, _ = archivos()
    libros = [load_workbook(origen) for origen in origenes]
    wb = libro_consolidado(consolidar(libros))
    item = wb["sheets"]["Consolidado"]
    df, schema = item["processed"], item["profile"]["schema"]
    s = sugerir(df, schema, "Valor venta", total=1234567)
    tabla = tabla_para_cargar(s)
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        tabla.to_excel(writer, index=False, sheet_name="Metas")
    buffer.seek(0)
    buffer.name = f"Metas Valor venta {s['mes_objetivo']}.xlsx"
    meta_wb = load_workbook(buffer)
    unida = libro_consolidado(consolidar(libros + [meta_wb]))
    serie = next((x for x in unida["consolidado"]["metas"]
                  if x["id"].startswith("Metas Valor venta") and x["metrica"] == "Valor venta"), None)
    check("consolidado interpreta la descarga como metas externas", serie is not None)
    cargadas = serie["metas"] if serie else pd.DataFrame()
    from core.metas_sugeridas import metas_consolidadas
    cargadas = metas_consolidadas(unida, "Valor venta", s["dim"])
    check("la hoja conserva mes objetivo y total", len(cargadas) > 0
          and cargadas["_mes"].astype(str).eq(s["mes_objetivo"]).all()
          and abs(float(cargadas["Meta"].sum()) - s["total"]) <= s["total"] * .01)


def test_agente():
    from core.agente import planear
    from core.agente_herramientas import Contexto, ejecutar
    df, schema = _sinteticos()
    df["Agente"] = df["Agente"].replace("Ana", "Pedro Gil")
    ctx = Contexto(df, schema, {"primary_metric": "Venta"})
    plan = planear("¿Qué meta le pongo a Pedro Gil?", ctx)
    check("el agente planea metas con el segmento", plan[0][0] == "metas_sugeridas"
          and plan[0][1].get("segmento") == ("Agente", "Pedro Gil"))
    r = ejecutar(ctx, "metas_sugeridas", {"quien": "Pedro Gil"})
    check("la herramienta devuelve sugerencia individual y realismo",
          r["ok"] and r["vista"] == "metas" and any("Pedro Gil" in x and "realismo" in x for x in r["lineas"]))


def test_apptest():
    from streamlit.testing.v1 import AppTest
    codigo = ("import sys\nsys.path.insert(0, {tests!r})\nimport streamlit as st\n"
              "if 'workbook' not in st.session_state:\n    from consola_test import _unidos\n"
              "    st.session_state.workbook = _unidos()[0]\n    st.session_state.app_started = True\n"
              "    st.session_state.analysis_mode = 'completo'\n    st.session_state.view_mode_radio = 'Analista'\n"
              "exec(open({app!r}, encoding='utf-8').read())\n").format(
                  tests=str(RAIZ / "tests"), app=str(RAIZ / "app.py"))
    at = AppTest.from_string(codigo, default_timeout=240)
    at.session_state["view_mode_radio"] = "Analista"
    at.run()
    at.button(key="nav_sec_hacer").click().run()
    check("AppTest muestra metas sugeridas en ¿Qué hacemos?", not at.exception
          and "📐 Metas del próximo mes" in [b.label for b in at.button])
    at.button(key="nav_btn_metas_del_proximo_mes").click().run()
    check("AppTest abre metas y dibuja conclusión", not at.exception
          and any("Para diciembre de 2026" in m.value for m in at.markdown))


def main():
    test_con_consolidado()
    test_historias_y_realismo()
    test_excel_se_reconoce_como_meta()
    test_agente()
    test_apptest()
    print("\nMetas sugeridas: pruebas completadas.")


if __name__ == "__main__":
    main()
