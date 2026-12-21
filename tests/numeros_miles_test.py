"""Enteros con puntos de miles en las lecturas del panel."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "tests"))

from core.anomalies import detect, lectura_anomalias
from core.cross_sheet import resumir_filas
from core.descripcion import lectura_descriptiva
from core.diagnostics import _fmt, miles
from consola_test import _unidos
from rendimiento_datos import libro


def check(label, cond):
    if not cond:
        raise AssertionError(label)
    print(f"OK  {label}")


def textos(lectura):
    """Solo los textos de la lectura, sin cifras crudas ni separadores de JSON."""
    if isinstance(lectura, str):
        return [lectura]
    if isinstance(lectura, dict):
        return [texto for valor in lectura.values() for texto in textos(valor)]
    if isinstance(lectura, (list, tuple)):
        return [texto for valor in lectura for texto in textos(valor)]
    return []


def comprobar_lectura(nombre, lectura, esperado):
    texto = "\n".join(textos(lectura))
    check(f"{nombre}: sin coma de miles", not re.search(r"\d,\d{3}\b", texto))
    check(f"{nombre}: aparece {esperado}", esperado in texto)


def main():
    for numero, esperado in (
        (1088, "1.088"), (21136, "21.136"), (-4500, "-4.500"),
        (1234567, "1.234.567"), (999, "999"), (0, "0"),
        (1088.6, "1.089"), (-4500.4, "-4.500"),
        (np.int64(21136), "21.136"), (None, "—"), (np.nan, "—"),
        (pd.NA, "—"), (float("inf"), "—"),
    ):
        check(f"miles({numero}) = {esperado}", miles(numero) == esperado)

    check("las cifras cortas mantienen el punto decimal",
          _fmt(6400) == "6.4K" and _fmt(243800000) == "243.8M")

    wb, _ = _unidos()
    item = wb["sheets"]["Consolidado"]
    df, schema = item["processed"], item["profile"]["schema"]
    check("los datos de demostración tienen 1.088 registros", len(df) == 1088)

    anomalias = lectura_anomalias(detect(df, schema), df, schema)
    comprobar_lectura("Anomalías", anomalias, "de los 1.088 registros")
    comprobar_lectura("Anomalías (tarjeta)", anomalias["cifras"], "de los 1.088")
    comprobar_lectura("Descripción (demostración)", lectura_descriptiva(df, schema), "1.088 registros")

    item = libro(8000)["sheets"]["Ventas"]
    df, schema = item["processed"], item["profile"]["schema"]
    comprobar_lectura("Descripción (8.000 filas)", lectura_descriptiva(df, schema), "8.000 registros")

    resumen = resumir_filas(df[["Valor"]])
    # Todos los valores de la columna sintética son mayores de mil.
    check("el máximo de la muestra es 1.705.991", df["Valor"].max() == 1705991)
    comprobar_lectura("Cruce entre hojas", resumen, "max 1.705.991")

    print("Pruebas de miles en español completadas.")


if __name__ == "__main__":
    main()
