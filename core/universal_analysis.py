from __future__ import annotations

from .diagnostics import miles
import pandas as pd
import numpy as np
from .idioma import mes_y_anio, t

ADDITIVE = {"revenue","profit","cost","quantity","discount","tax"}
PRIORITY_METRICS = ["revenue","profit","quantity","price","cost","discount","tax","percentage","rating","age"]


def semantic_map(schema):
    return {x.get("column"): x.get("semantic_type", "") for x in schema.get("semantic", {}).get("columns", [])}


def choose_metric(df, schema, preferred=None):
    sem = semantic_map(schema)
    metrics = schema.get("semantic", {}).get("metrics") or schema.get("metrics", [])
    metrics = [m for m in metrics if m in df.columns]
    if preferred in metrics:
        return preferred
    if schema.get("metrica_preferida") in metrics:
        return schema["metrica_preferida"]
    for kind in PRIORITY_METRICS:
        for m in metrics:
            if sem.get(m) == kind:
                return m
    return metrics[0] if metrics else None


def aggregate_value(series, semantic_type, agg="Suma"):
    s = pd.to_numeric(series, errors="coerce").dropna()
    if s.empty:
        return None
    if agg == "Promedio": return float(s.mean())
    if agg == "Máximo": return float(s.max())
    if agg == "Mínimo": return float(s.min())
    return float(s.sum()) if semantic_type in ADDITIVE else float(s.mean())


def period_series(df, schema, metric, grain="Mes", agg="Suma"):
    dates = [d for d in schema.get("dates", []) if d in df.columns]
    if not dates or metric not in df.columns:
        return pd.DataFrame(columns=["period", metric])
    d = dates[0]
    x = df[[d, metric]].copy()
    x[d] = pd.to_datetime(x[d], errors="coerce")
    x[metric] = pd.to_numeric(x[metric], errors="coerce")
    x = x.dropna(subset=[d, metric])
    if x.empty:
        return pd.DataFrame(columns=["period", metric])
    if grain == "Día": x["period"] = x[d].dt.floor("D")
    elif grain == "Semana": x["period"] = x[d].dt.to_period("W").dt.start_time
    elif grain == "Trimestre": x["period"] = x[d].dt.to_period("Q").dt.start_time
    elif grain == "Año": x["period"] = x[d].dt.to_period("Y").dt.start_time
    else: x["period"] = x[d].dt.to_period("M").dt.start_time
    sem = semantic_map(schema).get(metric, "")
    reducer = "sum" if agg == "Suma" or (agg == "Automático" and sem in ADDITIVE) else "mean"
    if agg == "Máximo": reducer = "max"
    if agg == "Mínimo": reducer = "min"
    return x.groupby("period", as_index=False)[metric].agg(reducer).sort_values("period")


def dynamic_kpis(df, schema, dashboard=None):
    """Build KPI candidates from the actual workbook semantics, not a fixed sales template."""
    sem = semantic_map(schema)
    metric = choose_metric(df, schema, (dashboard or {}).get("primary_metric"))
    kpis = [{"label":t("Registros visibles"), "value":miles(len(df)), "raw":len(df), "kind":"count"}]
    if metric:
        s = pd.to_numeric(df[metric], errors="coerce").dropna()
        if not s.empty:
            additive = sem.get(metric) in ADDITIVE
            total = float(s.sum()) if additive else float(s.mean())
            kpis.append({"label": t(
                "Total",
            ) if additive else t(
                "Promedio",
            ), "value": total, "raw": total, "metric": metric, "kind":"primary"})
            kpis.append({"label":t(
                "Mediana",
            ), "value":float(s.median()), "raw":float(s.median()), "metric":metric, "kind":"median"})
            if additive:
                kpis.append({"label":t(
                    "Máximo registrado",
                ), "value":float(s.max()), "raw":float(s.max()), "metric":metric, "kind":"max"})
            else:
                kpis.append({"label":t(
                    "Valor máximo",
                ), "value":float(s.max()), "raw":float(s.max()), "metric":metric, "kind":"max"})
    dates = [d for d in schema.get("dates", []) if d in df.columns]
    if metric and dates:
        ps = period_series(df, schema, metric, "Mes", "Automático")
        if len(ps) >= 2:
            prev = float(ps.iloc[-2][metric]); cur = float(ps.iloc[-1][metric])
            if np.isfinite(prev) and prev != 0:
                pct = (cur-prev)/abs(prev)*100
                kpis.append({"label":t(
                    "Cambio reciente",
                ), "value":pct, "raw":pct, "kind":"growth", "metric":metric})
    dims = schema.get("semantic", {}).get("dimensions") or schema.get("categorical", [])
    dims = [d for d in dims if d in df.columns and d not in schema.get("ids", []) and d not in schema.get("dates", [])]
    # Quién va primero, medido contra algo. Antes era siempre el de mayor
    # total o promedio —"Líder · R5"— aunque R5 fuera la región que peor
    # cumplía su meta: solo decía quién es más grande. Si el panel de
    # desempeño ya tiene una base justa (meta, por unidad, por registro), la
    # tarjeta usa esa base y la nombra.
    perf = (dashboard or {}).get("performance")
    base = perf.get("base") if isinstance(perf, dict) and perf.get("metric") == metric else None
    if metric and base and base.get("ranking"):
        mejor = base["mejor"]
        justa = bool(base.get("justo")) and base.get("clave") not in {"total", "total_parejo"}
        etiqueta = t("cumplimiento de meta") if base.get("clave") == "meta" else base.get("etiqueta", "")
        kpis.append({"label": (t(
            "Mejor en {medida} · {dimension}",
            medida=etiqueta,
            dimension=perf["dimension"],
        ) if justa
                               else t("Mayor volumen · {dimension}", dimension=perf["dimension"])),
                     "value": mejor["nombre"], "raw": mejor["valor"], "texto": mejor["texto"],
                     "detalle": mejor["detalle"], "kind": "leader", "base": base.get("clave"),
                     "dimension": perf["dimension"], "metric": metric})
        dims = []
    if metric:
        for dim in dims:
            vals = df[dim].dropna().astype(str).str.strip()
            if vals.nunique() < 2 or vals.nunique() > 100:
                continue
            x = pd.DataFrame({dim: vals, metric: pd.to_numeric(df.loc[vals.index, metric], errors="coerce")}).dropna()
            if x.empty: continue
            grouped = x.groupby(dim)[metric].sum() if sem.get(metric) in ADDITIVE else x.groupby(dim)[metric].mean()
            if grouped.empty: continue
            sorted_grouped = grouped.sort_values(ascending=False)
            top_name, top_val = str(sorted_grouped.index[0]), float(sorted_grouped.iloc[0])
            # Sin base justa, lo único que se puede afirmar es el volumen, y se dice así.
            kpis.append({"label":t("Mayor volumen · {dimension}", dimension=dim), "value":top_name, "raw":top_val, "kind":"leader", "dimension":dim, "metric":metric})
            break
    # Normalize labels/values and keep a compact executive row.
    return kpis[:8]


def dimension_candidates(df, schema):
    sem = semantic_map(schema)
    dims = schema.get("semantic", {}).get("dimensions") or schema.get("categorical", [])
    out=[]
    full = schema.get("full_name", {}) if isinstance(schema.get("full_name", {}), dict) else {}
    full_col = full.get("column")
    if full_col in df.columns: out.append(full_col)
    for d in dims:
        if d not in df.columns or d in schema.get("ids", []) or d in schema.get("dates", []) or d in out: continue
        n=df[d].dropna().astype(str).str.strip().nunique()
        if 2 <= n <= 500: out.append(d)
    return out


def drilldown_options(df, schema, exclude=None):
    exclude=set(exclude or [])
    return [d for d in dimension_candidates(df,schema) if d not in exclude]


def drilldown_table(df, schema, metric, dimension, limit=12, ascending=False):
    if not metric or not dimension or metric not in df.columns or dimension not in df.columns:
        return pd.DataFrame()
    sem=semantic_map(schema).get(metric,"")
    x=df[[dimension,metric]].copy(); x[metric]=pd.to_numeric(x[metric],errors="coerce"); x[dimension]=x[dimension].fillna("Sin dato").astype(str).str.strip(); x=x.dropna(subset=[metric])
    if x.empty: return pd.DataFrame()
    grouped=x.groupby(dimension)[metric].sum() if sem in ADDITIVE else x.groupby(dimension)[metric].mean()
    total=float(grouped.sum()) if sem in ADDITIVE else float(grouped.mean())
    out=grouped.sort_values(ascending=ascending).head(limit).reset_index()
    out.columns=[dimension,"Valor"]
    out[t("Participación")]=(out["Valor"]/total*100).round(1) if total else 0
    return out


def person_stats(df, schema, person_col, person_name, metric):
    if not person_col or person_col not in df.columns or metric not in df.columns: return {}
    rows=df[df[person_col].astype(str).str.strip().eq(str(person_name).strip())].copy()
    if rows.empty: return {}
    sem=semantic_map(schema).get(metric,""); s=pd.to_numeric(rows[metric],errors="coerce").dropna()
    if s.empty: return {"rows":rows,"count":len(rows)}
    additive=sem in ADDITIVE
    total=float(s.sum()) if additive else float(s.mean())
    all_s=pd.to_numeric(df[metric],errors="coerce").dropna()
    stats={"rows":rows,"count":len(rows),"value":total,"average":float(s.mean()),"median":float(s.median()),"max":float(s.max()),"min":float(s.min())}
    if len(all_s):
        benchmark=float(all_s.mean())
        compare_value=float(s.mean())
        stats["vs_average_pct"]=(compare_value-benchmark)/abs(benchmark)*100 if benchmark!=0 else None
    dates=[d for d in schema.get("dates",[]) if d in rows.columns]
    if dates:
        ps=period_series(rows,schema,metric,"Mes","Automático")
        stats["series"]=ps
        if len(ps)>=2 and float(ps.iloc[-2][metric])!=0:
            stats["recent_pct"]=(float(ps.iloc[-1][metric])-float(ps.iloc[-2][metric]))/abs(float(ps.iloc[-2][metric]))*100
            stats["best_period"]=ps.loc[ps[metric].idxmax(),"period"]
            stats["worst_period"]=ps.loc[ps[metric].idxmin(),"period"]
    return stats




def cobertura_temporal(df, schema, metric) -> dict:
    """Cuánta historia trae la métrica: meses y días CON DATO, y el último mes.

    Que exista una columna de fecha no basta para dibujar una evolución: un
    corte mensual trae todas las filas con la misma fecha y la «Evolución»
    salía como un punto suelto en medio de un eje vacío, que no responde si
    algo mejora o empeora. Con esto cada vista decide qué mostrar en su lugar.
    """
    vacio = {"meses": 0, "dias": 0, "mes": None}
    if not metric or metric not in df.columns:
        return vacio
    meses = period_series(df, schema, metric, "Mes", "Automático")
    if meses.empty:
        return vacio
    ultimo = pd.Timestamp(meses["period"].iloc[-1])
    return {"meses": len(meses), "dias": len(period_series(df, schema, metric, "Día", "Automático")),
            "mes": mes_y_anio(ultimo, largo=True)}


def _se_suma(df, schema, metric) -> bool:
    try:
        from .explorador import calculo_automatico
        return calculo_automatico(df, schema, metric) == "Suma"
    except Exception:
        return semantic_map(schema).get(metric) in ADDITIVE


def smart_chart_questions(df, schema, metric, dimension=None):
    dates=bool([d for d in schema.get("dates",[]) if d in df.columns])
    metrics=[m for m in (schema.get("semantic",{}).get("metrics") or schema.get("metrics",[])) if m in df.columns]
    specs=[]
    # La evolución solo se pide si hay historia de verdad (ver
    # cobertura_temporal): con dos meses o más, mes a mes; con un solo mes
    # pero varios días, día a día dentro de ese mes; con un único corte, no
    # hay evolución que mostrar y su lugar lo toma la concentración.
    cobertura = cobertura_temporal(df, schema, metric) if dates and metric else {"meses": 0, "dias": 0, "mes": None}
    hay_historia = cobertura["meses"] >= 2
    if hay_historia:
        specs.append((t("Evolución"),t("¿Está mejorando o empeorando?"),"trend"))
        if dimension: specs.append((t(
            "Cambio por segmento",
        ),t(
            "¿Quién explica la subida o caída?",
        ),"period_compare"))
    elif cobertura["dias"] >= 3:
        specs.append((t(
            "Evolución día a día",
        ),t(
            "¿Cómo se movió dentro de {mes}?",
            mes=cobertura["mes"],
        ),"trend_dia"))
    if dimension and metric: specs.append((t("Contribución"),t("¿Quién aporta más al resultado?"),"ranking"))
    if dimension and metric: specs.append((t("Participación"),t("¿Cómo se reparte el total?"),"donut"))
    if not hay_historia and dimension and metric and _se_suma(df, schema, metric):
        specs.append((t("Concentración"),t("¿Cuántos explican la mayor parte del total?"),"concentracion"))
    # "¿Hay valores concentrados o dispersos?" describía la FORMA de la
    # distribución, que es una pregunta de analista. La que se hace en una
    # reunión es cuántos casos caen en cada grupo y si eso está bien; ver
    # visualization/charts.rangos.
    if metric: specs.append((t("Cómo se reparten"),t("¿Cuántos casos hay en cada rango?"),"rangos"))
    if len(metrics)>=2: specs.append((t("Relación"),t("¿Qué variables se mueven juntas?"),"scatter"))
    return specs
