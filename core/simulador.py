"""«🧪 Simulador»: ¿cómo cerraría el mes si…?

No es una bola de cristal: parte de la MISMA proyección del panel (core/como_vamos: lo que lleva
cada uno ÷ lo normal a esta altura del mes) y solo mueve LO QUE FALTA del mes. Lo ya vendido
no cambia.

Palancas (todas sobre el resto del mes):

- **Ritmo de cada uno** (± %), o de todos a la vez.
- **Terminar como un mes anterior**: lo que esa persona vendió del día N+1 al cierre en ese mes,
  llevado a los días que quedan hoy.
- **Llevar a los rezagados al cumplimiento mediano del grupo**, contra SU meta (core/contexto:
  no se lleva a nadie a vender lo que vende el más grande).
- **Reactivar clientes** que compraban (al menos 2 de los últimos 3 meses) y este mes no: un
  porcentaje de ellos vuelve con su compra promedio, en la parte del mes que queda.
- **Más operaciones o mayor ticket**: el resto del mes × (1 + operaciones) × (1 + ticket).

Y dos preguntas que una simulación seria tiene que contestar:

- **¿Es realista?** El ritmo diario que el escenario le exige a cada uno se compara con su MEJOR
  cierre de mes real (lo que vendió del día N+1 al fin de mes en los últimos meses). Por encima
  de su mejor mes: exigente; un 25 % por encima: improbable.
- **¿Qué tan confiable es la base?** Se repite la misma proyección al mismo día en los meses
  anteriores (dejando ese mes fuera) y se mide cuánto se equivocó: ese error es la banda.

Sin Streamlit; textos planos con `**negrita**`.
"""
from __future__ import annotations


from typing import Optional

import numpy as np
import pandas as pd

from . import como_vamos as CV
from .contexto import tono
from .diagnostics import _fmt
from .idioma import mes_y_anio, t
from .sin_cruce import _mascara

MESES_HISTORIA = 6          # meses completos para «terminar como» y el mejor cierre
EXIGENTE, IMPROBABLE = 1.0, 1.25


def _mes(p) -> str:
    p = pd.Period(p, "M")
    return mes_y_anio(p, largo=True)


def _pct(v, signo=False) -> str:
    if v is None or not np.isfinite(v):
        return "—"
    return f"{'+' if signo and v >= 0 else '−' if signo else ''}{abs(v) * 100 if signo else v * 100:.0f} %"


def _claves(serie: pd.Series) -> pd.Series:
    s = serie.astype(object).where(serie.notna(), "(vacío)").astype(str).str.strip()
    return s.where(s != "", "(vacío)")


def _ventana(f: pd.Series, mes: pd.Period, c: dict) -> tuple[pd.Series, pd.Series, int]:
    """(hasta el día equivalente, del día siguiente al cierre, días de la ventana final) de un mes."""
    dias_mes = mes.days_in_month
    equivalente = max(1, round(c["dia"] / c["dias_mes"] * dias_mes))
    del_mes = f.dt.to_period("M") == mes
    return del_mes & (f.dt.day <= equivalente), del_mes & (f.dt.day > equivalente), max(dias_mes - equivalente, 1)


def _meses_diarios(f: pd.Series, c: dict) -> list:
    dias = CV._dias_por_mes(f)
    return [m for m in sorted(dias.index, reverse=True) if m < c["mes"] and dias.get(m, 0) >= 10][:MESES_HISTORIA]


def _backtest(f: pd.Series, valores: pd.Series, c: dict, meses: list) -> Optional[dict]:
    """Cuánto se equivocó la proyección al mismo día en los meses anteriores (dejando cada mes fuera)."""
    datos = []
    for m in meses:
        hasta, _resto, _n = _ventana(f, m, c)
        total = float(valores[f.dt.to_period("M") == m].sum())
        if total > 0:
            datos.append((m, float(valores[hasta].sum()), total))
    if len(datos) < 3:
        return None
    errores = []
    for i, (m, hasta, total) in enumerate(datos):
        otras = [h / t for j, (_m, h, t) in enumerate(datos) if j != i and t > 0]
        parte = float(np.median(otras)) if otras else None
        if parte and parte > 0.03:
            errores.append({"mes": m, "error": hasta / parte / total - 1})
    if len(errores) < 3:
        return None
    e = np.array([x["error"] for x in errores])
    return {"meses": len(errores), "tipico": float(np.median(np.abs(e))), "peor": float(np.max(np.abs(e))),
            "sesgo": float(np.median(e)), "detalle": errores}


def base_simulacion(df: pd.DataFrame, fecha: str, metrica: str, metas: Optional[pd.DataFrame] = None,
                    dim: Optional[str] = None, cuenta: Optional[str] = None) -> Optional[dict]:
    """Todo lo que el simulador necesita del mes en curso. None si no hay un mes a medias que simular
    (sin fecha, o con el último mes ya cerrado)."""
    cv = CV.como_vamos(df, fecha, metrica, metas, dim)
    if cv is None:
        return None
    c, r = cv["corte"], cv["ritmo"]
    if not c["parcial"] or r["parte"] <= 0.03:
        return {"cerrado": True, "corte": c}
    f = pd.to_datetime(df[fecha], errors="coerce")
    valores = pd.to_numeric(CV._real(df, metrica), errors="coerce").astype("float64")
    en_mes = f.dt.to_period("M") == c["mes"]
    restantes = int(r.get("dias_restantes", c["dias_mes"] - c["dia"]))
    meses = _meses_diarios(f, c)

    claves = _claves(df[dim]) if dim and dim in df.columns else pd.Series("Total", index=df.index)
    # Lo que no cruzó con el maestro cuadra el total, pero no es una persona: «Sin asignar», como en «Por grupos».
    claves = claves.mask(_mascara(claves), t("Sin asignar"))
    real = valores[en_mes].groupby(claves[en_mes]).sum()
    metas_d = {}
    pdim = cv.get("por_dim")
    if pdim is not None and len(pdim) and "meta" in pdim.columns:
        metas_d = {str(n).strip(): float(m) for n, m in zip(pdim["nombre"], pdim["meta"]) if pd.notna(m) and m > 0}
    nombres = list(dict.fromkeys([str(n) for n in real.index] + list(metas_d)))
    filas = pd.DataFrame({"nombre": nombres})
    filas["real"] = [float(real.get(n, 0.0)) for n in nombres]
    filas["meta"] = [metas_d.get(n, np.nan) for n in nombres]
    if dim is None and cv["total"].get("meta"):
        filas["meta"] = float(cv["total"]["meta"])
    filas["proyeccion"] = filas["real"] / r["parte"]
    filas["resto"] = filas["proyeccion"] - filas["real"]

    # Cómo cerró cada uno los meses anteriores: lo del día N+1 al fin, por día que quedaba.
    cierres = {}
    for m in meses:
        _hasta, resto_m, n_dias = _ventana(f, m, c)
        por = valores[resto_m].groupby(claves[resto_m]).sum() / n_dias * restantes
        cierres[str(m)] = {str(k): float(v) for k, v in por.items()}
    filas["mejor_resto"] = [max([cierres[m].get(n, 0.0) for m in cierres] or [np.nan]) for n in nombres]

    # Clientes que compraban y este mes no (para «reactivar»).
    inactivos = None
    if cuenta and cuenta in df.columns:
        ctas = _claves(df[cuenta])
        completos = [m for m in sorted(f.dt.to_period("M").dropna().unique()) if m < c["mes"]][-3:]
        if len(completos) >= 2:
            ult = f.dt.to_period("M").isin(completos)
            por_mes = valores[ult].groupby([ctas[ult], f.dt.to_period("M")[ult]]).sum().unstack(fill_value=0.0)
            por_mes = por_mes.astype("float64")
            activos_meses = (por_mes > 0).sum(axis=1)
            compran_ahora = set(ctas[en_mes & (valores > 0)])
            candidatos = por_mes[(activos_meses >= 2) & ~por_mes.index.isin(compran_ahora)]
            if len(candidatos):
                promedio = candidatos.reindex(columns=completos, fill_value=0.0).mean(axis=1)
                dueno = claves[ctas.isin(candidatos.index)].groupby(ctas[ctas.isin(candidatos.index)]).last()
                inactivos = pd.DataFrame({"cliente": promedio.index, "promedio": promedio.to_numpy(),
                                          "de": dueno.reindex(promedio.index).to_numpy()})
                inactivos = inactivos.sort_values("promedio", ascending=False).reset_index(drop=True)

    # El año: lo real de los meses completos de este año y sus metas.
    anio = None
    if metas is not None and len(metas) and "_mes" in metas.columns:
        meses_meta = pd.PeriodIndex(metas["_mes"], freq="M")
        del_anio = metas[(meses_meta.year == c["mes"].year) & (metas["_mes"] <= c["mes"])]
        if len(del_anio):
            antes = f.dt.to_period("M")
            previos = (antes < c["mes"]) & (antes.dt.year == c["mes"].year)
            anio = {"meta": float(pd.to_numeric(del_anio["Meta"], errors="coerce").sum()),
                    "real_previo": float(valores[previos].sum())}

    con_meta = filas["meta"].notna() & (filas["meta"] > 0)
    filas["cumpl_proy"] = np.where(con_meta, filas["proyeccion"] / filas["meta"], np.nan)
    mediana = float(np.nanmedian(filas.loc[con_meta, "cumpl_proy"])) if con_meta.sum() >= 3 else None
    return {"cerrado": False, "corte": c, "ritmo": r, "metrica": metrica, "dim": dim, "cuenta": cuenta,
            "restantes": restantes, "filas": filas, "cierres": cierres, "meses": [str(m) for m in meses],
            "mediana_cumpl": mediana, "meta_total": float(cv["total"]["meta"]) if cv["total"].get("meta") else None,
            "inactivos": inactivos, "anio": anio, "backtest": _backtest(f, valores, c, meses), "cv": cv}


def escenario_vacio() -> dict:
    return {"global": 0.0, "por_elemento": {}, "como_mes": {}, "como_mes_todos": None, "a_la_mediana": False,
            "reactivar": 0.0, "operaciones": 0.0, "ticket": 0.0}


def simular(base: dict, esc: Optional[dict] = None) -> Optional[dict]:
    """El cierre del mes con el escenario `esc` (ver `escenario_vacio`), paso a paso por palanca."""
    if not base or base.get("cerrado"):
        return None
    esc = {**escenario_vacio(), **(esc or {})}
    tabla = base["filas"].copy()
    resto = tabla["resto"].astype(float).copy()
    pasos = []

    def paso(nombre, nuevo):
        nonlocal resto
        delta = float(nuevo.sum() - resto.sum())
        if abs(delta) > 1e-9:
            pasos.append({"palanca": nombre, "delta": delta})
        resto = nuevo

    # 1. Terminar como un mes anterior (de todos o de cada uno).
    nuevo = resto.copy()
    for i, n in enumerate(tabla["nombre"]):
        mes = esc["como_mes"].get(n) or esc["como_mes_todos"]
        if mes and mes in base["cierres"]:
            nuevo.iloc[i] = base["cierres"][mes].get(n, 0.0)
    paso(t("Como otro mes"), nuevo)
    # 2. Llevar a los rezagados al cumplimiento mediano del grupo (contra SU meta).
    if esc["a_la_mediana"] and base.get("mediana_cumpl"):
        objetivo = base["mediana_cumpl"] * tabla["meta"] - tabla["real"]
        nuevo = np.where(tabla["meta"].notna() & ((tabla["real"] + resto) / tabla["meta"] < base["mediana_cumpl"]),
                         np.maximum(resto, objetivo), resto)
        paso(t("Rezagados a la mediana"), pd.Series(nuevo, index=tabla.index))
    # 3. Ajuste de cada uno y de todos.
    factor = tabla["nombre"].map(lambda n: 1 + float(esc["por_elemento"].get(n, 0.0) or 0.0))
    paso(t("Por persona"), resto * factor)
    paso(t("Todo el equipo"), resto * (1 + float(esc["global"] or 0.0)))
    # 4. Operaciones y ticket.
    paso(t("Operaciones"), resto * (1 + float(esc["operaciones"] or 0)))
    paso(t("Ticket"), resto * (1 + float(esc["ticket"] or 0)))
    tabla["resto_sim"] = resto
    # 5. Reactivar clientes: su compra promedio, en la parte del mes que queda.
    tabla["reactivados"] = 0.0
    react = 0.0
    if esc["reactivar"] and base.get("inactivos") is not None:
        inac = base["inactivos"]
        fraccion = 1 - base["ritmo"]["parte"]
        por = (inac.groupby("de")["promedio"].sum() * float(esc["reactivar"]) * fraccion)
        tabla["reactivados"] = tabla["nombre"].map(lambda n: float(por.get(n, 0.0)))
        react = float(inac["promedio"].sum() * float(esc["reactivar"]) * fraccion)
        if react:
            pasos.append({"palanca": t("Reactivar clientes"),
                          "delta": react})
    tabla["cierre_base"] = tabla["proyeccion"]
    tabla["cierre"] = tabla["real"] + tabla["resto_sim"] + tabla["reactivados"]
    tabla["delta"] = tabla["cierre"] - tabla["cierre_base"]
    con_meta = tabla["meta"].notna() & (tabla["meta"] > 0)
    tabla["cumpl_base"] = np.where(con_meta, tabla["cierre_base"] / tabla["meta"], np.nan)
    tabla["cumpl"] = np.where(con_meta, tabla["cierre"] / tabla["meta"], np.nan)
    # ¿Es realista? Lo que le pide el escenario frente a lo mejor que se le conoce: su mejor cierre
    # de mes real o el ritmo que ya lleva este mes (si va en un mes récord, su base ya lo supera).
    exige = tabla["resto_sim"] + tabla["reactivados"]
    tabla["vara"] = np.fmax(tabla["mejor_resto"].fillna(0.0), tabla["resto"].clip(lower=0))
    tabla["exigencia"] = np.where(tabla["vara"] > 0, exige / tabla["vara"], np.nan)
    tabla["realismo"] = np.select([tabla["exigencia"] > IMPROBABLE, tabla["exigencia"] > EXIGENTE], ["improbable", "exigente"],
                              "alcanzable")
    # Sin ventas en el mes ni en los anteriores, cualquier cifra pedida es una apuesta.
    tabla.loc[(tabla["vara"] <= 0) & (exige > 0), "realismo"] = "sin_historia"
    tabla.loc[tabla["delta"] <= 0, "realismo"] = "alcanzable"

    total_base, total = float(tabla["cierre_base"].sum()), float(tabla["cierre"].sum())
    meta = base.get("meta_total")
    salida = {"tabla": tabla, "pasos": pasos, "cierre_base": total_base, "cierre": total, "delta": total - total_base,
              "meta": meta, "cumpl_base": total_base / meta if meta else None, "cumpl": total / meta if meta else None,
              "reactivados": react}
    bt = base.get("backtest")
    if bt:
        salida["banda"] = (total * (1 - bt["tipico"]), total * (1 + bt["tipico"]))
    anio = base.get("anio")
    if anio and anio["meta"]:
        salida["anio"] = {"base": (anio["real_previo"] + total_base) / anio["meta"],
                          "escenario": (anio["real_previo"] + total) / anio["meta"], "meta": anio["meta"]}
    resto_base = float(tabla["resto"].sum())
    if meta and resto_base > 0 and total_base < meta:
        salida["necesario"] = (meta - total_base) / resto_base       # % más sobre el resto del mes, parejo
    return salida


def lectura(base: dict, sim: dict, etiqueta: str = "") -> dict:
    """{"estado", "titular", "texto", "cifras", "items_realismo", "por_palanca", "por_persona", "confianza"}."""
    c = base["corte"]
    mes = _mes(c["mes"])
    hay_cambio = abs(sim["delta"]) > 1e-6
    meta, cumpl = sim.get("meta"), sim.get("cumpl")
    if hay_cambio:
        titular = (t("Con este escenario, {mes} cierra en **{cierre}**", mes=mes, cierre=_fmt(sim['cierre']))
                   + (t(": {parte} de la meta", parte=_pct(cumpl)) if cumpl is not None else "")
                   + t(
                       " ({signo}{diferencia} frente a si todo sigue igual).",
                       signo='+' if sim['delta'] >= 0 else '−',
                       diferencia=_fmt(abs(sim['delta'])),
                   ))
    else:
        titular = (t(
            "Si todo sigue igual, {mes} cierra en **{cierre}**",
            mes=mes,
            cierre=_fmt(sim['cierre_base']),
        )
                   + (t(
                       ": {parte} de la meta.",
                       parte=_pct(sim['cumpl_base']),
                   ) if sim.get("cumpl_base") is not None else "."))
    partes = [t(
        "Llevamos {actual} al {corte}; quedan {dias} días. La base es la misma proyección del tablero "
        "({ritmo}).",
        actual=_fmt(float(base['filas']['real'].sum())),
        corte=c['texto'],
        dias=base['restantes'],
        ritmo=base['ritmo']['como'],
    )]
    if sim.get("necesario") is not None:
        partes.append(t("Para llegar a la meta, el resto del mes hay que vender **{parte} más** de lo normal, parejo entre todos.", parte=_pct(sim['necesario'])))
    malos = sim["tabla"][sim["tabla"]["realismo"].isin(["improbable", "sin_historia"])]
    if hay_cambio and len(malos):
        partes.append(t(
            "Ojo: a {nombres} el escenario le pide bastante más que lo mejor que se le conoce (su mejor "
            "cierre de mes o su ritmo de este mes).",
            nombres=', '.join('**' + str(n) + '**' for n in malos['nombre'].head(3)),
        ))
    estado = tono(cumpl) if cumpl is not None else ("bien" if sim["delta"] > 0 else "neutro")

    cifras = [{"etiqueta": t("Si todo sigue igual"), "valor": _fmt(sim["cierre_base"]),
               "nota": t(
                   "{parte} de la meta",
                   parte=_pct(sim['cumpl_base']),
               ) if sim.get("cumpl_base") is not None else t(
                   "proyección del tablero",
               ),
               "tono": tono(sim.get("cumpl_base")) if sim.get("cumpl_base") is not None else ""},
              {"etiqueta": t("Con el escenario"), "valor": _fmt(sim["cierre"]),
               "nota": t(
                   "{parte} de la meta",
                   parte=_pct(cumpl),
               ) if cumpl is not None else t("cierre simulado"),
               "tono": tono(cumpl) if cumpl is not None else ""},
              {"etiqueta": t(
                  "Diferencia",
              ), "valor": ("+" if sim["delta"] >= 0 else "−") + _fmt(abs(sim["delta"])),
               "nota": t(
                   "frente a si todo sigue igual",
               ), "tono": "bien" if sim["delta"] > 0 else "mal" if sim["delta"] < 0 else ""}]
    if meta:
        falta = max(meta - sim["cierre"], 0.0)
        cifras.append({"etiqueta": t("Faltaría para la meta") if falta else t("Sobre la meta"),
                       "valor": _fmt(falta if falta else sim["cierre"] - meta), "nota": t(
                           "meta {meta}",
                           meta=_fmt(meta),
                       ),
                       "tono": "mal" if falta else "bien"})
    if sim.get("anio"):
        a = sim["anio"]
        cifras.append({"etiqueta": t(
            "Año {anio} vs meta",
            anio=c['mes'].year,
        ), "valor": _pct(a["escenario"]),
                       "nota": t(
                           "si todo sigue igual: {parte}",
                           parte=_pct(a['base']),
                       ), "tono": tono(a["escenario"])})
    bt = base.get("backtest")
    confianza = None
    if bt:
        confianza = (t(
            "En los últimos {meses} meses, esta misma proyección al día {dia} se equivocó típicamente un "
            "**{tipico}** (el peor mes, {peor}). Por eso el cierre del escenario se lee como **{minimo} a "
            "{maximo}**.",
            meses=bt['meses'],
            dia=c['dia'],
            tipico=_pct(bt['tipico']),
            peor=_pct(bt['peor']),
            minimo=_fmt(sim['banda'][0]),
            maximo=_fmt(sim['banda'][1]),
        ))
        if abs(bt["sesgo"]) >= 0.03:
            confianza += t(
                " Además suele quedarse corta ({sesgo} en la mediana)." if bt["sesgo"] < 0
                else " Además suele pasarse ({sesgo} en la mediana).",
                sesgo=_pct(bt["sesgo"], True),
            )
        cifras.append({"etiqueta": t("Margen de error"), "valor": f"± {_pct(bt['tipico'])}",
                       "nota": t("medido en {meses} meses", meses=bt['meses']), "tono": ""})

    tabla = sim["tabla"]
    por_persona = []
    mov = tabla[tabla["delta"].abs() > 1e-6].sort_values("delta", ascending=False) if hay_cambio else tabla.iloc[0:0]
    for _, x in mov.head(12).iterrows():
        nota = f"{_fmt(x['cierre_base'])} → {_fmt(x['cierre'])}"
        if pd.notna(x["cumpl"]):
            nota += t(
                " · {base} → {escenario} de su meta",
                base=_pct(x['cumpl_base']),
                escenario=_pct(x['cumpl']),
            )
        por_persona.append({"nombre": str(x["nombre"]), "valor": ("+" if x["delta"] >= 0 else "−") + _fmt(abs(x["delta"])),
                            "w": 0.0, "nota": nota, "tono": {"improbable": "mal", "sin_historia": "mal", "exigente": "alerta"}.get(x["realismo"], "bien"),
                            "var": "", "var_tono": ""})
    tope = max([abs(float(x)) for x in mov["delta"].head(12)] or [1.0]) or 1.0
    for p, d in zip(por_persona, mov["delta"].head(12)):
        p["w"] = abs(float(d)) / tope * 100

    realismo = []
    orden = {"sin_historia": 0, "improbable": 1, "exigente": 2}
    pendientes = tabla[(tabla["realismo"] != "alcanzable") & (tabla["delta"] > 0)].copy()
    pendientes["_o"] = pendientes["realismo"].map(orden)
    for _, x in pendientes.sort_values(["_o", "exigencia"], ascending=[True, False]).head(6).iterrows():
        pide = _fmt(x["resto_sim"] + x["reactivados"])
        if x["realismo"] == "sin_historia":
            texto = (t(
                "Le pide {valor} en los {dias} días que quedan, pero no vendió nada este mes ni en los "
                "anteriores: no hay con qué medir si es posible.",
                valor=pide,
                dias=base['restantes'],
            ))
        else:
            de_donde = (t("su mejor cierre de mes real") if x["mejor_resto"] >= x["resto"]
                        else t("el ritmo que ya lleva este mes (mejor que sus cierres anteriores)"))
            texto = (t(
                "Le pide {valor} en los {dias} días que quedan; lo mejor que se le conoce es {referencia},"
                " {origen} ({parte}).",
                valor=pide,
                dias=base['restantes'],
                referencia=_fmt(x['vara']),
                origen=de_donde,
                parte=_pct(x['exigencia'] - 1, True),
            ))
        realismo.append({"chip": {"sin_historia": "Sin historia", "improbable": "Improbable"}.get(x["realismo"], "Exigente"),
                         "titulo": str(x["nombre"]), "texto": texto,
                         "tono": "alerta" if x["realismo"] == "exigente" else "mal"})
    return {"estado": estado, "titular": titular, "texto": " ".join(partes), "cifras": cifras,
            "por_palanca": [{"nombre": p["palanca"], "valor": ("+" if p["delta"] >= 0 else "−") + _fmt(abs(p["delta"])),
                             "delta": p["delta"]} for p in sim["pasos"]],
            "por_persona": por_persona, "realismo": realismo, "confianza": confianza}
