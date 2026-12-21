"""Comparación A vs. B: dos personas, lado a lado, con los mismos
componentes que ya usa el perfil individual (ui/person_profile.py) —
kpi_card, chart_card, section_header — en vez de tarjetas/gráficos armados
a mano por separado.
"""
from __future__ import annotations
from core.diagnostics import miles
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from core.numeric import numeric_series
from core.universal_analysis import semantic_map, ADDITIVE, period_series
from visualization.charts import (PRIMARY, TEAL, metric_candidates, _label, chart_text_color,
                                  formato_globito, globito_px)
from ui.components.charts import chart_card


def _fmt(v):
    if v is None or pd.isna(v): return "—"
    x=float(v); ax=abs(x)
    if ax>=1e9:return f"{x/1e9:.2f} mil M"
    if ax>=1e6:return f"{x/1e6:.2f}M"
    if ax>=1e3:return f"{x/1e3:.1f}K"
    return miles(x)


def _datos_duelo(df, schema, person_col, person_a, person_b, metric, metrics, sem, rows_a, rows_b, va, vb) -> dict:
    """Lo que dibuja «Comparar personas» en JavaScript (ui/web/duelo.*), en texto plano.
    El puesto de cada uno se mide sobre TODO el grupo visible, no solo entre los dos."""
    clave = df[person_col].astype(str).str.strip()
    additive = sem.get(metric) in ADDITIVE
    valores = numeric_series(df[metric])
    por_persona = (valores.groupby(clave).sum(min_count=1) if additive else valores.groupby(clave).mean()).dropna()
    orden = por_persona.sort_values(ascending=False)
    n = len(orden)

    def puesto(nombre):
        if nombre not in orden.index:
            return ""
        return f"{int((orden > orden[nombre]).sum()) + 1}.º de {n}"

    delta = vb - va
    pct = (delta / abs(va) * 100) if va else None
    ganador = "b" if vb > va else "a" if va > vb else ""
    lectura = ("Empatan en " + _label(schema, metric).lower()) if not ganador else (
        f"{person_b if ganador == 'b' else person_a} va adelante por {_fmt(abs(delta))}")

    def fila(nombre, x, y, menos_mejor=False):
        tope = max(abs(x), abs(y)) or 1
        gana = "" if x == y else (("a" if x < y else "b") if menos_mejor else ("a" if x > y else "b"))
        return {"n": nombre, "a": round(abs(x) / tope * 100, 1), "b": round(abs(y) / tope * 100, 1),
                "at": _fmt(x), "bt": _fmt(y), "gana": gana}

    duelos = []
    for m in metrics[:6]:
        sa, sb = numeric_series(rows_a[m]).dropna(), numeric_series(rows_b[m]).dropna()
        if not len(sa) and not len(sb):
            continue
        suma = sem.get(m) in ADDITIVE
        x = float(sa.sum()) if suma else (float(sa.mean()) if len(sa) else 0.0)
        y = float(sb.sum()) if suma else (float(sb.mean()) if len(sb) else 0.0)
        duelos.append(fila(f"{_label(schema, m)} ({'total' if suma else 'promedio'})", x, y))
    duelos.append({**fila("Registros", float(len(rows_a)), float(len(rows_b))),
                   "at": miles(len(rows_a)), "bt": miles(len(rows_b))})

    desglose = None
    priorities = {"product": 0, "category": 1, "channel": 2, "brand": 3, "segment": 4, "city": 5, "region": 6}
    dims = sorted((priorities[t], c) for c, t in sem.items()
                  if c in df.columns and c != person_col and t in priorities and 1 < df[c].dropna().astype(str).nunique() <= 30)
    if dims:
        dim = dims[0][1]

        def agrupa(rows):
            z = pd.DataFrame({"d": rows[dim].fillna("Sin dato").astype(str), "v": numeric_series(rows[metric])}).dropna()
            return z.groupby("d")["v"].sum() if additive else z.groupby("d")["v"].mean()
        ga, gb = agrupa(rows_a), agrupa(rows_b)
        cats = (ga.add(gb, fill_value=0)).sort_values(ascending=False).head(8).index
        if len(cats):
            desglose = {"dimension": _label(schema, dim),
                        "filas": [fila(str(c), float(ga.get(c, 0)), float(gb.get(c, 0))) for c in cats]}
    return {
        "a": {"nombre": person_a, "valor": _fmt(va), "puesto": puesto(person_a)},
        "b": {"nombre": person_b, "valor": _fmt(vb), "puesto": puesto(person_b)},
        "metrica": _label(schema, metric), "diferencia": _fmt(abs(delta)),
        "pct": f"{pct:+.1f}% de B frente a A" if pct is not None else "", "ganador": ganador,
        "lectura": lectura, "duelos": duelos, "desglose": desglose,
    }


def _render_duelo(d: dict, hueco_conclusion, hueco_cifras, P, G) -> None:
    """A contra B con la plantilla: quién va adelante y por cuánto, su puesto en TODO el grupo, en qué indicadores
    gana cada uno y qué explica la diferencia."""
    a, b = d["a"], d["b"]
    ganadas = {"a": sum(1 for x in d["duelos"] if x["gana"] == "a"), "b": sum(1 for x in d["duelos"] if x["gana"] == "b")}
    if d["ganador"]:
        g, p = (a, b) if d["ganador"] == "a" else (b, a)
        titular = (f"**{g['nombre']}** va adelante de {p['nombre']} por **{d['diferencia']}** en {d['metrica'].lower()}"
                   + (f" ({g['puesto']} contra {p['puesto']})" if g["puesto"] and p["puesto"] else "") + ".")
    else:
        titular = f"{a['nombre']} y {b['nombre']} empatan en {d['metrica'].lower()}."
    texto = (f"Gana en {ganadas['a']} indicador(es) {a['nombre']} y en {ganadas['b']} {b['nombre']}. "
             "El puesto se mide sobre todo el grupo visible, no solo entre los dos.")
    hueco_conclusion.markdown(P.conclusion(f"Comparar personas · {d['metrica']}", titular, texto, "neutro"),
                              unsafe_allow_html=True)
    hueco_cifras.markdown(P.cifras([
        {"etiqueta": f"A · {a['nombre']}", "valor": a["valor"], "nota": a["puesto"], "tono": "bien" if d["ganador"] == "a" else ""},
        {"etiqueta": f"B · {b['nombre']}", "valor": b["valor"], "nota": b["puesto"], "tono": "bien" if d["ganador"] == "b" else ""},
        {"etiqueta": "Diferencia", "valor": d["diferencia"], "nota": d["pct"], "tono": ""},
        {"etiqueta": "Indicadores ganados", "valor": f"{ganadas['a']} – {ganadas['b']}", "nota": "A – B", "tono": ""},
    ]), unsafe_allow_html=True)

    def pares(filas):
        salida = []
        for x in filas:
            salida.append({"nombre": f"{x['n']} · A", "valor": x["at"], "w": x["a"], "tono": "bien" if x["gana"] == "a" else "",
                           "nota": a["nombre"]})
            salida.append({"nombre": f"{x['n']} · B", "valor": x["bt"], "w": x["b"], "tono": "bien" if x["gana"] == "b" else "",
                           "nota": b["nombre"]})
        return salida
    tarjetas = [P.tarjeta("Cara a cara", G.barras_h(pares(d["duelos"])),
                          sub=f"A = {a['nombre']} · B = {b['nombre']} · en verde, quien gana ese indicador")]
    if d.get("desglose"):
        tarjetas.append(P.tarjeta(f"Qué explica la diferencia · por {d['desglose']['dimension']}",
                                  G.barras_h(pares(d["desglose"]["filas"])), sub="dónde saca ventaja cada uno"))
    P.grilla(tarjetas)


def render_person_compare(df, schema):
    full = schema.get("full_name", {}) if isinstance(schema.get("full_name"), dict) else {}
    person_col = full.get("column") if full.get("column") in df.columns else None
    if not person_col:
        st.info("La comparación A vs B requiere una identidad individual detectable en el Excel.")
        return
    names = sorted(df[person_col].dropna().astype(str).str.strip().replace("", pd.NA).dropna().unique(), key=str.casefold)
    metrics = [m for m in metric_candidates(df, schema) if m in df.columns]
    if not names or not metrics:
        st.info("No hay suficientes nombres o métricas para construir una comparación A vs B.")
        return
    sem = semantic_map(schema)
    preferred = [m for m in metrics if sem.get(m) in {"revenue","profit","quantity","sales","rating"}]

    from ui.components import graficos_svg as G
    from ui.components import plantilla as P
    P.estilos()
    hueco_conclusion, hueco_cifras = st.empty(), st.empty()

    # ── Selección: métrica + las dos personas, lado a lado ─────────────────
    metric = st.selectbox("Métrica a comparar", preferred or metrics, format_func=lambda c:_label(schema,c), key="ab_metric_v52")
    a,b = st.columns(2)
    with a: person_a = st.selectbox("Persona A", names, key="ab_person_a_v52")
    with b:
        candidates_b = [n for n in names if n != person_a]
        person_b = st.selectbox("Persona B", candidates_b or names, key="ab_person_b_v52")
    rows_a=df[df[person_col].astype(str).str.strip().eq(person_a)].copy(); rows_b=df[df[person_col].astype(str).str.strip().eq(person_b)].copy()
    s_a=numeric_series(rows_a[metric]).dropna(); s_b=numeric_series(rows_b[metric]).dropna()
    additive=sem.get(metric) in ADDITIVE
    va=float(s_a.sum()) if additive else float(s_a.mean()) if len(s_a) else 0
    vb=float(s_b.sum()) if additive else float(s_b.mean()) if len(s_b) else 0


    # Cara a cara con la plantilla de lectura (los mismos datos que dibujaba la pantalla en JavaScript).
    d = _datos_duelo(df, schema, person_col, person_a, person_b, metric, metrics, sem, rows_a, rows_b, va, vb)
    _render_duelo(d, hueco_conclusion, hueco_cifras, P, G)
    # ── Gráfico comparativo: mismos 5 tipos de siempre ──────────────────────
    st.markdown(P.titulo("Gráfico comparativo", "elige el tipo: barras, líneas mes a mes, apiladas, 100 % o radar"),
                unsafe_allow_html=True)
    chart_type=st.selectbox("Tipo de comparación", ["Barras comparativas","Líneas","Barras apiladas","Barras 100%","Radar"], key="ab_chart_type_v52")
    date_cols=[d for d in schema.get("dates",[]) if d in df.columns]
    if date_cols:
        pa=period_series(rows_a,schema,metric,"Mes","Automático"); pb=period_series(rows_b,schema,metric,"Mes","Automático")
        if chart_type == "Líneas" and len(pa)>=1 and len(pb)>=1:
            fig=go.Figure()
            for label,series,color in [(person_a,pa,PRIMARY),(person_b,pb,TEAL)]:
                fig.add_trace(go.Scatter(x=series["period"],y=series[metric],mode="lines+markers",name=label,line=dict(color=color,width=3.2),marker=dict(size=7)))
            fig.update_layout(height=400,hovermode="x unified")
        elif chart_type == "Radar":
            cats=["Total","Promedio","Máximo","Registros"]
            vals_a=[va,float(s_a.mean()) if len(s_a) else 0,float(s_a.max()) if len(s_a) else 0,len(rows_a)]
            vals_b=[vb,float(s_b.mean()) if len(s_b) else 0,float(s_b.max()) if len(s_b) else 0,len(rows_b)]
            def norm(vs):
                mx=max(vs) or 1; return [v/mx for v in vs]
            fig=go.Figure()
            fig.add_trace(go.Scatterpolar(r=norm(vals_a)+[norm(vals_a)[0]],theta=cats+[cats[0]],fill="toself",name=person_a,line=dict(color=PRIMARY)))
            fig.add_trace(go.Scatterpolar(r=norm(vals_b)+[norm(vals_b)[0]],theta=cats+[cats[0]],fill="toself",name=person_b,line=dict(color=TEAL)))
            fig.update_layout(height=420,polar=dict(radialaxis=dict(visible=False)))
        else:
            comp=pd.DataFrame({"Persona":[person_a,person_b],"Valor":[va,vb]})
            if chart_type=="Barras apiladas":
                fig=go.Figure(go.Bar(x=["Comparación"],y=[va],name=person_a,marker_color=PRIMARY))
                fig.add_trace(go.Bar(x=["Comparación"],y=[vb],name=person_b,marker_color=TEAL)); fig.update_layout(barmode="stack",height=360)
            elif chart_type=="Barras 100%":
                fig=px.bar(comp,x="Persona",y="Valor",color="Persona",text_auto=".3s",color_discrete_sequence=[PRIMARY,TEAL]); fig.update_layout(height=360)
            else:
                fig=px.bar(comp,x="Persona",y="Valor",color="Persona",text_auto=".3s",color_discrete_sequence=[PRIMARY,TEAL]); fig.update_layout(height=360,showlegend=False)
    else:
        comp=pd.DataFrame({"Persona":[person_a,person_b],"Valor":[va,vb]})
        fig=px.bar(comp,x="Persona",y="Valor",color="Persona",text_auto=".3s",color_discrete_sequence=[PRIMARY,TEAL]); fig.update_layout(height=360,showlegend=False)
    if all(traza.hovertemplate for traza in fig.data):
        globito_px(fig, "y", formato_globito(schema, metric) if additive else _fmt)
    fig.update_layout(margin=dict(l=15,r=15,t=20,b=25),paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",font=dict(color=chart_text_color()))
    chart_card(
        f"{person_a} vs. {person_b}", f"{_label(schema, metric)} · {chart_type}", fig,
        key="ab_compare_chart_v52", visual_type="COMPARACIÓN", badge_text="Datos de A y B",
    )
