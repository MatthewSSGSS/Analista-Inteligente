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

from typing import Optional

import pandas as pd

from .diagnostics import _fmt
from .resumen_dia import _mes_corto, _pct, _tono, _tono_meta

_MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


# Menos de medio punto de diferencia en el cumplimiento se lee como «igual».
IGUAL = 0.005


def _tono_puntos(dif: Optional[float]) -> str:
    """Diferencia de cumplimiento en puntos: subir es bien; bajar hasta 5 puntos, alerta; más, mal."""
    if dif is None:
        return ""
    return "bien" if dif >= -IGUAL else "alerta" if dif >= -0.05 else "mal"


def _puntos(dif: Optional[float]) -> str:
    return "—" if dif is None else f"{dif * 100:+.1f} pts"


def _rango(meses: list) -> str:
    if not meses:
        return ""
    return _MESES[meses[0] - 1] if len(meses) == 1 else f"{_MESES[meses[0] - 1]}–{_MESES[meses[-1] - 1]}"


def comparar_anios(f: pd.Series, v: pd.Series, mes_actual: pd.Period, parcial: bool,
                   metas: Optional[pd.DataFrame] = None, df: Optional[pd.DataFrame] = None,
                   dim=None, limite: int = 12) -> Optional[dict]:
    """Año del corte contra el anterior.

    `f` fechas, `v` valores (misma longitud que `df`), `mes_actual` el mes del corte y `parcial` si va
    a medias. `metas` es la tabla de metas del panel («_mes», «Meta» y atributos). Devuelve None si el
    año anterior no tiene datos.
    """
    anio, anio_ant = mes_actual.year, mes_actual.year - 1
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
        meta, meta_ant = (_meta(p) if p <= mes_actual else None), _meta(p_ant)
        cumpl = actual / meta if actual is not None and meta else None
        cumpl_ant = anterior / meta_ant if anterior is not None and meta_ant else None
        meses.append({
            "n": n, "mes": _MESES[n - 1], "parcial": es_parcial,
            "real": actual, "real_ant": anterior,
            "var": (actual / anterior - 1) if actual is not None and anterior and not es_parcial else None,
            "meta": meta, "meta_ant": meta_ant, "cumpl": cumpl if not es_parcial else None, "cumpl_ant": cumpl_ant,
            "dif": (cumpl - cumpl_ant) if cumpl is not None and cumpl_ant is not None and not es_parcial else None,
        })

    # Acumulado: meses completos del año en curso que también tienen dato el año anterior.
    cerrados = [m for m in meses if m["real"] is not None and not m["parcial"]]
    comparables = [m for m in cerrados if m["real_ant"] is not None]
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
              "hay_meta": any(m["meta"] or m["meta_ant"] for m in meses)}
    salida.update(_lectura(salida))
    return salida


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
                  "var_txt": ("0 %" if abs(x["var"]) < 0.005 else _pct(x["var"], True)) if x["var"] is not None else "nuevo" if x["real"] and not x["real_ant"] else "—",
                  "cumpl_txt": _pct(x["cumpl"]) if x["cumpl"] is not None else "—",
                  "cumpl_ant_txt": _pct(x["cumpl_ant"]) if x["cumpl_ant"] is not None else "—",
                  "dif_txt": _puntos(x["dif"]), "tono_cumpl": _tono_meta(x["cumpl"]) if x["cumpl"] is not None else "",
                  "tono": _tono_puntos(x["dif"]) if con_meta else _tono(x["var"])})
    base = [x for x in filas if (x["dif"] if con_meta else x["var"]) is not None]
    mejoran = sum(1 for x in base if (x["dif"] if con_meta else x["var"]) >= 0)
    lectura = []
    if base:
        que = "su cumplimiento" if con_meta else "lo que hacen"
        lectura.append(f"Mejoran {que} frente a {anio_ant}: **{mejoran} de {len(base)}**.")
        peor, mejor = base[0], base[-1]
        if con_meta:
            if peor["dif"] < 0:
                lectura.append(f"El que más retrocede: **{peor['nombre']}**, de {peor['cumpl_ant_txt']} a "
                               f"{peor['cumpl_txt']} de su meta ({peor['dif_txt']}).")
            if mejor["dif"] > 0 and mejor is not peor:
                lectura.append(f"El que más mejora: **{mejor['nombre']}**, de {mejor['cumpl_ant_txt']} a "
                               f"{mejor['cumpl_txt']} ({mejor['dif_txt']}).")
        else:
            # Un cambio que se redondea a 0 % no es «el que más cae».
            if peor["var"] <= -0.005:
                lectura.append(f"El que más cae: **{peor['nombre']}** ({peor['var_txt']}).")
            if mejor["var"] >= 0.005 and mejor is not peor:
                lectura.append(f"El que más crece: **{mejor['nombre']}** ({mejor['var_txt']}).")
    return {"dim": str(dim), "con_meta": con_meta, "n": len(filas), "filas": filas[:limite],
            "resto": max(0, len(filas) - limite), "lectura": lectura}


def _lectura(d: dict) -> dict:
    """Titular, estado, cifras y dos lecturas separadas: la de la ejecución y la del cumplimiento."""
    a, aa, acum = d["anio"], d["anio_ant"], d["acumulado"]
    ejec, cumpl, kpis = [], [], []
    estado, titular = "", ""
    if acum:
        rango = acum["rango"]
        if acum["var"] is not None:
            ejec.append(f"De {rango} de {a} van **{_fmt(acum['real'])}**, {_pct(acum['var'], True)} frente a los "
                        f"mismos meses de {aa} ({_fmt(acum['real_ant'])}).")
            kpis.append({"etiqueta": f"Ejecución {rango} {a}", "valor": _fmt(acum["real"]),
                         "nota": f"{_pct(acum['var'], True)} vs {_fmt(acum['real_ant'])} de {aa}",
                         "tono": _tono(acum["var"])})
        con_var = [m for m in d["meses"] if m["var"] is not None]
        if len(con_var) >= 2:
            peor, mejor_m = min(con_var, key=lambda m: m["var"]), max(con_var, key=lambda m: m["var"])
            if peor["var"] <= -0.005:
                ejec.append(f"El mes más flojo frente a {aa}: **{peor['mes']}** ({_pct(peor['var'], True)}).")
            if mejor_m["var"] >= 0.005:
                ejec.append(f"El que más creció: **{mejor_m['mes']}** ({_pct(mejor_m['var'], True)}).")
        if acum["cumpl"] is not None:
            kpis.append({"etiqueta": f"Cumplimiento {a}", "valor": _pct(acum["cumpl"]),
                         "nota": f"de la meta de {rango}", "tono": _tono_meta(acum["cumpl"])})
        if acum["cumpl_ant"] is not None:
            kpis.append({"etiqueta": f"Cumplimiento {aa}", "valor": _pct(acum["cumpl_ant"]),
                         "nota": f"mismos meses ({rango})", "tono": _tono_meta(acum["cumpl_ant"])})
        if acum["dif"] is not None:
            kpis.append({"etiqueta": "Diferencia", "valor": _puntos(acum["dif"]),
                         "nota": f"cumplimiento {a} vs {aa}", "tono": _tono_puntos(acum["dif"])})
            mejor, igual = acum["dif"] >= 0, abs(acum["dif"]) < IGUAL
            cumpl.append(f"Contra su meta, {a} va en **{_pct(acum['cumpl'])}** y {aa} iba en "
                         f"**{_pct(acum['cumpl_ant'])}** en esos meses: "
                         + ("prácticamente igual." if igual else
                            f"{'mejor' if mejor else 'peor'} por {abs(acum['dif']) * 100:.1f} puntos."))
            # Medio punto arriba o abajo no es una tendencia: manda cómo va contra su propia meta.
            estado = _tono_meta(acum["cumpl"]) if igual else _tono_puntos(acum["dif"])
            titular = (f"{a} cumple el {_pct(acum['cumpl'])} de su meta ({rango}), "
                       + (f"prácticamente igual que {aa} ({_pct(acum['cumpl_ant'])})." if igual else
                          f"{'por encima' if mejor else 'por debajo'} del {_pct(acum['cumpl_ant'])} de {aa}."))
        elif acum["cumpl"] is not None:
            cumpl.append(f"Contra su meta, {a} va en **{_pct(acum['cumpl'])}** ({rango}); {aa} no tiene meta "
                         "para comparar el cumplimiento.")
        if acum["con_meta"] and acum["con_meta_ant"]:
            cumpl.append(f"Meses que cumplieron la meta: **{acum['cumplidos']} de {acum['con_meta']}** en {a}, "
                         f"{acum['cumplidos_ant']} de {acum['con_meta_ant']} en {aa}.")
        con_dif = [m for m in d["meses"] if m["dif"] is not None]
        if len(con_dif) >= 2:
            peor = min(con_dif, key=lambda m: m["dif"])
            if peor["dif"] < -IGUAL:
                cumpl.append(f"Donde más se quedó frente a {aa}: **{peor['mes']}** ({_pct(peor['cumpl_ant'])} → "
                             f"{_pct(peor['cumpl'])}).")
        if not titular and acum["var"] is not None:
            estado = _tono(acum["var"])
            titular = (f"De {rango}, {a} va {_pct(acum['var'], True)} frente a {aa} "
                       f"({_fmt(acum['real'])} contra {_fmt(acum['real_ant'])}).")
    else:
        titular = f"Todavía no hay un mes completo de {a} para comparar con {aa}."
    if d["en_curso"]:
        ejec.append(f"{d['en_curso'].capitalize()} va a medias: se ve rayado y no entra en el acumulado.")
    return {"titular": titular, "estado": estado, "kpis": kpis, "lectura": ejec + cumpl,
            "lectura_ejecucion": ejec, "lectura_cumplimiento": cumpl}
