"""«¿Por qué no cuadra?», primera parte: alguien tiene otra cifra y se busca qué la explica.

Casi siempre dos informes de la misma base dan distinto por algo simple: uno suma hasta noviembre y el otro hasta
diciembre, uno trae un filtro, uno dejó fuera una región, uno cuenta las filas repetidas. Se escribe la cifra del otro
(«6,4 M», «100,8 %», «1.234.567») y se prueban esas lecturas, de la más simple a la más rebuscada:

- **qué periodo**: cada mes, de enero a cada mes, el año, el trimestre, todo el archivo, cualquier tramo seguido;
- **qué registros**: los del panel, sin los filtros, con lo que se dejó por fuera, sin repetidos, sin negativos;
- **quién**: todos, solo uno, todos menos uno;
- **qué mide**: la cifra, la meta, el cumplimiento, el cambio, la participación, el promedio, la cantidad de registros.

Una cifra con pocos dígitos («95 %») coincide con muchas cosas por casualidad: por eso cada lectura tiene un costo y,
entre menos dígitos, menos rebuscada puede ser la que se acepta. Si nada coincide, se dice, con lo más parecido.

La comparación de dos archivos está en `core/cuadre_archivos.py`. Sin Streamlit; textos planos con `**negrita**`.
"""
from __future__ import annotations

import re
from typing import Optional

import numpy as np
import pandas as pd

from . import como_vamos as CV
from .explorador import columna_fecha
from .idioma import idioma, pct, t
from .procedencia import exacto, periodo_txt

MAX_VALORES = 60        # valores por dimensión que se prueban uno por uno
MAX_DIMS = 8
# Hasta qué tan rebuscada puede ser la explicación según los dígitos que escribió la persona.
TOPE_POR_DIGITOS = {1: 1, 2: 2, 3: 3, 4: 4}
TOPE = 6


# ── Leer la cifra ─────────────────────────────────────────────────────────
_UNIDADES = ((re.compile(r"^\s*(mil\s*(m|mm|millones)|billions?|bn|b)\b", re.I), 1e9),
             (re.compile(r"^\s*(mm|millones|mill[oó]n|millions?|mill\.?|m)\b", re.I), 1e6),
             (re.compile(r"^\s*(miles|mil|thousands?|k)\b", re.I), 1e3))
_NUMERO = re.compile(r"(?P<neg>[-−(])?\s*[$€]?\s*(?P<num>\d[\d.,'\u00a0 ]*\d|\d)")


_CALENDARIO = re.compile(r"^(fecha|date)?[\s\-_·]*(mes|month|a[nñ]o|year|trimestre|quarter|semestre|semana|week|d[ií]a|day|periodo|period)"
                         r"( (de|del|of) .*)?$", re.I)


def _lecturas(num: str) -> list[tuple[float, int]]:
    """[(valor, decimales)]: «1.234» puede ser mil doscientos o uno coma algo; se prueban las dos."""
    num = re.sub(r"['\u00a0 ]", "", num)
    seps = [c for c in num if c in ".,"]
    if not seps:
        return [(float(num), 0)]
    ultimo = seps[-1]
    miles = float(re.sub(r"[.,]", "", num))
    entero, decimales = num.rsplit(ultimo, 1)
    decimal = (float(re.sub(r"[.,]", "", entero) + "." + decimales), len(decimales))
    if len(set(seps)) == 2:
        return [decimal]
    if len(seps) > 1:
        return [(miles, 0)]
    if len(decimales) != 3 or entero == "0":
        return [decimal]
    de_miles = "," if idioma() == "en" else "."
    return [(miles, 0), decimal] if ultimo == de_miles else [decimal, (miles, 0)]


def leer_cifra(texto: str) -> list[dict]:
    """Las lecturas posibles de lo que escribió la persona: {valor, tol, pct, digitos}. Vacío si no hay un número."""
    m = _NUMERO.search(str(texto or ""))
    if not m:
        return []
    resto = str(texto)[m.end():]
    es_pct = resto.strip().startswith("%") or bool(re.match(r"\s*(por ?ciento|percent)", resto, re.I))
    escala = 1.0 if es_pct else next((k for r, k in _UNIDADES if r.match(resto)), 1.0)
    signo = -1.0 if m.group("neg") else 1.0
    salida = []
    for valor, dec in _lecturas(m.group("num")):
        digitos = len(re.sub(r"\D", "", m.group("num")).lstrip("0")) or 1
        if es_pct:
            salida.append({"valor": signo * valor / 100, "tol": 0.5 * 10 ** -dec / 100, "pct": True, "digitos": digitos})
        else:
            salida.append({"valor": signo * valor * escala, "tol": 0.5 * 10 ** -dec * escala, "pct": False, "digitos": digitos})
    return salida


# ── Qué registros ─────────────────────────────────────────────────────────
def universos(visible: pd.DataFrame, schema: dict, metrica, metas=None, en_uso: Optional[pd.DataFrame] = None,
              metas_en_uso=None, crudo: Optional[pd.DataFrame] = None, schema_crudo: Optional[dict] = None) -> list[dict]:
    """Los conjuntos de registros que otro informe pudo haber sumado. El primero es siempre el del panel."""
    salida = [{"clave": "panel", "df": visible, "metas": metas, "schema": schema}]
    if en_uso is not None and len(en_uso) > len(visible):
        salida.append({"clave": "sin_filtros", "df": en_uso, "metas": metas_en_uso, "schema": schema})
    if crudo is not None and len(crudo) > len(visible):
        salida.append({"clave": "con_lo_de_fuera", "df": crudo, "metas": None, "schema": schema_crudo or schema})
    repetidas = visible.duplicated()
    if 0 < repetidas.sum() < len(visible):
        salida.append({"clave": "sin_repetidas", "df": visible[~repetidas], "metas": metas, "schema": schema})
    if metrica in visible.columns:
        negativos = pd.to_numeric(visible[metrica], errors="coerce") < 0
        if negativos.any():
            salida.append({"clave": "sin_negativos", "df": visible[~negativos], "metas": metas, "schema": schema})
    return salida


def _dims(df: pd.DataFrame, schema: dict) -> list:
    grupos = [c for c in df.columns if c in set(schema.get("categorical", [])) | set(schema.get("geography", []))
              | set(schema.get("ids", [])) and c not in set(schema.get("dates", []))]
    con_fecha = columna_fecha(df, schema) is not None
    utiles = [c for c in grupos if 2 <= df[c].nunique(dropna=True) <= MAX_VALORES and not (con_fecha and es_calendario(c))]
    # «A110» y «Ana Toro» son la misma persona: se prueba (y se dice) el nombre.
    codigos = [c for c in utiles if es_codigo(df[c])]
    for cod in codigos:
        if any(n not in codigos and _uno_a_uno(df, cod, n) for n in utiles):
            utiles.remove(cod)
    return utiles[:MAX_DIMS]


def es_calendario(columna) -> bool:
    """«Mes», «Fecha - Año», «Día de la semana»: con una fecha en el archivo no dicen de quién es la diferencia."""
    return bool(_CALENDARIO.match(str(columna).strip()))


def es_codigo(serie: pd.Series) -> bool:
    valores = serie.dropna().astype(str).unique()
    return bool(len(valores)) and all(re.search(r"\d", x) for x in valores)


def _uno_a_uno(df: pd.DataFrame, a, b) -> bool:
    pares = df[[a, b]].dropna().drop_duplicates()
    return len(pares) == pares[a].nunique() == pares[b].nunique()


def _periodos(con_datos: list, actual: pd.Period, parcial: bool) -> list[tuple[int, int, int]]:
    """[(costo, i, j)] sobre la lista continua de meses: lo que la gente suma de verdad va primero."""
    primero, ultimo = con_datos[0], con_datos[-1]
    idx = {p: i for i, p in enumerate(pd.period_range(primero, ultimo, freq="M"))}
    salida: dict = {}

    def poner(costo, a, b):
        a, b = max(a, primero), min(b, ultimo)
        if a <= b:
            clave = (idx[a], idx[b])
            salida[clave] = min(costo, salida.get(clave, 99))

    cerrado = actual - 1 if parcial else actual
    poner(0, actual, actual)
    poner(0, pd.Period(year=actual.year, month=1, freq="M"), actual)
    poner(0, pd.Period(year=cerrado.year, month=1, freq="M"), cerrado)
    poner(1, primero, ultimo)
    for p in idx:
        poner(1, p, p)
        poner(1, pd.Period(year=p.year, month=1, freq="M"), p)
        poner(2, primero, p)
        if p.month % 3 == 0:
            poner(2, p - 2, p)
        if p.month % 6 == 0:
            poner(2, p - 5, p)
    for n in (3, 6, 12):
        poner(2, cerrado - (n - 1), cerrado)
    for a in idx:
        for b in idx:
            if a < b:
                poner(4, a, b)
    return [(c, i, j) for (i, j), c in salida.items()]


def _acumulada(tabla: np.ndarray) -> np.ndarray:
    return np.vstack([np.zeros((1, tabla.shape[1])), np.cumsum(tabla, axis=0)])


class _Mesa:
    """Las sumas por mes (y por elemento) de un conjunto de registros, listas para probar tramos enteros de una vez."""

    def __init__(self, u: dict, metrica):
        from .contexto import metas_de
        from .sin_cruce import sin_actor
        self.clave, self.metrica = u["clave"], metrica
        df = sin_actor(u["df"])
        fecha = columna_fecha(df, u["schema"])
        self.ok = False
        if not fecha or df.empty:
            return
        f = pd.to_datetime(df[fecha], errors="coerce")
        mes = f.dt.to_period("M")
        v = CV._real(df, metrica).astype("float64")
        c = CV.corte(df, fecha, metrica)
        validos = mes.notna()
        if c is None or not validos.any():
            return
        self.c = c
        self.meses = pd.period_range(mes[validos].min(), mes[validos].max(), freq="M")
        self.con_datos = sorted(mes[validos].unique())
        self.real = v.groupby(mes).sum().reindex(self.meses, fill_value=0.0).to_numpy()[:, None]
        self.filas = v.groupby(mes).size().reindex(self.meses, fill_value=0).to_numpy(float)[:, None]
        metas = u["metas"]
        if metas is None and metrica in df.columns:
            metas, _ = metas_de(df, u["schema"], metrica)
        self.meta = None
        if metas is not None and len(metas):
            metas = metas.assign(Meta=metas["Meta"].astype("float64"))      # «Float64» con vacíos rompe el reindex
            self.meta = metas.groupby("_mes")["Meta"].sum().reindex(self.meses, fill_value=0.0).to_numpy()[:, None]
        self.por_dim = {}
        for d in _dims(df, u["schema"]):
            t_real = v.groupby([mes, df[d].astype(object)]).sum().unstack(fill_value=0.0).reindex(self.meses, fill_value=0.0)
            t_meta = None
            if metas is not None and d in metas.columns:
                t_meta = (metas.groupby(["_mes", metas[d].astype(object)])["Meta"].sum().unstack(fill_value=0.0)
                          .reindex(self.meses, fill_value=0.0).reindex(columns=t_real.columns, fill_value=0.0))
            self.por_dim[d] = (list(t_real.columns), t_real.to_numpy(float), None if t_meta is None else t_meta.to_numpy(float))
        self.ok = True


def _probar(mesa: _Mesa, costo_base: int, tope: int, es_pct: bool):
    """Genera (costo, valores, descripción) por bloques: arreglos de tramos × elementos."""
    periodos = [(c, i, j) for c, i, j in _periodos(mesa.con_datos, mesa.c["mes"], mesa.c["parcial"]) if c + costo_base <= tope]
    if not periodos:
        return
    costos = np.array([c for c, _i, _j in periodos]) + costo_base
    ini, fin = np.array([i for _c, i, _j in periodos]), np.array([j for _c, _i, j in periodos]) + 1

    def tramo(tabla):
        a = _acumulada(tabla)
        return a[fin] - a[ini]

    def con_meta(real, meta):
        """Lo real de los meses que tienen meta ÷ su meta."""
        r, m = tramo(np.where(meta > 0, real, 0.0)), tramo(meta)
        with np.errstate(divide="ignore", invalid="ignore"):
            return np.where(m > 0, r / m, np.nan)

    def hace_un_anio(real):
        """El tramo contra el mismo tramo un año antes (solo si el archivo lo trae completo)."""
        a = _acumulada(real)
        actual, hay = a[fin] - a[ini], ini >= 12
        antes = np.where(hay[:, None], a[np.maximum(fin - 12, 0)] - a[np.maximum(ini - 12, 0)], np.nan)
        with np.errstate(divide="ignore", invalid="ignore"):
            return np.where(antes > 0, actual / antes - 1, np.nan)

    def mes_antes(real):
        a = _acumulada(real)
        uno = (fin - ini == 1) & (ini >= 1)
        antes = np.where(uno[:, None], a[np.maximum(ini, 0)] - a[np.maximum(ini - 1, 0)], np.nan)
        with np.errstate(divide="ignore", invalid="ignore"):
            return np.where(antes > 0, (a[fin] - a[ini]) / antes - 1, np.nan)

    total = tramo(mesa.real)
    base = {"universo": mesa.clave, "metrica": mesa.metrica, "dim": None, "modo": None, "nombres": [None]}
    bloques = []
    if es_pct:
        if mesa.meta is not None:
            bloques.append((0, con_meta(mesa.real, mesa.meta), {**base, "que": "cumplimiento"}))
        bloques += [(1, hace_un_anio(mesa.real), {**base, "que": "vs_anio"}), (1, mes_antes(mesa.real), {**base, "que": "vs_mes"})]
    else:
        filas = tramo(mesa.filas)
        bloques.append((0, total, {**base, "que": "real"}))
        if mesa.meta is not None:
            bloques.append((1, tramo(mesa.meta), {**base, "que": "meta"}))
        meses = (fin - ini)[:, None]
        bloques.append((3, np.where(meses > 1, total / meses, np.nan), {**base, "que": "promedio_mes"}))
        if mesa.metrica != CV.CONTEO:
            bloques.append((2, filas, {**base, "que": "registros"}))
            with np.errstate(divide="ignore", invalid="ignore"):
                bloques.append((3, np.where(filas > 0, total / filas, np.nan), {**base, "que": "promedio_registro"}))
    for d, (nombres, real, meta) in mesa.por_dim.items():
        suma = tramo(real)
        quien = {**base, "dim": d, "nombres": nombres}
        if es_pct:
            if meta is not None:
                bloques.append((1, con_meta(real, meta), {**quien, "modo": "solo", "que": "cumplimiento"}))
                resto = con_meta(real.sum(axis=1, keepdims=True) - real, meta.sum(axis=1, keepdims=True) - meta)
                bloques.append((2, resto, {**quien, "modo": "sin", "que": "cumplimiento"}))
            with np.errstate(divide="ignore", invalid="ignore"):
                bloques.append((2, np.where(total > 0, suma / total, np.nan), {**quien, "modo": "solo", "que": "parte"}))
            bloques.append((2, hace_un_anio(real), {**quien, "modo": "solo", "que": "vs_anio"}))
        else:
            bloques.append((1, suma, {**quien, "modo": "solo", "que": "real"}))
            # Sin uno: solo si de verdad aporta en ese tramo (quitar un cero da el mismo total).
            bloques.append((2, np.where(suma != 0, total - suma, np.nan), {**quien, "modo": "sin", "que": "real"}))
            if meta is not None:
                bloques.append((2, tramo(meta), {**quien, "modo": "solo", "que": "meta"}))
    for extra, valores, d in bloques:
        yield costos + extra, valores, d, ini, fin


def buscar(texto: str, mundos: list[dict], metrica, otras_metricas=(), maximo: int = 4) -> dict:
    """Qué explica la cifra del otro.

    {"lecturas", "halladas": [candidata…], "cerca": candidata|None, "digitos", "panel": {…}}; cada candidata trae
    `valor`, `que`, `universo`, `metrica`, `desde`/`hasta` (Periodos), `dim`/`quien`/`modo` y `costo`."""
    lecturas = leer_cifra(texto)
    if not lecturas:
        return {"lecturas": [], "halladas": [], "cerca": None, "digitos": 0}
    digitos = lecturas[0]["digitos"]
    tope = TOPE_POR_DIGITOS.get(digitos, TOPE)
    mesas = [(0 if u["clave"] == "panel" else 1, _Mesa(u, metrica)) for u in mundos]
    mesas += [(2, _Mesa(mundos[0], m)) for m in otras_metricas if m != metrica] if digitos >= 3 else []
    mesas = [(c, m) for c, m in mesas if m.ok]
    halladas, cerca = [], None
    for lectura in lecturas:
        tol = lectura["tol"] * 1.0001 + 1e-9
        for costo_base, mesa in mesas:
            for costos, valores, d, ini, fin in _probar(mesa, costo_base, tope, lectura["pct"]):
                with np.errstate(invalid="ignore"):
                    dist = np.abs(valores - lectura["valor"])
                permitido = (costos <= tope)[:, None] & np.isfinite(dist)
                for i, j in zip(*np.nonzero(permitido & (dist <= tol))):
                    halladas.append(_candidata(mesa, d, costos[i], valores[i, j], ini[i], fin[i], j, lectura))
                # Lo más parecido: solo entre las lecturas simples, para que diga algo.
                simples = permitido & (costos <= 2)[:, None]
                if simples.any():
                    x = np.where(simples, dist, np.inf)
                    i, j = np.unravel_index(int(np.argmin(x)), x.shape)
                    if cerca is None or x[i, j] < cerca["distancia"]:
                        cerca = {**_candidata(mesa, d, costos[i], valores[i, j], ini[i], fin[i], j, lectura), "distancia": float(x[i, j])}
    unicas: dict = {}
    for h in sorted(halladas, key=lambda h: (h["costo"], h["lectura"]["tol"], abs(h["valor"] - h["lectura"]["valor"]))):
        unicas.setdefault((h["que"] in ("cumplimiento", "vs_anio", "vs_mes", "parte"), round(h["valor"], 6)), h)
    lista = list(unicas.values())
    if lista:
        # Si hay una explicación simple, las rebuscadas que también coinciden son casualidad.
        minimo = lista[0]["costo"]
        lista = [h for h in lista if h["costo"] <= minimo + (minimo > 1)]
    return {"lecturas": lecturas, "halladas": lista[:maximo], "total": len(lista), "cerca": None if lista or not _parecida(cerca) else cerca, "digitos": digitos,
            "panel": _del_panel(mesas[0][1]) if mesas else None}


def _parecida(h: Optional[dict]) -> bool:
    """A menos de un 10 %: más lejos ya no orienta («lo más parecido es 0»)."""
    return bool(h) and h["distancia"] <= 0.1 * abs(h["lectura"]["valor"])


def _candidata(mesa: _Mesa, d: dict, costo, valor, ini, fin, j, lectura) -> dict:
    return {"que": d["que"], "universo": d["universo"], "metrica": d["metrica"], "dim": d["dim"], "modo": d["modo"],
            "quien": None if d["dim"] is None else str(d["nombres"][j]), "desde": mesa.meses[ini], "hasta": mesa.meses[fin - 1],
            "parcial": bool(mesa.c["parcial"] and mesa.meses[fin - 1] == mesa.c["mes"]), "dia": mesa.c["dia"],
            "costo": int(costo), "valor": float(valor), "lectura": lectura}


def _del_panel(mesa: _Mesa) -> dict:
    return {"mes": mesa.c["mes"], "parcial": mesa.c["parcial"], "dia": mesa.c["dia"], "mesa": mesa}


# ── Decirlo ───────────────────────────────────────────────────────────────
def _registros_de(clave: str) -> str:
    return {"sin_filtros": t("sin los filtros que tienes puestos"),
            "con_lo_de_fuera": t("contando también lo que aquí dejaste por fuera"),
            "sin_repetidas": t("sin las filas repetidas"),
            "sin_negativos": t("sin los valores negativos")}.get(clave, "")


def _que_es(h: dict) -> str:
    cifra = t("Registros") if h["metrica"] == CV.CONTEO else str(h["metrica"])
    return {"real": cifra, "meta": t("La meta de {cifra}", cifra=cifra),
            "cumplimiento": t("El cumplimiento de meta en {cifra}", cifra=cifra),
            "vs_anio": t("El cambio de {cifra} contra el año anterior", cifra=cifra),
            "vs_mes": t("El cambio de {cifra} contra el mes anterior", cifra=cifra),
            "parte": t("La parte de {cifra} que hace uno solo", cifra=cifra),
            "promedio_mes": t("El promedio mensual de {cifra}", cifra=cifra),
            "promedio_registro": t("El promedio de {cifra} por registro", cifra=cifra),
            "registros": t("La cantidad de registros")}[h["que"]]


def _valor(h: dict, valor=None) -> str:
    v = h["valor"] if valor is None else valor
    return pct(v * 100, 2, signo=h["que"].startswith("vs")) if h["lectura"]["pct"] else exacto(v)


def _mismo_en_panel(h: dict, panel: dict) -> Optional[dict]:
    """La cifra equivalente del panel: todo el grupo, sus registros y el periodo que el panel muestra."""
    mesa = panel["mesa"]
    actual = panel["mes"]
    if h["desde"] == h["hasta"]:
        # Un mes suelto solo se compara con el mes en curso cuando lo distinto ES el mes.
        igual_mes = h["dim"] is not None or h["universo"] != "panel"
        desde = hasta = h["hasta"] if igual_mes and h["hasta"] in mesa.meses else actual
    elif h["desde"].month == 1 and h["desde"].year == h["hasta"].year:
        cerrado = actual - 1 if panel["parcial"] and actual.month > 1 else actual
        otra_cosa = h["dim"] is not None or h["universo"] != "panel"
        hasta = h["hasta"] if h["desde"].year != actual.year and otra_cosa and h["hasta"] in mesa.meses else cerrado
        desde = pd.Period(year=hasta.year, month=1, freq="M")
    elif h["dim"] is None and h["universo"] == "panel":
        # Un tramo cualquiera, con todo lo demás igual: lo distinto es el periodo.
        hasta = actual - 1 if panel["parcial"] and actual.month > 1 else actual
        desde = pd.Period(year=hasta.year, month=1, freq="M")
    else:
        desde, hasta = h["desde"], h["hasta"]
    i = max(0, mesa.meses.get_indexer([desde])[0]) if desde >= mesa.meses[0] else 0
    j = mesa.meses.get_indexer([min(hasta, mesa.meses[-1])])[0]
    if j < i:
        return None
    real = float(mesa.real[i:j + 1].sum())
    if h["metrica"] != mesa.metrica:
        que = "real"
    else:
        que = h["que"]
    if que == "cumplimiento" and mesa.meta is not None:
        con = mesa.meta[i:j + 1] > 0
        meta = float(mesa.meta[i:j + 1].sum())
        valor = float(mesa.real[i:j + 1][con].sum()) / meta if meta else None
    elif que == "real":
        valor = real
    elif que == "meta" and mesa.meta is not None:
        valor = float(mesa.meta[i:j + 1].sum())
    else:
        valor = None
    if valor is None:
        return None
    return {**h, "metrica": mesa.metrica, "que": que, "universo": "panel", "dim": None, "modo": None, "quien": None, "desde": mesa.meses[i],
            "hasta": mesa.meses[j], "valor": valor, "parcial": bool(panel["parcial"] and mesa.meses[j] == actual), "dia": panel["dia"]}


def describir(h: dict) -> str:
    """«Ventas de enero a noviembre de 2026, sin Norte, sin las filas repetidas»."""
    quien = ""
    if h["dim"] is not None:
        quien = (t(", solo {nombre}", nombre=h["quien"]) if h["modo"] == "solo" else t(", sin {nombre}", nombre=h["quien"]))
    registros = _registros_de(h["universo"])
    return t("{que} de {periodo}{quien}{registros}", que=_que_es(h),
             periodo=periodo_txt(h["desde"], h["hasta"], h["dia"] if h["parcial"] else None), quien=quien,
             registros=f", {registros}" if registros else "")


def explicar_hallazgo(h: dict, panel: Optional[dict]) -> dict:
    """{titulo, valor, causas: [texto], pasos: [texto], panel: texto|None, igual: bool}: qué tiene de distinto y qué hacer."""
    ref = _mismo_en_panel(h, panel) if panel else None
    causas, pasos = [], []
    fin = h["hasta"]
    misma_medida = ref is not None and ref["que"] == h["que"] and ref["metrica"] == h["metrica"]
    if ref is not None and (h["desde"], h["hasta"]) != (ref["desde"], ref["hasta"]):
        causas.append(t("**El periodo.** La otra cifra es de {suyo}; el panel está mostrando {tuyo}.",
                        suyo=periodo_txt(h["desde"], fin, h["dia"] if h["parcial"] else None),
                        tuyo=periodo_txt(ref["desde"], ref["hasta"], ref["dia"] if ref["parcial"] else None)))
        pasos.append(t("En «🎚️ Filtros» pon el periodo {periodo}.", periodo=periodo_txt(h["desde"], fin)))
    if h["dim"] is not None:
        if h["modo"] == "solo":
            causas.append(t("**A quién cuenta.** Solo suma «{nombre}» ({columna}), no a todo el grupo.", nombre=h["quien"], columna=h["dim"]))
            pasos.append(t("En «🎚️ Filtros» elige {columna}: {nombre}.", columna=h["dim"], nombre=h["quien"]))
        else:
            causas.append(t("**A quién le falta.** No cuenta a «{nombre}» ({columna}).", nombre=h["quien"], columna=h["dim"]))
            pasos.append(t("Pregunta por qué «{nombre}» no está en el otro informe. Para verlo igual aquí, déjalo por fuera en "
                           "«✂️ Qué usar del archivo».", nombre=h["quien"]))
    if h["universo"] == "sin_filtros":
        causas.append(t("**Los filtros.** El otro informe no tiene los filtros que tú tienes puestos."))
        pasos.append(t("En «🎚️ Filtros» pulsa «✕ Limpiar filtros»."))
    elif h["universo"] == "con_lo_de_fuera":
        causas.append(t("**Lo que dejaste por fuera.** El otro informe suma un mes o unos registros que aquí no cuentan."))
        pasos.append(t("Revísalo en «✂️ Qué usar del archivo»: ahí se vuelve a contar con un clic."))
    elif h["universo"] == "sin_repetidas":
        causas.append(t("**Filas repetidas.** El archivo trae filas idénticas: el panel las suma y el otro informe no."))
        pasos.append(t("Si de verdad sobran, quítalas en «🧹 Ordenar y corregir»."))
    elif h["universo"] == "sin_negativos":
        causas.append(t("**Los negativos.** El otro informe no resta devoluciones ni ajustes."))
        pasos.append(t("Acuerda con el otro informe si las devoluciones se restan o no."))
    if h["que"] not in ("real", "cumplimiento") or not misma_medida:
        causas.append(t("**Qué mide.** La otra cifra es: {que}.", que=_que_es(h)))
    return {"titulo": describir(h), "valor": _valor(h), "causas": causas, "pasos": pasos, "igual": not causas,
            "panel": None if ref is None or not causas else t("En el panel: {que} = **{valor}**", que=describir(ref), valor=_valor(ref))}


def _en_frase(titulo: str) -> str:
    """«El cumplimiento de…» en medio de una frase va en minúscula; el nombre de una columna se deja como está."""
    return titulo[:1].lower() + titulo[1:] if re.match(r"(El|La|The) ", titulo) else titulo


def en_otras_hojas(libro: dict, abierta: str, texto: str) -> Optional[dict]:
    """La cifra no sale en la hoja abierta: ¿sale en otra del mismo libro? Solo cuenta lo sencillo (todo el grupo de esa
    hoja, en un periodo normal): con más hojas hay más casualidades. Devuelve una `lectura` o None."""
    from .depurar import aplicar
    from .resumen_dia import metas_disponibles, metrica_principal
    for nombre, item in (libro.get("sheets") or {}).items():
        if nombre == abierta or not isinstance(item, dict) or not isinstance(item.get("processed"), pd.DataFrame) or item["processed"].empty:
            continue
        df, schema = aplicar(item["processed"], item["profile"]["schema"], item.get("depuracion"))
        fecha = columna_fecha(df, schema)
        metrica = metrica_principal(df, schema, {}) if fecha else None
        if not metrica or metrica not in df.columns:
            continue
        metas = metas_disponibles(df, schema, metrica, fecha, libro, nombre, {})[0]
        r = buscar(texto, universos(df, schema, metrica, metas), metrica)
        sirve = [h for h in r["halladas"] if h["dim"] is None and h["universo"] == "panel" and h["costo"] <= 1]
        if sirve:
            h = explicar_hallazgo(sirve[0], None)
            escrita = " ".join(str(texto).split())[:60]
            return {"tono": "bien", "titular": t("{cifra} sale en otra hoja, «{hoja}»: {que}", cifra=escrita, hoja=nombre, que=_en_frase(h["titulo"])),
                    "texto": t("Los dos informes miran hojas distintas del mismo archivo. En la que tienes abierta no sale."),
                    "hallazgos": [{**h, "igual": False, "panel": None,
                                   "causas": [t("**La hoja.** La otra cifra sale de «{suya}» y tú tienes abierta «{tuya}».", suya=nombre, tuya=abierta)],
                                   "pasos": [t("Cambia de hoja en el menú, en «Hoja».")]}]}
    return None


def lectura(r: dict, texto: str) -> dict:
    """La conclusión de la búsqueda: {tono, titular, texto, hallazgos}."""
    escrita = " ".join(str(texto or "").split())[:60]
    if not r["lecturas"]:
        return {"tono": "neutro", "titular": t("Escribe la cifra que le da a la otra persona"),
                "texto": t("Por ejemplo: 1.234.567, 6,4 M o 95,8 %. Entre más completa, mejor se encuentra."), "hallazgos": []}
    hallazgos = [explicar_hallazgo(h, r.get("panel")) for h in r["halladas"]]
    if not hallazgos:
        cerca = r.get("cerca")
        parecida = (t("Lo más parecido es {que}: {valor}.", que=_en_frase(describir(cerca)), valor=_valor(cerca)) + " ") if cerca else ""
        return {"tono": "alerta", "titular": t("Con los datos de este archivo no sale {cifra}", cifra=escrita),
                "texto": parecida + t("Probé cada periodo, con y sin filtros, con y sin cada elemento. Lo más probable es que "
                                      "el otro informe use otros datos: sube su archivo en la otra pestaña y te digo en qué se diferencian."),
                "hallazgos": []}
    primero = hallazgos[0]
    que = _en_frase(primero["titulo"])
    if len(hallazgos) == 1:
        # Con «106,6 %» hay muchas combinaciones que dan lo mismo: solo es seguro si es lo que el panel muestra.
        seguro = r["digitos"] >= 5 or (r["digitos"] == 4 and primero["igual"])
        titular = (t("Ya sé de dónde sale {cifra}: {que}", cifra=escrita, que=que) if seguro
                   else t("{cifra} puede ser esto: {que}", cifra=escrita, que=que))
        return {"tono": "bien", "titular": titular,
                "texto": (t("Es la misma cifra del panel: cuadra.") if primero["igual"] else primero["panel"] or "")
                + ("" if seguro else " " + t("Con una cifra más completa quedaría más seguro.")), "hallazgos": hallazgos}
    return {"tono": "bien", "titular": t("{cifra} puede ser esto: {que}", cifra=escrita, que=que),
            "texto": t("Hay {n} explicaciones posibles, la más simple primero. Escribe la cifra con más dígitos para salir de dudas.",
                       n=r["total"]), "hallazgos": hallazgos}
