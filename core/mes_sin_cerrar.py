"""El último mes de un archivo mensual, ¿ya cerró o es una proyección?

Un archivo con una fila por mes fecha cada mes el día 1, así que por la fecha no se sabe si el último
está completo. Pasó con un histórico real: sus once meses de 2026 traían cantidades enteras y diciembre,
410,95. Era una proyección; la app la sumó como un cierre y sus cifras no cuadraban con las del informe
que sí la dejaba aparte.

- `detectar` solo mira archivos MENSUALES (con datos diarios ya manda `como_vamos.corte`) y pide la señal
  clara: una cifra que en todos los meses anteriores es entera y en el último trae decimales.
- `revisar` la busca una vez por hoja y deja el mes por fuera en `item["depuracion"]["mes"]`: la misma
  decisión reversible de «✂️ Qué usar del archivo», que se aplica en un solo lugar (core/depurar.aplicar).
- Una proyección en números enteros no se puede adivinar: la persona la marca en esa misma vista.
- El mes que queda fuera viaja en `schema["mes_fuera"]` con sus cifras, para que el panel y cada informe
  lo digan (`nota`) y digan hasta dónde suman (`que_incluye`).

Sin Streamlit.
"""
from __future__ import annotations

from typing import Optional

import pandas as pd

from .idioma import mes_y_anio, t

MESES_ANTES = 3          # meses enteros que hacen falta para que un decimal llame la atención
MESES_ANTES_UNA = 6      # con una sola fila por mes, más historia
DECIMAL = 1e-4


def meses_del_archivo(df: pd.DataFrame, schema: dict) -> Optional[pd.Series]:
    """El mes de cada fila si el archivo es mensual (cada mes con una sola fecha); si no, None."""
    from .explorador import columna_fecha
    fecha = columna_fecha(df, schema or {}) if df is not None and len(df) else None
    if not fecha or fecha not in df.columns:
        return None
    f = pd.to_datetime(df[fecha], errors="coerce")
    meses = f.dt.to_period("M")
    dias = f.dt.normalize().groupby(meses).nunique()
    if len(dias) < 2 or dias.max() > 1:
        return None
    # Un corte que llega con el día («18 nov») ya lo trata `como_vamos.corte` como mes a medias.
    ultimo = f.max()
    return meses if ultimo.day in (1, ultimo.days_in_month) else None


def _cifras(df: pd.DataFrame, schema: dict) -> list:
    """Las cifras que miden un resultado: ni la meta ni un porcentaje."""
    from .performance import columna_meta
    from .universal_analysis import semantic_map
    tipos = semantic_map(schema)
    metricas = [m for m in schema.get("metrics", []) if m in df.columns]
    metas = {columna_meta(df, schema, m) for m in metricas}
    cifras = [m for m in metricas if m not in metas and tipos.get(m) != "percentage" and "%" not in str(m)]
    primera = schema.get("metrica_preferida") or schema.get("metrica_sugerida")
    return sorted(cifras, key=lambda m: m != primera)


def detectar(df: pd.DataFrame, schema: dict) -> Optional[dict]:
    """{"mes": "2026-12", "metrica", "con_decimales", "valores"} si el último mes parece una proyección."""
    meses = meses_del_archivo(df, schema)
    if meses is None:
        return None
    ultimo = meses.max()
    for m in _cifras(df, schema):
        v = pd.to_numeric(df[m], errors="coerce").astype("float64")
        hay = v.notna() & meses.notna()
        decimal = (v - v.round()).abs() > DECIMAL
        antes, ahora = hay & (meses < ultimo), hay & (meses == ultimo)
        n = int(ahora.sum())
        if not n or decimal[antes].any():
            continue
        con = int(decimal[ahora].sum())
        if con * 2 >= n and meses[antes].nunique() >= (MESES_ANTES if con > 1 else MESES_ANTES_UNA):
            return {"mes": str(ultimo), "metrica": m, "con_decimales": con, "valores": n}
    return None


def revisar(libro: Optional[dict]) -> None:
    """Busca la señal una sola vez en cada hoja; donde aparece, el mes queda por fuera (se puede deshacer)."""
    for item in ((libro or {}).get("sheets") or {}).values():
        if not isinstance(item, dict) or item.get("mes_revisado") or not isinstance(item.get("processed"), pd.DataFrame):
            continue
        item["mes_revisado"] = True
        try:
            señal = detectar(item["processed"], (item.get("profile") or {}).get("schema") or {})
        except Exception:
            señal = None          # el aviso es una ayuda: nunca impide abrir un archivo
        if señal:
            item["mes_detectado"] = señal
            item["depuracion"] = {"columnas": [], "filas": [], **(item.get("depuracion") or {}), "mes": señal["mes"]}


def contar(item: dict, si: bool) -> None:
    """La decisión de la persona sobre el último mes: contarlo como cerrado o dejarlo por fuera."""
    dep = {"columnas": [], "filas": [], **(item.get("depuracion") or {})}
    dep.pop("mes", None)
    if not si:
        meses = meses_del_archivo(item["processed"], item["profile"]["schema"])
        if meses is not None:
            dep["mes"] = str(meses.max())
    item["depuracion"] = dep


def sacar(df: pd.DataFrame, schema: dict, mes: Optional[str]) -> tuple[pd.DataFrame, dict]:
    """(df, schema) sin ese mes; lo que traía queda contado en `schema["mes_fuera"]`."""
    meses = meses_del_archivo(df, schema) if mes else None
    if meses is None:
        return df, schema
    fuera = (meses == pd.Period(mes, "M")).fillna(False).astype(bool)
    if not fuera.any() or fuera.all():
        return df, schema
    from .contexto import metas_de
    señal = detectar(df, schema) or {}
    cifras = _cifras(df, schema)
    metrica = señal.get("metrica") or (cifras[0] if cifras else None)
    del_mes = df[fuera]
    metas = {}
    for m in cifras:
        tabla, _ = metas_de(del_mes, schema, m)
        if tabla is not None and len(tabla):
            metas[m] = tabla[tabla["_mes"] == pd.Period(mes, "M")]
    info = {"mes": mes, "hasta": str(meses[~fuera].max()), "metrica": metrica, "detectado": señal.get("mes") == mes,
            "registros": int(fuera.sum()), "metas": metas,
            "real": float(pd.to_numeric(del_mes[metrica], errors="coerce").sum()) if metrica else None,
            "meta": float(metas[metrica]["Meta"].sum()) if metrica in metas else None}
    return df[~fuera], {**schema, "mes_fuera": info}


def con_meta_del_mes(tabla: Optional[pd.DataFrame], schema: dict, metrica) -> Optional[pd.DataFrame]:
    """Las metas del año con la del mes que quedó fuera: su venta es una proyección, pero su meta es de verdad
    y sin ella no se puede medir cómo cerraría el año."""
    extra = (((schema or {}).get("mes_fuera") or {}).get("metas") or {}).get(metrica)
    if tabla is None or extra is None or extra.empty or (tabla["_mes"] == extra["_mes"].iloc[0]).any():
        return tabla
    return pd.concat([tabla, extra], ignore_index=True)


def nombre_mes(mes: str) -> str:
    return mes_y_anio(pd.Period(mes, "M"), largo=True)


def cifras_del_mes(schema: Optional[dict]) -> str:
    """Lo que traía el mes que no se sumó: «Trae 4.4K de una meta de 4.4K (100,2 %)»."""
    from .diagnostics import _fmt, miles
    from .idioma import pct

    def cifra(v):
        # Completa mientras se lea bien: «4.4K de una meta de 4.4K» no deja comparar con otro informe.
        return miles(round(v)) if abs(v) < 1_000_000 else _fmt(v)

    x = (schema or {}).get("mes_fuera") or {}
    if x.get("real") is None:
        return ""
    if x.get("meta"):
        return t("Trae {real} de una meta de {meta} ({parte}).", real=cifra(x["real"]), meta=cifra(x["meta"]),
                 parte=pct(x["real"] / x["meta"] * 100, 1))
    return t("Trae {real} de {metrica}.", real=cifra(x["real"]), metrica=x["metrica"])


def nota(schema: Optional[dict]) -> str:
    """Por qué un mes no está sumado y qué decía. "" si no falta ninguno."""
    x = (schema or {}).get("mes_fuera")
    if not x:
        return ""
    mes = nombre_mes(x["mes"])
    frase = (t("{mes} no está sumado: parece una proyección y no un cierre.", mes=mes.capitalize()) if x["detectado"]
             else t("{mes} no está sumado: se marcó como un mes sin cerrar.", mes=mes.capitalize()))
    return f"{frase} {cifras_del_mes(schema)}".strip()


def que_incluye(df: pd.DataFrame, schema: dict) -> str:
    """Hasta dónde suma el informe: lo primero que hay que mirar cuando dos informes no cuadran."""
    from .diagnostics import miles
    from .explorador import columna_fecha
    registros = t("{n} registros", n=miles(len(df)))
    fecha = columna_fecha(df, schema or {})
    f = pd.to_datetime(df[fecha], errors="coerce").dropna() if fecha in df.columns else pd.Series(dtype="datetime64[ns]")
    if f.empty:
        return registros
    desde, hasta = mes_y_anio(f.min(), largo=True), mes_y_anio(f.max(), largo=True)
    periodo = (t("Suma {desde}", desde=desde) if desde == hasta
               else t("Suma de {desde} a {hasta}", desde=desde, hasta=hasta))
    return f"{periodo} · {registros}"


def aviso(item: dict) -> Optional[dict]:
    """Lo que la pantalla le dice a la persona sobre el último mes. None si no hay nada que decir."""
    señal, dep = item.get("mes_detectado"), item.get("depuracion") or {}
    mes = dep.get("mes") or (señal or {}).get("mes")
    if not mes:
        return None
    nombre = nombre_mes(mes)
    fuera = dep.get("mes") == mes
    if not fuera:
        return {"fuera": False, "mes": mes, "nombre": nombre,
                "titulo": t("Estás contando {mes}, que parece una proyección", mes=nombre),
                "texto": t("Sus cifras traen decimales y las de los demás meses son enteras. Si no ha cerrado, los "
                           "acumulados y el cumplimiento no van a cuadrar con un informe que llegue hasta el mes anterior.")}
    _, schema = sacar(item["processed"], item["profile"]["schema"], mes)
    x = schema.get("mes_fuera")
    if not x:
        return None
    motivo = (t("Sus cifras traen decimales y las de los demás meses son enteras.") + " " if x["detectado"] else "")
    return {"fuera": True, "mes": mes, "nombre": nombre,
            "titulo": (t("{mes} parece una proyección, no un cierre", mes=nombre.capitalize()) if x["detectado"]
                       else t("{mes} está marcado como un mes sin cerrar", mes=nombre.capitalize())),
            "texto": motivo + t("Por eso el panel y los informes suman hasta {hasta}.", hasta=nombre_mes(x["hasta"]))
            + " " + cifras_del_mes(schema)}


__all__ = ["detectar", "revisar", "contar", "sacar", "con_meta_del_mes", "cifras_del_mes", "nota", "que_incluye", "aviso",
           "meses_del_archivo", "nombre_mes"]
