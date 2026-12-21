"""«🧾 Descripción»: el panorama de TODO el periodo del archivo.

El tablero del mes mira el mes en curso; esta vista describe el archivo completo, para quien
necesita entender qué hay antes de profundizar:

- **Cuánto y cuándo**: el total del periodo, el promedio de los meses completos, el mejor mes y
  el último mes completo frente al anterior (el mes a medias va aparte, nunca como caída).
- **Cómo evolucionó**: los meses en columnas.
- **Cómo se reparte**: por la dimensión principal (la de arriba de su agrupación), con la parte
  de cada uno sobre el total COMPLETO y su cambio en el último mes.
- **La mezcla** por una dimensión de pocas categorías (canal, producto) y **de cuántos depende**
  (concentración por la columna con más participantes).
- **Por qué cambió** (la lectura gerencial, meses completos) y **qué revisar** (las alertas).

Sin Streamlit; textos planos con `**negrita**`.
"""
from __future__ import annotations

from typing import Optional

import pandas as pd

from .gramatica import cantidad_de, etiqueta_columna, plural
from .contexto import contraste_historia, contraste_meta, real_y_meta
from .diagnostics import METRICA_CONTEO, _fmt, miles
from .lectura_comun import (Meses, barras, concentracion, dimension_entidad, dimension_principal, dona, mes_largo,
                            numerica, pct, tono)
from .universal_analysis import ADDITIVE, semantic_map
from .sin_cruce import sin_actor

_TONO_ALERTA = {"Alta": "mal", "Media": "alerta", "Baja": "neutro"}


def _dim_mezcla(df: pd.DataFrame, schema: dict, excluir=()) -> Optional[str]:
    candidatas = [c for c in schema.get("categorical", []) if c in df.columns and c not in excluir
                  and 2 <= df[c].nunique(dropna=True) <= 8]
    preferidas = [c for c in candidatas if any(p in str(c).lower() for p in ("canal", "producto", "categor", "línea",
                                                                             "linea", "tipo", "segmento"))]
    return (preferidas or candidatas or [None])[0]


def lectura_descriptiva(df: pd.DataFrame, schema: dict, dashboard: Optional[dict] = None) -> Optional[dict]:
    """{"estado", "titular", "texto", "cifras", "meses", "lectura_meses", "por_dim", "mezcla", "concentracion",
    "por_que", "revisar", "acciones", "metrica", "etiqueta"} — None con la tabla vacía."""
    if df is None or df.empty:
        return None
    df = sin_actor(df)
    dashboard = dashboard or {}
    metrica = dashboard.get("primary_metric")
    if metrica not in df.columns:
        metrica = None
    sem = semantic_map(schema)
    suma = metrica is None or sem.get(metrica) in ADDITIVE or sem.get(metrica) in (None, "")
    v = numerica(df, metrica) if metrica else pd.Series(1.0, index=df.index)
    etiqueta = etiqueta_columna(metrica).capitalize() if metrica else "registros"
    M = Meses(df, schema)
    ger = dashboard.get("gerencia") or {}

    total = float(v.sum()) if suma else float(v.mean())
    cifras = [{"etiqueta": f"{etiqueta.capitalize()} · todo el periodo" if not metrica else f"{etiqueta} · todo el periodo",
               "valor": _fmt(total), "nota": f"{'suma' if suma else 'promedio'} de {miles(len(df))} registros", "tono": ""}]
    meses, lectura_meses, s = [], [], None
    if M.fecha and len(M.todos) >= 2:
        s = M.serie(v, suma)
        completos = s.drop(M.en_curso) if M.en_curso is not None else s
        completos = completos.dropna()
        meses = M.columnas(s)
        if len(completos):
            mejor, peor = completos.idxmax(), completos.idxmin()
            cifras.append({"etiqueta": "Promedio por mes", "valor": _fmt(float(completos.mean())),
                           "nota": f"de {cantidad_de(len(completos), 'mes')} {'completo' if len(completos) == 1 else 'completos'}", "tono": ""})
            cifras.append({"etiqueta": "Mejor mes", "valor": _fmt(float(completos[mejor])), "nota": mes_largo(mejor),
                           "tono": "bien"})
            lectura_meses.append(f"El mejor mes fue **{mes_largo(mejor)}** ({_fmt(completos[mejor])}) y el más bajo "
                                 f"**{mes_largo(peor)}** ({_fmt(completos[peor])}).")
        if M.ultimo is not None and M.anterior is not None and s.get(M.anterior):
            var = float(s[M.ultimo]) / float(s[M.anterior]) - 1
            cifras.append({"etiqueta": f"{mes_largo(M.ultimo).capitalize()}", "valor": _fmt(float(s[M.ultimo])),
                           "nota": f"{pct(var, True)} vs {mes_largo(M.anterior)}", "tono": tono(var)})
        if len(completos) >= 4:
            ultimos3, previos3 = completos.iloc[-3:].mean(), completos.iloc[-6:-3].mean() if len(completos) >= 6 else None
            if previos3:
                cambio = ultimos3 / previos3 - 1
                lectura_meses.append(f"Los últimos 3 meses promedian {_fmt(ultimos3)}, {pct(cambio, True)} frente a los "
                                     "3 anteriores.")
        if M.en_curso is not None:
            lectura_meses.append(f"{mes_largo(M.en_curso).capitalize()} va a medias (rayado): no se compara contra un "
                                 "mes completo.")
    cifras.append({"etiqueta": "Registros", "valor": miles(len(df)),
                   "nota": (f"{mes_largo(M.todos[0])} a {mes_largo(M.todos[-1])}" if M.todos else "sin fechas"),
                   "tono": ""})

    # Cómo se reparte (sobre el total COMPLETO del periodo; el cambio, del último mes completo)
    dim = dimension_principal(df, schema, metrica)
    por_dim = None
    if dim:
        # StringDtype conserva los nulos; astype(str) los convertía en el
        # segmento literal «<NA>» después de limpiar el actor sin cruce.
        g = df[dim].astype("string")
        tot = v.groupby(g).sum() if suma else v.groupby(g).mean()
        var = b = a = None
        if M.ultimo is not None and M.anterior is not None:
            b = v[M.periodos == M.ultimo].groupby(g[M.periodos == M.ultimo]).sum()
            a = v[M.periodos == M.anterior].groupby(g[M.periodos == M.anterior]).sum()
            var = b / a.where(a != 0) - 1
        filas = barras(tot, total=total if suma else None, var=var, limite=12)
        lider = tot.idxmax()
        parte = tot[lider] / total * 100 if total else 0
        lectura = [f"**{lider}** lleva el {parte:.0f} % del periodo, entre {cantidad_de(len(tot), dim)}."
                   if suma else f"**{lider}** tiene el promedio más alto ({_fmt(tot[lider])}), entre {cantidad_de(len(tot), dim)}."]
        # El contexto (core/contexto): pesar más no es ir mejor. Contra su meta si la hay
        # (en los meses que tienen meta); si no, contra su propio mes anterior.
        rm = real_y_meta(df, schema, metrica, dim) if metrica and suma else None
        c_meta = contraste_meta(rm["real"], rm["meta"]) if rm else None
        if c_meta:
            lectura.append(c_meta["texto"])
        elif rm is None and b is not None and a is not None:
            c_hist = contraste_historia(b, a.reindex(b.index).fillna(0.0), mes_largo(M.anterior))
            if c_hist:
                lectura.append(c_hist["texto"])
        if var is not None and var.dropna().size:
            cae = var.dropna().sort_values()
            if cae.iloc[0] < -0.1:
                lectura.append(f"En {mes_largo(M.ultimo)} el que más cayó fue **{cae.index[0]}** ({pct(cae.iloc[0], True)}).")
            if cae.iloc[-1] > 0.1:
                lectura.append(f"El que más subió, **{cae.index[-1]}** ({pct(cae.iloc[-1], True)}).")
        por_dim = {"dim": dim, "filas": filas, "lectura": lectura, "n": len(tot),
                   "sub": f"todo el periodo · {cantidad_de(len(tot), dim)}"
                   + (f" · el cambio es de {mes_largo(M.ultimo)}" if var is not None else "")}

    mezcla = None
    dm = _dim_mezcla(df, schema, excluir=(dim,))
    if dm and suma:
        g = df[dm].astype("string")
        part = v.groupby(g).sum()
        var = None
        if M.ultimo is not None and M.anterior is not None:
            b = v[M.periodos == M.ultimo].groupby(g[M.periodos == M.ultimo]).sum()
            a = v[M.periodos == M.anterior].groupby(g[M.periodos == M.anterior]).sum()
            var = b / a.where(a != 0) - 1
        filas = dona(part, var, total=total if g.isna().any() else None)
        if filas:
            mezcla = {"dim": dm, "filas": filas,
                      "lectura": [f"**{filas[0]['nombre']}** pesa el {filas[0]['part_txt']} del periodo."]}

    conc = None
    entidad = dimension_entidad(df, schema, excluir=(dim, dm))
    if entidad and suma:
        c = concentracion(v.groupby(df[entidad].astype("string")).sum())
        if c:
            conc = dict(c, dim=entidad, lectura=[
                f"El 20 % de {plural(entidad, articulo=True)} ({c['top_n']} de {c['n']}) hace el **{c['parte'] * 100:.0f} %**.",
                f"El 80 % sale de **{cantidad_de(c['n80'], entidad)}** de {c['n']}."])

    por_que = [f for f in (ger.get("frases") or [])[:4] if f]
    revisar, acciones = [], []
    for a_ in (dashboard.get("alerts") or [])[:6]:
        texto = str(a_.get("text", ""))
        if "incompleto" in texto.lower() or (M.en_curso is not None and
                                              str(a_.get("title", "")).lower().startswith("evolución reciente")):
            continue     # compara un mes a medias contra uno completo (el tablero lo omite igual)
        revisar.append({"chip": str(a_.get("severity", "")), "titulo": str(a_.get("title", "")), "texto": texto,
                        "tono": _TONO_ALERTA.get(a_.get("severity"), "neutro")})
        if a_.get("severity") == "Alta" and a_.get("action"):
            acciones.append({"titulo": str(a_.get("title", "")), "texto": str(a_.get("action")), "tono": "mal"})
    for o in (ger.get("oportunidades") or [])[:3]:
        acciones.append({"titulo": str(o.get("titulo", "")), "texto": str(o.get("accion", "")), "tono": "",
                         "monto": _fmt(o.get("monto")) if o.get("monto") else ""})

    titular = ger.get("titular") or (
        f"{miles(len(df))} registros de {mes_largo(M.todos[0])} a {mes_largo(M.todos[-1])}; {etiqueta}: {_fmt(total)}."
        if M.todos else f"{miles(len(df))} registros; {etiqueta}: {_fmt(total)}.")
    if ger.get("se_movio"):
        estado = "mal" if ger.get("empeoro") else "bien"
    else:
        estado = "neutro"
    texto = (f"El archivo va de {mes_largo(M.todos[0])} a {mes_largo(M.todos[-1])} con {miles(len(df))} registros. "
             if M.todos else f"{miles(len(df))} registros sin fecha. ")
    if metrica is None and METRICA_CONTEO:
        texto += "No hay una cifra que sumar: se cuentan registros."
    return {"estado": estado, "titular": titular, "texto": texto.strip(), "cifras": cifras[:6], "meses": meses,
            "lectura_meses": lectura_meses, "por_dim": por_dim, "mezcla": mezcla, "concentracion": conc,
            "por_que": por_que, "revisar": revisar[:5], "acciones": acciones[:5], "metrica": metrica,
            "etiqueta": etiqueta}
