"""Datos estables para las pruebas de brechas de mezcla."""
import numpy as np
import pandas as pd


def datos_sembrados():
    actual = pd.Timestamp.today().to_period("M")
    meses = [actual - i for i in range(6, 0, -1)]
    personas = {"Ana Gómez": [23.75, 5.0, 23.75, 23.75, 23.75],
                "Nora Vega": [17.25, 31.0, 17.25, 17.25, 17.25]}
    for nombre in ("Persona 3", "Persona 4", "Persona 5"):
        personas[nombre] = [20.0] * 5
    personas["Venta mínima"] = [2.5, 0.0, 2.5, 2.5, 2.5]
    productos = ["Producto A", "Producto B", "Producto C", "Producto D", "Producto E"]
    filas = []
    for mes in meses:
        for persona, partes in personas.items():
            for producto, venta in zip(productos, partes):
                filas.append({"Fecha": mes.start_time, "Nombre asesor": persona,
                              "Producto": producto, "Ventas": venta})
    # La venta extraordinaria del corte en curso debe quedar fuera del análisis.
    filas.append({"Fecha": actual.start_time + pd.Timedelta(days=12), "Nombre asesor": "Ana Gómez",
                  "Producto": "Producto B", "Ventas": 100_000.0})
    df = pd.DataFrame(filas)
    schema = {"dates": ["Fecha"], "categorical": ["Nombre asesor", "Producto"], "ids": [],
              "metrics": ["Ventas"], "numeric": ["Ventas"], "geography": []}
    return df, schema


def datos_azar():
    rng = np.random.default_rng(48291)
    actual = pd.Timestamp.today().to_period("M")
    filas = []
    productos = [f"Producto {i}" for i in range(5)]
    for mes in [actual - i for i in range(3, 0, -1)]:
        for numero in range(10):
            partes = rng.dirichlet(np.full(5, 100.0))
            for producto, parte in zip(productos, partes):
                filas.append({"Fecha": mes.start_time, "Nombre asesor": f"Asesor {numero + 1}",
                              "Producto": producto, "Ventas": float(parte * 100)})
    df = pd.DataFrame(filas)
    schema = {"dates": ["Fecha"], "categorical": ["Nombre asesor", "Producto"], "ids": [],
              "metrics": ["Ventas"], "numeric": ["Ventas"], "geography": []}
    return df, schema
