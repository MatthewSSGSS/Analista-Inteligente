from core.encabezados import CUMPLIMIENTO_INGLES, META_INGLES, palabras_ingles
from core.idioma import MESES_CORTOS_ES, idioma, mes_corto, t

from core.diagnostics import _fmt, miles
import re
import pandas as pd
from core.numeric import numeric_series
from core.dates import format_month_year
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# PRIMARY es el índigo de la marca: al dibujar, `ui/components/colores.tenir_figura` lo cambia por el color del
# panel (o el de la sección). Verde, ámbar y rojo dicen bien, en riesgo y mal: nunca son decorativos, no entran en
# CATEGORY_PALETTE y no se tiñen.
PRIMARY = "#4F46E5"
MALO = "#E4002B"
TEAL = "#10B9A6"
GREEN = "#22A06B"
AMBER = "#F59E0B"
RED = "#E05252"
TEXT = "#1A2233"
MUTED = "#5B6473"
GRID = "#E2E6ED"
# Orden comprobado con un validador de daltonismo para cualquier «Color del panel»: los vecinos se distinguen.
CATEGORY_PALETTE = [PRIMARY, TEAL, "#EAB308", "#0EA5E9", "#EC4899", "#A855F7", "#64748B", "#92400E", "#334155", "#94A3B8"]

# Plotly no lee variables CSS (var(--text), var(--muted)): cada figura fija su
# color de texto como un literal en el momento en que se construye. Mientras
# el fondo del gráfico sea transparente (paper_bgcolor/plot_bgcolor), ese
# texto se ve directamente sobre la tarjeta (.chart-card, var(--card-solid)),
# que SÍ cambia entre Light y Dark Mode — así que el texto tiene que elegirse
# según el tema activo o queda ilegible en uno de los dos modos. Estos son
# los equivalentes oscuros de TEXT/MUTED/GRID, alineados a los tokens
# --text/--muted/--line del tema oscuro en ui/styles/theme.py.
TEXT_DARK = "#E6E9EF"
MUTED_DARK = "#9AA4B2"
GRID_DARK = "rgba(230,233,239,.16)"


def _dark_mode() -> bool:
    """True si el tema activo (session_state.theme_mode) es oscuro. Seguro
    de llamar sin una app Streamlit en ejecución (p. ej. tests/smoke_test.py
    invoca estas funciones de gráficos directamente): sin contexto de
    sesión se asume claro, que era el único comportamiento posible antes de
    esta función."""
    try:
        return st.session_state.get("theme_mode") == "dark"
    except Exception:
        return False


def chart_text_color() -> str:
    """Color de texto principal para figuras construidas fuera de `_base()`
    (georeferencing, perfil individual, comparación A/B) que fijan su propio
    `font=dict(color=...)` sobre un fondo transparente."""
    return TEXT_DARK if _dark_mode() else TEXT


def chart_muted_color() -> str:
    """Variante atenuada de chart_text_color(), para subtítulos/etiquetas
    secundarias dentro de una figura (p. ej. la anotación central del donut)."""
    return MUTED_DARK if _dark_mode() else MUTED

CONCEPT_LABELS = {
    "revenue": "Ingresos", "profit": "Beneficio", "cost": "Costos", "price": "Precio",
    "quantity": "Cantidad", "discount": "Descuento", "tax": "Impuestos", "percentage": "%",
    "rating": "Puntuación", "age": "Edad", "product": "Producto", "category": "Categoría",
    "region": "Región", "country": "País", "city": "Ciudad", "brand": "Marca",
    "customer": "Cliente", "employee": "Empleado", "gender": "Género", "status": "Estado",
}

MONTHS = {1:"Ene",2:"Feb",3:"Mar",4:"Abr",5:"May",6:"Jun",7:"Jul",8:"Ago",9:"Sep",10:"Oct",11:"Nov",12:"Dic"}

_MONTH_ALIASES = {
    "enero":1,"ene":1,"january":1,"jan":1,
    "febrero":2,"feb":2,"february":2,
    "marzo":3,"mar":3,"march":3,
    "abril":4,"abr":4,"april":4,"apr":4,
    "mayo":5,"may":5,
    "junio":6,"jun":6,"june":6,
    "julio":7,"jul":7,"july":7,
    "agosto":8,"ago":8,"august":8,"aug":8,
    "septiembre":9,"setiembre":9,"sep":9,"sept":9,"september":9,
    "octubre":10,"oct":10,"october":10,
    "noviembre":11,"nov":11,"november":11,
    "diciembre":12,"dic":12,"december":12,"dec":12,
}

def month_columns(df):
    """Detecta columnas cuyos encabezados son meses."""
    found=[]
    for c in df.columns:
        key=str(c).strip().lower().replace(".","")
        if key in _MONTH_ALIASES:
            found.append((_MONTH_ALIASES[key],c))
    return sorted(found,key=lambda x:x[0])

def _unique_display_labels(schema, columns):
    labels=[]
    used={}
    for c in columns:
        base=_label(schema,c)
        used[base]=used.get(base,0)+1
        labels.append(base if used[base]==1 else f"{base} · {c}")
    return labels

def wide_month_chart(df, schema):
    """Grafica estructuras donde los meses están distribuidos en columnas."""
    months=month_columns(df)
    if len(months)<2:
        return None
    month_cols=[c for _,c in months]
    candidates=[c for c in dimension_candidates(df,schema) if c not in month_cols]
    label_col=None
    for c in candidates:
        n=df[c].dropna().astype(str).nunique()
        if 2<=n<=8:
            label_col=c
            break
    fig=go.Figure()
    if label_col:
        labels=df[label_col].fillna(t("Sin categoría")).astype(str)
        for i,value in enumerate(list(dict.fromkeys(labels.tolist()))[:8]):
            row=df[labels==value]
            vals=[float(numeric_series(row[c]).sum()) for c in month_cols]
            color=CATEGORY_PALETTE[i%len(CATEGORY_PALETTE)]
            fig.add_trace(go.Scatter(
                x=[MONTHS[n] for n,_ in months], y=vals, mode="lines+markers",
                name=value, line=dict(color=color,width=3,shape="linear"),
                marker=dict(size=7,color=color),
                customdata=[[_fmt(v)] for v in vals],
                hovertemplate=(f"<b>%{{x}}</b><br>{_label(schema,label_col)}: <b>{value}</b><br>"
                               f"{t('Valor')}: <b>%{{customdata[0]}}</b><extra></extra>")
            ))
        subtitle=t("Comparación mensual por {columna}", columna=_label(schema, label_col).lower())
    else:
        vals=[float(numeric_series(df[c]).sum()) for c in month_cols]
        fig.add_trace(go.Scatter(
            x=[MONTHS[n] for n,_ in months], y=vals, mode="lines+markers",
            name=t("Total"), line=dict(color=PRIMARY,width=3.5,shape="linear"),
            marker=dict(size=7,color="#FFFFFF",line=dict(width=2.5,color=PRIMARY)),
            fill="tozeroy",fillcolor="rgba(79,70,229,.10)",
            customdata=[[_fmt(v)] for v in vals],
            hovertemplate=f"<b>%{{x}}</b><br>{t('Valor')}: <b>%{{customdata[0]}}</b><extra></extra>"
        ))
        subtitle=t("Evolución mensual agregada")
    fig.update_xaxes(categoryorder="array",categoryarray=[MONTHS[n] for n,_ in months],title=None)
    fig.update_yaxes(tickformat="~s",title=None)
    fig.update_layout(showlegend=bool(label_col),legend=dict(orientation="h",y=1.03,x=0,font=dict(size=10)))
    return _base(fig,380,show_xgrid=False),subtitle


def _base(fig, height=350, show_xgrid=False):
    """Estilo común: limpio, aireado, jerarquía visual y hover consistente.
    El texto y la grilla se eligen según el tema activo (ver chart_text_color
    arriba); el fondo transparente y el hover (siempre blanco, siempre
    legible) no dependen del tema."""
    dark = _dark_mode()
    text_color = TEXT_DARK if dark else TEXT
    muted_color = MUTED_DARK if dark else MUTED
    xgrid_color = "rgba(230,233,239,.12)" if dark else "rgba(96,112,132,.12)"
    ygrid_color = GRID_DARK if dark else "rgba(96,112,132,.16)"
    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, Segoe UI, sans-serif", color=text_color, size=12),
        margin=dict(l=10, r=18, t=24, b=24), height=height,
        hoverlabel=dict(bgcolor="#FFFFFF", font=dict(color="#1A2233", size=12), bordercolor="#D7DCE6"),
        legend=dict(
            orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0,
            font=dict(size=10, color=muted_color), bgcolor="rgba(0,0,0,0)",
            itemclick="toggleothers", itemdoubleclick="toggle",
            tracegroupgap=8,
        ),
        hovermode="x unified",
        dragmode=False,
        colorway=CATEGORY_PALETTE,
        uniformtext=dict(minsize=9, mode="hide"),
    )
    fig.update_xaxes(
        showgrid=show_xgrid, gridcolor=xgrid_color, zeroline=False,
        showline=False, tickfont=dict(color=muted_color, size=10.5), ticks="",
        automargin=True,
        title_font=dict(color=muted_color, size=11),
    )
    fig.update_yaxes(
        showgrid=True, gridcolor=ygrid_color, gridwidth=1, zeroline=False,
        showline=False, tickfont=dict(color=muted_color, size=10.5), ticks="",
        automargin=True,
        title_font=dict(color=muted_color, size=11),
    )
    return fig


def realzar_barras(fig, referencia=None, referencia_texto="", horizontal=True, radio=7):
    """Acabado común de las barras del panel: redondeadas y con referencia.

    Dos cosas, y las dos son de lectura, no de adorno:

    - Esquinas redondeadas y etiqueta en negrita. Una barra cuadrada de
      color plano compite con la grilla; redondeada y con su cifra encima se
      lee primero la barra y después el eje, que es el orden correcto.
    - Una línea de referencia (la mediana, la meta, el cero). Sin ella, un
      ranking solo dice quién va primero; con ella dice quién está por
      encima y quién por debajo de lo normal, que es la pregunta que se
      hace en una reunión.

    Se aplica al final, sobre la figura ya construida, para que ninguna
    vista tenga que repetir estos ajustes ni se desincronicen entre sí.
    """
    fig.update_traces(selector=dict(type="bar"),
                      marker_cornerradius=radio,
                      textfont=dict(size=11.5, family="Inter, Segoe UI, sans-serif"))
    if referencia is not None and np.isfinite(referencia):
        linea = dict(line_width=1.3, line_dash="dot", line_color="#94A3B8")
        # En vertical, la etiqueta va por encima del área de dibujo: dentro se
        # montaba sobre la primera barra, que es justo la que más se mira.
        anotacion = dict(annotation_text=referencia_texto,
                         annotation_position="top right" if horizontal else "top left",
                         annotation_font=dict(size=10, color=MUTED),
                         **({"annotation_yanchor": "bottom"} if horizontal else {})) if referencia_texto else {}
        if horizontal:
            fig.add_vline(x=referencia, **linea, **anotacion)
        else:
            fig.add_hline(y=referencia, **linea, **anotacion)
    return fig


def _clean_label(value):
    return "Sin categoría" if pd.isna(value) or str(value).strip() == "" else str(value)


def _semantic_items(schema):
    return schema.get("semantic", {}).get("columns", [])


def _concept_for(schema, column):
    for x in _semantic_items(schema):
        if x.get("column") == column:
            return x.get("semantic_type", "unknown")
    return "unknown"


def _label(schema, column):
    """El nombre con el que se muestra una columna: el suyo, no el concepto.

    Antes devolvía el concepto del motor semántico ("Cantidad", "Ingresos"),
    así que un archivo con Altas, Altas Eje, Altas Totales y PORTA mostraba
    "Cantidad" en todos los gráficos y en la proyección, sin decir cuál era.
    Ahora hace lo mismo que las otras copias de `_label` del proyecto
    (core/executive, core/chart_explainer, ui/report_html): el nombre para
    mostrar del motor, o el encabezado del Excel. CONCEPT_LABELS se conserva
    para quien necesite el nombre del concepto.
    """
    for x in _semantic_items(schema):
        if x.get("column") == column:
            return str(x.get("display_name") or column)
    return str(column)


def _is_month_number(df, col):
    if col not in df.columns:
        return False
    s = pd.to_numeric(df[col], errors="coerce").dropna()
    if s.empty:
        return False
    name = str(col).lower()
    return ("mes" in name or "month" in name) and bool(((s >= 1) & (s <= 12)).mean() >= .95) and bool((s % 1 == 0).mean() >= .95)


def formato_globito(schema, metrica, calculo="Suma"):
    """Los conteos se leen completos y los demás indicadores en cifra corta."""
    if calculo == "Conteo" or metrica is None:
        return miles
    if _concept_for(schema, metrica) in {"quantity", "count"} and calculo not in {"Promedio", "Mediana"}:
        return miles
    return _fmt


def globito_px(fig, eje, formato=_fmt):
    """Prepara la cifra del eje en el globito generado por Plotly Express."""
    for traza in fig.data:
        traza.hovertext = [formato(v) for v in getattr(traza, eje)]
        traza.hovertemplate = traza.hovertemplate.replace("%{" + eje + "}", "%{hovertext}")


def _compact_number(v):
    try:
        v = float(v)
    except Exception:
        return str(v)
    a = abs(v)
    if a >= 1_000_000_000:
        return f"{v/1_000_000_000:.1f}" + t(" mil M")
    if a >= 1_000_000:
        return f"{v/1_000_000:.1f}M"
    if a >= 1_000:
        return f"{v/1_000:.1f}K"
    return miles(v)


# ── Ejes en español ───────────────────────────────────────────────────────
# Plotly escribe las cifras con prefijos del sistema internacional («1G»,
# «1.5G», «200k») y los meses en inglés («Jan 2025»): en un tablero para
# gerentes en Colombia, «G» no se lee y «B» se confunde con billones. No hay
# forma de pedirle a plotly otro idioma para eso, así que `en_espanol` le
# pone a cada eje sus marcas calculadas aquí, con el mismo formato corto del
# resto del panel. Se aplica al dibujar (ver ui/components/charts.chart_card)
# y solo toca los ejes que lo piden: los de cifras con formato «~s» y los de
# fecha con mes («%b»).
MESES_CORTOS = MESES_CORTOS_ES


def cifra_eje(v) -> str:
    """Una marca de eje: 0 · 250 mil · 1.5 M · 2 mil M (sin decimales sobrantes)."""
    v = float(v)
    a = abs(v)

    def _corto(x):
        texto = f"{x:.1f}"
        return texto[:-2] if texto.endswith(".0") else texto
    if a >= 1e9:
        return _corto(v / 1e9) + t(" mil M")
    if a >= 1e6:
        return _corto(v / 1e6) + t(" M")
    if a >= 1e3:
        return _corto(v / 1e3) + t(" mil")
    if a == 0:
        return "0"
    return _corto(v) if a >= 1 else f"{v:.2g}"


def _paso_redondo(tramo: float, marcas: int = 5):
    """Un paso de eje «redondo» (1, 2, 2.5 o 5 por potencia de 10) para unas `marcas` marcas."""
    import math
    if not tramo or not math.isfinite(tramo) or tramo <= 0:
        return None
    crudo = tramo / marcas
    magnitud = 10 ** math.floor(math.log10(crudo))
    for m in (1, 2, 2.5, 5, 10):
        if crudo <= m * magnitud:
            return m * magnitud
    return 10 * magnitud


def _numeros(valores) -> np.ndarray:
    try:
        x = np.asarray(valores, dtype=float)
    except (TypeError, ValueError):
        return np.array([])
    return x[np.isfinite(x)] if x.ndim == 1 else np.array([])


def _valores_en_eje(fig, letra: str, ref: str) -> tuple[np.ndarray, bool]:
    """Las cifras que se dibujan sobre el eje `ref` («y», «y2», «x»…) y si hay barras
    (las barras nacen en cero, así que el cero entra en el rango)."""
    apiladas = getattr(fig.layout, "barmode", None) in ("stack", "relative")
    sumas_pos, sumas_neg, sueltos, hay_barras = {}, {}, [], False
    for t in fig.data:
        if (getattr(t, f"{letra}axis", None) or letra) != ref:
            continue
        horizontal = getattr(t, "orientation", None) == "h"
        es_barra = t.type in ("bar", "waterfall")
        # En una barra horizontal las cifras van en x; en el resto, en y (o en x si es el eje pedido).
        if es_barra and ((letra == "x") != horizontal):
            continue
        vals = _numeros(getattr(t, letra, None))
        if not len(vals):
            continue
        if t.type == "waterfall":
            vals = np.cumsum(vals)
        # Un área rellena hasta el cero se dibuja desde el cero: el eje también.
        if es_barra or getattr(t, "fill", None) in ("tozeroy", "tozerox"):
            hay_barras = True
            if apiladas and t.type == "bar":
                otros = getattr(t, "y" if letra == "x" else "x", None)
                claves = list(otros) if otros is not None else list(range(len(vals)))
                for k, v in zip(claves, vals):
                    destino = sumas_pos if v >= 0 else sumas_neg
                    destino[k] = destino.get(k, 0.0) + v
                continue
        sueltos.extend(vals.tolist())
    todos = sueltos + list(sumas_pos.values()) + list(sumas_neg.values())
    return np.asarray(todos, dtype=float), hay_barras


def _eje_de_cifras(fig, nombre: str, eje) -> None:
    letra, ref = nombre[0], nombre[0] + nombre[5:]
    rango = getattr(eje, "range", None)
    if rango is not None and len(rango) == 2 and all(isinstance(r, (int, float)) for r in rango):
        lo, hi = float(min(rango)), float(max(rango))
    else:
        vals, barras = _valores_en_eje(fig, letra, ref)
        if not len(vals):
            return
        lo, hi = float(vals.min()), float(vals.max())
        if barras:
            lo, hi = min(lo, 0.0), max(hi, 0.0)
        holgura = (hi - lo) * 0.08 or abs(hi) * 0.1 or 1.0
        lo, hi = lo - (0 if (barras and lo == 0) else holgura), hi + holgura
    paso = _paso_redondo(hi - lo)
    if paso is None:
        return
    import math
    inicio = math.floor(lo / paso) * paso
    marcas = [inicio + i * paso for i in range(int((hi - inicio) / paso) + 2)]
    marcas = [0.0 if abs(m) < paso * 1e-9 else round(m, 10) for m in marcas]
    eje.update(tickmode="array", tickvals=marcas, ticktext=[cifra_eje(m) for m in marcas], tickformat=None)


def _fechas_en_eje(fig, letra: str, ref: str) -> pd.Series:
    fechas = []
    for t in fig.data:
        if (getattr(t, f"{letra}axis", None) or letra) != ref:
            continue
        vals = getattr(t, letra, None)
        if vals is None:
            continue
        f = pd.to_datetime(pd.Series(list(vals)), errors="coerce").dropna()
        fechas.extend(f.tolist())
    return pd.Series(fechas, dtype="datetime64[ns]")


def _eje_de_fechas(fig, nombre: str, eje, formato: str) -> None:
    letra, ref = nombre[0], nombre[0] + nombre[5:]
    f = _fechas_en_eje(fig, letra, ref)
    if f.empty:
        return
    lo, hi = f.min(), f.max()
    # «15 feb» sin año es ambiguo si el eje cubre más de un año: ahí se marca por mes.
    if "%d" in formato and (hi - lo).days <= 300:
        # Por día: unas 8 marcas repartidas, «12 mar».
        dias = max((hi - lo).days, 1)
        paso = max(1, round(dias / 7))
        marcas = list(pd.date_range(lo.normalize(), hi.normalize(), freq=f"{paso}D"))
        textos = [f"{mes_corto(m.month)} {m.day}" if idioma() == "en" else f"{m.day} {mes_corto(m.month)}"
                  for m in marcas]
    else:
        # Por mes: el primer día de cada mes, de a 1, 2, 3, 6 o 12 meses según cuántos haya. A lo sumo
        # ~8 marcas: con 12 «ene 2024» en un celular Plotly las ponía de pie, una encima de otra.
        meses = (hi.year - lo.year) * 12 + hi.month - lo.month + 1
        paso = next((p for p in (1, 2, 3, 6, 12) if meses / p <= 8), 12)
        inicio = pd.Timestamp(lo.year, lo.month, 1)
        marcas = list(pd.date_range(inicio, hi, freq=f"{paso}MS"))
        solo_anio = formato.strip() == "%Y"
        # El año solo en la primera marca y cuando cambia («ene<br>2025», luego «jul»): «ene 2024» en
        # cada marca no cabía de lado en un celular y Plotly las ponía de pie.
        textos, anio_previo = [], None
        for m in marcas:
            if solo_anio:
                textos.append(str(m.year))
            else:
                mes = mes_corto(m.month)
                textos.append(f"{mes}<br>{m.year}" if m.year != anio_previo else mes)
                anio_previo = m.year
    if marcas:
        eje.update(tickmode="array", tickvals=marcas, ticktext=textos, tickformat=None)


def en_espanol(fig):
    """Localiza las marcas de los ejes de cifras («~s») y de fechas con mes.

    Nunca rompe un gráfico: si algo no se puede leer, el eje queda como estaba."""
    if fig is None:
        return fig
    try:
        for nombre in [k for k in fig.layout.to_plotly_json() if k.startswith(("xaxis", "yaxis"))] or []:
            eje = getattr(fig.layout, nombre, None)
            if eje is None:
                continue
            formato = getattr(eje, "tickformat", None) or ""
            try:
                if formato == "~s":
                    _eje_de_cifras(fig, nombre, eje)
                elif "%b" in formato or (formato.strip() == "%Y" and getattr(eje, "type", None) == "date"):
                    _eje_de_fechas(fig, nombre, eje, formato)
            except Exception:
                continue
    except Exception:
        pass
    return fig


def _periodize(df, date_col, grain):
    x = df[[date_col]].copy()
    x[date_col] = pd.to_datetime(x[date_col], errors="coerce")
    x = x.dropna()
    if grain == "Día":
        x["_period"] = x[date_col].dt.floor("D")
    elif grain == "Semana":
        x["_period"] = x[date_col].dt.to_period("W").dt.start_time
    elif grain == "Trimestre":
        x["_period"] = x[date_col].dt.to_period("Q").dt.start_time
    elif grain == "Año":
        x["_period"] = x[date_col].dt.to_period("Y").dt.start_time
    else:
        x["_period"] = x[date_col].dt.to_period("M").dt.start_time
    return x


def metric_candidates(df, schema):
    raw = schema.get("semantic", {}).get("metrics") or schema.get("metrics", [])
    out = []
    dates = set(schema.get("dates", []))
    ids = set(schema.get("ids", []))
    for c in raw:
        if c not in df.columns or c in dates or c in ids or _is_month_number(df, c) or any(c == mc for _, mc in month_columns(df)):
            continue
        s = pd.to_numeric(df[c], errors="coerce")
        if s.notna().sum() == 0:
            continue
        unique = s.dropna().nunique()
        # Una columna de enteros con pocos valores distintos y sin concepto
        # conocido suele ser un CÓDIGO (zona 1..5, tipo 1..3), no una medida.
        # La señal de que es un código es que se REPITE: cinco zonas en
        # quinientas filas. Si casi cada fila trae un valor distinto, es una
        # medida con pocos registros, no una categoría.
        #
        # Antes bastaba `unique <= 12` + dtype entero, y eso dependía de por
        # dónde hubiera entrado el archivo: la misma medida llegaba como
        # float64 desde una hoja tipo informe (y pasaba el filtro) y como
        # entero desde una tabla normal (y lo bloqueaba). Al unificar los
        # tipos —para que las dos rutas entreguen el mismo esquema— esa
        # diferencia accidental desapareció y el filtro se tragaba la medida
        # de cualquier informe pequeño: sin métrica no hay gráficos ni KPIs.
        parece_codigo = unique <= 12 and len(s.dropna()) >= unique * 3
        if parece_codigo and pd.api.types.is_integer_dtype(s) and _concept_for(schema, c) in {"unknown", "id"}:
            continue
        out.append(c)
    priority = {"revenue": 0, "profit": 1, "quantity": 2, "price": 3, "cost": 4,
                "discount": 5, "tax": 6, "percentage": 7, "rating": 8, "age": 9}
    ordenadas = sorted(out, key=lambda c: priority.get(_concept_for(schema, c), 50))
    # La métrica que eligió el usuario va primero: todas las vistas toman la
    # primera de esta lista, y sin esto seguían analizando la de siempre.
    preferida = schema.get("metrica_preferida")
    if preferida in ordenadas:
        ordenadas = [preferida] + [c for c in ordenadas if c != preferida]
    return ordenadas


def dimension_candidates(df, schema):
    # Unión, no "o": las columnas que el motor semántico reconoce con
    # confianza van primero (mejor etiqueta), pero cualquier otra columna
    # categórica que no encaje en un concepto de negocio conocido (por
    # ejemplo, un nombre de columna ambiguo que no calzó con ningún
    # concepto) sigue apareciendo como filtro con su nombre original, en
    # vez de desaparecer silenciosamente del selector.
    semantic_dims = schema.get("semantic", {}).get("dimensions") or []
    fallback_dims = schema.get("categorical", [])
    dates = set(schema.get("dates", []))
    ids = set(schema.get("ids", []))
    out = []

    # Nombre completo es un campo analítico sintético creado por el detector
    # de esquema cuando el Excel separa Nombre/Apellido 1/Apellido 2.
    # El motor semántico puede no clasificar ese campo como dimensión, así que
    # debe entrar explícitamente en las dimensiones disponibles.
    full_name = (schema.get("full_name") or {}).get("column") if isinstance(schema.get("full_name"), dict) else None
    if full_name and full_name in df.columns:
        out.append(full_name)

    month_headers = {
        "enero","ene","january","jan","febrero","feb","february","marzo","mar","march",
        "abril","abr","april","mayo","may","junio","jun","june","julio","jul","july",
        "agosto","ago","august","aug","septiembre","setiembre","sep","sept","september",
        "octubre","oct","october","noviembre","nov","november","diciembre","dic","december","dec"
    }

    def _eligible(c):
        header_key = str(c).strip().lower().replace(".", "")
        return c in df.columns and c not in dates and c not in ids and c not in out and header_key not in month_headers

    for c in semantic_dims:
        if _eligible(c):
            out.append(c)
    for c in fallback_dims:
        if _eligible(c) and not pd.api.types.is_numeric_dtype(df[c]):
            out.append(c)
    return out



def adaptive_chart_specs(df, schema):
    """Return chart specs that are actually supported by the current sheet.

    The dashboard uses this to avoid leaving useful data without a visual just
    because a particular Excel has a different structure.
    """
    metrics = metric_candidates(df, schema)
    dims = dimension_candidates(df, schema)
    dates = [d for d in schema.get("dates", []) if d in df.columns]
    specs = []
    # La evolución solo si hay historia (core/universal_analysis.cobertura_temporal):
    # un corte de un solo mes la dibujaba como un punto suelto.
    if dates and metrics:
        from core.universal_analysis import cobertura_temporal
        cobertura = cobertura_temporal(df, schema, metrics[0])
        if cobertura["meses"] >= 2:
            specs.append((t("Evolución del indicador"), t("Cómo cambia el resultado en el tiempo"), "trend"))
            if len(metrics) >= 2:
                specs.append((t("Comparación de indicadores"), t("Dos métricas sobre el mismo periodo para ver brechas y evolución"), "multi_trend"))
        elif cobertura["dias"] >= 3:
            specs.append((t("Evolución día a día"), t("Cómo se movió el resultado dentro de {mes}", mes=cobertura["mes"]), "trend_dia"))
    if dims and metrics:
        specs.append((t("Distribución por categoría"), t("Dónde se concentra el resultado"), "donut"))
        specs.append((t("Ranking de resultados"), t("Qué categorías lideran y cuáles quedan atrás"), "ranking"))
    if len(metrics) >= 2:
        specs.append((t("Relación entre indicadores"), t("Si dos variables se mueven juntas o en sentidos opuestos"), "scatter"))
    if metrics:
        specs.append((t("Distribución de valores"), t("Cómo se reparten los valores"), "histogram"))
    return specs


def multi_trend(df, schema, metrics=None, grain="Mes", agg="Suma"):
    dates = [d for d in schema.get("dates", []) if d in df.columns]
    metrics = [m for m in (metrics or metric_candidates(df, schema)) if m in df.columns][:3]
    if not dates or len(metrics) < 2:
        return None
    d = dates[0]
    x = df[[d] + metrics].copy()
    x[d] = pd.to_datetime(x[d], errors="coerce")
    for m in metrics:
        x[m] = numeric_series(x[m])
    x = x.dropna(subset=[d])
    if x.empty:
        return None
    p = _periodize(x, d, grain)
    x = x.loc[p.index].copy(); x["_period"] = p["_period"]
    if agg == "Promedio":
        y = x.groupby("_period")[metrics].mean().reset_index()
    elif agg == "Máximo":
        y = x.groupby("_period")[metrics].max().reset_index()
    elif agg == "Mínimo":
        y = x.groupby("_period")[metrics].min().reset_index()
    else:
        y = x.groupby("_period")[metrics].sum().reset_index()
    fig = go.Figure()
    for i,m in enumerate(metrics):
        color = CATEGORY_PALETTE[i % len(CATEGORY_PALETTE)]
        formato = formato_globito(schema, m, agg)
        fig.add_trace(go.Scatter(x=y["_period"], y=y[m], mode="lines+markers", name=_label(schema,m),
                                 line=dict(color=color,width=2.8,shape="linear"), marker=dict(size=6,color=color),
                                 customdata=[[formato(v)] for v in y[m]],
                                 hovertemplate=(f"<b>%{{x|%b %Y}}</b><br>{_label(schema,m)}: "
                                                "<b>%{customdata[0]}</b><extra></extra>")))
    fig.update_xaxes(tickformat="%b %Y")
    fig.update_yaxes(tickformat="~s", title=None)
    return _base(fig, 370, show_xgrid=False)


def grouped_trend(df, schema, metric=None, dimension=None, grain="Mes", agg="Suma", top_n=6, selected_groups=None):
    """Evolución temporal desglosada por una dimensión categórica.

    Se usa cuando existe una fecha + una métrica + una dimensión con al menos
    dos categorías. La dimensión se limita a los principales grupos para que
    la lectura siga siendo clara; no se mezclan las categorías en una sola
    serie.
    """
    dates = [d for d in schema.get("dates", []) if d in df.columns]
    dims = dimension_candidates(df, schema)
    metrics = metric_candidates(df, schema)
    if not dates or not metrics or not dims:
        return None
    d = dates[0]
    m = metric or metrics[0]
    c = dimension if dimension in dims else dims[0]
    if any(x not in df.columns for x in [d, m, c]):
        return None

    x = df[[d, m, c]].copy()
    x[d] = pd.to_datetime(x[d], errors="coerce")
    x[m] = numeric_series(x[m])
    x[c] = x[c].map(_clean_label)
    x = x.dropna(subset=[d, m])
    if x.empty:
        return None

    # En la vista ejecutiva se eligen automáticamente los grupos más relevantes.
    # En la vista comparativa el usuario puede fijar exactamente qué categorías
    # quiere ver, evitando una gráfica saturada con decenas de líneas.
    if selected_groups:
        selected = {str(v) for v in selected_groups}
        x = x[x[c].astype(str).isin(selected)]
    else:
        if agg == "Promedio":
            totals = x.groupby(c)[m].mean().abs().sort_values(ascending=False)
        elif agg == "Máximo":
            totals = x.groupby(c)[m].max().abs().sort_values(ascending=False)
        elif agg == "Mínimo":
            totals = x.groupby(c)[m].min().abs().sort_values(ascending=False)
        else:
            totals = x.groupby(c)[m].sum().abs().sort_values(ascending=False)
        groups = list(totals.head(max(2, int(top_n))).index)
        x = x[x[c].isin(groups)]
    if x[c].nunique() < 2:
        return None

    p = _periodize(x, d, grain)
    x = x.loc[p.index].copy()
    x["_period"] = p["_period"]
    grouped = x.groupby(["_period", c], as_index=False)[m]
    if agg == "Promedio":
        y = grouped.mean()
    elif agg == "Máximo":
        y = grouped.max()
    elif agg == "Mínimo":
        y = grouped.min()
    else:
        y = grouped.sum()
    if y.empty:
        return None

    fig = go.Figure()
    labels = list(y[c].drop_duplicates())
    formato = formato_globito(schema, m, agg)
    for i, group in enumerate(labels):
        z = y[y[c] == group].sort_values("_period")
        color = CATEGORY_PALETTE[i % len(CATEGORY_PALETTE)]
        fig.add_trace(go.Scatter(
            x=z["_period"], y=z[m], mode="lines+markers", name=str(group),
            line=dict(color=color, width=3.0, shape="linear"),
            marker=dict(size=6, color=color, line=dict(width=1.5, color="#FFFFFF")),
            connectgaps=False,
            customdata=[[formato(v)] for v in z[m]],
            hovertemplate=(f"<b>%{{x|%b %Y}}</b><br>{_label(schema,c)}: "
                           f"<b>%{{fullData.name}}</b><br>{_label(schema,m)}: "
                           "<b>%{customdata[0]}</b><extra></extra>"),
        ))

    fig.update_xaxes(tickformat="%b %Y" if grain != "Año" else "%Y")
    fig.update_yaxes(tickformat="~s", title=None)
    fig.update_layout(
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0,
                    font=dict(size=10, color=MUTED), bgcolor="rgba(0,0,0,0)"),
    )
    return _base(fig, 390, show_xgrid=False)

def trend(df, schema, metric=None, grain="Mes", agg="Suma", comparison=False):
    dates = schema.get("dates", [])
    metrics = metric_candidates(df, schema)
    if not dates or not metrics:
        return None
    d, m = dates[0], metric or metrics[0]
    if d not in df.columns or m not in df.columns:
        return None
    x = df[[d, m]].copy()
    x[d] = pd.to_datetime(x[d], errors="coerce")
    x[m] = numeric_series(x[m])
    x = x.dropna()
    if x.empty:
        return None
    p = _periodize(x, d, grain)
    x = x.loc[p.index].copy()
    x["_period"] = p["_period"]
    if agg == "Promedio":
        y = x.groupby("_period")[m].mean().reset_index(name="_value")
    elif agg == "Máximo":
        y = x.groupby("_period")[m].max().reset_index(name="_value")
    elif agg == "Mínimo":
        y = x.groupby("_period")[m].min().reset_index(name="_value")
    else:
        y = x.groupby("_period")[m].sum().reset_index(name="_value")
    if y.empty:
        return None
    y = y.sort_values("_period")
    formato = formato_globito(schema, m, agg)
    fig = go.Figure()
    # Halo suave detrás del punto más reciente — el mismo lenguaje de
    # "resplandor" que ya tienen las tarjetas/botones/pestañas del resto
    # del rediseño, aplicado al gráfico más usado de toda la app. Es una
    # traza aparte, puramente decorativa (sin hover, fuera de la leyenda):
    # no toca el color, los datos ni el hover de la línea real de abajo.
    last_row = y.iloc[-1]
    fig.add_trace(go.Scatter(
        x=[last_row["_period"]], y=[last_row["_value"]], mode="markers",
        marker=dict(size=26, color=PRIMARY, opacity=0.16),
        showlegend=False, hoverinfo="skip",
    ))
    fig.add_trace(go.Scatter(
        x=y["_period"], y=y["_value"], mode="lines+markers", name=_label(schema, m),
        line=dict(color=PRIMARY, width=3.5, shape="linear"),
        marker=dict(size=7, color="#FFFFFF", line=dict(width=2.5, color=PRIMARY)),
        fill="tozeroy", fillcolor="rgba(79,70,229,0.10)",
        customdata=[[formato(v)] for v in y["_value"]],
        hovertemplate="<b>%{x|" + ("%d %b %Y" if grain in {"Día", "Semana"} else "%Y" if grain == "Año" else "%b %Y")
                      + "}</b><br>" + _label(schema, m) + ": <b>%{customdata[0]}</b><extra></extra>",
    ))
    if len(y) >= 2:
        last = y.iloc[-1]
        prev = y.iloc[-2]["_value"]
        delta = ((last["_value"] - prev) / abs(prev) * 100) if prev else np.nan
        if pd.notna(delta):
            color = GREEN if delta >= 0 else RED
            sign = "+" if delta >= 0 else ""
            fig.add_annotation(
                x=last["_period"], y=last["_value"], text=f"{sign}{delta:.1f}%",
                showarrow=True, arrowhead=2, ax=34, ay=-35,
                bgcolor="#FFFFFF", bordercolor=color, borderwidth=1,
                font=dict(color=color, size=11),
            )
    if comparison and len(y) >= 4:
        prev = y["_value"].shift(1)
        delta = ((y["_value"] - prev) / prev.abs().replace(0, np.nan) * 100)
        colors = [GREEN if v >= 0 else RED for v in delta.fillna(0)]
        fig.add_trace(go.Scatter(
            x=y["_period"], y=y["_value"], mode="markers", name=t("Cambio del periodo"),
            marker=dict(size=10, color=colors, line=dict(width=1, color="#FFFFFF")),
            customdata=delta.fillna(0),
            hovertemplate="Cambio: <b>%{customdata:.1f}%</b><extra></extra>",
        ))
    if grain == "Año":
        fig.update_xaxes(tickformat="%Y")
    elif grain in {"Trimestre", "Semana", "Día"}:
        fig.update_xaxes(tickformat="%b %Y" if grain == "Trimestre" else "%d %b")
    else:
        fig.update_xaxes(tickformat="%b %Y")
    fig.update_yaxes(tickformat="~s", title=None)
    return _base(fig, 360, show_xgrid=False)


def ranking(df, schema, metric=None, dimension=None, top_n=10, agg="Suma"):
    dims = dimension_candidates(df, schema)
    metrics = metric_candidates(df, schema)
    if not dims or not metrics:
        return None
    c, m = dimension or dims[0], metric or metrics[0]
    if c not in df.columns or m not in df.columns:
        return None
    x = df[[c, m]].copy()
    x[m] = numeric_series(x[m])
    x = x.dropna(subset=[m])
    if x.empty:
        return None
    x[c] = x[c].map(_clean_label)
    grouped = x.groupby(c, as_index=False)[m]
    if agg == "Promedio":
        x = grouped.mean()
    elif agg == "Máximo":
        x = grouped.max()
    elif agg == "Mínimo":
        x = grouped.min()
    else:
        x = grouped.sum()
    x = x.sort_values(m, ascending=False).head(int(top_n)).sort_values(m, ascending=True)
    # Un solo color: es una sola serie y el largo de la barra ya dice el
    # orden. Antes iba el primero en el rojo de marca, el último en coral y el
    # resto en verde: el líder parecía una alarma y el color repetía, con
    # otro código, lo que ya decía la barra. La referencia es la mediana.
    colors = [PRIMARY] * len(x)
    formato = formato_globito(schema, m, agg)
    fig = go.Figure(go.Bar(
        x=x[m], y=x[c], orientation="h", marker=dict(color=colors, line=dict(width=0)),
        text=[_compact_number(v) for v in x[m]], textposition="outside", cliponaxis=False,
        # Qué columna y qué valor representa cada barra, para que al hacer
        # clic se puedan mostrar sus registros sin adivinarlo del rótulo
        # (que puede venir acortado). Ver ui/components/charts.chart_card.
        customdata=[[c, str(v), formato(valor)] for v, valor in zip(x[c], x[m])],
        hovertemplate=("<b>%{y}</b><br>" + _label(schema, m) + ": <b>%{customdata[2]}</b><br>"
                       + "<i>" + t("Clic para ver los registros") + "</i><extra></extra>"),
    ))
    fig.update_layout(showlegend=False, xaxis_title=None, yaxis_title=None, bargap=.26, uniformtext_minsize=9, uniformtext_mode="hide")
    # Aire a la derecha para la cifra escrita al final de la barra (se cortaba: «4.»).
    tope = float(x[m].max()) if len(x) else 0.0
    fig.update_xaxes(tickformat="~s", **({"range": [0, tope * 1.32]} if tope > 0 and float(x[m].min()) >= 0 else {}))
    fig = _base(fig, max(330, 34 * len(x) + 100), show_xgrid=True)
    # La mediana como referencia: convierte el ranking en una lectura de
    # "quién está por encima y quién por debajo de lo normal", que es lo que
    # se pregunta en una reunión, en vez de solo quién va primero.
    mediana = float(x[m].median()) if len(x) >= 3 else None
    return realzar_barras(fig, referencia=mediana,
                          referencia_texto=f"mediana {_compact_number(mediana)}" if mediana is not None else "")


def heatmap(df, schema, metric=None, dimension=None, grain="Mes", agg="Suma", top_n=15):
    """Mapa de calor · dimensión × periodo, coloreado por una métrica — para
    ver de un vistazo dónde se concentra el valor, igual que un mapa de
    calor de Excel (fila = categoría, columna = mes, color = intensidad).

    Generalización de un patrón que ya existía, pero enterrado dentro de
    `ui/dashboard.py::_individual_trend` (solo para las categorías elegidas
    a mano en "Comparar personas"): esta versión no depende de una
    selección previa — agrupa por la dimensión completa y se queda con las
    `top_n` categorías de mayor valor, como ya hace `ranking()`.
    """
    dates = schema.get("dates", [])
    dims = dimension_candidates(df, schema)
    metrics = metric_candidates(df, schema)
    if not dates or not dims or not metrics:
        return None
    d, c, m = dates[0], dimension or dims[0], metric or metrics[0]
    if d not in df.columns or c not in df.columns or m not in df.columns:
        return None
    x = df[[d, c, m]].copy()
    x[m] = numeric_series(x[m])
    x = x.dropna(subset=[m])
    if x.empty:
        return None
    p = _periodize(x, d, grain)
    x = x.loc[p.index].copy()
    x["_period"] = p["_period"]
    x[c] = x[c].map(_clean_label)

    # Se queda con las top_n categorías de mayor valor total, igual criterio
    # que ranking() — un mapa de calor con 200 filas es ilegible, no útil.
    totals = x.groupby(c)[m].sum().sort_values(ascending=False)
    top_categories = totals.head(int(top_n)).index.tolist()
    x = x[x[c].isin(top_categories)]
    if x.empty:
        return None

    reducer = "mean" if agg == "Promedio" else "max" if agg == "Máximo" else "min" if agg == "Mínimo" else "sum"
    grouped = x.groupby(["_period", c])[m].agg(reducer).reset_index()
    pivot = grouped.pivot(index="_period", columns=c, values=m).reindex(columns=top_categories)
    if pivot.empty:
        return None

    formato = formato_globito(schema, m, agg)
    dark = _dark_mode()
    # Misma rampa de marca (claro→marca→oscuro) que ya usaba el heatmap de
    # "Comparar personas" — en Oscuro se invierte el extremo claro para que
    # "poco valor" no se confunda con "fondo de la tarjeta".
    colorscale = (
        [[0, "#1E1B4B"], [0.5, "#818CF8"], [1, "#E0E7FF"]] if dark
        else [[0, "#EEF2FF"], [0.5, "#6366F1"], [1, "#1E1B4B"]]
    )
    fig = go.Figure(go.Heatmap(
        z=pivot.values, x=pivot.columns.tolist(), y=pivot.index,
        colorscale=colorscale,
        colorbar=dict(title=_label(schema, m), tickfont=dict(color=chart_muted_color())),
        hovertext=[[formato(v) for v in fila] for fila in pivot.values],
        hovertemplate=("<b>%{y|%b %Y}</b><br>%{x}<br>" + _label(schema, m)
                       + ": <b>%{hovertext}</b><extra></extra>"),
    ))
    fig.update_xaxes(title=_label(schema, c), tickangle=-30, showgrid=False)
    fig.update_yaxes(title=t("Periodo"), tickformat="%b %Y", showgrid=False)
    return _base(fig, max(360, 30 * len(pivot) + 130), show_xgrid=False)


def donut(df, schema, metric=None, dimension=None, top_n=6):
    """Participación adaptativa: evita donas ilegibles cuando hay muchas categorías.

    Regla visual:
    - máximo 6 segmentos visibles + Resto;
    - si Resto domina claramente, se cambia a barras horizontales para que la
      participación siga siendo interpretable y no termine en etiquetas apiladas;
    - la dona no imprime porcentajes sobre cada segmento: la cifra se consulta
      en hover y la leyenda queda limpia.
    """
    dims = dimension_candidates(df, schema)
    metrics = metric_candidates(df, schema)
    if not dims or not metrics:
        return None
    c, m = dimension or dims[0], metric or metrics[0]
    x = df[[c, m]].copy()
    x[m] = numeric_series(x[m])
    x = x.dropna(subset=[m])
    if x.empty:
        return None
    x[c] = x[c].map(_clean_label)
    x = x.groupby(c, as_index=False)[m].sum().sort_values(m, ascending=False)
    x = x[x[m].abs() > 0].copy()
    if x.empty:
        return None

    total = float(x[m].sum())
    if total == 0:
        return None

    # Una dona con 10-20 nombres produce leyendas partidas y textos que se
    # pisan. La visualización ejecutiva muestra solo los principales.
    visible_n = min(6, max(3, int(top_n)))
    hay_resto = len(x) > visible_n
    if hay_resto:
        other = float(x.iloc[visible_n:][m].sum())
        x = pd.concat([
            x.iloc[:visible_n],
            pd.DataFrame({c: ["Resto"], m: [other]})
        ], ignore_index=True)

    x["pct"] = x[m] / total * 100
    formato = formato_globito(schema, m)

    # Si la categoría agrupada domina, una dona deja de comunicar bien la
    # distribución. En ese caso, las barras responden mejor a "quién pesa más".
    rest_pct = float(x.loc[x[c].eq("Resto"), "pct"].iloc[0]) if (x[c] == "Resto").any() else 0.0
    if rest_pct >= 80 and len(x) > 2:
        # Incluimos explícitamente "Resto": ocultarlo haría parecer que los
        # pocos segmentos visibles representan todo el universo.
        bar = x.copy().sort_values(m, ascending=True)
        bar["pct"] = bar[m] / total * 100
        colors = [
            ("#98A2B3" if str(label) == "Resto" else CATEGORY_PALETTE[i % len(CATEGORY_PALETTE)])
            for i, label in enumerate(bar[c])
        ]
        etiquetas = [t("Resto") if hay_resto and i == visible_n else nombre for i, nombre in bar[c].items()]
        fig = go.Figure(go.Bar(
            x=bar[m], y=etiquetas, orientation="h",
            marker=dict(color=colors, line=dict(width=0)),
            text=[f"{p:.1f}%" for p in bar["pct"]],
            textposition="outside", cliponaxis=False,
            customdata=[[p, formato(v)] for p, v in zip(bar["pct"], bar[m])],
            hovertemplate=(
                "<b>%{y}</b><br>" + t("Valor:") + " <b>%{customdata[1]}</b><br>"
                + t("Participación:") + " <b>%{customdata[0]:.1f}%</b><extra></extra>"
            ),
        ))
        fig.update_layout(
            showlegend=False,
            xaxis_title=None,
            yaxis_title=None,
            bargap=.28,
            margin=dict(l=10, r=60, t=24, b=24),
        )
        fig.update_xaxes(tickformat="~s")
        return _base(fig, max(300, 48 * len(bar) + 95), show_xgrid=True)

    labels = x[c].astype(str).tolist()
    if hay_resto:
        labels[-1] = t("Resto")
    # La leyenda lleva el porcentaje para que el gráfico no tenga números
    # flotando encima de la dona.
    legend_labels = [f"{label} · {pct:.1f}%" for label, pct in zip(labels, x["pct"])]
    custom = [[label, v, p, formato(v)] for label, v, p in zip(labels, x[m], x["pct"])]
    fig = go.Figure(go.Pie(
        labels=legend_labels,
        values=x[m],
        hole=0.70,
        marker=dict(
            colors=CATEGORY_PALETTE[:len(x)],
            line=dict(color="#FFFFFF", width=2),
        ),
        textinfo="none",
        customdata=custom,
        hovertemplate=(
            "<b>%{customdata[0]}</b><br>"
            + t("Valor:") + " %{customdata[3]}<br>"
            + t("Participación:") + " <b>%{customdata[2]:.1f}%</b><extra></extra>"
        ),
        sort=False,
    ))
    fig.add_annotation(
        text=f"<b>{_compact_number(total)}</b><br>"
             f"<span style='font-size:11px;color:{chart_muted_color()}'>{t('Total')}</span>",
        x=.5, y=.5, showarrow=False,
        font=dict(size=18, color=chart_text_color()),
    )
    fig.update_layout(
        showlegend=True,
        legend=dict(
            orientation="h",
            x=.5, y=-.03, xanchor="center", yanchor="top",
            font=dict(size=10, color=MUTED),
            bgcolor="rgba(0,0,0,0)",
            itemclick="toggleothers",
            itemdoubleclick="toggle",
            tracegroupgap=5,
        ),
        margin=dict(l=10, r=10, t=18, b=70),
    )
    return _base(fig, 410)

def concentracion(df, schema, metric=None, dimension=None, max_nombres=15):
    """Cuánto del total suman los primeros: «3 de 11 hacen el 80%».

    Es el gráfico que reemplaza a la evolución cuando el archivo es un solo
    corte (una fecha o un mes): sin historia no se puede decir si algo
    mejora, pero sí cuánto depende el resultado de unos pocos, que es lo que
    decide dónde poner la atención. Curva acumulada de mayor a menor, con la
    línea del 80% y cuántos hacen falta para llegar a ella.

    Solo para métricas que se suman y sin valores negativos (con negativos el
    acumulado sube y baja y deja de leerse como "parte del total"). None si
    hay menos de tres grupos.
    """
    dims = dimension_candidates(df, schema)
    metrics = metric_candidates(df, schema)
    if not dims or not metrics:
        return None
    c, m = dimension or dims[0], metric or metrics[0]
    if c not in df.columns or m not in df.columns:
        return None
    x = df[[c, m]].copy()
    x[m] = numeric_series(x[m])
    x = x.dropna(subset=[m])
    if x.empty or (x[m] < 0).any():
        return None
    x[c] = x[c].map(_clean_label)
    totales = x.groupby(c)[m].sum().sort_values(ascending=False)
    totales = totales[totales > 0]
    total = float(totales.sum())
    n = len(totales)
    if n < 3 or total <= 0:
        return None
    acumulado = totales.cumsum() / total * 100
    posicion = list(range(1, n + 1))
    hacen_80 = int((acumulado.to_numpy() >= 80).argmax()) + 1
    # Con pocos elementos el eje lleva sus nombres; con muchos, la posición
    # (los nombres no caben y el dato que importa es "cuántos").
    con_nombres = n <= max_nombres
    eje_x = list(totales.index) if con_nombres else posicion
    texto = [t("Los {n} primeros (hasta {nombre}) suman {pct}% del total", n=k, nombre=nombre, pct=f"{v:.0f}") if k > 1
             else t("{nombre} solo suma {pct}% del total", nombre=nombre, pct=f"{v:.0f}")
             for k, (nombre, v) in zip(posicion, acumulado.items())]
    fig = go.Figure(go.Scatter(
        x=eje_x, y=acumulado.to_numpy(), mode="lines+markers",
        line=dict(color=PRIMARY, width=3), marker=dict(size=8, color="#FFFFFF", line=dict(width=2.5, color=PRIMARY)),
        fill="tozeroy", fillcolor="rgba(79,70,229,0.08)", text=texto,
        hovertemplate="%{text}<extra></extra>",
    ))
    fig.add_hline(y=80, line=dict(color=MUTED, width=1.5, dash="dot"))
    punto = eje_x[hacen_80 - 1]
    fig.add_annotation(
        x=punto, y=float(acumulado.iloc[hacen_80 - 1]),
        text=t("<b>{n} de {total}</b> hacen el 80%", n=hacen_80, total=n), showarrow=True, arrowhead=2, ax=40, ay=-34,
        bgcolor="#FFFFFF", bordercolor=PRIMARY, borderwidth=1, font=dict(color=TEXT, size=11),
    )
    fig.update_yaxes(range=[0, 105], ticksuffix="%", title=None)
    # Medio paso de aire a cada lado: si no, el primer y el último punto
    # quedan cortados contra el borde del gráfico.
    fig.update_xaxes(title=None if con_nombres else t("{columna} (de mayor a menor)", columna=_label(schema, c)),
                     tickangle=-35 if con_nombres and n > 6 else 0,
                     range=[-0.5, n - 0.5] if con_nombres else [0.5, n + 0.5])
    fig.update_layout(showlegend=False)
    return _base(fig, 360, show_xgrid=False)


def histogram(df, schema, metric=None, bins=24):
    metrics = metric_candidates(df, schema)
    if not metrics:
        return None
    m = metric or metrics[0]
    x = numeric_series(df[m]).dropna()
    if x.empty:
        return None
    frecuencias, bordes = np.histogram(x.to_numpy(dtype="float64"), bins=int(bins))
    fig = go.Figure(go.Bar(x=(bordes[1:] + bordes[:-1]) / 2, y=frecuencias))
    fig.update_traces(
        marker_color=PRIMARY, marker_line_color="#FFFFFF", marker_line_width=.7,
        customdata=[[_fmt(v), miles(n)] for v, n in zip(fig.data[0].x, frecuencias)],
        hovertemplate=(t("Intervalo:") + " %{customdata[0]}<br><b>%{customdata[1]}</b> "
                       + t("registros") + "<extra></extra>"),
    )
    fig.update_layout(showlegend=False, xaxis_title=_label(schema, m), yaxis_title=t("Registros"),
                      bargap=.10, uniformtext_minsize=9, uniformtext_mode="hide")
    return _base(fig, 350, show_xgrid=False)


_CUMPLIMIENTO_RE = re.compile(r"cumpl|%|porc|avance|logro|meta"
    + "|" + palabras_ingles(f"{CUMPLIMIENTO_INGLES}|{META_INGLES}"), re.I)


def _es_cumplimiento(schema, columna, serie) -> bool:
    """¿Esta métrica es un cumplimiento, donde 100 significa "llegó"?

    Se exige que lo diga el nombre o el tipo semántico Y que los valores lo
    respalden: una columna llamada "% Participación" con valores de 0 a 5 no
    es un cumplimiento contra meta, y partirla en "menos de 80 / 100 o más"
    no diría nada. Con la mediana cerca de 100 y el grueso de los datos en
    un rango razonable, sí lo es.
    """
    if not (_CUMPLIMIENTO_RE.search(str(columna)) or _concept_for(schema, columna) == "percentage"):
        return False
    s = serie.dropna()
    if len(s) < 5:
        return False
    mediana = float(s.median())
    return 40 <= mediana <= 250 and float(((s >= 0) & (s <= 400)).mean()) >= 0.9


def _rangos_de_cumplimiento(serie):
    """Los cuatro grupos con los que se habla de un cumplimiento en una
    reunión: quién no llegó, quién se quedó cerca, quién cumplió y quién se
    pasó. El corte en 100 no es estadístico, es la meta."""
    cortes = [(-float("inf"), 80, t("Por debajo de 80%"), RED),
              (80, 100, t("Entre 80% y 99%"), AMBER),
              (100, 120, t("Cumplió: 100% a 119%"), GREEN),
              (120, float("inf"), t("Superó: 120% o más"), "#0F7A4E")]
    # Cada grupo lleva sus límites además de su cuenta: son los que necesita
    # el clic para filtrar los registros de esa barra.
    return [(etiqueta, color, int(((serie >= bajo) & (serie < alto)).sum()), bajo, alto)
            for bajo, alto, etiqueta, color in cortes]


def _rangos_por_tamano(serie):
    """Cuatro grupos de igual número de registros (cuartiles), etiquetados
    con sus cifras reales.

    Se usan cuartiles y no anchos iguales porque con anchos iguales un solo
    valor extremo deja tres grupos vacíos y uno con todo — que es justo lo
    que hacía ilegible el histograma. Con cuartiles, cada grupo tiene
    aproximadamente la misma cantidad de registros y lo que se compara es el
    RANGO de cada uno, que es la información útil.
    """
    cortes = [float(serie.quantile(q)) for q in (0, .25, .5, .75, 1)]
    # Valores muy repetidos pueden dar cortes iguales: se quitan los
    # duplicados para no dibujar grupos imposibles ("de 5 a 5").
    unicos = sorted(set(round(c, 6) for c in cortes))
    if len(unicos) < 3:
        return None
    nombres = [t("Los más bajos"), t("Bajos-medios"), t("Medios-altos"), t("Los más altos")]
    grupos, colores = [], [PRIMARY, "#818CF8", "#A5B4FC", "#C7D2FE"]
    for i in range(len(unicos) - 1):
        bajo, alto = unicos[i], unicos[i + 1]
        ultimo = i == len(unicos) - 2
        dentro = (serie >= bajo) & ((serie <= alto) if ultimo else (serie < alto))
        etiqueta = f"{nombres[i] if i < len(nombres) else t('Grupo')}: {_fmt_num(bajo)} a {_fmt_num(alto)}"
        # El último grupo incluye su límite superior; los demás no. Se guarda
        # esa diferencia para que el clic seleccione exactamente las mismas
        # filas que contó la barra.
        grupos.append((etiqueta, colores[i % len(colores)], int(dentro.sum()),
                       bajo, alto if not ultimo else float("inf")))
    return grupos


def _fmt_num(v) -> str:
    v = float(v)
    a = abs(v)
    if a >= 1_000_000:
        return f"{v/1_000_000:.1f}M"
    if a >= 1_000:
        return f"{v/1_000:.1f}K"
    if a >= 10 or float(v).is_integer():
        return miles(v)
    return f"{v:.1f}"


def rangos(df, schema, metric=None):
    """Cuántos registros hay en cada rango, en barras con nombre.

    Reemplaza al histograma en el análisis automático. El histograma es
    correcto pero no se entiende sin saber leerlo: pide interpretar una
    forma ("¿está sesgada a la derecha?") y sus intervalos los elige el
    algoritmo, así que salen cosas como "100 - 109" que no significan nada
    para quien dirige. La pregunta real en una reunión no es qué forma tiene
    la distribución, sino CUÁNTOS hay en cada grupo y si eso está bien.

    Por eso aquí cada barra es un grupo con nombre en español, su cantidad y
    su porcentaje del total, y el color dice si el grupo es bueno o malo
    cuando eso se puede saber. Se lee sin explicación previa.

    Dos formas de agrupar, según lo que sea la métrica:

    - Un cumplimiento (donde 100 es la meta): los grupos son los de la
      conversación real — no llegó / cerca / cumplió / superó.
    - Cualquier otra métrica: cuatro grupos de igual número de registros,
      etiquetados con sus cifras reales ("Los más bajos: 0 a 1.2K").
    """
    metrics = metric_candidates(df, schema)
    if not metrics:
        return None
    m = metric or metrics[0]
    serie = numeric_series(df[m]).dropna()
    if serie.empty or serie.nunique() < 2:
        return None

    es_cumplimiento = _es_cumplimiento(schema, m, serie)
    grupos = _rangos_de_cumplimiento(serie) if es_cumplimiento else _rangos_por_tamano(serie)
    if not grupos:
        return None
    grupos = [g for g in grupos if g[2] > 0]
    if len(grupos) < 2:
        return None

    total = int(sum(g[2] for g in grupos))
    etiquetas = [g[0] for g in grupos]
    colores = [g[1] for g in grupos]
    valores = [g[2] for g in grupos]
    textos = [f"<b>{miles(v)}</b>  ({v/total*100:.0f}%)" for v in valores]

    # `customdata` lleva los límites de cada grupo (y el nombre de la métrica)
    # para que, al hacer clic en una barra, se sepa exactamente qué registros
    # mostrar sin tener que volver a deducirlo del rótulo. Ver
    # `ui/components/charts.chart_card(detalle=...)`.
    # Se incluye el rótulo EXACTO de la barra para que el detalle se titule
    # igual que lo que la persona acaba de leer: si la barra dice «Entre 80%
    # y 99%» y el detalle dijera «entre 80 y 100», la cifra deja de dar
    # confianza aunque sea la misma.
    datos_clic = [[m, g[3], g[4], g[0], miles(g[2])] for g in grupos]
    fig = go.Figure(go.Bar(
        x=valores, y=etiquetas, orientation="h",
        marker=dict(color=colores, line=dict(width=0)),
        text=textos, textposition="outside", cliponaxis=False,
        customdata=datos_clic,
        hovertemplate=("<b>%{y}</b><br>%{customdata[4]} " + t("registros") + "<br><i>"
                       + t("Clic para ver cuáles son") + "</i><extra></extra>"),
    ))
    # El orden de los grupos es el que tiene sentido leer (de peor a mejor, o
    # de menor a mayor), no el de sus cantidades: aquí no se compite por
    # tamaño, se describe una escala. Plotly dibuja la primera categoría
    # abajo, así que se invierte para que se lea de arriba hacia abajo.
    fig.update_yaxes(categoryorder="array", categoryarray=etiquetas[::-1])
    fig.update_layout(
        showlegend=False, bargap=.35,
        xaxis_title=t("Cantidad de registros"), yaxis_title=None,
        margin=dict(l=8, r=64, t=8, b=8),
    )
    fig.update_xaxes(range=[0, max(valores) * 1.18])
    fig = _base(fig, 330, show_xgrid=True)
    # `_base` deja el hover en "x unified" y un tamaño mínimo de texto que
    # esconde etiquetas: las dos cosas están pensadas para barras verticales
    # y series temporales. En barras horizontales, "x unified" agrupa por
    # cantidad (junta grupos que casualmente tengan el mismo número) y el
    # mínimo oculta justo la cifra que se quiere leer.
    fig.update_layout(hovermode="closest", uniformtext=dict(minsize=1, mode="show"))
    return fig


def cascada(change, max_factores: int = 5):
    """De dónde salió la subida o la caída, paso a paso.

    Toma `dashboard["change_analysis"]` (lo calcula
    `core/executive.explain_change`) y lo dibuja como cascada: se parte del
    valor del periodo anterior, se van sumando y restando los segmentos que
    más movieron la aguja, y se llega al valor actual.

    Por qué esta forma y no las tarjetas de texto que había: las tarjetas
    dicen "R4 bajó 851" una al lado de otra, y quien lee tiene que sumar
    mentalmente para saber si eso explica la caída o si había algo que la
    compensaba. La cascada lo enseña: se ve de una vez quién empuja hacia
    abajo, quién hacia arriba y cuánto queda sin explicar.

    **Solo se dibuja cuando los segmentos SUMAN el total** (`additive`), es
    decir en métricas como ingresos o unidades. En un promedio o un
    porcentaje, la media de las partes no es la media del todo: una cascada
    ahí estaría afirmando una aritmética que no se cumple, así que se
    devuelve None y la vista muestra su lectura en texto.
    """
    if not change or not change.get("additive") or not change.get("factors"):
        return None
    antes, despues = float(change.get("before", 0)), float(change.get("after", 0))
    factores = sorted(change["factors"], key=lambda f: abs(f.get("delta", 0)), reverse=True)[:max_factores]
    if not factores:
        return None

    etiquetas = [str(change.get("period_before") or t("Antes"))[:7]]
    medidas = ["absolute"]
    valores = [antes]
    for f in factores:
        etiquetas.append(str(f.get("label", "—"))[:22])
        medidas.append("relative")
        valores.append(float(f.get("delta", 0)))

    # Lo que no explican los segmentos mostrados: el resto de los segmentos,
    # los que no tienen categoría, los que se compensan entre sí. Sin esta
    # barra la cascada no cerraría en el valor real y el gráfico estaría
    # mintiendo por omisión.
    resto = float(change.get("delta", 0)) - sum(float(f.get("delta", 0)) for f in factores)
    if abs(resto) > abs(float(change.get("delta", 0)) or 1) * 0.005:
        etiquetas.append(t("Resto"))
        medidas.append("relative")
        valores.append(resto)

    etiquetas.append(str(change.get("period_after") or t("Ahora"))[:7])
    medidas.append("total")  # idioma: no
    valores.append(despues)

    fig = go.Figure(go.Waterfall(
        orientation="v", measure=medidas, x=etiquetas, y=valores,
        text=[_compact_number(v) for v in valores],
        textposition="outside", cliponaxis=False,
        connector=dict(line=dict(color="rgba(120,130,150,.45)", width=1)),
        increasing=dict(marker=dict(color=GREEN)),
        decreasing=dict(marker=dict(color=MALO)),
        totals=dict(marker=dict(color="#64748B")),
        hovertemplate="<b>%{x}</b><br>%{text}<extra></extra>",
    ))
    fig.update_layout(showlegend=False, xaxis_title=None,
                      yaxis_title=change.get("metric_label") or None, bargap=.30)
    fig.update_yaxes(tickformat="~s")
    fig = _base(fig, 360, show_xgrid=False)
    # Hover por barra: "x unified" agruparía barras distintas con el mismo
    # valor, que en una cascada es justo lo que confunde.
    fig.update_layout(hovermode="closest", uniformtext=dict(minsize=1, mode="show"))
    return fig


MAX_PUNTOS_DISPERSION = 2500   # más registros que esto se agrupan en celdas


def scatter(df, schema, x_metric=None, y_metric=None):
    metrics = metric_candidates(df, schema)
    if len(metrics) < 2:
        return None
    a, b = x_metric or metrics[0], y_metric or metrics[1]
    if a == b:
        return None
    x = df[[a, b]].apply(pd.to_numeric, errors="coerce").astype("float64").dropna()
    if x.empty:
        return None
    if x[a].nunique(dropna=True) < 2 or x[b].nunique(dropna=True) < 2:
        return None
    corr = x[a].corr(x[b])
    formato_x, formato_y = formato_globito(schema, a), formato_globito(schema, b)
    if len(x) <= MAX_PUNTOS_DISPERSION:
        # Con pocos registros, cada punto va en su valor exacto.
        fig = px.scatter(x, x=a, y=b)
        fig.update_traces(customdata=[[formato_x(v), formato_y(w)] for v, w in zip(x[a], x[b])],
                          hovertemplate=f"{a}=%{{customdata[0]}}<br>{b}=%{{customdata[1]}}<extra></extra>")
        fig.update_traces(marker=dict(color=PRIMARY, size=7, opacity=.50, line=dict(width=1, color="#FFFFFF")))
    else:
        # Con muchos, Plotly recibe centros de celdas ocupadas y su frecuencia, nunca filas
        # crudas. La correlación se calcula sobre todas las observaciones válidas.
        hist, x_edges, y_edges = np.histogram2d(x[a].to_numpy(), x[b].to_numpy(), bins=50)
        filas, columnas = np.nonzero(hist)
        frecuencia = t("Registros") if t("Registros") not in (a, b) else t("Frecuencia")
        puntos = pd.DataFrame({a: (x_edges[filas] + x_edges[filas + 1]) / 2,
                               b: (y_edges[columnas] + y_edges[columnas + 1]) / 2,
                               frecuencia: hist[filas, columnas].astype(int)})
        fig = px.scatter(puntos, x=a, y=b, size=frecuencia, hover_data={frecuencia: True}, size_max=18)
        fig.update_traces(
            customdata=[[n, formato_x(v), formato_y(w), miles(n)]
                        for v, w, n in zip(puntos[a], puntos[b], puntos[frecuencia])],
            hovertemplate=(f"{a}=%{{customdata[1]}}<br>{b}=%{{customdata[2]}}<br>"
                           f"{frecuencia}=%{{customdata[3]}}<extra></extra>"),
        )
        fig.update_traces(marker=dict(color=PRIMARY, opacity=.50, line=dict(width=1, color="#FFFFFF")))
    # Línea de tendencia calculada sin depender de librerías externas.
    if len(x) >= 3 and pd.notna(corr):
        coeff = np.polyfit(x[a], x[b], 1)
        xx = np.linspace(x[a].min(), x[a].max(), 80)
        yy = coeff[0] * xx + coeff[1]
        fig.add_trace(go.Scatter(x=xx, y=yy, mode="lines", name=t("Tendencia"),
                                 line=dict(color=chart_muted_color(), width=2.5, dash="dash"),
                                 hoverinfo="skip"))
    relation = t("positiva") if corr > .15 else t("negativa") if corr < -.15 else t("débil")
    fig.add_annotation(x=.99, y=.99, xref="paper", yref="paper", xanchor="right", yanchor="top",
                       text=t("Relación: <b>{cifra}</b> · {tipo}", cifra=f"{corr:.2f}", tipo=relation), showarrow=False,
                       bgcolor="#FFFFFF", bordercolor=GRID, borderwidth=1,
                       font=dict(size=11, color=TEXT))
    fig.update_layout(showlegend=True, xaxis_title=_label(schema, a), yaxis_title=_label(schema, b))
    return _base(fig, 360, show_xgrid=True)


def correlation(df, schema, metrics=None):
    metrics = metrics or metric_candidates(df, schema)
    if len(metrics) < 3:
        return None
    x = df[metrics].apply(pd.to_numeric, errors="coerce")
    x = x.loc[:, x.nunique(dropna=True) >= 2]
    if x.shape[1] < 3:
        return None
    x = x.corr()
    labels = _unique_display_labels(schema, list(x.columns))
    fig = px.imshow(
        x, text_auto=".2f", aspect="auto", color_continuous_scale=["#EA580C", "#F1F5F9", PRIMARY],
        zmin=-1, zmax=1, labels=dict(x=t("Indicador"), y=t("Indicador"), color=t("Relación")),
    )
    fig.update_xaxes(ticktext=labels, tickvals=list(range(len(labels))), tickangle=-35)
    fig.update_yaxes(ticktext=labels, tickvals=list(range(len(labels))))
    fig.update_traces(hovertemplate="%{x} · %{y}<br><b>%{z:.2f}</b><extra></extra>")
    fig.update_layout(coloraxis_colorbar=dict(title=t("Relación"), thickness=12, len=.7), margin=dict(l=90, r=55, t=22, b=75))
    return _base(fig, max(380, 300 + 12 * len(labels)))


def geo(df, schema, metric=None):
    lat = next((x["column"] for x in _semantic_items(schema) if x.get("semantic_type") == "latitude" and x["column"] in df.columns), None)
    lon = next((x["column"] for x in _semantic_items(schema) if x.get("semantic_type") == "longitude" and x["column"] in df.columns), None)
    lat = lat or next((c for c in df.columns if str(c).lower() in {"lat", "latitude", "latitud"}), None)
    lon = lon or next((c for c in df.columns if str(c).lower() in {"lon", "lng", "longitude", "longitud"}), None)
    if not lat or not lon:
        return None
    metrics = metric_candidates(df, schema)
    m = metric or (metrics[0] if metrics else None)
    cols = [lat, lon] + ([m] if m else [])
    x = df[cols].copy().dropna().head(10000)
    if x.empty:
        return None
    if m:
        x[m] = numeric_series(x[m])
    fig = px.scatter_geo(x, lat=lat, lon=lon, size=m if m else None, projection="natural earth", size_max=32)
    if m:
        formato = formato_globito(schema, m)
        fig.update_traces(hovertext=[formato(v) for v in x[m]])
        for traza in fig.data:
            traza.hovertemplate = traza.hovertemplate.replace("%{marker.size}", "%{hovertext}")
    fig.update_traces(marker=dict(color=PRIMARY, opacity=.72, line=dict(width=.7, color="#FFFFFF")))
    fig.update_geos(showland=True, landcolor="#E7EBF2", showocean=True, oceancolor="#EAF1FA",
                    showcountries=True, countrycolor="#AEB8C6", showlakes=True, lakecolor="#DCEBFA",
                    showcoastlines=True, coastlinecolor="#9AA6B5", bgcolor="#FFFFFF")
    return _base(fig, 380)


def geo_summary_map(summary: dict):
    """Mapa geográfico estable: puntos pequeños, zoom a los datos y sin burbujas gigantes."""
    table = summary.get("table") if isinstance(summary, dict) else None
    if table is None or table.empty:
        return None

    x = table.copy()
    for c in ("_geo_lat", "_geo_lon", "_geo_metric", "share_pct"):
        if c in x.columns:
            x[c] = pd.to_numeric(x[c], errors="coerce")
    x = x.dropna(subset=["_geo_lat", "_geo_lon"]).copy()
    if x.empty:
        return None

    x["_geo_metric"] = x["_geo_metric"].fillna(0).clip(lower=0)
    x["share_pct"] = x["share_pct"].fillna(0)
    x = x.sort_values("_geo_metric", ascending=False).reset_index(drop=True)

    # Importante: no usamos size=valor con Plotly. Esa escala puede convertir
    # una ciudad con un valor alto en una burbuja que tapa todo el mapa.
    # El tamaño aquí es deliberadamente pequeño y limitado.
    if len(x) == 1:
        x["_marker_size"] = 11
    else:
        ranks = x["_geo_metric"].rank(method="average", pct=True)
        x["_marker_size"] = (6 + ranks * 8).clip(6, 14)

    q1, q2 = x["_geo_metric"].quantile([0.33, 0.67]).tolist()
    if q1 == q2:
        x["_level"] = np.where(x["_geo_metric"] >= q2, "Nivel alto", "Nivel bajo")
    else:
        x["_level"] = np.where(x["_geo_metric"] >= q2, "Nivel alto", np.where(x["_geo_metric"] >= q1, "Nivel medio", "Nivel bajo"))
    x["_marker_color"] = x["_level"].map({"Nivel alto": GREEN, "Nivel medio": AMBER, "Nivel bajo": RED}).fillna(PRIMARY)

    # Solo mostramos etiquetas para las ubicaciones principales.
    x["_map_label"] = ""
    n_labels = min(6, len(x))
    x.loc[:n_labels - 1, "_map_label"] = x.loc[:n_labels - 1, "_geo_label"].astype(str)

    metrica = summary.get("kpis", {}).get("metric", "_geo_metric")
    formato = formato_globito(summary.get("schema", {}), metrica)
    fig = go.Figure()
    fig.add_trace(go.Scattergeo(
        lat=x["_geo_lat"],
        lon=x["_geo_lon"],
        text=x["_map_label"],
        mode="markers+text",
        textposition="top center",
        textfont=dict(size=9, color="#1A2233"),
        customdata=[[nombre, v, pct, t(nivel), formato(v)] for nombre, v, pct, nivel in
                    zip(x["_geo_label"], x["_geo_metric"], x["share_pct"], x["_level"])],
        marker=dict(
            size=x["_marker_size"],
            color=x["_marker_color"],
            opacity=.90,
            line=dict(width=.8, color="#FFFFFF"),
        ),
        hovertemplate=(
            "<b>%{customdata[0]}</b><br>"
            + t("Valor:") + " <b>%{customdata[4]}</b><br>"
            + t("Participación:") + " <b>%{customdata[2]:.1f}%</b><br>"
            + t("Nivel:") + " <b>%{customdata[3]}</b><extra></extra>"
        ),
        showlegend=False,
    ))

    lat_min, lat_max = float(x["_geo_lat"].min()), float(x["_geo_lat"].max())
    lon_min, lon_max = float(x["_geo_lon"].min()), float(x["_geo_lon"].max())
    lat_span = max(lat_max - lat_min, 0.25)
    lon_span = max(lon_max - lon_min, 0.25)
    span = max(lat_span, lon_span)
    center_lat = (lat_min + lat_max) / 2
    center_lon = (lon_min + lon_max) / 2

    # Para Colombia no dejamos que el auto-zoom se vaya a Centroamérica o al
    # continente entero. El nivel se calcula según la dispersión real.
    colombia = -5.5 <= center_lat <= 13.5 and -80.5 <= center_lon <= -66.0
    if colombia:
        center_lat, center_lon = 4.57, -74.30
        projection_scale = max(5.2, min(12.0, 8.5 / (span ** .35)))
        if span < 2.0:
            projection_scale = 8.5
        elif span < 5.0:
            projection_scale = 7.0
        else:
            projection_scale = 5.8
    else:
        projection_scale = max(2.8, min(9.0, 8.0 / (span ** .35)))

    fig.update_geos(
        projection_type="mercator",
        projection_scale=projection_scale,
        center=dict(lat=center_lat, lon=center_lon),
        showland=True,
        landcolor="#E7EBF2",
        showocean=True,
        oceancolor="#EAF1FA",
        showlakes=True,
        lakecolor="#DCEBFA",
        showcountries=True,
        countrycolor="#AEB8C6",
        countrywidth=.7,
        showcoastlines=True,
        coastlinecolor="#9AA6B5",
        showframe=False,
        bgcolor="#FFFFFF",
    )
    fig.update_layout(
        margin=dict(l=0, r=0, t=6, b=4),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=460,
    )
    return _base(fig, 460)


def period_compare_bar(df, schema, metric=None, dimension=None, grain="Mes", agg="Suma", top_n=10):
    """Barras apiladas: periodo anterior vs periodo actual por categoría.

    Responde una pregunta distinta a una línea: cuánto aporta cada categoría
    y cuánto de esa barra corresponde al periodo anterior o al actual.
    """
    dates = [d for d in schema.get("dates", []) if d in df.columns]
    if not dates or not metric or metric not in df.columns or not dimension or dimension not in df.columns:
        return None
    d = dates[0]
    x = df[[d, dimension, metric]].copy()
    x[d] = pd.to_datetime(x[d], errors="coerce")
    x[metric] = pd.to_numeric(x[metric], errors="coerce")
    x = x.dropna(subset=[d, dimension, metric])
    if x.empty:
        return None
    x[dimension] = x[dimension].astype(str).replace("", "Sin categoría")

    if grain == "Día": x["_period"] = x[d].dt.floor("D")
    elif grain == "Semana": x["_period"] = x[d].dt.to_period("W").dt.start_time
    elif grain == "Trimestre": x["_period"] = x[d].dt.to_period("Q").dt.start_time
    elif grain == "Año": x["_period"] = x[d].dt.to_period("Y").dt.start_time
    else: x["_period"] = x[d].dt.to_period("M").dt.start_time

    periods = sorted(x["_period"].dropna().unique())
    if len(periods) < 2:
        return None
    previous, current = periods[-2], periods[-1]
    g = x.groupby([dimension, "_period"])[metric]
    agg_values = {"Promedio": g.mean(), "Máximo": g.max(), "Mínimo": g.min()}.get(agg, g.sum())
    y = agg_values.unstack(fill_value=0).reindex(columns=[previous, current], fill_value=0)
    totals = y.sum(axis=1).sort_values(ascending=False)
    y = y.loc[totals.head(top_n).index].sort_values(by=current, ascending=False)
    if y.empty:
        return None

    fig = go.Figure()
    prev_label = format_month_year(previous)
    curr_label = format_month_year(current)
    # Lado a lado y no apiladas: apiladas, julio quedaba ENCIMA de junio
    # como si se sumaran, y la pregunta del gráfico («¿quién explica la
    # subida?») se lee comparando las dos barras de cada uno.
    fig.add_trace(go.Bar(
        x=y.index.astype(str), y=y[previous], name=t("Anterior · {periodo}", periodo=prev_label),
        marker_color="#A7B1C2", customdata=[_compact_number(v) for v in y[previous]],
        hovertemplate="<b>%{x}</b><br>" + prev_label + ": %{customdata}<extra></extra>"
    ))
    fig.add_trace(go.Bar(
        x=y.index.astype(str), y=y[current], name=t("Actual · {periodo}", periodo=curr_label),
        marker_color=PRIMARY, customdata=[_compact_number(v) for v in y[current]],
        hovertemplate="<b>%{x}</b><br>" + curr_label + ": %{customdata}<extra></extra>"
    ))
    fig.update_layout(
        barmode="group", bargap=0.28, bargroupgap=0.06,
        xaxis_title=None,
        yaxis_title=None,
        legend=dict(orientation="h", y=1.02, x=0),
    )
    fig = _base(fig, 390, show_xgrid=False)
    fig.update_yaxes(tickformat="~s")
    return realzar_barras(fig, horizontal=False, radio=4)

def comparison(df, schema, metric=None, period="Mes"):
    dates = schema.get("dates", [])
    metrics = metric_candidates(df, schema)
    if not dates or not metrics:
        return None
    d, m = dates[0], metric or metrics[0]
    x = df[[d, m]].dropna().copy()
    if x.empty:
        return None
    x[d] = pd.to_datetime(x[d], errors="coerce")
    x[m] = numeric_series(x[m])
    x = x.dropna()
    if period == "Año":
        x["period"] = x[d].dt.year.astype(str)
    elif period == "Trimestre":
        x["period"] = x[d].dt.to_period("Q").astype(str)
    else:
        x["period"] = x[d].dt.to_period("M").astype(str)
    y = x.groupby("period")[m].sum().reset_index()
    if len(y) < 2:
        return None
    y["Variación"] = y[m].pct_change() * 100
    y = y.tail(12)
    # Barras suaves + color semántico solo para señalar subidas/bajadas.
    colors = [PRIMARY] * len(y)
    if len(y) > 1:
        colors = [GREEN if v >= 0 else RED for v in y["Variación"].fillna(0)]
        colors[0] = PRIMARY
    formato = formato_globito(schema, m)
    fig = go.Figure(go.Bar(
        x=y["period"], y=y[m], marker=dict(color=colors, line=dict(width=0)),
        text=[_compact_number(v) for v in y[m]], textposition="outside", cliponaxis=False,
        hovertemplate=("<b>%{x}</b><br>" + t("Valor:") + " <b>%{customdata[1]}</b><br>"
                       + t("Variación:") + " %{customdata[0]:.1f}%<extra></extra>"),
        customdata=[[p, formato(v)] for p, v in zip(y["Variación"].fillna(0), y[m])],
    ))
    fig.update_layout(showlegend=False, xaxis_title=None, yaxis_title=None, bargap=.24, uniformtext_minsize=9, uniformtext_mode="hide")
    fig.update_yaxes(tickformat="~s")
    return _base(fig, 350, show_xgrid=False)
