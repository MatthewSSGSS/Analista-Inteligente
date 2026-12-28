"""Contexto: a cada uno se le mide contra lo que le toca, no por su tamaño.

Vender 100 mil con una meta de 200 mil es ir PEOR que vender 15 mil con una
meta de 10 mil. El volumen dice cuánto pesa alguien; el desempeño se mide
contra su vara:

1. **Su meta o presupuesto**, si existe (del archivo de metas aparte o de una
   columna de meta de la misma tabla).
2. **Su propia historia**, si no hay meta: cuánto cambió frente a su propio
   periodo anterior.
3. **El volumen**, solo para decir cuánto pesa, nunca para decir quién va mejor.

De dónde sale la meta lo decide UN lugar, `metas_de`:

- Las metas de un archivo aparte (archivos unidos, core/consolidar) viajan en
  `schema["metas_externas"]` = {métrica: tabla}, ya recortadas por los filtros
  (app.py las pone ahí con `metas_externas`). Así todas las vistas, el panel y
  los informes las ven sin cambiar la firma de cada función.
- Una columna de meta se toma con `metas_columna`: una vez por su dueño y mes.
  Sumarla fila a fila multiplicaba la meta de quien tiene muchas filas (una
  meta de 10 mil repetida en 30 ventas daba 300 mil) y lo hundía en el ranking;
  tomarla por cliente la multiplicaba por sus clientes. Decide la escala.
- `meta_por_grupo` la lleva a otro agrupamiento (zona, agente): si el dueño de
  la meta trabaja en varias zonas, se reparte por lo que vendió en cada una.

Real y meta se comparan en los MISMOS meses (los que tienen meta): una meta de
2026 contra ventas de 2025-2026 inflaba el cumplimiento.

Sin Streamlit; textos planos con `**negrita**`.
"""
from __future__ import annotations

from typing import Optional

import numpy as np
import pandas as pd

from .diagnostics import _fmt
from .idioma import pct as porcentaje, t as traducir

UMBRAL_RIESGO = 0.9          # 90 % de lo que toca: amarillo (el «cerca» de core/como_vamos)


def metas_externas(workbook: Optional[dict], sheet: Optional[str], filtros: Optional[dict] = None) -> dict:
    """{métrica: tabla de metas} de un archivo de metas aparte, recortadas por los filtros.
    Vacío si la hoja no es la base unida o si un filtro no se puede aplicar a la meta."""
    from .como_vamos import recortar_metas
    from .consolidar import HOJA_BASE, metas_para
    res = (workbook or {}).get("consolidado")
    if not res or sheet != HOJA_BASE:
        return {}
    salida = {}
    for metrica in dict.fromkeys(s["metrica"] for s in res.get("metas") or []):
        metas, _serie = metas_para(res, metrica)
        if metas is None or metas.empty:
            continue
        recortadas, sin = recortar_metas(metas, filtros or {})
        if recortadas is not None and not sin and not recortadas.empty:
            salida[metrica] = recortadas
    return salida


def columna_fecha(df: pd.DataFrame, schema: dict) -> Optional[str]:
    return next((c for c in (schema or {}).get("dates", []) or [] if c in df.columns), None)


def metas_de(df: pd.DataFrame, schema: dict, metrica) -> tuple[Optional[pd.DataFrame], str]:
    """(tabla de metas —una fila por elemento y mes, con «_mes», «Meta» y sus atributos—, de dónde salió).
    (None, "") si no hay meta para esa cifra."""
    if df is None or df.empty or metrica is None:
        return None, ""
    ext = ((schema or {}).get("metas_externas") or {}).get(metrica)
    if ext is not None and len(ext):
        return ext, traducir("archivo de metas")
    from .performance import columna_meta
    if metrica not in df.columns:
        return None, ""
    col = columna_meta(df, schema, metrica)
    fecha = columna_fecha(df, schema)
    if col is None or not fecha:
        return None, ""
    dims = [c for c in df.columns if c in set(schema.get("categorical", [])) | set(schema.get("ids", []))
            | set(schema.get("geography", []))]
    return metas_columna(df, fecha, col, metrica, dims)


def metas_columna(df: pd.DataFrame, fecha: str, col: str, metrica, dims: list) -> tuple[Optional[pd.DataFrame], str]:
    """Las metas de una columna de la misma tabla, una fila por elemento y mes.

    Una meta del mes repetida en cada fila de su dueño se toma UNA vez por dueño y mes. ¿Quién es
    el dueño? Cualquier columna donde la meta sea constante dentro de cada mes: la del asesor, pero
    también la del cliente (cada cliente es de un solo asesor) o, por casualidad, la región si todos
    tienen la misma meta. Tomarla por cliente la multiplica; por región, la divide. Y si es una meta
    POR OPERACIÓN (110 mil en cada venta de 100 mil), va fila a fila. Decide la escala: entre todas
    las lecturas posibles, la que deja lo real más cerca de la meta (a igual total, la más detallada,
    que reparte mejor)."""
    if col not in df.columns or not fecha or fecha not in df.columns:
        return None, ""
    dims = [c for c in dict.fromkeys(dims) if c in df.columns and c not in (fecha, col, metrica)]
    x = df[dims + [fecha, col]].copy()
    x["_mes"] = pd.to_datetime(x[fecha], errors="coerce").dt.to_period("M")
    x["Meta"] = pd.to_numeric(x[col], errors="coerce")
    x["_real"] = pd.to_numeric(df[metrica], errors="coerce") if metrica in df.columns else np.nan
    x = x.dropna(subset=["_mes", "Meta"])
    if x.empty:
        return None, ""
    real = float(x["_real"].sum()) if x["_real"].notna().any() else None

    opciones = []          # (total de meta, nivel de detalle, tabla, cómo)
    fila_a_fila = x.groupby(dims + ["_mes"], observed=True, dropna=False)["Meta"].sum().reset_index()
    opciones.append((float(x["Meta"].sum()), len(x) + 1, fila_a_fila, traducir("«{columna}» se sumó fila a fila",
                            columna=col)))
    for d in dims:
        g = x.groupby([d, "_mes"], observed=True)["Meta"]
        if not len(g.size()) or (g.nunique() <= 1).mean() < 0.95 or (g.size() > 1).mean() < 0.3:
            continue
        metas = g.first().reset_index()
        for otro in dims:
            if otro != d:
                dep = x.groupby(d, observed=True)[otro].nunique()
                if (dep <= 1).mean() >= 0.95:
                    mapa = x.dropna(subset=[otro]).drop_duplicates(d).set_index(d)[otro]
                    metas[otro] = metas[d].map(mapa)
        opciones.append(
            (
                float(metas["Meta"].sum()),
                int(x[d].nunique()),
                metas,
                traducir(
                    "«{meta}» se repite en cada fila de cada «{grupo}»: se tomó una vez por «{clave}» y"
                    " mes (sumarla la habría multiplicado)",
                    meta=col,
                    grupo=d,
                    clave=d,
                ),
            )
        )

    def distancia(o):
        return abs(np.log(real / o[0])) if real and real > 0 and o[0] > 0 else np.inf

    if real and real > 0:
        mejor = min(distancia(o) for o in opciones)
        empatadas = [o for o in opciones if distancia(o) <= mejor + 1e-9]
        elegida = max(empatadas, key=lambda o: o[1])
    else:
        # Sin cifra real para medir la escala: una vez por el dueño más detallado (lo de siempre).
        unas = [o for o in opciones[1:]]
        elegida = max(unas, key=lambda o: o[1]) if unas else opciones[0]
    return elegida[2], elegida[3]


def meta_por_grupo(df: pd.DataFrame, fecha: str, col: str, metrica, grupo: str, dims: list,
                   meses=None) -> Optional[pd.Series]:
    """La meta de cada valor de `grupo` (una zona, un agente) a partir de una columna de meta.

    Se toma una vez por elemento y mes (`metas_columna`). Si el elemento de la meta (el asesor)
    trabaja en varios valores del grupo (varias zonas), su meta se reparte según lo que vendió en
    cada una: sumarla completa en cada zona la duplicaría. `meses`: Periodos a considerar."""
    if grupo not in df.columns or metrica not in df.columns:
        return None
    metas, como = metas_columna(df, fecha, col, metrica, list(dict.fromkeys([grupo] + list(dims))))
    if metas is None or metas.empty:
        return None
    if meses is not None:
        metas = metas[metas["_mes"].isin(set(meses))]
        if metas.empty:
            return None
    valor = pd.to_numeric(metas["Meta"], errors="coerce").astype(float)
    if grupo in metas.columns:
        s = valor.groupby(_clave(metas[grupo])).sum()
        return s[s > 0] if (s > 0).any() else None
    llave = metas.columns[0]           # el elemento al que se fijó la meta (metas_de_tabla lo pone primero)
    if llave in ("_mes", "Meta") or llave not in df.columns:
        return None
    periodos = pd.to_datetime(df[fecha], errors="coerce").dt.to_period("M")
    x = pd.DataFrame({"k": _clave(df[llave]), "g": _clave(df[grupo]), "m": periodos,
                      "v": pd.to_numeric(df[metrica], errors="coerce").fillna(0.0)})
    x = x[x["m"].isin(set(metas["_mes"]))]
    if x.empty:
        return None
    parte = x.groupby(["k", "m", "g"])["v"].sum()
    parte = parte / parte.groupby(level=[0, 1]).transform("sum").replace(0, np.nan)
    m = pd.Series(valor.to_numpy(), index=pd.MultiIndex.from_arrays([_clave(metas[llave]), metas["_mes"]],
                                                                    names=["k", "m"])).groupby(level=[0, 1]).sum()
    reparto = parte.mul(m.reindex(parte.index.droplevel("g")).to_numpy()).groupby(level="g").sum()
    return reparto[reparto > 0] if (reparto > 0).any() else None


def _clave(serie: pd.Series) -> pd.Series:
    return serie.astype(str).str.strip()


def real_y_meta(df: pd.DataFrame, schema: dict, metrica, dim, meses=None,
                limpiar=None) -> Optional[dict]:
    """Lo real y la meta de cada elemento de `dim` en los mismos meses (los que tienen meta).

    `meses`: limitar a esos periodos (p. ej. el último mes completo). `limpiar`: la función
    con que la vista normaliza los nombres del grupo (para que las llaves coincidan).
    → {"real", "meta", "cumpl" (Series por elemento), "meses", "origen", "meta_externa"} o None si hay menos
    de dos con meta."""
    metas, origen = metas_de(df, schema, metrica)
    fecha = columna_fecha(df, schema)
    if metas is None or not fecha or dim not in df.columns or dim not in metas.columns or metrica not in df.columns:
        return None
    periodos = pd.to_datetime(df[fecha], errors="coerce").dt.to_period("M")
    con_meta = set(metas["_mes"].dropna()) & set(periodos.dropna().unique())
    if meses is not None:
        con_meta &= set(meses)
    if not con_meta:
        return None
    m = metas[metas["_mes"].isin(con_meta)]
    norm = limpiar or _clave
    meta = pd.to_numeric(m["Meta"], errors="coerce").astype(float).groupby(norm(m[dim])).sum()
    meta = meta[meta > 0]
    filas = periodos.isin(con_meta)
    real = pd.to_numeric(df.loc[filas, metrica], errors="coerce").groupby(norm(df.loc[filas, dim])).sum()
    real = real.reindex(meta.index).fillna(0.0)
    if len(meta) < 2:
        return None
    meta_externa = metas is ((schema or {}).get("metas_externas") or {}).get(metrica)
    return {"real": real, "meta": meta, "cumpl": real / meta, "meses": sorted(con_meta),
            "origen": origen, "meta_externa": meta_externa}


def meses_completos(df: pd.DataFrame, schema: dict) -> Optional[list]:
    """Los meses del archivo sin el último si va a medias (`diagnostics._periodo_parcial`); None sin fecha."""
    from .diagnostics import _periodo_parcial
    fecha = columna_fecha(df, schema)
    if not fecha or fecha not in df.columns:
        return None
    periodos = pd.to_datetime(df[fecha], errors="coerce").dt.to_period("M").dropna()
    if periodos.empty:
        return None
    completos = sorted(periodos.unique())
    return completos[:-1] if _periodo_parcial(df, fecha) else completos


def real_y_meta_ultimo_mes(df: pd.DataFrame, schema: dict, metrica, dim, limpiar=None) -> Optional[dict]:
    """`real_y_meta` en el último mes COMPLETO que tiene meta: el mes a medias se deja fuera (contra la meta entera
    siempre sale corto). Es la misma lectura para el diagnóstico, el ranking y el plan: antes el plan medía todo el
    archivo con el mes a medias y nombraba otro «líder» distinto del que daba el resto del informe. Trae «mes»
    (Period) además de lo de `real_y_meta`. None sin fecha o sin dos elementos con meta."""
    completos = meses_completos(df, schema)
    for mes in reversed(completos or []):
        rm = real_y_meta(df, schema, metrica, dim, meses=[mes], limpiar=limpiar)
        if rm is not None:
            return dict(rm, mes=mes)
    return None


def tono(cumpl: Optional[float]) -> str:
    """Contra lo que toca: bien ≥ 100 %, alerta ≥ 90 %, mal; neutro sin dato."""
    if cumpl is None or pd.isna(cumpl):
        return "neutro"
    return "bien" if cumpl >= 1 else "alerta" if cumpl >= UMBRAL_RIESGO else "mal"


def _pct(x: float) -> str:
    return porcentaje(x * 100, 0)


def contraste_meta(real: pd.Series, meta: pd.Series, esperado: Optional[float] = None,
                   fmt=_fmt) -> Optional[dict]:
    """Cuando el que más vende NO es el que mejor va contra su meta, la frase que lo dice.

    `esperado`: la parte de la meta que lo normal es llevar hoy (mes en curso); el
    cumplimiento se lee contra eso. → {"texto", "mayor", "mejor", "cumpl_mayor",
    "cumpl_mejor"} o None si coinciden o no hay con qué comparar."""
    meta = meta[meta > 0]
    real = real.reindex(meta.index).fillna(0.0)
    if len(meta) < 2 or real.max() <= 0:
        return None
    cumpl = real / meta
    mayor, mejor = real.idxmax(), cumpl.idxmax()
    if mayor == mejor or cumpl[mayor] >= cumpl[mejor]:
        return None
    vara = traducir(" (lo normal hoy: {esperado})", esperado=_pct(esperado)) if esperado else ""
    texto = traducir(
        "Quien mejor va es **{mejor}**: {cumple} de su meta ({real} de {meta}). **{mayor}** vende más "
        "({volumen}), pero va en el **{logro}** de la suya ({objetivo}){referencia}.",
        mejor=mejor,
        cumple=_pct(cumpl[mejor]),
        real=fmt(real[mejor]),
        meta=fmt(meta[mejor]),
        mayor=mayor,
        volumen=fmt(real[mayor]),
        logro=_pct(cumpl[mayor]),
        objetivo=fmt(meta[mayor]),
        referencia=vara,
    )
    return {"texto": texto, "mayor": str(mayor), "mejor": str(mejor), "cumpl_mayor": float(cumpl[mayor]),
            "cumpl_mejor": float(cumpl[mejor])}


def contraste_historia(real: pd.Series, anterior: pd.Series, contra: str | None = None,
                       fmt=_fmt) -> Optional[dict]:
    """Sin meta, la vara es su propia historia: si el que más vende no es el que mejor
    evoluciona, se dice. Solo cuentan los que tenían una base razonable (al menos un
    cuarto de la mediana): crecer 500 % desde casi nada no es desempeño, es ruido."""
    base = anterior[anterior > 0]
    if len(base) < 3:
        return None
    base = base[base >= 0.25 * float(base.median())]
    actual = real.reindex(base.index).fillna(0.0)
    if len(base) < 3 or actual.max() <= 0:
        return None
    var = actual / base - 1
    mayor, mejor = actual.idxmax(), var.idxmax()
    if mayor == mejor or var[mejor] <= var[mayor] + 0.05:
        return None
    signo = lambda v: ("+" if v >= 0 else "−") + porcentaje(abs(v) * 100, 0)  # noqa: E731
    texto = (traducir("Sin meta, la vara es su propia historia: quien mejor va es **{mejor}** ({cambio} frente a "
                 "{periodo}). **{mayor}** vende más ({real}), pero va {variacion}.",
                 mejor=mejor,
                 cambio=signo(var[mejor]),
                 periodo=contra if contra is not None else traducir("su mes anterior"),
                 mayor=mayor,
                 real=fmt(actual[mayor]),
                 variacion=signo(var[mayor])))
    return {"texto": texto, "mayor": str(mayor), "mejor": str(mejor), "var_mayor": float(var[mayor]),
            "var_mejor": float(var[mejor])}
