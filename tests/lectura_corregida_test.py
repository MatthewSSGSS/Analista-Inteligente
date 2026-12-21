"""Lo mal escrito no es otro segmento en las conclusiones (core/organizar.lectura_corregida).

El plan de acción del Excel y de la presentación decía «El mejor cumplimiento es Santa Martha, con
111%»: el diagnóstico de metas, la lectura gerencial y «Cómo va cada uno» leían los datos tal cual y
la variante mal escrita de Santa Marta (5 filas) competía como un municipio más («9 de 23» cuando
eran 20 municipios). Aquí se exige:

- que ningún texto del plan, del diagnóstico ni de la lectura gerencial nombre un valor mal escrito,
  y que las cifras sean las del cálculo a mano con esas filas sumadas a su nombre correcto;
- que «Cómo va cada uno» cuente el grupo completo sin las variantes (20, no 23);
- que los DATOS no cambien: la tabla sigue trayendo «Santa Martha» y «🧹 Ordenar y corregir» lo
  sigue proponiendo (nada se corrige en el archivo sin aprobación);
- que solo se apliquen las correcciones claras: una dudosa («Medelin» con 3 filas frente a 10 de
  «Medellín») se queda como está;
- que funcione con columnas categóricas y no se repita el trabajo en una copia ya corregida.

PYTHONPATH=. python tests/lectura_corregida_test.py
"""
import json
import logging
import warnings

import numpy as np
import pandas as pd

from core.cuadro_comparativo import cuadro_comparativo
from core.dashboard_engine import build_dashboard
from core.organizar import lectura_corregida, revisar
from core.planes import generar
from core.profile import profile_sheet

warnings.filterwarnings("ignore")
logging.disable(logging.WARNING)

MAL = ["Santa Martha", "Barranqulla"]


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print("OK  ", label)


def _base():
    rng = np.random.default_rng(4)
    ciudades = {"Santa Marta": 1.18, "Barranquilla": 1.02, "Cartagena": 0.97, "Montería": 0.9, "Sincelejo": 1.05,
                "Valledupar": 0.8, "Riohacha": 0.95, "Medellín": 1.0}
    filas = []
    for f in pd.date_range("2025-01-01", "2026-10-01", freq="MS"):
        for ciudad, factor in ciudades.items():
            for _ in range(6):
                meta = 1_000_000
                filas.append({"Fecha": f, "Ciudad": ciudad, "Asesor": f"Asesor {rng.integers(1, 9)}",
                              "Ventas": round(meta * factor * rng.normal(1, 0.05), -3), "Meta": meta})
    df = pd.DataFrame(filas)
    # 5 filas de Santa Marta con el error de siempre (y con mucho cumplimiento: la que el plan elegía)
    idx = df[df["Ciudad"] == "Santa Marta"].sample(5, random_state=1).index
    df.loc[idx, "Ciudad"] = "Santa Martha"
    df.loc[idx, "Ventas"] = 1_400_000
    df.loc[df[df["Ciudad"] == "Barranquilla"].sample(4, random_state=2).index, "Ciudad"] = "Barranqulla"
    # Una dudosa: 3 «Medelin» frente a 10 «Medellín» (menos de 5 veces): no se toca.
    med = df[df["Ciudad"] == "Medellín"]
    df = pd.concat([df[df["Ciudad"] != "Medellín"], med.head(10)], ignore_index=True)
    df.loc[df[df["Ciudad"] == "Medellín"].head(3).index, "Ciudad"] = "Medelin"
    return df


def main():
    item = profile_sheet(_base(), {"sheet_name": "Ventas", "workbook_name": "ventas.xlsx"})
    df, profile = item["processed"], item["profile"]
    sc = profile["schema"]
    corregida, aplicadas = lectura_corregida(df, sc)
    check("aplica las correcciones claras", {e["valor"] for e in aplicadas} >= set(MAL))
    check("y deja la dudosa («Medelin», 3 contra 10) como está",
          "Medelin" not in {e["valor"] for e in aplicadas} and (corregida["Ciudad"] == "Medelin").sum() == 3)
    check("los datos del archivo no cambian", (df["Ciudad"] == "Santa Martha").sum() == 5)
    check("«🧹 Ordenar y corregir» lo sigue proponiendo", "Santa Martha" in {e["valor"] for e in revisar(df, sc)["errores"]})
    check("una copia ya corregida no se vuelve a revisar", lectura_corregida(corregida, sc)[1] == [])

    dashboard = build_dashboard(df, profile)
    plan = generar(df, sc, dashboard)
    texto = json.dumps([plan, dashboard.get("insights"), dashboard.get("gerencia")], ensure_ascii=False, default=str)
    for malo in MAL:
        check(f"ni el plan, ni el diagnóstico, ni la lectura gerencial nombran «{malo}»", malo not in texto)

    # «Cumplimiento de meta» mide el último mes completo (core/diagnostics._incumplimiento_de_meta): a mano, igual.
    a_mano = corregida[corregida["Fecha"] == corregida["Fecha"].max()]
    g = a_mano.groupby("Ciudad")[["Ventas", "Meta"]].sum()
    g["c"] = g["Ventas"] / g["Meta"] * 100
    meta = next(p for p in plan["planes"] if p.get("titulo") == "Cumplimiento de meta")
    esperado = f"{int((g['c'] < 100).sum())} de {len(g)} no llegaron"
    check(f"el plan cuenta como el cálculo a mano ({esperado})", esperado in meta["situacion"])
    check(f"y el mejor cumplimiento es {g['c'].idxmax()}, a mano también", f"es {g['c'].idxmax()}," in meta["situacion"])

    c = cuadro_comparativo(df, sc, "Ciudad", "Ventas")
    ciudades = corregida["Ciudad"].nunique()
    check(f"«Cómo va cada uno» cuenta {ciudades} ciudades, no las variantes", c["total_grupo"] == ciudades
          and "Santa Martha" not in c["opciones"])

    cat = df.assign(Ciudad=df["Ciudad"].astype("category"))
    check("funciona con una columna categórica", (lectura_corregida(cat, sc)[0]["Ciudad"] == "Santa Martha").sum() == 0)
    print("\nLectura corregida: todo OK.")


if __name__ == "__main__":
    main()
