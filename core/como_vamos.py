"""«¿Cómo vamos?» y «¿Cómo van las metas?»: el informe que se arma cada día.

Dos preguntas que el área responde a mano todos los días, con una tabla
dinámica y una calculadora:

**¿Cómo vamos?** (el mes en curso, al día del corte)
- cuánto se lleva y qué parte de la meta del mes es;
- cuánto *debería* llevarse a esta altura. No se supone que el mes es
  parejo: si en los meses anteriores al día 18 se llevaba el 48 % del mes
  (porque se vende más al final), eso es lo esperado. Si no hay historia
  diaria, se reparte por días calendario o hábiles, y se dice cuál se usó;
- dónde cerraría el mes a este ritmo, cuánto falta y cuánto es por día;
- frente al mes anterior y al mismo mes del año pasado **al mismo día**
  (comparar 18 días contra un mes entero es la comparación tramposa de siempre);
- lo mismo por la dimensión que se elija (región, supervisor, asesor…), con
  semáforo, sobre TODOS los del grupo visible (regla del proyecto: la
  referencia es el grupo completo).

**¿Cómo van las metas?** (mes a mes)
- cumplimiento del mes en curso y del último mes cerrado, por dimensión;
- el acumulado del año contra la meta acumulada a la fecha;
- cuántos meses cumplió cada uno y su racha.

Las metas pueden venir de otro archivo (`core/consolidar.py`, al grano en
que se fijaron) o de una columna de la misma tabla (`metas_de_tabla`), incluso
repetida en cada fila del asesor: se detecta y no se suma de más.

Sin Streamlit.
"""
from __future__ import annotations

from .gramatica import singular

from typing import Optional

import numpy as np
import pandas as pd

from .diagnostics import _fmt, _mes
from .idioma import fecha_larga, pct as porcentaje, puntos, t as traducir, unir_lista

CONTEO = "Registros"
MODOS = {
    "historico": "Según cómo se vende normalmente (meses anteriores)",
    "calendario": "Parejo por días calendario",
    "habiles_ls": "Días hábiles (lunes a sábado)",
    "habiles_lv": "Días hábiles (lunes a viernes)",
}
AL_DIA, CERCA, ATRASADO, SIN_META = "✅ Al día", "🟡 Cerca", "🔴 Atrasado", "⚪ Sin meta"
UMBRAL_CERCA = 0.9          # 90 % de lo esperado: «cerca»
MESES_CURVA = 6


# ── Utilidades ────────────────────────────────────────────────────────────
def _pct(v) -> str:
    return "—" if v is None or pd.isna(v) or not np.isfinite(v) else porcentaje(v * 100, 0)


def _real(df: pd.DataFrame, metrica: str) -> pd.Series:
    if metrica == CONTEO or metrica not in df.columns:
        return pd.Series(1.0, index=df.index)
    return pd.to_numeric(df[metrica], errors="coerce").fillna(0.0)


def _dia_txt(t: pd.Timestamp) -> str:
    return fecha_larga(t, con_anio=False)


def _habiles(anio: int, mes: int, hasta_dia: int, sabado: bool) -> int:
    dias = pd.date_range(pd.Timestamp(anio, mes, 1), periods=hasta_dia, freq="D")
    limite = 5 if sabado else 4
    return int((dias.dayofweek <= limite).sum())


# ── Corte ─────────────────────────────────────────────────────────────────
def corte(df: pd.DataFrame, fecha: str, metrica: str) -> Optional[dict]:
    """Hasta qué día llegan los datos y si el último mes está a medias."""
    if not fecha or fecha not in df.columns:
        return None
    f = pd.to_datetime(df[fecha], errors="coerce")
    valores = _real(df, metrica)
    validas = f[(valores != 0) & f.notna()]
    if validas.empty:
        validas = f.dropna()
    if validas.empty:
        return None
    ultimo = validas.max().normalize()
    mes = ultimo.to_period("M")
    del_mes = f[f.dt.to_period("M") == mes]
    dias_distintos = del_mes.dt.day.nunique()
    # Datos diarios: el mes trae varios días distintos, o solo un día que no es el 1 (un corte).
    diario = dias_distintos >= 3 or (dias_distintos >= 1 and ultimo.day != 1)
    dias_mes = int(ultimo.days_in_month)
    parcial = diario and ultimo.day < dias_mes
    return {"fecha": ultimo, "mes": mes, "dia": int(ultimo.day), "dias_mes": dias_mes, "parcial": bool(parcial),
            "diario": bool(diario), "texto": _dia_txt(ultimo) if diario else _mes(mes.to_timestamp())}


def _dias_por_mes(f: pd.Series) -> pd.Series:
    """Cuántos días distintos trae cada mes: con 1 solo, ese mes es mensual."""
    x = pd.DataFrame({"m": f.dt.to_period("M"), "d": f.dt.day}).dropna()
    return x.groupby("m")["d"].nunique()


def ritmo(df: pd.DataFrame, fecha: str, metrica: str, c: dict, modo: str = "historico") -> dict:
    """Qué parte del mes debería llevarse al día del corte.

    `historico`: la mediana, en los meses anteriores con datos diarios, de lo
    que se llevaba a la misma altura del mes. Sin historia suficiente cae a
    días calendario, y lo dice."""
    if not c["parcial"]:
        return {"parte": 1.0, "modo": "cerrado", "como": traducir("el mes está completo"), "lineal": 1.0}
    lineal = c["dia"] / c["dias_mes"]
    if modo in ("habiles_ls", "habiles_lv"):
        sab = modo == "habiles_ls"
        y, m = c["mes"].year, c["mes"].month
        hechos, total = _habiles(y, m, c["dia"], sab), _habiles(y, m, c["dias_mes"], sab)
        parte = hechos / total if total else lineal
        return {"parte": parte, "modo": modo, "lineal": lineal,
                "como": traducir("{hechos} de {total} días hábiles ({semana})",
                            hechos=hechos,
                            total=total,
                            semana=traducir("lunes a sábado" if sab else "lunes a viernes")),
                "dias_restantes": max(total - hechos, 0)}
    if modo == "historico":
        f = pd.to_datetime(df[fecha], errors="coerce")
        valores = _real(df, metrica)
        dias = _dias_por_mes(f)
        partes = []
        for mes in sorted(dias.index, reverse=True):
            if mes >= c["mes"] or dias.get(mes, 0) < 10:
                continue
            del_mes = f.dt.to_period("M") == mes
            total = float(valores[del_mes].sum())
            if total <= 0:
                continue
            dias_mes = mes.days_in_month
            equivalente = max(1, round(c["dia"] / c["dias_mes"] * dias_mes))
            hasta = float(valores[del_mes & (f.dt.day <= equivalente)].sum())
            partes.append(hasta / total)
            if len(partes) >= MESES_CURVA:
                break
        if len(partes) >= 2:
            parte = float(np.median(partes))
            return {"parte": parte, "modo": "historico", "lineal": lineal, "meses": len(partes),
                    "como": (traducir("es lo que se llevaba al día {dia} en los últimos {meses} meses; parejo por "
                            "días sería el {parte}",
                            dia=c['dia'],
                            meses=len(partes),
                            parte=_pct(lineal)))}
        modo_real = "calendario"
        nota = traducir(("; no hay al menos 2 meses anteriores con datos diarios para ver cómo se vende "
            "normalmente"))
    else:
        modo_real, nota = "calendario", ""
    return {"parte": lineal, "modo": modo_real, "lineal": lineal,
            "como": traducir("{dia} de {total} días del mes{nota}",
                        dia=c['dia'],
                        total=c['dias_mes'],
                        nota=nota)}


# ── Metas ─────────────────────────────────────────────────────────────────
def metas_de_tabla(df: pd.DataFrame, fecha: str, meta_col: str, dims: list) -> tuple[Optional[pd.DataFrame], str]:
    """Las metas de una columna de la misma tabla, una por (elemento, mes).

    Si la meta se repite en cada fila del asesor (lo normal en una base
    exportada), sumarla la multiplica: se busca la dimensión en la que la
    meta es constante dentro de cada mes y se toma una vez por elemento."""
    if meta_col not in df.columns or not fecha:
        return None, ""
    x = df[[c for c in dims if c in df.columns] + [fecha, meta_col]].copy()
    x["_mes"] = pd.to_datetime(x[fecha], errors="coerce").dt.to_period("M")
    x["Meta"] = pd.to_numeric(x[meta_col], errors="coerce")
    x = x.dropna(subset=["_mes", "Meta"])
    if x.empty:
        return None, ""
    candidatas = sorted([d for d in dims if d in x.columns], key=lambda d: -x[d].nunique())
    for d in candidatas:
        g = x.groupby([d, "_mes"], observed=True)["Meta"]
        constante = (g.nunique() <= 1).mean()
        filas = g.size()
        if constante >= 0.95 and (filas > 1).mean() >= 0.3:
            metas = g.first().reset_index()
            for otro in dims:
                if otro != d and otro in x.columns:
                    dep = x.groupby(d, observed=True)[otro].nunique()
                    if (dep <= 1).mean() >= 0.95:
                        mapa = x.dropna(subset=[otro]).drop_duplicates(d).set_index(d)[otro]
                        metas[otro] = metas[d].map(mapa)
            return metas, (
                traducir(
                    "«{meta}» se repite en cada fila de cada «{grupo}»: se tomó una vez por «{clave}»"
                    " y mes (sumarla la habría multiplicado)",
                    meta=meta_col,
                    grupo=d,
                    clave=d,
                )
            )
    metas = x.groupby([c for c in dims if c in x.columns] + ["_mes"], observed=True, dropna=False)["Meta"] \
        .sum().reset_index()
    return metas, traducir("«{meta}» se sumó fila a fila", meta=meta_col)


def recortar_metas(metas: pd.DataFrame, filtros: dict) -> tuple[Optional[pd.DataFrame], list]:
    """Aplica a las metas los filtros de la barra lateral. Un filtro sobre una
    columna que la meta no tiene (producto, cuando la meta es por asesor) no
    se puede aplicar: entonces no hay meta comparable y se dice."""
    from .filter_engine import apply_filters

    reglas = {c: r for c, r in (filtros or {}).items() if not str(c).startswith("__")}
    sin_columna = [c for c in reglas if c not in metas.columns]
    if sin_columna:
        return None, sin_columna
    return apply_filters(metas, reglas), []


def dimension_sugerida(df: pd.DataFrame, schema: dict, metas: Optional[pd.DataFrame] = None) -> Optional[str]:
    """Por dónde desglosar el informe si nadie elige: una columna de la meta
    (supervisor, región) con pocos valores; si no, una categoría con 2-30."""
    fechas = set(schema.get("dates", []))
    candidatas = [c for c in df.columns if c in set(schema.get("categorical", [])) | set(schema.get("ids", []))
                  and c not in fechas]
    def _n(c):
        return df[c].nunique(dropna=True)

    def _orden(c):
        # A igual cantidad de valores («Cod asesor» y «Asesor»), el nombre: «A105» no le dice nada a nadie.
        codigo = df[c].dropna().head(200).astype(str).str.contains(r"\d").all()
        return abs(_n(c) - 8), _n(c), bool(codigo)

    con_meta = [c for c in candidatas if metas is not None and c in metas.columns and 2 <= _n(c) <= 30]
    if con_meta:
        return min(con_meta, key=_orden)
    otras = [c for c in candidatas if 2 <= _n(c) <= 30]
    return min(otras, key=_orden) if otras else None


# ── ¿Cómo vamos? ──────────────────────────────────────────────────────────
def _estado(cumpl, esperado) -> str:
    if cumpl is None or pd.isna(cumpl) or esperado is None:
        return SIN_META
    if cumpl >= esperado - 1e-9:
        return AL_DIA
    if cumpl >= esperado * UMBRAL_CERCA:
        return CERCA
    return ATRASADO


def _mismo_corte(f: pd.Series, valores: pd.Series, mes: pd.Period, c: dict, dias: pd.Series) -> tuple[pd.Series, str]:
    """Máscara de las filas de `mes` hasta el día equivalente al corte."""
    en_mes = f.dt.to_period("M") == mes
    if not c["parcial"]:
        return en_mes, traducir("mes completo")
    if dias.get(mes, 0) < 3:
        return pd.Series(False, index=f.index), traducir("sin datos diarios")
    tope = min(c["dia"], mes.days_in_month)
    return en_mes & (f.dt.day <= tope), traducir("al día {dia}", dia=tope)


def como_vamos(df: pd.DataFrame, fecha: str, metrica: str, metas: Optional[pd.DataFrame] = None,
               dim: Optional[str] = None, modo: str = "historico") -> Optional[dict]:
    """El informe del mes en curso. `metas` = tabla con «_mes», «Meta» y las
    columnas por las que se fijó (y sus atributos), ya filtrada."""
    from .sin_cruce import sin_actor
    df = sin_actor(df)
    metas = sin_actor(metas) if metas is not None else None
    c = corte(df, fecha, metrica)
    if c is None:
        return None
    r = ritmo(df, fecha, metrica, c, modo)
    f = pd.to_datetime(df[fecha], errors="coerce")
    valores = _real(df, metrica)
    dias = _dias_por_mes(f)
    en_mes = f.dt.to_period("M") == c["mes"]
    anterior, anio_pasado = c["mes"] - 1, c["mes"] - 12
    m_ant, como_ant = _mismo_corte(f, valores, anterior, c, dias)
    m_aa, como_aa = _mismo_corte(f, valores, anio_pasado, c, dias)

    metas_mes = None
    if metas is not None and len(metas):
        metas_mes = metas[metas["_mes"] == c["mes"]]
        if metas_mes.empty:
            metas_mes = None

    total = _fila(valores[en_mes].sum(), None if metas_mes is None else float(metas_mes["Meta"].sum()),
                  valores[m_ant].sum() if m_ant.any() else None, valores[m_aa].sum() if m_aa.any() else None, r, c)
    total["nombre"] = "Total"

    por_dim = None
    if dim and dim in df.columns:
        claves = df[dim].astype(object)
        real_d = valores[en_mes].groupby(claves[en_mes]).sum()
        ant_d = valores[m_ant].groupby(claves[m_ant]).sum() if m_ant.any() else pd.Series(dtype=float)
        aa_d = valores[m_aa].groupby(claves[m_aa]).sum() if m_aa.any() else pd.Series(dtype=float)
        meta_d = None
        if metas_mes is not None and dim in metas_mes.columns:
            metas_dim = metas_mes[metas_mes[dim].notna()]
            meta_d = metas_dim.groupby(metas_dim[dim].astype(object))["Meta"].sum()
        nombres = list(dict.fromkeys(list(real_d.index) + (list(meta_d.index) if meta_d is not None else [])))
        filas = []
        for n in nombres:
            fila = _fila(float(real_d.get(n, 0.0)), None if meta_d is None or n not in meta_d.index else float(meta_d[n]),
                         float(ant_d.get(n, 0.0)) if m_ant.any() else None,
                         float(aa_d.get(n, 0.0)) if m_aa.any() else None, r, c)
            fila["nombre"] = n
            filas.append(fila)
        por_dim = pd.DataFrame(filas)
        if len(por_dim):
            orden = por_dim["cumplimiento"].fillna(-1) if por_dim["cumplimiento"].notna().any() else por_dim["real"]
            por_dim = por_dim.assign(_o=orden).sort_values("_o", ascending=False).drop(columns="_o") \
                .reset_index(drop=True)
    sin_meta_por_dim = metas_mes is not None and dim and dim not in metas_mes.columns
    salida = {"corte": c, "ritmo": r, "total": total, "por_dim": por_dim, "dim": dim, "metrica": metrica,
              "mes_anterior": anterior, "como_anterior": como_ant, "anio_pasado": anio_pasado, "como_aa": como_aa,
              "hay_meta": metas_mes is not None, "meta_por_dim": bool(metas_mes is not None and not sin_meta_por_dim)}
    salida["serie_diaria"] = _serie_diaria(f, valores, c, dias)
    if salida["serie_diaria"] is not None and total["meta"]:
        curva = curva_del_mes(f, valores, c, dias, r["modo"])
        pace = pd.DataFrame({"dia": range(1, c["dias_mes"] + 1), "serie": "meta",  # idioma: no
                             "acumulado": [total["meta"] * p for p in curva]})
        salida["serie_diaria"] = pd.concat([salida["serie_diaria"], pace], ignore_index=True)
    salida["frases"] = _frases(salida)
    return salida


def _fila(real, meta, ant, aa, r, c) -> dict:
    real = float(real)
    parte = r["parte"]
    restantes = r.get("dias_restantes", c["dias_mes"] - c["dia"] if c["parcial"] else 0)
    fila = {"real": real, "meta": meta, "cumplimiento": None, "esperado": parte if meta else None,
            "deberia": meta * parte if meta else None, "diferencia": None, "proyeccion": None,
            "cumplimiento_proyectado": None, "falta": None, "por_dia": None, "ritmo_dia": None,
            "anterior": ant, "var_anterior": None, "anio_pasado": aa, "var_aa": None, "estado": SIN_META}
    if c["parcial"] and parte > 0.03:
        fila["proyeccion"] = real / parte
    elif not c["parcial"]:
        fila["proyeccion"] = real
    if c["parcial"] and c["dia"]:
        fila["ritmo_dia"] = real / c["dia"]
    if meta:
        fila["cumplimiento"] = real / meta
        fila["diferencia"] = real - meta * parte
        fila["falta"] = max(meta - real, 0.0)
        if fila["proyeccion"] is not None:
            fila["cumplimiento_proyectado"] = fila["proyeccion"] / meta
        if restantes:
            fila["por_dia"] = fila["falta"] / restantes
        fila["estado"] = _estado(fila["cumplimiento"], parte)
    if ant:
        fila["var_anterior"] = real / ant - 1
    if aa:
        fila["var_aa"] = real / aa - 1
    return fila


def curva_del_mes(f: pd.Series, valores: pd.Series, c: dict, dias: pd.Series, modo: str) -> list[float]:
    """Qué parte del mes se lleva cada día (1…fin de mes), para dibujar por
    dónde debería ir la meta: la curva de los meses anteriores, o pareja."""
    n = c["dias_mes"]
    if modo in ("habiles_ls", "habiles_lv"):
        sab = modo == "habiles_ls"
        y, m = c["mes"].year, c["mes"].month
        total = _habiles(y, m, n, sab) or n
        return [_habiles(y, m, d, sab) / total for d in range(1, n + 1)]
    if modo == "historico":
        curvas = []
        for mes in sorted(dias.index, reverse=True):
            if mes >= c["mes"] or dias.get(mes, 0) < 10:
                continue
            m_ = f.dt.to_period("M") == mes
            total = float(valores[m_].sum())
            if total <= 0:
                continue
            por_dia = valores[m_].groupby(f[m_].dt.day).sum().reindex(range(1, mes.days_in_month + 1), fill_value=0)
            acum = por_dia.cumsum() / total
            curvas.append([float(acum.iloc[min(len(acum) - 1, max(0, round(d / n * len(acum)) - 1))])
                           for d in range(1, n + 1)])
            if len(curvas) >= MESES_CURVA:
                break
        if len(curvas) >= 2:
            return list(np.median(np.array(curvas), axis=0))
    return [d / n for d in range(1, n + 1)]


def _serie_diaria(f, valores, c, dias) -> Optional[pd.DataFrame]:
    """Acumulado por día del mes en curso y del anterior, para el gráfico.
    Si el mes en curso llegó como un corte (todo en un día), es un punto."""
    if not c["diario"] or not c["parcial"]:
        return None
    filas = []
    for etiqueta, mes in (("actual", c["mes"]), ("anterior", c["mes"] - 1)):
        m = f.dt.to_period("M") == mes
        if etiqueta == "actual" and dias.get(mes, 0) < 3:
            filas.append({"dia": c["dia"], "serie": etiqueta, "acumulado": float(valores[m].sum())})
            continue
        if dias.get(mes, 0) < 3:
            continue
        por_dia = valores[m].groupby(f[m].dt.day).sum()
        por_dia = por_dia.reindex(range(1, (c["dia"] if etiqueta == "actual" else mes.days_in_month) + 1),
                                  fill_value=0).cumsum()
        filas += [{"dia": d, "serie": etiqueta, "acumulado": float(v)} for d, v in por_dia.items()]
    return pd.DataFrame(filas) if filas else None


def _frases(s: dict) -> list[str]:
    c, r, t = s["corte"], s["ritmo"], s["total"]
    met = traducir(CONTEO) if s["metrica"] == CONTEO else s["metrica"]
    frases = []
    cuando = (
        traducir("Al {fecha}", fecha=c["texto"])
        if c["parcial"]
        else traducir("En {mes}", mes=_mes(c["mes"].to_timestamp()))
    )
    if t["meta"]:
        base = traducir("{fecha} van **{real}** de {metrica}: el **{cumplimiento}** de la meta del mes ({meta}).",
                   fecha=cuando,
                   real=_fmt(t['real']),
                   metrica=met,
                   cumplimiento=_pct(t['cumplimiento']),
                   meta=_fmt(t['meta']))
        if c["parcial"]:
            dif = t["cumplimiento"] - r["parte"]
            plantilla = (
                " A esta altura se debería llevar el {esperado} ({ritmo}): van **{diferencia} adelante**."
                if dif >= 0 else
                " A esta altura se debería llevar el {esperado} ({ritmo}): van **{diferencia} atrás**."
            )
            base += traducir(plantilla, esperado=_pct(r["parte"]), ritmo=r["como"],
                             diferencia=puntos(abs(dif) * 100, 0, unidad="puntos"))
        frases.append(base)
        if c["parcial"] and t["proyeccion"] is not None:
            if t["cumplimiento_proyectado"] >= 1:
                frases.append(traducir("A este ritmo cierran en **{cierre}**: el {cumplimiento} de la meta.",
                            cierre=_fmt(t['proyeccion']),
                            cumplimiento=_pct(t['cumplimiento_proyectado'])))
            else:
                cierre = traducir(
                    "A este ritmo cierran en **{cierre}** ({cumplimiento} de la meta): no alcanza. "
                    "Faltan **{falta}**, **{diario} por día**",
                    cierre=_fmt(t["proyeccion"]), cumplimiento=_pct(t["cumplimiento_proyectado"]),
                    falta=_fmt(t["falta"]), diario=_fmt(t["por_dia"]),
                )
                if t.get("ritmo_dia"):
                    cierre += traducir(" (hoy van a {ritmo} por día)", ritmo=_fmt(t["ritmo_dia"]))
                frases.append(cierre + ".")
    else:
        frases.append(
            traducir("{fecha} van **{real}** de {metrica}.", fecha=cuando, real=_fmt(t["real"]), metrica=met)
            + (
                traducir(
                    " A este ritmo el mes cerraría en **{cierre}** ({ritmo}).",
                    cierre=_fmt(t["proyeccion"]),
                    ritmo=r["como"],
                )
                if c["parcial"] and t["proyeccion"] is not None
                else ""
            )
            + traducir(" No hay meta cargada para este mes.")
        )
    if t["var_anterior"] is not None:
        frases.append(traducir("Frente a {mes} {corte}: **{cambio}** ({real}).",
                          mes=_mes(s['mes_anterior'].to_timestamp()),
                          corte=s['como_anterior'],
                          cambio=porcentaje(t['var_anterior'] * 100, 0, signo=True),
                          real=_fmt(t['anterior'])))
    if t["var_aa"] is not None:
        frases.append(traducir("Frente a {mes} {corte}: **{cambio}**.",
                          mes=_mes(s['anio_pasado'].to_timestamp()),
                          corte=s['como_aa'],
                          cambio=porcentaje(t['var_aa'] * 100, 0, signo=True)))
    pdim = s.get("por_dim")
    if pdim is not None and len(pdim) and s["meta_por_dim"]:
        con_meta = pdim[pdim["meta"].notna() & (pdim["meta"] > 0)]
        if len(con_meta):
            al_dia = int((con_meta["estado"] == AL_DIA).sum())
            frases.append(traducir("Por {dimension}: **{aldia} de {total}** van al día.",
                            dimension=singular(s['dim']),
                            aldia=al_dia,
                            total=len(con_meta)))
            atras = con_meta[con_meta["estado"] == ATRASADO].sort_values("cumplimiento")
            if len(atras):
                lista = ", ".join(f"{n} ({_pct(v)})" for n, v in zip(atras["nombre"].head(3), atras["cumplimiento"].head(3)))
                frases.append(
                    traducir("Los más atrasados: {lista}", lista=lista)
                    + (
                        traducir(", contra el {esperado} esperado.", esperado=_pct(r["parte"]))
                        if c["parcial"]
                        else "."
                    )
                )
            falta_total = float(con_meta["falta"].fillna(0).sum())
            if falta_total > 0 and len(con_meta) >= 4:
                top = con_meta.sort_values("falta", ascending=False).head(2)
                parte = float(top["falta"].sum()) / falta_total
                if parte >= 0.4:
                    frases.append(
                        traducir(
                            "{nombres} explican el **{parte}** de lo que falta para la meta: ahí está "
                            "la mayor parte del esfuerzo.",
                            nombres=unir_lista(map(str, top["nombre"])),
                            parte=_pct(parte),
                        )
                    )
        sin = pdim[pdim["meta"].isna() & (pdim["real"] != 0)]
        if len(sin):
            frases.append(traducir("{cantidad} {dimension} con resultado y sin meta: {nombres}",
                            cantidad=len(sin),
                            dimension=s['dim'],
                            nombres=', '.join((str(n) for n in sin['nombre'].head(4))))
                          + ("…" if len(sin) > 4 else "") + ".")
    elif pdim is not None and len(pdim) and s["hay_meta"] and not s["meta_por_dim"]:
        frases.append(
            traducir(
                "La meta no está fijada por «{columna}»: por {dimension} se muestra lo real, sin meta.",
                columna=s["dim"],
                dimension=singular(s["dim"]),
            )
        )
    return frases


# ── ¿Cómo van las metas? ──────────────────────────────────────────────────
def tablero_metas(df: pd.DataFrame, fecha: str, metrica: str, metas: pd.DataFrame, dim: Optional[str],
                  modo: str = "historico") -> Optional[dict]:
    """Cumplimiento mes a mes por `dim` (o total): mes en curso, último cerrado,
    acumulado del año contra la meta a la fecha, meses cumplidos y racha."""
    if metas is None or metas.empty or not fecha:
        return None
    c = corte(df, fecha, metrica)
    if c is None:
        return None
    r = ritmo(df, fecha, metrica, c, modo)
    f = pd.to_datetime(df[fecha], errors="coerce")
    valores = _real(df, metrica)
    usar_dim = dim if dim and dim in df.columns and dim in metas.columns else None
    clave_df = df[usar_dim].astype(object).where(df[usar_dim].notna(), "(vacío)") if usar_dim else \
        pd.Series("Total", index=df.index)
    clave_m = metas[usar_dim].astype(object).where(metas[usar_dim].notna(), "(vacío)") if usar_dim else \
        pd.Series("Total", index=metas.index)
    real = valores.groupby([clave_df, f.dt.to_period("M")]).sum()
    real.index.names = ["nombre", "_mes"]
    meta = metas.groupby([clave_m, metas["_mes"]])["Meta"].sum()
    meta.index.names = ["nombre", "_mes"]
    tabla = pd.concat([real.rename("real"), meta.rename("meta")], axis=1).reset_index()
    tabla = tabla[tabla["_mes"] <= c["mes"]]
    tabla["real"] = tabla["real"].fillna(0.0)
    con_meta = tabla[tabla["meta"].notna() & (tabla["meta"] > 0)].copy()
    if con_meta.empty:
        return None
    con_meta["cumplimiento"] = con_meta["real"] / con_meta["meta"]
    meses = sorted(con_meta["_mes"].unique())
    cerrados = [m for m in meses if m < c["mes"] or not c["parcial"]]
    ultimo_cerrado = cerrados[-1] if cerrados else None
    anio = c["mes"].year
    filas = []
    for nombre, g in con_meta.groupby("nombre", sort=False):
        g = g.set_index("_mes").sort_index()
        actual = g.loc[c["mes"]] if c["mes"] in g.index else None
        cerr = g[[m in cerrados for m in g.index]]
        cumplidos = cerr["cumplimiento"] >= 1
        racha, signo = 0, None
        for v in reversed(cumplidos.tolist()):
            if signo is None:
                signo = v
            if v != signo:
                break
            racha += 1
        del_anio = g[[m.year == anio for m in g.index]]
        meta_a_la_fecha = float(del_anio["meta"].sum())
        if actual is not None and c["parcial"]:
            meta_a_la_fecha -= float(actual["meta"]) * (1 - r["parte"])
        fila = {
            "nombre": nombre,
            "meta_mes": float(actual["meta"]) if actual is not None else None,
            "real_mes": float(actual["real"]) if actual is not None else None,
            "cumplimiento_mes": float(actual["cumplimiento"]) if actual is not None else None,
            "cumplimiento_cerrado": float(g.loc[ultimo_cerrado, "cumplimiento"]) if ultimo_cerrado in g.index else None,
            "real_anio": float(del_anio["real"].sum()),
            "meta_anio_a_la_fecha": meta_a_la_fecha,
            "cumplimiento_anio": (float(del_anio["real"].sum()) / meta_a_la_fecha) if meta_a_la_fecha > 0 else None,
            "meses_cumplidos": int(cumplidos.sum()), "meses_con_meta": int(len(cerr)),
            "racha": racha, "racha_cumple": bool(signo) if signo is not None else None,
            "historia": {str(m): float(v) for m, v in g["cumplimiento"].items()},
        }
        filas.append(fila)
    out = pd.DataFrame(filas)
    orden = "cumplimiento_cerrado" if out["cumplimiento_cerrado"].notna().any() else "cumplimiento_mes"
    out = out.sort_values(orden, ascending=False, na_position="last").reset_index(drop=True)
    salida = {"corte": c, "ritmo": r, "tabla": out, "dim": usar_dim, "meses": meses, "cerrados": cerrados,
              "ultimo_cerrado": ultimo_cerrado, "mensual": _mensual(con_meta)}
    salida["frases"] = _frases_metas(salida, dim)
    return salida


def _mensual(con_meta: pd.DataFrame) -> pd.DataFrame:
    g = con_meta.groupby("_mes")[["real", "meta"]].sum()
    g["cumplimiento"] = g["real"] / g["meta"]
    g["cumplen"] = (con_meta["cumplimiento"] >= 1).groupby(con_meta["_mes"]).sum()
    g["con_meta"] = con_meta.groupby("_mes").size()
    return g.reset_index()


def _frases_metas(s: dict, dim_pedida) -> list[str]:
    t, c, r = s["tabla"], s["corte"], s["ritmo"]
    frases = []
    quien = s["dim"] or traducir("el total")
    if dim_pedida and not s["dim"]:
        frases.append(traducir("La meta no está fijada por «{dimension}»: se muestra el total.",
                          dimension=dim_pedida))
    uc = s["ultimo_cerrado"]
    if uc is not None and s["dim"]:
        cerr = t[t["cumplimiento_cerrado"].notna()]
        n = int((cerr["cumplimiento_cerrado"] >= 1).sum())
        mens = s["mensual"].set_index("_mes")
        total_cerr = mens.loc[uc, "cumplimiento"] if uc in mens.index else None
        frases.append(traducir("En {mes} cumplieron **{cumplen} de {total}** ({grupo})",
                          mes=_mes(uc.to_timestamp()),
                          cumplen=n,
                          total=len(cerr),
                          grupo=quien)
                      + (traducir("; en total se llegó al **{cumplimiento}** de la meta.",
                            cumplimiento=_pct(total_cerr)) if total_cerr is not None else "."))
    elif uc is not None:
        mens = s["mensual"].set_index("_mes")
        frases.append(traducir("En {mes} se llegó al **{cumplimiento}** de la meta.",
                          mes=_mes(uc.to_timestamp()),
                          cumplimiento=_pct(mens.loc[uc, 'cumplimiento'])))
    if s["dim"] and len(s["cerrados"]) >= 2:
        siempre = t[(t["meses_con_meta"] >= 2) & (t["meses_cumplidos"] == t["meses_con_meta"])]
        nunca = t[(t["meses_con_meta"] >= 2) & (t["meses_cumplidos"] == 0)]
        if len(siempre):
            frases.append(traducir("Cumplieron todos los meses: {nombres}",
                            nombres=', '.join((str(x) for x in siempre['nombre'].head(5))))
                          + ("…" if len(siempre) > 5 else "") + ".")
        if len(nunca):
            frases.append(traducir("No han cumplido ningún mes: {nombres}",
                            nombres=', '.join((str(x) for x in nunca['nombre'].head(5))))
                          + ("…" if len(nunca) > 5 else "") + ".")
    anio = t["meta_anio_a_la_fecha"].sum()
    if anio > 0:
        real_anio = t["real_anio"].sum()
        frases.append(
            traducir(
                "En lo que va de {anio} se lleva el **{cumplimiento}** de la meta a la fecha ({real} "
                "de {meta}",
                anio=c["mes"].year,
                cumplimiento=_pct(real_anio / anio),
                real=_fmt(real_anio),
                meta=_fmt(anio),
            )
            + (
                traducir(", contando del mes en curso solo lo que se debería llevar hoy)")
                if c["parcial"]
                else ")"
            )
            + "."
        )
    return frases
