"""Archivos de prueba para tests/varios_archivos_test.py y tests/como_vamos_test.py.

Imitan lo que llega a un área de analítica, con sus problemas de verdad:

- las ventas de cada mes en un archivo distinto, y uno de ellos con otros
  encabezados («FECHA_VENTA», «COD_ASESOR», «VLR_VENTA») y el código como texto
  con ceros a la izquierda;
- un archivo «acumulado» que repite agosto (no se puede contar dos veces);
- el archivo de agosto trae además una hoja «Resumen» (tabla dinámica de la base);
- el corte del mes en curso en un archivo SIN columna de fecha: el día está en
  el nombre («Ventas corte 18-11-2026»);
- la estructura (cédula → asesor, supervisor, región) en otro archivo, con
  2 asesores que vendieron y no están en ella;
- los productos y su categoría en un CSV;
- las metas por cédula con los meses como columnas (Ago, Sep, Oct, Nov), con un
  asesor que tiene meta y no vendió nada.

Nada aquí es de una empresa: los nombres son inventados.
"""
from __future__ import annotations

import io

import numpy as np
import pandas as pd

ASESORES = {  # cédula: (nombre, supervisor, región, factor de rendimiento)
    1001: ("Ana Gómez", "Sara Ruiz", "Norte", 1.25),
    1002: ("Luis Mora", "Sara Ruiz", "Norte", 1.05),
    1003: ("Juan Díaz", "Sara Ruiz", "Norte", 0.70),
    1004: ("Marta León", "Pedro Gil", "Sur", 1.10),
    1005: ("Carlos Paz", "Pedro Gil", "Sur", 0.95),
    1006: ("Elena Ríos", "Pedro Gil", "Sur", 0.60),
    1007: ("Diego Sol", "Rita Mar", "Centro", 1.00),
    1008: ("Nora Vega", "Rita Mar", "Centro", 0.90),
}
SIN_ESTRUCTURA = [2001, 2002]       # vendieron, pero no están en la estructura
SIN_VENTAS = 1009                   # tiene meta, no vendió
PRODUCTOS = {"Plan Hogar": ("Hogar", 120_000), "Plan Móvil": ("Móvil", 60_000), "Equipo": ("Equipos", 450_000),
             "Recarga": ("Móvil", 20_000)}
META_POR_ASESOR = 9_000_000          # meta mensual base (valor)
CORTE = pd.Timestamp("2026-11-18")


class Subida:
    """Lo mínimo de un archivo subido en Streamlit: nombre y bytes."""

    def __init__(self, nombre: str, datos: bytes):
        self.name = nombre
        self._datos = datos

    def getvalue(self) -> bytes:
        return self._datos


def _excel(hojas: dict) -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        for nombre, df in hojas.items():
            df.to_excel(w, sheet_name=nombre, index=False)
    return buf.getvalue()


def ventas(desde: str, hasta: str, semilla: int) -> pd.DataFrame:
    rng = np.random.default_rng(semilla)
    filas = []
    for dia in pd.date_range(desde, hasta, freq="D"):
        # Se vende más a fin de mes (la curva típica no es pareja).
        peso = 1.0 + (0.9 if dia.day >= 25 else 0.0)
        for ced, (_, _, _, factor) in list(ASESORES.items()) + [(c, ("", "", "", 0.5)) for c in SIN_ESTRUCTURA]:
            n = rng.poisson(1.1 * factor * peso)
            for _ in range(n):
                prod = rng.choice(list(PRODUCTOS))
                unidades = int(rng.integers(1, 3))
                filas.append({"Fecha": dia, "Cod Asesor": ced, "Producto": prod, "Unidades": unidades,
                              "Valor venta": float(PRODUCTOS[prod][1] * unidades)})
    return pd.DataFrame(filas)


def archivos() -> list[Subida]:
    ago = ventas("2026-08-01", "2026-08-31", 1)
    sep = ventas("2026-09-01", "2026-09-30", 2)
    octu = ventas("2026-10-01", "2026-10-31", 3)
    nov = ventas("2026-11-01", str(CORTE.date()), 4)

    # Septiembre con otros encabezados y el código como texto con ceros.
    sep_raro = sep.rename(columns={"Fecha": "FECHA_VENTA", "Cod Asesor": "COD_ASESOR", "Valor venta": "VLR_VENTA",
                                   "Unidades": "UNIDADES", "Producto": "PRODUCTO"})
    sep_raro["COD_ASESOR"] = sep_raro["COD_ASESOR"].map(lambda c: f"000{c}")

    resumen = ago.groupby("Producto", as_index=False)[["Unidades", "Valor venta"]].sum()
    # Noviembre: sin columna de fecha (el día está en el nombre del archivo)... pero con el día del mes,
    # que es como llega un corte acumulado real: aquí se deja solo el acumulado por asesor y producto.
    nov_sin_fecha = nov.groupby(["Cod Asesor", "Producto"], as_index=False)[["Unidades", "Valor venta"]].sum()

    estructura = pd.DataFrame([{"Cédula": f"{c:07d}", "Nombre asesor": n, "Supervisor": s, "Región": r}
                               for c, (n, s, r, _) in ASESORES.items()]
                              + [{"Cédula": f"{SIN_VENTAS:07d}", "Nombre asesor": "Iván Paz", "Supervisor": "Rita Mar",
                                  "Región": "Centro"}])
    productos = pd.DataFrame([{"Producto": p, "Categoría": c} for p, (c, _) in PRODUCTOS.items()])
    metas = pd.DataFrame([{"Cédula": c, "Ago": META_POR_ASESOR, "Sep": META_POR_ASESOR, "Oct": META_POR_ASESOR,
                           "Nov": META_POR_ASESOR * 1.1} for c in list(ASESORES) + [SIN_VENTAS]])

    return [
        Subida("Ventas agosto 2026.xlsx", _excel({"Base": ago, "Resumen": resumen})),
        Subida("ventas_2026_09.xlsx", _excel({"Hoja1": sep_raro})),
        Subida("Ventas octubre 2026.xlsx", _excel({"Datos": octu})),
        Subida("Ventas acumulado agosto.xlsx", _excel({"Datos": ago.sample(frac=0.6, random_state=3)})),
        Subida("Ventas corte 18-11-2026.xlsx", _excel({"Corte": nov_sin_fecha})),
        Subida("Estructura comercial.xlsx", _excel({"Estructura": estructura})),
        Subida("productos.csv", productos.to_csv(index=False).encode("utf-8")),
        Subida("Metas 2026.xlsx", _excel({"Metas": metas})),
    ], {"ago": ago, "sep": sep, "oct": octu, "nov": nov}
