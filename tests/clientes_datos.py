"""Ventas deterministas para probar la lectura de la cartera de clientes."""
from __future__ import annotations

import numpy as np
import pandas as pd


def ventas():
    rng = np.random.default_rng(31415)
    clientes = [f"Cliente {i:03d}" for i in range(120)]
    verdad = {}
    verdad.update({clientes[i]: "fiel" for i in range(27, 120)})
    verdad.update({clientes[i]: "dormido" for i in range(1, 9)})
    verdad[clientes[1]] = verdad[clientes[2]] = "activo"
    verdad.update({clientes[i]: "nuevo" for i in range(9, 14)})
    verdad.update({clientes[i]: "perdido" for i in range(14, 20)})
    verdad.update({clientes[i]: "recuperado" for i in range(20, 23)})
    verdad.update({clientes[i]: "en_riesgo" for i in range(23, 27)})
    verdad[clientes[0]] = "fiel"
    historias = dict(verdad)
    historias[clientes[1]] = historias[clientes[2]] = "dormido"
    filas = []
    meses = pd.period_range("2025-01", "2026-02", freq="M")
    for mes in meses:
        for i, cliente in enumerate(clientes):
            seg = historias[cliente]
            compra = True
            if seg == "dormido":
                compra = mes in (pd.Period("2025-10"), pd.Period("2025-11"))
                if i in (1, 2) and mes == pd.Period("2026-02"):
                    compra = True
            elif seg == "nuevo":
                compra = mes >= pd.Period("2026-01")
            elif seg == "perdido":
                compra = mes <= pd.Period("2025-10")
            elif seg == "recuperado":
                compra = mes <= pd.Period("2025-10") or mes == pd.Period("2026-01")
            if not compra:
                continue
            valor = 5000.0 if i == 0 else 100.0 + i
            if seg == "en_riesgo" and mes == pd.Period("2026-01"):
                valor *= 0.3
            day = 18 if mes == pd.Period("2026-02") else min(10, mes.days_in_month)
            filas.append({"Fecha": mes.to_timestamp() + pd.Timedelta(days=day - 1), "Cliente": cliente,
                          "Asesor": f"Asesor {(i % 8) + 1}", "Región": f"Región {(i % 4) + 1}",
                          "Producto": f"Producto {(i % 6) + 1}", "Valor": valor})
    # La semilla se usa para añadir diferencias pequeñas reproducibles sin cambiar las historias.
    for fila in filas:
        fila["Valor"] += float(rng.integers(0, 10))
    return pd.DataFrame(filas), verdad


def libro():
    from core.profile import profile_sheet
    df, _ = ventas()
    perfil = profile_sheet(df)
    return {"filename": "clientes.xlsx", "size_mb": 0.1, "processed_at": "2026-03-01 00:00",
            "sheets": {"Ventas": perfil}, "ocultas": [], "relationships": {}, "avisos": [], "imagenes": []}
