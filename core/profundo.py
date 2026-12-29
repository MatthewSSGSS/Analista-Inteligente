"""Análisis a fondo: lo que no se le debe escapar a un analista.

El diagnóstico de siempre (core/diagnostics.py) mira UNA dimensión —la que
mejor nombra al responsable— y compara el último mes con el anterior. Con un
archivo comercial real eso deja cosas importantes fuera: en una base por
región › jefe › supervisor › asesor › punto, si la dimensión elegida es el
municipio, nadie ve que un supervisor entero va bajo la meta, que un asesor
dejó de registrar hace dos meses (el detector viejo exige que el mes anterior
tuviera ventas), que un canal crece por encima del resto o que otro vende más
unidades pero más baratas. Y sin compararse contra el mismo mes del año
pasado, una caída de temporada se confunde con un problema.

Este módulo recorre TODAS las dimensiones útiles y TODAS las métricas, y
compara cada cifra en cuatro cortes: contra el mes anterior, contra el mismo
mes del año pasado, el acumulado del año contra el del año pasado y los
últimos tres meses. Encuentra:

- quién dejó de registrar (aunque lleve varios meses sin hacerlo),
- quién cae o sube de forma sostenida MÁS que el grupo (no la temporada),
- quién está bajo la meta de forma sostenida,
- dónde empeora una métrica donde subir es malo (quejas, devoluciones…),
- cuánto del cambio fue volumen, precio o mezcla, por segmento,
- puntos nuevos, perdidos y recuperados; concentración del negocio,
- y, ANTES de todo eso, si el archivo trae errores que alteran el ranking.

Para no llenar la pantalla de ruido:
- un segmento tiene que pesar algo para generar una alerta;
- lo sostenido se mide CONTRA EL GRUPO: si todo sube en diciembre, nadie sube;
- jerarquía: si un supervisor está bajo la meta, sus asesores no se repiten
  uno por uno; si un asesor dejó de registrar, sus puntos tampoco.

Nada aquí depende de Streamlit: la vista es ui/a_fondo.py.
"""
from __future__ import annotations

from .gramatica import cantidad_de as _plural, etiqueta_columna, plural, singular

import re
from typing import Optional

import numpy as np
import pandas as pd

from .etiquetas import recortar

from .diagnostics import (METRICA_CONTEO, PEOR_SI_SUBE, _etiqueta, _fmt, _lista, _mes, _periodo_parcial,
                          _semantica, dimensiones_candidatas)
from .explorador import calculo_automatico, columna_fecha
from .performance import columna_meta
from .encabezados import RE_CLIENTE_INGLES
from .idioma import idioma, pct, t, tn, unir_lista

MAX_DIMENSIONES = 10
MAX_METRICAS = 8
_NO_ES_METRICA = re.compile(r"\blat\b|latitud|\blon\b|\blng\b|longitud|coord", re.I)
_UNIDAD_PUNTO = re.compile(r"punto|pdv|tienda|local|cliente|establec|comercio|sucursal|sede"
    + "|" + RE_CLIENTE_INGLES, re.I)


# ── Utilidades ────────────────────────────────────────────────────────────
def _txt_mes(p) -> str:
    return _mes(p.to_timestamp()) if isinstance(p, pd.Period) else _mes(p)


def _pct(a: float, b: float) -> Optional[float]:
    """Variación de b frente a a, en proporción (0.12 = +12 %). None si no hay base."""
    if a is None or b is None or not np.isfinite(a) or not np.isfinite(b) or abs(a) < 1e-12:
        return None
    return (b - a) / abs(a)


def _txt_pct(p: Optional[float]) -> str:
    if p is None:
        return "—"
    v = p * 100
    return f"{v:+.1f}%" if abs(v) < 10 else f"{v:+.0f}%"


def _limpio(serie: pd.Series) -> pd.Series:
    return recortar(serie, ("", "nan", "<na>"))


def _es_suma(df, schema, metrica) -> bool:
    return metrica == METRICA_CONTEO or calculo_automatico(df, schema, metrica) in {"Suma", "Conteo"}


def _metricas(df: pd.DataFrame, schema: dict, principal) -> list:
    """Las métricas del archivo que vale la pena seguir: sin metas (se usan para
    el cumplimiento), sin coordenadas y con la principal de primera."""
    todas = [c for c in (schema.get("semantic", {}).get("metrics") or schema.get("metrics", [])) if c in df.columns]
    metas = {columna_meta(df, schema, m) for m in todas} - {None}
    salida = [principal] if principal in todas else []
    for m in todas:
        if m in salida or m in metas or _NO_ES_METRICA.search(str(m)) or str(m).startswith("_"):
            continue
        if pd.to_numeric(df[m], errors="coerce").notna().sum() < 3:
            continue
        salida.append(m)
    return salida[:MAX_METRICAS]


def _metrica_principal(df, schema, metrica, dashboard) -> Optional[str]:
    """La misma métrica que el resto del panel; nunca una coordenada (en un directorio la
    «métrica» sería la latitud): ahí se cuentan registros."""
    from .gerencia import _metrica
    elegida = _metrica(df, schema, dashboard, metrica)
    if elegida is not None and _NO_ES_METRICA.search(str(elegida)):
        otras = [m for m in (schema.get("semantic", {}).get("metrics") or schema.get("metrics", []))
                 if m in df.columns and not _NO_ES_METRICA.search(str(m)) and not PEOR_SI_SUBE.search(str(m))]
        return otras[0] if otras else None
    return elegida


def _unidades(df, schema, metrica) -> Optional[str]:
    from .gerencia import _columna_unidades
    return _columna_unidades(df, schema, metrica)


# ── Contexto temporal ─────────────────────────────────────────────────────
def _contexto(df: pd.DataFrame, schema: dict, metrica) -> Optional[dict]:
    """Qué meses se comparan. Mismo criterio que el análisis gerencial: los dos
    últimos con dato, o los dos anteriores si el último está a medias."""
    col = columna_fecha(df, schema)
    if col is None:
        return None
    meses = pd.to_datetime(df[col], errors="coerce").dt.to_period("M")
    valores = pd.to_numeric(df[metrica], errors="coerce") if metrica != METRICA_CONTEO else pd.Series(1, index=df.index)
    disponibles = sorted(meses[valores.notna()].dropna().unique())
    if len(disponibles) < 2:
        return None
    parcial = _periodo_parcial(df, col)
    if parcial and len(disponibles) >= 3:
        mes_a, mes_b = disponibles[-3], disponibles[-2]
    else:
        mes_a, mes_b, parcial = disponibles[-2], disponibles[-1], False
    conjunto = set(disponibles)
    hace_un_anio = mes_b - 12
    anual = hace_un_anio in conjunto
    meses_anio = [pd.Period(year=mes_b.year, month=m, freq="M") for m in range(1, mes_b.month + 1)]
    meses_anio_ant = [p - 12 for p in meses_anio]
    acumulado = len(meses_anio) >= 1 and all(p in conjunto for p in meses_anio_ant) and \
        all(p in conjunto for p in meses_anio)
    return {
        "columna": col, "meses": meses, "mes_a": mes_a, "mes_b": mes_b, "parcial": bool(parcial),
        "mes_ly": hace_un_anio if anual else None, "anual": anual,
        "meses_anio": meses_anio, "meses_anio_ant": meses_anio_ant, "acumulado": acumulado,
        "ultimos3": [mes_b - 2, mes_b - 1, mes_b], "historia": len(disponibles),
        "disponibles": disponibles,
    }


def _por_mes(df: pd.DataFrame, ctx: dict, valores: pd.Series, suma: bool, grupo: Optional[pd.Series] = None):
    """Serie (o tabla mes × segmento) de una métrica, hasta el mes que se analiza."""
    x = pd.DataFrame({"_m": ctx["meses"], "_v": pd.to_numeric(valores, errors="coerce")})
    if grupo is not None:
        x["_g"] = grupo
        x = x.dropna(subset=["_g"])
    x = x.dropna(subset=["_m", "_v"])
    x = x[x["_m"] <= ctx["mes_b"]]
    if x.empty:
        return None
    if grupo is None:
        g = x.groupby("_m")["_v"]
        return g.sum() if suma else g.mean()
    g = x.groupby(["_m", "_g"])["_v"]
    tabla = (g.sum() if suma else g.mean()).unstack("_g").sort_index()
    todos = pd.period_range(tabla.index.min(), ctx["mes_b"], freq="M")
    tabla = tabla.reindex(todos)
    return tabla.fillna(0.0) if suma else tabla


def _meta_por_mes(df: pd.DataFrame, schema: dict, ctx: dict, metrica, dim=None, fuente=None):
    """La meta por mes (o tabla mes × segmento) de core/contexto: el archivo de metas aparte o la
    columna tomada una vez por elemento y mes. Sumar la columna fila a fila multiplicaba la meta
    de quien tiene más filas. None si no hay meta, o si no está fijada a ese nivel (`dim`): no se
    inventa un reparto."""
    from .contexto import metas_de
    metas, _origen = fuente if fuente is not None else metas_de(df, schema, metrica)
    if metas is None or "_mes" not in metas.columns:
        return None
    m = metas[metas["_mes"].notna()]
    m = m[m["_mes"] <= ctx["mes_b"]]
    if m.empty:
        return None
    valor = pd.to_numeric(m["Meta"], errors="coerce").astype(float)
    if dim is None:
        return valor.groupby(m["_mes"]).sum()
    if dim not in m.columns:
        return None
    x = pd.DataFrame({"_m": m["_mes"], "_g": _limpio(m[dim]), "_v": valor}).dropna(subset=["_g"])
    if x.empty:
        return None
    tabla = x.groupby(["_m", "_g"])["_v"].sum().unstack("_g").sort_index()
    return tabla.reindex(pd.period_range(tabla.index.min(), ctx["mes_b"], freq="M")).fillna(0.0)


def _corte(serie, periodos, suma: bool) -> Optional[float]:
    """Valor de una serie mensual en un conjunto de meses (suma o promedio)."""
    if serie is None:
        return None
    v = serie.reindex(periodos)
    if v.isna().all():
        return None
    return float(v.sum()) if suma else float(v.mean())


# ── 1. Tablero de métricas ────────────────────────────────────────────────
def _ultimos_meses(serie, ctx, n: int = 13) -> dict:
    """{mes: valor} de los últimos `n` meses hasta el analizado (el mes sin dato queda en None)."""
    if serie is None:
        return {}
    meses = pd.period_range(ctx["mes_b"] - (n - 1), ctx["mes_b"], freq="M")
    v = serie.reindex(meses)
    return {p: (float(x) if pd.notna(x) and np.isfinite(x) else None) for p, x in v.items()}


def _fila_metrica(df, schema, ctx, nombre, serie, suma, peor, meta_serie=None) -> dict:
    b = _corte(serie, [ctx["mes_b"]], suma)
    a = _corte(serie, [ctx["mes_a"]], suma)
    fila = {"metrica": nombre, "mes": b, "vs_mes_anterior": _pct(a, b), "peor_si_sube": peor,
            "vs_anio_pasado": None, "acumulado": None, "acumulado_vs": None,
            "ultimos3_vs": _pct(_corte(serie, [p - 3 for p in ctx["ultimos3"]], suma),
                                _corte(serie, ctx["ultimos3"], suma)),
            "cumplimiento_mes": None, "cumplimiento_acumulado": None,
            "serie": _ultimos_meses(serie, ctx), "suma": bool(suma)}
    if ctx["anual"]:
        fila["vs_anio_pasado"] = _pct(_corte(serie, [ctx["mes_ly"]], suma), b)
    if ctx["acumulado"]:
        acum = _corte(serie, ctx["meses_anio"], suma)
        fila["acumulado"] = acum
        fila["acumulado_vs"] = _pct(_corte(serie, ctx["meses_anio_ant"], suma), acum)
    if meta_serie is not None:
        mb = _corte(meta_serie, [ctx["mes_b"]], True)
        if mb:
            fila["cumplimiento_mes"] = b / mb if b is not None else None
        ma = _corte(meta_serie, ctx["meses_anio"], True)
        if ma:
            fila["cumplimiento_acumulado"] = _corte(serie, ctx["meses_anio"], suma) / ma
    return fila


def _tablero(df, schema, ctx, metricas, principal, unidades) -> list[dict]:
    filas = []
    for m in metricas:
        suma = _es_suma(df, schema, m)
        serie = _por_mes(df, ctx, df[m], suma)
        meta_serie = _meta_por_mes(df, schema, ctx, m)
        filas.append(_fila_metrica(df, schema, ctx, _etiqueta(schema, m), serie, suma,
                                   bool(PEOR_SI_SUBE.search(str(m))), meta_serie) | {"columna": m})
    # Indicadores derivados: valor por unidad y lo malo por cada 100 unidades.
    if unidades and principal in df.columns and _es_suma(df, schema, principal):
        num = _por_mes(df, ctx, df[principal], True)
        den = _por_mes(df, ctx, df[unidades], True)
        if num is not None and den is not None:
            filas.append(_fila_ratio(ctx, t(
                "{metrica} por {unidad}",
                metrica=_etiqueta(schema, principal),
                unidad=singular(_etiqueta(schema, unidades)),
            ),
                                     num, den, 1.0, False))
    base = unidades or next((m for m in metricas if _semantica(schema).get(m) == "quantity"
                             and not PEOR_SI_SUBE.search(str(m))), None)
    if base:
        den = _por_mes(df, ctx, df[base], True)
        for m in metricas:
            if m != base and PEOR_SI_SUBE.search(str(m)) and _es_suma(df, schema, m):
                num = _por_mes(df, ctx, df[m], True)
                if num is not None and den is not None:
                    filas.append(_fila_ratio(ctx, t(
                        "{metrica} por cada 100 {grupo}",
                        metrica=_etiqueta(schema, m),
                        grupo=plural(_etiqueta(schema, base)),
                    ),
                                             num, den, 100.0, True))
    return filas


def _fila_ratio(ctx, nombre, num, den, escala, peor) -> dict:
    def r(periodos):
        n, d = _corte(num, periodos, True), _corte(den, periodos, True)
        return n / d * escala if n is not None and d else None
    b, a = r([ctx["mes_b"]]), r([ctx["mes_a"]])
    fila = {"metrica": nombre, "mes": b, "vs_mes_anterior": _pct(a, b), "peor_si_sube": peor, "derivada": True,
            "vs_anio_pasado": _pct(r([ctx["mes_ly"]]), b) if ctx["anual"] else None,
            "acumulado": r(ctx["meses_anio"]) if ctx["acumulado"] else None,
            "acumulado_vs": _pct(r(ctx["meses_anio_ant"]), r(ctx["meses_anio"])) if ctx["acumulado"] else None,
            "ultimos3_vs": _pct(r([p - 3 for p in ctx["ultimos3"]]), r(ctx["ultimos3"])),
            "cumplimiento_mes": None, "cumplimiento_acumulado": None, "suma": False,
            "serie": _ultimos_meses(num / den.replace(0, np.nan) * escala, ctx)}
    return fila


# ── 2. Cada dimensión, segmento por segmento ──────────────────────────────
def _dimensiones(df, schema, metrica) -> list:
    dims = dimensiones_candidatas(df, schema, metrica)
    return dims[:MAX_DIMENSIONES]


def _tabla_dimension(df, schema, ctx, dim, metrica, suma, meta, fuente_meta=None) -> Optional[dict]:
    grupo = _limpio(df[dim])
    tabla = _por_mes(df, ctx, df[metrica], suma, grupo)
    if tabla is None or tabla.shape[1] < 2:
        return None
    meta_tabla = _meta_por_mes(df, schema, ctx, metrica, dim, fuente_meta) if meta else None

    def corte(t, periodos):
        if t is None:
            return None
        sub = t.reindex(periodos)
        return sub.sum(min_count=1) if suma or t is meta_tabla else sub.mean()

    b, a = corte(tabla, [ctx["mes_b"]]), corte(tabla, [ctx["mes_a"]])
    filas = pd.DataFrame({"segmento": tabla.columns.astype(str), "mes": b.values, "mes_anterior": a.values})
    filas["vs_mes_anterior"] = [(_pct(x, y)) for x, y in zip(filas["mes_anterior"], filas["mes"])]
    if ctx["anual"]:
        ly = corte(tabla, [ctx["mes_ly"]])
        filas["mes_anio_pasado"] = ly.values
        filas["vs_anio_pasado"] = [(_pct(x, y)) for x, y in zip(ly.values, b.values)]
    if ctx["acumulado"]:
        acum, acum_ly = corte(tabla, ctx["meses_anio"]), corte(tabla, ctx["meses_anio_ant"])
        filas["acumulado"] = acum.values
        filas["acumulado_vs"] = [(_pct(x, y)) for x, y in zip(acum_ly.values, acum.values)]
    if meta_tabla is not None:
        mb = corte(meta_tabla, [ctx["mes_b"]]).reindex(tabla.columns)
        filas["meta_mes"] = mb.values
        filas["cumplimiento_mes"] = [y / m if m and np.isfinite(m) and y is not None and np.isfinite(y) else None
                                     for y, m in zip(filas["mes"], mb.values)]
        if ctx["acumulado"]:
            ma = corte(meta_tabla, ctx["meses_anio"]).reindex(tabla.columns)
            filas["cumplimiento_acumulado"] = [y / m if m and np.isfinite(m) else None
                                               for y, m in zip(filas["acumulado"], ma.values)]
    total_mes = float(np.nansum(filas["mes"])) if suma else None
    if suma and total_mes:
        filas["participacion"] = filas["mes"] / total_mes
    # El puesto se mide contra el contexto: con meta, por cumplimiento (vender más con una meta
    # mucho más alta no es ir mejor); sin meta, por el resultado del mes.
    por_meta = "cumplimiento_mes" in filas.columns and pd.to_numeric(filas["cumplimiento_mes"],
                                                                      errors="coerce").notna().sum() >= 2
    clave = "cumplimiento_mes" if por_meta else "mes"  # idioma: no
    filas = filas.assign(_orden=pd.to_numeric(filas[clave], errors="coerce")) \
        .sort_values(["_orden", "mes"], ascending=False, na_position="last").drop(columns="_orden").reset_index(drop=True)  # idioma: no
    filas["posicion"] = range(1, len(filas) + 1)
    conteo = _por_mes(df, ctx, pd.to_numeric(df[metrica], errors="coerce").notna().astype(float), True, grupo)
    return {"dimension": dim, "etiqueta": _etiqueta(schema, dim), "n": int(len(filas)), "suma": suma,
            "tabla": filas, "mensual": tabla, "meta_mensual": meta_tabla, "conteo": conteo,
            "posicion_por": "cumplimiento" if por_meta else "resultado"}


# ── 3. Detectores (sobre cada dimensión) ──────────────────────────────────
def _peso_minimo(serie_ref: pd.Series) -> float:
    """Un segmento tiene que pesar al menos un 25 % del segmento típico."""
    v = serie_ref[serie_ref > 0]
    return float(v.median()) * 0.25 if len(v) else 0.0


def _dejaron_de_registrar(info, ctx) -> list[dict]:
    """Quien registraba con regularidad y ya no registra, aunque sean varios meses."""
    if not info["suma"]:
        return []
    t = info["mensual"]
    if len(t) < 4:
        return []
    salida = []
    for seg in t.columns:
        col = t[seg]
        meses_activos = col.index[col > 0]
        if not len(meses_activos):
            continue
        ultimo = meses_activos.max()
        sin = (ctx["mes_b"] - ultimo).n
        if sin < 1:
            continue
        ventana = col.loc[ultimo - 5: ultimo]
        if int((ventana > 0).sum()) < 3:
            continue   # no registraba con regularidad: no hay costumbre que se haya cortado
        # ¿Puede ese silencio ser azar? Dos maneras de estar seguros:
        # - quien reporta con regularidad (registros todos los últimos 12 meses y casi el mismo
        #   número cada mes, como una fila por persona y mes) y lleva 2+ meses sin hacerlo;
        # - o, con λ registros al mes, que la probabilidad de no tener ninguno en `sin` meses
        #   (e^(−λ·sin)) sea menor al 1 % repartido entre todos los segmentos que se revisan:
        #   con 1.500 productos, algo que a uno le pasa 1 vez en 100 le pasa a 15 por azar.
        conteo = info.get("conteo")
        if conteo is not None and seg in conteo.columns:
            historia = conteo[seg].loc[ultimo - 11: ultimo]
            estable = (len(historia) >= 12 and bool((historia > 0).all())
                       and float(historia.std()) <= 0.15 * float(historia.mean()))
            # El ritmo se mide con TODOS los meses de la ventana, también los que tuvieron cero:
            # con solo los meses activos, quien vende 1 de cada 2 meses parecía vender todos.
            lam = float(conteo[seg].loc[ultimo - 5: ultimo].mean())
            seguro = np.isfinite(lam) and lam * sin >= np.log(100 * max(info["n"], 1))
            if not ((estable and sin >= 2) or seguro):
                continue
        aporte = float(col.loc[ultimo - 2: ultimo][col.loc[ultimo - 2: ultimo] > 0].mean())
        salida.append({"segmento": str(seg), "ultimo_mes": ultimo, "meses_sin": int(sin), "aporte_mes": aporte})
    if not salida:
        return []
    referencia = t.iloc[-6:].mean()
    piso = _peso_minimo(referencia)
    salida = [s for s in salida if s["aporte_mes"] >= piso]
    # Si a la mitad del grupo le pasa lo mismo, es el archivo (o el periodo), no las personas.
    if len(salida) > max(3, info["n"] * 0.4):
        return []
    return sorted(salida, key=lambda s: -s["aporte_mes"])


def _fuera_de_lo_normal(serie: pd.Series, total: pd.Series, meses: list, exceso_actual: float, anual: bool) -> bool:
    """¿El exceso de ahora se sale de lo que este segmento suele variar frente al grupo?

    Se calcula el mismo exceso en toda su historia anterior (contra el año pasado, o en bloques
    de 3 meses) y se exige que el actual esté al menos 2 desviaciones lejos de su promedio.
    Sin historia suficiente (menos de 6 comparaciones) no se afirma nada: con datos al azar,
    algún vendedor «sube» tres meses seguidos por pura suerte."""
    historia = []
    indices = list(serie.index)
    for m in indices:
        # Se deja un margen de 3 meses antes de la ventana: si la caída empezó ahí, esos meses
        # ya son parte de ella e inflarían lo que se considera «normal».
        if m >= meses[0] - 3:
            break
        if anual:
            if m - 12 not in serie.index:
                continue
            s, g = _pct(serie[m - 12], serie[m]), _pct(total[m - 12], total[m])
        else:
            bloque, previo = [m - 2, m - 1, m], [m - 5, m - 4, m - 3]
            if any(x not in serie.index for x in bloque + previo):
                continue
            s = _pct(float(serie.loc[previo].sum()), float(serie.loc[bloque].sum()))
            g = _pct(float(total.loc[previo].sum()), float(total.loc[bloque].sum()))
        if s is not None and g is not None:
            historia.append(s - g)
    if len(historia) < 6:
        return False
    media, desv = float(np.mean(historia)), float(np.std(historia, ddof=1))
    if desv <= 0 or not np.isfinite(desv):
        return abs(exceso_actual - media) > 0
    return abs(exceso_actual - media) >= 2 * desv


def _sostenidos(info, ctx, umbral: float) -> tuple[list[dict], list[dict]]:
    """Quién cae y quién sube los últimos 3 meses MÁS que el grupo.

    Con año anterior se compara cada mes contra el mismo mes del año pasado
    (quita la temporada); sin él, los últimos 3 meses contra los 3 anteriores."""
    t = info["mensual"]
    if t is None or len(t) < 6:
        return [], []
    suma = info["suma"]
    total = t.sum(axis=1) if suma else t.mean(axis=1)
    caen, suben = [], []
    referencia = t.iloc[-12:].mean() if len(t) >= 12 else t.mean()
    piso = _peso_minimo(referencia)
    if ctx["anual"] and len(t) >= 15:
        meses = ctx["ultimos3"]
        if any(m - 12 not in t.index for m in meses):
            return [], []
        tot = [_pct(total[m - 12], total[m]) for m in meses]
        if any(x is None for x in tot):
            return [], []
        for seg in t.columns:
            if referencia[seg] < piso:
                continue
            seg_pct = [_pct(t.at[m - 12, seg], t.at[m, seg]) for m in meses]
            if any(x is None for x in seg_pct) or t.at[ctx["mes_b"], seg] <= 0:
                continue
            exceso = [s - g for s, g in zip(seg_pct, tot)]
            if not _fuera_de_lo_normal(t[seg], total, meses, float(np.mean(exceso)), anual=True):
                continue
            antes = float(t.loc[[m - 12 for m in meses], seg].sum())
            esperado = antes * (1 + float(np.mean(tot)))
            ahora = float(t.loc[meses, seg].sum())
            item = {"segmento": str(seg), "vs_anio_pasado": seg_pct[-1], "grupo_vs_anio_pasado": tot[-1],
                    "exceso": float(np.mean(exceso)), "brecha_3m": ahora - esperado, "base": "año pasado"}  # idioma: no
            if all(e <= -umbral for e in exceso) and seg_pct[-1] < 0:
                caen.append(item)
            elif all(e >= umbral for e in exceso) and seg_pct[-1] > 0:
                suben.append(item)
    else:
        ult, prev = ctx["ultimos3"], [m - 3 for m in ctx["ultimos3"]]
        if any(m not in t.index for m in ult + prev):
            return [], []
        tot = _pct(float(total.loc[prev].sum()), float(total.loc[ult].sum()))
        if tot is None:
            return [], []
        for seg in t.columns:
            if referencia[seg] < piso:
                continue
            a, b = float(t.loc[prev, seg].sum()), float(t.loc[ult, seg].sum())
            p = _pct(a, b)
            if p is None or b <= 0:
                continue
            if not _fuera_de_lo_normal(t[seg], total, ult, p - tot, anual=False):
                continue
            item = {"segmento": str(seg), "vs_anio_pasado": None, "ultimos3_vs": p, "grupo_ultimos3_vs": tot,
                    "exceso": p - tot, "brecha_3m": b - a * (1 + tot), "base": "3 meses anteriores"}
            if p - tot <= -umbral * 1.5 and p < 0:
                caen.append(item)
            elif p - tot >= umbral * 1.5 and p > 0:
                suben.append(item)
    # Si le pasa a la mitad, no es una señal sobre nadie en particular.
    if len(caen) > max(3, info["n"] * 0.4):
        caen = []
    if len(suben) > max(3, info["n"] * 0.4):
        suben = []
    return sorted(caen, key=lambda s: s["brecha_3m"]), sorted(suben, key=lambda s: -s["brecha_3m"])


def _bajo_meta(info, ctx) -> list[dict]:
    """Bajo la meta de forma sostenida (últimos 3 meses), y claramente por debajo del grupo."""
    t, mt = info["mensual"], info["meta_mensual"]
    if mt is None or not info["suma"]:
        return []
    meses = [m for m in ctx["ultimos3"] if m in t.index and m in mt.index]
    if len(meses) < 2:
        return []
    real, meta = t.loc[meses].sum(), mt.reindex(columns=t.columns).loc[meses].sum()
    con_meta = meta > 0
    if con_meta.sum() < 2:
        return []
    grupo = float(real[con_meta].sum()) / float(meta[con_meta].sum())
    piso_meta = float(meta[con_meta].sum()) * 0.01
    salida = []
    for seg in real.index[con_meta]:
        c = float(real[seg]) / float(meta[seg])
        if meta[seg] < piso_meta:
            continue
        if c < 0.95 and c < grupo - 0.08:
            salida.append({"segmento": str(seg), "cumplimiento_3m": c, "grupo_3m": grupo,
                           "faltante_3m": float(meta[seg] - real[seg])})
    if len(salida) > max(3, info["n"] * 0.5):
        salida = sorted(salida, key=lambda s: -s["faltante_3m"])[:max(3, int(info["n"] * 0.25))]
    return sorted(salida, key=lambda s: -s["faltante_3m"])


def _empeora_negativa(df, schema, ctx, dim, base_col, malas) -> list[dict]:
    """Dónde una métrica donde subir es malo está muy por encima del resto (por cada 100 de la base)."""
    salida = []
    grupo = _limpio(df[dim])
    en_ventana = ctx["meses"].isin(ctx["ultimos3"])
    if not en_ventana.any():
        return []
    base = pd.to_numeric(df[base_col], errors="coerce")[en_ventana].groupby(grupo[en_ventana]).sum()
    if base.sum() <= 0:
        return []
    for m in malas:
        valor = pd.to_numeric(df[m], errors="coerce")[en_ventana].groupby(grupo[en_ventana]).sum()
        tasa_grupo = float(valor.sum()) / float(base.sum())
        if tasa_grupo <= 0:
            continue
        for seg in base.index:
            observado = float(valor.get(seg, 0))
            if base[seg] < base.sum() * 0.01 or observado < 5:
                continue
            tasa = observado / float(base[seg])
            esperado = tasa_grupo * float(base[seg])
            # Con pocos casos, el doble puede ser azar: se exige que la diferencia sea clara
            # (Poisson: al menos 3 desviaciones por encima de lo esperado).
            z = (observado - esperado) / np.sqrt(max(esperado, 1e-9))
            if tasa >= tasa_grupo * 1.8 and z >= 3:
                salida.append({"segmento": str(seg), "metrica": m, "tasa": tasa * 100, "tasa_grupo": tasa_grupo * 100,
                               "veces": tasa / tasa_grupo, "exceso": observado - esperado})
    return sorted(salida, key=lambda s: -s["exceso"])


def _cumple_gracias_a_uno(df, schema, ctx, gruesa, fina, real_col, padres) -> list[dict]:
    """Grupos que cumplen la meta solo porque uno de sus miembros va muy por encima.

    El total del equipo se ve bien y nadie lo revisa, pero sin su mejor persona estaría
    claramente por debajo y la mayoría de sus miembros no llega. Es el riesgo que no se ve:
    si esa persona falla, se va o se enferma, el equipo entero cae."""
    en = ctx["meses"].isin(ctx["ultimos3"])
    if not en.any():
        return []
    metas = _meta_por_mes(df, schema, ctx, real_col, fina)
    if metas is None:
        return []
    f = _limpio(df[fina])
    x = pd.DataFrame({"f": f[en], "r": pd.to_numeric(df[real_col], errors="coerce")[en]}).dropna(subset=["f"])
    por_hijo = pd.DataFrame({"r": x.groupby("f")["r"].sum(),
                             "m": metas.reindex(ctx["ultimos3"]).sum()}).fillna(0.0)
    por_hijo["padre"] = por_hijo.index.map(padres)
    por_hijo = por_hijo.dropna(subset=["padre"])
    total_meta = float(por_hijo["m"].sum())
    grupo = float(por_hijo["r"].sum()) / total_meta if total_meta > 0 else None
    if grupo is None:
        return []
    salida = []
    for padre, hijos in por_hijo.groupby("padre"):
        hijos = hijos[hijos["m"] > 0]
        if len(hijos) < 3 or hijos["m"].sum() < total_meta * 0.01:
            continue
        r, m = float(hijos["r"].sum()), float(hijos["m"].sum())
        c = r / m
        if c < 0.95:
            continue   # el grupo ya se ve mal: eso lo dice «bajo la meta»
        # La estrella es quien más supera SU meta (sin ella el equipo no llega), no el que más vende.
        top = (hijos["r"] - hijos["m"]).idxmax()
        r_sin, m_sin = r - float(hijos.at[top, "r"]), m - float(hijos.at[top, "m"])
        if m_sin <= 0:
            continue
        c_sin = r_sin / m_sin
        debajo = int((hijos["r"] / hijos["m"] < 0.95).sum())
        if c_sin < 0.85 and float(hijos.at[top, "r"]) / r >= 0.25 and debajo >= len(hijos) / 2:
            salida.append({"segmento": str(padre), "dimension_miembros": fina, "estrella": str(top),
                           "cumplimiento_3m": c, "sin_estrella": c_sin, "peso_estrella": float(hijos.at[top, "r"]) / r,
                           "debajo": debajo, "miembros": int(len(hijos)), "riesgo_3m": m_sin - r_sin})
    return sorted(salida, key=lambda s: -s["riesgo_3m"])


def _nuevos_y_recuperados(info, ctx) -> tuple[list[dict], list[dict]]:
    t = info["mensual"]
    if not info["suma"] or t is None or len(t) < 7:
        return [], []
    nuevos, recuperados = [], []
    for seg in t.columns:
        col = t[seg]
        activos = col.index[col > 0]
        if not len(activos):
            continue
        primero = activos.min()
        if primero >= ctx["mes_b"] - 2 and primero > t.index.min() + 5:
            nuevos.append({"segmento": str(seg), "desde": primero, "mes": float(col.get(ctx["mes_b"], 0.0))})
        elif col.get(ctx["mes_b"], 0) > 0 and len(col) >= 4 and (col.iloc[-3:-1] <= 0).all() and (col.iloc[:-3] > 0).any():
            recuperados.append({"segmento": str(seg), "mes": float(col.iloc[-1])})
    return nuevos, recuperados


def _concentracion(info) -> Optional[dict]:
    if not info["suma"]:
        return None
    t = info["mensual"]
    total = t.iloc[-12:].sum().sort_values(ascending=False)
    total = total[total > 0]
    if len(total) < 5 or total.sum() <= 0:
        return None
    acumulado = total.cumsum() / total.sum()
    n80 = int((acumulado < 0.8).sum()) + 1
    return {"dimension": info["dimension"], "etiqueta": info["etiqueta"], "n": int(len(total)), "n80": n80,
            "pct_n80": n80 / len(total), "lider": str(total.index[0]), "lider_pct": float(total.iloc[0] / total.sum())}


# ── 4. Volumen, precio y mezcla ───────────────────────────────────────────
def _dimension_mezcla(df, schema, ctx, dims, metrica, unidades) -> Optional[str]:
    """La dimensión cuyos segmentos tienen precios por unidad muy distintos (líneas, productos)."""
    mejor, mejor_cv = None, 0.25
    en = ctx["meses"].isin(ctx["meses_anio"] if ctx["acumulado"] else ctx["ultimos3"])
    for d in dims:
        g = _limpio(df[d])
        if g[en].nunique() < 2 or g[en].nunique() > 25:
            continue
        v = pd.to_numeric(df[metrica], errors="coerce")[en].groupby(g[en]).sum()
        u = pd.to_numeric(df[unidades], errors="coerce")[en].groupby(g[en]).sum()
        precio = (v / u.replace(0, np.nan)).dropna()
        if len(precio) < 2 or precio.mean() <= 0:
            continue
        cv = float(precio.std() / precio.mean())
        if cv > mejor_cv:
            mejor, mejor_cv = d, cv
    return mejor


def _descomponer(v0: pd.Series, q0: pd.Series, v1: pd.Series, q1: pd.Series) -> Optional[dict]:
    """Cambio de valor = volumen + mezcla + precio (suma exacta).

    Q = unidades totales, s = participación de cada tipo en las unidades, p = precio
    por unidad de cada tipo:  V = Q · Σ s·p
      volumen = (Q1 − Q0) · Σ s0·p0
      mezcla  = Q1 · Σ (s1 − s0) · p0
      precio  = Q1 · Σ s1 · (p1 − p0)
    Un tipo que aparece o desaparece se lleva su aporte a la mezcla."""
    idx = v0.index.union(v1.index)
    v0, q0, v1, q1 = (s.reindex(idx).fillna(0.0) for s in (v0, q0, v1, q1))
    Q0, Q1 = float(q0.sum()), float(q1.sum())
    if Q0 <= 0 or Q1 <= 0:
        return None
    p0 = (v0 / q0.replace(0, np.nan))
    p1 = (v1 / q1.replace(0, np.nan))
    p0 = p0.fillna(p1).fillna(0.0)
    p1 = p1.fillna(p0).fillna(0.0)
    s0, s1 = q0 / Q0, q1 / Q1
    volumen = (Q1 - Q0) * float((s0 * p0).sum())
    mezcla = Q1 * float(((s1 - s0) * p0).sum())
    precio = Q1 * float((s1 * (p1 - p0)).sum())
    total = float(v1.sum() - v0.sum())
    # Si algún precio no se pudo calcular (valor sin unidades), el residuo se asigna al precio.
    precio += total - (volumen + mezcla + precio)
    return {"antes": float(v0.sum()), "ahora": float(v1.sum()), "cambio": total, "volumen": volumen,
            "mezcla": mezcla, "precio": precio, "unidades_vs": _pct(Q0, Q1),
            "precio_unidad_vs": _pct(float(v0.sum()) / Q0, float(v1.sum()) / Q1)}


def _volumen_precio_mezcla(df, schema, ctx, dims, metrica, unidades) -> Optional[dict]:
    if not unidades:
        return None
    mezcla_dim = _dimension_mezcla(df, schema, ctx, dims, metrica, unidades)
    if ctx["anual"]:
        a, b, base = [ctx["mes_ly"]], [ctx["mes_b"]], f"{_txt_mes(ctx['mes_ly'])} → {_txt_mes(ctx['mes_b'])}"
    else:
        a, b, base = [ctx["mes_a"]], [ctx["mes_b"]], f"{_txt_mes(ctx['mes_a'])} → {_txt_mes(ctx['mes_b'])}"
    v = pd.to_numeric(df[metrica], errors="coerce")
    q = pd.to_numeric(df[unidades], errors="coerce")
    tipo = _limpio(df[mezcla_dim]) if mezcla_dim else pd.Series("_todo", index=df.index)
    en_a, en_b = ctx["meses"].isin(a), ctx["meses"].isin(b)

    def partes(mascara):
        return (v[mascara & en_a].groupby(tipo[mascara & en_a]).sum(), q[mascara & en_a].groupby(tipo[mascara & en_a]).sum(),
                v[mascara & en_b].groupby(tipo[mascara & en_b]).sum(), q[mascara & en_b].groupby(tipo[mascara & en_b]).sum())

    todo = pd.Series(True, index=df.index)
    total = _descomponer(*partes(todo))
    if total is None:
        return None
    segmentos = []
    for d in dims:
        if d == mezcla_dim:
            continue
        g = _limpio(df[d])
        n = g.nunique()
        if n < 2 or n > 12:
            continue
        for seg in g.dropna().unique():
            r = _descomponer(*partes(g.eq(seg)))
            if r is None:
                continue
            segmentos.append({"dimension": d, "etiqueta": _etiqueta(schema, d), "segmento": str(seg)} | r)
    return {"base": base, "mezcla_por": _etiqueta(schema, mezcla_dim) if mezcla_dim else None,
            "unidades": _etiqueta(schema, unidades), "total": total, "segmentos": segmentos}


# ── 5. Calidad antes de concluir ──────────────────────────────────────────
def _calidad(df, schema, dims, errores=None) -> dict:
    try:
        from . import organizar
        lista_errores = errores if errores is not None else organizar._errores(df, schema)
        repetidas = organizar.filas_repetidas(df)
    except Exception:
        return {"errores": [], "repetidas": 0, "en_dimensiones": []}
    lista_errores = lista_errores or []
    en_dims = sorted({e["columna"] for e in lista_errores if e["columna"] in dims}, key=str)
    repetidas = int(repetidas or 0)
    # En una tabla de 2 o 3 columnas (ciudad, monto) dos filas iguales salen solas: no es un pegado
    # doble. Se avisa cuando la tabla tiene columnas suficientes para que la coincidencia sea rara.
    visibles = [c for c in df.columns if not str(c).startswith("_")]
    if len(visibles) < 5 and not schema.get("ids"):
        repetidas = 0
    return {"errores": errores, "repetidas": repetidas, "en_dimensiones": en_dims}


# ── 6. Jerarquía: no repetir lo mismo en cada nivel ───────────────────────
def _padres(df, fino, grueso, grupos=None) -> Optional[dict]:
    """{segmento fino: segmento grueso} si cada fino pertenece a UN solo grueso (tolera un 5 % de excepciones)."""
    grupos = grupos or {}
    f = grupos[fino] if fino in grupos else _limpio(df[fino])
    g = grupos[grueso] if grueso in grupos else _limpio(df[grueso])
    x = pd.DataFrame({"f": f, "g": g}).dropna()
    if x.empty:
        return None
    n = x.groupby("f")["g"].nunique()
    if (n > 1).mean() > 0.05:
        return None
    return x.groupby("f")["g"].agg(lambda s: s.value_counts().index[0]).to_dict()


def _padres_por_codigos(df, f, g, grupos, codigos):
    """Cuenta pares sin reconstruir dos columnas de texto para cada cruce."""
    a, finos = codigos[f]
    b, gruesos = codigos[g]
    ancho = len(gruesos)
    if not ancho or not len(finos):
        return None
    if ancho * len(finos) > 500_000:
        return _padres(df, f, g, grupos)
    validos = (a >= 0) & (b >= 0)
    pares = a[validos] * ancho + b[validos]
    conteo = np.bincount(pares, minlength=len(finos) * ancho).reshape(-1, ancho)
    distintos = np.count_nonzero(conteo, axis=1)
    activos = distintos > 0
    if not activos.any() or (distintos[activos] > 1).mean() > 0.05:
        return None
    # Si hay excepciones, mantener el desempate original de value_counts.
    if (distintos > 1).any():
        return _padres(df, f, g, grupos)
    return dict(zip(finos[activos], gruesos.take(conteo[activos].argmax(axis=1))))


def _jerarquia(df, dims: list, grupos=None) -> dict:
    """Quién está dentro de quién, y qué dimensiones son la misma con otro nombre.

    {"padres": {(fina, gruesa): {seg: padre}}, "hijos": {(fina, gruesa): {padre: n hijos}},
     "alias": {dim_repetida: dim_que_queda}, "alias_valor": {(dim_que_queda, seg): "valor en la otra"}}"""
    padres, hijos = {}, {}
    if grupos is None:
        grupos = {d: _limpio(df[d]) for d in dims}
    codigos = {d: pd.factorize(grupos[d], sort=True) for d in dims}
    for f in dims:
        for g in dims:
            if f == g:
                continue
            p = _padres_por_codigos(df, f, g, grupos, codigos)
            if p:
                padres[(f, g)] = p
                hijos[(f, g)] = pd.Series(p).value_counts().to_dict()
    alias, alias_valor = {}, {}
    for i, a in enumerate(dims):
        for b in dims[i + 1:]:
            if b in alias or a in alias:
                continue
            pa, pb = padres.get((a, b)), padres.get((b, a))
            if pa and pb and len(set(pa.values())) == len(pa) and len(pa) == len(pb):
                alias[b] = a       # b es a con otro nombre (Jefe de zona ↔ Región): se analiza una vez
                for seg, otro in pa.items():
                    alias_valor[(a, seg)] = otro
    return {"padres": padres, "hijos": hijos, "alias": alias, "alias_valor": alias_valor}


# Cómo se mide lo extremo de cada tipo de hallazgo, y cuánto más extremo tiene que ser un miembro
# que su grupo para contarse aparte (Daniela crece mucho más que su canal: va aparte).
_INTENSIDAD = {
    "caen": (lambda i: -i["exceso"], 0.10),
    "suben": (lambda i: i["exceso"], 0.10),
    "bajo_meta": (lambda i: 1 - i["cumplimiento_3m"], 0.08),
    "negativas": (lambda i: i["veces"], 0.6),
    "palanca": (lambda i: abs(i["desvio_precio"]), 0.08),
}


def _sin_repetir(tipo: str, por_dim: dict, orden: list, jer: dict) -> dict:
    """Quita de los niveles finos lo que ya dice un nivel más grueso.

    Un miembro se esconde dentro de su grupo si es el ÚNICO miembro (Cesar solo tiene a
    Valledupar: se dice «Cesar (Valledupar)») o si su caso no es claramente más extremo que el
    del grupo. «Dejó de registrar» siempre se agrupa: si el asesor dejó de registrar, sus puntos
    también, y eso es UN hallazgo."""
    marcados = {d: {i["segmento"]: i for i in items} for d, items in por_dim.items() if items}
    medida, margen = _INTENSIDAD.get(tipo, (None, 0))
    for i, gruesa in enumerate(orden):
        if gruesa not in marcados:
            continue
        for fina in orden[i + 1:]:
            if fina not in marcados or not marcados[fina]:
                continue
            padres = jer["padres"].get((fina, gruesa))
            if not padres:
                continue
            n_hijos = jer["hijos"].get((fina, gruesa), {})
            for seg in list(marcados[fina]):
                padre = padres.get(seg)
                if padre not in marcados[gruesa]:
                    continue
                item_padre, item_hijo = marcados[gruesa][padre], marcados[fina][seg]
                unico = n_hijos.get(padre, 0) == 1
                if not unico and medida is not None:
                    try:
                        if medida(item_hijo) >= medida(item_padre) + margen:
                            continue   # destaca incluso dentro de su grupo: se cuenta aparte
                    except (KeyError, TypeError):
                        pass
                if unico:
                    item_padre.setdefault("equivale", []).append(seg)
                else:
                    item_padre.setdefault("incluye", {}).setdefault(fina, []).append(seg)
                del marcados[fina][seg]
    return {d: list(v.values()) for d, v in marcados.items() if v}


# ── 7. Hallazgos en palabras ──────────────────────────────────────────────
_TITULOS_FOTO = {
    "calidad": "Antes de leer: el archivo tiene errores que mueven las cifras",
    "dejo": "{dimension}: {segmento} dejó de registrar",
    "depende": "{dimension}: {segmento} cumple la meta gracias a {estrella}",
    "cae": "{dimension}: {segmento} cae más que el resto",
    "meta": "{dimension}: {segmento} bajo la meta de forma sostenida",  # idioma: no
    "negativa": "{dimension}: {segmento} con exceso de {metrica}",
    "mas_volumen": "{dimension}: {segmento} vende más {unidad} pero a menor valor",
    "menos_volumen": "{dimension}: {segmento} vende menos {unidad} pero a mayor valor",
    "sube": "{dimension}: {segmento} crece más que el resto",
    "concentracion": "{dimension}: el negocio depende de pocos",
}


def textos_hallazgo(codigo, datos):
    """Rótulos que una foto puede volver a mostrar a partir de sus datos."""
    campos = dict(datos)
    if "dimension" in campos and codigo != "concentracion":
        campos["dimension"] = etiqueta_columna(campos["dimension"]).capitalize()
    titulo = t(_TITULOS_FOTO[codigo], **campos)
    acciones = {
        "calidad": "Corregirlos en «🧹 Ordenar y corregir» y volver a mirar el análisis.",
        "dejo": "Confirmar si es retiro, pausa o que dejó de reportar: las tres se atienden distinto.",
        "depende": "Acompañar a los demás miembros del equipo y tener un plan si {estrella} falta.",
        "cae": "Revisar qué cambió ahí (competencia, personal, cobertura) antes de que siga cayendo.",
        "meta": "Revisar con su responsable si la meta es alcanzable y qué necesita para cerrarla.",
        "negativa": "Revisar la causa: suele anticipar pérdida de clientes o problemas de servicio.",
        "palanca": "Revisar precios, descuentos y qué producto se está vendiendo en ese segmento.",
        "sube": "Entender qué hace distinto y replicarlo en los demás.",
        "concentracion": "Cuidar a los que sostienen el negocio y tener un plan si alguno falla.",
    }
    clave = "palanca" if codigo in ("mas_volumen", "menos_volumen") else codigo
    return titulo, t(acciones[clave], **campos)


def _h(tipo, datos_foto, texto, severidad, impacto=0.0, evidencia=None, dimension=None, segmento=None, *,
       codigo_foto=None):
    codigo = codigo_foto or tipo
    titulo, accion = textos_hallazgo(codigo, datos_foto)
    return {"tipo": tipo, "titulo": titulo, "texto": texto, "severidad": severidad, "impacto": float(impacto or 0),
            "evidencia": evidencia or [], "dimension": dimension, "segmento": segmento, "accion": accion,
            "codigo_foto": codigo, "datos_foto": datos_foto}


def _incluye_txt(item, etiquetas) -> str:
    inc = item.get("incluye") or {}
    partes = [_plural(len(v), etiquetas.get(d, str(d))) for d, v in inc.items()]
    return t(" (incluye {partes})", partes=_lista(partes)) if partes else ""


def _nombre(item, dim, jer) -> str:
    """«Cesar (Valledupar)», «Andina (Hernán Restrepo)»: el segmento con sus otros nombres."""
    otros = list(item.get("equivale") or [])
    alias = jer["alias_valor"].get((dim, item["segmento"]))
    if alias and alias not in otros:
        otros.insert(0, alias)
    return f"{item['segmento']} ({', '.join(otros)})" if otros else item["segmento"]


def _hallazgos(ctx, schema, metrica, total_mes, etiquetas, detect, mixto, calidad, conc, jer) -> list[dict]:
    m_txt = _etiqueta(schema, metrica).lower()
    salida = []
    escala = max(abs(total_mes or 0), 1e-9)

    if calidad["errores"] or calidad["repetidas"]:
        ejemplos = [f"«{e['valor']}» → «{e['corregir_a']}»" for e in calidad["errores"][:3]]
        partes = []
        if calidad["errores"]:
            cols = _lista([str(c) for c in sorted({e['columna'] for e in calidad['errores']}, key=str)])
            partes.append(t(
                "{cantidad} valor(es) mal escrito(s) en {columnas} ({ejemplos})",
                cantidad=len(calidad['errores']),
                columnas=cols,
                ejemplos=', '.join(ejemplos),
            ))
        if calidad["repetidas"]:
            partes.append(t("{cantidad} fila(s) repetida(s)", cantidad=calidad['repetidas']))
        salida.append(_h("calidad", {},
                         t("Hay {errores}. Cada variante mal escrita aparece en el archivo como otro "
                           "segmento y parte los totales y los rankings; mientras se corrige, este análisis ya las "
                           "cuenta con su nombre correcto (y deja fuera las dudosas).", errores=unir_lista(partes)),
                         "alta", escala))

    for d, items in detect.get("dejaron", {}).items():
        for it in items:
            if it["aporte_mes"] < escala * 0.001:
                continue
            n = _nombre(it, d, jer)
            que = t("no tiene registros") if metrica == METRICA_CONTEO else t(
                "no registra {metrica}",
                metrica=m_txt,
            )
            salida.append(_h("dejo", {"dimension": _etiqueta(schema, d), "segmento": n},
                             t("{segmento} {situacion} desde {mes} ({duracion}). Aportaba unos {valor} al mes{detalle}.",
                               segmento=it["segmento"], situacion=que, mes=_txt_mes(it["ultimo_mes"] + 1),
                               duracion=tn(it["meses_sin"], "{n} mes", "{n} meses"),
                               valor=_fmt(it["aporte_mes"]), detalle=_incluye_txt(it, etiquetas)),
                             "alta" if it["aporte_mes"] >= escala * 0.005 else "media", it["aporte_mes"] * it["meses_sin"],
                             dimension=d, segmento=it["segmento"]))

    for d, items in detect.get("gracias_a_uno", {}).items():
        for it in items:
            miembros = etiquetas.get(it["dimension_miembros"], it["dimension_miembros"])
            salida.append(_h("depende", {"dimension": _etiqueta(schema, d), "segmento": _nombre(it, d, jer),
                                        "estrella": it["estrella"]},
                             t(
                                 "{segmento} va al {cumplimiento} de su meta en los últimos 3 meses, pero "
                                 "{estrella} aporta el {parte}: sin esa persona estaría al {sin_estrella},"
                                 " y {debajo} de sus {miembros} {grupo} están bajo la meta.",
                                 segmento=it['segmento'],
                                 cumplimiento=f"{it['cumplimiento_3m']:.0%}",
                                 estrella=it['estrella'],
                                 parte=f"{it['peso_estrella']:.0%}",
                                 sin_estrella=f"{it['sin_estrella']:.0%}",
                                 debajo=it['debajo'],
                                 miembros=it['miembros'],
                                 grupo=_plural(it['miembros'], miembros).split(' ', 1)[1],
                             ),
                             "alta" if it["riesgo_3m"] / 3 >= escala * 0.005 else "media", it["riesgo_3m"] / 3,
                             dimension=d, segmento=it["segmento"]))

    for d, items in detect.get("caen", {}).items():
        for it in items:
            if abs(it["brecha_3m"]) / 3 < escala * 0.003:
                continue
            if it["base"] == "año pasado":
                texto = (t(
                    "{segmento} va {cambio} frente al mismo mes del año pasado, cuando el total va "
                    "{grupo}: lleva 3 meses por debajo del grupo",
                    segmento=it['segmento'],
                    cambio=_txt_pct(it['vs_anio_pasado']),
                    grupo=_txt_pct(it['grupo_vs_anio_pasado']),
                ))
            else:
                texto = (t(
                    "{segmento} cambió {cambio} en los últimos 3 meses, frente a {grupo} del total",
                    segmento=it['segmento'],
                    cambio=_txt_pct(it['ultimos3_vs']),
                    grupo=_txt_pct(it['grupo_ultimos3_vs']),
                ))
            salida.append(_h("cae", {"dimension": _etiqueta(schema, d), "segmento": _nombre(it, d, jer)},
                             texto + t(
                                 ". En esos 3 meses quedó {brecha} por debajo de lo que habría hecho al "
                                 "ritmo del grupo{detalle}.",
                                 brecha=_fmt(abs(it['brecha_3m'])),
                                 detalle=_incluye_txt(it, etiquetas),
                             ),
                             "alta" if abs(it["brecha_3m"]) / 3 >= escala * 0.01 else "media", abs(it["brecha_3m"]) / 3,
                             dimension=d, segmento=it["segmento"]))

    for d, items in detect.get("bajo_meta", {}).items():
        for it in items:
            if it["faltante_3m"] / 3 < escala * 0.003:
                continue
            salida.append(_h("meta", {"dimension": _etiqueta(schema, d), "segmento": _nombre(it, d, jer)},  # idioma: no
                             t(
                                 "{segmento} va al {cumplimiento} de su meta en los últimos 3 meses, "
                                 "frente al {grupo} del grupo. Le faltaron {faltante}{detalle}.",
                                 segmento=it['segmento'],
                                 cumplimiento=f"{it['cumplimiento_3m']:.0%}",
                                 grupo=f"{it['grupo_3m']:.0%}",
                                 faltante=_fmt(it['faltante_3m']),
                                 detalle=_incluye_txt(it, etiquetas),
                             ),
                             "alta" if it["faltante_3m"] / 3 >= escala * 0.01 else "media", it["faltante_3m"] / 3,
                             dimension=d, segmento=it["segmento"]))

    for d, items in detect.get("negativas", {}).items():
        for it in items[:2]:
            mm = _etiqueta(schema, it["metrica"]).lower()
            salida.append(_h("negativa", {"dimension": _etiqueta(schema, d), "segmento": _nombre(it, d, jer),
                                          "metrica": mm},
                             t(
                                 "En {segmento} hay {tasa} {metrica} por cada 100, {veces} veces el "
                                 "{grupo} del grupo en los últimos 3 meses ({exceso} de más){detalle}.",
                                 segmento=it['segmento'],
                                 tasa=f"{it['tasa']:.1f}",
                                 metrica=mm,
                                 veces=f"{it['veces']:.1f}",
                                 grupo=f"{it['tasa_grupo']:.1f}",
                                 exceso=_fmt(it['exceso']),
                                 detalle=_incluye_txt(it, etiquetas),
                             ),
                             "media", 0.0, dimension=d, segmento=it["segmento"]))

    if mixto:
        uni = mixto["unidades"].lower()
        for d, items in detect.get("palanca", {}).items():
            for s in items:
                vol, pre = s["volumen"], s["precio"] + s["mezcla"]
                campos = {"dimension": _etiqueta(schema, d), "segmento": _nombre(s, d, jer), "unidad": uni}
                codigo = "mas_volumen" if vol > 0 else "menos_volumen"
                salida.append(_h("palanca", campos,
                                 t(
                                     "En {segmento} ({base}) las {unidad} cambiaron {cambio} y el valor "
                                     "por unidad {precio}, frente a {grupo} del total: el volumen aportó "
                                     "{volumen} y el precio y la mezcla {mezcla}{detalle}.",
                                     segmento=s['segmento'],
                                     base=mixto['base'],
                                     unidad=uni,
                                     cambio=_txt_pct(s['unidades_vs']),
                                     precio=_txt_pct(s['precio_unidad_vs']),
                                     grupo=_txt_pct(mixto['total']['precio_unidad_vs']),
                                     volumen=_fmt(vol),
                                     mezcla=_fmt(pre),
                                     detalle=_incluye_txt(s, etiquetas),
                                 ),
                                 "media", abs(pre), dimension=d, segmento=s["segmento"], codigo_foto=codigo))

    for d, items in detect.get("suben", {}).items():
        for it in items[:3]:
            if abs(it["brecha_3m"]) / 3 < escala * 0.003:
                continue
            if it["base"] == "año pasado":
                texto = (t(
                    "{segmento} va {cambio} frente al mismo mes del año pasado, cuando el total va {grupo}",
                    segmento=it['segmento'],
                    cambio=_txt_pct(it['vs_anio_pasado']),
                    grupo=_txt_pct(it['grupo_vs_anio_pasado']),
                ))
            else:
                texto = (t(
                    "{segmento} creció {cambio} en los últimos 3 meses, frente a {grupo} del total",
                    segmento=it['segmento'],
                    cambio=_txt_pct(it['ultimos3_vs']),
                    grupo=_txt_pct(it['grupo_ultimos3_vs']),
                ))
            salida.append(_h("sube", {"dimension": _etiqueta(schema, d), "segmento": _nombre(it, d, jer)},
                             texto + t(
                                 ": 3 meses seguidos por encima del grupo (+{brecha} sobre su "
                                 "ritmo){detalle}.",
                                 brecha=_fmt(it['brecha_3m']),
                                 detalle=_incluye_txt(it, etiquetas),
                             ),
                             "positiva", it["brecha_3m"] / 3, dimension=d, segmento=it["segmento"]))

    for c in conc:
        if c["pct_n80"] <= 0.2 or c["lider_pct"] >= 0.25:
            salida.append(_h("concentracion", {"dimension": c["etiqueta"]},
                             t(
                                 "{cantidad} de {total} ({parte}) hacen el 80% de {metrica} de los últimos"
                                 " 12 meses; el primero, {lider}, aporta el {parte_lider}.",
                                 cantidad=c['n80'],
                                 total=c['n'],
                                 parte=f"{c['pct_n80']:.0%}",
                                 metrica=m_txt,
                                 lider=c['lider'],
                                 parte_lider=f"{c['lider_pct']:.0%}",
                             ),
                             "baja", 0.0, dimension=c["dimension"]))

    orden_sev = {"alta": 0, "media": 1, "positiva": 2, "baja": 3}
    calidad_primero = [h for h in salida if h["tipo"] == "calidad"]
    resto = sorted([h for h in salida if h["tipo"] != "calidad"], key=lambda h: (orden_sev[h["severidad"]], -h["impacto"]))
    return calidad_primero + resto


# ── Punto de entrada ──────────────────────────────────────────────────────
def _sin_ruido(items: list[dict], ruido: set) -> list[dict]:
    return [i for i in items if i["segmento"] not in ruido]


def _palancas(mixto, dims_activas: set, escala: float) -> dict:
    """Segmentos donde el valor por unidad se aparta del total y va en contra del volumen."""
    if not mixto:
        return {}
    total_precio = mixto["total"].get("precio_unidad_vs") or 0.0
    salida = {}
    for s in mixto["segmentos"]:
        if s["dimension"] not in dims_activas:
            continue
        vol, pre = s["volumen"], s["precio"] + s["mezcla"]
        desvio = (s.get("precio_unidad_vs") or 0.0) - total_precio
        if vol * pre < 0 and abs(pre) >= escala * 0.005 and abs(desvio) >= 0.08 and abs(pre) >= abs(vol) * 0.4:
            salida.setdefault(s["dimension"], []).append(dict(s, desvio_precio=desvio))
    return salida


def analisis_profundo(df: pd.DataFrame, schema: dict, metrica=None, dashboard: Optional[dict] = None) -> dict:
    """Todo el análisis a fondo de una hoja. Nunca falla: lo que no se puede calcular queda vacío.

    {"metrica", "contexto", "tablero", "dimensiones", "movimientos", "mezcla", "concentracion",
     "calidad", "hallazgos", "aviso", "total_mes"}"""
    vacio = {"metrica": None, "contexto": None, "tablero": [], "dimensiones": [], "movimientos": {},
             "mezcla": None, "concentracion": [], "calidad": {"errores": [], "repetidas": 0, "en_dimensiones": []},
             "hallazgos": [], "aviso": None, "total_mes": None}
    if df is None or not len(df):
        return vacio | {"aviso": t("El archivo no tiene filas.")}
    schema = schema or {}
    # Lo claramente mal escrito cuenta con su nombre correcto: «Tunjaa» suma a Tunja en vez de aparecer
    # como otra ciudad. La calidad se revisa sobre el archivo tal cual, para avisarlo igual.
    from . import organizar
    original = df
    try:
        errores = organizar._errores(df, schema)
    except Exception:
        errores = []
    df = organizar.lectura_corregida(df, schema, errores=errores)[0]
    trabajo = df
    metrica = _metrica_principal(df, schema, metrica, dashboard)
    if metrica is None:
        trabajo = df.assign(**{METRICA_CONTEO: 1})
        metrica = METRICA_CONTEO
    ctx = _contexto(trabajo, schema, metrica)
    dims = _dimensiones(trabajo, schema, metrica)
    calidad = _calidad(original, schema, dims, errores)
    from .sin_cruce import nota as nota_sin_cruce
    nota_cruce = nota_sin_cruce(original, metrica, columnas=dims)
    salida = vacio | {"metrica": metrica, "calidad": calidad}
    jer_vacia = {"padres": {}, "hijos": {}, "alias": {}, "alias_valor": {}}
    if ctx is None:
        aviso = (t(
            "El archivo no tiene una fecha con al menos dos meses: no se pueden comparar periodos. Si "
            "alguna columna es una fecha, márcala en «🔎 Columnas» o «🧹 Ordenar y corregir».",
        ))
        hallazgos = _hallazgos({"mes_b": None}, schema, metrica, 0, {}, {}, None, calidad, [], jer_vacia)
        if nota_cruce:
            hallazgos.insert(0, _h("calidad", {}, nota_cruce, "media", 0))
        salida["hallazgos"] = hallazgos
        return salida | {"aviso": aviso}

    suma = _es_suma(trabajo, schema, metrica)
    # ¿Hay meta? La decide core/contexto (archivo de metas aparte o columna, una vez por elemento y mes).
    from .contexto import metas_de
    fuente_meta = metas_de(trabajo, schema, metrica) if metrica != METRICA_CONTEO else (None, "")
    meta = fuente_meta[0] is not None
    metricas = _metricas(trabajo, schema, metrica) if metrica != METRICA_CONTEO else [metrica]
    unidades = _unidades(trabajo, schema, metrica) if metrica != METRICA_CONTEO else None
    salida["contexto"] = {k: ctx[k] for k in ("columna", "mes_a", "mes_b", "parcial", "mes_ly", "anual",
                                               "acumulado", "historia")} | {
        "meses_anio": ctx["meses_anio"], "texto": _texto_contexto(ctx)}
    salida["tablero"] = _tablero(trabajo, schema, ctx, metricas, metrica, unidades)

    dims_info = []
    for d in dims:
        try:
            info = _tabla_dimension(trabajo, schema, ctx, d, metrica, suma, meta, fuente_meta)
        except Exception:
            info = None
        if info:
            dims_info.append(info)
    jer = _jerarquia(trabajo, [i["dimension"] for i in dims_info])
    activas = [i for i in dims_info if i["dimension"] not in jer["alias"]]       # sin dimensiones repetidas
    orden = [i["dimension"] for i in sorted(activas, key=lambda i: i["n"])]      # de lo más grueso a lo más fino
    etiquetas = {i["dimension"]: etiqueta_columna(i["etiqueta"]).capitalize() for i in dims_info}
    # Lo mal escrito no es una persona ni un punto: se deja fuera hasta que se corrija.
    ruido = {}
    for e in calidad["errores"]:
        if not e.get("marcado"):       # los claros ya se leen con su nombre correcto; los dudosos, fuera
            ruido.setdefault(e["columna"], set()).add(str(e["valor"]))

    malas = [m for m in metricas if PEOR_SI_SUBE.search(str(m)) and _es_suma(trabajo, schema, m)]
    base_malas = unidades or next((m for m in metricas if _semantica(schema).get(m) == "quantity"
                                   and not PEOR_SI_SUBE.search(str(m))), None)
    crudo = {k: {} for k in ("dejaron", "caen", "suben", "bajo_meta", "negativas", "nuevos", "recuperados",
                             "gracias_a_uno")}
    concentraciones = []
    # Un directorio o catálogo (una fila por punto, persona o producto, con su fecha de apertura o
    # de ingreso) no es una tabla de actividad: contar filas por mes es contar ALTAS, y «dejó de
    # registrar» diría que un asesor «no registra desde 2022» cuando solo no abrió puntos nuevos.
    ids_unicos = [c for c in schema.get("ids", []) if c in trabajo.columns
                  and trabajo[c].nunique() >= 0.95 * len(trabajo)]
    solo_altas = metrica == METRICA_CONTEO and bool(ids_unicos)
    for info in activas:
        d = info["dimension"]
        r = ruido.get(d, set())
        umbral = 0.08 if info["n"] <= 12 else 0.15
        for clave, fn in (("dejaron", lambda: [] if solo_altas else _dejaron_de_registrar(info, ctx)),
                          ("bajo_meta", lambda: _bajo_meta(info, ctx))):
            try:
                crudo[clave][d] = _sin_ruido(fn(), r)
            except Exception:
                crudo[clave][d] = []
        try:
            caen, suben = ([], []) if solo_altas else _sostenidos(info, ctx, umbral)
            crudo["caen"][d], crudo["suben"][d] = _sin_ruido(caen, r), _sin_ruido(suben, r)
        except Exception:
            crudo["caen"][d], crudo["suben"][d] = [], []
        try:
            nuevos, recuperados = ([], []) if solo_altas else _nuevos_y_recuperados(info, ctx)
            crudo["nuevos"][d], crudo["recuperados"][d] = _sin_ruido(nuevos, r), _sin_ruido(recuperados, r)
        except Exception:
            crudo["nuevos"][d], crudo["recuperados"][d] = [], []
        if malas and base_malas:
            try:
                crudo["negativas"][d] = _sin_ruido(_empeora_negativa(trabajo, schema, ctx, d, base_malas, malas), r)
            except Exception:
                crudo["negativas"][d] = []
        if _semantica(schema).get(d) in {"customer", "employee", "name"} or _UNIDAD_PUNTO.search(str(d)) \
                or info["n"] >= 15:
            c = _concentracion(info)
            if c:
                concentraciones.append(c)
    # Equipos que cumplen gracias a uno: para cada nivel fino, su grupo inmediato (el padre más detallado).
    if meta:
        for fina in orden:
            padres_posibles = [(g, jer["padres"][(fina, g)]) for g in orden
                               if (fina, g) in jer["padres"] and orden.index(g) < orden.index(fina)]
            if not padres_posibles:
                continue
            gruesa, padres = max(padres_posibles, key=lambda gp: next(i["n"] for i in activas if i["dimension"] == gp[0]))
            try:
                hallado = _cumple_gracias_a_uno(trabajo, schema, ctx, gruesa, fina, metrica, padres)
            except Exception:
                hallado = []
            hallado = [h for h in hallado if h["estrella"] not in ruido.get(fina, set())]
            if hallado:
                crudo["gracias_a_uno"].setdefault(gruesa, []).extend(hallado)

    total_mes = _corte(_por_mes(trabajo, ctx, trabajo[metrica], suma), [ctx["mes_b"]], suma) or 0.0
    try:
        mixto = _volumen_precio_mezcla(trabajo, schema, ctx, [i["dimension"] for i in activas], metrica, unidades)
    except Exception:
        mixto = None
    crudo["palanca"] = _palancas(mixto, {i["dimension"] for i in activas}, max(abs(total_mes), 1e-9))
    detect = {}
    for k, v in crudo.items():
        detect[k] = v if k == "gracias_a_uno" else _sin_repetir(k, v, orden, jer)
    concentraciones = sorted(concentraciones, key=lambda c: -c["n"])[:2]
    hallazgos = _hallazgos(ctx, schema, metrica, total_mes, etiquetas, detect, mixto, calidad,
                           concentraciones, jer)
    if nota_cruce:
        hallazgos.insert(0, _h("calidad", {}, nota_cruce, "media", 0))
    salida.update({
        "dimensiones": dims_info, "movimientos": detect, "mezcla": mixto, "concentracion": concentraciones,
        "jerarquia": {"alias": jer["alias"]}, "total_mes": total_mes, "hallazgos": hallazgos,
    })
    return salida


def _texto_contexto(ctx) -> str:
    from .idioma import mes_y_anio, t

    mes = mes_y_anio(ctx["mes_b"], largo=True)
    anterior = mes_y_anio(ctx["mes_a"], largo=True)
    if ctx["anual"]:
        texto = t("Mes analizado: {mes} (frente a {anterior} y a {pasado})",
                  mes=mes, anterior=anterior, pasado=mes_y_anio(ctx["mes_ly"], largo=True))
    else:
        texto = t("Mes analizado: {mes} (frente a {anterior})", mes=mes, anterior=anterior)
    partes = [texto]
    if ctx["parcial"]:
        partes.append(t("El último mes del archivo está a medias y se deja fuera"))
    if not ctx["anual"]:
        partes.append(t("Sin el mismo mes del año pasado, lo sostenido se mide contra los 3 meses anteriores"))
    return ". ".join(partes) + "."


# ── La lectura para la vista «🔍 A fondo» (plantilla: conclusión, cifras, temas, qué hacer) ──
_ETIQUETA_SEV = {"alta": "Atender ya", "media": "Revisar", "positiva": "Va bien", "baja": "Para tener en cuenta"}
_TONO_SEV = {"alta": "mal", "media": "alerta", "positiva": "bien", "baja": "neutro"}
_MOVIMIENTOS = (("dejaron", "Dejaron de registrar"), ("caen", "Caen más que el resto"), ("suben", "Crecen más que el resto"),
                ("bajo_meta", "Bajo la meta, sostenido"), ("nuevos", "Nuevos"), ("recuperados", "Recuperados"))


def _pct_signo(v) -> str:
    return "—" if v is None or pd.isna(v) else pct(v * 100, 0, signo=True)


def item_hallazgo(h: dict) -> dict:
    """Un hallazgo como tarjetita de la plantilla: {chip, titulo, texto, tono}."""
    calidad = h["tipo"] == "calidad"
    texto = h["texto"] + (t(" **Qué hacer:** {accion}", accion=h['accion']) if h.get("accion") else "")
    return {"chip": t(
        "Primero",
    ) if calidad else t(_ETIQUETA_SEV.get(h["severidad"], "")), "titulo": h["titulo"],
            "texto": texto, "tono": "info" if calidad else _TONO_SEV.get(h["severidad"], "neutro")}


def lectura_a_fondo(r: dict) -> dict:
    """Lo que «🔍 A fondo» cuenta arriba, en datos planos (textos con **negrita**):
    {"estado", "titular", "texto", "cifras", "acciones", "indicadores", "mezcla", "concentracion", "movimientos"}."""
    hall = r.get("hallazgos") or []
    alta = [h for h in hall if h["severidad"] == "alta" and h["tipo"] != "calidad"]
    media = [h for h in hall if h["severidad"] == "media"]
    buenas = [h for h in hall if h["severidad"] == "positiva"]
    n_dim, n_ind = len(r.get("dimensiones") or []), len(r.get("tablero") or [])
    if not hall:
        titular = (t(
            "Nada fuera de lo normal en {dimensiones} dimensiones y {indicadores} indicadores: ningún "
            "segmento se aparta del grupo de forma sostenida.",
            dimensiones=n_dim,
            indicadores=n_ind,
        ))
    else:
        campos = {"cantidad": len(hall), "dimensiones": n_dim, "indicadores": n_ind}
        titular = (t("**{cantidad} hallazgos** al revisar {dimensiones} dimensiones y {indicadores} indicadores; "
                     "**{urgentes}** para atender ya.", **campos, urgentes=len(alta)) if alta else
                   t("**{cantidad} hallazgos** al revisar {dimensiones} dimensiones y {indicadores} indicadores; "
                     "ninguno urgente.", **campos))
    estado = "mal" if alta else ("alerta" if media else "bien")
    texto = (t("Lo más urgente: {titulo}.", titulo=alta[0]['titulo']) if alta else
             (t("Para revisar: {titulo}.", titulo=media[0]['titulo']) if media else ""))
    if r.get("contexto"):
        texto = (texto + " " if texto else "") + r["contexto"]["texto"]

    cifras = [{"etiqueta": t("Hallazgos"), "valor": str(len(hall)), "nota": t("fuera de lo normal"), "tono": ""},
              {"etiqueta": t("Atender ya"), "valor": str(len(alta)), "nota": t("prioridad alta"), "tono": "mal" if alta else "bien"},
              {"etiqueta": t("Revisar"), "valor": str(len(media)), "nota": t("prioridad media"), "tono": "alerta" if media else ""},
              {"etiqueta": t("Van bien"), "valor": str(len(buenas)), "nota": t(
                  "crecen más que el grupo",
              ), "tono": "bien" if buenas else ""},
              {"etiqueta": t("Revisado"), "valor": f"{n_dim} × {n_ind}", "nota": t("dimensiones × indicadores"), "tono": ""}]

    acciones = [{"titulo": h["titulo"], "texto": h["accion"], "tono": _TONO_SEV.get(h["severidad"], "")}
                for h in [h for h in hall if h.get("accion") and h["severidad"] in ("alta", "media")][:5]]

    indicadores = []
    for f in r.get("tablero") or []:
        vm = f.get("vs_mes_anterior")
        peor = bool(f.get("peor_si_sube"))
        tono = "" if vm is None or pd.isna(vm) else ("bien" if (vm <= 0 if peor else vm >= 0) else "mal")
        partes = []
        if f.get("vs_anio_pasado") is not None and not pd.isna(f["vs_anio_pasado"]):
            partes.append(t("vs año pasado {cambio}", cambio=_pct_signo(f['vs_anio_pasado'])))
        if f.get("acumulado_vs") is not None and not pd.isna(f["acumulado_vs"]):
            partes.append(t("año corrido {cambio}", cambio=_pct_signo(f['acumulado_vs'])))
        if f.get("ultimos3_vs") is not None and not pd.isna(f["ultimos3_vs"]):
            partes.append(t("últimos 3 meses {cambio}", cambio=_pct_signo(f['ultimos3_vs'])))
        if f.get("cumplimiento_mes") is not None and not pd.isna(f["cumplimiento_mes"]):
            partes.append(t("meta **{parte}**", parte=pct(f["cumplimiento_mes"] * 100, 0)))
        indicadores.append({"chip": t(
            "{cambio} vs mes ant.",
            cambio=_pct_signo(vm),
        ) if tono else "", "tono": tono or "neutro",
                            "titulo": f"{etiqueta_columna(f['metrica']).capitalize()}: **{_fmt(f['mes']) if f.get('mes') is not None else '—'}**",
                            "texto": " · ".join(partes) + (t(" · aquí bajar es bueno") if peor else "")})

    mezcla = None
    mx = r.get("mezcla")
    if mx and mx.get("total"):
        totales = mx["total"]
        partes = [(t("Volumen"), totales["volumen"]), (t("Mezcla"), totales["mezcla"]),
                  (t("Precio"), totales["precio"]), (t("Cambio total"), totales["cambio"])]
        tope = max(abs(v or 0) for _, v in partes) or 1.0
        def _cifra(v):
            # Lo que es casi cero se dice «0», no «-0.0».
            return "0" if abs(v or 0) < tope * 0.005 else ("+" if v >= 0 else "") + _fmt(v)
        filas = [{"nombre": n, "valor": _cifra(v), "w": abs(v or 0) / tope * 100,
                  "tono": "" if _cifra(v) == "0" else ("bien" if (v or 0) >= 0 else "mal"), "nota": ""} for n, v in partes]
        mayor = max(partes[:3], key=lambda p: abs(p[1] or 0))
        cambio = totales["cambio"]
        cambio_txt = ("+" if cambio >= 0 else "") + _fmt(cambio)
        principal = ("+" if mayor[1] >= 0 else "") + _fmt(mayor[1])
        lectura = [t("El cambio de **{cambio}** se explica sobre todo por **{factor}** ({valor}).",
                     cambio=cambio_txt, factor=mayor[0].lower(), valor=principal)]
        unidades = etiqueta_columna(mx["unidades"])
        if mx.get("mezcla_por"):
            lectura.append(t("Volumen = vender más o menos {unidades}; mezcla = otra combinación de {mezcla}; "
                             "precio = el valor de cada unidad. Las tres suman exactamente el cambio.",
                             unidades=unidades, mezcla=plural(mx["mezcla_por"])))
        else:
            lectura.append(t("Volumen = vender más o menos {unidades}; mezcla = otra combinación; "
                             "precio = el valor de cada unidad. Las tres suman exactamente el cambio.",
                             unidades=unidades))
        mezcla = {"base": mx["base"], "filas": filas, "lectura": lectura}

    concentracion = [t(
        "**{dimension}:** {cantidad} de {total} ({parte}) hacen el 80 % de los últimos 12 meses; el "
        "primero, **{lider}**, aporta el {parte_lider}.",
        dimension=c['etiqueta'],
        cantidad=c['n80'],
        total=c['n'],
        parte=f"{c['pct_n80']:.0%}",
        lider=c['lider'],
        parte_lider=f"{c['lider_pct']:.0%}",
    )
                     for c in r.get("concentracion") or []]
    mov = r.get("movimientos") or {}
    movimientos = []
    for clave, nombre in _MOVIMIENTOS:
        n = sum(len(v) for v in (mov.get(clave) or {}).values())
        if n:
            quienes = [it["segmento"] for v in (mov.get(clave) or {}).values() for it in v][:4]
            movimientos.append({"chip": str(n), "titulo": t(nombre),
                                "texto": (", ".join(map(str, quienes)) if idioma() == "es" else unir_lista(map(str, quienes)))
                                + ("…" if n > len(quienes) else ""),
                                "tono": {"dejaron": "mal", "caen": "mal", "bajo_meta": "alerta", "suben": "bien",
                                         "nuevos": "bien", "recuperados": "bien"}[clave]})
    return {"estado": estado, "titular": titular, "texto": texto, "cifras": cifras, "acciones": acciones,
            "indicadores": indicadores, "mezcla": mezcla, "concentracion": concentracion, "movimientos": movimientos,
            "n_alta": len(alta)}
