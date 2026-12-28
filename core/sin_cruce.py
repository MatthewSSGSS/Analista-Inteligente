"""«(sin cruce)» no es un actor.

Al unir varios archivos (`core/consolidar.py`), las filas que no se pudieron cruzar con un maestro quedan con
`SIN_CRUCE` en las columnas que vienen de él (Región, Supervisor…). Son ventas que no se pueden atribuir a
nadie: siguen sumando en los totales, pero no son una región ni una persona. Las lecturas las leían como una
más («lo que más frena: (sin cruce)», «los 5 peores de 10»).

- `sin_actor(df)`: copia para LEER donde la marca pasa a vacío; los `groupby` ya no la toman como grupo y las
  filas siguen sumando en los totales. Se aplica en `organizar.lectura_corregida` (lo heredan los motores que
  redactan) y a la entrada de los que no pasan por ella (como_vamos, resumen_dia, grupos, performance, agente).
- `nota(df_crudo, …)`: la frase que lo dice UNA vez cuando pesa (≥ 2 % de la cifra del periodo). Recibe la
  tabla tal cual (con la marca), no la de lectura.

Las vistas de datos crudos (Datos, Columnas, Calidad, filtros) no pasan por aquí."""
from __future__ import annotations

from .diagnostics import miles
from typing import Optional

import pandas as pd

UMBRAL_NOTA = 0.02


def es_sin_cruce(valor) -> bool:
    """La marca, sin depender de espacios ni mayúsculas."""
    # consolidar importa helpers del explorador, que a su vez usa sin_actor:
    # resolver la constante al llamar evita un ciclo de imports.
    from .consolidar import SIN_CRUCE
    return isinstance(valor, str) and valor.strip().casefold() == SIN_CRUCE.casefold()


def _es_texto(serie: pd.Series) -> bool:
    return (pd.api.types.is_object_dtype(serie.dtype) or pd.api.types.is_string_dtype(serie.dtype)
            or isinstance(serie.dtype, pd.CategoricalDtype))


def _mascara(serie: pd.Series) -> pd.Series:
    # La marca suele repetirse en cientos de miles de filas. Revisar etiquetas
    # únicas mantiene el mismo criterio sin ejecutar Python una vez por fila.
    valores = serie.cat.categories if isinstance(serie.dtype, pd.CategoricalDtype) else serie.unique()
    marcas = [valor for valor in valores if es_sin_cruce(valor)]
    return serie.isin(marcas) if marcas else pd.Series(False, index=serie.index)


def mascaras(df: Optional[pd.DataFrame]) -> dict:
    """{columna: filas con la marca} de las columnas de texto que la tienen."""
    if df is None or df.empty:
        return {}
    salida = {}
    for columna in df.columns:
        serie = df[columna]
        if _es_texto(serie):
            m = _mascara(serie)
            if m.any():
                salida[columna] = m
    return salida


def sin_actor(df: Optional[pd.DataFrame]) -> Optional[pd.DataFrame]:
    """Copia de lectura donde «(sin cruce)» queda vacío. Mismas filas, misma suma."""
    if df is None:
        return df
    marcas = mascaras(df)
    if not marcas:
        return df
    salida = df.copy()
    for columna, m in marcas.items():
        salida[columna] = salida[columna].astype(object).mask(m, pd.NA)
    return salida


def nota(df: Optional[pd.DataFrame], metrica, columnas=None, desde=None, hasta=None,
         fecha: Optional[str] = None) -> Optional[str]:
    """«N registros (X) no cruzaron con el maestro de {columna}: …» si pesan ≥ 2 % de la cifra del periodo.

    `df` es la tabla TAL CUAL (con la marca). `columnas` limita dónde mirar; `desde`/`hasta` el periodo."""
    marcas = mascaras(df)
    if columnas is not None:
        marcas = {c: m for c, m in marcas.items() if c in set(columnas)}
    if not marcas:
        return None
    periodo = pd.Series(True, index=df.index)
    fecha = fecha if fecha in df.columns else next(
        (c for c in df.columns if pd.api.types.is_datetime64_any_dtype(df[c])), None)
    if fecha and (desde is not None or hasta is not None):
        fechas = pd.to_datetime(df[fecha], errors="coerce")
        if desde is not None:
            periodo &= fechas >= pd.Timestamp(desde).normalize()
        if hasta is not None:
            periodo &= fechas < pd.Timestamp(hasta).normalize() + pd.Timedelta(days=1)
    seleccion = pd.Series(False, index=df.index)
    columna_nota = None
    for columna, m in marcas.items():
        en_periodo = m & periodo
        if en_periodo.any():
            seleccion |= en_periodo
            columna_nota = columna_nota or columna
    if not seleccion.any():
        return None
    if metrica in df.columns:
        valores = pd.to_numeric(df[metrica], errors="coerce").fillna(0.0)
        total, monto = float(valores[periodo].sum()), float(valores[seleccion].sum())
    else:
        total, monto = float(periodo.sum()), float(seleccion.sum())
    if abs(total) < 1e-12 or abs(monto) / abs(total) < UMBRAL_NOTA:
        return None
    from .diagnostics import _fmt
    from .idioma import t

    return t(
        "{registros} registros ({monto}) no cruzaron con el maestro de {columna}: "
        "no se atribuyen a nadie. Revísalo en «🧩 Archivos unidos».",
        registros=miles(int(seleccion.sum())), monto=_fmt(monto), columna=columna_nota,
    )
