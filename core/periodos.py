"""Comparación entre dos periodos arbitrarios del archivo."""
from __future__ import annotations

from core.idioma import fecha_larga, mes_largo

from .gramatica import singular

import calendar

import numpy as np
import pandas as pd

from .diagnostics import METRICA_CONTEO, _aditiva, _etiqueta, _fmt, dimensiones_candidatas
from .sin_cruce import sin_actor
from .idioma import pct, t



def _fecha_col(schema, df):
    return next((c for c in schema.get("dates", []) if c in df.columns), None)


def _rango(inicio, fin):
    return (pd.Timestamp(inicio).normalize(), pd.Timestamp(fin).normalize())


def _limitar_mes(fecha, meses):
    mes = fecha - pd.DateOffset(months=meses)
    return mes.replace(day=min(fecha.day, calendar.monthrange(mes.year, mes.month)[1]))


def _limitar_anio(fecha):
    try:
        return fecha.replace(year=fecha.year - 1)
    except ValueError:
        return fecha.replace(year=fecha.year - 1, day=28)


def presets(df, schema) -> list[dict]:
    """Rangos comparables anclados al último día del archivo."""
    fecha = _fecha_col(schema, df)
    if not fecha or df is None or df.empty:
        return []
    fechas = pd.to_datetime(df[fecha], errors="coerce").dropna()
    if fechas.empty:
        return []
    fin = fechas.max().normalize()
    inicio_semana = fin - pd.Timedelta(days=fin.weekday())
    salida = []

    def agregar(id_, nombre, desde_b, hasta_b, desde_a, hasta_a, necesita_historia=False):
        desde_b, hasta_b = _rango(desde_b, hasta_b)
        desde_a, hasta_a = _rango(desde_a, hasta_a)
        fin_inclusivo = hasta_a + pd.Timedelta(days=1) - pd.Timedelta(nanoseconds=1)
        fin_b = hasta_b + pd.Timedelta(days=1) - pd.Timedelta(nanoseconds=1)
        # Solo se ofrece lo que se puede comparar: datos en los DOS periodos (un corte acumulado sin días, p. ej.
        # todo noviembre fechado el 18, no permite «esta semana vs la anterior»).
        if not fechas.between(desde_a, fin_inclusivo).any() or not fechas.between(desde_b, fin_b).any():
            return
        if fechas.min().normalize() > desde_a:  # «trimestre +315 %» con un archivo que empieza en agosto
            return
        salida.append({"id": id_, "nombre": nombre, "a": (desde_a, hasta_a),
                       "b": (desde_b, hasta_b)})

    agregar("semana", t("Esta semana vs la anterior"), inicio_semana, fin,
            inicio_semana - pd.Timedelta(days=7), fin - pd.Timedelta(days=7))
    agregar("7_dias", t("Últimos 7 días vs los 7 anteriores"), fin - pd.Timedelta(days=6), fin,
            fin - pd.Timedelta(days=13), fin - pd.Timedelta(days=7))
    agregar("30_dias", t("Últimos 30 días vs los 30 anteriores"), fin - pd.Timedelta(days=29), fin,
            fin - pd.Timedelta(days=59), fin - pd.Timedelta(days=30))
    inicio_mes = fin.replace(day=1)
    a_mes_fin = _limitar_mes(fin, 1)
    agregar("mes", t("Este mes a la fecha vs el mismo tramo del mes anterior"), inicio_mes, fin,  # idioma: no
            a_mes_fin.replace(day=1), a_mes_fin, True)
    inicio_trim = pd.Timestamp(fin.year, ((fin.month - 1) // 3) * 3 + 1, 1)
    inicio_trim_a = inicio_trim - pd.DateOffset(months=3)
    hasta_trim_a = _limitar_mes(fin, 3)
    agregar("trimestre", t("Este trimestre a la fecha vs el mismo tramo del anterior"), inicio_trim, fin,
            inicio_trim_a, hasta_trim_a, True)
    inicio_anio = pd.Timestamp(fin.year, 1, 1)
    hasta_anio_a = _limitar_anio(fin)
    agregar("anio", t("Año a la fecha vs el mismo tramo del año pasado"), inicio_anio, fin,
            pd.Timestamp(fin.year - 1, 1, 1), hasta_anio_a, True)
    return salida


def _mascara(df, fecha, rango):
    f = pd.to_datetime(df[fecha], errors="coerce").dt.normalize()
    desde, hasta = _rango(*rango)
    return f.between(desde, hasta)


def _total(df, schema, metrica, mascara):
    if metrica == METRICA_CONTEO:
        return float(mascara.sum())
    vals = pd.to_numeric(df.loc[mascara, metrica], errors="coerce")
    return float(vals.sum()) if _aditiva(schema, metrica) else float(vals.mean())


def _valores(df, schema, metrica, mascara):
    if metrica == METRICA_CONTEO:
        return pd.Series(1.0, index=df.index[mascara])
    valores = pd.to_numeric(df.loc[mascara, metrica], errors="coerce")
    return valores.fillna(0.0) if _aditiva(schema, metrica) else valores


def _agrupar(df, schema, metrica, mascara, dim):
    x = pd.DataFrame({"grupo": df.loc[mascara, dim].astype("string").fillna("Sin dato").astype(str),
                      "valor": _valores(df, schema, metrica, mascara)})
    x["grupo"] = x["grupo"].str.strip().replace({"": "Sin dato", "nan": "Sin dato", "<NA>": "Sin dato"})
    x.loc[x["grupo"].str.casefold().eq("(sin cruce)"), "grupo"] = "Sin dato"
    return x.groupby("grupo", dropna=False)["valor"].sum(min_count=1).fillna(0.0)


def _dimension(df, schema, metrica, ma, mb, cambio):
    candidatas = dimensiones_candidatas(df, schema, metrica)[:6]
    salida = []
    aditiva = _aditiva(schema, metrica)
    for dim in candidatas:
        if aditiva:
            a = _agrupar(df, schema, metrica, ma, dim)
            b = _agrupar(df, schema, metrica, mb, dim)
            tabla = pd.DataFrame({"a": a, "b": b}).fillna(0.0)
            tabla["cambio"] = tabla["b"] - tabla["a"]
        else:
            tablas = []
            for mascara, sufijo in ((ma, "a"), (mb, "b")):
                x = pd.DataFrame({"grupo": df.loc[mascara, dim].astype("string").fillna("Sin dato").astype(str),
                                  "valor": _valores(df, schema, metrica, mascara)})
                x["grupo"] = x["grupo"].str.strip().replace({"": "Sin dato", "nan": "Sin dato", "<NA>": "Sin dato"})
                x.loc[x["grupo"].str.casefold().eq("(sin cruce)"), "grupo"] = "Sin dato"
                tablas.append(x.groupby("grupo")["valor"].agg(["mean", "count"]))
            tabla = pd.DataFrame(index=tablas[0].index.union(tablas[1].index))
            for t, sufijo in zip(tablas, ("a", "b")):
                tabla[sufijo] = t["mean"].reindex(tabla.index)
                tabla[f"n_{sufijo}"] = t["count"].reindex(tabla.index).fillna(0.0)
            tabla[["a", "b"]] = tabla[["a", "b"]].fillna(0.0)
            n_a, n_b = float(tabla["n_a"].sum()), float(tabla["n_b"].sum())
            w_a = tabla["n_a"] / n_a if n_a else 0.0
            w_b = tabla["n_b"] / n_b if n_b else 0.0
            tabla["cambio"] = ((w_a + w_b) / 2 * (tabla["b"] - tabla["a"])
                               + (tabla["a"] + tabla["b"]) / 2 * (w_b - w_a))
        residuo = float(cambio - tabla["cambio"].sum())
        if abs(residuo) > 1e-8:
            tabla.loc["Sin dato", "cambio"] = tabla.get("cambio", pd.Series(dtype=float)).get("Sin dato", 0.0) + residuo
            tabla.loc["Sin dato", "a"] = tabla.get("a", pd.Series(dtype=float)).get("Sin dato", 0.0)
            tabla.loc["Sin dato", "b"] = tabla.loc["Sin dato", "a"] + tabla.loc["Sin dato", "cambio"]
        tabla["porcentaje"] = tabla["cambio"].div(cambio).mul(100) if cambio else 0.0
        impulso = tabla["cambio"].abs().sort_values(ascending=False)
        activos = tabla["cambio"].abs().sum()
        concentracion = float(impulso.head(2).sum() / activos) if activos else 0.0
        elementos = [{"nombre": str(i), "a": float(r.a), "b": float(r.b),
                      "cambio": float(r.cambio), "porcentaje": float(r.porcentaje)}
                     for i, r in tabla.iterrows()]
        signo = 1 if cambio >= 0 else -1
        por_cambio = sorted(elementos, key=lambda x: x["cambio"] * signo, reverse=True)
        nuevos = [e for e in elementos if e["a"] == 0 and e["b"] != 0]
        cesaron = [e for e in elementos if e["a"] != 0 and e["b"] == 0]
        salida.append({"dimension": dim, "etiqueta": _etiqueta(schema, dim), "elementos": elementos,
                       "empujan": [e for e in por_cambio if e["cambio"] * signo > 0][:5],
                       "frenan": [e for e in por_cambio if e["cambio"] * signo < 0][:5],
                       "nuevos": nuevos, "dejaron": cesaron, "concentracion": concentracion,
                       "suma": float(tabla["cambio"].sum())})
    salida.sort(key=lambda x: x["concentracion"], reverse=True)
    return salida


def comparar(df, schema, metrica, a, b, dim=None) -> dict | None:
    """Calcula totales, series y causas para dos rangos inclusivos."""
    if df is None or df.empty or metrica is None:
        return None
    fecha = _fecha_col(schema, df)
    if not fecha:
        return None
    df = sin_actor(df)
    ma, mb = _mascara(df, fecha, a), _mascara(df, fecha, b)
    if not ma.any() or not mb.any():
        return None
    total_a, total_b = _total(df, schema, metrica, ma), _total(df, schema, metrica, mb)
    if not np.isfinite(total_a) or not np.isfinite(total_b):
        return None
    cambio = total_b - total_a
    pct = cambio / abs(total_a) * 100 if total_a else None
    datos = df[[fecha]].copy()
    datos["_valor"] = np.nan
    for mask in (ma, mb):
        datos.loc[mask, "_valor"] = _valores(df, schema, metrica, mask)
    agrupador = pd.to_datetime(datos[fecha]).dt.normalize()
    operacion = "sum" if _aditiva(schema, metrica) else "mean"
    diario = datos.dropna(subset=["_valor"]).groupby(agrupador)["_valor"].agg(operacion).to_dict()
    dias_a = sorted(d.date().isoformat() for d in diario if _rango(*a)[0] <= pd.Timestamp(d) <= _rango(*a)[1])
    dias_b = sorted(d.date().isoformat() for d in diario if _rango(*b)[0] <= pd.Timestamp(d) <= _rango(*b)[1])
    n_a, n_b = max(1, len(dias_a)), max(1, len(dias_b))
    dias_cal_a = (_rango(*a)[1] - _rango(*a)[0]).days + 1
    dias_cal_b = (_rango(*b)[1] - _rango(*b)[0]).days + 1
    por_dia_a = (total_a / dias_cal_a if _aditiva(schema, metrica) else
                 float(np.mean([v for d, v in diario.items()
                                if _rango(*a)[0] <= pd.Timestamp(d) <= _rango(*a)[1]])))
    por_dia_b = (total_b / dias_cal_b if _aditiva(schema, metrica) else
                 float(np.mean([v for d, v in diario.items()
                                if _rango(*b)[0] <= pd.Timestamp(d) <= _rango(*b)[1]])))
    dimensiones = _dimension(df, schema, metrica, ma, mb, cambio)
    from .gerencia import _causas
    causas = _causas(df, schema, metrica, ma, mb, cambio) if cambio and _aditiva(schema, metrica) else None
    semantica = schema.get("semantic", {}).get("columns", [])
    unidades = next((c for c in schema.get("metrics", []) if c != metrica and c in df.columns
                     and any(x.get("column") == c and x.get("semantic_type") == "quantity"
                             for x in semantica)), None)
    palanca = None
    if unidades and _aditiva(schema, metrica) and total_a > 0 and total_b > 0:
        from .gerencia import _palanca
        palanca = _palanca(df, schema, metrica, ma, mb, total_a, total_b, unidades)
    return {"metrica": metrica, "etiqueta": _etiqueta(schema, metrica), "fecha": fecha,
            "a": _rango(*a), "b": _rango(*b), "total_a": total_a, "total_b": total_b,
            "cambio": cambio, "variacion": pct, "dias_a": len(dias_a), "dias_b": len(dias_b),
            "dias_cal_a": dias_cal_a, "dias_cal_b": dias_cal_b,
            "por_dia_a": por_dia_a, "por_dia_b": por_dia_b,
            "por_dia_variacion": ((por_dia_b - por_dia_a) / abs(por_dia_a) * 100
                                  if por_dia_a else None),
            "advertencia_dias": dias_cal_a != dias_cal_b,
            "serie_a": [{"fecha": d, "valor": float(v)} for d, v in diario.items()
                        if _rango(*a)[0] <= pd.Timestamp(d) <= _rango(*a)[1]],
            "serie_b": [{"fecha": d, "valor": float(v)} for d, v in diario.items()
                        if _rango(*b)[0] <= pd.Timestamp(d) <= _rango(*b)[1]],
            "dimensiones": dimensiones, "dimension": dim, "causa_raiz": causas,
            "palanca": palanca}


def _fecha_es(fecha):
    fecha = pd.Timestamp(fecha)
    return fecha_larga(fecha)


def _rango_es(rango):
    desde, hasta = _rango(*rango)
    if desde.month == hasta.month and desde.year == hasta.year:
        return t(
            "del {inicio} al {fin} de {mes} de {anio}",
            inicio=desde.day,
            fin=hasta.day,
            mes=mes_largo(hasta.month),
            anio=hasta.year,
        )
    return t("del {inicio} al {fin}", inicio=_fecha_es(desde), fin=_fecha_es(hasta))


def lectura_periodos(c) -> dict:
    """Lectura en texto plano con tono, cifras y acciones."""
    variacion = c.get("variacion")
    tono = "bien" if variacion is None or variacion >= 0 else ("alerta" if variacion >= -5 else "mal")
    dims = c.get("dimensiones") or []
    primera = dims[0] if dims else None
    empujan = primera.get("empujan", []) if primera else []
    frases = {"semana": (t("Esta semana"), t("la anterior")), "7_dias": (t("Los últimos 7 días"), t("los 7 anteriores")),
              "30_dias": (t("Los últimos 30 días"), t("los 30 anteriores")),
              "mes": (t("Este mes a la fecha"), t("el mismo tramo del mes anterior")),
              "trimestre": (t("Este trimestre a la fecha"), t("el mismo tramo del anterior")),
              "anio": (t("El año a la fecha"), t("el mismo tramo del año pasado"))}
    nombre_b, nombre_a = frases.get(c.get("preset"), (t("El periodo elegido"), t("el de referencia")))
    if variacion is None:
        titular = t(
            "{periodo} van {valor}; no hay base para calcular la variación.",
            periodo=nombre_b,
            valor=_fmt(c['total_b']),
        )
    else:
        # Si subió, lo que más empujó; si bajó, lo que más frenó (con su dimensión).
        quien = empujan[0] if empujan else None
        causal = ""
        if quien:
            dimension = t(
                " (por {dimension})",
                dimension=singular(primera.get("etiqueta") or primera["dimension"]),
            )
            signo = "+" if quien["cambio"] >= 0 else "−"
            campos = {"nombre": quien["nombre"], "dimension": dimension, "cambio": signo + _fmt(abs(quien["cambio"]))}
            causal = (t("; lo que más empujó fue {nombre}{dimension} ({cambio})", **campos) if variacion >= 0 else
                      t("; lo que más hizo caer fue {nombre}{dimension} ({cambio})", **campos))
        campos = {"periodo": nombre_b, "valor": _fmt(c["total_b"]), "cambio": pct(abs(variacion), 0),
                  "referencia": nombre_a, "causa": causal}
        titular = (t(
            "{periodo} van {valor}: {cambio} más que {referencia}{causa}.",
            **campos,
        ) if variacion >= 0 else
                   t("{periodo} van {valor}: {cambio} menos que {referencia}{causa}.", **campos))
    texto = t(
        "Periodo actual: {actual}; referencia: {referencia}.",
        actual=_rango_es(c['b']),
        referencia=_rango_es(c['a']),
    )
    if c.get("advertencia_dias"):
        texto += (t(
            " Los periodos tienen distinta duración ({actual} frente a {referencia} días); compara también "
            "el promedio por día.",
            actual=c['dias_cal_b'],
            referencia=c['dias_cal_a'],
        ))
    # Los que más bajaron: si el total bajó son los que «empujan» la caída; si subió, los que fueron en contra.
    frenos = ((primera.get("empujan", []) if (variacion or 0) < 0 else primera.get("frenan", []))
              if primera else [])
    frenos = [e for e in frenos if e.get("cambio", 0) < 0]
    que_hacer = [{"titulo": t("Revisar {nombre}", nombre=e['nombre']),
                  "texto": (
                      t("Bajó {valor} frente a {referencia}: explica el {parte} de la caída.",
                        valor=_fmt(abs(e["cambio"])), referencia=nombre_a, parte=pct(abs(e["porcentaje"]), 0))
                      if (variacion or 0) < 0 else
                      t("Bajó {valor} frente a {referencia}.", valor=_fmt(abs(e["cambio"])), referencia=nombre_a)
                  ),
                  "tono": "mal"} for e in frenos[:2]]
    return {"titular": titular, "tono": tono, "texto": texto,
            "cifras": [{"etiqueta": t("Periodo actual"), "valor": _fmt(c["total_b"])},
                       {"etiqueta": t("Referencia"), "valor": _fmt(c["total_a"])},
                       {"etiqueta": t(
                           "Variación",
                       ), "valor": "—" if variacion is None else t("{numero} %", numero=f"{variacion:+.1f}")},
                       {"etiqueta": t("Actual por día"), "valor": _fmt(c["por_dia_b"])},
                       {"etiqueta": t("Referencia por día"), "valor": _fmt(c["por_dia_a"])},
                       {"etiqueta": t("Cambio por día"), "valor": "—" if c["por_dia_variacion"] is None
                        else t("{numero} %", numero=f"{c['por_dia_variacion']:+.1f}")}],
            "que_hacer": que_hacer}
