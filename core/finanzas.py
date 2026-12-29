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
from .idioma import idioma, pct as porcentaje, t, unir_lista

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
    como_util = (t(
        "la columna «{columna}»",
        columna=etiqueta_columna(col['utilidad']),
    ) if col["utilidad"] else
                 f"{etiqueta_columna(col['ingreso'])} − {etiqueta_columna(col['costo'])}" if costo is not None else "")
    nombre = etiqueta_columna(col["ingreso"]).capitalize()

    cifras, acciones, frases = [], [], []
    estado = "neutro"
    s_ing = M.serie(ing)
    ult, ant = M.ultimo, M.anterior
    i_b = float(s_ing.get(ult, 0) or 0) if ult is not None else float(ing.sum())
    i_a = float(s_ing.get(ant, 0) or 0) if ant is not None else None
    var_ing = (i_b / i_a - 1) if i_a else None
    mes_txt = mes_largo(ult) if ult is not None else t("todo el periodo")
    cifras.append({"etiqueta": f"{nombre} · {mes_txt}", "valor": _fmt(i_b),
                   "nota": (t(
                       "{cambio} vs {mes}",
                       cambio=pct(var_ing, True),
                       mes=mes_largo(ant),
                   ) if var_ing is not None else t("sin mes anterior")),
                   "tono": tono(var_ing)})

    s_util = M.serie(util) if util is not None else None
    margen_b = margen_a = None
    if s_util is not None and ult is not None:
        u_b = float(s_util.get(ult, 0) or 0)
        margen_b = u_b / i_b if i_b else None
        if ant is not None and i_a:
            margen_a = float(s_util.get(ant, 0) or 0) / i_a
        cifras.append({"etiqueta": t(
            "Utilidad · {mes}",
            mes=mes_txt,
        ), "valor": _fmt(u_b), "nota": t(
            "de {origen}",
            origen=como_util,
        ),
                       "tono": "bien" if u_b >= 0 else "mal"})
        dif = (margen_b - margen_a) if margen_b is not None and margen_a is not None else None
        cifras.append({"etiqueta": t("Margen"), "valor": pct(margen_b),
                       "nota": (t(
                           "{puntos} pts vs {mes}",
                           puntos=f"{dif * 100:+.1f}",
                           mes=mes_largo(ant),
                       ) if dif is not None else t(
                           "del mes",
                       )),
                       "tono": tono(dif, umbral=0.005)})
    elif s_util is not None:
        u = float(util.sum())
        margen_b = u / float(ing.sum()) if ing.sum() else None
        cifras.append({"etiqueta": t("Margen"), "valor": pct(margen_b), "nota": t("de todo el periodo"), "tono": ""})

    var_costo = None
    if costo is not None and ult is not None and ant is not None:
        s_c = M.serie(costo)
        c_b, c_a = float(s_c.get(ult, 0) or 0), float(s_c.get(ant, 0) or 0)
        var_costo = (c_b / c_a - 1) if c_a else None
        cifras.append({"etiqueta": f"{etiqueta_columna(col['costo']).capitalize()} · {mes_txt}", "valor": _fmt(c_b),
                       "nota": t(
                           "{cambio} vs {mes}",
                           cambio=pct(var_costo, True),
                           mes=mes_largo(ant),
                       ) if var_costo is not None else "",
                       "tono": tono(var_costo, malo_si_sube=True)})

    # Ticket: por registro y, con cantidades, por unidad.
    mascara_b = (M.periodos == ult) if ult is not None else pd.Series(True, index=df.index)
    mascara_a = (M.periodos == ant) if ant is not None else None
    n_b = int(mascara_b.sum())
    ticket_b = i_b / n_b if n_b else None
    ticket_a = (i_a / int(mascara_a.sum())) if mascara_a is not None and mascara_a.sum() and i_a else None
    var_ticket = (ticket_b / ticket_a - 1) if ticket_b and ticket_a else None
    if ticket_b:
        cifras.append({"etiqueta": t("Ticket por registro"), "valor": _fmt(ticket_b),
                       "nota": t(
                           "{cambio} vs {mes}",
                           cambio=pct(var_ticket, True),
                           mes=mes_largo(ant),
                       ) if var_ticket is not None else "",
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
            cifras.append({"etiqueta": t("Precio por {unidad}", unidad=unidad), "valor": _fmt(precio_b),
                           "nota": t(
                               "{cambio} vs {mes}",
                               cambio=pct(var_precio, True),
                               mes=mes_largo(ant),
                           ) if var_precio is not None else "",
                           "tono": tono(var_precio)})
    if col["descuento"] and i_b:
        d = numerica(df, col["descuento"])
        d_b = float(d[mascara_b].abs().sum())
        cifras.append({"etiqueta": t("Descuentos"), "valor": pct(d_b / i_b), "nota": t(
            "{valor} del ingreso",
            valor=_fmt(d_b),
        ),
                       "tono": "alerta" if d_b / i_b > 0.1 else ""})

    # Titular y estado
    mes_anterior = mes_largo(ant) if ant is not None else ""
    if var_ing is None:
        frase = t("El ingreso de {mes} es **{valor}**", mes=mes_txt, valor=_fmt(i_b))
    else:
        cambio = t("{numero} %", numero=f"{abs(var_ing) * 100:.1f}")
        campos = {"mes": mes_txt, "valor": _fmt(i_b), "cambio": cambio, "anterior": mes_anterior}
        frase = (t("En {mes} entraron **{valor}**, {cambio} más que en {anterior}", **campos)
                 if var_ing >= 0 else t(
                     "En {mes} entraron **{valor}**, {cambio} menos que en {anterior}",
                     **campos,
                 ))
    margen = ""
    if margen_b is not None:
        margen = t(", con un margen de **{margen}**", margen=pct(margen_b))
        if margen_a is not None:
            dif = margen_b - margen_a
            if abs(dif) < 0.005:
                margen += t(" (igual que el mes anterior)")
            else:
                puntos = f"{abs(dif) * 100:.1f}"
                margen += (t(" ({puntos} pts más que el mes anterior)", puntos=puntos) if dif >= 0 else
                           t(" ({puntos} pts menos que el mes anterior)", puntos=puntos))
    titular = frase + margen + "."
    if margen_b is not None and margen_b < 0:
        estado = "mal"
    elif var_ing is not None:
        caida_margen = margen_b is not None and margen_a is not None and margen_b < margen_a - 0.02
        estado = "mal" if var_ing < -0.05 else ("alerta" if caida_margen or var_ing < 0 else "bien")
    if costo is None and not col["utilidad"]:
        frases.append(t(
            "El archivo no trae costos ni utilidad: se lee lo que entra, pero no cuánto queda. Con una "
            "columna de costo, aquí aparece el margen de cada uno.",
        ))
    if M.en_curso is not None:
        en_curso = float(s_ing.get(M.en_curso, 0) or 0)
        frases.append(t(
            "{mes} va a medias ({valor} hasta ahora): no entra en las comparaciones.",
            mes=mes_largo(M.en_curso).capitalize(),
            valor=_fmt(en_curso),
        ))
    if var_costo is not None and var_ing is not None and var_costo - var_ing > 0.03:
        frases.append(t(
            "Los costos crecieron **{costo}** y los ingresos **{ingreso}**: el margen se está comiendo.",
            costo=pct(var_costo, True),
            ingreso=pct(var_ing, True),
        ))
        acciones.append({"titulo": t(
            "Revisar por qué {costo} crece más que {ingreso}",
            costo=etiqueta_columna(col['costo']),
            ingreso=nombre,
        ),
                         "texto": t(
                             "Costos {costo} contra ingresos {ingreso} en {mes}.",
                             costo=pct(var_costo, True),
                             ingreso=pct(var_ing, True),
                             mes=mes_txt,
                         ),
                         "tono": "mal"})
    if var_ticket is not None and var_ticket < -0.05:
        acciones.append({
            "titulo": t("El ticket bajó"),
            "texto": t("Cada registro dejó un {cambio} menos que el mes anterior: revisar descuentos, mezcla y precios.",
                       cambio=porcentaje(abs(var_ticket) * 100, 0)),
            "tono": "alerta",
        })

    # Ingresos y margen mes a mes
    ingresos = M.columnas(s_ing) if M.fecha and len(s_ing.dropna()) >= 2 else []
    margen_meses = []
    if s_util is not None and ingresos:
        m = (s_util / s_ing.where(s_ing != 0)).dropna()
        margen_meses = M.columnas(m * 100, fmt=lambda v: porcentaje(v, 0)) if len(m) >= 2 else []
    lectura_ing = []
    if len(s_ing.dropna()) >= 3:
        completos = s_ing.drop(M.en_curso) if M.en_curso is not None else s_ing
        mejor = completos.idxmax()
        lectura_ing.append(t(
            "El mejor mes fue **{mes}** ({valor}); el promedio de los meses completos, {promedio}.",
            mes=mes_largo(mejor),
            valor=_fmt(completos[mejor]),
            promedio=_fmt(completos.mean()),
        ))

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
                              "nota": t(
                                  "{ingreso} de ingreso · {utilidad} de utilidad",
                                  ingreso=_fmt(g_ing[n_]),
                                  utilidad=_fmt(g_util[n_]),
                              )})
            bajos = margen_dim[margen_dim < margen_total - UMBRAL_MARGEN].sort_values()
            lectura = [t(
                "El grupo completo ({cantidad}) deja un margen de **{margen}**.",
                cantidad=len(margen_dim),
                margen=pct(margen_total),
            )]
            if len(bajos):
                grupos = [f"**{a}** ({pct(b)})" for a, b in bajos.head(3).items()]
                lectura.append(t("Se gana menos en {grupos}.",
                                 grupos=", ".join(grupos) if idioma() == "es" else unir_lista(grupos)))
                peso = float(g_ing[bajos.index].sum() / i_b)
                acciones.insert(0, {"titulo": t("Revisar precios y costos en {grupo}", grupo=bajos.index[0]),
                                    "texto": t(
                                        "Su margen es {margen}, contra {grupo} del grupo; lo que deja "
                                        "bajo el promedio pesa el {parte} del ingreso.",
                                        margen=pct(bajos.iloc[0]), grupo=pct(margen_total), parte=porcentaje(peso * 100, 0),
                                    ),
                                    "tono": "mal", "monto": _fmt(float((margen_total - bajos.iloc[0]) * g_ing[bajos.index[0]]))})
            por_dim = {"dim": dim, "titulo": t(
                "Dónde se gana y dónde se pierde · margen por {dimension}",
                dimension=singular(dim),
            ), "filas": filas[:12],
                       "marca": margen_total / tope * 100, "texto_marca": t(
                           "Margen del grupo",
                       ), "lectura": lectura,
                       "sub": t(
                           "margen de {mes} · la raya es el del grupo completo · {grupo}",
                           mes=mes_txt,
                           grupo=cantidad_de(len(margen_dim), dim),
                       )}
        elif g_ing.sum() and i_b:
            var = None
            if mascara_a is not None:
                g_ant = ing[mascara_a].groupby(df.loc[mascara_a, dim].astype("string")).sum()
                var = (g_ing / g_ant.where(g_ant != 0) - 1)
            lider = g_ing.idxmax()
            por_dim = {"dim": dim, "titulo": t(
                "De dónde viene el ingreso · por {dimension}",
                dimension=singular(dim),
            ),
                       "filas": barras(g_ing, var=var, limite=12), "marca": None, "texto_marca": "",
                       "lectura": [t("**{lider}** aporta el {parte} de {mes}, entre {grupo}.",
                                     lider=lider, parte=porcentaje(g_ing[lider] / i_b * 100, 0),
                                     mes=mes_txt, grupo=cantidad_de(len(g_ing), dim))],
                       "sub": t(
                           "{mes} · y cambio frente a {anterior}",
                           mes=mes_txt,
                           anterior=mes_largo(ant),
                       ) if ant is not None else mes_txt}

    # De cuántos depende el ingreso
    entidad = dimension_entidad(df, schema, excluir=(dim,))
    conc = None
    if entidad:
        c = concentracion(ing.groupby(df[entidad].astype("string")).sum())
        if c:
            conc = dict(c, dim=entidad, lectura=[
                t("El {quintil} de {grupo} ({top} de {total}) hace el **{parte}** del ingreso.",
                  quintil=porcentaje(20, 0), grupo=plural(entidad, articulo=True),
                  top=c["top_n"], total=c["n"], parte=porcentaje(c["parte"] * 100, 0)),
                t("El {umbral} del ingreso sale de **{grupo}**; la mayor contribución es de {lider}, con el {parte}.",
                  umbral=porcentaje(80, 0), grupo=cantidad_de(c["n80"], entidad),
                  lider=c["lider"], parte=porcentaje(c["lider_parte"] * 100, 0)),
            ])
            if c["parte"] >= 0.8:
                acciones.append({"titulo": t(
                    "Cuidar a los que sostienen el ingreso ({grupo})",
                    grupo=cantidad_de(c['top_n'], entidad),
                ),
                                 "texto": t(
                                     "Hacen el {parte} del total: perder uno pesa mucho.",
                                     parte=porcentaje(c["parte"] * 100, 0),
                                 ),
                                 "tono": "alerta"})

    # Cómo se reparten los montos (la lectura estadística de antes, en palabras)
    reparto = []
    for c_ in [x for x in (col["ingreso"], col["costo"], col["utilidad"]) if x]:
        v = numerica(df, c_).dropna()
        if len(v) < 5:
            continue
        q1, med, q3, media = float(v.quantile(.25)), float(v.median()), float(v.quantile(.75)), float(v.mean())
        texto = (t(
            "**{metrica}**: la mitad de los registros está entre {minimo} y {maximo}; el típico, "
            "{mediana}.",
            metrica=etiqueta_columna(c_).capitalize(),
            minimo=_fmt(q1),
            maximo=_fmt(q3),
            mediana=_fmt(med),
        ))
        if v.std() and abs(media - med) / float(v.std()) > 0.2:
            texto += (t(" El promedio ({valor}) queda por encima: unos pocos montos muy altos lo arrastran.",
                        valor=_fmt(media)) if media > med else
                      t(" El promedio ({valor}) queda por debajo: unos pocos montos muy bajos lo arrastran.",
                        valor=_fmt(media)))
        reparto.append(texto)

    return {"estado": estado, "titular": titular, "texto": " ".join(frases[:2]), "cifras": cifras[:6],
            "ingresos": ingresos, "margen_meses": margen_meses, "lectura_ingresos": lectura_ing, "por_dim": por_dim,
            "concentracion": conc, "reparto": reparto, "acciones": acciones[:5], "columnas": col, "mes": mes_txt,
            "frases": frases, "margen": margen_b}
