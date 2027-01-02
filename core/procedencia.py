"""«¿De dónde sale este número?»: la cuenta detrás de una cifra del panel, hasta los registros.

Un gerente no discute una cifra que puede abrir. Cada cifra se explica con:

- sus **partes** (lo vendido, la meta, lo del mes anterior…), cada una con los registros o las metas exactas que la forman;
- la **cuenta** que las une, en una plantilla («{0} ÷ {1}») que es la misma que se muestra, que se calcula aquí y que
  lleva el Excel como fórmula viva;
- el **recorrido**: cuántos registros trae el archivo, cuántos no cuentan, cuántos dejan los filtros y cuántos son estos.

Las sumas se vuelven a hacer desde los registros, sin tomar el resultado del panel: si la cifra recalculada no es la que
se tocó, se dice (`cuadra`). Los cortes y el ritmo sí son los del panel (`core/como_vamos`): son la regla, no la cuenta.

Sin Streamlit; textos planos con `**negrita**`.
"""
from __future__ import annotations

import re
from typing import Optional

import numpy as np
import pandas as pd

from . import como_vamos as CV
from .diagnostics import _fmt, miles
from .explorador import columna_fecha
from .idioma import fecha_larga, idioma, mes_largo, mes_y_anio, pct, puntos, t

# Lo que se puede pedir desde las tarjetas del mes (las claves de `resumen_dia._kpis`), un mes, un año contra otro o un
# recorte libre.
DEL_MES = ("lleva", "cumpl", "ritmo", "proy", "falta", "aa", "anio", "mejor")
DE_ANIOS = ("aa_ejec", "aa_cumpl", "aa_cumpl_ant", "aa_dif")


# ── Formatos ──────────────────────────────────────────────────────────────
def exacto(v, decimales: int = 2) -> str:
    """La cifra completa, sin abreviar: «1.234.567,5»."""
    if v is None or pd.isna(v) or not np.isfinite(float(v)):
        return "—"
    v = round(float(v), decimales)
    txt = f"{v:,.{decimales}f}"
    if "." in txt:
        txt = txt.rstrip("0").rstrip(".")
    if txt in ("-0", ""):
        txt = "0"
    return txt if idioma() == "en" else txt.replace(",", "·").replace(".", ",").replace("·", ".")


def periodo_txt(desde: pd.Period, hasta: pd.Period, dia: Optional[int] = None) -> str:
    """«diciembre de 2026, hasta el día 18», «enero a noviembre de 2026», «marzo de 2025 a enero de 2026»."""
    if desde == hasta:
        mes = mes_y_anio(hasta, largo=True)
        return t("{mes}, hasta el día {dia}", mes=mes, dia=dia) if dia else mes
    fin = mes_y_anio(hasta, largo=True)
    inicio = mes_largo(desde.month) if desde.year == hasta.year else mes_y_anio(desde, largo=True)
    rango = t("{desde} a {hasta}", desde=inicio, hasta=fin)
    return t("{rango}, hasta el día {dia}", rango=rango, dia=dia) if dia else rango


def _resultado_txt(v: float, formato: str) -> str:
    if v is None or not np.isfinite(v):
        return "—"
    if formato == "pct":
        return pct(v * 100, 0)
    if formato == "pct_signo":
        return pct(v * 100, 0, signo=True)
    if formato == "puntos":
        return puntos(v * 100, 1, signo=True).replace(",", ".")
    return _fmt(v)


def _preciso(v: float, formato: str) -> str:
    """El mismo resultado con todos sus decimales: el panel redondea y aquí se ve cuánto."""
    if formato == "pct":
        return pct(v * 100, 2)
    if formato == "pct_signo":
        return pct(v * 100, 2, signo=True)
    if formato == "puntos":
        return puntos(v * 100, 2, signo=True)
    return exacto(v)


def evaluar(plantilla: str, valores: list) -> float:
    """El resultado de la cuenta. Solo números y los cuatro signos: la plantilla es nuestra, nunca texto del usuario."""
    expresion = plantilla.replace("÷", "/").replace("×", "*").replace("−", "-")
    for i, v in enumerate(valores):
        expresion = expresion.replace("{" + str(i) + "}", f"({float(v)!r})")
    if not re.fullmatch(r"[\d\s().+\-*/e]+", expresion):
        return float("nan")
    try:
        return float(eval(expresion, {"__builtins__": {}}, {}))       # noqa: S307 · expresión cerrada, validada arriba
    except ZeroDivisionError:
        return float("nan")


# ── El pedido ─────────────────────────────────────────────────────────────
def texto_pedido(**campos) -> str:
    """El pedido en una línea para viajar en el clic: `que=mes&periodo=2026-11&dim=Región&valor=Norte`."""
    from urllib.parse import urlencode
    return urlencode({k: v for k, v in campos.items() if v not in (None, "")})


def leer_pedido(texto: str) -> dict:
    from urllib.parse import parse_qsl
    return dict(parse_qsl(str(texto or "")[:2000]))


class _Cuenta:
    """Arma las partes de una cifra sobre la tabla que usa el panel."""

    def __init__(self, df, schema, metrica, metas, modo):
        from .sin_cruce import sin_actor
        self.df, self.schema, self.metrica = sin_actor(df), schema, metrica
        self.metas = sin_actor(metas) if metas is not None and len(metas) else None
        self.fecha = columna_fecha(self.df, schema)
        self.ok = bool(self.fecha) and len(self.df) > 0
        if not self.ok:
            return
        self.f = pd.to_datetime(self.df[self.fecha], errors="coerce")
        self.mes = self.f.dt.to_period("M")
        self.v = CV._real(self.df, metrica).astype("float64")
        self.c = CV.corte(self.df, self.fecha, metrica)
        self.ok = self.c is not None
        if self.ok:
            self.r = CV.ritmo(self.df, self.fecha, metrica, self.c, modo)
            self.dias = CV._dias_por_mes(self.f)
        self.etiqueta = t("Registros") if metrica == CV.CONTEO else str(metrica)
        self.partes: list[dict] = []

    def elemento(self, dim, valor) -> pd.Series:
        if not dim or dim not in self.df.columns or valor is None:
            return pd.Series(True, index=self.df.index)
        col = self.df[dim]
        return col.notna() & (col.astype(str) == str(valor))

    def real(self, nombre: str, filas: pd.Series) -> float:
        filas = filas.fillna(False).astype(bool)
        total = float(self.v[filas].sum())
        self.partes.append({"nombre": nombre, "tipo": "registros", "valor": total, "n": int(filas.sum()),
                            "filas": np.flatnonzero(filas.to_numpy())})
        return total

    def meta(self, nombre: str, meses: list, dim=None, valor=None, factor: Optional[dict] = None) -> Optional[float]:
        """La meta de esos meses (y de ese elemento, si la meta está fijada a su nivel)."""
        if self.metas is None:
            return None
        tabla = self.metas[self.metas["_mes"].isin(meses)]
        if dim and valor is not None:
            if dim not in tabla.columns:
                return None
            tabla = tabla[tabla[dim].notna() & (tabla[dim].astype(str) == str(valor))]
        if tabla.empty:
            return None
        if factor:
            tabla = tabla.assign(Meta=tabla["Meta"] * tabla["_mes"].map(factor).fillna(1.0))
        total = float(tabla["Meta"].sum())
        self.partes.append({"nombre": nombre, "tipo": "meta", "valor": total, "n": len(tabla), "tabla": tabla})
        return total

    def numero(self, nombre: str, valor: float, nota: str = "", formato: str = "numero") -> float:
        self.partes.append({"nombre": nombre, "tipo": "numero", "valor": float(valor), "n": 0, "nota": nota, "formato": formato})
        return float(valor)


def _hasta_dia(k: _Cuenta) -> Optional[int]:
    return k.c["dia"] if k.c["parcial"] else None


def _mes_en_curso(k: _Cuenta, pedido: dict, dim, valor) -> Optional[dict]:
    """Las tarjetas del mes: lo que llevamos, el cumplimiento, la proyección, lo que falta…"""
    c, r, que = k.c, k.r, pedido["que"]
    yo = k.elemento(dim, valor)
    este = k.mes == c["mes"]
    nombre_mes = periodo_txt(c["mes"], c["mes"], _hasta_dia(k))
    notas = []
    lo_real = t("{cifra} de {periodo}", cifra=k.etiqueta, periodo=nombre_mes)
    if que == "mejor":
        por_dia = k.v[este & yo].groupby(k.f[este & yo].dt.normalize()).sum()
        if por_dia.empty:
            return None
        dia = por_dia.idxmax()
        k.real(t("{cifra} del {fecha}", cifra=k.etiqueta, fecha=fecha_larga(dia)), (k.f.dt.normalize() == dia) & yo)
        return {"titulo": t("Mejor día"), "plantilla": "{0}", "formato": "numero",
                "frase": t("Es el día de {mes} con la suma más alta, entre {n} días con datos.",
                           mes=mes_y_anio(c["mes"], largo=True), n=len(por_dia)), "notas": notas}
    if que == "anio":
        return _anio_corrido(k)
    real = k.real(lo_real, este & yo)
    if que == "lleva":
        antes, como = CV._mismo_corte(k.f, k.v, c["mes"] - 1, c, k.dias)
        if (antes & yo).any():
            previo = float(k.v[antes & yo].sum())
            if previo:
                notas.append(t("Frente a {mes} ({como}): {real} ÷ {antes} − 1 = **{cambio}**.",
                               mes=mes_y_anio(c["mes"] - 1, largo=True), como=como, real=exacto(real), antes=exacto(previo),
                               cambio=pct((real / previo - 1) * 100, 1, signo=True)))
        return {"titulo": t("Llevamos") if c["parcial"] else t("Total de {mes}", mes=nombre_mes), "plantilla": "{0}",
                "formato": "numero", "notas": notas, "frase": t("Es la suma de los registros con fecha de {periodo}.", periodo=nombre_mes)}
    if que == "ritmo":
        k.numero(t("Días del mes hasta el corte"), c["dia"])
        return {"titulo": t("Ritmo diario"), "plantilla": "{0} ÷ {1}", "formato": "numero", "notas": notas,
                "frase": t("Lo que llevamos en el mes, repartido entre los días que van.")}
    if que == "aa":
        m_aa, como = CV._mismo_corte(k.f, k.v, c["mes"] - 12, c, k.dias)
        k.real(t("{cifra} de {periodo}", cifra=k.etiqueta, periodo=periodo_txt(c["mes"] - 12, c["mes"] - 12, _hasta_dia(k))), m_aa & yo)
        return {"titulo": t("Cambio frente al año pasado"), "plantilla": "{0} ÷ {1} − 1", "formato": "pct_signo", "notas": notas,
                "frase": t("Compara el mismo mes de los dos años, cortados el mismo día.") if c["parcial"]
                else t("Compara el mismo mes de los dos años, completos.")}
    if que == "proy":
        k.numero(t("Parte del mes que normalmente se lleva a esta altura"), r["parte"], r["como"], "pct")
        objetivo = None if k.metas is None else float(k.metas[k.metas["_mes"] == c["mes"]]["Meta"].sum()) if not dim else None
        if objetivo:
            cierre = real / r["parte"]
            notas.append(t("Contra la meta del mes: {cierre} ÷ {meta} = **{cumplimiento}**.", cierre=exacto(cierre, 0),
                           meta=exacto(objetivo), cumplimiento=pct(cierre / objetivo * 100, 1)))
        return {"titulo": t("Cierre proyectado"), "plantilla": "{0} ÷ {1}", "formato": "numero", "notas": notas,
                "frase": t("Si el mes sigue como los anteriores, lo que llevamos es el {parte} de lo que va a ser.",
                           parte=pct(r["parte"] * 100, 1))}
    objetivo = k.meta(t("Meta de {mes}", mes=mes_y_anio(c["mes"], largo=True)), [c["mes"]], dim, valor)
    if not objetivo:
        return None
    if que == "falta":
        restantes = r.get("dias_restantes", c["dias_mes"] - c["dia"] if c["parcial"] else 0)
        if not restantes:
            return None
        k.numero(t("Días que quedan del mes"), restantes)
        if real >= objetivo:
            notas.append(t("La meta ya se alcanzó: no falta nada por día."))
            return {"titulo": t("Falta por día"), "plantilla": "0 ÷ {2}", "formato": "numero", "notas": notas,
                    "frase": t("Lo que falta para la meta, repartido entre los días que quedan.")}
        return {"titulo": t("Falta por día"), "plantilla": "({1} − {0}) ÷ {2}", "formato": "numero", "notas": notas,
                "frase": t("Lo que falta para la meta, repartido entre los días que quedan.")}
    if c["parcial"]:
        notas.append(t("Lo normal a hoy es **{parte}**: {como}.", parte=pct(r["parte"] * 100, 1), como=r["como"]))
    return {"titulo": t("Cumplimiento"), "plantilla": "{0} ÷ {1}", "formato": "pct", "notas": notas,
            "frase": t("Lo que llevamos en {mes}, dividido entre la meta de todo el mes.", mes=mes_y_anio(c["mes"], largo=True))
            if c["parcial"] else t("Lo de {mes}, dividido entre su meta.", mes=mes_y_anio(c["mes"], largo=True))}


def _comparacion(k: _Cuenta, anio=None, contra=None, hasta=None) -> Optional[dict]:
    """El mismo «año contra año» del panel: aquí solo se toma QUÉ meses compara; las sumas se vuelven a hacer."""
    from .anio_vs_anio import comparar_anios
    from .mes_sin_cerrar import con_meta_del_mes
    try:
        return comparar_anios(k.f, k.v, k.c["mes"], k.c["parcial"], con_meta_del_mes(k.metas, k.schema, k.metrica),
                              anio=anio, contra=contra, hasta=hasta, proyeccion="ritmo")
    except Exception:
        return None


def _meses(anio: int, numeros: list) -> list:
    return [pd.Period(year=int(anio), month=int(n), freq="M") for n in numeros]


def _anio_corrido(k: _Cuenta) -> Optional[dict]:
    """La tarjeta «Año 2026 (vs meta)» del Tablero, con las mismas reglas de `resumen_dia`."""
    c = k.c
    anios = _comparacion(k)
    acum = (anios or {}).get("acumulado") or {}
    if acum.get("cumpl") is not None and acum.get("cumpl_ant") is not None:
        return _anios(k, "aa_cumpl", anios)
    anio = c["mes"].year
    enero = pd.Period(year=anio, month=1, freq="M")
    corrido = (k.mes >= enero) & (k.mes <= c["mes"])
    rango = periodo_txt(enero, c["mes"], _hasta_dia(k))
    if k.metas is not None:
        meses = sorted(p for p in set(k.metas["_mes"]) if p.year == anio and p <= c["mes"])
        if meses:
            k.real(t("{cifra} de {periodo}", cifra=k.etiqueta, periodo=rango), corrido)
            factor = {c["mes"]: c["dia"] / c["dias_mes"]} if c["parcial"] else None
            objetivo = k.meta(t("Meta de {periodo}", periodo=periodo_txt(meses[0], meses[-1])), meses, factor=factor)
            notas = [t("El mes va a medias: de su meta se cuentan {dia} de {total} días.", dia=c["dia"], total=c["dias_mes"])] if factor else []
            if objetivo:
                return {"titulo": t("Año {anio} vs meta", anio=anio), "plantilla": "{0} ÷ {1}", "formato": "pct", "notas": notas,
                        "frase": t("Lo que va del año, dividido entre la meta a la misma fecha.")}
            k.partes.clear()
    fin = c["fecha"] - pd.DateOffset(years=1)
    pasado = (k.f >= enero.start_time - pd.DateOffset(years=1)) & (k.f <= fin + pd.Timedelta(days=1))
    k.real(t("{cifra} de {periodo}", cifra=k.etiqueta, periodo=rango), corrido)
    if not pasado.any():
        return None
    k.real(t("{cifra} de {periodo}", cifra=k.etiqueta, periodo=periodo_txt(enero - 12, c["mes"] - 12, _hasta_dia(k))), pasado)
    return {"titulo": t("Año {anio}", anio=anio), "plantilla": "{0} ÷ {1} − 1", "formato": "pct_signo", "notas": [],
            "frase": t("Lo que va del año contra lo que iba el año pasado a la misma fecha.")}


def _anios(k: _Cuenta, que: str, anios: Optional[dict], dim=None, valor=None) -> Optional[dict]:
    """Las tarjetas de «🆚 Año contra año»."""
    acum = (anios or {}).get("acumulado")
    if not acum:
        return None
    a, aa = anios["anio"], anios["anio_ant"]
    por_mes = {m["n"]: m for m in anios["meses"]}
    yo = k.elemento(dim, valor)

    def _suma(anio, numeros):
        meses = _meses(anio, numeros)
        return k.real(t("{cifra} de {periodo}", cifra=k.etiqueta, periodo=periodo_txt(meses[0], meses[-1])), k.mes.isin(meses) & yo)

    def _con_meta(anio, campo):
        # Solo los meses que tienen meta ese año: lo vendido sin meta no puede inflar el cumplimiento.
        numeros = [n for n in acum["meses"] if por_mes[n][campo]]
        if not numeros:
            return False
        meses = _meses(anio, numeros)
        _suma(anio, numeros)
        return bool(k.meta(t("Meta de {periodo}", periodo=periodo_txt(meses[0], meses[-1])), meses, dim, valor))

    notas = [t("Solo entran meses completos que los dos años tienen: {rango}.", rango=acum["rango"])]
    if que == "aa_ejec":
        _suma(a, acum["meses"])
        antes = _suma(aa, acum["meses"])
        if antes:
            notas.insert(0, t("Frente a {anio}: **{cambio}**.", anio=aa, cambio=pct((k.partes[0]["valor"] / antes - 1) * 100, 1, signo=True)))
        return {"titulo": t("Ejecución {rango} {anio}", rango=acum["rango"], anio=a), "plantilla": "{0}", "formato": "numero",
                "notas": notas, "frase": t("Es la suma de los registros de esos meses de {anio}.", anio=a)}
    if que in ("aa_cumpl", "aa_cumpl_ant"):
        anio, campo = (a, "meta") if que == "aa_cumpl" else (aa, "meta_ant")
        if not _con_meta(anio, campo):
            return None
        return {"titulo": t("Cumplimiento {anio}", anio=anio), "plantilla": "{0} ÷ {1}", "formato": "pct", "notas": notas,
                "frase": t("Lo que se hizo en {anio}, dividido entre la meta de esos mismos meses.", anio=anio)}
    if que == "aa_dif":
        if not (_con_meta(a, "meta") and _con_meta(aa, "meta_ant")):
            return None
        return {"titulo": t("Diferencia de cumplimiento"), "plantilla": "{0} ÷ {1} − {2} ÷ {3}", "formato": "puntos", "notas": notas,
                "frase": t("El cumplimiento de {anio} menos el de {anterior}, cada uno contra su propia meta.", anio=a, anterior=aa)}
    return None


def _recorte(k: _Cuenta, pedido: dict, dim, valor) -> Optional[dict]:
    """Uno o varios meses, todo el grupo o un elemento: lo que se toca en una gráfica o se elige a mano."""
    try:
        desde = pd.Period(pedido.get("desde") or pedido.get("periodo"), "M")
        hasta = pd.Period(pedido.get("hasta") or pedido.get("periodo"), "M")
    except Exception:
        return None
    if desde > hasta:
        desde, hasta = hasta, desde
    dia = _hasta_dia(k) if hasta == k.c["mes"] else None
    filas = (k.mes >= desde) & (k.mes <= hasta) & k.elemento(dim, valor)
    if not filas.any():
        return None
    texto = periodo_txt(desde, hasta, dia)
    real = k.real(t("{cifra} de {periodo}", cifra=k.etiqueta, periodo=texto), filas)
    notas = []
    titulo = t("{cifra} de {periodo}", cifra=k.etiqueta, periodo=texto)
    objetivo = k.meta(t("Meta de {periodo}", periodo=periodo_txt(desde, hasta)), list(pd.period_range(desde, hasta, freq="M")), dim, valor)
    if objetivo:
        sin_meta = [p for p in pd.period_range(desde, hasta, freq="M") if p not in set(k.metas["_mes"])]
        notas.append(t("Contra su meta: {real} ÷ {meta} = **{cumplimiento}**.", real=exacto(real), meta=exacto(objetivo),
                       cumplimiento=pct(real / objetivo * 100, 1)))
        if dia:
            notas.append(t("El último mes va a medias y su meta es la de todo el mes."))
        if sin_meta:
            notas.append(t("{n} meses de ese periodo no tienen meta.", n=len(sin_meta)))
    return {"titulo": titulo, "plantilla": "{0}", "formato": "numero", "notas": notas,
            "frase": t("Es la suma de los registros con fecha de {periodo}.", periodo=texto)}


def explicar(df: pd.DataFrame, schema: dict, metrica, pedido: dict, metas: Optional[pd.DataFrame] = None,
             modo: str = "historico", dim_base=None, visto: Optional[str] = None) -> Optional[dict]:
    """La explicación de una cifra, o None si no se puede armar con estos datos.

    `pedido` = {"que", "dim", "valor", "periodo"/"desde"/"hasta", "anio", "contra", "hasta_mes"} (`texto_pedido`).
    `visto`: el texto que la persona tocó; sirve para comprobar que la cuenta da lo mismo."""
    k = _Cuenta(df, schema, metrica, metas, modo)
    que = str(pedido.get("que") or "")
    if not k.ok or not que:
        return None
    dim, valor = pedido.get("dim"), pedido.get("valor")
    if dim and dim not in k.df.columns:
        return None
    if que in DEL_MES:
        salida = _mes_en_curso(k, pedido, dim, valor)
    elif que in DE_ANIOS:
        enteros = {c: int(pedido[c]) if str(pedido.get(c) or "").isdigit() else None for c in ("anio", "contra", "hasta_mes")}
        salida = _anios(k, que, _comparacion(k, enteros["anio"], enteros["contra"], enteros["hasta_mes"]), dim, valor)
    else:
        salida = _recorte(k, pedido, dim, valor)
    if not salida or not k.partes:
        return None
    resultado = evaluar(salida["plantilla"], [p["valor"] for p in k.partes])
    if not np.isfinite(resultado):
        return None
    cifra = _resultado_txt(resultado, salida["formato"])
    if dim and valor is not None:
        salida["titulo"] = t("{titulo} · {nombre}", titulo=salida["titulo"], nombre=valor)
    for p in k.partes:
        p["texto"] = pct(p["valor"] * 100, 2) if p.get("formato") == "pct" else exacto(p["valor"])
    salida.update(
        pedido=pedido, metrica=metrica, etiqueta=k.etiqueta, partes=k.partes, resultado=resultado, cifra=cifra,
        preciso=_preciso(resultado, salida["formato"]), visto=visto,
        cuadra=None if not visto else _mismo_texto(visto, cifra),
        por_mes=_por_mes(k), por_dim=_por_elemento(k, dim_base if dim_base != dim else None), tabla=k.df, fecha=k.fecha)
    return salida


def _mismo_texto(a: str, b: str) -> bool:
    def limpio(x):
        return re.sub(r"[^\d.,\-+KMB]", "", str(x).replace("−", "-")).lstrip("+").replace(",", ".")
    return limpio(a) == limpio(b)


def _por_mes(k: _Cuenta) -> list[dict]:
    """La primera parte, mes por mes, cuando abarca varios (con su meta si la hay)."""
    p = k.partes[0]
    meses = k.mes.iloc[p["filas"]]
    if meses.nunique() < 2:
        return []
    suma = k.v.iloc[p["filas"]].groupby(meses).agg(["sum", "size"]).sort_index()
    metas = next((x["tabla"].groupby("_mes")["Meta"].sum() for x in k.partes if x["tipo"] == "meta"), None)
    return [{"mes": str(m), "nombre": mes_y_anio(m), "valor": float(x["sum"]), "n": int(x["size"]),
             "meta": float(metas[m]) if metas is not None and m in metas.index else None} for m, x in suma.iterrows()]


def _por_elemento(k: _Cuenta, dim, limite: int = 12) -> Optional[dict]:
    """Quiénes forman la primera parte. Suma exacta: el resto y los registros sin dato van en su propia fila."""
    if not dim or dim not in k.df.columns:
        return None
    p = k.partes[0]
    col = k.df[dim].iloc[p["filas"]].astype(object)
    nombres = col.where(col.notna(), None).map(lambda x: None if x is None else str(x))
    v = k.v.iloc[p["filas"]]
    suma = v.groupby(nombres).agg(["sum", "size"]).sort_values("sum", ascending=False)
    if len(suma) < 2:
        return None
    meta = None
    parte_meta = next((x for x in k.partes if x["tipo"] == "meta"), None)
    if parte_meta is not None and dim in parte_meta["tabla"].columns:
        m = parte_meta["tabla"]
        meta = m.groupby(m[dim].astype(str))["Meta"].sum()
    filas = [{"nombre": n, "valor": float(x["sum"]), "n": int(x["size"]),
              "meta": float(meta[n]) if meta is not None and n in meta.index else None} for n, x in suma.head(limite).iterrows()]
    resto = suma.iloc[limite:]
    if len(resto):
        filas.append({"nombre": t("Otros {n}", n=len(resto)), "valor": float(resto["sum"].sum()), "n": int(resto["size"].sum()), "meta": None})
    sin = nombres.isna()
    if sin.any():
        filas.append({"nombre": t("Sin dato"), "valor": float(v[sin].sum()), "n": int(sin.sum()), "meta": None})
    return {"dim": str(dim), "filas": filas, "n": len(suma)}


# ── El recorrido ──────────────────────────────────────────────────────────
def recorrido(item: dict, df_visible: pd.DataFrame, filtros_txt: list, e: dict) -> list[dict]:
    """De todos los registros del archivo a los de esta cifra, diciendo en cada paso cuántos salen y por qué."""
    from .depurar import aplicar
    crudo = item["processed"]
    schema = item["profile"]["schema"]
    dep = item.get("depuracion") or {}
    pasos = [{"texto": t("Trae el archivo"), "n": len(crudo), "nota": ""}]
    usados = crudo
    if dep.get("mes"):
        usados, _ = aplicar(crudo, schema, {"mes": dep["mes"]})
        if len(usados) < len(crudo):
            pasos.append({"texto": t("Sin {mes}, que no ha cerrado", mes=mes_y_anio(pd.Period(dep["mes"], "M"), largo=True)),
                          "n": len(usados), "nota": ""})
    if dep.get("filas"):
        usados, _ = aplicar(crudo, schema, {**dep, "columnas": []})
        if len(usados) < pasos[-1]["n"]:
            reglas = " · ".join(f"{r['columna']}: {', '.join(map(str, r['valores'][:4]))}" for r in dep["filas"])
            pasos.append({"texto": t("Sin los registros que no cuentan"), "n": len(usados), "nota": reglas})
    if len(df_visible) < pasos[-1]["n"]:
        pasos.append({"texto": t("Con los filtros puestos"), "n": len(df_visible), "nota": " · ".join(map(str, filtros_txt))})
    registros = next((p for p in e["partes"] if p["tipo"] == "registros"), None)
    if registros:
        pasos.append({"texto": registros["nombre"], "n": registros["n"], "nota": t("los que suman esta cifra"), "fin": True})
    return pasos


def registros(e: dict, parte: int = 0, limite: Optional[int] = None) -> pd.DataFrame:
    """Los registros de una parte, los que más pesan primero, con las columnas del archivo."""
    p = e["partes"][parte]
    if p["tipo"] == "meta":
        tabla = p["tabla"].rename(columns={"_mes": t("Mes"), "Meta": t("Meta")})
        tabla[t("Mes")] = tabla[t("Mes")].astype(str)
        return tabla.head(limite) if limite else tabla
    tabla = e["tabla"].iloc[p["filas"]]
    if e["metrica"] in tabla.columns:
        orden = pd.to_numeric(tabla[e["metrica"]], errors="coerce").abs().sort_values(ascending=False, kind="stable").index
        tabla = tabla.loc[orden]
        primeras = [c for c in (e["fecha"], e["metrica"]) if c in tabla.columns]
        tabla = tabla[primeras + [c for c in tabla.columns if c not in primeras]]
    return tabla.head(limite) if limite else tabla
