"""Datos deterministas para medir el rendimiento del panel."""
from __future__ import annotations

import numpy as np
import pandas as pd


def ventas(filas=200_000, semilla=7):
    """Ventas con metas repetidas por asesor y mes, como en las bases reales."""
    rng = np.random.default_rng(semilla)
    inicio = pd.Timestamp("2025-01-01")
    fin = pd.Timestamp("2026-02-17")
    dias = pd.date_range(inicio, fin, freq="D")
    fecha = dias.to_numpy()[rng.integers(0, len(dias), size=filas)]
    if filas:
        fecha[0] = inicio
    if filas > 1:
        fecha[1] = fin
    asesor_n = rng.integers(0, 40, size=filas)
    supervisor_n = asesor_n // 5
    region_n = asesor_n % 5
    producto_n = rng.integers(0, 12, size=filas)
    mes = pd.DatetimeIndex(fecha).to_period("M")
    valores_meta = 8_000_000 + asesor_n * 125_000 + mes.month * 50_000
    unidades = rng.integers(1, 20, size=filas)
    valor = unidades * rng.integers(8_000, 90_000, size=filas)
    return pd.DataFrame({
        "Fecha": fecha,
        "Cliente": np.char.add("Cliente ", np.char.zfill(rng.integers(0, 3000, size=filas).astype(str), 4)),
        "Asesor": np.char.add("Asesor ", np.char.zfill(asesor_n.astype(str), 2)),
        "Supervisor": np.char.add("Supervisor ", np.char.zfill(supervisor_n.astype(str), 2)),
        "Región": np.char.add("Región ", region_n.astype(str)),
        "Producto": np.char.add("Producto ", np.char.zfill(producto_n.astype(str), 2)),
        "Categoría": np.char.add("Categoría ", (producto_n // 3).astype(str)),
        "Unidades": unidades,
        "Valor": valor,
        "Meta": valores_meta,
    })


def libro(filas=200_000):
    """Libro con la estructura devuelta por ``core.loader.load_workbook``."""
    from core.profile import profile_sheet

    perfil = profile_sheet(ventas(filas))
    return {
        "filename": "rendimiento_sintetico.xlsx",
        "size_mb": 0.0,
        "processed_at": "2026-02-17 00:00",
        "sheets": {"Ventas": perfil},
        "ocultas": [],
        "relationships": {},
        "avisos": [],
        "imagenes": [],
    }
