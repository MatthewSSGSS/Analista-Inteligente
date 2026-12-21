"""«💵 Finanzas»: la plata del archivo, leída como la lee un gerente.

Antes la vista era una tabla de estadística por columna (media, mediana, cuartiles). Útil para
un analista, pero no decía cuánto entró, cuánto costó ni dónde se gana. Ahora, con las
columnas que el archivo traiga (se reconocen por su papel: ingreso, costo, utilidad, cantidad,
descuento — `core/semantic_engine`):

- **Cuánto entró** el último mes completo y frente al anterior; el mes en curso va aparte.
- **El margen**: de la columna de utilidad o, si no la hay, ingreso − costo. Sin costos se dice
  que no se puede medir, en vez de inventarlo.
- **Si los costos crecen más que los ingresos** (el margen se come solo).
- **El ticket**: el ingreso por registro y, si hay cantidades, el precio por unidad.
- **Dónde se gana y dónde se pierde**: el margen de cada uno contra el del grupo COMPLETO.
- **De cuántos depende** el ingreso (concentración).
- **Cómo se reparten los montos**: la lectura estadística de antes, en palabras.

Sin Streamlit; textos planos con `**negrita**`.
"""
from __future__ import annotations

from typing import Optional

import pandas as pd

from .diagnostics import _fmt
from .gramatica import cantidad_de, etiqueta_columna, plural, singular
from .lectura_comun import (Meses, barras, concentracion, dimension_entidad, dimension_principal, mes_largo,
                            numerica, pct, tono)
from .universal_analysis import semantic_map

UMBRAL_MARGEN = 0.05     # 5 puntos por debajo del margen del grupo = «se gana menos»


def _columnas(df: pd.DataFrame, schema: dict, dashboard: Optional[dict]) -> dict:
    sem = semantic_map(schema)
    metricas = [m for m in (schema.get("semantic", {}).get("metrics") or schema.get("metrics", [])) if m in df.columns]

    def primera(tipo):
        return next((m for m in metricas if sem.get(m) == tipo), None)

    ingreso = primera("revenue")
    principal = (dashboard or {}).get("primary_metric")
    if ingreso is None and principal in df.columns:
        ingreso = principal
    return {"ingreso": ingreso, "costo": primera("cost"), "utilidad": primera("profit"),
            "cantidad": primera("quantity"), "descuento": primera("discount")}


def lectura_financiera(df: pd.DataFrame, schema: dict, dashboard: Optional[dict] = None) -> Optional[dict]:
    """{"estado", "titular", "texto", "cifras", "ingresos", "margen_meses", "por_dim", "concentracion",
    "reparto", "acciones", "columnas", "mes"} — None si no hay ninguna cifra de plata."""
    if df is None or df.empty:
        return None
    from .sin_cruce import sin_actor
    df = sin_actor(df)
    col = _columnas(df, schema, dashboard)
    if not col["ingreso"]:
        return None
    M = Meses(df, schema)
    ing = numerica(df, col["ingreso"])
    costo = numerica(df, col["costo"]) if col["costo"] else None
    util = numerica(df, col["utilidad"]) if col["utilidad"] else (ing - costo if costo is not None else None)
    como_util = (f"la columna «{etiqueta_columna(col['utilidad'])}»" if col["utilidad"] else
                 f"{etiqueta_columna(col['ingreso'])} − {etiqueta_columna(col['costo'])}" if costo is not None else "")
    nombre = etiqueta_columna(col["ingreso"]).capitalize()

    cifras, acciones, frases = [], [], []
    estado = "neutro"
    s_ing = M.serie(ing)
    ult, ant = M.ultimo, M.anterior
    i_b = float(s_ing.get(ult, 0) or 0) if ult is not None else float(ing.sum())
    i_a = float(s_ing.get(ant, 0) or 0) if ant is not None else None
    var_ing = (i_b / i_a - 1) if i_a else None
    mes_txt = mes_largo(ult) if ult is not None else "todo el periodo"
    cifras.append({"etiqueta": f"{nombre} · {mes_txt}", "valor": _fmt(i_b),
                   "nota": (f"{pct(var_ing, True)} vs {mes_largo(ant)}" if var_ing is not None else "sin mes anterior"),
                   "tono": tono(var_ing)})

    s_util = M.serie(util) if util is not None else None
    margen_b = margen_a = None
    if s_util is not None and ult is not None:
        u_b = float(s_util.get(ult, 0) or 0)
        margen_b = u_b / i_b if i_b else None
        if ant is not None and i_a:
            margen_a = float(s_util.get(ant, 0) or 0) / i_a
        cifras.append({"etiqueta": f"Utilidad · {mes_txt}", "valor": _fmt(u_b), "nota": f"de {como_util}",
                       "tono": "bien" if u_b >= 0 else "mal"})
        dif = (margen_b - margen_a) if margen_b is not None and margen_a is not None else None
        cifras.append({"etiqueta": "Margen", "valor": pct(margen_b),
                       "nota": (f"{dif * 100:+.1f} pts vs {mes_largo(ant)}" if dif is not None else "del mes"),
                       "tono": tono(dif, umbral=0.005)})
    elif s_util is not None:
        u = float(util.sum())
        margen_b = u / float(ing.sum()) if ing.sum() else None
        cifras.append({"etiqueta": "Margen", "valor": pct(margen_b), "nota": "de todo el periodo", "tono": ""})

    var_costo = None
    if costo is not None and ult is not None and ant is not None:
        s_c = M.serie(costo)
        c_b, c_a = float(s_c.get(ult, 0) or 0), float(s_c.get(ant, 0) or 0)
        var_costo = (c_b / c_a - 1) if c_a else None
        cifras.append({"etiqueta": f"{etiqueta_columna(col['costo']).capitalize()} · {mes_txt}", "valor": _fmt(c_b),
                       "nota": f"{pct(var_costo, True)} vs {mes_largo(ant)}" if var_costo is not None else "",
                       "tono": tono(var_costo, malo_si_sube=True)})

    # Ticket: por registro y, con cantidades, por unidad.
    mascara_b = (M.periodos == ult) if ult is not None else pd.Series(True, index=df.index)
    mascara_a = (M.periodos == ant) if ant is not None else None
    n_b = int(mascara_b.sum())
    ticket_b = i_b / n_b if n_b else None
    ticket_a = (i_a / int(mascara_a.sum())) if mascara_a is not None and mascara_a.sum() and i_a else None
    var_ticket = (ticket_b / ticket_a - 1) if ticket_b and ticket_a else None
    if ticket_b:
        cifras.append({"etiqueta": "Ticket por registro", "valor": _fmt(ticket_b),
                       "nota": f"{pct(var_ticket, True)} vs {mes_largo(ant)}" if var_ticket is not None else "",
                       "tono": tono(var_ticket)})
    var_precio = None
    if col["cantidad"]:
        q = numerica(df, col["cantidad"])
        q_b = float(q[mascara_b].sum())
        q_a = float(q[mascara_a].sum()) if mascara_a is not None else 0.0
        precio_b = i_b / q_b if q_b else None
        precio_a = i_a / q_a if q_a and i_a else None
        var_precio = (precio_b / precio_a - 1) if precio_b and precio_a else None
        if precio_b:
            unidad = singular(col["cantidad"])
            cifras.append({"etiqueta": f"Precio por {unidad}", "valor": _fmt(precio_b),
                           "nota": f"{pct(var_precio, True)} vs {mes_largo(ant)}" if var_precio is not None else "",
                           "tono": tono(var_precio)})
    if col["descuento"] and i_b:
        d = numerica(df, col["descuento"])
        d_b = float(d[mascara_b].abs().sum())
        cifras.append({"etiqueta": "Descuentos", "valor": pct(d_b / i_b), "nota": f"{_fmt(d_b)} del ingreso",
                       "tono": "alerta" if d_b / i_b > 0.1 else ""})

    # Titular y estado
    if var_ing is not None:
        frase = (f"En {mes_txt} entraron **{_fmt(i_b)}**, {abs(var_ing) * 100:.1f} % "
                 f"{'más' if var_ing >= 0 else 'menos'} que en {mes_largo(ant)}")
    else:
        frase = f"El ingreso de {mes_txt} es **{_fmt(i_b)}**"
    if margen_b is not None:
        frase += f", con un margen de **{pct(margen_b)}**"
        if margen_a is not None:
            dif = margen_b - margen_a
            frase += (f" ({abs(dif) * 100:.1f} pts {'más' if dif >= 0 else 'menos'} que el mes anterior)"
                      if abs(dif) >= 0.005 else " (igual que el mes anterior)")
    titular = frase + "."
    if margen_b is not None and margen_b < 0:
        estado = "mal"
    elif var_ing is not None:
        caida_margen = margen_b is not None and margen_a is not None and margen_b < margen_a - 0.02
        estado = "mal" if var_ing < -0.05 else ("alerta" if caida_margen or var_ing < 0 else "bien")
    if costo is None and not col["utilidad"]:
        frases.append("El archivo no trae costos ni utilidad: se lee lo que entra, pero no cuánto queda. "
                      "Con una columna de costo, aquí aparece el margen de cada uno.")
    if M.en_curso is not None:
        en_curso = float(s_ing.get(M.en_curso, 0) or 0)
        frases.append(f"{mes_largo(M.en_curso).capitalize()} va a medias ({_fmt(en_curso)} hasta ahora): no entra en "
                      "las comparaciones.")
    if var_costo is not None and var_ing is not None and var_costo - var_ing > 0.03:
        frases.append(f"Los costos crecieron **{pct(var_costo, True)}** y los ingresos **{pct(var_ing, True)}**: "
                      "el margen se está comiendo.")
        acciones.append({"titulo": f"Revisar por qué {etiqueta_columna(col['costo'])} crece más que {nombre}",
                         "texto": f"Costos {pct(var_costo, True)} contra ingresos {pct(var_ing, True)} en {mes_txt}.",
                         "tono": "mal"})
    if var_ticket is not None and var_ticket < -0.05:
        acciones.append({"titulo": "El ticket bajó", "texto": f"Cada registro dejó un {abs(var_ticket) * 100:.0f} % menos que el mes "
                                                              "anterior: revisar descuentos, mezcla y precios.",
                         "tono": "alerta"})

    # Ingresos y margen mes a mes
    ingresos = M.columnas(s_ing) if M.fecha and len(s_ing.dropna()) >= 2 else []
    margen_meses = []
    if s_util is not None and ingresos:
        m = (s_util / s_ing.where(s_ing != 0)).dropna()
        margen_meses = M.columnas(m * 100, fmt=lambda v: f"{v:.0f} %") if len(m) >= 2 else []
    lectura_ing = []
    if len(s_ing.dropna()) >= 3:
        completos = s_ing.drop(M.en_curso) if M.en_curso is not None else s_ing
        mejor = completos.idxmax()
        lectura_ing.append(f"El mejor mes fue **{mes_largo(mejor)}** ({_fmt(completos[mejor])}); el promedio de los "
                           f"meses completos, {_fmt(completos.mean())}.")

    # Dónde se gana y dónde se pierde (contra el grupo completo)
    dim = dimension_principal(df, schema, col["ingreso"])
    por_dim = None
    if dim:
        sel = mascara_b
        g_ing = ing[sel].groupby(df.loc[sel, dim].astype("string")).sum()
        if util is not None and g_ing.sum() and i_b:
            g_util = util[sel].groupby(df.loc[sel, dim].astype("string")).sum()
            margen_dim = (g_util / g_ing.where(g_ing != 0)).dropna()
            margen_total = float(util[sel].sum() / i_b)
            tope = max(float(margen_dim.max()), margen_total, 0.01)
            filas = []
            for n_, mg in margen_dim.sort_values(ascending=False).items():
                malo = mg < margen_total - UMBRAL_MARGEN
                filas.append({"nombre": n_, "valor": pct(mg), "w": max(0.0, min(100.0, mg / tope * 100)),
                              "tono": "mal" if malo or mg < 0 else ("bien" if mg > margen_total + UMBRAL_MARGEN else ""),
                              "nota": f"{_fmt(g_ing[n_])} de ingreso · {_fmt(g_util[n_])} de utilidad"})
            bajos = margen_dim[margen_dim < margen_total - UMBRAL_MARGEN].sort_values()
            lectura = [f"El grupo completo ({len(margen_dim)}) deja un margen de **{pct(margen_total)}**."]
            if len(bajos):
                lectura.append("Se gana menos en " + ", ".join(f"**{a}** ({pct(b)})" for a, b in bajos.head(3).items()) + ".")
                peso = float(g_ing[bajos.index].sum() / i_b)
                acciones.insert(0, {"titulo": f"Revisar precios y costos en {bajos.index[0]}",
                                    "texto": f"Su margen es {pct(bajos.iloc[0])}, contra {pct(margen_total)} del grupo; "
                                             f"lo que deja bajo el promedio pesa el {peso * 100:.0f} % del ingreso.",
                                    "tono": "mal", "monto": _fmt(float((margen_total - bajos.iloc[0]) * g_ing[bajos.index[0]]))})
            por_dim = {"dim": dim, "titulo": f"Dónde se gana y dónde se pierde · margen por {singular(dim)}", "filas": filas[:12],
                       "marca": margen_total / tope * 100, "texto_marca": "Margen del grupo", "lectura": lectura,
                       "sub": f"margen de {mes_txt} · la raya es el del grupo completo · {cantidad_de(len(margen_dim), dim)}"}
        elif g_ing.sum() and i_b:
            var = None
            if mascara_a is not None:
                g_ant = ing[mascara_a].groupby(df.loc[mascara_a, dim].astype("string")).sum()
                var = (g_ing / g_ant.where(g_ant != 0) - 1)
            lider = g_ing.idxmax()
            por_dim = {"dim": dim, "titulo": f"De dónde viene el ingreso · por {singular(dim)}",
                       "filas": barras(g_ing, var=var, limite=12), "marca": None, "texto_marca": "",
                       "lectura": [f"**{lider}** aporta el {g_ing[lider] / i_b * 100:.0f} % de {mes_txt}, "
                                   f"entre {cantidad_de(len(g_ing), dim)}."],
                       "sub": f"{mes_txt} · y cambio frente a {mes_largo(ant)}" if ant is not None else mes_txt}

    # De cuántos depende el ingreso
    entidad = dimension_entidad(df, schema, excluir=(dim,))
    conc = None
    if entidad:
        c = concentracion(ing.groupby(df[entidad].astype("string")).sum())
        if c:
            conc = dict(c, dim=entidad, lectura=[
                f"El 20 % de {plural(entidad, articulo=True)} ({c['top_n']} de {c['n']}) hace el **{c['parte'] * 100:.0f} %** del ingreso.",
                f"El 80 % del ingreso sale de **{cantidad_de(c['n80'], entidad)}**; "
                f"la mayor contribución es de {c['lider']}, con el {c['lider_parte'] * 100:.0f} %."])
            if c["parte"] >= 0.8:
                acciones.append({"titulo": f"Cuidar a los que sostienen el ingreso ({cantidad_de(c['top_n'], entidad)})",
                                 "texto": f"Hacen el {c['parte'] * 100:.0f} % del total: perder uno pesa mucho.",
                                 "tono": "alerta"})

    # Cómo se reparten los montos (la lectura estadística de antes, en palabras)
    reparto = []
    for c_ in [x for x in (col["ingreso"], col["costo"], col["utilidad"]) if x]:
        v = numerica(df, c_).dropna()
        if len(v) < 5:
            continue
        q1, med, q3, media = float(v.quantile(.25)), float(v.median()), float(v.quantile(.75)), float(v.mean())
        texto = (f"**{etiqueta_columna(c_).capitalize()}**: la mitad de los registros está entre "
                 f"{_fmt(q1)} y {_fmt(q3)}; el típico, {_fmt(med)}.")
        if v.std() and abs(media - med) / float(v.std()) > 0.2:
            texto += (f" El promedio ({_fmt(media)}) queda {'por encima' if media > med else 'por debajo'}: unos pocos "
                      f"montos muy {'altos' if media > med else 'bajos'} lo arrastran.")
        reparto.append(texto)

    return {"estado": estado, "titular": titular, "texto": " ".join(frases[:2]), "cifras": cifras[:6],
            "ingresos": ingresos, "margen_meses": margen_meses, "lectura_ingresos": lectura_ing, "por_dim": por_dim,
            "concentracion": conc, "reparto": reparto, "acciones": acciones[:5], "columnas": col, "mes": mes_txt,
            "frases": frases, "margen": margen_b}
