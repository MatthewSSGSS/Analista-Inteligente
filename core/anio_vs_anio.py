"""Este año contra el anterior: ejecución y cumplimiento de meta, mes a mes y acumulado.

Lo que un gerente pregunta al abrir el año: «¿vamos mejor o peor que el año pasado?». Dos
preguntas distintas que no se mezclan:

- **Ejecución**: lo que se hizo, contra lo que se hizo en los MISMOS meses del año anterior.
- **Cumplimiento**: lo que se hizo contra la meta de ese año, comparado con el cumplimiento del
  año anterior (puntos de diferencia). Así un año con meta más alta no parece peor solo por eso.

Reglas:
- El acumulado compara solo meses COMPLETOS del año en curso contra esos mismos meses del año
  anterior. El mes a medias se dibuja aparte (rayado) y no se juzga ni entra en el acumulado.
- Un mes del año anterior sin registros es «sin dato», nunca cero (no inventa caídas del 100 %).
- El cumplimiento de cada año cuenta solo los meses que tienen meta ese año.
- Por elemento (región, supervisor…): cada uno contra SU meta de cada año; el grupo completo, no
  una selección. Sin meta por elemento se compara solo la ejecución.

`comparar_anios` devuelve datos planos (sin Streamlit); la vista los dibuja.
"""
from __future__ import annotations

from core.idioma import mes_corto

from typing import Optional

import pandas as pd

from .diagnostics import _fmt
from .resumen_dia import _mes_corto, _pct, _tono, _tono_meta
from .idioma import pct, puntos, t as traducir, unir_lista


# Menos de medio punto de diferencia en el cumplimiento se lee como «igual».
IGUAL = 0.005


def _tono_puntos(dif: Optional[float]) -> str:
    """Diferencia de cumplimiento en puntos: subir es bien; bajar hasta 5 puntos, alerta; más, mal."""
    if dif is None:
        return ""
    return "bien" if dif >= -IGUAL else "alerta" if dif >= -0.05 else "mal"


def _puntos(dif: Optional[float]) -> str:
    return "—" if dif is None else puntos(dif * 100, 1, signo=True).replace(",", ".")


def _rango(meses: list) -> str:
    if not meses:
        return ""
    return mes_corto(meses[0]) if len(meses) == 1 else f"{mes_corto(meses[0])}–{mes_corto(meses[-1])}"


def años_disponibles(f: pd.Series) -> list[int]:
    return sorted(int(a) for a in f.dt.year.dropna().unique())


def comparar_anios(f: pd.Series, v: pd.Series, mes_actual: pd.Period, parcial: bool,
                   metas: Optional[pd.DataFrame] = None, df: Optional[pd.DataFrame] = None,
                   dim=None, limite: int = 12, anio=None, contra=None, hasta=None,
                   proyeccion: str = "modelo") -> Optional[dict]:
    """Año del corte contra el anterior.

    `f` fechas, `v` valores (misma longitud que `df`), `mes_actual` el mes del corte y `parcial` si va
    a medias. `metas` es la tabla de metas del panel («_mes», «Meta» y atributos). Devuelve None si el
    año anterior no tiene datos. `proyeccion="ritmo"` estima el cierre sin modelos (los meses que faltan
    del año anterior × el crecimiento de este año): es la que se usa por elemento, cientos de veces.
    """
    anio = mes_actual.year if anio is None else int(anio)
    anio_ant = anio - 1 if contra is None else int(contra)
    disponibles = años_disponibles(f)
    if anio not in disponibles or anio_ant == anio:
        return None
    maximo = mes_actual.month - int(parcial) if anio == mes_actual.year else 12
    hasta = maximo if hasta is None else max(0, min(int(hasta), 12))
    per = f.dt.to_period("M")
    mensual = v.groupby(per).sum()
    con_datos = set(per.dropna().unique())
    ant_con_datos = [p for p in con_datos if p.year == anio_ant]
    if not ant_con_datos:
        return None
    meta_m = (metas.groupby("_mes")["Meta"].sum() if metas is not None and len(metas) and "_mes" in metas.columns
              else None)

    def _real(p):
        return float(mensual.get(p, 0.0)) if p in con_datos else None

    def _meta(p):
        if meta_m is None or p not in meta_m.index:
            return None
        m = float(meta_m[p])
        return m if m > 0 else None

    meses = []
    for n in range(1, 13):
        p, p_ant = pd.Period(year=anio, month=n, freq="M"), pd.Period(year=anio_ant, month=n, freq="M")
        actual = _real(p) if p <= mes_actual else None
        anterior = _real(p_ant)
        es_parcial = bool(parcial and p == mes_actual)
        parcial_ant = bool(parcial and p_ant == mes_actual)
        meta, meta_ant = _meta(p), _meta(p_ant)
        cumpl = actual / meta if actual is not None and meta else None
        cumpl_ant = anterior / meta_ant if anterior is not None and meta_ant and not parcial_ant else None
        meses.append({
            "n": n, "mes": mes_corto(n), "parcial": es_parcial,
            "parcial_ant": parcial_ant, "fuera_corte": n > hasta,
            "real": actual, "real_ant": anterior,
            "var": (actual / anterior - 1) if actual is not None and anterior and not es_parcial and not parcial_ant else None,
            "meta": meta, "meta_ant": meta_ant, "cumpl": cumpl if not es_parcial else None, "cumpl_ant": cumpl_ant,
            "dif": (cumpl - cumpl_ant) if cumpl is not None and cumpl_ant is not None and not es_parcial else None,
        })

    # Acumulado: meses completos del año en curso que también tienen dato el año anterior.
    cerrados = [m for m in meses if m["real"] is not None and not m["parcial"] and not m["fuera_corte"]]
    comparables = [m for m in cerrados if m["real_ant"] is not None and not m["parcial_ant"]]
    # Curva de cada año, desde enero, solo con meses cerrados y con meta.
    for sufijo in ("", "_ant"):
        real_c, meta_c = 0.0, 0.0
        for m in meses:
            c = m["cumpl" + sufijo]
            if c is not None:
                real_c += m["real" + sufijo]
                meta_c += m["meta" + sufijo]
            m["acum" + sufijo] = real_c / meta_c if c is not None and meta_c else None
    acum = None
    if comparables:
        real = sum(m["real"] for m in comparables)
        real_ant = sum(m["real_ant"] for m in comparables)
        con_meta = [m for m in comparables if m["meta"]]
        con_meta_ant = [m for m in comparables if m["meta_ant"]]
        meta = sum(m["meta"] for m in con_meta) if con_meta else None
        meta_ant = sum(m["meta_ant"] for m in con_meta_ant) if con_meta_ant else None
        cumpl = sum(m["real"] for m in con_meta) / meta if meta else None
        cumpl_ant = sum(m["real_ant"] for m in con_meta_ant) / meta_ant if meta_ant else None
        acum = {
            "meses": [m["n"] for m in comparables], "rango": _rango([m["n"] for m in comparables]),
            "real": real, "real_ant": real_ant, "var": (real / real_ant - 1) if real_ant else None,
            "meta": meta, "meta_ant": meta_ant, "cumpl": cumpl, "cumpl_ant": cumpl_ant,
            "dif": (cumpl - cumpl_ant) if cumpl is not None and cumpl_ant is not None else None,
            "cumplidos": sum(1 for m in con_meta if m["real"] >= m["meta"]), "con_meta": len(con_meta),
            "cumplidos_ant": sum(1 for m in con_meta_ant if m["real_ant"] >= m["meta_ant"]),
            "con_meta_ant": len(con_meta_ant),
        }

    por_dim = _por_elemento(f, v, df, dim, metas, anio, anio_ant, acum, limite) if acum and df is not None else None
    en_curso = next((m for m in meses if m["parcial"]), None)
    salida = {"anio": anio, "anio_ant": anio_ant, "meses": meses, "acumulado": acum, "por_dim": por_dim,
              "en_curso": _mes_corto(mes_actual) if en_curso else None,
              "hasta": hasta, "hay_meta": any(m["meta"] or m["meta_ant"] for m in meses),
              "proyeccion": (_proyectar_ritmo(mes_actual, parcial, meses, anio, anio_ant) if proyeccion == "ritmo"
                             else _proyectar(f, v, mes_actual, parcial, metas, meses, anio, anio_ant))}
    salida.update(_lectura(salida))
    return salida


def _proyectar(f, v, mes_actual, parcial, metas, meses, anio, anio_ant):
    if anio != mes_actual.year or (mes_actual.month == 12 and not parcial):
        return None
    from .forecast import proyeccion_cierre
    from .como_vamos import como_vamos

    base = pd.DataFrame({"Fecha": f, "Valor": v})
    ultimo = mes_actual - int(parcial)
    # Enero a medias también puede proyectarse desde diciembre del año anterior.
    pc = proyeccion_cierre(base, {"dates": ["Fecha"]}, "Valor", "Fecha", ultimo, parcial, True,
                           anio_objetivo=anio)
    cierre = next((x for x in pc["filas"] if x["tipo"] == "anio"), None)
    if cierre is None:
        return {"lectura": traducir("Proyección no disponible: ") + pc["res"].get("motivo", "")}
    esperados = set(range(mes_actual.month + int(not parcial), 13))
    pronosticados = {x["periodo"].month for x in pc["filas"]
                     if x["tipo"] != "anio" and x["periodo"].year == anio}
    if not esperados.issubset(pronosticados):
        return {"lectura": traducir("Proyección no disponible: faltan meses para estimar el cierre anual.")}
    estimado = cierre["estimado"]
    ajuste = 0.0
    for fila in pc["filas"]:
        p = fila["periodo"]
        if fila["tipo"] == "anio" or p.year != anio or p <= ultimo:
            continue
        valor = fila["estimado"]
        if fila["tipo"] == "en_curso":
            cv = como_vamos(base, "Fecha", "Valor", metas, None)
            if cv and cv["total"]["proyeccion"] is not None:
                valor = cv["total"]["proyeccion"]
                ajuste = valor - fila["estimado"]
        meses[p.month - 1]["proyeccion"] = valor
    estimado += ajuste
    meta = sum(m["meta"] for m in meses) if all(m["meta"] for m in meses) else None
    anteriores = [m["real_ant"] for m in meses if m["real_ant"] is not None and not m["parcial_ant"]]
    anterior = sum(anteriores) if anteriores else None
    cumplimiento = estimado / meta if meta else None
    # Un año entero contra un año al que le faltan meses no es comparable (salía un +33 % falso).
    variacion = estimado / anterior - 1 if anterior and len(anteriores) == 12 else None
    texto = traducir("Si sigue así, {anio} cierra en {cierre}", anio=anio, cierre=_fmt(estimado))
    texto += traducir(" ({cumplimiento} de la meta anual)", cumplimiento=_pct(cumplimiento)) if meta else ""
    if variacion is not None:
        texto += traducir(", {cambio} frente a {anio}", cambio=_pct(variacion, True), anio=anio_ant)
    elif anterior:
        texto += traducir("; {anio} no tiene los 12 meses, así que el cierre no se compara con él",
                     anio=anio_ant)
    nota_meta = None
    if not meta:
        sin = [m["mes"] for m in meses if not m["meta"]]
        con = [m for m in meses if m["meta"]]
        faltan = sin[0] if len(sin) == 1 else (unir_lista(sin) if len(sin) <= 3
                                                else traducir("{primero} a {ultimo}",
                            primero=sin[0],
                            ultimo=sin[-1]))
        nota_meta = (traducir("Falta la meta de {meses}: el cierre no se puede medir contra la meta del año.",
                         meses=faltan)
                     if con else traducir("No hay meta de {anio}: el cierre se compara solo con {anterior}.",
                            anio=anio,
                            anterior=anio_ant))
    bajo = cierre["probable_min"] if cierre["probable_min"] is not None else cierre["minimo"]
    alto = cierre["probable_max"] if cierre["probable_max"] is not None else cierre["maximo"]
    return {"estimado": estimado, "minimo": bajo + ajuste, "maximo": alto + ajuste,
            "meta": meta, "cumpl": cumplimiento, "real_ant": anterior, "var": variacion,
            "lectura": texto + ".", "nota_meta": nota_meta, "meses_ant": len(anteriores)}


def _proyectar_ritmo(mes_actual, parcial, meses, anio, anio_ant):
    """Cierre «si sigue al ritmo de este año»: cada mes que falta = el mismo mes de `anio_ant` × lo que
    este año crece frente a ese en los meses completos. Sin modelos: rápido para cada elemento."""
    if anio != mes_actual.year or (mes_actual.month == 12 and not parcial):
        return None
    cerrados = [m for m in meses if m["real"] is not None and not m["parcial"]]
    pares = [m for m in cerrados if m["real_ant"] and not m["parcial_ant"]]
    base_ant = sum(m["real_ant"] for m in pares)
    if not pares or base_ant <= 0:
        return {"lectura": traducir("Proyección no disponible: no hay meses completos para comparar con {anio}.",
                            anio=anio_ant)}
    factor = sum(m["real"] for m in pares) / base_ant
    promedio = sum(m["real"] for m in cerrados) / len(cerrados)
    estimado = sum(m["real"] for m in cerrados)
    for m in meses:
        if m["real"] is not None and not m["parcial"]:
            continue
        valor = m["real_ant"] * factor if m["real_ant"] is not None and not m["parcial_ant"] else promedio
        if m["parcial"]:
            valor = max(valor, m["real"] or 0.0)
        m["proyeccion"] = valor
        estimado += valor
    meta = sum(m["meta"] for m in meses) if all(m["meta"] for m in meses) else None
    anteriores = [m["real_ant"] for m in meses if m["real_ant"] is not None and not m["parcial_ant"]]
    anterior = sum(anteriores) if len(anteriores) == 12 else None
    cumplimiento = estimado / meta if meta else None
    variacion = estimado / anterior - 1 if anterior else None
    texto = traducir("Al ritmo de este año, {anio} cierra en {cierre}", anio=anio, cierre=_fmt(estimado))
    texto += traducir(" ({cumplimiento} de la meta anual)", cumplimiento=_pct(cumplimiento)) if meta else ""
    texto += (
        traducir(", {cambio} frente a {anio}", cambio=_pct(variacion, True), anio=anio_ant)
        if variacion is not None
        else ""
    )
    return {"estimado": estimado, "minimo": None, "maximo": None, "meta": meta, "cumpl": cumplimiento,
            "real_ant": anterior, "var": variacion, "lectura": texto + ".", "nota_meta": None,
            "meses_ant": len(anteriores) if anterior else 0}


def comparar_tabla(df, schema, metrica, metas=None, dim=None, anio=None, contra=None, hasta=None, limite=10000):
    """Entrada común para panel y exportaciones."""
    from .como_vamos import _real, corte, dimension_sugerida
    from .explorador import columna_fecha
    from .sin_cruce import sin_actor
    df = sin_actor(df)
    fecha = columna_fecha(df, schema)
    c = corte(df, fecha, metrica)
    if not c:
        return None
    dim = dim if dim in df.columns else dimension_sugerida(df, schema, metas)
    from .mes_sin_cerrar import con_meta_del_mes
    metas = con_meta_del_mes(metas, schema, metrica)
    f = pd.to_datetime(df[fecha], errors="coerce")
    años = años_disponibles(f)
    if anio is None:
        anio = c["mes"].year
    elif anio not in años:
        anio, hasta = c["mes"].year, None
    otros = [a for a in años if a != anio]
    if contra not in otros:
        contra = anio - 1 if anio - 1 in otros else min(otros, key=lambda a: abs(a - anio)) if otros else None
    return comparar_anios(f, _real(df, metrica).astype(float),
                          c["mes"], c["parcial"], metas, df, dim, limite=limite,
                          anio=anio, contra=contra, hasta=hasta)


def detalle_mensual(d):
    """Tabla numérica compartida por los formatos."""
    a, b = d["anio"], d["anio_ant"]
    filas = [(m["mes"] + ("*" if m["parcial"] or m["parcial_ant"] else ""), m) for m in d["meses"]]
    etiqueta = traducir("Acum. a ") + mes_corto(d["hasta"]) if d["hasta"] else traducir("Sin meses cerrados")
    filas.append((etiqueta, d["acumulado"] or {}))
    return pd.DataFrame(
        [
            [
                n,
                m.get("meta"),
                m.get("real"),
                m.get("cumpl"),
                m.get("meta_ant"),
                m.get("real_ant"),
                m.get("cumpl_ant"),
                m.get("dif"),
                m.get("var"),
            ]
            for n, m in filas
        ],
        columns=[
            traducir("Mes"),
            traducir("Meta {anio}", anio=a),
            traducir("Ejecución {anio}", anio=a),
            f"% {a}",
            traducir("Meta {anio}", anio=b),
            traducir("Ejecución {anio}", anio=b),
            f"% {b}",
            traducir("Δ pp"),
            traducir("Variación"),
        ],
    )


def _por_elemento(f, v, df, dim, metas, anio, anio_ant, acum, limite) -> Optional[dict]:
    if dim is None or dim not in df.columns:
        return None
    per = f.dt.to_period("M")
    meses = acum["meses"]
    p_act = [pd.Period(year=anio, month=n, freq="M") for n in meses]
    p_ant = [pd.Period(year=anio_ant, month=n, freq="M") for n in meses]
    clave = df[dim].astype("string")
    real = v[per.isin(p_act)].groupby(clave[per.isin(p_act)]).sum()
    real_ant = v[per.isin(p_ant)].groupby(clave[per.isin(p_ant)]).sum()
    meta = meta_ant = None
    if metas is not None and len(metas) and dim in metas.columns:
        mc = metas[dim].astype("string")
        meta = metas.loc[metas["_mes"].isin(p_act), "Meta"].groupby(mc[metas["_mes"].isin(p_act)]).sum()
        meta_ant = metas.loc[metas["_mes"].isin(p_ant), "Meta"].groupby(mc[metas["_mes"].isin(p_ant)]).sum()
    nombres = [n for n in real.index.union(real_ant.index) if pd.notna(n) and str(n).strip() not in ("", "nan", "<NA>")]
    filas = []
    for nombre in nombres:
        r, ra = float(real.get(nombre, 0.0)), float(real_ant.get(nombre, 0.0))
        m = float(meta.get(nombre, 0.0)) if meta is not None else 0.0
        ma = float(meta_ant.get(nombre, 0.0)) if meta_ant is not None else 0.0
        c, ca = (r / m if m > 0 else None), (ra / ma if ma > 0 else None)
        filas.append({"nombre": str(nombre), "real": r, "real_ant": ra, "var": (r / ra - 1) if ra > 0 else None,
                      "meta": m if m > 0 else None, "meta_ant": ma if ma > 0 else None,
                      "cumpl": c, "cumpl_ant": ca, "dif": (c - ca) if c is not None and ca is not None else None})
    if len(filas) < 2:
        return None
    con_meta = any(x["dif"] is not None for x in filas)
    # Peor primero: los que más cayeron frente a sí mismos el año pasado.
    clave_orden = (lambda x: (x["dif"] is None, x["dif"] if x["dif"] is not None else 0)) if con_meta else \
        (lambda x: (x["var"] is None, x["var"] if x["var"] is not None else 0))
    filas.sort(key=clave_orden)
    for x in filas:
        x.update({"real_txt": _fmt(x["real"]), "real_ant_txt": _fmt(x["real_ant"]),
                  "var_txt": (pct(0, 0) if abs(x["var"]) < 0.005 else _pct(x["var"], True)) if x["var"] is not None
                  else traducir("nuevo") if x["real"] and not x["real_ant"] else "—",
                  "cumpl_txt": _pct(x["cumpl"]) if x["cumpl"] is not None else "—",
                  "cumpl_ant_txt": _pct(x["cumpl_ant"]) if x["cumpl_ant"] is not None else "—",
                  "dif_txt": _puntos(x["dif"]), "tono_cumpl": _tono_meta(x["cumpl"]) if x["cumpl"] is not None else "",
                  "tono": _tono_puntos(x["dif"]) if con_meta else _tono(x["var"])})
    base = [x for x in filas if (x["dif"] if con_meta else x["var"]) is not None]
    mejoran = sum(1 for x in base if (x["dif"] if con_meta else x["var"]) >= 0)
    lectura = []
    if base:
        que = traducir("su cumplimiento") if con_meta else traducir("lo que hacen")
        lectura.append(traducir("Mejoran {medida} frente a {anio}: **{mejoran} de {total}**.",
                           medida=que,
                           anio=anio_ant,
                           mejoran=mejoran,
                           total=len(base)))
        peor, mejor = base[0], base[-1]
        if con_meta:
            if peor["dif"] < 0:
                lectura.append(traducir("El que más retrocede: **{nombre}**, de {anterior} a {actual} de su meta "
                            "({cambio}).",
                            nombre=peor['nombre'],
                            anterior=peor['cumpl_ant_txt'],
                            actual=peor['cumpl_txt'],
                            cambio=peor['dif_txt']))
            if mejor["dif"] > 0 and mejor is not peor:
                lectura.append(traducir("El que más mejora: **{nombre}**, de {anterior} a {actual} ({cambio}).",
                            nombre=mejor['nombre'],
                            anterior=mejor['cumpl_ant_txt'],
                            actual=mejor['cumpl_txt'],
                            cambio=mejor['dif_txt']))
        else:
            # Un cambio que se redondea a 0 % no es «el que más cae».
            if peor["var"] <= -0.005:
                lectura.append(traducir("El que más cae: **{nombre}** ({cambio}).",
                            nombre=peor['nombre'],
                            cambio=peor['var_txt']))
            if mejor["var"] >= 0.005 and mejor is not peor:
                lectura.append(traducir("El que más crece: **{nombre}** ({cambio}).",
                            nombre=mejor['nombre'],
                            cambio=mejor['var_txt']))
    return {"dim": str(dim), "con_meta": con_meta, "n": len(filas), "filas": filas[:limite],
            "resto": max(0, len(filas) - limite), "lectura": lectura}


def en_palabras(d: dict) -> str:
    """Por qué el cumplimiento cambió, sin jerga: cuánto se hizo frente al año anterior y cuánto se movió la meta.

    «Se hizo prácticamente lo mismo que en 2025. La meta subió un 7 %.» La meta solo se nombra si los mismos meses la
    traen en los dos años: si no, se compararían metas de meses distintos."""
    acum = d.get("acumulado")
    if not acum or acum.get("var") is None:
        return ""
    var, aa = acum["var"], d["anio_ant"]
    if abs(var) < 0.005:
        frase = traducir("Se hizo **prácticamente lo mismo** que en los mismos meses de {anterior} ({real}).",
                         anterior=aa, real=_fmt(acum["real"]))
    else:
        frase = traducir("Se hizo un **{cambio} más** que en los mismos meses de {anterior} ({real} contra {base})." if var > 0
                         else "Se hizo un **{cambio} menos** que en los mismos meses de {anterior} ({real} contra {base}).",
                         cambio=_pct(abs(var)), anterior=aa, real=_fmt(acum["real"]), base=_fmt(acum["real_ant"]))
    if acum.get("meta") and acum.get("meta_ant") and acum["con_meta"] == acum["con_meta_ant"] == len(acum["meses"]):
        meta = acum["meta"] / acum["meta_ant"] - 1
        frase += " " + (traducir("La meta fue casi la misma.") if abs(meta) < 0.005
                        else traducir("La meta **subió un {cambio}**." if meta > 0 else "La meta **bajó un {cambio}**.",
                                      cambio=_pct(abs(meta))))
    return frase


def _lectura(d: dict) -> dict:
    """Titular, estado, cifras y dos lecturas separadas: la de la ejecución y la del cumplimiento."""
    a, aa, acum = d["anio"], d["anio_ant"], d["acumulado"]
    ejec, cumpl, kpis = [], [], []
    estado, titular = "", ""
    if acum:
        rango = acum["rango"]
        if acum["var"] is not None:
            ejec.append(traducir("De {rango} de {anio} van **{actual}**, {cambio} frente a los mismos meses de "
                            "{anterior} ({base}).",
                            rango=rango,
                            anio=a,
                            actual=_fmt(acum['real']),
                            cambio=_pct(acum['var'], True),
                            anterior=aa,
                            base=_fmt(acum['real_ant'])))
            kpis.append(
                {
                    "clave": "aa_ejec",
                    "etiqueta": traducir("Ejecución {rango} {anio}", rango=rango, anio=a),
                    "valor": _fmt(acum["real"]),
                    "nota": traducir(
                        "{cambio} vs {real} de {anio}",
                        cambio=_pct(acum["var"], True),
                        real=_fmt(acum["real_ant"]),
                        anio=aa,
                    ),
                    "tono": _tono(acum["var"]),
                }
            )
        con_var = [m for m in d["meses"] if m["var"] is not None and not m["fuera_corte"]]
        if len(con_var) >= 2:
            peor, mejor_m = min(con_var, key=lambda m: m["var"]), max(con_var, key=lambda m: m["var"])
            if peor["var"] <= -0.005:
                ejec.append(traducir("El mes más flojo frente a {anio}: **{mes}** ({cambio}).",
                            anio=aa,
                            mes=peor['mes'],
                            cambio=_pct(peor['var'], True)))
            if mejor_m["var"] >= 0.005:
                ejec.append(traducir("El que más creció: **{mes}** ({cambio}).",
                            mes=mejor_m['mes'],
                            cambio=_pct(mejor_m['var'], True)))
        if acum["cumpl"] is not None:
            kpis.append(
                {
                    "clave": "aa_cumpl",
                    "etiqueta": traducir("Cumplimiento {anio}", anio=a),
                    "valor": _pct(acum["cumpl"]),
                    "nota": traducir("de la meta de {rango}", rango=rango),
                    "tono": _tono_meta(acum["cumpl"]),
                }
            )
        if acum["cumpl_ant"] is not None:
            kpis.append(
                {
                    "clave": "aa_cumpl_ant",
                    "etiqueta": traducir("Cumplimiento {anio}", anio=aa),
                    "valor": _pct(acum["cumpl_ant"]),
                    "nota": traducir("mismos meses ({rango})", rango=rango),
                    "tono": _tono_meta(acum["cumpl_ant"]),
                }
            )
        if acum["dif"] is not None:
            kpis.append(
                {
                    "clave": "aa_dif",
                    "etiqueta": traducir("Diferencia"),
                    "valor": _puntos(acum["dif"]),
                    "nota": traducir("cumplimiento {anio} vs {anterior}", anio=a, anterior=aa),
                    "tono": _tono_puntos(acum["dif"]),
                }
            )
            mejor, igual = acum["dif"] >= 0, abs(acum["dif"]) < IGUAL
            cumpl.append(
                traducir(
                    "Contra su meta, {anio} va en **{actual}** y {anterior} iba en **{base}** en esos "
                    "meses: ",
                    anio=a,
                    actual=_pct(acum["cumpl"]),
                    anterior=aa,
                    base=_pct(acum["cumpl_ant"]),
                )
                + (
                    traducir("prácticamente igual.")
                    if igual
                    else traducir(
                        "mejor por {diferencia}." if mejor else "peor por {diferencia}.",
                        diferencia=puntos(abs(acum["dif"]) * 100, 1, unidad="puntos").replace(",", "."),
                    )
                )
            )
            # Medio punto arriba o abajo no es una tendencia: manda cómo va contra su propia meta.
            estado = _tono_meta(acum["cumpl"]) if igual else _tono_puntos(acum["dif"])
            titular = traducir(
                "{anio} cumple el {cumplimiento} de su meta ({rango}), ",
                anio=a,
                cumplimiento=_pct(acum["cumpl"]),
                rango=rango,
            ) + (
                traducir("prácticamente igual que {anio} ({base}).", anio=aa, base=_pct(acum["cumpl_ant"]))
                if igual
                else traducir(
                    "por encima del {base} de {anio}." if mejor else "por debajo del {base} de {anio}.",
                    base=_pct(acum["cumpl_ant"]),
                    anio=aa,
                )
            )
        elif acum["cumpl"] is not None:
            cumpl.append(traducir("Contra su meta, {anio} va en **{cumplimiento}** ({rango}); {anterior} no tiene "
                            "meta para comparar el cumplimiento.",
                            anio=a,
                            cumplimiento=_pct(acum['cumpl']),
                            rango=rango,
                            anterior=aa))
        if acum["con_meta"] and acum["con_meta_ant"]:
            cumpl.append(
                traducir(
                    "Meses que cumplieron la meta: **{cumplen} de {total}** en {anio}, {cumplen_ant} de"
                    " {total_ant} en {anterior}.",
                    cumplen=acum["cumplidos"],
                    total=acum["con_meta"],
                    anio=a,
                    cumplen_ant=acum["cumplidos_ant"],
                    total_ant=acum["con_meta_ant"],
                    anterior=aa,
                )
            )
        con_dif = [m for m in d["meses"] if m["dif"] is not None and not m["fuera_corte"]]
        if len(con_dif) >= 2:
            peor = min(con_dif, key=lambda m: m["dif"])
            if peor["dif"] < -IGUAL:
                cumpl.append(traducir("Donde más se quedó frente a {anio}: **{mes}** ({base} → {actual}).",
                            anio=aa,
                            mes=peor['mes'],
                            base=_pct(peor['cumpl_ant']),
                            actual=_pct(peor['cumpl'])))
        if not titular and acum["var"] is not None:
            estado = _tono(acum["var"])
            titular = (traducir("De {rango}, {anio} va {cambio} frente a {anterior} ({real} contra {base}).",
                           rango=rango,
                           anio=a,
                           cambio=_pct(acum['var'], True),
                           anterior=aa,
                           real=_fmt(acum['real']),
                           base=_fmt(acum['real_ant'])))
    else:
        titular = traducir("Todavía no hay un mes completo de {anio} para comparar con {anterior}.",
                      anio=a,
                      anterior=aa)
    if d["en_curso"]:
        ejec.append(traducir("{mes} va a medias: se ve en punto hueco y no entra en el acumulado.",
                        mes=d['en_curso'].capitalize()))
    return {"titular": titular, "estado": estado, "kpis": kpis, "lectura": ejec + cumpl,
            "lectura_ejecucion": ejec, "lectura_cumplimiento": cumpl}
