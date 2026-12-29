from .diagnostics import miles
from .idioma import t
import pandas as pd
import numpy as np
from .statistics import describe
from .anomalies import detect
from .insights import generate
from .executive import build_executive, build_alerts, explain_change
from .numeric import numeric_valid, safe_sum
from .performance import analyze as analyze_performance
from .universal_analysis import dynamic_kpis

def _fmt_number(v):
    if pd.isna(v): return "—"
    v=float(v)
    if abs(v)>=1_000_000_000: return f"{v/1_000_000_000:.1f} mil M"
    if abs(v)>=1_000_000: return f"{v/1_000_000:.1f}M"
    if abs(v)>=1_000: return f"{v/1_000:.1f}K"
    return miles(v)

def build_dashboard(df, profile):
    schema=profile["schema"]
    # Lo claramente mal escrito («Santa Martha») cuenta con su nombre correcto (core/organizar.lectura_corregida).
    from .organizar import lectura_corregida
    df=lectura_corregida(df,schema)[0]
    metrics=schema.get("semantic", {}).get("metrics") or schema["metrics"]
    # Prefer business-significant metrics when the semantic engine can identify them.
    priority = ["revenue", "profit", "quantity", "price", "cost", "discount", "tax", "percentage", "rating", "age"]
    semantic_cols = schema.get("semantic", {}).get("columns", [])
    rank = {x["column"]: priority.index(x["semantic_type"]) if x["semantic_type"] in priority else 99 for x in semantic_cols}
    metrics = sorted(metrics, key=lambda c: rank.get(c, 99))
    # La métrica elegida en el menú manda sobre la que el motor elegiría solo;
    # y la que trae meta propia (core/profile) manda sobre el orden semántico:
    # comparar contra la meta dice más que el tipo de la columna.
    primary=(schema.get("metrica_preferida") if schema.get("metrica_preferida") in metrics
             else schema.get("metrica_sugerida") if schema.get("metrica_sugerida") in metrics
             else (metrics[0] if metrics else None))

    anomalies=detect(df,schema)
    performance = analyze_performance(df, schema, primary)
    insights = generate(df, schema, anomalies, performance)
    executive=build_executive(df,schema,insights,anomalies)
    alerts=build_alerts(df,schema,insights,anomalies)
    # Lectura gerencial (causa, palanca y qué vale atacar): se calcula una vez
    # aquí, que está en caché, y la reutilizan Resumen, Qué atacar e informes.
    gerencia=None
    try:
        from .gerencia import analisis_gerencial, alertas_con_gerencia
        gerencia=analisis_gerencial(df,schema,{"primary_metric":primary})
        alerts=alertas_con_gerencia(alerts,gerencia)
    except Exception:
        gerencia=None
    # La lectura del Tablero conserva el código y el corte de cada alerta.
    # Los consumidores de insights y alerts siguen recibiendo el mismo contrato.
    alertas_lectura = [
        {clave: alerta.pop(clave) for clave in ("codigo", "periodo_incompleto") if clave in alerta}
        for alerta in alerts
    ]
    hallazgos_lectura = [
        {clave: hallazgo.pop(clave) for clave in ("codigo", "periodo_incompleto") if clave in hallazgo}
        for hallazgo in insights
    ]
    change_analysis=explain_change(df,schema,primary)
    summary=t(
        "El conjunto analizado contiene {n} registros y {columnas} columnas. El motor identificó {metricas} métricas, "
        "{fechas} campos de fecha, {dimensiones} dimensiones y {ids} identificadores.",
        n=miles(len(df)), columnas=len(df.columns), metricas=len(metrics), fechas=len(schema['dates']),
        dimensiones=len(schema['categorical']), ids=len(schema['ids']),
    )
    growth=None
    if schema["dates"] and primary:
        d=schema["dates"][0]
        tmp=df[[d,primary]].copy()
        tmp[d]=pd.to_datetime(tmp[d],errors="coerce")
        # numeric_valid y no numeric_series: un mes sin dato (un informe que aún
        # no reporta agosto) no es un mes en cero. Con ceros, el panel decía
        # que los ingresos habían caído 100%.
        tmp[primary]=numeric_valid(tmp[primary])
        tmp=tmp.dropna(subset=[d, primary])
        if len(tmp)>=2:
            _sem={x.get("column"):x.get("semantic_type") for x in schema.get("semantic",{}).get("columns",[])}
            _por_mes=tmp.set_index(d)[primary].resample("MS")
            # Un porcentaje o un promedio no se suma entre registros: se promedia.
            tmp=(_por_mes.sum(min_count=1) if _sem.get(primary) in {"revenue","profit","cost","quantity","discount","tax"} else _por_mes.mean()).dropna()
            if len(tmp)>=2:
                previous=float(tmp.iloc[-2]); current=float(tmp.iloc[-1])
                if np.isfinite(previous) and np.isfinite(current) and previous != 0:
                    growth=float((current-previous)/abs(previous)*100)

    # Tablas con Enero...Diciembre como columnas. En este caso el "último periodo"
    # es el último mes disponible y el periodo anterior es el mes inmediatamente anterior;
    # nunca se compara Enero contra Diciembre bajo la etiqueta "periodo anterior".
    if growth is None:
        from visualization.charts import month_columns
        month_cols = month_columns(df)
        if len(month_cols) >= 2:
            previous = safe_sum(df[month_cols[-2][1]])
            current = safe_sum(df[month_cols[-1][1]])
            if np.isfinite(previous) and np.isfinite(current) and previous != 0:
                growth=float((current-previous)/abs(previous)*100)
                if not np.isfinite(growth):
                    growth = None

    return {
        "kpis":dynamic_kpis(df, schema, {"primary_metric":primary,"performance":performance}), "anomalies":anomalies, "insights":insights, "executive":executive, "alerts":alerts, "gerencia":gerencia, "change_analysis":change_analysis,
        "summary":summary, "statistics":describe(df,schema),
        "alertas_lectura": alertas_lectura, "hallazgos_lectura": hallazgos_lectura,
        "performance": performance,
        "schema":schema, "primary_metric":primary, "growth":growth
    }
