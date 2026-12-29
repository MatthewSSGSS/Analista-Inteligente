"""Reparto de la meta del próximo mes por potencial individual, sin Streamlit."""
from __future__ import annotations

import calendar
import numpy as np
import pandas as pd

from .numeric import numeric_valid
from .sin_cruce import sin_actor
from .idioma import idioma, mes_y_anio, pct, t, unir_lista

_PESOS = {"historia": 0.60, "tendencia": 0.25, "clientes": 0.15}


def _mes_texto(mes):
    return mes_y_anio(mes, largo=True)


def _fmt(valor):
    from .diagnostics import _fmt as formatear
    return formatear(float(valor or 0))


def _tabla_metas(df, schema, metrica, dim, metas):
    if metas is not None:
        return metas
    from .contexto import metas_de
    tabla, _origen = metas_de(df, schema, metrica)
    return tabla


def metas_consolidadas(workbook, metrica, dim, filtros=None) -> pd.DataFrame | None:
    """Metas crudas del consolidado, incluidas las de meses sin ventas todavía."""
    res = (workbook or {}).get("consolidado") or {}
    candidatas = [s for s in (res.get("metas") or []) if s.get("metrica") == metrica]
    exactas = [s for s in candidatas if s.get("claves") == [dim]]
    for serie in exactas + candidatas:
        tabla = serie.get("metas")
        if isinstance(tabla, pd.DataFrame) and dim in tabla.columns:
            copia = tabla.copy()
            if filtros:
                from .como_vamos import recortar_metas
                recortada, sin = recortar_metas(copia, filtros)
                if sin:
                    return None
                copia = recortada
            return copia
    return None


def sugerir(df, schema, metrica=None, dim=None, metas=None, total=None, crecimiento=None, pesos=None) -> dict | None:
    """Propone metas proporcionales a historia, tendencia y clientes activos."""
    if df is None or df.empty:
        return None
    schema = schema or {}
    from .explorador import columna_fecha
    from .como_vamos import dimension_sugerida
    from .resumen_dia import metrica_principal
    fecha = columna_fecha(df, schema)
    metrica = metrica or metrica_principal(df, schema, {})
    if not fecha or not metrica or fecha not in df or metrica not in df:
        return None
    x = sin_actor(df)
    dim = dim or dimension_sugerida(x, schema, metas)
    if not dim or dim not in x:
        return None
    f = pd.to_datetime(x[fecha], errors="coerce")
    valor = numeric_valid(x[metrica]).fillna(0.0).astype(float)
    meses = f.dt.to_period("M")
    if meses.dropna().empty:
        return None
    ultimo = meses.max()
    fechas = f[meses.eq(ultimo)].dropna()
    parcial = not fechas.empty and fechas.max().day < fechas.max().days_in_month
    objetivo = ultimo + 1
    c = x[dim].astype("string").str.strip()
    validos = c.notna() & c.ne("") & c.str.casefold().ne("(sin cruce)") & c.str.casefold().ne("<na>")
    x = x.loc[validos].copy()
    c = c.loc[validos].astype(str)
    valor = valor.loc[validos]
    meses = meses.loc[validos]
    f = f.loc[validos]
    nombres = pd.Index(pd.unique(c))
    tabla_meta = _tabla_metas(x, schema, metrica, dim, metas)
    if tabla_meta is not None and len(tabla_meta) and dim in tabla_meta.columns:
        con_meta = tabla_meta[dim].dropna().astype(str).str.strip()
        con_meta = con_meta[con_meta.ne("") & con_meta.str.casefold().ne("(sin cruce)")]
        nombres = nombres.append(pd.Index(pd.unique(con_meta))).unique()
    if len(nombres) == 0:
        return None
    actual_mes = ultimo - 1 if parcial else ultimo
    if parcial:
        dia = fechas.max().day
        dias_mes = ultimo.days_in_month
        if dia > dias_mes / 2:
            actual_mes = ultimo
    # El período parcial se incorpora como cierre proyectado solo después de mitad de mes.
    completos = sorted(m for m in meses.dropna().unique() if m < ultimo or (m == ultimo and actual_mes == ultimo))
    seleccion = completos[-3:]
    ventas_mes = valor.groupby([c, meses], sort=False).sum().unstack(fill_value=0.0)
    ventas_mes = ventas_mes.reindex(index=nombres, columns=sorted(ventas_mes.columns), fill_value=0.0)
    historia = (ventas_mes.reindex(columns=seleccion, fill_value=0.0).mean(axis=1)
                if seleccion else pd.Series(0.0, index=nombres))
    cierre_curso = pd.Series(0.0, index=nombres)
    if parcial and actual_mes == ultimo:
        dia = int(f[meses.eq(ultimo)].dt.day.max())
        cierre = ventas_mes[ultimo] * ultimo.days_in_month / max(dia, 1)
        try:
            from .como_vamos import como_vamos
            avance = como_vamos(x, fecha, metrica, metas, dim)
            por_dim = avance.get("por_dim") if avance else None
            if por_dim is not None and "proyeccion" in por_dim:
                cierre_cv = por_dim.set_index("nombre")["proyeccion"]
                cierre = cierre_cv.reindex(nombres).combine_first(cierre)
        except (KeyError, ValueError, TypeError):
            pass
        cierre_curso = cierre.reindex(nombres).fillna(0.0).astype(float)
        historia = ventas_mes.reindex(columns=[m for m in seleccion if m < ultimo], fill_value=0.0).sum(axis=1)
        nprev = sum(m < ultimo for m in seleccion)
        if nprev:
            historia = (historia + cierre) / (nprev + 1)
        else:
            historia = cierre
    historia = historia.reindex(nombres).fillna(0.0).astype(float)
    # Estacionalidad grupal: mismo mes del año pasado sobre sus tres meses anteriores.
    estacional = 1.0
    anio_obj = objetivo - 12
    prev = [anio_obj - i for i in (3, 2, 1)]
    if anio_obj in ventas_mes.columns and all(m in ventas_mes.columns for m in prev):
        base = float(ventas_mes[prev].to_numpy().sum()) / 3
        grupo_obj = float(ventas_mes[anio_obj].sum())
        if base > 0:
            estacional = float(np.clip(grupo_obj / base, 0.7, 1.4))
    historia_real = historia.copy()
    historia = historia * estacional
    previos = [m for m in sorted(ventas_mes.columns) if m in completos
               and (m < ultimo if parcial else m <= actual_mes)]
    tendencia = pd.Series(0.0, index=nombres)
    hay_tendencia = len(previos) >= 6
    if hay_tendencia:
        ant, ult = previos[-6:-3], previos[-3:]
        a = ventas_mes.reindex(columns=ant, fill_value=0.0).sum(axis=1) / 3
        b = ventas_mes.reindex(columns=ult, fill_value=0.0).sum(axis=1) / 3
        tendencia = ((b / a.replace(0, np.nan) - 1).replace([np.inf, -np.inf], np.nan)
                     .fillna(0.0).clip(-0.30, 0.30))
    # Clientes activos: clientes distintos que compraron en el último mes observado/proyectado.
    activos = None
    try:
        from .clientes import columna_cliente, columna_responsable
        cliente = columna_cliente(x, schema)
        responsable = columna_responsable(x, schema, cliente) if cliente else None
        if cliente and responsable and dim in x.columns:
            corte_mes = ultimo if actual_mes == ultimo else actual_mes
            clientes_mes = x.loc[meses.eq(corte_mes) & valor.gt(0)]
            activos = clientes_mes.groupby(c.loc[clientes_mes.index])[cliente].nunique().reindex(nombres) \
                .fillna(0).astype(float)
    except (KeyError, ValueError, TypeError):
        activos = None
    factores = {"historia": historia}
    if hay_tendencia:
        factores["tendencia"] = historia * (1 + tendencia)
    if activos is not None:
        factores["clientes"] = activos
    pesos_usados = dict(_PESOS)
    if pesos:
        pesos_usados.update({k: float(v) for k, v in pesos.items() if k in pesos_usados})
    valid_factor = {k: v for k, v in factores.items() if v.sum() > 0 and v.nunique(dropna=True) > 1}
    if not valid_factor:
        valid_factor = {"historia": pd.Series(1.0, index=nombres)}
    base_pesos = {k: max(0.0, pesos_usados.get(k, 0.0)) for k in valid_factor}
    suma = sum(base_pesos.values())
    if suma <= 0:
        base_pesos = {k: 1.0 for k in valid_factor}
        suma = len(base_pesos)
    usados = {k: v / suma for k, v in base_pesos.items()}
    parte = sum(usados[k] * (factores[k] / factores[k].sum()) for k in usados)
    parte = parte.reindex(nombres).fillna(0.0)
    if not parte.sum():
        parte[:] = 1.0 / len(parte)
    # Metas existentes del objetivo, con la lectura única de contexto.metas_de (ya leída arriba).
    mobjetivo = None
    mactual = pd.Series(np.nan, index=nombres, dtype=float)
    if tabla_meta is not None and len(tabla_meta) and "Meta" in tabla_meta:
        tm = tabla_meta.copy()
        if "_mes" in tm:
            tm["_mes"] = pd.PeriodIndex(tm["_mes"], freq="M")
        elif "Mes" in tm:
            tm["_mes"] = pd.PeriodIndex(tm["Mes"].astype(str), freq="M")
        if dim in tm:
            tm = tm[tm[dim].notna() & tm[dim].astype(str).str.casefold().ne("(sin cruce)")]
            tm["Meta"] = pd.to_numeric(tm["Meta"], errors="coerce")
            if "_mes" in tm:
                objetivo_rows = tm[tm["_mes"].eq(objetivo)]
                if len(objetivo_rows):
                    mobjetivo = objetivo_rows.groupby(tm.loc[objetivo_rows.index, dim].astype(str))["Meta"].sum()
                hist_rows = tm[tm["_mes"].lt(objetivo)]
                if len(hist_rows):
                    ult_meta = hist_rows["_mes"].max()
                    del_mes = hist_rows[hist_rows["_mes"].eq(ult_meta)]
                    mactual = del_mes.groupby(del_mes[dim].astype(str))["Meta"].sum().reindex(nombres)
    actual = mactual.copy()
    if mobjetivo is not None:
        actual = mobjetivo.reindex(nombres).combine_first(actual)
    origen_total = "manual" if total is not None else None
    if total is None and mobjetivo is not None:
        total = float(mobjetivo.sum())
        origen_total = "metas"
    crecimiento = 0.05 if crecimiento is None else float(crecimiento)
    # Sin metas para el mes objetivo pero sí para el último mes: se parte de mantener ese nivel (bajar la meta
    # del equipo es una decisión del gerente, no algo que la propuesta haga sola).
    if total is None and mactual.notna().any():
        total = float(mactual.fillna(0).sum())
        origen_total = "ultima_meta"
    if total is None:
        total = float((historia.clip(lower=0) * (1 + crecimiento)).sum())
        total = float(f"{total:.3g}") if total > 0 else 0.0  # 82.7M, no 82 729 107
        origen_total = "potencial"
    total = max(0.0, float(total or 0.0))
    sugerida = parte * total
    # Quien no tiene ventas con qué medirse (nuevo o sin movimiento) no puede quedar con meta 0: arranca con la
    # mediana del grupo y a los demás se les ajusta en proporción para que el total no cambie.
    sin_base = parte.le(0)
    if sin_base.any() and (~sin_base).any() and total > 0:
        punto_partida = float(sugerida[~sin_base].median())
        resto = total - punto_partida * int(sin_base.sum())
        if resto > 0:
            sugerida[~sin_base] = sugerida[~sin_base] / float(sugerida[~sin_base].sum()) * resto
            sugerida[sin_base] = punto_partida
    # Redondeo a dos cifras significativas; el mayor absorbe la diferencia exacta.
    if total > 0:
        dec = 2 - int(np.floor(np.log10(total)))
        redondeada = sugerida.round(dec)
        mayor = redondeada.idxmax()
        redondeada.loc[mayor] += total - float(redondeada.sum())
        if abs(float(redondeada.sum()) - total) > total * .01:
            redondeada = sugerida.copy()
            redondeada.loc[redondeada.idxmax()] += total - float(redondeada.sum())
    else:
        redondeada = sugerida
    cerrados = [m for m in ventas_mes.columns if m in completos and not (parcial and m == ultimo)]
    mejor_cerrado = ventas_mes.reindex(columns=cerrados, fill_value=0).max(axis=1).reindex(nombres).fillna(0.0)
    mejor = pd.concat([mejor_cerrado, cierre_curso], axis=1).max(axis=1)
    nombres_mes = [m for m in ventas_mes.columns if m in completos]
    mejor_mes = ventas_mes[nombres_mes].idxmax(axis=1).astype(object) if nombres_mes else pd.Series(None, index=nombres)
    salida = []
    for n in nombres:
        h = float(historia_real.get(n, 0.0))
        best = float(mejor.get(n, 0.0))
        sm = float(redondeada.get(n, 0.0))
        ratio = sm / best if best > 0 else np.inf
        realismo = ("sin historia" if best <= 0 else "alcanzable" if ratio <= 1 else
                    "exigente" if ratio <= 1.25 else "improbable")
        camb = sm - float(actual[n]) if pd.notna(actual[n]) else None
        cambio_pct = float(tendencia.get(n, 0.0)) * 100
        frase = t("vendió {ventas} en promedio", ventas=_fmt(h))
        if hay_tendencia:
            frase += t(" y crece {parte}" if cambio_pct >= 0 else " y cae {parte}", parte=pct(abs(cambio_pct), 0))
        mes_best = mejor_mes.get(n)
        cerrado_n, curso_n = float(mejor_cerrado.get(n, 0.0)), float(cierre_curso.get(n, 0.0))
        if cerrado_n > 0:
            frase += t("; su mejor mes cerrado fue {mejor}", mejor=_fmt(cerrado_n))
        if curso_n > cerrado_n:
            frase += t(" y este mes va camino a {actual}", actual=_fmt(curso_n))
        if best <= 0:
            frase = (t("todavía no tiene ventas con qué medir su potencial: arranca con la mediana del grupo (defínela con él)"))
        salida.append({"nombre": str(n), "historia": h, "tendencia": float(tendencia.get(n, 0.0)),
                       "potencial_parte": float(parte.get(n, 0.0)),
                       "meta_actual": float(actual[n]) if pd.notna(actual[n]) else None,
                       "sugerida": sm, "cambio": camb, "mejor_mes": best if best > 0 else None,
                       "realismo": realismo, "por_que": frase,
                       "mes_mejor": str(mes_best) if pd.notna(mes_best) else None})
    salida.sort(key=lambda r: r["sugerida"], reverse=True)
    return {"filas": salida, "dim": dim, "metrica": metrica, "fecha": fecha, "mes_objetivo": str(objetivo),
            "objetivo_txt": _mes_texto(objetivo), "total": total, "pesos": usados, "crecimiento": crecimiento,
            "actual_total": float(actual.fillna(0).sum()), "hay_meta_objetivo": mobjetivo is not None,
            "origen_total": origen_total}


def lectura(s) -> dict:
    """Lectura ejecutiva en texto plano para la plantilla compartida."""
    if not s:
        return {"estado": "alerta", "titular": t(
            "No hay datos para proponer metas",
        ), "texto": "", "cifras": [],
                "que_hacer": []}
    filas = s["filas"]
    imp = [r for r in filas if r["realismo"] == "improbable"]
    alc = sum(r["realismo"] == "alcanzable" for r in filas)
    exi = sum(r["realismo"] == "exigente" for r in filas)
    mes = s["objetivo_txt"].capitalize()
    if imp:
        titular = (t(
            "Para {mes} se reparten {total}: a {fuera} de {cantidad} les toca más de lo que nunca han "
            "vendido.",
            mes=s['objetivo_txt'],
            total=_fmt(s['total']),
            fuera=len(imp),
            cantidad=len(filas),
        ))
    else:
        titular = (t("Para {mes} se reparten {total}: todas las metas son alcanzables con lo que ya han hecho.", mes=s['objetivo_txt'], total=_fmt(s['total'])))
    nombres_f = {"historia": t("lo que vendió (últimos 3 meses completos)"), "tendencia": t("su tendencia"),
                 "clientes": t("sus clientes activos")}
    if len(s["pesos"]) == 1:
        unico = nombres_f.get(next(iter(s["pesos"])), "su historia")
        texto = (t("A cada uno le toca en proporción a {factor}: es lo único que este archivo permite comparar (sin clientes ni 6 meses de historia para medir su tendencia). ", factor=unico))
    else:
        partes = [f"{nombres_f.get(k, k)} {pct(v * 100, 0)}" for k, v in s["pesos"].items()]
        reparto = ", ".join(partes) if idioma() == "es" else unir_lista(partes)
        texto = (t(
            "A cada uno le toca según su potencial: {reparto}. Un factor que el archivo no trae, o que no "
            "distingue a nadie, se deja fuera. ",
            reparto=reparto,
        ))
    if s.get("origen_total") == "metas":
        texto += t("El total parte de las metas ya fijadas para ese mes.")
    elif s.get("origen_total") == "ultima_meta":
        texto += (t(
            "{mes} aún no tiene metas: se reparte lo mismo que suman las de hoy ({total}); cámbialo en «⚙️"
            " Ajustar».",
            mes=s['objetivo_txt'].capitalize(),
            total=_fmt(s['actual_total']),
        ))
    elif s.get("origen_total") == "manual":
        texto += t("El total a repartir se fijó a mano en «⚙️ Ajustar».")
    else:
        texto += (t("Sin metas para ese mes, el total es el potencial con un crecimiento de {crecimiento} %.", crecimiento=f"{s.get('crecimiento', .05) * 100:.0f}"))
    cambios = [r for r in filas if r.get("cambio") is not None]
    mayores = sorted(cambios, key=lambda r: r["cambio"], reverse=True)
    quien = mayores[0] if mayores else None
    que = []
    if imp:
        que.append({"titulo": t("Revisar a {nombres}", nombres=', '.join(r['nombre'] for r in imp[:4])),
                    "texto": t("La meta supera el 125 % de su mejor mes registrado."), "tono": "mal"})
    if quien and quien["cambio"] > 0:
        que.append({"titulo": t("Conversar el mayor aumento con {nombre}", nombre=quien['nombre']),
                    "texto": t(
                        "Su sugerida sube {cambio} frente a su meta actual.",
                        cambio=_fmt(quien['cambio']),
                    ), "tono": "alerta"})
    return {"estado": "alerta" if imp else "bien", "titular": titular, "texto": texto,
            "cifras": [{"etiqueta": t("Total a repartir"), "valor": _fmt(s["total"]), "nota": mes},
                       {"etiqueta": t("Frente a las metas de hoy"),
                        "valor": ("+" if s["total"] >= s["actual_total"] else "−")
                                 + _fmt(abs(s["total"] - s["actual_total"])),
                        "nota": t("hoy suman {total}", total=_fmt(s['actual_total']))},
                       {"etiqueta": t("Alcanzables"), "valor": str(alc), "tono": "bien"},
                       {"etiqueta": t("Exigentes"), "valor": str(exi), "tono": "alerta"},
                       {"etiqueta": t(
                           "Improbables",
                       ), "valor": str(len(imp)), "tono": "mal" if imp else "bien"}],
            "que_hacer": que}


def tabla_para_cargar(s) -> pd.DataFrame:
    """Tabla compatible con el lector de metas externas del consolidado."""
    if not s:
        return pd.DataFrame(columns=["Meta", "Mes"])
    return pd.DataFrame({s["dim"]: [r["nombre"] for r in s["filas"]],
                         "Mes": [s["mes_objetivo"]] * len(s["filas"]),
                         "Meta": [r["sugerida"] for r in s["filas"]]})
