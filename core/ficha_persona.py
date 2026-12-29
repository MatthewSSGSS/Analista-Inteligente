"""Datos planos para la ficha de una reunión individual."""
from __future__ import annotations

from .gramatica import singular
from .idioma import fecha_larga, mes_y_anio, pct, t

import pandas as pd


def _texto(valor):
    if valor is None or pd.isna(valor):
        return ""
    texto = str(valor).strip()
    return "" if texto.lower() in ("nan", "<na>", "none", "(sin cruce)") else texto


def _numero(valor):
    try:
        n = float(valor)
        return n if pd.notna(n) else None
    except (TypeError, ValueError):
        return None


def _fecha_texto(corte):
    return t("al {fecha}", fecha=fecha_larga(corte["fecha"]))


def datos_ficha(df, schema, dashboard, metas, dim, persona, metrica=None, compromisos=None, _cv=None,
                _clientes=None, _retencion=None, _brechas=None, _mensual_por_persona=None,
                _metas_por_persona=None, _cliente_info=None, _compartidos=False) -> dict | None:
    """Arma una ficha individual exclusivamente con datos de los motores del panel."""
    if df is None or df.empty or not dim or dim not in df.columns:
        return None
    from . import como_vamos as CV
    from . import clientes as CL
    from . import brechas as BR
    from . import compromisos as CP
    from .diagnostics import _fmt
    from .explorador import columna_fecha
    from .resumen_dia import metrica_principal

    persona = _texto(persona)
    if not persona:
        return None
    fecha = columna_fecha(df, schema or {})
    if not fecha:
        return None
    metrica = metrica or metrica_principal(df, schema or {}, dashboard)
    cv = _cv if _cv is not None else CV.como_vamos(df, fecha, metrica, metas, dim)
    if not cv or cv.get("por_dim") is None:
        return None
    filas = cv["por_dim"]
    fila = filas[filas["nombre"].map(_texto).eq(persona)]
    if fila.empty:
        return None
    fila = fila.iloc[0].to_dict()
    corte = cv["corte"]
    fecha_corte = corte["fecha"]
    completo = bool(cv.get("meta_por_dim") and _numero(fila.get("meta")) is not None
                    and _numero(fila.get("meta")) > 0)
    tonos_cv = {CV.AL_DIA: "bien", CV.CERCA: "alerta", CV.ATRASADO: "mal"}
    from .resumen_dia import _tono_meta
    if completo:
        tono = tonos_cv.get(fila.get("estado"), _tono_meta(fila.get("cumplimiento")))
        estado = {k: fila.get(k) for k in ("real", "meta", "cumplimiento", "esperado", "deberia",  # idioma: no
                                             "proyeccion", "cumplimiento_proyectado", "falta", "por_dia",
                                             "ritmo_dia")}
        estado.update({"tono": tono, "lo_normal_hoy": fila.get("deberia"),
                       "cumplimiento_texto": pct(fila["cumplimiento"] * 100, 0),
                       "proyeccion_texto": _fmt(fila.get("proyeccion")),
                       "medidor": {"valor": fila["cumplimiento"], "esperado": fila.get("esperado"),
                                   "texto": pct(fila["cumplimiento"] * 100, 0),
                                   "sub": t("{a} de {b}", a=_fmt(fila["real"]), b=_fmt(fila["meta"]))}})
    else:
        ant = fila.get("anterior")
        estado = {"real": fila.get("real"), "mes_anterior": ant,
                  "variacion": fila.get("var_anterior"), "tono": "neutro",
                  "ritmo_dia": fila.get("ritmo_dia")}
        estado["variacion_texto"] = (pct(fila["var_anterior"] * 100, 0, True) if fila.get("var_anterior") is not None
                                      else t("Sin historia"))
    # El puesto se calcula sobre todas las personas visibles y contra la meta propia.
    ranking = filas.copy()
    ranking = ranking[ranking["nombre"].map(_texto).ne("")]
    if completo:
        ranking = ranking[ranking["meta"].fillna(0).gt(0)].sort_values("cumplimiento", ascending=False)
    else:
        ranking = ranking[ranking["var_anterior"].notna()].sort_values("var_anterior", ascending=False)
    posicion = next((i for i, n in enumerate(ranking["nombre"].map(_texto), 1) if n == persona), None)
    puesto = {"lugar": posicion, "total": len(ranking),
              "texto": t("{a} de {b}", a=posicion, b=len(ranking)) if posicion else ""}

    # Seis meses cerrados, calculados con la métrica, sin juzgar el mes en curso.
    if _mensual_por_persona is None:
        fechas = pd.to_datetime(df[fecha], errors="coerce")
        valores = CV._real(df, metrica)
        nombres = df[dim].map(_texto)
        periodo = fechas.dt.to_period("M")
        serie_mensual = pd.DataFrame({"persona": nombres, "mes": periodo, "valor": valores})
        agrupado = serie_mensual.groupby(["persona", "mes"], observed=True)["valor"].sum()
        _mensual_por_persona = {}
        for (nombre, mes), valor in agrupado.items():
            _mensual_por_persona.setdefault(nombre, {})[mes] = valor
    valores_persona = _mensual_por_persona.get(persona, {})
    meses_ok = sorted(mes for mes in valores_persona if mes < corte["mes"])[-6:]
    mensual = []
    for mes in meses_ok:
        real = float(valores_persona.get(mes, 0.0))
        meta_val = None
        if _metas_por_persona is not None:
            meta_val = _metas_por_persona.get(persona, {}).get(mes)
        elif metas is not None and len(metas) and "_mes" in metas.columns and "Meta" in metas.columns:
            m = metas[(metas["_mes"] == mes) & metas[dim].map(_texto).eq(persona)] if dim in metas else None
            if m is not None and len(m):
                meta_val = float(pd.to_numeric(m["Meta"], errors="coerce").fillna(0).sum())
        mensual.append({"mes": mes, "mes_txt": mes_y_anio(mes, largo=True), "valor": real,
                        "meta": meta_val, "cumplimiento": real / meta_val if meta_val else None,
                        "tono": _tono_meta(real / meta_val) if meta_val else "neutro"})

    if not completo and len(mensual) >= 2:
        ultimo, previo = mensual[-1], mensual[-2]
        estado["historia"] = {"ultimo_txt": ultimo["mes_txt"], "ultimo": ultimo["valor"],
                              "previo_txt": previo["mes_txt"], "previo": previo["valor"]}
        if previo["valor"]:
            var = ultimo["valor"] / previo["valor"] - 1
            estado["variacion"] = var
            estado["variacion_texto"] = pct(var * 100, 0, True)
            estado["tono"] = "bien" if var >= 0 else "alerta" if var >= -0.10 else "mal"

    cliente_bloque, cliente_top, nuevos = [], None, []
    col_cliente, responsable = (_cliente_info if _cliente_info is not None else
                                (CL.columna_cliente(df, schema or {}), None))
    if col_cliente:
        if _cliente_info is None:
            responsable = CL.columna_responsable(df, schema or {}, col_cliente)
        analisis = (_clientes if _compartidos or _clientes is not None else
                    CL.analisis_clientes(df, schema or {}, metrica, col_cliente, responsable))
        if analisis:
            llamadas = [x for x in analisis.get("llamar", [])
                        if responsable and _texto(x.get("responsable")) == persona]
            cliente_bloque = [{"cliente": _texto(x.get("cliente")), "responsable": _texto(x.get("responsable")),
                               "valor": _numero(x.get("valor_mensual")), "valor_texto": _fmt(x.get("valor_mensual")),
                               "segmento": _texto(x.get("segmento")), "que_decirle": _texto(x.get("que_decirle"))}
                              for x in llamadas[:5] if _texto(x.get("cliente"))]
            cliente_top = cliente_bloque[0] if cliente_bloque else None
        ret = (_retencion if _compartidos or _retencion is not None else
               CL.retencion(df, schema or {}, metrica, col_cliente, responsable))
        if ret:
            nuevos = [_texto(x.get("cliente")) for x in ret.get("sin_segunda", [])
                      if _texto(x.get("responsable")) == persona and _texto(x.get("cliente"))]

    brechas = []
    resultado_b = (_brechas if _compartidos or _brechas is not None else
                   BR.brechas(df, schema or {}, metrica, persona=dim))
    if resultado_b:
        brechas = [{**x, "valor_texto": _fmt(x.get("valor_mes"))} for x in resultado_b.get("oportunidades", [])
                   if _texto(x.get("persona")) == persona]
    compromiso_salida = []
    for c in compromisos or []:
        if persona not in (_texto(c.get("responsable")), _texto(c.get("objetivo"))):
            continue
        evaluacion = CP.evaluar(c, df, schema or {}, metrica)
        compromiso_salida.append({"que": _texto(evaluacion.get("que", c.get("que"))), "objetivo": _texto(c.get("objetivo")),
                                  "estado": evaluacion.get("estado"), "resultado": _texto(evaluacion.get("resultado")),
                                  "tono": evaluacion.get("tono")})

    acordar = []
    if completo:
        atrasado = (fila.get("cumplimiento") or 0) < (fila.get("esperado") or 1)
        if corte.get("parcial") and fila.get("por_dia") is not None and atrasado:
            acordar.append({"tipo": "meta", "texto": t("Llegar a {valor} por día hasta el cierre.",  # idioma: no
                                                          valor=_fmt(fila["por_dia"]))})
        elif fila.get("proyeccion") is not None:
            acordar.append({"tipo": "meta", "texto": t("Cerrar en al menos {valor}, según la proyección.",  # idioma: no
                                                          valor=_fmt(fila["proyeccion"]))})
    if cliente_top:
        detalle = cliente_top.get("que_decirle") or t("vale {valor} al mes", valor=_fmt(cliente_top["valor"]))
        acordar.append({"tipo": "cliente", "texto": t("Llamar a {cliente}: {detalle}.", cliente=cliente_top["cliente"],
                                                      detalle=detalle)})
    if brechas:
        b = brechas[0]
        acordar.append({"tipo": "brecha",
                        "texto": t("Empujar {producto} (vale {valor} al mes)", producto=b["producto"],
                                   valor=_fmt(b["valor_mes"]))
                                 + (t(": que {quien} le cuente cómo lo vende.", quien=b["quien_ensena"])
                                    if b.get("quien_ensena") else ".")})
    grupo = int(filas["nombre"].map(_texto).ne("").sum())  # el grupo completo del desglose (con o sin ventas)
    return {"encabezado": {"nombre": persona, "dimension": dim, "corte": _fecha_texto(corte),
                           "alcance": t("El grupo: {n} por {dim}", n=grupo, dim=singular(dim))},
            "estado": estado, "puesto": puesto, "meses": mensual, "clientes": cliente_bloque,
            "nuevos_sin_segunda_compra": nuevos, "brechas": brechas, "compromisos": compromiso_salida,
            "acordar": acordar[:3], "con_meta": completo}


def datos_fichas(df, schema, dashboard, metas, dim, metrica=None, compromisos=None) -> list[dict]:
    """Una ficha por cada persona del grupo completo, ordenadas por necesidad de atención."""
    if df is None or df.empty or not dim or dim not in df:
        return []
    from . import como_vamos as CV
    from .explorador import columna_fecha
    from .resumen_dia import metrica_principal
    fecha = columna_fecha(df, schema or {})
    metrica = metrica or metrica_principal(df, schema or {}, dashboard)
    cv = CV.como_vamos(df, fecha, metrica, metas, dim) if fecha else None
    if not cv or cv.get("por_dim") is None:
        return []
    from . import brechas as BR
    from . import clientes as CL
    cliente = CL.columna_cliente(df, schema or {})
    responsable = CL.columna_responsable(df, schema or {}, cliente) if cliente else None
    clientes = CL.analisis_clientes(df, schema or {}, metrica, cliente, responsable) if cliente else None
    retencion = CL.retencion(df, schema or {}, metrica, cliente, responsable) if cliente else None
    brechas_compartidas = BR.brechas(df, schema or {}, metrica, persona=dim)
    fechas = pd.to_datetime(df[fecha], errors="coerce")
    mensual = pd.DataFrame({"persona": df[dim].map(_texto), "mes": fechas.dt.to_period("M"),
                            "valor": CV._real(df, metrica)})
    valores_mensuales = mensual.groupby(["persona", "mes"], observed=True)["valor"].sum()
    mensual_por_persona = {}
    for (nombre, mes), valor in valores_mensuales.items():
        mensual_por_persona.setdefault(nombre, {})[mes] = valor
    cliente_info = (cliente, responsable)
    metas_por_persona = None
    if metas is not None and len(metas) and "_mes" in metas.columns and "Meta" in metas.columns and dim in metas:
        tabla_metas = pd.DataFrame({"persona": metas[dim].map(_texto), "mes": metas["_mes"],
                                    "meta": pd.to_numeric(metas["Meta"], errors="coerce").fillna(0.0)})
        metas_mensuales = tabla_metas.groupby(["persona", "mes"], observed=True)["meta"].sum()
        metas_por_persona = {}
        for (nombre, mes), valor in metas_mensuales.items():
            metas_por_persona.setdefault(nombre, {})[mes] = valor
    fichas = [datos_ficha(df, schema, dashboard, metas, dim, n, metrica, compromisos, _cv=cv,
                          _clientes=clientes, _retencion=retencion, _brechas=brechas_compartidas,
                          _mensual_por_persona=mensual_por_persona, _metas_por_persona=metas_por_persona,
                          _cliente_info=cliente_info, _compartidos=True)
              for n in cv["por_dim"]["nombre"].map(_texto).drop_duplicates() if _texto(n)]
    fichas = [x for x in fichas if x]
    def prioridad(x):
        e = x["estado"]
        if x["con_meta"]:
            return (0, float(e.get("cumplimiento") or 0))
        return (1, float(e.get("variacion") or 0))
    return sorted(fichas, key=prioridad)
