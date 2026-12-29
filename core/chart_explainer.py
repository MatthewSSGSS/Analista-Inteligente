"""Deterministic, Spanish explanations for charts."""
from __future__ import annotations
from .diagnostics import miles
import pandas as pd
import numpy as np
from .numeric import safe_sum, safe_mean, safe_median, safe_min, safe_max
from .idioma import idioma, mes_y_anio, t


def _label(schema, c):
    if idioma() == "en":
        return str(c)
    for x in schema.get("semantic", {}).get("columns", []):
        if x.get("column") == c:
            return x.get("display_name") or c
    return str(c)


def _num(v):
    if pd.isna(v): return "—"
    v = float(v)
    if abs(v) >= 1_000_000_000:
        unidad = "B" if idioma() == "en" else " mil M"  # idioma: no
        return f"{v / 1_000_000_000:.1f}{unidad}"
    if abs(v) >= 1_000_000:
        unidad = "M" if idioma() == "en" else " M"  # idioma: no
        return f"{v / 1_000_000:.1f}{unidad}"
    if abs(v) >= 1_000:
        unidad = "K" if idioma() == "en" else " mil"  # idioma: no
        return f"{v / 1_000:.1f}{unidad}"
    return miles(v)


def explain_chart(df, schema, kind, metric=None, dimension=None, grain="Mes"):
    if metric not in df.columns if metric else False:
        return None
    mlabel = _label(schema, metric) if metric else t("la métrica")
    if metric:
        s = pd.to_numeric(df[metric], errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
    else:
        s = pd.Series(dtype=float)
    if s.empty and kind not in {"correlation"}:
        return t("No hay valores suficientes para explicar este gráfico.")

    if kind in {"trend", "comparison"} and metric:
        dates = [c for c in schema.get("dates", []) if c in df.columns]
        if not dates: return t(
            "No se detectó una fecha utilizable para explicar la evolución de {metrica}.",
            metrica=mlabel,
        )
        d = dates[0]
        x = df[[d, metric]].copy(); x[d] = pd.to_datetime(x[d], errors="coerce"); x[metric] = pd.to_numeric(x[metric], errors="coerce"); x=x.dropna()
        if x.empty: return t("No hay periodos válidos suficientes.")
        g = x.groupby(x[d].dt.to_period("M"))[metric].sum()
        if len(g) < 2: return t(
            "Hay un solo periodo disponible; no es posible explicar una variación temporal.",
        )
        first, last = float(g.iloc[0]), float(g.iloc[-1])
        pct = ((last-first)/abs(first)*100) if first else None
        peak, low = g.idxmax(), g.idxmin()
        if idioma() == "en":
            peak, low = mes_y_anio(peak), mes_y_anio(low)
        if pct is None:
            return t(
                "El periodo más reciente registra {valor} en {metrica}. El máximo aparece en {maximo} y el"
                " mínimo en {minimo}.",
                valor=_num(last),
                metrica=mlabel,
                maximo=peak,
                minimo=low,
            )
        direction = t("aumentó") if pct >= 0 else t("disminuyó")
        return t(
            "{metrica} {direccion} {parte}% entre el primer y el último periodo visible. El máximo se "
            "observa en {maximo} y el mínimo en {minimo}.",
            metrica=mlabel,
            direccion=direction,
            parte=f"{abs(pct):.1f}",
            maximo=peak,
            minimo=low,
        )

    if kind in {"ranking", "donut", "geo"} and metric and dimension in df.columns:
        x=df[[dimension,metric]].copy(); x[metric]=pd.to_numeric(x[metric],errors="coerce"); x=x.dropna();
        if x.empty: return None
        g=x.groupby(dimension)[metric].sum().sort_values(ascending=False)
        if g.empty: return None
        leader=str(g.index[0]); lv=float(g.iloc[0]); total=safe_sum(g)
        share=(lv/total*100) if total else 0
        if len(g)>=2:
            second=str(g.index[1]); sv=float(g.iloc[1]); gap=((lv-sv)/abs(sv)*100) if sv else None
            gap_txt=t(
                " Está {diferencia}% por encima de {segundo}.",
                diferencia=f"{abs(gap):.1f}",
                segundo=second,
            ) if gap is not None else ""
        else: gap_txt=""
        return t(
            "{lider} lidera {metrica} con {valor}, equivalente al {parte}% del total.{diferencia}",
            lider=leader,
            metrica=mlabel,
            valor=_num(lv),
            parte=f"{share:.1f}",
            diferencia=gap_txt,
        )

    if kind == "rangos" and metric:
        # La lectura que se espera de este gráfico es "cuántos hay a cada
        # lado", no la forma de la curva. Cuando la métrica es un
        # cumplimiento, el lado que importa es la meta; si no, se dice dónde
        # está la mitad de los registros.
        from visualization.charts import _es_cumplimiento
        limpia = pd.to_numeric(s, errors="coerce").dropna()
        if limpia.empty:
            return None
        if _es_cumplimiento(schema, metric, limpia):
            cumplen = float((limpia >= 100).mean()) * 100
            lejos = float((limpia < 80).mean()) * 100
            frase = t(
                "{cantidad} de cada 100 registros llegan al 100% de {metrica}.",
                cantidad=f"{cumplen:.0f}",
                metrica=mlabel.lower(),
            )
            if lejos >= 5:
                frase += t(
                    " {cantidad}% se queda por debajo del 80%, que es donde está el problema.",
                    cantidad=f"{lejos:.0f}",
                )
            return frase
        mitad = safe_median(limpia)
        return (t(
            "La mitad de los registros está por debajo de {mediana} de {metrica} y la otra mitad por "
            "encima. El rango completo va de {minimo} a {maximo}.",
            mediana=_num(mitad),
            metrica=mlabel.lower(),
            minimo=_num(safe_min(limpia)),
            maximo=_num(safe_max(limpia)),
        ))

    if kind == "histogram" and metric:
        return t(
            "La mediana de {metrica} es {mediana} y el promedio es {promedio}. El rango observado va de "
            "{minimo} a {maximo}.",
            metrica=mlabel,
            mediana=_num(safe_median(s)),
            promedio=_num(safe_mean(s)),
            minimo=_num(safe_min(s)),
            maximo=_num(safe_max(s)),
        )

    if kind == "scatter" and metric and dimension in df.columns:
        return None

    if kind == "scatter":
        return t(
            "La nube de puntos permite ver si dos métricas se mueven juntas; una relación cercana a una "
            "línea indica mayor asociación, no causalidad.",
        )

    if kind == "correlation":
        nums=df.select_dtypes(include="number").corr(numeric_only=True)
        if nums.shape[0] < 2: return t("No hay suficientes métricas numéricas para explicar relaciones.")
        pairs=[]
        for i in range(len(nums.columns)):
            for j in range(i+1,len(nums.columns)):
                v=nums.iloc[i,j]
                if pd.notna(v): pairs.append((abs(v),v,nums.columns[i],nums.columns[j]))
        if not pairs: return t("No se encontraron relaciones numéricas suficientes.")
        _,v,a,b=max(pairs)
        fuerza=t("fuerte") if abs(v)>=.7 else t("moderada") if abs(v)>=.4 else t("débil")
        sentido=t("positiva") if v>=0 else t("inversa")
        return t(
            "La relación más marcada es entre {a} y {b}: asociación {direccion} {fuerza} (r={r}). Esto "
            "describe asociación, no causalidad.",
            a=_label(schema,a),
            b=_label(schema,b),
            direccion=sentido,
            fuerza=fuerza,
            r=f"{v:.2f}",
        )

    return None
