"""Brechas de mezcla entre personas y productos, sin dependencias de Streamlit."""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

from . import como_vamos as CV
from . import resumen_dia as RD
from .diagnostics import _fmt
from .explorador import columna_fecha
from .sin_cruce import sin_actor
from .idioma import t


def _texto(valor) -> str:
    if valor is None or pd.isna(valor):
        return ""
    texto = str(valor)
    if texto.casefold() in {"nan", "<na>", "none", "(sin cruce)"}:
        return ""
    return texto.replace("<", "").replace(">", "")


_PRODUCTO_RE = re.compile(r"product|art[ií]culo|referencia|\bl[ií]nea|categor|\bmarca\b|\bbrand\b|\bsku\b|\bitem\b|famil", re.IGNORECASE)


def _dimension_producto(df: pd.DataFrame, schema: dict, persona: str | None) -> str | None:
    # Una columna que se llama producto (o línea, categoría…) es la mezcla; el canal, solo si no hay otra.
    for c in df.columns:
        if (c != persona and c in schema.get("categorical", []) and _PRODUCTO_RE.search(str(c)) and not _CODIGO_RE.search(str(c))
                and 3 <= df[c].nunique(dropna=True) <= 30):
            return c
    preferida = RD.dimension_mezcla(df, schema, persona)
    if preferida and 3 <= df[preferida].nunique(dropna=True) <= 30:
        return preferida
    candidatas = [c for c in schema.get("categorical", []) + schema.get("ids", [])
                  if c in df.columns and c != persona and 3 <= df[c].nunique(dropna=True) <= 30]
    if not candidatas:
        return None
    return sorted(candidatas, key=lambda c: (abs(df[c].nunique(dropna=True) - 8), str(c)))[0]


_CODIGO_RE = re.compile(r"\bc[oó]d(igo)?\b|\bid\b|n[uú]mero|c[eé]dula|\bnit\b", re.IGNORECASE)


def _con_nombre(df: pd.DataFrame, col: str | None) -> str | None:
    """Si la columna es un código (Cod Asesor) y hay otra con el nombre de la misma persona (uno a uno),
    se usa la del nombre: una brecha se lee «Ana Gómez», no «A001»."""
    if not col or col not in df.columns or not _CODIGO_RE.search(str(col).replace("_", " ")):
        return col
    base = df[[col]].assign(_k=df[col].astype("string")).dropna()
    for otra in df.columns:
        if otra == col or _CODIGO_RE.search(str(otra).replace("_", " ")) or not (df[otra].dtype == object
                                                               or pd.api.types.is_string_dtype(df[otra])):
            continue
        par = df[[col, otra]].dropna().drop_duplicates()
        if len(par) and par[col].is_unique and par[otra].is_unique and par[col].nunique() >= 0.9 * base["_k"].nunique():
            return otra
    return col


def _dimension_persona(df: pd.DataFrame, schema: dict) -> str | None:
    from .territorio_plan import PERSONA_RE, primero_quien_vende
    candidata = next((c for c in primero_quien_vende(df.columns) if PERSONA_RE.search(str(c)) and not _CODIGO_RE.search(str(c))
                      and 2 <= df[c].nunique(dropna=True) <= 30), None)
    return _con_nombre(df, candidata or CV.dimension_sugerida(df, schema))


def puede_brechas(df, schema, metrica=None) -> bool:
    """Comprueba si hay columnas y meses previos utilizables, sin armar el análisis."""
    if df is None or df.empty:
        return False
    fecha = columna_fecha(df, schema)
    persona = _dimension_persona(df, schema)
    producto = _dimension_producto(df, schema, persona)
    if not fecha or not persona or not producto:
        return False
    fechas = pd.to_datetime(df[fecha], errors="coerce")
    if not (fechas.dt.to_period("M") < pd.Timestamp.today().to_period("M")).any():
        return False
    if metrica and metrica in df:
        return pd.to_numeric(df[metrica], errors="coerce").fillna(0).sum() != 0
    return True


def brechas(df, schema, metrica=None, persona=None, producto=None, meses=3) -> dict | None:
    """Compara la participación de cada producto con la del grupo completo."""
    if df is None or df.empty:
        return None
    df = sin_actor(df)
    fecha = columna_fecha(df, schema)
    if not fecha or fecha not in df.columns:
        return None
    metrica = metrica or RD.metrica_principal(df, schema)
    persona = persona or _dimension_persona(df, schema)
    producto = producto or _dimension_producto(df, schema, persona)
    if (not persona or not producto or persona == producto or persona not in df.columns
            or producto not in df.columns):
        return None

    valores = pd.to_numeric(df[metrica], errors="coerce").fillna(0.0) if metrica in df else pd.Series(
        1.0, index=df.index)
    fechas = pd.to_datetime(df[fecha], errors="coerce")
    actual = pd.Timestamp.today().to_period("M")
    periodos = fechas.dt.to_period("M")
    completos = sorted(p for p in periodos.dropna().unique() if p < actual)
    if not completos:
        return None
    elegidos = completos[-max(1, int(meses)):]
    mascara = periodos.isin(elegidos) & valores.notna()
    x = pd.DataFrame({"_persona": df[persona], "_producto": df[producto], "_valor": valores},
                     index=df.index).loc[mascara]
    grupo = pd.DataFrame({"_producto": df[producto], "_valor": valores}, index=df.index).loc[mascara]
    grupo = grupo.dropna(subset=["_producto"])
    x_personas = x.dropna(subset=["_persona"])
    venta_persona = x_personas.groupby("_persona", observed=True)["_valor"].sum()
    x = x.dropna(subset=["_persona", "_producto"])
    if x.empty:
        return None

    # La matriz se arma en una sola agregación; la referencia del equipo usa todas
    # las filas del periodo, incluso las que no tienen una persona atribuible.
    matriz_valor = x.groupby(["_persona", "_producto"], observed=True)["_valor"].sum().unstack(fill_value=0)
    venta_grupo = float(valores.loc[mascara].sum())
    if venta_grupo <= 0 or venta_persona.empty:
        return None
    partes_grupo = grupo.groupby("_producto", observed=True)["_valor"].sum() / venta_grupo
    orden_personas = venta_persona.sort_values(ascending=False).index
    orden_productos = partes_grupo.sort_values(ascending=False).index
    matriz_valor = matriz_valor.reindex(index=orden_personas, columns=orden_productos, fill_value=0)
    partes_persona = matriz_valor.div(venta_persona.reindex(orden_personas), axis=0).fillna(0)
    indices = partes_persona.div(partes_grupo.reindex(orden_productos).replace(0, np.nan), axis=1)
    mediana = float(venta_persona.median())
    minimo = mediana * 0.25
    validas = venta_persona[venta_persona >= minimo]
    venta_meses = venta_persona / len(elegidos)
    oportunidades = []
    fortalezas = []
    for prod in orden_productos:
        peso = float(partes_grupo[prod])
        if peso <= 0:
            continue
        parte_por_persona = partes_persona[prod]
        ensena = parte_por_persona.reindex(validas.index).idxmax() if len(validas) else None
        for quien, venta in validas.items():
            parte = float(parte_por_persona.get(quien, 0.0))
            indice = parte / peso
            if parte >= peso * 1.5:
                fortalezas.append({"persona": _texto(quien), "producto": _texto(prod), "parte": parte,
                                   "parte_grupo": peso, "indice": indice, "venta": float(venta)})
            if peso >= 0.05 and parte < peso * 0.60:
                valor_mes = max(0.0, (peso - parte) * float(venta_meses[quien]) * 0.5)
                if valor_mes <= 0:
                    continue
                oportunidades.append({"persona": _texto(quien), "producto": _texto(prod), "parte": parte,
                                      "parte_grupo": peso, "indice": indice, "quien_ensena": _texto(ensena),
                                      "parte_ensena": float(parte_por_persona.get(ensena, 0.0)) if ensena is not None
                                      else 0.0, "valor_mes": valor_mes, "venta": float(venta),
                                      "venta_mes": float(venta_meses[quien])})
    oportunidades.sort(key=lambda o: (-o["valor_mes"], o["persona"], o["producto"]))
    fortalezas.sort(key=lambda f: (-f["indice"], f["persona"], f["producto"]))
    por_persona = {}
    for op in oportunidades:
        por_persona.setdefault(op["persona"], op)
    suma = 0.0
    personas_contadas = set()
    for op in oportunidades:
        if op["persona"] in personas_contadas:
            continue
        suma += op["valor_mes"]
        personas_contadas.add(op["persona"])
        if len(personas_contadas) == 5:
            break
    indice_matriz = indices.reindex(index=orden_personas, columns=orden_productos)
    indice_matriz.loc["Equipo"] = 1.0
    return {"persona": persona, "producto": producto, "metrica": metrica, "fecha": fecha,
            "meses": len(elegidos), "periodos": elegidos, "venta_grupo": venta_grupo,
            "venta_mensual_grupo": venta_grupo / len(elegidos), "venta_persona": venta_persona,
            "partes_grupo": partes_grupo.reindex(orden_productos), "partes_persona": partes_persona,
            "matriz": indice_matriz, "oportunidades": oportunidades, "por_persona": por_persona,
            "fortalezas": fortalezas, "total_mes": suma, "minimo_venta": minimo}


def _pct(valor) -> str:
    return f"{float(valor) * 100:.0f} %"


def lectura_brechas(b: dict) -> dict:
    """Construye la lectura plana que comparten la vista y el agente."""
    oportunidades = b.get("oportunidades", [])
    total = float(b.get("total_mes", 0.0))
    venta_mensual = float(b.get("venta_mensual_grupo", 0.0))
    estado = "alerta" if venta_mensual > 0 and total >= venta_mensual * 0.03 else "bien"
    if not oportunidades:
        return {"estado": "bien", "titular": t("La mezcla del equipo es pareja: nadie se queda atrás en un producto que pese."),
                "texto": t("No aparecen brechas con peso suficiente para recomendar una acción."),
                "cifras": [{"etiqueta": t("Brechas"), "valor": "0"},
                           {"etiqueta": t("Venta mensual del equipo"), "valor": _fmt(venta_mensual)}],
                "que_hacer": []}
    mayor = oportunidades[0]
    n = len(oportunidades)
    if n == 1:
        titular = (t(
            "Cerrar la mitad de la brecha de {producto} con {persona} vale {valor} al mes.",
            producto=mayor['producto'],
            persona=mayor['persona'],
            valor=_fmt(total),
        ))
    else:
        titular = (t(
            "Cerrar la mitad de {cantidad} brechas de mezcla vale {total} al mes: la mayor, {producto} con"
            " {persona}.",
            cantidad=n,
            total=_fmt(total),
            producto=mayor['producto'],
            persona=mayor['persona'],
        ))
    texto = (t("Se compara qué parte de su venta hace cada persona en cada producto con la del equipo completo, en los últimos {meses} meses completos (el mes en curso no cuenta). Una brecha es un producto que pesa en el equipo y que esa persona vende en menos del 60 % de esa proporción; vale lo que sumaría cerrando la mitad de la diferencia.", meses=b['meses']))
    cifras = [{"etiqueta": t("Al mes en juego"), "valor": _fmt(total), "tono": estado},
              {"etiqueta": t("Brechas"), "valor": str(len(oportunidades))},
              {"etiqueta": t("Venta mensual del equipo"), "valor": _fmt(venta_mensual)}]
    acciones = []
    for op in oportunidades[:4]:
        frase = (t(
            "{producto} con {persona}: {parte} de su venta vs {equipo} del equipo; que {referente} "
            "({referencia}) le cuente cómo lo vende",
            producto=op['producto'],
            persona=op['persona'],
            parte=_pct(op['parte']),
            equipo=_pct(op['parte_grupo']),
            referente=op['quien_ensena'],
            referencia=_pct(op['parte_ensena']),
        ))
        acciones.append({"texto": frase, "valor_mes": op["valor_mes"], "valor": _fmt(op["valor_mes"]),
                         "persona": op["persona"], "producto": op["producto"],
                         "que_hacer": frase})
    return {"estado": estado, "titular": titular, "texto": texto, "cifras": cifras, "que_hacer": acciones}
