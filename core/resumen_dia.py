"""«🧭 Tablero del mes»: el tablero de la sección «¿Cómo vamos?» (antes «Resumen del día»).

Junta en una sola lectura lo que antes estaba repartido en Inicio, Resumen y
Cómo vamos, y suma gráficos que no existían. Todo sale de los mismos motores
que ya usa el panel —no hay un segundo cálculo de nada—:

- el avance del mes contra la meta y contra lo esperado al día del corte,
  la proyección y lo que falta por día: `core/como_vamos.como_vamos`;
- las jugadas valoradas en plata: `dashboard["gerencia"]["oportunidades"]`;
- las alertas altas: `dashboard["alerts"]`.

Lo nuevo es la lectura en bloques, cada uno con sus cifras y su «qué dice»:
la curva del mes, la venta de cada día, el desglose por la dimensión
principal con semáforo, quién sube y quién baja frente al mes anterior al
mismo día, la mezcla (canal, producto…), los últimos 13 meses, el patrón por
día de la semana y la concentración (cuántos hacen la mayor parte, y quién
dejó de moverse).

Funciona con cualquier archivo que tenga una fecha: si no hay meta se lee
contra el mes anterior; si no hay una dimensión que sirva, ese bloque no
sale. Devuelve `None` sin fecha (la vista usa entonces el Inicio de siempre).

Las comparaciones van contra el grupo completo visible (regla del proyecto):
los porcentajes de participación y las posiciones se calculan sobre todos.

Todos los textos van en texto plano; `**así**` marca lo que va en negrita.
Sin Streamlit.
"""
from __future__ import annotations

from core.idioma import mes_corto

from .gramatica import cantidad_de, plural

import re
from typing import Optional

import numpy as np
import pandas as pd

from . import como_vamos as CV
from .diagnostics import _fmt, _mes
from .explorador import columna_fecha, metricas as _metricas_explorador
from .performance import META_RE

_DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
_DIAS_CORTO = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]
from .encabezados import RE_CANAL_INGLES, RE_CLIENTE_INGLES, RE_PERSONA_INGLES, palabras_ingles

_MEZCLA_RE = re.compile(r"canal|segment|categor|l[ií]nea|tipo|producto|marca|familia|modalidad|servicio|"
    + RE_CANAL_INGLES + "|" + palabras_ingles("plan|products?|brands?|families|services?"), re.I)
_ENTIDAD_RE = re.compile(r"cliente|punto|pdv|tienda|agente|asesor|vendedor|c[oó]digo|nit|c[eé]dula|usuario|cuenta"
    + "|" + RE_CLIENTE_INGLES + "|" + RE_PERSONA_INGLES,
                         re.I)


# ── Formatos ──────────────────────────────────────────────────────────────
def _ok(v) -> bool:
    return v is not None and not (isinstance(v, float) and (np.isnan(v) or np.isinf(v)))


def _pct(v, signo: bool = False) -> str:
    if not _ok(v):
        return "—"
    return porcentaje(v * 100, 0, signo=signo)


def _tono(v, umbral: float = 0.0) -> str:
    if not _ok(v):
        return ""
    return "bien" if v > umbral else "mal" if v < -umbral else ""


from .contexto import contraste_historia, contraste_meta  # noqa: E402
from .idioma import mes_largo, pct as porcentaje, puntos, t as traducir, tn


def _tono_meta(x) -> str:
    """Contra lo que toca (meta o lo normal hoy): verde ≥ 100 %, amarillo ≥ 90 % (el «cerca» del
    semáforo por persona), rojo por debajo. Un solo criterio para todas las cifras."""
    if not _ok(x):
        return ""
    return "bien" if x >= 1 else "alerta" if x >= CV.UMBRAL_CERCA else "mal"


def _mes_corto(p) -> str:
    t = pd.Period(p, "M") if not isinstance(p, pd.Period) else p
    return f"{mes_corto(t.month)} {str(t.year)[2:]}"


def _txt(v) -> str:
    return str(v) if _ok(v) else traducir("(vacío)")


# ── Qué mirar ─────────────────────────────────────────────────────────────
def metrica_principal(df: pd.DataFrame, schema: dict, dashboard: Optional[dict] = None):
    """La cifra que se lee: la que eligió el usuario, la principal del panel o,
    si no hay una cifra que se sume, la cantidad de registros."""
    candidatas = [m for m in _metricas_explorador(df, schema)
                  if not META_RE.search(str(m).lower()) and "%" not in str(m) and "cumpl" not in str(m).lower()]
    for pref in (schema.get("metrica_preferida"), (dashboard or {}).get("primary_metric")):
        if pref in candidatas:
            return pref
    return candidatas[0] if candidatas else CV.CONTEO


def metas_disponibles(df: pd.DataFrame, schema: dict, metrica, fecha: str, workbook: Optional[dict] = None,
                      sheet: Optional[str] = None, filtros: Optional[dict] = None, dim=None):
    """(metas ya recortadas por los filtros, de dónde vienen, aviso).

    De otro archivo si la base viene de varios unidos (`core/consolidar.py`),
    o de una columna de meta de la misma tabla. Si un filtro no se puede
    aplicar a la meta, no se compara contra la meta completa: se avisa."""
    from .consolidar import HOJA_BASE, metas_para
    from .performance import columna_meta
    res = (workbook or {}).get("consolidado")
    if res and sheet == HOJA_BASE:
        metas, serie = metas_para(res, metrica, dim)
        if metas is not None:
            recortadas, sin = CV.recortar_metas(metas, filtros or {})
            if sin:
                return (
                    None,
                    None,
                    (
                        traducir(
                            "La meta está fijada por {claves}: no se puede recortar por {filtros}, "
                            "así que con ese filtro se muestra lo real sin meta.",
                            claves=", ".join((f"«{c}»" for c in serie["claves"])) or "total",
                            filtros=", ".join((f"«{c}»" for c in sin)),
                        )
                    ),
                )
            return recortadas, traducir("meta de «{tabla}» ({origen})",
                            tabla=serie['tabla'],
                            origen=serie['como']), None
    meta_col = columna_meta(df, schema, metrica) if metrica != CV.CONTEO else None
    if meta_col:
        dims = [c for c in df.columns if c in set(schema.get("categorical", [])) | set(schema.get("ids", []))]
        from .contexto import metas_columna
        metas, como = metas_columna(df, fecha, meta_col, metrica, dims)
        if metas is not None:
            return metas, como, None
    return None, None, None


def _categoricas(df: pd.DataFrame, schema: dict) -> list:
    fechas = set(schema.get("dates", []))
    cols = set(schema.get("categorical", [])) | set(schema.get("ids", [])) | set(schema.get("geography", []))
    return [c for c in df.columns if c in cols and c not in fechas]


def dimension_mezcla(df: pd.DataFrame, schema: dict, principal) -> Optional[str]:
    """Una segunda mirada de pocas opciones (canal, producto, segmento…)."""
    candidatas = [c for c in _categoricas(df, schema) if c != principal and 2 <= df[c].nunique(dropna=True) <= 8]
    if not candidatas:
        return None
    return sorted(candidatas, key=lambda c: (not _MEZCLA_RE.search(str(c)), abs(df[c].nunique() - 4)))[0]


def dimension_entidad(df: pd.DataFrame, schema: dict, excluir=()) -> Optional[str]:
    """La columna de «quiénes» con muchos valores (clientes, puntos, asesores)."""
    candidatas = [c for c in _categoricas(df, schema) if c not in excluir and df[c].nunique(dropna=True) >= 12]
    if not candidatas:
        return None
    return sorted(candidatas, key=lambda c: (not _ENTIDAD_RE.search(str(c)), -df[c].nunique()))[0]


# ── Bloques ───────────────────────────────────────────────────────────────
def _estado(t: dict, r: dict, c: dict) -> tuple[str, Optional[float]]:
    if t["meta"] and t["cumplimiento"] is not None:
        if not c["parcial"]:
            return ("bien" if t["cumplimiento"] >= 1 else "mal"), None
        dif = t["cumplimiento"] - r["parte"]
        if dif >= 0:
            return "bien", dif
        return ("alerta" if t["cumplimiento"] >= r["parte"] * CV.UMBRAL_CERCA else "mal"), dif
    return _tono(t.get("var_anterior"), 0.02) or "neutro", None


def _titular(cv: dict, etiqueta: str, dif) -> str:
    c, t = cv["corte"], cv["total"]
    if t["meta"] and c["parcial"] and dif is not None:
        plantilla = (
            "Vamos {diferencia} adelante de lo normal" if dif >= 0 else "Vamos {diferencia} atrás de lo normal"
        )
        # Una diferencia que se redondea a cero no se dice «0 puntos atrás».
        frase = (traducir("Vamos justo en lo normal para esta fecha") if round(abs(dif) * 100) == 0
                 else traducir(plantilla, diferencia=puntos(abs(dif) * 100, 0, unidad="puntos")))
        if t["proyeccion"] is not None:
            frase += traducir(" y el mes apunta a {cierre}", cierre=_fmt(t['proyeccion']))
        return frase + "."
    if t["meta"] and not c["parcial"]:
        return traducir("{mes} cerró en el {cumplimiento} de la meta.",
                   mes=_mes(c['mes'].to_timestamp()).capitalize(),
                   cumplimiento=_pct(t['cumplimiento']))
    frase = traducir("Llevamos {real} de {metrica}", real=_fmt(t['real']), metrica=etiqueta)
    if t.get("var_anterior") is not None:
        cambio = t["var_anterior"]
        plantilla = ", {cambio} más que {mes} {corte}" if cambio >= 0 else ", {cambio} menos que {mes} {corte}"
        frase += traducir(plantilla, cambio=porcentaje(abs(cambio) * 100, 0),
                          mes=_mes(cv["mes_anterior"].to_timestamp()), corte=cv["como_anterior"])
    return frase + "."


def _anio_corrido(f: pd.Series, v: pd.Series, c: dict, metas: Optional[pd.DataFrame]) -> Optional[dict]:
    fin = c["fecha"]
    inicio = pd.Timestamp(year=fin.year, month=1, day=1)
    actual = float(v[(f >= inicio) & (f <= fin + pd.Timedelta(days=1) - pd.Timedelta(microseconds=1))].sum())
    out = {"real": actual, "var_aa": None, "cumplimiento": None}
    ini_aa, fin_aa = inicio - pd.DateOffset(years=1), fin - pd.DateOffset(years=1)
    if f.min() <= ini_aa + pd.Timedelta(days=20):
        pasado = float(v[(f >= ini_aa) & (f <= fin_aa + pd.Timedelta(days=1))].sum())
        if pasado > 0:
            out["var_aa"] = actual / pasado - 1
    if metas is not None and len(metas):
        m = metas.groupby("_mes")["Meta"].sum()
        meses = [p for p in m.index if p.year == fin.year and p <= c["mes"]]
        if meses:
            objetivo = float(sum(m[p] for p in meses if p < c["mes"]))
            if c["mes"] in m.index:
                objetivo += float(m[c["mes"]]) * (1.0 if not c["parcial"] else min(1.0, c["dia"] / c["dias_mes"]))
            if objetivo > 0:
                out["cumplimiento"] = actual / objetivo
    return out


def _kpis(cv: dict, diaria: list, anio: Optional[dict]) -> list[dict]:
    c, t, r = cv["corte"], cv["total"], cv["ritmo"]
    ant = _mes_corto(cv["mes_anterior"])
    acum = [x["acumulado"] for x in (cv.get("_actual") or [])]
    salida = [
        {
            "clave": "lleva",
            "etiqueta": (
                traducir("Llevamos") if c["parcial"] else traducir("Total {mes}", mes=_mes_corto(c["mes"]))
            ),
            "valor": _fmt(t["real"]),
            "nota": (
                (
                    traducir("{cambio} vs {mes} al mismo día", cambio=_pct(t["var_anterior"], True), mes=ant)
                    if c["parcial"]
                    else traducir("{cambio} vs {mes}", cambio=_pct(t["var_anterior"], True), mes=ant)
                )
                if t["var_anterior"] is not None
                else traducir("al {fecha}", fecha=c["texto"])
            ),
            "tono": _tono(t["var_anterior"], 0.0),
            "spark": acum,
        }
    ]
    if t["meta"]:
        salida.append(
            {
                "clave": "cumpl",
                "etiqueta": traducir("Cumplimiento"),
                "valor": _pct(t["cumplimiento"]),
                "nota": (
                    traducir("lo normal hoy: {esperado}", esperado=_pct(r["parte"]))
                    if c["parcial"]
                    else traducir("meta {meta}", meta=_fmt(t["meta"]))
                ),
                "tono": _tono_meta(
                    (t["cumplimiento"] or 0) / r["parte"]
                    if c["parcial"] and r["parte"]
                    else t["cumplimiento"]
                ),
                "spark": [],
            }
        )
    elif t.get("ritmo_dia") is not None:
        salida.append(
            {
                "clave": "ritmo",
                "etiqueta": traducir("Ritmo diario"),
                "valor": _fmt(t["ritmo_dia"]),
                "nota": traducir("en {dias} días", dias=c["dia"]),
                "tono": "",
                "spark": [d["valor"] for d in diaria],
            }
        )
    if t["proyeccion"] is not None and c["parcial"]:
        salida.append({"clave": "proy", "etiqueta": traducir("Cierre proyectado"), "valor": _fmt(t["proyeccion"]),
                       "nota": (traducir("{cumplimiento} de la meta",
                            cumplimiento=_pct(t['cumplimiento_proyectado'])) if t["cumplimiento_proyectado"]
                                is not None else traducir("si sigue el ritmo normal")),
                       "tono": _tono_meta(t["cumplimiento_proyectado"]) if t["meta"] else "",
                       "spark": []})
    if t["meta"] and t["por_dia"] is not None and c["parcial"]:
        salida.append({"clave": "falta", "etiqueta": traducir("Falta por día"), "valor": _fmt(t["por_dia"]),
                       "nota": traducir("para llegar a {meta}", meta=_fmt(t['meta'])),
                       "tono": _tono_meta(t["cumplimiento_proyectado"]) if t["falta"] else "bien",
                       "spark": []})
    if t["var_aa"] is not None:
        salida.append(
            {
                "clave": "aa",
                "etiqueta": traducir("vs {mes}", mes=_mes_corto(cv["anio_pasado"])),
                "valor": _pct(t["var_aa"], True),
                "nota": traducir("{real} el año pasado", real=_fmt(t["anio_pasado"])),
                "tono": _tono(t["var_aa"]),
                "spark": [],
            }
        )
    if anio and (anio.get("cumplimiento") is not None or anio.get("var_aa") is not None):
        if anio.get("cumplimiento") is not None:
            nota = (traducir("{anio} iba en {cumplimiento} ({rango})",
                        anio=anio['anio_ant'],
                        cumplimiento=_pct(anio['cumpl_ant']),
                        rango=anio['rango'])
                    if anio.get("cumpl_ant") is not None
                    else traducir("{real} a la fecha", real=_fmt(anio['real'])))
            salida.append(
                {
                    "clave": "anio",
                    "etiqueta": traducir("Año {anio} vs meta", anio=c["mes"].year),
                    "valor": _pct(anio["cumplimiento"]),
                    "nota": nota,
                    "tono": _tono_meta(anio["cumplimiento"]),
                    "spark": [],
                }
            )
        else:
            salida.append(
                {
                    "clave": "anio",
                    "etiqueta": traducir("Año {anio}", anio=c["mes"].year),
                    "valor": _pct(anio["var_aa"], True),
                    "nota": traducir("{real} vs el año pasado a la fecha", real=_fmt(anio["real"])),
                    "tono": _tono(anio["var_aa"]),
                    "spark": [],
                }
            )
    if diaria and len(diaria) >= 3:
        mejor = max(diaria, key=lambda d: d["valor"])
        salida.append({"clave": "mejor", "etiqueta": traducir("Mejor día"), "valor": _fmt(mejor["valor"]),
                       "nota": f"{mejor['nombre']} {mejor['dia']}", "tono": "", "spark": []})
    return salida[:6]


def _curva(cv: dict) -> Optional[dict]:
    s = cv.get("serie_diaria")
    if s is None or s.empty:
        return None
    c, t = cv["corte"], cv["total"]
    lineas = {k: [(int(d), float(a)) for d, a in zip(g["dia"], g["acumulado"])] for k, g in s.groupby("serie")}
    if len(lineas.get("actual", [])) < 2:
        return None
    lectura = []
    if "anterior" in lineas:
        a = dict(lineas["anterior"])
        hoy = a.get(c["dia"]) or (max(v for d, v in a.items() if d <= c["dia"]) if any(d <= c["dia"] for d in a) else None)
        if hoy:
            lectura.append(traducir("Al día {dia} van **{cambio}** frente a {mes} a la misma altura.",
                            dia=c['dia'],
                            cambio=_pct(t['real'] / hoy - 1, True),
                            mes=_mes(cv['mes_anterior'].to_timestamp())))
    if t["proyeccion"] is not None:
        lectura.append(traducir("Si sigue el ritmo normal, el mes cierra en **{cierre}**",
                           cierre=_fmt(t['proyeccion']))
                       + (traducir(" ({cumplimiento} de la meta).",
                            cumplimiento=_pct(t['cumplimiento_proyectado'])) if t["meta"] else "."))
    return {"dia": c["dia"], "dias_mes": c["dias_mes"], "actual": lineas.get("actual", []),
            "anterior": lineas.get("anterior", []), "meta_curva": lineas.get("meta", []), "meta": t["meta"],
            "proyeccion": t["proyeccion"], "lectura": lectura,
            "nombre_anterior": mes_largo(cv["mes_anterior"].month)}


def _diaria(f: pd.Series, v: pd.Series, c: dict) -> list[dict]:
    if not c["diario"]:
        return []
    en_mes = f.dt.to_period("M") == c["mes"]
    por_dia = v[en_mes].groupby(f[en_mes].dt.day).sum()
    if len(por_dia) < 2:
        return []
    salida = []
    for d in range(1, c["dia"] + 1):
        t = pd.Timestamp(year=c["mes"].year, month=c["mes"].month, day=d)
        salida.append({"dia": d, "valor": float(por_dia.get(d, 0.0)), "finde": t.dayofweek >= 5,
                       "nombre": traducir(_DIAS[t.dayofweek])})
    return salida


def _lectura_diaria(diaria: list) -> list[str]:
    if len(diaria) < 3:
        return []
    habiles = [d["valor"] for d in diaria if not d["finde"]]
    findes = [d["valor"] for d in diaria if d["finde"]]
    mejor = max(diaria, key=lambda d: d["valor"])
    frases = [traducir("El mejor día fue el **{dia} {fecha}** ({valor}).",
                  dia=mejor['nombre'],
                  fecha=mejor['dia'],
                  valor=_fmt(mejor['valor']))]
    if habiles:
        frases.append(
            traducir("Un día hábil deja en promedio **{promedio}**", promedio=_fmt(float(np.mean(habiles))))
            + (
                traducir("; un fin de semana, {promedio}.", promedio=_fmt(float(np.mean(findes))))
                if findes
                else "."
            )
        )
    ultimos, previos = [d["valor"] for d in diaria[-7:]], [d["valor"] for d in diaria[-14:-7]]
    if len(previos) == 7 and sum(previos) > 0:
        cambio = sum(ultimos) / sum(previos) - 1
        frases.append(traducir("Los últimos 7 días van **{cambio}** frente a los 7 anteriores.",
                          cambio=_pct(cambio, True)))
    return frases


def _por_dim(cv: dict, limite: int = 10) -> Optional[dict]:
    pdim, c, r = cv.get("por_dim"), cv["corte"], cv["ritmo"]
    if pdim is None or pdim.empty:
        return None
    con_meta = bool(cv["meta_por_dim"]) and pdim["meta"].notna().any()
    total = float(pdim["real"].sum()) or 1.0
    filas = pdim.copy()
    if con_meta:
        filas = filas[filas["meta"].notna() & (filas["meta"] > 0)]
        escala = max(1.0, float(filas["cumplimiento"].max() or 1.0))
    else:
        filas = filas.sort_values("real", ascending=False)
        escala = float(filas["real"].max() or 1.0)
    n = len(filas)
    salida = []
    for i, (_, x) in enumerate(filas.head(limite).iterrows()):
        estado = {CV.AL_DIA: "bien", CV.CERCA: "alerta", CV.ATRASADO: "mal"}.get(x["estado"], "")
        if con_meta:
            w, valor = float(x["cumplimiento"]) / escala * 100, _pct(x["cumplimiento"])
            nota = traducir("{real} de {meta}", real=_fmt(x['real']), meta=_fmt(x['meta']))
        else:
            w, valor = float(x["real"]) / escala * 100, _fmt(x["real"])
            nota = traducir("{parte} del total", parte=porcentaje(x['real'] / total * 100, 0))
        salida.append({"nombre": _txt(x["nombre"]), "valor": valor, "w": max(0.0, min(100.0, w)), "tono": estado,
                       "nota": nota, "puesto": i + 1, "var": _pct(x["var_anterior"], True) if _ok(x["var_anterior"]) else "",
                       "var_tono": _tono(x["var_anterior"], 0.0)})
    lectura = []
    if con_meta:
        al_dia = int((filas["estado"] == CV.AL_DIA).sum())
        lectura.append(
            traducir("**{al_dia} de {total}** van al día", al_dia=al_dia, total=n)
            + (traducir(" (lo normal hoy: {esperado}).", esperado=_pct(r["parte"])) if c["parcial"] else ".")
        )
        atras = filas[filas["estado"] == CV.ATRASADO].sort_values("cumplimiento")
        if len(atras):
            lectura.append(traducir("Más atrasados: ") + ", ".join(f"**{_txt(a)}** ({_pct(b)})" for a, b in
                                                          zip(atras["nombre"].head(3), atras["cumplimiento"].head(3))) + ".")
        prom = float(filas["real"].sum() / filas["meta"].sum())
        lectura.append(traducir("El grupo completo ({total}) va en **{cumplimiento}** de su meta.",
                           total=n,
                           cumplimiento=_pct(prom)))
        # El contexto: el que más vende no es necesariamente el que mejor va (core/contexto).
        nombres = filas["nombre"].map(_txt)
        c_meta = contraste_meta(pd.Series(filas["real"].to_numpy(float), index=nombres),
                                pd.Series(filas["meta"].to_numpy(float), index=nombres),
                                float(r["parte"]) if c["parcial"] else None, _fmt)
        if c_meta:
            lectura.insert(1, c_meta["texto"])
    else:
        lider = filas.iloc[0]
        # Sin meta, el volumen dice cuánto pesa cada uno, no quién va mejor.
        lectura.append(traducir("**{nombre}** es el que más pesa: el {parte} del total del grupo ({grupo}).",
                           nombre=_txt(lider['nombre']),
                           parte=porcentaje(lider['real'] / total * 100, 0),
                           grupo=cantidad_de(len(pdim), cv['dim'])))
        if "anterior" in filas.columns:
            nombres = filas["nombre"].map(_txt)
            c_hist = contraste_historia(
                pd.Series(filas["real"].to_numpy(float), index=nombres),
                pd.Series(
                    pd.to_numeric(filas["anterior"], errors="coerce").to_numpy(float), index=nombres
                ).fillna(0.0),
                (
                    traducir("{mes} al mismo día", mes=_mes_corto(cv["mes_anterior"]))
                    if c["parcial"]
                    else _mes_corto(cv["mes_anterior"])
                ),
                _fmt,
            )
            if c_hist:
                lectura.append(c_hist["texto"])
        top3 = float(filas["real"].head(3).sum()) / total
        if len(filas) > 4 and len(lectura) < 3:
            lectura.append(traducir("Los 3 primeros suman el **{parte}**.", parte=porcentaje(top3 * 100, 0)))
    medidores = None
    if con_meta and 2 <= n <= 6:
        ref = float(r["parte"]) if c["parcial"] else 1.0
        medidores = [{"nombre": _txt(x["nombre"]), "valor": float(x["cumplimiento"]), "ref": ref,
                      "cifra": traducir("{real} de {meta}",
                            real=_fmt(float(x['real'])),
                            meta=_fmt(float(x['meta'])))}
                     for _, x in filas.iterrows()]
    salida_bloque = {"dim": str(cv["dim"]), "filas": salida, "con_meta": con_meta, "n": n,
            "marca": (r["parte"] / escala * 100) if con_meta and c["parcial"] else (100 / escala if con_meta else None),
            "lectura": lectura}
    if medidores:
        salida_bloque["medidores"] = medidores
    return salida_bloque


def _movimientos(cv: dict) -> Optional[dict]:
    pdim = cv.get("por_dim")
    if pdim is None or pdim.empty or pdim["anterior"].isna().all():
        return None
    x = pdim.assign(delta=pdim["real"] - pdim["anterior"].fillna(0.0))
    x = x[x["delta"].abs() > 0]
    if len(x) < 2:
        return None
    mayor = float(x["delta"].abs().max())

    def _fila(r):
        return {"nombre": _txt(r["nombre"]), "delta": _fmt(r["delta"]) if r["delta"] < 0 else "+" + _fmt(r["delta"]),
                "w": abs(float(r["delta"])) / mayor * 100,
                "var": _pct(r["var_anterior"], True) if _ok(r["var_anterior"]) else "nuevo", "tono": _tono(r["delta"])}
    suben = [_fila(r) for _, r in x[x["delta"] > 0].sort_values("delta", ascending=False).head(4).iterrows()]
    bajan = [_fila(r) for _, r in x[x["delta"] < 0].sort_values("delta").head(4).iterrows()]
    lectura = []
    if suben:
        lectura.append(traducir("Lo que más empuja: **{nombre}** ({cambio}).",
                           nombre=suben[0]['nombre'],
                           cambio=suben[0]['delta']))
    if bajan:
        lectura.append(traducir("Lo que más frena: **{nombre}** ({cambio}).",
                           nombre=bajan[0]['nombre'],
                           cambio=bajan[0]['delta']))
    return {"dim": str(cv["dim"]), "suben": suben, "bajan": bajan, "como": cv["como_anterior"],
            "contra": _mes(cv["mes_anterior"].to_timestamp()), "lectura": lectura}


def _mezcla(df, f, v, c, dim, cv) -> Optional[dict]:
    if not dim:
        return None
    dias = CV._dias_por_mes(f)
    en_mes = f.dt.to_period("M") == c["mes"]
    m_ant, _ = CV._mismo_corte(f, v, cv["mes_anterior"], c, dias)
    claves = df[dim].astype(object)
    hoy = v[en_mes].groupby(claves[en_mes]).sum().sort_values(ascending=False)
    total = float(hoy.sum())
    if total <= 0 or len(hoy) < 2:
        return None
    ant = v[m_ant].groupby(claves[m_ant]).sum() if m_ant.any() else pd.Series(dtype=float)
    filas = []
    for nombre, val in hoy.items():
        a = float(ant.get(nombre, 0.0)) if len(ant) else None
        var = (val / a - 1) if a else None
        filas.append(
            {
                "nombre": _txt(nombre),
                "valor": _fmt(val),
                "part": float(val) / total,
                "part_txt": porcentaje(val / total * 100, 0),
                "var_num": var,
                "var": _pct(var, True) if var is not None else "",
                "tono": _tono(var, 0.0),
            }
        )
    lectura = [traducir("**{nombre}** aporta el {parte} del mes.",
                   nombre=filas[0]['nombre'],
                   parte=filas[0]['part_txt'])]
    con_var = [x for x in filas if x["var"]]
    if con_var and len(ant):
        crece = max(con_var, key=lambda x: round(x["var_num"] * 100))
        cae = min(con_var, key=lambda x: round(x["var_num"] * 100))
        if crece["tono"] == "bien":
            lectura.append(traducir("Crece más **{nombre}** ({cambio}).",
                            nombre=crece['nombre'],
                            cambio=crece['var']))
        if cae["tono"] == "mal":
            lectura.append(traducir("Cae **{nombre}** ({cambio}) frente al mes anterior al mismo día.",
                            nombre=cae['nombre'],
                            cambio=cae['var']))
    return {"dim": str(dim), "filas": filas[:6], "lectura": lectura}


def _tendencia(f, v, c, metas) -> Optional[dict]:
    mensual = v.groupby(f.dt.to_period("M")).sum().sort_index()
    completa = mensual[mensual.index <= c["mes"]].copy()
    mensual = completa.tail(13)
    if len(mensual) < 3:
        return None
    meta_m = metas.groupby("_mes")["Meta"].sum() if metas is not None and len(metas) else None
    meses = []
    for p, val in mensual.items():
        parcial = bool(p == c["mes"] and c["parcial"])
        meses.append({"mes": _mes_corto(p), "periodo": str(p), "valor": float(val), "valor_txt": _fmt(val), "parcial": parcial,
                      "meta": float(meta_m[p]) if meta_m is not None and p in meta_m.index else None,
                      "anio_pasado": float(completa.get(p - 12)) if p - 12 in completa.index and pd.notna(completa.get(p - 12)) else None})
    cerrados = [m for m in meses if not m["parcial"]]
    lectura = []
    if cerrados:
        mejor = max(cerrados, key=lambda m: m["valor"])
        lectura.append(traducir("El mejor mes cerrado fue **{mes}** ({valor}).",
                           mes=mejor['mes'],
                           valor=mejor['valor_txt']))
    if len(cerrados) >= 6:
        ult3, prev3 = sum(m["valor"] for m in cerrados[-3:]), sum(m["valor"] for m in cerrados[-6:-3])
        if prev3 > 0:
            lectura.append(traducir("Los últimos 3 meses cerrados van **{cambio}** frente a los 3 anteriores.",
                            cambio=_pct(ult3 / prev3 - 1, True)))
    con_meta = [m for m in cerrados if m["meta"]]
    if con_meta:
        cumplidos = sum(1 for m in con_meta if m["valor"] >= m["meta"])
        lectura.append(traducir("Se cumplió la meta en **{cumplen} de {total}** meses cerrados.",
                           cumplen=cumplidos,
                           total=len(con_meta)))
    return {"meses": meses, "lectura": lectura}


def _semana(f, v, c) -> Optional[dict]:
    if not c["diario"]:
        return None
    fin = c["fecha"]
    # Solo meses con datos de verdad diarios: un mes que llegó como corte (todo
    # el mes en un solo día) inflaría ese día de la semana.
    dias_mes = CV._dias_por_mes(f)
    periodos = f.dt.to_period("M")
    periodos_unicos = periodos.dropna().unique()
    meses_diarios = {p for p, dias in zip(
        periodos_unicos, pd.Series(periodos_unicos).map(dias_mes).fillna(0).astype(int)
    ) if dias >= 10}
    diarios = periodos.isin(meses_diarios)
    ventana = (f > fin - pd.Timedelta(days=84)) & (f <= fin + pd.Timedelta(days=1)) & diarios
    diario = v[ventana].groupby(f[ventana].dt.normalize()).sum()
    if len(diario) < 21:
        return None
    todos = pd.date_range(diario.index.min(), diario.index.max(), freq="D")
    diario = diario.reindex(todos, fill_value=0.0)
    prom = diario.groupby(diario.index.dayofweek).mean().reindex(range(7), fill_value=0.0)
    media = float(prom.mean()) or 1.0
    dias = [
        {
            "dia": traducir(_DIAS_CORTO[i]),
            "valor": float(prom[i]),
            "valor_txt": _fmt(prom[i]),
            "rel": float(prom[i]) / media - 1,
        }
        for i in range(7)
    ]
    fuerte, debil = max(range(7), key=lambda i: prom[i]), min(range(7), key=lambda i: prom[i])
    lectura = [traducir("El día más fuerte es el **{dia}** ({cambio} sobre el promedio).",
                   dia=traducir(_DIAS[fuerte]),
                   cambio=_pct(prom[fuerte] / media - 1, True)),
               traducir("El más flojo, el **{dia}** ({cambio}).",
                   dia=traducir(_DIAS[debil]),
                   cambio=_pct(prom[debil] / media - 1, True))]
    return {"dias": dias, "lectura": lectura, "semanas": int(len(diario) // 7)}


def _concentracion(df, f, v, c, dim, cv) -> Optional[dict]:
    if not dim:
        return None
    en_mes = f.dt.to_period("M") == c["mes"]
    claves = df[dim].astype(object)
    hoy = v[en_mes].groupby(claves[en_mes]).sum()
    hoy = hoy[hoy > 0].sort_values(ascending=False)
    if len(hoy) < 10:
        return None
    total = float(hoy.sum())
    acum = hoy.cumsum() / total
    n = len(hoy)
    k = max(1, round(n * 0.2))
    parte_top = float(acum.iloc[k - 1])
    puntos = [(0.0, 0.0)] + [((i + 1) / n, float(acum.iloc[i])) for i in np.unique(np.linspace(0, n - 1, 24).astype(int))]
    lectura = [traducir("El 20 % de {dimension} (**{primeros}** de {total}) hace el **{parte}** del mes.",
                   dimension=plural(dim, articulo=True),
                   primeros=k,
                   total=n,
                   parte=porcentaje(parte_top * 100, 0))]
    dias = CV._dias_por_mes(f)
    m_ant, como = CV._mismo_corte(f, v, cv["mes_anterior"], c, dias)
    inactivos = None
    if m_ant.any():
        antes = v[m_ant].groupby(claves[m_ant]).sum()
        antes = antes[antes > 0]
        perdidos = antes[~antes.index.isin(hoy.index)].sort_values(ascending=False)
        if len(perdidos):
            inactivos = {"n": int(len(perdidos)), "valor": _fmt(perdidos.sum()),
                         "nombres": [_txt(x) for x in perdidos.index[:5]]}
            lectura.append(tn(
                len(perdidos),
                "**{grupo}** tenía movimiento en {mes} {corte} y este mes no: {valor} que no volvieron.",
                "**{grupo}** tenían movimiento en {mes} {corte} y este mes no: {valor} que no volvieron.",
                grupo=cantidad_de(len(perdidos), dim), mes=_mes(cv["mes_anterior"].to_timestamp()),
                corte=como, valor=_fmt(perdidos.sum()),
            ))
    return {"dim": str(dim), "n": n, "top_n": k, "parte": parte_top, "puntos": puntos, "inactivos": inactivos,
            "lectura": lectura}


def _jugadas(dashboard: Optional[dict]) -> list[dict]:
    g = (dashboard or {}).get("gerencia") or {}
    salida = []
    for o in (g.get("oportunidades") or [])[:4]:
        quienes = [str(q.get("nombre")) for q in (o.get("quienes") or [])[:3]]
        salida.append({"titulo": str(o.get("titulo", "")), "monto": _fmt(o.get("monto")),
                       "accion": str(o.get("accion", "")), "quienes": quienes})
    return salida


def _alertas(dashboard: Optional[dict], parcial: bool) -> list[dict]:
    """Las alertas altas del panel. Con el mes a medias se omiten las que comparan
    ese mes incompleto contra uno completo («el total bajó 43 %»): este resumen ya
    compara al mismo día, y decir las dos cosas se contradice."""
    salida = []
    panel = dashboard or {}
    lectura = panel.get("alertas_lectura") or []
    for i, a in enumerate(panel.get("alerts") or []):
        marcas = lectura[i] if i < len(lectura) else a
        texto, titulo = str(a.get("text", "")), str(a.get("title", ""))
        if a.get("severity") != "Alta":
            continue
        if parcial and (marcas.get("periodo_incompleto") or marcas.get("codigo") == "evolucion_reciente"):
            continue
        if marcas.get("codigo") not in {
            "causa_gerencial",
            "exceso_en_metrica_negativa",
            "en_cero",
            "estados_problematicos",
        }:
            titulo = traducir(titulo)
        salida.append({"titulo": titulo, "texto": texto})
    return salida[:4]


def _acciones_avance(cv: dict, n: int = 5) -> list[dict]:
    """Qué hacer con el avance: cuánto necesita por día cada atrasado (los que más falta
    les hace, primero) y a quién mirar para copiarle (el que va más adelante)."""
    pdim, c = cv.get("por_dim"), cv["corte"]
    if pdim is None or pdim.empty or not cv.get("meta_por_dim"):
        return []
    con_meta = pdim[pdim["meta"].notna() & (pdim["meta"] > 0)]
    salida = []
    atrasados = con_meta[con_meta["estado"].isin([CV.ATRASADO, CV.CERCA])].sort_values("falta", ascending=False)
    for _, x in atrasados.head(n - 1).iterrows():
        tono = "mal" if x["estado"] == CV.ATRASADO else "alerta"
        if c["parcial"] and _ok(x["por_dia"]) and x["por_dia"] > 0:
            texto = traducir(
                "Necesita **{diario} por día** hasta fin de mes (le faltan {falta}; va en {cumplimiento}).",
                diario=_fmt(x["por_dia"]), falta=_fmt(x["falta"]), cumplimiento=_pct(x["cumplimiento"]),
            )
        else:
            texto = traducir("Va en {cumplimiento}; le faltan {falta}.",
                        cumplimiento=_pct(x['cumplimiento']),
                        falta=_fmt(x['falta']))
        salida.append({"titulo": _txt(x["nombre"]), "texto": texto, "tono": tono,
                       "monto": _fmt(x["falta"]) if _ok(x["falta"]) else ""})
    if len(con_meta) >= 3:
        mejor = con_meta.sort_values("cumplimiento", ascending=False).iloc[0]
        salida.append({"titulo": traducir("Mirar qué hace distinto {nombre}", nombre=_txt(mejor['nombre'])),
                       "texto": traducir("Va en **{cumplimiento}**, el más adelantado de los {total}: llevar su "
                            "práctica a los atrasados.",
                            cumplimiento=_pct(mejor['cumplimiento']),
                            total=len(con_meta)), "tono": "bien", "monto": ""})
    return salida[:n]


def lectura_del_avance(cv: dict, etiqueta: str, limite: int = 40) -> dict:
    """Lo que «📆 Avance del mes» cuenta arriba, a partir de un `como_vamos` ya calculado
    (con su cifra, su desglose y su ritmo elegidos): estado, titular, cifras, curva del
    mes, desglose (todo el grupo, hasta `limite` barras), quién empuja y frena, y qué hacer."""
    c, r, t = cv["corte"], cv["ritmo"], cv["total"]
    s = cv.get("serie_diaria")
    cv["_actual"] = ([] if s is None or s.empty else
                     [{"dia": int(d), "acumulado": float(a)} for d, a in zip(s[s["serie"] == "actual"]["dia"],
                                                                             s[s["serie"] == "actual"]["acumulado"])])
    estado, dif = _estado(t, r, c)
    anillo = None
    if t["meta"]:
        anillo = {"valor": float(t["cumplimiento"] or 0.0), "esperado": float(r["parte"]) if c["parcial"] else None,
                  "texto": _pct(t["cumplimiento"]), "sub": traducir("de {meta}", meta=_fmt(t['meta']))}
    return {"estado": estado, "titular": _titular(cv, etiqueta, dif), "anillo": anillo,
            "kpis": _kpis(cv, [], None), "curva": _curva(cv), "por_dim": _por_dim(cv, limite),
            "movimientos": _movimientos(cv), "acciones": _acciones_avance(cv),
            "corte": {"texto": c["texto"], "parcial": c["parcial"], "restantes": (c["dias_mes"] - c["dia"]) if c["parcial"] else 0,
                      "mes": _mes(c["mes"].to_timestamp())}}


def _con_medidores(bloque: Optional[dict], df: pd.DataFrame, schema: dict, fecha: str, metrica, metas,
                   dim) -> Optional[dict]:
    """Si el desglose principal no cabe en una fila de medidores (más de 6, p. ej. asesores), busca otro
    nivel con 2 a 6 elementos con meta (región, canal) y le pone sus medidores: cada uno contra SU meta.
    Las barras siguen comparando a todos; los medidores dicen el estado de cada grupo."""
    if not bloque or bloque.get("medidores") or not bloque.get("con_meta"):
        return bloque
    fechas = set(schema.get("dates", []))
    candidatas = [c for c in df.columns if c != dim and c not in fechas
                  and c in set(schema.get("categorical", [])) | set(schema.get("ids", []))
                  and 2 <= df[c].nunique(dropna=True) <= 6]
    if metas is not None and len(metas):
        candidatas.sort(key=lambda c: (c not in metas.columns, df[c].nunique(dropna=True)))
    for c in candidatas[:4]:
        try:
            cv2 = CV.como_vamos(df, fecha, metrica, metas, c)
            otro = _por_dim(cv2) if cv2 else None
        except Exception:  # un nivel raro no debe tumbar el tablero
            otro = None
        if otro and otro.get("medidores"):
            bloque = dict(bloque)
            bloque["medidores"], bloque["medidores_dim"] = otro["medidores"], otro["dim"]
            return bloque
    return bloque


# ── Todo junto ────────────────────────────────────────────────────────────
def resumen_del_dia(df: pd.DataFrame, schema: dict, dashboard: Optional[dict] = None,
                    metas: Optional[pd.DataFrame] = None, metrica=None, dim=None, _cv=None) -> Optional[dict]:
    """La lectura completa del día, en bloques de datos planos para dibujar."""
    if df is None or df.empty:
        return None
    from .sin_cruce import sin_actor, nota as nota_sin_cruce
    crudo, df = df, sin_actor(df)
    fecha = columna_fecha(df, schema)
    if not fecha:
        return None
    metrica = metrica or metrica_principal(df, schema, dashboard)
    dim = dim if dim in df.columns else CV.dimension_sugerida(df, schema, metas)
    cv = _cv if _cv is not None else CV.como_vamos(df, fecha, metrica, metas, dim)
    if cv is None:
        return None
    c, r, t = cv["corte"], cv["ritmo"], cv["total"]
    f = pd.to_datetime(df[fecha], errors="coerce")
    # Float64 «nullable» rompe algunos reindex de pandas: aquí siempre float común (sin vacíos, ya en 0).
    v = CV._real(df, metrica).astype("float64")
    etiqueta =traducir("registros") if metrica == CV.CONTEO else str(metrica)
    s = cv.get("serie_diaria")
    cv["_actual"] = ([] if s is None else
                     [{"dia": int(d), "acumulado": float(a)} for d, a in zip(s[s["serie"] == "actual"]["dia"],
                                                                             s[s["serie"] == "actual"]["acumulado"])])

    estado, dif = _estado(t, r, c)
    diaria = _diaria(f, v, c)
    metas_mes = metas if metas is not None and len(metas) else None
    anio = _anio_corrido(f, v, c, metas_mes)
    # Este año contra el anterior (ejecución y cumplimiento, mes a mes y acumulado de meses completos).
    from .anio_vs_anio import comparar_anios
    try:
        from .mes_sin_cerrar import con_meta_del_mes
        anio_vs = comparar_anios(f, v, c["mes"], c["parcial"], con_meta_del_mes(metas_mes, schema, metrica), df, dim)
    except Exception:
        anio_vs = None
    acum_aa = (anio_vs or {}).get("acumulado") or {}
    if anio is not None and acum_aa.get("cumpl") is not None and acum_aa.get("cumpl_ant") is not None:
        # Los dos años sobre los MISMOS meses completos (el mes a medias no se juzga ni se compara).
        anio.update(cumplimiento=acum_aa["cumpl"], cumpl_ant=acum_aa["cumpl_ant"], anio_ant=anio_vs["anio_ant"],
                    rango=acum_aa["rango"])
    mezcla_dim = dimension_mezcla(df, schema, dim)
    entidad = dimension_entidad(df, schema, excluir=(dim, mezcla_dim))

    chips = []
    if t["var_anterior"] is not None:
        chips.append(
            {
                "t": (
                    traducir("vs {mes} al mismo día", mes=_mes_corto(cv["mes_anterior"]))
                    if c["parcial"]
                    else traducir("vs {mes}", mes=_mes_corto(cv["mes_anterior"]))
                ),
                "v": _pct(t["var_anterior"], True),
                "tono": _tono(t["var_anterior"]),
            }
        )
    if t["var_aa"] is not None:
        chips.append(
            {
                "t": traducir("vs {mes}", mes=_mes_corto(cv["anio_pasado"])),
                "v": _pct(t["var_aa"], True),
                "tono": _tono(t["var_aa"]),
            }
        )
    if anio and anio.get("cumplimiento") is not None:
        chips.append({"t": traducir("Año {anio} vs meta", anio=c["mes"].year), "v": _pct(anio["cumplimiento"]),
                      "tono": _tono_meta(anio["cumplimiento"])})
        if anio.get("cumpl_ant") is not None:
            chips.append(
                {
                    "t": traducir("{anio} en {rango}", anio=anio["anio_ant"], rango=anio["rango"]),
                    "v": _pct(anio["cumpl_ant"]),
                    "tono": _tono_meta(anio["cumpl_ant"]),
                }
            )
    elif anio and anio.get("var_aa") is not None:
        chips.append(
            {
                "t": traducir("Año {anio}", anio=c["mes"].year),
                "v": _pct(anio["var_aa"], True),
                "tono": _tono(anio["var_aa"]),
            }
        )

    if t["meta"]:
        anillo = {"valor": float(t["cumplimiento"] or 0.0), "esperado": float(r["parte"]) if c["parcial"] else None,
                  "texto": _pct(t["cumplimiento"]), "sub": traducir("de {meta}", meta=_fmt(t["meta"]))}
    elif t.get("anterior"):
        anillo = None
        ant_total = float(v[f.dt.to_period("M") == cv["mes_anterior"]].sum())
        if ant_total > 0:
            anillo = {"valor": t["real"] / ant_total, "esperado": float(r["parte"]) if c["parcial"] else None,
                      "texto": _pct(t["real"] / ant_total), "sub": traducir("de {mes} completo",
                            mes=_mes_corto(cv['mes_anterior']))}
    else:
        anillo = None

    bloques = {
        "curva": _curva(cv),
        "diaria": {"dias": diaria, "lectura": _lectura_diaria(diaria)} if diaria else None,
        "por_dim": _con_medidores(_por_dim(cv), df, schema, fecha, metrica, metas, dim),
        "movimientos": _movimientos(cv),
        "mezcla": _mezcla(df, f, v, c, mezcla_dim, cv),
        "tendencia": _tendencia(f, v, c, metas_mes),
        "semana": _semana(f, v, c),
        "concentracion": _concentracion(df, f, v, c, entidad, cv),
        "anio": anio_vs,
    }
    nota_cruce = nota_sin_cruce(crudo, metrica, desde=c["mes"].start_time, hasta=c["fecha"], fecha=fecha)
    if nota_cruce and bloques.get("por_dim"):
        bloques["por_dim"].setdefault("lectura", []).append(nota_cruce)
    return {
        "metrica": metrica, "etiqueta": etiqueta, "dim": dim, "fecha": fecha,
        "corte": {"texto": c["texto"], "dia": c["dia"], "dias_mes": c["dias_mes"], "parcial": c["parcial"],
                  "mes": _mes(c["mes"].to_timestamp()), "restantes": (c["dias_mes"] - c["dia"]) if c["parcial"] else 0},
        "estado": estado, "titular": _titular(cv, etiqueta, dif), "frases": list(cv.get("frases") or [])[:4],
        "como_ritmo": r.get("como", ""), "hay_meta": bool(t["meta"]), "chips": chips, "anillo": anillo,
        "kpis": _kpis(cv, diaria, anio), "jugadas": _jugadas(dashboard), "alertas": _alertas(dashboard, c["parcial"]),
        "bloques": bloques,
        "total": {k: t.get(k) for k in ("real", "meta", "cumplimiento", "proyeccion",  # idioma: no
                                                         "cumplimiento_proyectado", "falta", "por_dia",
                                                         "var_anterior", "var_aa")},
    }
