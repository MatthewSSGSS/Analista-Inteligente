"""Contexto: a cada uno se le mide contra lo que le toca, no por su tamaño.

Vender 100 mil con una meta de 200 mil es ir PEOR que vender 15 mil con una
meta de 10 mil. El volumen dice cuánto pesa alguien; el desempeño se mide
contra su vara:

1. **Su meta o presupuesto**, si existe (del archivo de metas aparte o de una
   columna de meta de la misma tabla).
2. **Su propia historia**, si no hay meta: cuánto cambió frente a su propio
   periodo anterior.
3. **El volumen**, solo para decir cuánto pesa, nunca para decir quién va mejor.

De dónde sale la meta lo decide UN lugar, `metas_de`:

- Las metas de un archivo aparte (archivos unidos, core/consolidar) viajan en
  `schema["metas_externas"]` = {métrica: tabla}, ya recortadas por los filtros
  (app.py las pone ahí con `metas_externas`). Así todas las vistas, el panel y
  los informes las ven sin cambiar la firma de cada función.
- Una columna de meta se toma con `core/como_vamos.metas_de_tabla`: una vez por
  elemento y mes. Sumarla fila a fila multiplicaba la meta de quien tiene
  muchas filas (una meta de 10 mil repetida en 30 ventas daba 300 mil) y lo
  hundía en el ranking.

Real y meta se comparan en los MISMOS meses (los que tienen meta): una meta de
2026 contra ventas de 2025-2026 inflaba el cumplimiento.

Sin Streamlit; textos planos con `**negrita**`.
"""
from __future__ import annotations

from typing import Optional

import numpy as np
import pandas as pd

from .diagnostics import _fmt

UMBRAL_RIESGO = 0.9          # 90 % de lo que toca: amarillo (el «cerca» de core/como_vamos)


def metas_externas(workbook: Optional[dict], sheet: Optional[str], filtros: Optional[dict] = None) -> dict:
    """{métrica: tabla de metas} de un archivo de metas aparte, recortadas por los filtros.
    Vacío si la hoja no es la base unida o si un filtro no se puede aplicar a la meta."""
    from .como_vamos import recortar_metas
    from .consolidar import HOJA_BASE, metas_para
    res = (workbook or {}).get("consolidado")
    if not res or sheet != HOJA_BASE:
        return {}
    salida = {}
    for metrica in dict.fromkeys(s["metrica"] for s in res.get("metas") or []):
        metas, _serie = metas_para(res, metrica)
        if metas is None or metas.empty:
            continue
        recortadas, sin = recortar_metas(metas, filtros or {})
        if recortadas is not None and not sin and not recortadas.empty:
            salida[metrica] = recortadas
    return salida


def columna_fecha(df: pd.DataFrame, schema: dict) -> Optional[str]:
    return next((c for c in (schema or {}).get("dates", []) or [] if c in df.columns), None)


def metas_de(df: pd.DataFrame, schema: dict, metrica) -> tuple[Optional[pd.DataFrame], str]:
    """(tabla de metas —una fila por elemento y mes, con «_mes», «Meta» y sus atributos—, de dónde salió).
    (None, "") si no hay meta para esa cifra."""
    if df is None or df.empty or metrica is None:
        return None, ""
    ext = ((schema or {}).get("metas_externas") or {}).get(metrica)
    if ext is not None and len(ext):
        return ext, "archivo de metas"
    from .como_vamos import metas_de_tabla
    from .performance import columna_meta
    if metrica not in df.columns:
        return None, ""
    col = columna_meta(df, schema, metrica)
    fecha = columna_fecha(df, schema)
    if col is None or not fecha:
        return None, ""
    dims = [c for c in df.columns if c in set(schema.get("categorical", [])) | set(schema.get("ids", []))
            | set(schema.get("geography", []))]
    metas, como = metas_de_tabla(df, fecha, col, dims)
    if metas is None or metas.empty:
        return None, ""
    if "se repite" in como:
        # ¿Meta del mes repetida en cada fila, o una meta POR OPERACIÓN (110 mil en cada venta
        # de 100 mil)? Decide la escala: la lectura que deja lo real más cerca de la meta.
        periodos = pd.to_datetime(df[fecha], errors="coerce").dt.to_period("M")
        filas = periodos.isin(set(metas["_mes"]))
        real = float(pd.to_numeric(df.loc[filas, metrica], errors="coerce").sum())
        por_fila = pd.to_numeric(df.loc[filas, col], errors="coerce")
        una_vez, sumada = float(metas["Meta"].sum()), float(por_fila.sum())
        if real > 0 and una_vez > 0 and sumada > 0 and abs(np.log(real / sumada)) < abs(np.log(real / una_vez)):
            x = df.loc[filas, [c for c in dims if c in df.columns]].copy()
            x["_mes"], x["Meta"] = periodos[filas], por_fila
            metas = x.dropna(subset=["Meta"]).groupby([c for c in dims if c in x.columns] + ["_mes"], observed=True,
                                                      dropna=False)["Meta"].sum().reset_index()
            como = f"«{col}» es una meta por registro: se sumó fila a fila"
    return metas, como


def _clave(serie: pd.Series) -> pd.Series:
    return serie.astype(str).str.strip()


def real_y_meta(df: pd.DataFrame, schema: dict, metrica, dim, meses=None,
                limpiar=None) -> Optional[dict]:
    """Lo real y la meta de cada elemento de `dim` en los mismos meses (los que tienen meta).

    `meses`: limitar a esos periodos (p. ej. el último mes completo). `limpiar`: la función
    con que la vista normaliza los nombres del grupo (para que las llaves coincidan).
    → {"real", "meta", "cumpl" (Series por elemento), "meses", "origen"} o None si hay menos
    de dos con meta."""
    metas, origen = metas_de(df, schema, metrica)
    fecha = columna_fecha(df, schema)
    if metas is None or not fecha or dim not in df.columns or dim not in metas.columns or metrica not in df.columns:
        return None
    periodos = pd.to_datetime(df[fecha], errors="coerce").dt.to_period("M")
    con_meta = set(metas["_mes"].dropna()) & set(periodos.dropna().unique())
    if meses is not None:
        con_meta &= set(meses)
    if not con_meta:
        return None
    m = metas[metas["_mes"].isin(con_meta)]
    norm = limpiar or _clave
    meta = pd.to_numeric(m["Meta"], errors="coerce").groupby(norm(m[dim])).sum()
    meta = meta[meta > 0]
    filas = periodos.isin(con_meta)
    real = pd.to_numeric(df.loc[filas, metrica], errors="coerce").groupby(norm(df.loc[filas, dim])).sum()
    real = real.reindex(meta.index).fillna(0.0)
    if len(meta) < 2:
        return None
    return {"real": real, "meta": meta, "cumpl": real / meta, "meses": sorted(con_meta), "origen": origen}


def tono(cumpl: Optional[float]) -> str:
    """Contra lo que toca: bien ≥ 100 %, alerta ≥ 90 %, mal; neutro sin dato."""
    if cumpl is None or pd.isna(cumpl):
        return "neutro"
    return "bien" if cumpl >= 1 else "alerta" if cumpl >= UMBRAL_RIESGO else "mal"


def _pct(x: float) -> str:
    return f"{x * 100:.0f} %"


def contraste_meta(real: pd.Series, meta: pd.Series, esperado: Optional[float] = None,
                   fmt=_fmt) -> Optional[dict]:
    """Cuando el que más vende NO es el que mejor va contra su meta, la frase que lo dice.

    `esperado`: la parte de la meta que lo normal es llevar hoy (mes en curso); el
    cumplimiento se lee contra eso. → {"texto", "mayor", "mejor", "cumpl_mayor",
    "cumpl_mejor"} o None si coinciden o no hay con qué comparar."""
    meta = meta[meta > 0]
    real = real.reindex(meta.index).fillna(0.0)
    if len(meta) < 2 or real.max() <= 0:
        return None
    cumpl = real / meta
    mayor, mejor = real.idxmax(), cumpl.idxmax()
    if mayor == mejor or cumpl[mayor] >= cumpl[mejor]:
        return None
    vara = f" (lo normal hoy: {_pct(esperado)})" if esperado else ""
    texto = (f"Quien mejor va es **{mejor}**: {_pct(cumpl[mejor])} de su meta ({fmt(real[mejor])} de "
             f"{fmt(meta[mejor])}). **{mayor}** vende más ({fmt(real[mayor])}), pero va en el "
             f"**{_pct(cumpl[mayor])}** de la suya ({fmt(meta[mayor])}){vara}.")
    return {"texto": texto, "mayor": str(mayor), "mejor": str(mejor), "cumpl_mayor": float(cumpl[mayor]),
            "cumpl_mejor": float(cumpl[mejor])}


def contraste_historia(real: pd.Series, anterior: pd.Series, contra: str = "su mes anterior",
                       fmt=_fmt) -> Optional[dict]:
    """Sin meta, la vara es su propia historia: si el que más vende no es el que mejor
    evoluciona, se dice. Solo cuentan los que tenían una base razonable (al menos un
    cuarto de la mediana): crecer 500 % desde casi nada no es desempeño, es ruido."""
    base = anterior[anterior > 0]
    if len(base) < 3:
        return None
    base = base[base >= 0.25 * float(base.median())]
    actual = real.reindex(base.index).fillna(0.0)
    if len(base) < 3 or actual.max() <= 0:
        return None
    var = actual / base - 1
    mayor, mejor = actual.idxmax(), var.idxmax()
    if mayor == mejor or var[mejor] <= var[mayor] + 0.05:
        return None
    signo = lambda v: f"{'+' if v >= 0 else '−'}{abs(v) * 100:.0f} %"  # noqa: E731
    texto = (f"Sin meta, la vara es su propia historia: quien mejor va es **{mejor}** ({signo(var[mejor])} frente a "
             f"{contra}). **{mayor}** vende más ({fmt(actual[mayor])}), pero va {signo(var[mayor])}.")
    return {"texto": texto, "mayor": str(mayor), "mejor": str(mejor), "var_mayor": float(var[mayor]),
            "var_mejor": float(var[mejor])}
