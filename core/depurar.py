"""«✂️ Qué usar del archivo»: qué columnas entran al análisis y qué registros no cuentan.

Dos decisiones distintas sobre los datos, que no son filtros:

- **Columnas que no se usan.** Un código que repite a un nombre, una columna de total que es la
  suma de otras, «Archivo de origen», una columna vacía o constante: el motor puede tomarlas como
  la cifra principal o como un desglose y torcer la lectura. Filtrar no ayuda (quita filas, no
  columnas). Se quitan con el mismo «No usar» de «🔎 Columnas» (core/columnas.aplicar_papeles).
- **Registros que no cuentan.** Anuladas, devoluciones, pruebas, un canal interno, filas de total:
  no deben sumar. Un filtro también los quita de las cuentas, pero un filtro es una forma de MIRAR
  (se borra con «Limpiar filtros», cualquiera lo quita); esto es una decisión sobre los datos: se
  aplica antes que todo —filtros, panel, informes— y queda a la vista.

El último mes de un archivo mensual que es una proyección o no ha cerrado también se decide aquí
(`dep["mes"]`, core/mes_sin_cerrar.py).

Nada se borra de la hoja cargada: la decisión se guarda aparte (`item["depuracion"]`) y se aplica
en un solo lugar (app.py), así que se puede deshacer en cualquier momento y «🧮 Datos» / «🔎
Columnas» pueden seguir mostrando el archivo tal cual.

Sin Streamlit; textos planos con `**negrita**`.
"""
from __future__ import annotations

from .idioma import idioma, t, tn, unir_lista

import itertools
import re
from typing import Optional

import numpy as np
import pandas as pd

from .diagnostics import _fmt, miles
from .encabezados import ESTADO_INGLES, palabras_ingles
from .pivot_flatten import es_total as rotulo_total

# Valores que dicen «esto no es una venta que cuente».
FUERA_RE = re.compile(r"anulad|anulaci|devoluc|devuelt|cancelad|rechazad|revers|prueba|\btest\b|\bdemo\b|"
                      r"no\s*v[aá]lid|interno|duplicad|eliminad|err[oó]ne|" + palabras_ingles(ESTADO_INGLES), re.I)
TOTAL_RE = re.compile(r"^\s*(sub\s*-?\s*)?total(es)?(\s+general)?\s*$|^\s*gran\s+total\s*$", re.I)
ORIGEN_RE = re.compile(r"archivo de origen|^origen$|^fuente$|^hoja( de origen)?$|^archivo$|^source|nombre del archivo", re.I)


def vacia() -> dict:
    return {"columnas": [], "filas": []}


def activa(dep: Optional[dict]) -> bool:
    return bool(dep and (dep.get("columnas") or dep.get("filas") or dep.get("mes")))


def _texto(serie: pd.Series) -> pd.Series:
    return serie.astype(str).str.strip()


def mascara_fuera(df: pd.DataFrame, reglas: list) -> pd.Series:
    """True en los registros que alguna regla deja fuera."""
    fuera = pd.Series(False, index=df.index)
    for r in reglas or []:
        if r.get("columna") in df.columns and r.get("valores"):
            fuera |= _texto(df[r["columna"]]).isin({str(v).strip() for v in r["valores"]})
    return fuera


def aplicar(df: pd.DataFrame, schema: dict, dep: Optional[dict]) -> tuple[pd.DataFrame, dict]:
    """(df, schema) sin las columnas que no se usan ni los registros que no cuentan."""
    if not activa(dep):
        return df, schema
    if dep.get("mes"):
        from .mes_sin_cerrar import sacar
        df, schema = sacar(df, schema, dep["mes"])
    fuera = mascara_fuera(df, dep.get("filas"))
    if fuera.any():
        df = df[~fuera]
    cols = [c for c in dep.get("columnas") or [] if c in df.columns]
    if cols:
        from .columnas import aplicar_papeles
        df, schema = aplicar_papeles(df, schema, {c: "No usar" for c in cols})
    return df, schema


def libro_en_uso(libro: Optional[dict]) -> dict:
    """El libro con lo que se dejó fuera en CADA hoja: los informes que recorren varias hojas suman lo mismo
    que el panel. La hoja cargada no se toca."""
    hojas = {}
    for nombre, item in ((libro or {}).get("sheets") or {}).items():
        if isinstance(item, dict) and isinstance(item.get("processed"), pd.DataFrame) and activa(item.get("depuracion")):
            perfil = item.get("profile") or {}
            df, schema = aplicar(item["processed"], perfil.get("schema") or {}, item["depuracion"])
            item = {**item, "processed": df, "profile": {**perfil, "schema": schema}}
        hojas[nombre] = item
    return {**(libro or {}), "sheets": hojas}


def resumen_filas(df: pd.DataFrame, reglas: list, metrica=None) -> list[dict]:
    """Por regla: cuántos registros deja fuera y cuánto aportaban de la cifra principal."""
    salida = []
    for r in reglas or []:
        m = mascara_fuera(df, [r])
        aporte = float(pd.to_numeric(df.loc[m, metrica], errors="coerce").sum()) if metrica in df.columns else None
        salida.append({**r, "n": int(m.sum()), "aporte": aporte})
    return salida


# ── Sugerencias ───────────────────────────────────────────────────────────
def _es_numerica(serie: pd.Series) -> bool:
    return pd.api.types.is_numeric_dtype(serie) and not pd.api.types.is_bool_dtype(serie)


def _suma_de_otras(df: pd.DataFrame, metricas: list) -> dict:
    """Columnas que son la suma de otras dos o tres (un «Total» que contaría dos veces)."""
    salida = {}
    nums = {m: pd.to_numeric(df[m], errors="coerce") for m in metricas if m in df.columns}
    nums = {m: s for m, s in nums.items() if s.notna().mean() > 0.5 and s.abs().sum() > 0}
    if len(nums) < 3 or len(nums) > 12:
        return salida
    for total, st in nums.items():
        otras = [m for m in nums if m != total]
        for k in (2, 3):
            for combo in itertools.combinations(otras, k):
                suma = sum(nums[c].fillna(0) for c in combo)
                validas = st.notna()
                if validas.sum() < 3:
                    continue
                cerca = (st[validas] - suma[validas]).abs() <= st[validas].abs() * 0.005 + 1e-9
                if cerca.mean() >= 0.95 and (suma[validas] != 0).any():
                    salida[total] = list(combo)
                    break
            if total in salida:
                break
    return salida


def sugerencias_columnas(df: pd.DataFrame, schema: dict) -> dict:
    """{columna: motivo} de las columnas que conviene NO usar, con el porqué."""
    salida = {}
    n = len(df)
    if not n:
        return salida
    ids = set(schema.get("ids", []))
    for c in df.columns:
        serie = df[c]
        con_dato = float(serie.notna().mean())
        if con_dato < 0.05:
            salida[c] = t('Casi vacía: solo {n} de {total} filas traen dato.',
                            n=miles(int(serie.notna().sum())), total=miles(n))
            continue
        if n > 1 and serie.nunique(dropna=True) == 1 and c not in set(schema.get("dates", [])):
            salida[c] = t('Tiene el mismo valor en todas las filas («{valor}»): no distingue nada.',
                            valor=serie.dropna().iloc[0])
            continue
        if ORIGEN_RE.search(str(c)):
            salida[c] = t("Dice de qué archivo u hoja salió cada fila; no es un dato del negocio.")
    # Un código que dice lo mismo que un nombre (1:1): el gerente lee el nombre.
    textos = [c for c in df.columns if c not in salida and not _es_numerica(df[c])
              and not pd.api.types.is_datetime64_any_dtype(df[c]) and c not in ids and 2 <= df[c].nunique() <= 5000]
    codigos = [c for c in df.columns if c not in salida and (c in ids or _es_numerica(df[c]))
               and 2 <= df[c].nunique() <= 5000 and c not in set(schema.get("metrics", []))]
    for cod in codigos:
        for nom in textos:
            par = df[[cod, nom]].dropna()
            if len(par) < 3:
                continue
            # Cada código, un solo nombre; y casi todos los nombres, un solo código (un «(sin cruce)» o un
            # homónimo no deben esconder que son la misma cosa).
            if (par.groupby(cod)[nom].nunique() <= 1).all() and (par.groupby(nom)[cod].nunique() <= 1).mean() >= 0.8:
                salida[cod] = t('Es el código de «{columna}»: dicen lo mismo, y el panel lee mejor el nombre.',
                                  columna=nom)
                break
    for total, partes in _suma_de_otras(df, [m for m in schema.get("metrics", []) if m not in salida]).items():
        salida[total] = (t('Es la suma de {columnas}: usarla junto a ellas contaría lo mismo dos veces.',
                             columnas=', '.join('«' + str(p) + '»' for p in partes)))
    return salida


def sugerencias_filas(df: pd.DataFrame, schema: dict, metrica=None, ya=()) -> list[dict]:
    """Reglas de registros que probablemente no deben sumar: anulados, devoluciones, pruebas, totales."""
    salida = []
    vistas = {(r["columna"], tuple(sorted(map(str, r["valores"])))) for r in ya or []}
    for c in df.columns:
        if _es_numerica(df[c]) or pd.api.types.is_datetime64_any_dtype(df[c]):
            continue
        valores = _texto(df[c][df[c].notna()])
        distintos = valores.unique()
        if len(distintos) > 300:
            # Columnas de texto libre: solo se buscan filas de total.
            totales = [v for v in distintos[:5000] if TOTAL_RE.match(v) or rotulo_total(v)]
            fuera = []
        else:
            totales = [v for v in distintos if TOTAL_RE.match(v) or rotulo_total(v)]
            fuera = [v for v in distintos if FUERA_RE.search(v) and v not in totales]
        for grupo, es_total in ((totales, True), (fuera, False)):
            if not grupo or len(grupo) == len(distintos):
                continue
            clave = (c, tuple(sorted(map(str, grupo))))
            if clave in vistas:
                continue
            m = _texto(df[c]).isin(set(grupo))
            aporte = float(pd.to_numeric(df.loc[m, metrica], errors="coerce").sum()) if metrica in df.columns else None
            salida.append({"columna": c, "valores": sorted(map(str, grupo)), "n": int(m.sum()), "aporte": aporte,
                           "motivo": t("Los registros con {valores} en «{columna}» parecen filas de total o subtotal: "
                                       "sumarlas duplicaría las cifras." if es_total else
                                       "Los registros con {valores} en «{columna}» no parecen operaciones que "
                                       "deban sumar (anuladas, devoluciones, pruebas…).",
                                       valores=", ".join(f"«{v}»" for v in sorted(grupo)[:4]), columna=c)})
    return sorted(salida, key=lambda s: -s["n"])


# ── La ficha de cada columna y el efecto de quitarla ──────────────────────
def uso(columna, schema: dict, metrica=None, meta=None) -> str:
    """Para qué la usa el panel hoy, en palabras."""
    if columna == metrica:
        return t("La cifra principal")
    if columna == meta:
        return t("La meta")
    if columna in (schema.get("dates") or [])[:1]:
        return t("La fecha del análisis")
    if columna in schema.get("dates", []):
        return t("Otra fecha")
    if columna in schema.get("metrics", []):
        return t("Una cifra")
    if columna in schema.get("geography", []):
        return t("Un lugar (mapa)")
    if columna in schema.get("categorical", []):
        return t("Un desglose")
    if columna in schema.get("ids", []):
        return t("Un identificador")
    return t("Texto (no se analiza)")


def efecto_de_quitar(columna, df: pd.DataFrame, schema: dict, metrica=None, meta=None) -> Optional[str]:
    """Lo que cambia en el panel si se deja de usar, cuando importa."""
    if columna == metrica:
        otras = [m for m in schema.get("metrics", []) if m != columna and m != meta and m in df.columns]
        return (t('Es la cifra principal del panel: si la quitas, pasa a ser «{columna}».', columna=otras[0]) if otras
                else t("Es la única cifra del archivo: sin ella el panel solo cuenta registros."))
    fechas = [d for d in schema.get("dates", []) if d in df.columns]
    if columna in fechas and len(fechas) == 1:
        return t("Es la única fecha: sin ella no hay mes en curso, tendencia, proyección ni simulador.")
    if columna == meta:
        return t("Es la meta: sin ella nadie se mide contra su meta (se compara contra su propia historia).")
    return None


def ficha(df: pd.DataFrame, schema: dict, dep: Optional[dict], metrica=None, meta=None) -> list[dict]:
    """Una fila por columna del archivo: si se usa, para qué, ejemplos, cuánto dato trae y la sugerencia."""
    sugerencias = sugerencias_columnas(df, schema)
    fuera = set((dep or {}).get("columnas") or [])
    salida = []
    for c in df.columns:
        serie = df[c]
        ejemplos = serie.dropna().astype(str).str.strip()
        ejemplos = ", ".join(ejemplos.value_counts().head(3).index.str.slice(0, 24))
        salida.append({"columna": c, "usar": c not in fuera, "uso": uso(c, schema, metrica, meta),
                       "ejemplos": ejemplos, "con_dato": float(serie.notna().mean()),
                       "distintos": int(serie.nunique(dropna=True)), "sugerencia": sugerencias.get(c, "")})
    return salida


def lectura(df: pd.DataFrame, schema: dict, dep: Optional[dict], metrica=None, meta=None) -> dict:
    """{"estado", "titular", "texto", "cifras", "sugeridas", "filas_sugeridas", "resumen_filas"}."""
    dep = dep or vacia()
    filas_ficha = ficha(df, schema, dep, metrica, meta)
    total_cols = len(filas_ficha)
    en_uso = sum(f["usar"] for f in filas_ficha)
    sugeridas = [f for f in filas_ficha if f["sugerencia"] and f["usar"]]
    res_filas = resumen_filas(df, dep.get("filas"), metrica)
    fuera = mascara_fuera(df, dep.get("filas"))
    if dep.get("mes"):
        from .mes_sin_cerrar import sacar
        fuera |= ~df.index.isin(sacar(df, schema, dep["mes"])[0].index)
    n_fuera = int(fuera.sum())
    aporte = float(pd.to_numeric(df.loc[fuera, metrica], errors="coerce").sum()) if metrica in df.columns else None
    filas_sug = sugerencias_filas(df[~fuera], schema, metrica, dep.get("filas"))
    pendientes = len(sugeridas) + len(filas_sug)
    titular = (t('El análisis usa **{en_uso} de {total}** columnas y **{registros} de {filas}** registros.',
                   en_uso=en_uso, total=total_cols, registros=miles(len(df) - n_fuera), filas=miles(len(df))))
    partes = []
    if pendientes:
        sugerencias = []
        if sugeridas:
            sugerencias.append(tn(len(sugeridas), "{n} columna que sobran", "{n} columnas que sobran"))
        if filas_sug:
            sugerencias.append(tn(len(filas_sug), "{n} grupo de registros que no deberían sumar",
                                  "{n} grupos de registros que no deberían sumar"))
        partes.append(tn(pendientes, "Hay **{n}** cosa que conviene revisar: {lista}.",
                         "Hay **{n}** cosas que conviene revisar: {lista}.",
                         lista=unir_lista(sugerencias) if idioma() == "en" else ", ".join(sugerencias)))
    elif activa(dep):
        partes.append(t("Lo que sugerí ya está fuera."))
    else:
        partes.append(t("No veo columnas que sobren ni registros sospechosos."))
    if activa(dep):
        partes.append(t("Lo que dejas fuera vale para todo el panel, los filtros y los informes; «Limpiar filtros» no lo "
                      "toca y se puede deshacer aquí."))
    cifras = [{"etiqueta": t("Columnas en uso"), "valor": t('{n} de {total}', n=en_uso, total=total_cols),
               "nota": t('{n} fuera', n=total_cols - en_uso) if en_uso < total_cols else t("todas"), "tono": ""},
              {"etiqueta": t("Registros que cuentan"), "valor": miles(len(df) - n_fuera),
               "nota": t('{n} fuera', n=miles(n_fuera)) if n_fuera else t('de {n}', n=miles(len(df))), "tono": ""},
              {"etiqueta": t("Por revisar"), "valor": str(pendientes), "nota": t("sugerencias del panel"),
               "tono": "alerta" if pendientes else "bien"}]
    if aporte:
        cifras.append({"etiqueta": t('{metrica} fuera', metrica=metrica), "valor": _fmt(aporte), "nota": t("lo que aportaban los excluidos"),
                       "tono": ""})
    return {"estado": "alerta" if pendientes else "bien", "titular": titular, "texto": " ".join(partes),
            "cifras": cifras, "ficha": filas_ficha, "sugeridas": sugeridas, "filas_sugeridas": filas_sug,
            "resumen_filas": res_filas, "n_fuera": n_fuera, "aporte_fuera": aporte}


def frase_ficha(dep: Optional[dict], df: pd.DataFrame) -> Optional[str]:
    """La ficha de la barra de contexto: «Sin 34 registros · 2 columnas»."""
    if not activa(dep):
        return None
    n = int(mascara_fuera(df, dep.get("filas")).sum())
    cols = len([c for c in dep.get("columnas") or [] if c in df.columns])
    partes = []
    if dep.get("mes"):
        from .mes_sin_cerrar import nombre_mes
        partes.append(t("sin {mes}: no ha cerrado", mes=nombre_mes(dep["mes"])))
    partes += ([t('{n} registros fuera', n=miles(n))] if n else []) + ([tn(cols, "{n} columna fuera", "{n} columnas fuera")] if cols else [])
    return " · ".join(partes) or None


__all__ = ["vacia", "activa", "aplicar", "libro_en_uso", "mascara_fuera", "resumen_filas", "sugerencias_columnas", "sugerencias_filas",
           "uso", "efecto_de_quitar", "ficha", "lectura", "frase_ficha", "np"]
