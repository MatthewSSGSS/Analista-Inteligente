import pandas as pd
import numpy as np
from .numeric import numeric_series, safe_sum, safe_mean, safe_median
from .diagnostics import PEOR_SI_SUBE, miles
from .idioma import idioma, mes_corto, mes_largo, mes_y_anio, t

# A partir de cuánta variación se declara mejora o declive. Por debajo hay
# dirección pero no cambio: el veredicto lo dice como "estable con tendencia
# a la baja" en vez de dar por buena una caída que todavía no lo es.
UMBRAL_CAMBIO = 1.0


def _fmt(v):
    if v is None or pd.isna(v):
        return "—"
    v = float(v)
    signo = "-" if v < 0 else ""
    v = abs(v)
    if v >= 1_000_000_000:
        unidad = "B" if idioma() == "en" else " mil M"
        return f"{signo}{v / 1_000_000_000:.1f}{unidad}"
    if v >= 1_000_000:
        return f"{signo}{v / 1_000_000:.1f}M"
    if v >= 1_000:
        return f"{signo}{v / 1_000:.1f}K"
    return signo + miles(v)


def _label(schema, col):
    if idioma() == "en":
        return str(col)
    for x in schema.get('semantic',{}).get('columns',[]):
        if x.get('column') == col:
            return x.get('display_name') or col
    return str(col)


def _semantic(schema):
    return {x.get('column'):x.get('semantic_type') for x in schema.get('semantic',{}).get('columns',[])}


def primary_metric(df, schema):
    metrics=schema.get('semantic',{}).get('metrics') or schema.get('metrics',[])
    sem=_semantic(schema)
    priority=['revenue','profit','quantity','cost','discount','tax','price','percentage','rating','age']
    metrics=[c for c in metrics if c in df.columns]
    if schema.get('metrica_preferida') in metrics:
        return schema['metrica_preferida']  # la que eligió el usuario manda
    if schema.get('metrica_sugerida') in metrics:
        return schema['metrica_sugerida']  # la que trae meta propia (core/profile)
    return sorted(metrics,key=lambda c: priority.index(sem.get(c)) if sem.get(c) in priority else 99)[0] if metrics else None


def _monthly(df, date_col, metric, como='sum'):
    # Se arma columna por columna en vez de con df[[date_col, metric]]: si
    # date_col y metric son LA MISMA columna (o el archivo trae dos columnas
    # con el mismo nombre), ese doble corchete devuelve un DataFrame con la
    # columna repetida, y pd.to_datetime() sobre un DataFrame intenta
    # ensamblar una fecha a partir de los nombres de sus columnas y truena
    # con "cannot assemble with duplicate keys". El origen de esa
    # coincidencia ya se corrigió en core/schema.py (una columna no puede
    # ser fecha y métrica a la vez), pero esto lo deja imposible por
    # construcción: nunca hay dos columnas en juego, solo dos Series.
    if date_col is None or metric is None:
        return None
    if date_col == metric:
        return None
    dates = df[date_col]
    values = df[metric]
    if isinstance(dates, pd.DataFrame): dates = dates.iloc[:, 0]
    if isinstance(values, pd.DataFrame): values = values.iloc[:, 0]
    x = pd.DataFrame({
        '__fecha__': pd.to_datetime(dates, errors='coerce'),
        '__valor__': pd.to_numeric(values, errors='coerce'),
    }).dropna()
    if x.empty: return None
    por_mes = x.set_index('__fecha__')['__valor__'].resample('MS')
    return (por_mes.sum(min_count=1) if como == 'sum' else por_mes.mean()).dropna()  # un mes sin dato no es cero


def veredicto_periodos(datos, meses=None):
    """Redacta el resultado a partir de su variación y puede nombrar el corte."""
    cambio = datos["change"]
    contexto = datos["comparacion"]
    metrica = contexto["metrica"]
    actual = _fmt(datos["current_period"])
    anterior = _fmt(datos["previous"])
    if meses:
        mes, previo = meses
        comparacion = t("{mes} alcanzó {actual}, frente a {anterior} en {previo}.",
                        mes=mes.capitalize(), actual=actual, anterior=anterior, previo=previo)
        lapso = t("en {mes} frente a {previo}", mes=mes, previo=previo)
    else:
        comparacion = t("El último periodo alcanzó {actual}, frente a {anterior} en el periodo anterior.",
                        actual=actual, anterior=anterior)
        lapso = t("frente al periodo anterior")

    campos = {"metrica": metrica, "parte": f"{abs(cambio):.1f}%", "lapso": lapso}
    if abs(cambio) >= UMBRAL_CAMBIO:
        mejora = (cambio > 0) != contexto["menos_es_mejor"]
        if contexto["menos_es_mejor"]:
            titular = (t("{metrica} mejoró: bajó {parte} {lapso}.", **campos) if mejora else
                       t("{metrica} empeoró: subió {parte} {lapso}.", **campos))
        else:
            titular = (t("{metrica} mejoró {parte} {lapso}.", **campos) if mejora else
                       t("{metrica} retrocedió {parte} {lapso}.", **campos))
        return {"status": "positive" if mejora else "negative", "headline": titular,
                "detail": comparacion, "status_label": t("Mejora") if mejora else t("Declive")}

    if cambio == 0:
        rotulo, titular = t(
            "Estable",
        ), t(
            "{metrica} se mantuvo sin variación {lapso}.",
            metrica=metrica,
            lapso=lapso,
        )
    elif cambio > 0:
        rotulo = t("Estable con tendencia al alza")
        titular = t("{metrica} se mantuvo estable, con tendencia al alza.", metrica=metrica)
    else:
        rotulo = t("Estable con tendencia a la baja")
        titular = t("{metrica} se mantuvo estable, con tendencia a la baja.", metrica=metrica)
    detalle = t("La variación {lapso} fue de {parte}, por debajo del {umbral} que se considera un cambio real. {base}",
                lapso=lapso, parte=f"{cambio:+.1f}%", umbral=f"{UMBRAL_CAMBIO:.0f}%", base=comparacion)
    return {"status": "neutral", "headline": titular, "detail": detalle, "status_label": rotulo}


def build_executive(df, schema, insights=None, anomalies=None):
    metric=primary_metric(df,schema)
    sem=_semantic(schema)
    result={'status':'neutral','headline':t("El archivo está listo para análisis."),'detail':t("No hay suficientes datos para construir una lectura ejecutiva comparable."),'positive':[],'watch':[]}
    if metric is None or metric not in df.columns:
        result['headline']=t("El archivo está listo para consulta y exploración.")
        result['detail']=t(("No se detectó una métrica principal suficientemente clara para construir un resumen de "
            "desempeño."))
        return result
    s=pd.to_numeric(df[metric],errors='coerce').dropna()
    additive=sem.get(metric) in {'revenue','profit','cost','quantity','discount','tax'}
    current=safe_sum(s) if additive else safe_mean(s)
    label=_label(schema,metric)
    result['headline']=f"{label}: {_fmt(current)}"
    result['detail'] = t(("Se analizaron {cantidad} registros. El indicador principal se presenta como total sobre"
        " la selección actual.")
                          if additive else
                          ("Se analizaron {cantidad} registros. El indicador principal se presenta como promedio "
                              "sobre la selección actual."),
                          cantidad=miles(len(df)))
    dates=schema.get('dates',[])
    if dates:
        # Un porcentaje no se suma entre registros: ocho jefes al 90% no son
        # un 720%. Antes el veredicto sumaba siempre y decía "alcanzó 667".
        series=_monthly(df,dates[0],metric,'sum' if additive else 'mean')
        if series is not None and len(series)>=2:
            previous=float(series.iloc[-2]) if pd.notna(series.iloc[-2]) else 0.0
            current_period=float(series.iloc[-1]) if pd.notna(series.iloc[-1]) else 0.0
            if np.isfinite(previous) and np.isfinite(current_period) and previous != 0:
                pct=float((current_period-previous)/abs(previous)*100)
                result['change']=pct
                result['previous']=previous; result['current_period']=current_period
                peor_si_sube = bool(PEOR_SI_SUBE.search(str(metric)))
                result["comparacion"] = {"metrica": label, "menos_es_mejor": peor_si_sube}
                result.update(veredicto_periodos(result))
    # El propio veredicto es la primera señal. Antes las señales salían solo
    # de los 4 primeros hallazgos: si la mejora venía en el quinto, el panel
    # decía «Ingresos mejoró 17%» arriba y «No se detectaron mejoras» al lado.
    if result.get('status')=='positive':
        result['positive'].append(result['headline'])
    elif result.get('status')=='negative':
        result['watch'].append(result['headline'])
    result["vigilar_detalle"] = ([{"texto": result["headline"], "codigo": "evolucion_reciente"}]
                                 if result.get("status") == "negative" else [])
    for i in insights or []:
        if i.get("kind") == "positive":
            result["positive"].append(i.get("title") or t("Mejora"))
        elif i.get("kind") == "warning":
            titulo = i.get("title") or t("Revisión")
            result["watch"].append(titulo)
            result["vigilar_detalle"].append({"texto": titulo, "codigo": i.get("codigo")})
    # Los atípicos solo si ningún hallazgo los nombró ya: eran dos avisos
    # seguidos con cifras distintas (los de una columna y los de todas).
    ya_atipicos = any(i.get("codigo") in {"atipicos_con_nombre", "calidad_decisiones"} for i in insights or [])
    if anomalies is not None and len(anomalies) and not ya_atipicos:
        texto = t("{cantidad} valores atípicos requieren revisión", cantidad=miles(len(anomalies)))
        result["watch"].append(texto)
        result["vigilar_detalle"].append({"texto": texto, "codigo": "atipicos"})
    return result


def build_alerts(df, schema, insights=None, anomalies=None):
    """Las alertas son los hallazgos accionables, con su evidencia.

    Antes esta función añadía por su cuenta un aviso de atípicos aunque los
    hallazgos ya trajeran uno: el panel mostraba dos alertas seguidas
    diciendo lo mismo con distinto título ("164 observaciones atípicas" dos
    veces). Ahora solo se agrega si nadie lo dijo antes.
    """
    alerts=[]
    for i in (insights or []):
        kind=i.get('kind','info')
        if kind not in {'warning','positive'}: continue
        alerts.append({'severity':'Alta' if kind=='warning' else 'Oportunidad','codigo':i.get('codigo'),
                       'periodo_incompleto':i.get('periodo_incompleto',False),'title':i.get('title') or t(
                           "Hallazgo",
                       ),'text':i.get('finding',''),'action':i.get('action',''),'implication':i.get('implication',''),'evidence':i.get('evidence') or [],'target':i.get('target',{})})
    ya_dicho = {a.get("codigo") for a in alerts}
    if anomalies is not None and len(anomalies) and not (
        {"atipicos_con_nombre", "errores_de_captura", "calidad_decisiones"} & ya_dicho
    ):
        alerts.append({'severity': 'Alta', 'title': t("Valores que requieren revisión"),
                       'text': t("Se detectaron {cantidad} observaciones atípicas.", cantidad=miles(len(anomalies))),
                       'action': t(
                           "Validar primero las observaciones de mayor impacto antes de tomar decisiones.",
                       ),
                       'evidence': [], 'target': {'view': 'anomalies'}})
    return alerts[:6]


def explain_change(df, schema, metric=None):
    metric=metric or primary_metric(df,schema)
    dates=schema.get('dates',[])
    if metric is None or not dates or metric not in df.columns: return None
    d=dates[0]
    x=df[[d,metric]].copy(); x[d]=pd.to_datetime(x[d],errors='coerce'); x[metric]=pd.to_numeric(x[metric],errors='coerce'); x=x.dropna()
    if x.empty: return None
    x['_period']=x[d].dt.to_period('M').dt.start_time
    periods=sorted(x['_period'].unique())
    if len(periods)<2: return None
    p0,p1=periods[-2],periods[-1]
    sem=_semantic(schema); additive=sem.get(metric) in {'revenue','profit','cost','quantity','discount','tax'}
    total0=x.loc[x['_period']==p0,metric].sum() if additive else x.loc[x['_period']==p0,metric].mean()
    total1=x.loc[x['_period']==p1,metric].sum() if additive else x.loc[x['_period']==p1,metric].mean()
    delta=float(total1-total0)
    pct=float(delta/abs(total0)*100) if total0 else None
    if pct is not None and not np.isfinite(pct):
        pct=None
    dims=schema.get('semantic',{}).get('dimensions') or schema.get('categorical',[])
    factors=[]
    for dim in dims:
        if dim not in df.columns or dim in dates or dim==metric: continue
        z=df[[d,dim,metric]].copy(); z[d]=pd.to_datetime(z[d],errors='coerce'); z[metric]=pd.to_numeric(z[metric],errors='coerce'); z=z.dropna(subset=[d,metric])
        z['_period']=z[d].dt.to_period('M').dt.start_time
        if z[dim].nunique(dropna=True)>40 or z.empty: continue
        if additive:
            a=z[z['_period']==p0].groupby(dim)[metric].sum(); b=z[z['_period']==p1].groupby(dim)[metric].sum()
        else:
            a=z[z['_period']==p0].groupby(dim)[metric].mean(); b=z[z['_period']==p1].groupby(dim)[metric].mean()
        joined=pd.concat([a.rename('before'),b.rename('after')],axis=1).fillna(0); joined['delta']=joined['after']-joined['before']
        joined=joined.sort_values('delta',key=lambda s:s.abs(),ascending=False).head(5)
        if not joined.empty:
            for idx,row in joined.iterrows(): factors.append({'dimension':dim,'label':str(idx),'delta':float(row['delta'])})
        if factors: break
    factors=sorted(factors,key=lambda z:abs(z['delta']),reverse=True)[:5]
    # `additive` y `dimension` salen fuera porque quien dibuje esto necesita
    # saber si los cambios por segmento SUMAN el cambio total. En una
    # métrica que se suma (ingresos, unidades) sí: la cascada cierra exacta.
    # En un promedio o un porcentaje NO —la media de las medias no es la
    # media— y presentarlo como una suma sería afirmar algo falso.
    dimension = factors[0]['dimension'] if factors else None
    return {'metric':metric,'metric_label':_label(schema,metric),'before':float(total0),'after':float(total1),'delta':delta,'pct':pct,'period_before':str(p0)[:10],'period_after':str(p1)[:10],'factors':factors,'additive':bool(additive),'dimension':dimension}


def _tono(pct, peor_si_sube=False):
    """positive / negative / neutral según si el cambio es bueno para el negocio."""
    if pct is None or abs(pct) < 0.05:
        return "neutral"
    return "negative" if (pct > 0) == peor_si_sube else "positive"


def _mes_largo(ts) -> str:
    return f"{mes_largo(ts.month)} {ts.year}"


def _mes_corto(ts) -> str:
    return mes_y_anio(ts)


def indicadores_gerente(df, schema, g, metrica) -> list[dict]:
    """Las cifras que mira un gerente: cómo cerró el último mes, contra el
    mismo mes del año pasado, el acumulado del año, el margen y el ticket.

    Antes la fila de tarjetas decía «Registros visibles», el total de TODO el
    archivo (19 meses sumados), la mediana y el máximo de una fila: datos del
    archivo, no del negocio. Solo se arma con una métrica que se suma y con el
    análisis gerencial (`g`, que ya resolvió qué meses comparar y el mes a
    medias); si no, devuelve lista vacía y la vista usa las tarjetas de siempre.

    Cada indicador: {"etiqueta", "valor", "detalle", "tono"} (texto listo)."""
    from .universal_analysis import semantic_map, ADDITIVE, period_series
    sem = semantic_map(schema)
    if not (g and metrica and g.get("metrica") == metrica and sem.get(metrica) in ADDITIVE
            and g.get("total_b") is not None):
        return []
    etiqueta = _label(schema, metrica)
    peor = bool(PEOR_SI_SUBE.search(str(metrica)))
    salida = [{"etiqueta": f"{etiqueta} · {g['mes_b']}", "valor": _fmt(g["total_b"]),
               "detalle": f"{g['pct']:+.1f}% vs {g['mes_a']}" if g.get("pct") is not None else None,
               "tono": _tono(g.get("pct"), peor), "clave": "mes"}]  # idioma: no
    ps = period_series(df, schema, metrica, "Mes", "Automático")
    if len(ps) >= 2 and not g.get("parcial"):
        ps = ps.assign(period=pd.to_datetime(ps["period"]))
        ultimo = ps.iloc[-1]
        p = pd.Timestamp(ultimo["period"])
        valor = float(ultimo[metrica])
        # Cumplimiento de la meta del mes, si el archivo la trae: es la cifra
        # por la que se mide a un equipo comercial, va justo después del mes.
        from .performance import columna_meta
        meta = columna_meta(df, schema, metrica)
        if meta:
            pm = period_series(df, schema, meta, "Mes", "Suma")
            pm = pm.assign(period=pd.to_datetime(pm["period"])).set_index("period")[meta]
            if p in pm.index and float(pm[p]) > 0:
                objetivo = float(pm[p])
                cumple = valor / objetivo * 100
                falta = objetivo - valor
                salida.append({"etiqueta": t("Cumplimiento de meta · {mes}", mes=g["mes_b"]), "valor": f"{cumple:.0f}%",
                               "detalle": (t("faltan {falta} de {meta}", falta=_fmt(falta), meta=_fmt(objetivo)) if falta > 0
                                           else t("superó la meta por {exceso}", exceso=_fmt(-falta))),
                               "tono": "positive" if cumple >= 100 else "negative" if cumple < 90 else "neutral",
                               "clave": "meta"})  # idioma: no
        # El mismo mes del año pasado: quita la temporada del medio.
        hace_un_anio = ps[ps["period"] == p - pd.DateOffset(years=1)]
        if not hace_un_anio.empty and float(hace_un_anio[metrica].iloc[0]):
            antes = float(hace_un_anio[metrica].iloc[0])
            pct = (valor - antes) / abs(antes) * 100
            periodo = _mes_largo(p - pd.DateOffset(years=1))
            salida.append({"etiqueta": t("Frente a {mes}", mes=periodo), "valor": f"{pct:+.1f}%",
                           "periodo": periodo, "variacion": pct,
                           "detalle": f"{_fmt(valor)} vs {_fmt(antes)}", "tono": _tono(pct, peor), "clave": "anual"})
        # Acumulado del año contra los mismos meses del año anterior (solo si están todos).
        este = ps[(ps["period"].dt.year == p.year) & (ps["period"] <= p)]
        previo = ps[(ps["period"].dt.year == p.year - 1) & (ps["period"].dt.month <= p.month)]
        if len(este) >= 2 and len(previo) == len(este) and float(previo[metrica].sum()):
            acum, acum_prev = float(este[metrica].sum()), float(previo[metrica].sum())
            pct = (acum - acum_prev) / abs(acum_prev) * 100
            salida.append({"etiqueta": t("Acumulado {anio} ({inicio}–{fin})", anio=p.year,
                                         inicio=mes_corto(1), fin=mes_corto(p.month)), "valor": _fmt(acum),
                           "variacion": pct,
                           "detalle": f"{pct:+.1f}% vs {p.year - 1}", "tono": _tono(pct, peor), "clave": "acumulado"})
        # Margen del último mes, si el archivo trae la utilidad aparte.
        utilidad = next((c for c, t in sem.items() if t == "profit" and c != metrica and c in df.columns), None)
        if utilidad and sem.get(metrica) == "revenue" and valor:
            pu = period_series(df, schema, utilidad, "Mes", "Suma")
            pu = pu.assign(period=pd.to_datetime(pu["period"])).set_index("period")[utilidad]
            if p in pu.index:
                margen = float(pu[p]) / valor * 100
                anterior = ps.iloc[-2]
                p_ant = pd.Timestamp(anterior["period"])
                detalle = None
                if p_ant in pu.index and float(anterior[metrica]):
                    puntos = margen - float(pu[p_ant]) / float(anterior[metrica]) * 100
                    detalle = f"{puntos:+.1f} pts vs {_mes_corto(p_ant)}"
                salida.append({"etiqueta": t("Margen ({metrica}) · {mes}", metrica=_label(schema, utilidad), mes=g["mes_b"]),
                               "valor": f"{margen:.1f}%", "detalle": detalle, "tono": "neutral", "clave": "margen"})
    # Volumen y ticket: dos problemas distintos que se atacan distinto.
    pal = g.get("palanca")
    if pal and pal.get("ticket_b"):
        salida.append({"etiqueta": f"{str(pal['ticket_nombre']).capitalize()} · {g['mes_b']}", "valor": _fmt(pal["ticket_b"]),
                       "detalle": f"{pal['ticket_pct']:+.1f}% · {pal['unidad']} {pal['ops_pct']:+.1f}%",
                       "tono": _tono(pal["ticket_pct"]), "clave": "ticket"})
    return salida
