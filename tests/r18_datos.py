"""Tres productos sintéticos para probar el informe de varias hojas."""
from core.profile import profile_sheet
import pandas as pd


def productos():
    hojas = []
    for i in range(3):
        filas = []
        for p in pd.period_range("2023-01", "2026-02", freq="M"):
            for nombre, factor in (("Norte", 1), ("Sur", 2)):
                filas.append({"Fecha": p.start_time, "Región": nombre,
                              "Ventas": (100 + p.year - 2023 + p.month) * factor * (i + 1),
                              "Meta": 120 * factor * (i + 1)})
        item = profile_sheet(pd.DataFrame(filas))
        hojas.append((f"Producto {i+1}", item["processed"], item["profile"]["schema"]))
    return hojas