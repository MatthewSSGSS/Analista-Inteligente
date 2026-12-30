"""Piezas comunes de las lecturas de vista (Descripción, Finanzas, Anomalías).

Datos planos con la forma que dibujan los gráficos de `ui/components/graficos_svg.py`
(columnas por mes, barras horizontales, dona, curva de concentración), calculados una vez
y sin Streamlit. Los textos usan `**negrita**`; la vista escapa todo.
"""
from __future__ import annotations

from typing import Optional

import pandas as pd

from .diagnostics import _fmt, _periodo_parcial
from .explorador import columna_fecha
from .idioma import MESES_CORTOS_ES, MESES_ES, mes_y_anio, pct as porcentaje
from .idioma import t as traducir

MESES_CORTOS = MESES_CORTOS_ES
MESES = MESES_ES


def mes_a_medias(fechas) -> bool:
    """¿El último mes de los datos va a medias? La misma regla del Tablero (`como_vamos.corte`).

    Un archivo mensual fecha cada mes el día 1: ese mes está completo, no a medias."""
    f = pd.to_datetime(pd.Series(fechas), errors="coerce").dropna()
    if f.empty:
        return False
    ultimo = f.max()
    dias = f[f.dt.to_period("M") == ultimo.to_period("M")].dt.day.nunique()
    return bool((dias >= 3 or ultimo.day != 1) and ultimo.day < ultimo.days_in_month)


def mes_corto(p) -> str:
    p = pd.Period(p, "M")
    return mes_y_anio(p, abreviar_anio=True)


def mes_largo(p) -> str:
    p = pd.Period(p, "M")
    return mes_y_anio(p, largo=True)


def pct(v, signo: bool = False) -> str:
    if v is None or pd.isna(v):
        return "—"
    return porcentaje(v * 100, decimales=0, signo=signo)


def tono(v, malo_si_sube: bool = False, umbral: float = 0.0) -> str:
    if v is None or pd.isna(v) or abs(v) <= umbral:
        return ""
    return "mal" if (v > 0) == malo_si_sube else "bien"


def numerica(df: pd.DataFrame, col) -> pd.Series:
    if col not in df.columns:
        return pd.Series(dtype="float64")
    return pd.to_numeric(df[col], errors="coerce").astype("float64")


class Meses:
    """Los meses del archivo: cuál es el último completo, cuál va a medias y la serie de cada cifra."""

    def __init__(self, df: pd.DataFrame, schema: dict):
        self.fecha = columna_fecha(df, schema)
        self.periodos = (pd.to_datetime(df[self.fecha], errors="coerce").dt.to_period("M") if self.fecha
                         else pd.Series(pd.NaT, index=df.index))
        disponibles = sorted(self.periodos.dropna().unique())
        self.parcial = bool(self.fecha) and len(disponibles) >= 2 and _periodo_parcial(df, self.fecha)
        self.todos = disponibles
        completos = disponibles[:-1] if self.parcial else disponibles
        self.ultimo = completos[-1] if completos else None          # el último mes completo
        self.anterior = completos[-2] if len(completos) >= 2 else None
        self.en_curso = disponibles[-1] if self.parcial else None

    def serie(self, valores: pd.Series, suma: bool = True) -> pd.Series:
        if not self.fecha:
            return pd.Series(dtype="float64")
        g = valores.groupby(self.periodos)
        s = g.sum(min_count=1) if suma else g.mean()
        return s.reindex(self.todos)

    def columnas(self, serie: pd.Series, fmt=_fmt, ultimos: int = 13, metas: Optional[pd.Series] = None) -> list[dict]:
        """La serie en el formato de `graficos_svg.columnas_meses` (el mes a medias, rayado)."""
        salida = []
        for p in list(serie.index)[-ultimos:]:
            v = serie.get(p)
            v = 0.0 if v is None or pd.isna(v) else float(v)
            salida.append({"mes": mes_corto(p), "valor": max(v, 0.0), "valor_txt": fmt(v), "parcial": p == self.en_curso,
                           "meta": float(metas[p]) if metas is not None and p in metas.index and pd.notna(metas[p]) else None,
                           "anio_pasado": float(serie.get(p - 12)) if p - 12 in serie.index and pd.notna(serie.get(p - 12)) else None})
        return salida


def barras(valores: pd.Series, total: Optional[float] = None, var: Optional[pd.Series] = None, limite: int = 10,
           fmt=_fmt, malo_si_sube: bool = False) -> list[dict]:
    """Las filas de `graficos_svg.barras_h` (del mayor al menor, la barra relativa al mayor). `total`
    es el del grupo COMPLETO (no el de las barras dibujadas)."""
    v = valores.dropna().sort_values(ascending=False)
    if v.empty:
        return []
    tope = float(v.abs().max()) or 1.0
    total = float(total if total is not None else v.sum()) or 1.0
    filas = []
    for nombre, x in v.head(limite).items():
        cambio = var.get(nombre) if var is not None else None
        filas.append({"nombre": str(nombre), "valor": fmt(x), "w": max(0.0, min(100.0, abs(float(x)) / tope * 100)),
                      "tono": "", "nota": traducir("{parte} del total",
                            parte=porcentaje(float(x) / total * 100, 0)),
                      "var": pct(cambio, True) if cambio is not None and pd.notna(cambio) else "",
                      "var_tono": tono(cambio, malo_si_sube)})
    return filas


def dona(valores: pd.Series, var: Optional[pd.Series] = None, maximo: int = 6,
         total: Optional[float] = None) -> list[dict]:
    v = valores.dropna()
    v = v[v > 0].sort_values(ascending=False)
    total = float(total if total is not None else v.sum())
    if total <= 0 or len(v) < 2:
        return []
    agrupados = len(v) > maximo
    if agrupados:
        v = pd.concat([v.head(maximo - 1), pd.Series({"Otros": float(v.iloc[maximo - 1:].sum())})])
    filas = []
    for i, (nombre, x) in enumerate(v.items()):
        resto = agrupados and i == len(v) - 1
        cambio = var.get(nombre) if var is not None and not resto and nombre != "Otros" else None
        nombre = traducir("Otros") if resto else nombre
        filas.append(
            {
                "nombre": str(nombre),
                "part": float(x) / total,
                "part_txt": porcentaje(float(x) / total * 100, 0),
                "var": pct(cambio, True) if cambio is not None and pd.notna(cambio) else "",
                "tono": tono(cambio),
            }
        )
    return filas


def concentracion(valores: pd.Series) -> Optional[dict]:
    """La curva de `graficos_svg.pareto`: qué parte del total hace cada parte de los participantes."""
    v = valores.dropna()
    v = v[v > 0].sort_values(ascending=False)
    n = len(v)
    if n < 5:
        return None
    acum = v.cumsum() / float(v.sum())
    puntos = [(0.0, 0.0)] + [((i + 1) / n, float(acum.iloc[i])) for i in range(n)]
    k = max(1, round(n * 0.2))
    parte = float(acum.iloc[k - 1])
    n80 = int((acum < 0.8).sum()) + 1
    return {"puntos": puntos, "parte": parte, "n": n, "top_n": k, "n80": n80, "lider": str(v.index[0]),
            "lider_parte": float(v.iloc[0] / v.sum())}


def dimension_principal(df: pd.DataFrame, schema: dict, metrica=None, maximo: int = 60) -> Optional[str]:
    """La dimensión por la que se lee el archivo: la de arriba de su agrupación (core/grupos)."""
    try:
        from .grupos import cadenas
        c = cadenas(df, schema, metrica, max_cadenas=1)
        if c and df[c[0]["niveles"][0]].nunique() <= maximo:
            return c[0]["niveles"][0]
    except Exception:
        pass
    for col in list(schema.get("categorical", [])) + list(schema.get("geography", [])):
        if col in df.columns and 2 <= df[col].nunique(dropna=True) <= maximo:
            return col
    return None


def dimension_entidad(df: pd.DataFrame, schema: dict, excluir=()) -> Optional[str]:
    """La columna con más participantes (clientes, puntos, asesores): la de la concentración."""
    # Primero las de nombre (Cliente, Asesor); un código (Cod Asesor) solo si no hay nombre.
    from .brechas import _con_nombre
    from .encabezados import AMBIGUOS_INGLES
    from .semantic_engine import normalize_text

    sin_papel = {c["column"] for c in schema.get("semantic", {}).get("columns", [])
                 if c["semantic_type"] == "unknown" and normalize_text(c["column"]) in AMBIGUOS_INGLES}
    excluir = set(excluir) | sin_papel
    for grupo in (list(schema.get("categorical", [])), list(schema.get("ids", []))):
        candidatas = [c for c in grupo if c in df.columns and c not in excluir and df[c].nunique(dropna=True) >= 8]
        for candidata in sorted(candidatas, key=lambda c: df[c].nunique(), reverse=True):
            nombre = _con_nombre(df, candidata)
            if nombre not in excluir:
                return nombre
    return None
