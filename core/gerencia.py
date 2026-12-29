"""Lectura gerencial: por qué se movió el número, con qué palanca y qué atacar.

Los hallazgos de `core/diagnostics.py` dicen QUIÉN va mal. Un gerente de
ventas o un jefe de mercado necesita además otras tres respuestas antes de
mover a su equipo:

1. **Causa**: de dónde salió el cambio del total. No basta con "Barranquilla
   cayó"; hay que ver si la mejor explicación está en la región, en el canal
   o en el asesor, y bajar un nivel más ("en Barranquilla, sobre todo el
   canal Tienda"). Se prueban todas las columnas que sirven para agrupar y se
   queda la que concentra el movimiento en menos nombres: esa es la que
   señala dónde actuar.
2. **Palanca**: si el cambio vino de hacer menos operaciones (volumen:
   cobertura, visitas, disponibilidad) o de que cada operación valiera menos
   (ticket: precio, descuento, mezcla). Las acciones son distintas; confundir
   una con otra hace que el plan no mueva el número.
3. **Qué atacar**: las oportunidades con su cifra —recuperar lo perdido,
   cerrar la brecha de meta, nivelar a los rezagados— ordenadas por lo que
   valen. Lo que vale más va primero, no lo que suena más grave.

Todo sale del archivo, sin supuestos de negocio. Si algo no se puede
afirmar con los datos (métrica que no se suma, un solo mes, filas ya
agregadas donde el conteo no significa operaciones), esa parte se omite en
vez de inventarse.
"""
from __future__ import annotations

from .gramatica import etiqueta_columna, singular

from typing import Optional

import pandas as pd

from .idioma import idioma, pct as porcentaje, t, tn
from .diagnostics import (METRICA_CONTEO, PEOR_SI_SUBE, _aditiva, _conc, _etiqueta, _fmt, _lista, _mes,
                          _periodo_parcial, _semantica, dimensiones_candidatas)

# Una dimensión con más valores que esto no sirve para nombrar la causa
# principal: "la caída está en 400 puntos" no orienta a nadie. Sí sirve
# para el segundo nivel, donde ya se está dentro de un solo segmento.
_MAX_VALORES_CAUSA = 60
_MAX_VALORES_DETALLE = 400
# Por debajo de este cambio (en %) el total se considera estable y no se
# busca "causa" de nada: se habla de oportunidades.
_UMBRAL_CAMBIO = 1.0


def _metrica(df: pd.DataFrame, schema: dict, dashboard: dict | None, metrica=None):
    """La misma métrica que el resto del panel: la elegida por el usuario, la
    principal del dashboard o, si no hay números, contar registros."""
    metricas = [c for c in (schema.get("semantic", {}).get("metrics") or schema.get("metrics", [])) if c in df.columns]
    for candidata in (metrica, schema.get("metrica_preferida"), (dashboard or {}).get("primary_metric")):
        if candidata in metricas:
            return candidata
    neutras = [m for m in metricas if not PEOR_SI_SUBE.search(str(m))]
    prioridad = ["revenue", "profit", "quantity", "cost", "price"]
    sem = _semantica(schema)
    elegida = next((m for p in prioridad for m in neutras if sem.get(m) == p), neutras[0] if neutras else None)
    return elegida


def _columna_unidades(df: pd.DataFrame, schema: dict, metrica) -> Optional[str]:
    """Una columna de cantidad (unidades, operaciones) distinta de la métrica.

    Si existe, el volumen se mide con ella y el ticket es valor por unidad
    (precio medio). Si no, se usan los registros como operaciones."""
    sem = _semantica(schema)
    if sem.get(metrica) not in {"revenue", "profit"}:
        return None
    for c in schema.get("metrics", []):
        if c != metrica and c in df.columns and sem.get(c) == "quantity":
            return c
    return None


def _meses(df: pd.DataFrame, columna_fecha: str) -> pd.Series:
    return pd.to_datetime(df[columna_fecha], errors="coerce").dt.to_period("M")


def _elegir_meses(df, columna_fecha, metrica) -> Optional[tuple]:
    """Los dos meses que se comparan: los dos últimos con datos, o los dos
    anteriores si el último está a medias (si no, todo parecería caer)."""
    periodos = _meses(df, columna_fecha)
    con_dato = periodos[pd.to_numeric(df[metrica], errors="coerce").notna()].dropna()
    disponibles = sorted(con_dato.unique())
    if len(disponibles) < 2:
        return None
    parcial = _periodo_parcial(df, columna_fecha)
    if parcial and len(disponibles) >= 3:
        return disponibles[-3], disponibles[-2], True
    return disponibles[-2], disponibles[-1], False


def _suma_por(df, col, metrica, mascara) -> pd.Series:
    x = df.loc[mascara & df[col].notna(), [col, metrica]].copy()
    x[col] = x[col].astype(str).str.strip()
    x = x[x[col].ne("") & ~x[col].str.lower().isin(("nan", "<na>"))]
    return pd.to_numeric(x[metrica], errors="coerce").groupby(x[col]).sum()


def _movimiento(df, col, metrica, en_a, en_b) -> pd.DataFrame:
    """Valor de cada segmento en los dos meses y su diferencia."""
    a = _suma_por(df, col, metrica, en_a)
    b = _suma_por(df, col, metrica, en_b)
    tabla = pd.DataFrame({"antes": a, "ahora": b}).fillna(0.0)
    tabla["delta"] = tabla["ahora"] - tabla["antes"]
    return tabla


def _mejor_dimension(df, candidatas, metrica, en_a, en_b, delta_total, max_valores) -> Optional[tuple]:
    """La columna que concentra el movimiento en menos nombres.

    Para cada columna se mira qué parte del movimiento en la dirección del
    total explican sus dos mayores segmentos, y se compara contra lo que
    explicarían si todo estuviera repartido parejo (2 de N). La que más se
    despega de ese reparto parejo es la que mejor señala dónde actuar: con 4
    canales, que 2 expliquen el 60% no dice nada; con 30 asesores, sí.
    """
    signo = 1 if delta_total >= 0 else -1
    mejor = None
    for orden, col in enumerate(candidatas):
        if col not in df.columns:
            continue
        distintos = df.loc[en_a | en_b, col].nunique(dropna=True)
        if distintos < 2 or distintos > max_valores:
            continue
        mov = _movimiento(df, col, metrica, en_a, en_b)
        mismo_sentido = mov["delta"][mov["delta"] * signo > 0].abs().sort_values(ascending=False)
        bruto = float(mismo_sentido.sum())
        if bruto <= 0 or len(mov) < 2:
            continue
        cubre = float(mismo_sentido.head(2).sum()) / bruto
        puntaje = cubre - min(2, len(mov)) / len(mov)
        # A igual puntaje gana la columna más accionable (ya vienen en ese orden).
        clave = (round(puntaje, 3), -orden)
        if mejor is None or clave > mejor[0]:
            mejor = (clave, col, mov)
    if mejor is None:
        return None
    return mejor[1], mejor[2]


def _causas(df, schema, metrica, en_a, en_b, delta_total) -> Optional[dict]:
    candidatas = dimensiones_candidatas(df, schema, metrica)
    if not candidatas:
        return None
    elegida = _mejor_dimension(df, candidatas, metrica, en_a, en_b, delta_total, _MAX_VALORES_CAUSA)
    if not elegida:
        return None
    dim, mov = elegida
    signo = 1 if delta_total >= 0 else -1
    principales = mov[mov["delta"] * signo > 0].sort_values("delta", ascending=signo < 0).head(3)
    if principales.empty:
        return None
    nodos = []
    for nombre, fila in principales.iterrows():
        nodo = {
            "nombre": str(nombre), "delta": float(fila["delta"]), "antes": float(fila["antes"]),
            "ahora": float(fila["ahora"]),
            "pct": float(fila["delta"] / fila["antes"] * 100) if fila["antes"] else None,
            "peso": float(fila["delta"] / delta_total * 100) if delta_total else None,
            "detalle": None,
        }
        # Segundo nivel: dentro de este segmento, ¿dónde está el movimiento?
        dentro = df[dim].astype(str).str.strip().eq(str(nombre))
        otras = [c for c in candidatas if c != dim]
        sub = _mejor_dimension(df, otras, metrica, en_a & dentro, en_b & dentro, nodo["delta"], _MAX_VALORES_DETALLE)
        if sub:
            dim2, mov2 = sub
            top2 = mov2[mov2["delta"] * signo > 0].sort_values("delta", ascending=signo < 0).head(2)
            if not top2.empty and nodo["delta"]:
                nodo["detalle"] = {
                    "dimension": str(dim2),
                    "etiqueta": _etiqueta(schema, dim2),
                    "segmentos": [{"nombre": str(n), "delta": float(f["delta"]),
                                   "peso": float(f["delta"] / nodo["delta"] * 100)} for n, f in top2.iterrows()],
                }
        nodos.append(nodo)
    # Lo que se movió en sentido contrario y amortiguó (o frenó) el cambio.
    contrarios = mov[mov["delta"] * signo < 0].sort_values("delta", ascending=signo > 0).head(2)
    compensaron = [{"nombre": str(n), "delta": float(f["delta"])} for n, f in contrarios.iterrows()]
    explicado = sum(n["delta"] for n in nodos) / delta_total * 100 if delta_total else None
    return {"dimension": str(dim), "etiqueta": _etiqueta(schema, dim), "nodos": nodos,
            "compensaron": compensaron, "explicado": explicado, "segmentos": int(len(mov))}


def _palanca(df, schema, metrica, en_a, en_b, total_a, total_b, unidades_col=None) -> Optional[dict]:
    """¿El cambio vino del volumen o del valor por operación?

    total = operaciones × ticket, así que el cambio se separa en
    (Δoperaciones × ticket anterior) + (operaciones actuales × Δticket).
    Sin una columna de unidades se cuentan registros, pero solo si las filas
    son transacciones: cuando el archivo trae una fila fija por asesor y mes,
    el conteo no mide operaciones y la separación no significaría nada.
    """
    if metrica == METRICA_CONTEO:
        return None
    if unidades_col:
        ops_a = float(pd.to_numeric(df.loc[en_a, unidades_col], errors="coerce").sum())
        ops_b = float(pd.to_numeric(df.loc[en_b, unidades_col], errors="coerce").sum())
        unidad = etiqueta_columna(unidades_col)
        ticket_nombre = t("precio medio por {unidad}", unidad=singular(unidades_col))
    else:
        # Contar filas solo mide operaciones si las filas son transacciones
        # (ver core/metas.filas_son_operaciones): si el archivo ya viene
        # resumido, el conteo no dice nada del volumen y se calla.
        from .metas import filas_son_operaciones
        if not filas_son_operaciones(df, schema, metrica, en_b):
            return None
        ops_a, ops_b = float(en_a.sum()), float(en_b.sum())
        unidad, ticket_nombre = t("registros"), t("valor por registro")
    if ops_a <= 0 or ops_b <= 0:
        return None
    ticket_a, ticket_b = total_a / ops_a, total_b / ops_b
    efecto_volumen = (ops_b - ops_a) * ticket_a
    efecto_ticket = ops_b * (ticket_b - ticket_a)
    delta = total_b - total_a
    if not delta:
        return None
    ops_pct = (ops_b - ops_a) / ops_a * 100
    ticket_pct = (ticket_b - ticket_a) / abs(ticket_a) * 100 if ticket_a else 0.0
    peso_vol = abs(efecto_volumen) / (abs(efecto_volumen) + abs(efecto_ticket) or 1)
    if peso_vol >= 0.65:
        dominante = "volumen"
    elif peso_vol <= 0.35:
        dominante = "ticket"
    else:
        dominante = "ambos"
    return {"unidad": unidad, "ticket_nombre": ticket_nombre, "operaciones_a": ops_a, "operaciones_b": ops_b,
            "ops_pct": ops_pct, "ticket_a": ticket_a, "ticket_b": ticket_b, "ticket_pct": ticket_pct,
            "efecto_volumen": efecto_volumen, "efecto_ticket": efecto_ticket, "dominante": dominante}


def _texto_palanca(p: dict, subio: bool) -> tuple[str, str]:
    """La palanca en una frase y la acción que le corresponde."""
    ops = t("{cambio} en {metrica}", cambio=f"{p['ops_pct']:+.1f}%", metrica=p["unidad"])
    tic = t("{cambio} en {metrica}", cambio=f"{p['ticket_pct']:+.1f}%", metrica=p["ticket_nombre"])
    if p["dominante"] == "volumen":
        texto = t("El movimiento vino del volumen ({volumen}); el {metrica} casi no cambió ({cambio}).",
                  volumen=ops, metrica=p["ticket_nombre"], cambio=f"{p['ticket_pct']:+.1f}%")
        accion = t(("Es un tema de actividad comercial: cobertura, visitas, prospección y disponibilidad de "
            "producto.")
                   if not subio else
                   "Sostener la actividad que trajo más volumen y revisar que no se haya comprado con descuento.")
    elif p["dominante"] == "ticket":
        texto = t("El movimiento vino del {metrica} ({ticket}); el volumen se movió poco ({cambio}).",
                  metrica=p["ticket_nombre"], ticket=tic, cambio=f"{p['ops_pct']:+.1f}%")
        accion = t(("Es un tema de precio y mezcla: revisar descuentos, promociones y qué productos se están"
            " vendiendo.")
                   if not subio else
                   "Identificar qué subió el valor por operación (precio, mezcla, venta cruzada) y replicarlo.")
    else:
        texto = t("El movimiento combina volumen ({volumen}) y valor por operación ({ticket}).",
                  volumen=ops, ticket=tic)
        accion = t("Atacar las dos cosas: la actividad comercial y la política de precio y descuentos."
                   if not subio else "Las dos palancas empujaron: documentar qué cambió en actividad y en precio.")
    return texto, accion


def accion_oportunidad(clave, mes=None, referente=None):
    """Redacta la acción de una oportunidad a partir de su código y sus datos."""
    if clave == "recuperar" and mes:
        periodo = pd.Period(mes, "M")
        if pd.notna(periodo):
            return t("Revisar con cada uno qué cambió en {mes} (clientes perdidos, visitas, precio, disponibilidad) "
                     "y fijar una meta de recuperación.", mes=_mes(periodo.to_timestamp()))
    if clave == "meta":
        return t("Empezar por quienes más faltante acumulan: revisar si la meta era alcanzable y acordar un "
                 "plan semanal de cierre, tomando como referencia lo que hace {referente}.", referente=referente)
    if clave == "nivelar":
        return t("Emparejar a cada rezagado con alguien que esté por encima de la mediana y copiar una "
                 "práctica concreta (ruta, argumento, surtido).")
    return ""


def _oportunidades(df, schema, metrica, dim_causa, en_b, mov_causa, mes_a, mes_b, periodo_b=None) -> list[dict]:
    """Lo que vale la pena atacar, con su cifra, del mayor valor al menor."""

    salida = []
    total_b = float(pd.to_numeric(df.loc[en_b, metrica], errors="coerce").sum())

    # 1. Recuperar lo que se perdió frente al mes anterior.
    if mov_causa is not None:
        caidas = mov_causa[mov_causa["delta"] < 0].sort_values("delta")
        if not caidas.empty:
            top = caidas.head(3)
            monto = float(-top["delta"].sum())
            datos_accion = {"clave": "recuperar", "mes": str(periodo_b) if periodo_b is not None else None}
            salida.append(
                {
                    "clave": "recuperar",
                    "titulo": t("Recuperar lo perdido"),
                    "monto": monto,
                    "quienes": [
                        {
                            "nombre": str(n),
                            "monto": float(-f["delta"]),
                            "detalle": t(
                                "de {inicio} a {fin}",
                                inicio=_fmt(f['antes']),
                                fin=_fmt(f['ahora']),
                            ),
                        }
                        for n, f in top.iterrows()
                    ],
                    "texto": tn(
                        len(top),
                        (
                            "{nombres} perdió {monto} entre {anterior} y {actual}. Volver a su nivel de {anterior} "
                            "devuelve esa cifra."
                        ),
                        (
                            "{nombres} perdieron {monto} entre {anterior} y {actual}. Volver a su nivel de "
                            "{anterior} devuelve esa cifra."
                        ),
                        nombres=_lista(top.index),
                        monto=_fmt(monto),
                        anterior=mes_a,
                        actual=mes_b,
                    ),
                    "datos_accion": datos_accion,
                    "accion": accion_oportunidad(**datos_accion),
                    "medir": t(
                        "Que {nombre} vuelva a {valor} el próximo mes.",
                        nombre=top.index[0],
                        valor=_fmt(top.iloc[0]["antes"]),
                    ),
                    "dimension": dim_causa,
                }
            )

    # 2. Cerrar la brecha de meta del último mes. La meta sale de core/contexto: el archivo
    # de metas aparte o la columna tomada una vez por elemento y mes (sumarla fila a fila
    # multiplicaba la meta de quien tiene más filas).
    from .contexto import metas_de, real_y_meta
    dim_meta = dim_causa or next(iter(dimensiones_candidatas(df, schema, metrica)), None)
    rm = None
    if metrica != METRICA_CONTEO and periodo_b is not None:
        tabla_metas, _origen = metas_de(df, schema, metrica)
        if tabla_metas is not None:
            # La meta puede estar fijada a otro nivel (por asesor, no por región): se usa la
            # dimensión del cambio si la meta la trae y, si no, la primera que la meta sí trae.
            candidatas = [dim_meta] + [c for c in dimensiones_candidatas(df, schema, metrica) if c != dim_meta]
            for d in candidatas:
                if d and d in tabla_metas.columns:
                    rm = real_y_meta(df, schema, metrica, d, meses=[periodo_b])
                    if rm is not None:
                        dim_meta = d
                        break
    if rm is not None:
        g = pd.DataFrame({"v": rm["real"], "m": rm["meta"]})
        g["brecha"] = g["m"] - g["v"]
        cumpl = g["v"] / g["m"]
        debajo = g[g["brecha"] > 0].sort_values("brecha", ascending=False)
        if not debajo.empty:
            monto = float(debajo["brecha"].sum())
            top = debajo.head(3)
            referente = str(cumpl.idxmax())
            salida.append(
                {
                    "clave": "meta",  # idioma: no
                    "titulo": t("Cerrar la brecha de meta"),
                    "monto": monto,
                    "metas": {str(n): float(f["m"]) for n, f in g.iterrows()},
                    # El referente es quien mejor cumple SU meta, no el que más vende.
                    "lider": referente,
                    "lider_cumpl": float(cumpl.max()),
                    "quienes": [
                        {
                            "nombre": str(n),
                            "monto": float(f["brecha"]),
                            "detalle": t("{parte}% de su meta", parte=f"{f['v'] / f['m'] * 100:.0f}"),
                        }
                        for n, f in top.iterrows()
                    ],
                    "texto": tn(
                        len(debajo),
                        "En {mes}, {n} de {total} quedó por debajo de su meta.",
                        "En {mes}, {n} de {total} quedaron por debajo de su meta.",
                        mes=mes_b,
                        total=len(g),
                    )
                    + tn(
                        len(top),
                        " Faltaron {monto}; {nombres} concentra {parte} de ese faltante.",
                        " Faltaron {monto}; {nombres} concentran {parte} de ese faltante.",
                        monto=_fmt(monto),
                        nombres=_lista(top.index),
                        parte=f"{float(top['brecha'].sum()) / monto * 100:.0f}%",
                    )
                    + t(
                        " Quien mejor cumplió la suya fue {referente} ({cumplimiento}).",
                        referente=referente,
                        cumplimiento=f"{cumpl.max() * 100:.0f}%",
                    ),
                    "datos_accion": {"clave": "meta", "referente": referente},  # idioma: no
                    "accion": accion_oportunidad("meta", referente=referente),  # idioma: no
                    "medir": t("Que {nombre} llegue al 100% de su meta el próximo mes.", nombre=top.index[0]),
                    "dimension": dim_meta,
                }
            )

    # 3. Nivelar a los rezagados hasta la mediana del grupo (último mes).
    # Con meta, el rezago se mide contra la meta de cada uno (la brecha de arriba): la mediana
    # de volumen pondría como «rezagado» a un territorio chico que sí cumple la suya.
    dim_niv = dim_causa or dim_meta
    if dim_niv and rm is None:
        g = _suma_por(df, dim_niv, metrica, en_b)
        g = g[g > 0]
        if len(g) >= 4:
            mediana = float(g.median())
            debajo = g[g < mediana].sort_values()
            brecha = (mediana - debajo)
            # Llevar a TODOS a la mediana es optimista; se promete la mitad del
            # camino, que es lo que un plan de un mes puede mover.
            monto = float(brecha.sum()) * 0.5
            if monto > total_b * 0.01:
                top = brecha.sort_values(ascending=False).head(3)
                salida.append(
                    {
                        "clave": "nivelar",
                        "titulo": t("Subir a los rezagados"),
                        "monto": monto,
                        "referencia": mediana,
                        "lider": str(g.idxmax()),
                        "quienes": [
                            {
                                "nombre": str(n),
                                "monto": float(v) * 0.5,
                                "detalle": t(
                                    "{valor} frente a una mediana de {mediana}",
                                    valor=_fmt(g[n]),
                                    mediana=_fmt(mediana),
                                ),
                            }
                            for n, v in top.items()
                        ],
                        "texto": tn(
                            len(debajo),
                            "{n} de {total} está por debajo de la mediana del grupo ({mediana}) en {mes}. "
                            "Si recorren la mitad de esa distancia, suman {monto} al mes.",
                            "{n} de {total} están por debajo de la mediana del grupo ({mediana}) en {mes}. "
                            "Si recorren la mitad de esa distancia, suman {monto} al mes.",
                            total=len(g),
                            mediana=_fmt(mediana),
                            mes=mes_b,
                            monto=_fmt(monto),
                        ),
                        "datos_accion": {"clave": "nivelar"},
                        "accion": accion_oportunidad("nivelar"),
                        "medir": t(
                            "Que la mitad de los {cantidad} rezagados supere la mediana en dos meses.",
                            cantidad=len(debajo),
                        ),
                        "dimension": dim_niv,
                    }
                )

    for o in salida:
        o["pct_total"] = o["monto"] / total_b * 100 if total_b else None
    salida.sort(key=lambda o: o["monto"], reverse=True)
    return salida


def _casos(trabajo, schema, metrica, periodos, mes_a, mes_b, en_b, o, unidades_col) -> list[dict]:
    """Los casos de una oportunidad con su meta calculada (ver core/metas)."""
    from . import metas
    dim = o.get("dimension")
    if not dim or dim not in trabajo.columns:
        return []
    tabla = metas.historia(trabajo, dim, metrica, periodos, mes_b)
    if tabla is None or len(tabla) < 2:
        return []
    usar_filas = (not unidades_col) and metas.filas_son_operaciones(trabajo, schema, metrica, en_b)
    segmento = trabajo[dim].astype(str).str.strip()
    salida = []
    for q in o.get("quienes") or []:
        nombre = q["nombre"]
        if nombre not in tabla.columns:
            continue
        serie = tabla[nombre]
        actual = float(serie.iloc[-1])
        if o["clave"] == "recuperar":
            base = float(serie.iloc[:-1].tail(metas.VENTANA_BASE).mean()) if len(serie) > 1 else actual
            objetivo, referencia = base, t(
                "su promedio de los últimos {cantidad} meses",
                cantidad=min(metas.VENTANA_BASE, len(serie) - 1),
            )
            if objetivo <= actual:
                objetivo, referencia = float(serie.iloc[-2]), t(
                    "su nivel de {mes}",
                    mes=_mes(mes_a.to_timestamp()),
                )
        elif o["clave"] == "meta" and nombre in (o.get("metas") or {}):
            objetivo, referencia = o["metas"][nombre], t("su meta")
        elif o["clave"] == "nivelar" and o.get("referencia") is not None:
            objetivo = actual + 0.5 * (float(o["referencia"]) - actual)
            referencia = t("la mitad del camino a la mediana ({mediana})", mediana=_fmt(o['referencia']))
        else:
            continue
        ticket, unidad = None, "operaciones"
        en_caso = en_b & segmento.eq(nombre)
        valor = float(pd.to_numeric(trabajo.loc[en_caso, metrica], errors="coerce").sum())
        if unidades_col:
            unidades = float(pd.to_numeric(trabajo.loc[en_caso, unidades_col], errors="coerce").sum())
            if unidades > 0:
                ticket, unidad = valor / unidades, str(unidades_col).lower()
        elif usar_filas and en_caso.sum():
            ticket = valor / float(en_caso.sum())
        salida.append(metas.caso(nombre, serie, objetivo, ticket, unidad, referencia))
    return salida


def analisis_gerencial(df: pd.DataFrame, schema: dict, dashboard: dict | None = None, metrica=None) -> Optional[dict]:
    """La lectura completa: titular, causas, palanca y oportunidades.

    Devuelve None cuando el archivo no da para una lectura de este tipo (sin
    fechas, un solo mes o una métrica que no se suma, como un porcentaje o
    un precio: ahí "la parte del total que explica cada uno" no existe).
    """
    if df is None or df.empty:
        return None
    # Lo claramente mal escrito («Santa Martha») cuenta con su nombre correcto (core/organizar.lectura_corregida).
    from .organizar import lectura_corregida
    df = lectura_corregida(df, schema)[0]
    fechas = [c for c in schema.get("dates", []) if c in df.columns]
    if not fechas:
        return None
    trabajo = df
    metrica = _metrica(df, schema, dashboard, metrica)
    if metrica is None:
        trabajo = df.assign(**{METRICA_CONTEO: 1})
        metrica = METRICA_CONTEO
    elif not _aditiva(schema, metrica):
        return None
    meses = _elegir_meses(trabajo, fechas[0], metrica)
    if not meses:
        return None
    mes_a, mes_b, salto_parcial = meses
    periodos = _meses(trabajo, fechas[0])
    en_a, en_b = periodos.eq(mes_a), periodos.eq(mes_b)
    valores = pd.to_numeric(trabajo[metrica], errors="coerce")
    total_a, total_b = float(valores[en_a].sum()), float(valores[en_b].sum())
    delta = total_b - total_a
    pct = delta / abs(total_a) * 100 if total_a else None
    etiqueta = "Registros" if metrica == METRICA_CONTEO else _etiqueta(schema, metrica)
    nombre_a, nombre_b = _mes(mes_a.to_timestamp()), _mes(mes_b.to_timestamp())
    peor_si_sube = bool(PEOR_SI_SUBE.search(str(metrica)))
    se_movio = pct is not None and abs(pct) >= _UMBRAL_CAMBIO

    causas = _causas(trabajo, schema, metrica, en_a, en_b, delta) if se_movio and delta else None
    palanca = None
    if se_movio:
        palanca = _palanca(trabajo, schema, metrica, en_a, en_b, total_a, total_b,
                           _columna_unidades(trabajo, schema, metrica))
    mov_causa = None
    dim_causa = causas["dimension"] if causas else None
    if dim_causa is None:
        dims = [c for c in dimensiones_candidatas(trabajo, schema, metrica)
                if trabajo[c].nunique(dropna=True) <= _MAX_VALORES_CAUSA]
        dim_causa = dims[0] if dims else None
    if dim_causa:
        mov_causa = _movimiento(trabajo, dim_causa, metrica, en_a, en_b)
    oportunidades = _oportunidades(trabajo, schema, metrica, dim_causa, en_b, mov_causa, nombre_a, nombre_b,
                                   periodo_b=mes_b)
    unidades_col = _columna_unidades(trabajo, schema, metrica) if metrica != METRICA_CONTEO else None
    total_b_mes = float(valores[en_b].sum())
    for o in oportunidades:
        try:
            o["casos"] = _casos(trabajo, schema, metrica, periodos, mes_a, mes_b, en_b, o, unidades_col)
        except Exception:
            o["casos"] = []
        # "Recuperar" vale lo que suman las metas de los casos que de verdad
        # hay que intervenir (llevarlos a su nivel habitual), no solo lo que
        # cayeron contra el mes anterior: así la cifra de la oportunidad y la
        # del plan son la misma. Los que están en su variación normal no cuentan.
        if o["clave"] == "recuperar" and o["casos"]:
            accionables = [c for c in o["casos"] if c["brecha"] > 0 and c.get("tipo") != "normal"]
            if accionables:
                o["monto"] = float(sum(c["brecha"] for c in accionables))
                o["pct_total"] = o["monto"] / total_b_mes * 100 if total_b_mes else None
                o["texto"] = tn(len(accionables),
                    "{nombres} cayó por debajo de su nivel habitual en {mes}. "
                    "Devolverlos a su promedio de los últimos meses vale {monto}.",
                    "{nombres} cayeron por debajo de su nivel habitual en {mes}. "
                    "Devolverlos a su promedio de los últimos meses vale {monto}.",
                    nombres=_lista([c["nombre"] for c in accionables]), mes=nombre_b, monto=_fmt(o["monto"]),
                )
    oportunidades.sort(key=lambda o: o["monto"], reverse=True)
    # ¿El cambio del total es real o está dentro de su variación normal?
    from . import metas
    significancia = None
    try:
        por_mes = valores.groupby(periodos).sum()
        por_mes = por_mes[por_mes.index <= mes_b]
        if len(por_mes):
            todos = pd.period_range(por_mes.index.min(), por_mes.index.max(), freq="M")
            significancia = metas.significancia(por_mes.reindex(todos).fillna(0.0))
    except Exception:
        significancia = None

    # ── Titular y lectura en frases de gerente ──
    if pct is None:
        titular = t("{metrica}: {valor} en {mes}.", metrica=etiqueta, valor=_fmt(total_b), mes=nombre_b)
    elif not se_movio:
        titular = t(
            "{metrica} se mantuvo estable en {mes} ({cambio}% frente a {anterior}).",
            metrica=etiqueta,
            mes=nombre_b,
            cambio=f"{pct:+.1f}",
            anterior=nombre_a,
        )
    else:
        plantilla = ("{metrica} subió {cambio} en {mes} frente a {anterior}: {delta}."
                     if delta > 0 else "{metrica} bajó {cambio} en {mes} frente a {anterior}: {delta}.")
        titular = t(
            plantilla,
            metrica=etiqueta,
            cambio=porcentaje(abs(pct), 1).replace(" %", "%").replace(",", "."),
            mes=nombre_b,
            anterior=nombre_a,
            delta=("+" if delta > 0 else "−") + _fmt(abs(delta)),
        )
    frases, frases_resumen = [], []
    if causas and causas["nodos"]:
        n0 = causas["nodos"][0]
        peso = n0.get("peso")
        parte = t(", {parte} del cambio", parte=porcentaje(peso, 0).replace(" %", "%")) if (
            peso is not None and abs(peso) <= 300) else ""
        frase = t("La causa principal está en «{dimension}»: {nombre} ({delta}{parte})",
                  dimension=causas["etiqueta"], nombre=n0["nombre"],
                  delta=("+" if n0["delta"] > 0 else "−") + _fmt(abs(n0["delta"])), parte=parte)
        if n0.get("detalle") and n0["detalle"]["segmentos"]:
            s0 = n0["detalle"]["segmentos"][0]
            grupo = n0["detalle"]["etiqueta"]
            frase += t(", sobre todo en {dimension} {nombre}",
                       dimension=grupo if idioma() == "en" else grupo.lower(), nombre=s0["nombre"])
        frases.append(frase + ".")
        frases_resumen.append(frase + ".")
        if len(causas["nodos"]) > 1:
            otros = causas["nodos"][1:]
            aportes = _lista([f"{n['nombre']} ({'+' if n['delta'] > 0 else '−'}{_fmt(abs(n['delta']))})"
                              for n in otros])
            frases.append(t("Le siguen {nombres}.", nombres=aportes))
        if causas["compensaron"]:
            c0 = causas["compensaron"][0]
            valor = ("+" if c0["delta"] > 0 else "−") + _fmt(abs(c0["delta"]))
            frase = (t("En sentido contrario, {nombre} ({valor}) amortiguó la caída.",
                       nombre=c0["nombre"], valor=valor) if delta < 0 else
                     t("En sentido contrario, {nombre} ({valor}) frenó la subida.",
                       nombre=c0["nombre"], valor=valor))
            frases.append(frase)
    accion_palanca = texto_palanca = None
    if palanca:
        texto_palanca, accion_palanca = _texto_palanca(palanca, subio=(delta > 0) != peor_si_sube)
        frases.append(texto_palanca)
        frases_resumen.append(texto_palanca)
    if oportunidades:
        o = oportunidades[0]
        campos = {"jugada": o["titulo"].lower(), "valor": _fmt(o["monto"])}
        frase = (t("Lo que más vale atacar: {jugada} ({valor}, {parte}% de {mes}).", **campos,
                   parte=f"{o['pct_total']:.0f}", mes=nombre_b) if o.get("pct_total") else
                 t("Lo que más vale atacar: {jugada} ({valor}).", **campos))
        frases.append(frase)
        frases_resumen.append(frase)
    if salto_parcial:
        frase = t("El último mes con datos está incompleto, por eso se compara {mes} contra {anterior}.",
                  mes=nombre_b, anterior=nombre_a)
        frases.append(frase)
        frases_resumen.append(frase)

    return {
        "metrica": metrica, "etiqueta": etiqueta, "mes_a": nombre_a, "mes_b": nombre_b,
        "total_a": total_a, "total_b": total_b, "delta": delta, "pct": pct, "se_movio": se_movio,
        "empeoro": (delta < 0) != peor_si_sube if se_movio else False,
        "parcial": salto_parcial, "titular": titular, "frases": frases, "frases_resumen": frases_resumen,
        "causas": causas, "palanca": palanca, "accion_palanca": accion_palanca, "texto_palanca": texto_palanca,
        "oportunidades": oportunidades, "significancia": significancia,
        "mes_siguiente": metas.mes_siguiente(mes_b),
        "potencial": float(sum(o["monto"] for o in oportunidades[:1])) if oportunidades else 0.0,
    }


# Qué alerta corresponde a qué oportunidad, para decir cuánto vale atenderla.
_ALERTA_OPORTUNIDAD = {
    "caida_por_segmento": "recuperar", "incumplimiento_de_meta": "meta",  # idioma: no
    "rezago_frente_a_la_mediana": "nivelar",
}


def alertas_con_gerencia(alertas: list, g: Optional[dict]) -> list:
    """Las alertas con la lectura de un gerente encima.

    - Si el número empeoró, la primera alerta es por qué: dónde nació el
      cambio (con el segundo nivel) y qué palanca lo movió. Es la que un jefe
      de ventas lee primero; antes la primera alerta nombraba casos sueltos
      sin decir si explicaban el total.
    - Cada alerta que corresponde a una oportunidad dice cuánto vale atenderla.
    """
    if not g:
        return alertas
    salida = [dict(a) for a in (alertas or [])]
    oportunidades = {o["clave"]: o for o in g.get("oportunidades") or []}
    for a in salida:
        o = oportunidades.get(_ALERTA_OPORTUNIDAD.get(a.get("codigo")))
        if o:
            a["impacto"] = o["monto"]
            accion = str(a.get("action") or "").rstrip(".")
            a["action"] = t(
                "{accion}. Vale {valor} al mes.",
                accion=accion,
                valor=_fmt(o['monto']),
            ) if accion else t(
                "Vale {valor} al mes.",
                valor=_fmt(o['monto']),
            )
    causas = g.get("causas") or {}
    if g.get("se_movio") and g.get("empeoro") and causas.get("nodos"):
        n0 = causas["nodos"][0]
        evidencia = []
        for n in causas["nodos"]:
            detalle = t(
                "{parte}% del cambio",
                parte=f"{n['peso']:.0f}",
            ) if n.get("peso") is not None and 0 < abs(n["peso"]) <= 300 else ""
            if n.get("detalle") and n["detalle"]["segmentos"]:
                s0 = n["detalle"]["segmentos"][0]
                detalle += (" · " if detalle else "") + t(
                    "sobre todo {dimension} {nombre}",
                    dimension=n['detalle']['etiqueta'].lower(),
                    nombre=s0['nombre'],
                )
            evidencia.append({"nombre": n["nombre"], "valor": ("+" if n["delta"] > 0 else "-") + _fmt(abs(n["delta"])),
                              "detalle": detalle})
        texto = " ".join([g["titular"]] + [f for f in g.get("frases", [])[:1]])
        accion = g.get("accion_palanca") or (g["oportunidades"][0]["accion"] if g.get("oportunidades") else "")
        titulo = t("Por qué bajó {metrica}" if g["delta"] < 0 else "Por qué subió {metrica}",
                   metrica=g["etiqueta"])
        salida.insert(0, {
            "severity": "Alta", "title": titulo, "text": texto, "codigo": "causa_gerencial",
            "action": accion, "implication": g.get("texto_palanca") or "", "evidence": evidencia,
            "impacto": abs(g["delta"]),
            "target": {"dimension": causas["dimension"], "metric": g["metrica"],
                       "filter_column": causas["dimension"], "filter_value": n0["nombre"],
                       "view": f"{causas['etiqueta']}: {n0['nombre']}"},
        })
    return salida[:6]
