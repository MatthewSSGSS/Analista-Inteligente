"""Informes HTML descargables: el de la selección (o de una hoja), el de todo
el Excel y el comparativo entre archivos.

Estructura pensada para presentar a un equipo y decidir, no para leer de
corrido:

1. **Resumen**: el veredicto en una línea, el semáforo de frentes y las tres
   prioridades con su primer paso. Quien solo lee esto ya sabe qué hacer.
2. **Indicadores y gráficos principales**: las cifras y las dos vistas que
   explican el resultado.
3. **Decisión**: planes de mejora, estrategia por canal, cómo va cada uno y
   qué cambió entre periodos (ver `ui/report_secciones.py`).
4. **Contexto**: concentración del resultado y los hallazgos que no se
   convirtieron en plan.
5. **Anexo plegado**: estadística, atípicos, alertas restantes, otros
   gráficos y calidad del dato. Al imprimir se abre solo.

Cada hallazgo se dice una vez: si ya es un plan, no se repite como hallazgo
ni como alerta (antes el mismo "Dónde se concentra la caída" salía cuatro
veces en el mismo documento).
"""
from __future__ import annotations

from core.diagnostics import miles
from core.mes_sin_cerrar import nota as nota_mes
from core.gramatica import singular
from core.idioma import fecha_corta, fecha_larga, idioma, t as traducir, tn

import html
from datetime import datetime

import numpy as np
import pandas as pd

from core.marca import NOMBRE_APP
from core.quality import assess
from ui.components.colores import POR_DEFECTO, color_informe, tenir_figura
from ui.labels import clean_display_text
from ui.report_base import (desplegable, documento, esc_limpio, nav, prioridades, seccion, semaforo)
from ui.report_secciones import (bloque_cambio_periodos, bloque_cuadro_comparativo, bloque_estrategia,
                                 bloque_gerencia, bloque_planes, calcular_planes)
from core.dashboard_engine import build_dashboard
from core.geo_engine import geographic_summary, supports_georeferencing
from core.universal_analysis import semantic_map, ADDITIVE, drilldown_table
from visualization.charts import (
    adaptive_chart_specs,
    correlation,
    dimension_candidates,
    donut,
    geo_summary_map,
    histogram,
    rangos,
    cascada,
    metric_candidates,
    multi_trend,
    period_compare_bar,
    ranking,
    scatter,
    trend,
)

_TONO = {"positive": "pos", "negative": "neg", "warning": "warn"}


# ── Contexto: lo que el público de la presentación no sabe ────────────────
#
# Quien ve el informe proyectado no tiene el Excel ni la app al lado. Cada
# cifra tiene que poder responder "¿de dónde sale esto?" sin que el
# presentador lo explique de memoria: qué hoja, qué columna, qué periodo,
# cuántos registros y contra qué se compara. Todo eso se calcula una vez
# aquí y se reparte a las secciones.

def _contexto(df: pd.DataFrame, schema: dict, dashboard: dict, filename: str, sheet: str,
              scope_label: str = "") -> dict:
    from ui.report_base import fecha_larga, mes
    metrics = metric_candidates(df, schema)
    dims = dimension_candidates(df, schema)
    primary = dashboard.get("primary_metric") or (metrics[0] if metrics else None)
    sem = semantic_map(schema)
    suma = sem.get(primary) in ADDITIVE if primary else True
    ctx = {
        "archivo": str(filename), "hoja": str(sheet), "alcance": scope_label or traducir("Hoja completa"),
        "registros": len(df), "primary": primary, "suma": suma, "mes_fuera": nota_mes(schema),
        "metrica": _label(schema, primary) if primary else None,
        "dim_col": dims[0] if dims else None,
        "dim": _label(schema, dims[0]) if dims else None,
        "n_dim": int(df[dims[0]].nunique(dropna=True)) if dims and dims[0] in df.columns else 0,
        "desde": None, "hasta": None, "mes_a": None, "mes_b": None, "fecha_col": None, "meta_col": None,
    }
    for col in schema.get("dates", []):
        if col not in df.columns:
            continue
        fechas = pd.to_datetime(df[col], errors="coerce")
        validas = fechas.dropna()
        if validas.empty:
            continue
        ctx["fecha_col"] = str(col)
        ctx["desde"], ctx["hasta"] = validas.min(), validas.max()
        # Los dos últimos meses con dato en la métrica: los mismos que usa
        # el veredicto (core/executive.py) para decir si subió o bajó.
        if primary and primary in df.columns:
            con_dato = fechas[pd.to_numeric(df[primary], errors="coerce").notna()].dropna()
        else:
            con_dato = validas
        meses = sorted(con_dato.dt.to_period("M").unique())
        if len(meses) >= 2:
            ctx["mes_a"], ctx["mes_b"] = mes(meses[-2].to_timestamp()), mes(meses[-1].to_timestamp())
        break
    if ctx["desde"] is not None:
        ctx["periodo"] = traducir("del {desde} al {hasta}", desde=fecha_larga(ctx['desde']), hasta=fecha_larga(ctx['hasta']))
        ctx["periodo_corto"] = f"{mes(ctx['desde'], True)} – {mes(ctx['hasta'], True)}"
    else:
        ctx["periodo"] = ctx["periodo_corto"] = traducir("sin fechas en el archivo")
    try:
        from core.performance import columna_meta
        meta = columna_meta(df, schema, primary) if primary else None
        ctx["meta_col"] = str(meta) if meta is not None else None
    except Exception:
        pass
    return ctx


def _fuente(ctx: dict, columnas: str = "") -> str:
    """La línea «Fuente» de cada sección, siempre con los mismos datos."""
    partes = [traducir("Hoja «{hoja}» de {archivo}", hoja=_esc(ctx['hoja']), archivo=_esc(ctx['archivo']))]
    if columnas:
        partes.append(columnas)
    partes.append(traducir("{registros} registros", registros=miles(ctx['registros'])))
    if ctx.get("periodo_corto") and ctx.get("desde") is not None:
        partes.append(_esc(ctx["periodo_corto"]))
    if ctx.get("alcance") and not any(x in ctx["alcance"].lower() for x in ("sin filtros", "no filter")):
        partes.append(_esc(ctx["alcance"]))
    return " · ".join(partes)


def _col(nombre) -> str:
    return traducir("columna «{nombre}»", nombre=_esc(nombre))


def _comparacion_txt(ctx: dict) -> str:
    if ctx.get("mes_a") and ctx.get("mes_b"):
        return traducir("{mes_b} frente a {mes_a}", mes_b=ctx['mes_b'], mes_a=ctx['mes_a'])
    return traducir("el último periodo frente al anterior")


def _contexto_block(ctx: dict, agenda: list[tuple[str, str]], extra_mide: list[str] = (),
                    datos: list[tuple[str, str]] = None, sid: str = "contexto") -> str:
    """Diapositiva «Sobre este informe»: de dónde salen los datos, qué se mide
    y cómo leer los colores. Es la que responde las preguntas que el público
    haría antes de creerle a cualquier cifra."""
    if datos is None:
        datos = [(traducir("Archivo"), ctx["archivo"]), (traducir("Hoja"), ctx["hoja"]),
                 (traducir("Registros"), miles(ctx['registros'])), (traducir("Periodo"), ctx["periodo"]),
                 (traducir("Mes sin sumar"), ctx.get("mes_fuera")), (traducir("Filtros"), ctx["alcance"])]
    dl = "".join(f"<dt>{_esc(k)}</dt><dd>{_esc(v)}</dd>" for k, v in datos if v)

    mide = []
    if ctx.get("metrica"):
        como = traducir("sumando todos los registros") if ctx["suma"] else traducir("como promedio de los registros")
        mide.append(traducir("El indicador principal es <b>{metrica}</b>, calculado {como}.",
                        metrica=_esc(ctx['metrica']), como=como))
    if ctx.get("mes_a"):
        mide.append(traducir("Para ver si mejora o empeora se compara el último mes con datos, <b>{mes_b}</b>, contra "
                        "<b>{mes_a}</b>.",
                        mes_b=_esc(ctx['mes_b']), mes_a=_esc(ctx['mes_a'])))
    if ctx.get("dim"):
        mide.append(traducir("Los grupos se comparan por <b>{dim}</b> ({n_dim} valores distintos).",
                        dim=_esc(ctx['dim']), n_dim=miles(ctx['n_dim'])))
    if ctx.get("meta_col"):
        mide.append(traducir("El archivo trae meta (<b>{meta_col}</b>): cumplimiento = resultado ÷ meta; 100% "
                        "significa meta cumplida.",
                        meta_col=_esc(ctx['meta_col'])))
    mide += list(extra_mide)
    mide_html = "".join(f"<p>{m}</p>" for m in mide) or f"<p>{traducir('El archivo no tiene una métrica numérica principal.')}</p>"

    leyenda = (
        (f"<ul class='leyenda'><li><span class='pill neg'>{traducir('Crítico')}</span><span>"
        f"{traducir('Ya está afectando el resultado: requiere acción ahora.')}</span></li><li>"
        f"<span class='pill warn'>{traducir('En observación')}</span><span>"
        f"{traducir('Se está desviando: revisarlo antes de que crezca.')}</span></li><li>"
        f"<span class='pill pos'>{traducir('Oportunidad')}</span><span>"
        f"{traducir('Margen de mejora que los datos permiten ver.')}</span></li></ul><p class='note'>"
        + traducir("En las cifras, <b style='color:var(--pos)'>verde</b> es una mejora y <b "
            "style='color:var(--neg)'>rojo</b> un deterioro.")
        + "</p>")
    )
    agenda_html = "".join(f"<li><div><b>{_esc(t)}</b><span>{_esc(d)}</span></div></li>" for t, d in agenda)
    cuerpo = (
        (f"<div class='ctx-grid'><div class='ctx-card'><h3>{traducir('📁 De dónde salen los datos')}"
        f"</h3><dl>{dl}</dl></div><div class='ctx-card'><h3>{traducir('📏 Qué se mide')}</h3>"
        f"{mide_html}</div><div class='ctx-card'><h3>{traducir('🚦 Cómo leer los colores')}</h3>"
        f"{leyenda}</div></div>")
        + ((f"<p class='subhead' style='margin-top:20px'>{traducir('Qué contiene este informe')}</p>"
           f"<ol class='agenda'>{agenda_html}</ol>")
           if agenda_html else "")
    )
    return seccion(sid, traducir("Sobre este informe"), traducir("Qué datos se usaron, cómo se midieron y cómo leer lo que sigue."), cuerpo)


def _titular(ex: dict, ctx: dict) -> tuple[str, str]:
    """El veredicto con los meses nombrados. «Retrocedió 2.8% frente al
    periodo anterior» obliga a preguntar «¿qué periodo?»; aquí se dice."""
    titular = clean_display_text(ex.get("headline", ""))
    detalle = clean_display_text(ex.get("detail", ""))
    if ctx.get("mes_a") and ctx.get("mes_b"):
        titular = titular.replace(traducir("frente al periodo anterior"), traducir("en {mes} frente a {previo}", mes=ctx["mes_b"], previo=ctx["mes_a"]))
        if ex.get("previous") is not None and ex.get("current_period") is not None:
            que = traducir("el total") if ctx.get("suma") else traducir("el promedio")
            detalle = traducir("{metrica} pasó de {antes} en {mes_a} a {ahora} en {mes_b} ({que} de cada mes).",
                               metrica=ctx.get("metrica") or traducir("El indicador"), antes=_fmt(ex["previous"]),
                               mes_a=ctx["mes_a"], ahora=_fmt(ex["current_period"]), mes_b=ctx["mes_b"], que=que)
            if ex.get("status") not in {"positive", "negative"} and ex.get("change") is not None:
                detalle += f" {traducir('La variación es pequeña: menos del umbral que se considera un cambio real.')}"
        else:
            detalle = detalle.replace(traducir("el periodo anterior"), ctx["mes_a"])
    elif ex.get("change") is None and ctx.get("metrica") and titular.startswith(f"{ctx['metrica']}:"):
        # Sin comparación posible, «Salario: 3.6M» no dice si es un total o
        # un promedio, ni por qué no se compara con nada.
        como = traducir("total") if ctx.get("suma") else traducir("promedio")
        titular = titular.replace(f"{ctx['metrica']}:", f"{ctx['metrica']} ({como}):", 1)
        detalle = ((traducir("Resultado de los {registros} registros.", registros=miles(ctx.get('registros', 0)))
                   + " ")
                   + (traducir("El archivo no tiene fechas, así que no hay un periodo anterior contra el cual comparar.")
                      if ctx.get("desde") is None else
                      traducir("Hay menos de dos meses con datos, así que todavía no hay contra qué comparar.")))
    return titular, detalle


def _esc(value) -> str:
    return html.escape(str(value))


def _alcance(rotulo) -> str:
    """Los rótulos de alcance que pone el propio informe por defecto, en el idioma activo."""
    return traducir(rotulo) if rotulo in {"Selección actual", "Sin filtros aplicados"} else rotulo


def _generado() -> str:
    ahora = datetime.now()
    return f"{fecha_larga(ahora)}, {ahora:%H:%M}" if idioma() == "en" else ahora.strftime("%d/%m/%Y %H:%M")


def _slug(text: str) -> str:
    """Convierte un nombre de hoja en un id de HTML válido para anclas."""
    import re as _re
    import unicodedata as _ud
    s = _ud.normalize("NFKD", str(text))
    s = "".join(c for c in s if not _ud.combining(c))
    s = _re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()
    return s or "hoja"


def _fmt(value) -> str:
    if value is None or (isinstance(value, float) and not np.isfinite(value)):
        return "—"
    try:
        v = float(value)
    except Exception:
        return _esc(value)
    a = abs(v)
    if a >= 1_000_000_000:
        if idioma() == "en":
            return f"{v/1_000_000_000:.1f}B"
        return f"{v/1_000_000_000:.1f} mil M"
    if a >= 1_000_000:
        return f"{v/1_000_000:.1f}M"
    if a >= 1_000:
        return f"{v/1_000:.1f}K"
    return miles(v)


def _kpi_value(k: dict) -> str:
    """Formatea el valor de una tarjeta KPI para el HTML exportado.

    Los KPI dinámicos guardan el número crudo en 'value' (no un string ya
    formateado), así que sin este paso un cambio porcentual como -2.4784...
    se mostraba con todos sus decimales en vez de '-2.5%'.
    """
    value = k.get("value")
    if k.get("kind") == "leader":
        # Para "Líder · X" el 'value' es el NOMBRE (ej. "Bogotá"), no un
        # número — antes se mostraba solo ese nombre, sin el "· 61.7M" que
        # sí llevaba la versión en pantalla: el informe exportado se veía
        # con menos información que la propia app, no solo distinta.
        raw = k.get("raw")
        if isinstance(raw, (int, float, np.integer, np.floating)) and not isinstance(raw, bool):
            return f"{value} · {_fmt(raw)}"
        return str(value) if value is not None else "—"
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, (int, float, np.integer, np.floating)):
        if k.get("kind") == "growth":
            return f"{value:+.1f}%"
        return _fmt(value)
    return str(value) if value is not None else "—"


def _kpi_label(k: dict, schema: dict) -> str:
    """Etiqueta de una tarjeta KPI — "Líder · Ciudad" no decía de qué
    métrica (¿ingresos? ¿unidades?); se agrega el nombre de la métrica,
    igual criterio que la versión en pantalla (`ui/dashboard.py::_kpi_style`)."""
    label = k.get("label", "Indicador")
    if k.get("kind") == "leader" and k.get("metric"):
        label = f"{label} · {_label(schema, k['metric'])}"
    return label


def _kpi_explicacion(k: dict, schema: dict, n_registros: int | None) -> str:
    """Una línea bajo cada KPI que dice cómo se calculó: «37.7M» solo no dice
    si es un total, un promedio o un caso aislado."""
    kind = k.get("kind")
    metrica = _label(schema, k["metric"]) if k.get("metric") else traducir("el indicador")
    registros = f" {traducir('de los {n_registros} registros', n_registros=miles(n_registros))}" if n_registros else ""
    if kind == "primary":
        return (traducir("Suma de «{metrica}»{registros}", metrica=metrica, registros=registros) if k.get("label") == traducir("Total")
                else traducir("Promedio de «{metrica}»{registros}", metrica=metrica, registros=registros))
    if kind == "median":
        return traducir("Valor del caso típico: la mitad de los registros está por encima y la mitad por debajo")
    if kind == "max":
        return traducir("El registro individual más alto de todo el periodo")
    if kind == "leader":
        partes = [p for p in (k.get("texto"), k.get("detalle")) if p]
        return " · ".join(str(clean_display_text(p)) for p in partes) or (_fmt(k.get("raw")) if k.get("raw") is not None else "")
    return ""


def _kpi_card(k: dict, schema: dict, n_registros: int | None = None) -> str:
    """Tarjeta KPI con su explicación debajo. El líder se parte en dos
    líneas —nombre grande y su cifra debajo— porque "Bogotá · 106" en una
    sola línea no decía que 106 era un %."""
    sub = _kpi_explicacion(k, schema, n_registros)
    sub_html = f"<div class='kpi-sub'>{_esc(sub)}</div>" if sub else ""
    valor = clean_display_text(k.get("value", "—")) if k.get("kind") == "leader" else _kpi_value(k)
    return (f"<div class='kpi'><div class='kpi-label'>{_esc(_kpi_label(k, schema))}</div>"
            f"<div class='kpi-value'>{_esc(valor)}</div>{sub_html}</div>")


def _kpis_html(kpis: list, schema: dict, maximo: int = 6, n_registros: int | None = None) -> str:
    """Los KPI sin los que ya están en la portada y el veredicto (el conteo de
    registros y el cambio reciente): repetirlos era ruido."""
    tarjetas = [_kpi_card(k, schema, n_registros) for k in (kpis or [])
                if isinstance(k, dict) and k.get("kind") not in {"count", "growth"}][:maximo]
    return "".join(tarjetas)


def _label(schema: dict, column: str) -> str:
    for item in schema.get("semantic", {}).get("columns", []):
        if item.get("column") == column:
            return item.get("display_name") or str(column)
    return str(column)


def _insight_text(item: dict) -> tuple[str, str, str, str]:
    title = item.get("title") or item.get("label") or traducir("Hallazgo")
    finding = item.get("finding") or item.get("message") or item.get("text") or item.get("description") or ""
    action = item.get("action") or ""
    implication = item.get("implication") or ""
    return (clean_display_text(title), clean_display_text(finding), clean_display_text(action), clean_display_text(implication))


def _evidence_html(item: dict) -> str:
    """Los nombres y cifras que sostienen el hallazgo, dentro del informe.

    El informe es lo que se comparte y se lee sin la app al lado, así que es
    justo donde más falta hace que el hallazgo diga QUIÉN va mal y cuánto, y
    no solo que algo va mal.
    """
    evidencia = item.get("evidence") if isinstance(item, dict) else None
    if not evidencia:
        return ""
    filas = []
    for e in list(evidencia)[:4]:
        nombre = _esc(clean_display_text(e.get("nombre", "")))
        valor = _esc(clean_display_text(e.get("valor", "")))
        detalle = _esc(clean_display_text(e.get("detalle", "")))
        filas.append(f"<li><span class='ev-name'>{nombre}</span><span class='ev-value'>{valor}</span>"
                     f"<span class='ev-detail'>{detalle}</span></li>")
    return f"<ul class='evidence'>{''.join(filas)}</ul>"


def _date_range(df: pd.DataFrame, schema: dict) -> str:
    for col in schema.get("dates", []):
        if col not in df.columns:
            continue
        dates = pd.to_datetime(df[col], errors="coerce").dropna()
        if len(dates):
            lo, hi = dates.min(), dates.max()
            return f"{fecha_corta(lo)} — {fecha_corta(hi)}"
    return traducir("Sin periodo temporal detectado")


def _quality_cards(df: pd.DataFrame, schema: dict) -> list[tuple[str, str, str]]:
    q = assess(df, schema)
    # Antes solo se mostraban 4 de las 6 métricas que `assess()` ya calcula
    # — consistencia y validez se computaban pero nunca llegaban al informe.
    # Se agregan aquí sin ningún cálculo nuevo, solo mostrando lo que ya
    # existía — AL FINAL de la lista, no intercaladas: build_workbook_html_report
    # lee `quality[0]`/`[1]`/`[2]` por posición (Calidad global/Completitud/
    # Duplicados) para su cálculo ponderado; insertarlas en medio corría esos
    # índices y hacía que "Duplicados" leyera el valor de "Consistencia".
    return [
        (traducir("Calidad global"), f"{q['score']:.0f}/100", traducir("Lectura de completitud, consistencia y validez")),
        (traducir("Completitud"), f"{q['completeness']:.1f}%", traducir("Campos con información disponible")),
        (traducir("Duplicados"), miles(q['duplicate_rows']), traducir("Filas duplicadas detectadas")),
        (traducir("Columnas"), miles(len(df.columns)), traducir("Campos incluidos en el análisis")),
        (traducir("Consistencia"), f"{q['consistency']:.1f}%", traducir("Qué tan libres de duplicados están los registros")),
        (traducir("Validez"), f"{q['validity']:.1f}%", traducir("Formato de los datos dentro de lo esperado")),
    ]


def _chart_block(title: str, subtitle: str, fig, chart_number: int, include_js: bool) -> str:
    if fig is None:
        return ""
    # Plotly's inline bundle makes the exported file self-contained: the boss can
    # open the HTML locally without needing Streamlit or an internet connection.
    fig = tenir_figura(fig, color_informe() or POR_DEFECTO, oscuro=False)  # el «Color del panel» elegido
    plot = fig.to_html(
        full_html=False,
        include_plotlyjs="inline" if include_js else False,
        config={"displaylogo": False, "responsive": True, "modeBarButtonsToRemove": ["lasso2d", "select2d"]},
    )
    sub = f"<p>{_esc(subtitle)}</p>" if subtitle else ""
    return (f'<section class="chart-card" data-n="{chart_number}"><div class="chart-head">'
            f'<h3>{_esc(title)}</h3>{sub}</div>{plot}</section>')


# Orden en que se muestran los gráficos universales: los dos primeros van
# arriba (la evolución y quién pesa más); el resto queda en el anexo.
_PRIORIDAD_GRAFICO = {"trend": 0, "trend_dia": 0, "ranking": 1, "cascada": 2, "periodo": 3, "donut": 4,
                      "multi_trend": 5, "ranking2": 6, "rangos": 7, "histogram": 8,
                      "scatter": 9, "correlacion": 10, "mapa": 11}


def _build_charts(df: pd.DataFrame, schema: dict, dashboard: dict, include_geo: bool = True,
                  incluir_motor: bool = True) -> list[str]:
    metrics = metric_candidates(df, schema)
    dims = dimension_candidates(df, schema)
    primary = dashboard.get("primary_metric") or (metrics[0] if metrics else None)
    charts: list[tuple[str, str, str, object]] = []

    # The report is intentionally adaptive. We ask the same universal chart
    # engine used by the dashboard what is meaningful for this workbook, then
    # add complementary visuals when the dataset supports them.
    for title, subtitle, kind in adaptive_chart_specs(df, schema):
        fig = None
        if kind == "trend":
            fig = trend(df, schema, primary, "Mes", "Suma", False)
        elif kind == "trend_dia":
            fig = trend(df, schema, primary, "Día", "Suma", False)
        elif kind == "multi_trend":
            fig = multi_trend(df, schema, metrics[:3], "Mes", "Suma")
        elif kind == "ranking" and dims:
            fig = ranking(df, schema, primary, dims[0], 10, "Suma")
        elif kind == "donut" and dims:
            fig = donut(df, schema, primary, dims[0], 7)
        elif kind == "scatter" and len(metrics) >= 2:
            fig = scatter(df, schema, metrics[0], metrics[1])
        elif kind == "rangos":
            fig = rangos(df, schema, primary)
        elif kind == "histogram":
            fig = histogram(df, schema, primary, 24)
        if fig is not None:
            charts.append((kind, title, subtitle, fig))

    # La cascada del cambio: de dónde salió la subida o la caída, paso a
    # paso. Responde el "¿por qué?" que deja abierto el titular del informe.
    # Se dibuja sola solo cuando los segmentos suman el total (ver
    # visualization/charts.cascada); si no, devuelve None y no aparece.
    fig_cascada = cascada(dashboard.get("change_analysis"))
    if fig_cascada is not None:
        cambio = dashboard.get("change_analysis") or {}
        charts.append((
            "cascada", traducir("De dónde salió el cambio"),
            traducir("De {period_before} a {period_after}, segmento por segmento",
                period_before=cambio.get('period_before',''), period_after=cambio.get('period_after','')),
            fig_cascada,
        ))

    # Add a second ranking/trend by another dimension where possible.
    if primary and len(dims) >= 2:
        fig = ranking(df, schema, primary, dims[1], 10, "Suma")
        if fig is not None:
            charts.append(("ranking2", traducir("Ranking por {schema}", schema=singular(_label(schema, dims[1]))), traducir("Concentración y rezagos en otra dimensión."), fig))

    if primary and dims:
        fig = period_compare_bar(df, schema, primary, dims[0], "Mes", "Suma", 8)
        if fig is not None:
            charts.append(("periodo", traducir("Comparación por periodo"), traducir("Cada categoría en el periodo actual y el anterior."), fig))  # idioma: no

    if len(metrics) >= 3:
        fig = correlation(df, schema, metrics[:8])
        if fig is not None:
            charts.append(("correlacion", traducir("Relación entre indicadores"), traducir("Qué variables se mueven juntas o en sentidos opuestos."), fig))

    # Deduplicate by title and keep a practical report length.
    seen = set()
    unique = []
    for item in charts:
        if item[1] in seen:
            continue
        seen.add(item[1])
        unique.append(item)
    # La dona y el ranking por la misma dimensión cuentan lo mismo; con el
    # ranking y la tabla de concentración, la dona sobra.
    kinds = {k for k, *_ in unique}
    if "ranking" in kinds:
        unique = [c for c in unique if c[0] != "donut"]
    charts = sorted(unique, key=lambda c: _PRIORIDAD_GRAFICO.get(c[0], 20))[:10]

    if include_geo:
        try:
            enabled, _ = supports_georeferencing(df, schema)
            if enabled:
                geo_data = geographic_summary(df, schema)
                fig = geo_summary_map(geo_data)
                if fig is not None:
                    charts.append(("mapa", traducir("Mapa de desempeño"), traducir("Distribución geográfica del indicador principal."), fig))
        except Exception:
            # Export must never fail just because geocoding/map support is unavailable.
            pass

    # El motor de Plotly (~3.5 MB) va incrustado UNA sola vez por documento:
    # en el informe de todo el Excel cada hoja llamaba aquí y metía su propia
    # copia, y el archivo llegaba a 58 MB —imposible de enviar por correo—
    # cuando con una sola copia pesa una fracción de eso.
    blocks = []
    for i, (kind, title, subtitle, fig) in enumerate(charts, 1):
        title, subtitle = _titulo_grafico(kind, title, subtitle, schema, dashboard, metrics, dims, primary)
        blocks.append(_chart_block(title, subtitle, fig, i, include_js=(incluir_motor and i == 1)))
    return blocks


def _titulo_grafico(kind, title, subtitle, schema, dashboard, metrics, dims, primary) -> tuple[str, str]:
    """Título y bajada que dicen QUÉ muestra el gráfico y cómo leerlo.

    El motor universal nombra los gráficos de forma genérica ("Evolución del
    indicador", "Ranking de resultados") porque no conoce el archivo. En una
    presentación eso obliga a adivinar; aquí se nombran con las columnas
    reales."""
    from ui.report_base import mes
    m = _label(schema, primary) if primary else traducir("el indicador")
    d = _label(schema, dims[0]) if dims else traducir("categoría")
    if kind == "trend":
        return (traducir("{m} mes a mes", m=m),
                traducir("Cada punto es el resultado de un mes. La etiqueta del último punto es su variación "
                    "frente al mes anterior."))
    if kind == "trend_dia":
        return (traducir("{m} día a día", m=m), traducir("El archivo trae un solo mes: cada punto es un día de ese mes."))
    if kind == "multi_trend":
        nombres = " y ".join(_label(schema, x) for x in metrics[:3])
        return (traducir("{nombres} mes a mes", nombres=nombres), traducir("Una línea por indicador, para ver si se mueven juntos o por separado."))
    if kind == "ranking":
        return (traducir("{m} por {d}", m=m, d=singular(d)),
                traducir("Cada barra es un valor de «{d}», de mayor a menor. La línea punteada marca la mediana "
                    "del grupo.",
                    d=d))
    if kind == "ranking2" and len(dims) >= 2:
        d2 = _label(schema, dims[1])
        return (traducir("{m} por {d2}", m=m, d2=singular(d2)),
                traducir("Cada barra es un valor de «{d2}», de mayor a menor. La línea punteada marca la mediana "
                    "del grupo.",
                    d2=d2))
    if kind == "donut":
        return (traducir("Participación de cada {d} en {m}", d=d, m=m), traducir("Qué parte del total de «{m}» aporta cada valor de «{d}».", m=m, d=d))
    if kind == "scatter" and len(metrics) >= 2:
        a, b = _label(schema, metrics[0]), _label(schema, metrics[1])
        return (traducir("Relación entre {a} y {b}", a=a, b=b),
                traducir("Cada punto es un registro. Si forman una línea, los dos indicadores suben y bajan "
                    "juntos."))
    if kind == "histogram":
        return (traducir("Cómo se reparten los valores de {m}", m=m),
                traducir("Cada barra agrupa registros con valores parecidos; la más alta es el rango más "
                    "frecuente."))
    if kind == "rangos":
        return (traducir("{m} por rango de valores", m=m), traducir("Cuántos registros caen en cada tramo de valores."))
    if kind == "cascada":
        cambio = dashboard.get("change_analysis") or {}
        try:
            a = mes(pd.Timestamp(cambio.get("period_before")))
            b = mes(pd.Timestamp(cambio.get("period_after")))
        except Exception:
            a, b = cambio.get("period_before", ""), cambio.get("period_after", "")
        return (traducir("Qué explica el cambio de {m}", m=m), traducir("De {a} a {b}: cuánto sumó o restó cada parte.", a=a, b=b))
    if kind == "periodo":
        return (traducir("{m} por {d}: último mes y anterior", m=m, d=singular(d)),
                traducir("Cada columna es un valor de «{d}»; los colores separan el último mes del anterior.", d=d))
    if kind == "correlacion":
        return (traducir("Qué indicadores se mueven juntos"),
                traducir("Cerca de 1: suben y bajan a la vez. Cerca de −1: cuando uno sube, el otro baja. Cerca "
                    "de 0: no se relacionan."))
    if kind == "mapa":
        return (traducir("{m} por ubicación", m=m), traducir("Cada punto es una ubicación del archivo; el tamaño indica cuánto pesa."))
    return title, subtitle


def _narrative_summary(df: pd.DataFrame, schema: dict, dashboard: dict, primary, dims) -> str:
    """Frase ejecutiva de una línea combinando lo que el archivo realmente
    tiene — nunca inventa una métrica o dimensión que no exista.
    """
    n = len(df)
    parts = [traducir("{n} registros analizados", n=miles(n))]
    if primary and primary in df.columns:
        sem = semantic_map(schema).get(primary, "")
        s = pd.to_numeric(df[primary], errors="coerce").dropna()
        if len(s):
            value = float(s.sum()) if sem in ADDITIVE else float(s.mean())
            parts.append(traducir("con un total de {metrica} de {valor}" if sem in ADDITIVE else
                                  "con un promedio de {metrica} de {valor}",
                                  metrica=_label(schema, primary).lower(), valor=_fmt(value)))
    if dims:
        first_dim = dims[0]
        if first_dim in df.columns:
            unique_n = df[first_dim].nunique(dropna=True)
            if unique_n:
                parts.append(traducir("repartidos en {unique_n} valores de {schema}",
                                 unique_n=miles(unique_n), schema=_label(schema, first_dim).lower()))
    return ", ".join(parts) + "."


def _status(dashboard: dict) -> str:
    ex = dashboard.get("executive") or {}
    return _TONO.get(ex.get("status", ""), "")


def _delta_html(dashboard: dict, clase: str = "delta") -> str:
    ex = dashboard.get("executive") or {}
    if ex.get("change") is None:
        return ""
    pct = float(ex["change"])
    arrow = "▲" if pct > 0 else "▼" if pct < 0 else "="
    return f"<div class='{clase} {_status(dashboard)}'>{arrow} {abs(pct):.1f}%</div>"


def _resumen_block(dashboard: dict, plan: dict, sid: str = "lectura-ejecutiva",
                   titulo: str | None = None, enlace_planes: str = "planes",
                   ctx: dict | None = None) -> str:
    """El veredicto, el semáforo y las tres prioridades con su primer paso.

    Es lo único que muchos van a leer: tiene que decir cómo va el negocio y
    qué hacer primero sin necesidad de bajar al detalle.
    """
    titulo = titulo or traducir("Resumen para decidir")
    ex = dashboard.get("executive") or {}
    planes = (plan or {}).get("planes") or []
    veredicto = ""
    if ex.get("headline"):
        titular, detalle_txt = _titular(ex, ctx or {})
        detalle = f"<p>{_esc(detalle_txt)}</p>" if detalle_txt else ""
        veredicto = (f"<div class='verdict {_status(dashboard)}'><div><h3>{_esc(titular)}</h3>"
                     f"{detalle}</div>{_delta_html(dashboard)}</div>")

    izquierda = ""
    if planes:
        izquierda = (f"<p class='subhead'>{traducir('Qué atender primero')}</p>"
                     + prioridades(planes, 3, enlace=enlace_planes if len(planes) > 3 else ""))
    else:
        watch = [w for w in (ex.get("watch") or []) if w][:4]
        if watch:
            items = "".join(f"<li>{esc_limpio(w)}</li>" for w in watch)
            izquierda = f"<p class='subhead'>{traducir('Requiere atención')}</p><ul class='bullets'>{items}</ul>"

    positivos = [p for p in (ex.get("positive") or []) if p][:3]
    a_favor = ""
    if positivos:
        a_favor = (f"<div class='a-favor'><b>{traducir('A favor')}</b><ul>"
                   + "".join(f"<li>{esc_limpio(p)}</li>" for p in positivos) + "</ul></div>")
    derecha = ""
    if planes or a_favor:
        derecha = ("<div>" + (f"<p class=subhead>{traducir('Semáforo de frentes')}</p>{semaforo(plan)}" if planes else "")
                   + f"{a_favor}</div>")

    if not (veredicto or izquierda or derecha):
        return ""
    grid = (f"<div class='resumen-grid'><div>{izquierda}</div>{derecha}</div>" if (izquierda or derecha) else "")
    ctx = ctx or {}
    leer = ""
    if planes:
        cierre = (traducir("Arriba, cómo cerró el indicador principal en {mes_b} comparado con {mes_a}.",
                      mes_b=_esc(ctx['mes_b']), mes_a=_esc(ctx['mes_a']))
                  if ctx.get("mes_a") else traducir("Arriba, cómo cerró el indicador principal."))
        leer = (cierre + (" "
                         + traducir("Debajo, los tres frentes más urgentes que detectó el análisis: cada uno trae el dato "
                             "que lo originó y el primer paso para atenderlo. El semáforo cuenta cuántos frentes hay "
                             "de cada tipo.")))
    fuente = _fuente(ctx, _col(ctx["metrica"])) if ctx.get("hoja") and ctx.get("metrica") else ""
    return seccion(sid, titulo, traducir("La conclusión primero: cómo va el resultado y qué conviene hacer."),
                   veredicto + grid, leer=leer, fuente=fuente)


def _concentration_block(dashboard: dict, schema: dict, df: pd.DataFrame | None = None,
                         primary=None, dims=None, ctx: dict | None = None) -> str:
    """Concentración: cuánto pesa cada grupo sobre el total, y cuánto se
    acumula en los primeros. Responde la pregunta que sigue siempre a un
    total ("¿de dónde sale?") y detecta dependencia excesiva de un solo
    grupo, que es un riesgo de negocio real.

    Se apoya en dashboard["performance"], que el motor ya calculaba. Si hay
    más grupos de los que caben, los extremos (top y bottom 10) quedan
    plegados debajo; con pocos grupos la propia tabla ya los muestra todos.
    """
    perf = dashboard.get("performance") or {}
    top = perf.get("top") or []
    total = perf.get("total")
    if not top or not total:
        return ""
    dim_label = _label(schema, perf.get("dimension", ""))
    metric_label = _label(schema, perf.get("metric", ""))
    rows, acumulado = [], 0.0
    mayor = max(float(v) for _, v in top[:10]) or 1.0
    for name, value in top[:10]:
        share = (float(value) / float(total) * 100) if total else 0.0
        acumulado += share
        rows.append(
            f"<tr><td><b>{_esc(clean_display_text(name))}</b></td><td class='num'>{_fmt(value)}</td>"
            f"<td class='num'>{share:.1f}%</td><td class='num muted'>{acumulado:.1f}%</td>"
            f"<td class='barcell'><span class='bar' style='width:{max(float(value) / mayor * 100, 1):.1f}%'></span></td></tr>"
        )
    lider, lider_val = top[0]
    lider_share = (float(lider_val) / float(total) * 100) if total else 0.0
    top3 = sum(float(v) for _, v in top[:3]) / float(total) * 100 if total else 0.0
    groups = perf.get("groups") or len(top)
    # "sobre N valores de X" y no "N Xs": el nombre de la dimensión lo pone
    # el archivo del usuario (Ciudad, Local, Canal...) y pluralizarlo a mano
    # produce cosas como "5 ciudads". Esta forma funciona con cualquier
    # nombre, venga como venga escrito.
    universo = traducir("{groups} valores de {dim_label}", groups=miles(groups), dim_label=_esc(dim_label.lower()))
    if lider_share >= 50:
        tono = "neg"
        veredicto = (traducir("<b>Alta concentración:</b> {lider} concentra el {lider_share}% del total sobre "
                         "{universo}. Una caída ahí arrastra el resultado completo.",
                         lider=_esc(clean_display_text(str(lider))), lider_share=format(lider_share, ".1f"), universo=universo))
    elif top3 >= 70:
        tono = "warn"
        veredicto = (traducir("<b>Concentración moderada-alta:</b> los 3 primeros suman el {top3}% del total, sobre "
                         "{universo}.",
                         top3=format(top3, ".1f"), universo=universo))
    else:
        tono = "pos"
        veredicto = (traducir("<b>Distribución repartida:</b> los 3 primeros suman el {top3}% del total sobre "
                         "{universo}, sin dependencia de un solo grupo.",
                         top3=format(top3, ".1f"), universo=universo))

    extremos = ""
    if df is not None and primary and dims and groups > 10:
        top_df = drilldown_table(df, schema, primary, dims[0], limit=10, ascending=False)
        bottom_df = drilldown_table(df, schema, primary, dims[0], limit=10, ascending=True)

        def _tb_rows(t):
            return "".join(f"<tr><td class='num muted'>{i+1}</td><td>{_esc(r[dims[0]])}</td>"
                           f"<td class='num'>{_fmt(r['Valor'])}</td></tr>" for i, r in t.iterrows())
        if not top_df.empty:
            cab = (f"<thead><tr><th class='num'>#</th><th>{_esc(_label(schema, dims[0]))}</th>"
                   f"<th class='num'>{_esc(_label(schema, primary))}</th></tr></thead>")
            extremos = desplegable(
                traducir("Top 10 y Bottom 10"),
                ("<div class='grid2'><div class='table-card'><p class='subhead'>"
                f"{traducir('Mayor {schema}', schema=_esc(_label(schema, primary).lower()))}</p><table>{cab}"
                f"<tbody>{_tb_rows(top_df)}</tbody></table></div><div class='table-card'><p class='subhead'>"
                f"{traducir('Menor {schema}', schema=_esc(_label(schema, primary).lower()))}</p><table>{cab}"
                f"<tbody>{_tb_rows(bottom_df)}</tbody></table></div></div>"),
                traducir("por {schema}", schema=singular(_label(schema, dims[0]))), sid="top-bottom")

    return seccion(
        "concentracion", traducir("De dónde sale el resultado"),
        traducir("Peso de cada {dim_label} sobre el total de {metric_label}.",
            dim_label=dim_label.lower(), metric_label=metric_label.lower()),
        (f"<div class='callout {tono}'>{veredicto}</div><div class='table-card'><table><thead><tr><th>"
        f"{_esc(dim_label)}</th><th class='num'>{_esc(metric_label)}</th><th class='num'>"
        f"{traducir('% del total')}</th><th class='num'>{traducir('Acumulado')}</th><th>"
        f"{traducir('Peso')}</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>{extremos}"),
        leer=(traducir("Cada fila es un valor de «{dim_label}». «% del total» es la parte de {metric_label} que "
                  "aporta; «Acumulado» va sumando las filas anteriores y muestra cuántos concentran la "
                  "mayor parte. Depender de pocos es un riesgo: si uno cae, arrastra el total.",
                  dim_label=_esc(dim_label), metric_label=_esc(metric_label.lower()))),
        fuente=_fuente(ctx, traducir("{metric_label} por «{dim_label}»", metric_label=_col(metric_label), dim_label=_esc(dim_label))) if ctx else "",
    )


def _statistics_table(dashboard: dict, schema: dict) -> str:
    """Estadística descriptiva por métrica: promedio, mediana, dispersión y
    extremos. Dice si un promedio representa al conjunto o lo distorsiona
    un puñado de valores extremos."""
    stats = dashboard.get("statistics")
    if stats is None or not hasattr(stats, "empty") or stats.empty:
        return ""
    rows = []
    for _, r in stats.head(12).iterrows():
        col = r.get("Columna", "")
        media, mediana = r.get("Media"), r.get("Mediana")
        lectura = ""
        try:
            if pd.notna(media) and pd.notna(mediana) and float(mediana) != 0:
                sesgo = (float(media) - float(mediana)) / abs(float(mediana)) * 100
                if sesgo > 25:
                    lectura = f"<span class='pill warn'>{traducir('Usar mediana')}</span>"
                elif sesgo < -25:
                    lectura = f"<span class='pill warn'>{traducir('Cola baja')}</span>"
                else:
                    lectura = f"<span class='pill pos'>{traducir('Promedio fiable')}</span>"
        except (TypeError, ValueError):
            lectura = ""
        rows.append(
            f"<tr><td><b>{_esc(_label(schema, col))}</b></td><td class='num'>{_fmt(r.get('Media'))}</td>"
            f"<td class='num'>{_fmt(r.get('Mediana'))}</td><td class='num'>{_fmt(r.get('Std'))}</td>"
            f"<td class='num'>{_fmt(r.get('Min'))}</td><td class='num'>{_fmt(r.get('Max'))}</td>"
            f"<td>{lectura}</td></tr>"
        )
    return (
        ("<div class='table-card'><div class='table-scroll'><table><thead><tr><th>"
        f"{traducir('Métrica')}</th><th class='num'>{traducir('Promedio')}</th><th class='num'>"
        f"{traducir('Mediana')}</th><th class='num'>{traducir('Desviación')}</th><th class='num'>"
        f"{traducir('Mínimo')}</th><th class='num'>{traducir('Máximo')}</th><th>{traducir('Lectura')}"
        f"</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div><p class='note'>"
        + traducir("«Usar mediana»: el promedio está inflado por valores altos y no representa el caso "
            "típico.")
        + "</p></div>")
    )


def _anomalies_table(dashboard: dict, schema: dict) -> tuple[str, int]:
    """Valores atípicos detectados. Se muestran los primeros y se dice
    cuántos hay en total: importa el orden de magnitud, no la lista entera."""
    anomalies = dashboard.get("anomalies")
    if anomalies is None or not hasattr(anomalies, "empty") or anomalies.empty:
        return "", 0
    total = len(anomalies)
    rows = []
    for _, r in anomalies.head(12).iterrows():
        rows.append(
            f"<tr><td class='num muted'>{_esc(r.get('fila', ''))}</td>"
            f"<td><b>{_esc(_label(schema, r.get('columna', '')))}</b></td>"
            f"<td class='num'>{_fmt(r.get('valor'))}</td>"
            f"<td><span class='pill'>{_esc(clean_display_text(traducir(str(r.get('tipo', '')))))}</span></td></tr>"
        )
    extra = f"<p class='note'>{traducir('Se muestran 12 de {total}.', total=miles(total))}</p>" if total > 12 else ""
    return (
        ("<div class='table-card'><p class='note' style='margin:0 0 8px'>"
        + traducir("No son errores por definición, pero conviene confirmarlos antes de dar el dato por "
            "bueno.")
        + f"</p><table><thead><tr><th class='num'>{traducir('Fila')}</th><th>{traducir('Columna')}</th>"
        f"<th class='num'>{traducir('Valor')}</th><th>{traducir('Tipo')}</th></tr></thead><tbody>"
        f"{''.join(rows)}</tbody></table>{extra}</div>"),
        total,
    )


def _ya_cubiertos(plan: dict) -> set[str]:
    """Títulos que ya son un plan: no se repiten como hallazgo ni alerta."""
    return {str(p.get("titulo", "")).strip().lower() for p in (plan or {}).get("planes") or []}


# Hallazgos que solo repiten lo que ya dicen las tarjetas KPI y el veredicto
# del resumen: en una presentación, decir dos veces el total resta atención.
_REDUNDANTES = ("Nivel de actividad", "Evolución reciente")


def _findings_html(items: list, cubiertos: set[str], maximo: int = 6, ctx: dict | None = None) -> str:
    """Hallazgos que no se convirtieron en plan: una fila por hallazgo, con el
    dato, sus nombres y qué revisar. La "implicación" larga queda fuera: en
    una presentación se lee el dato y la acción.

    Los títulos que se muestran se agregan a `cubiertos`, para que las
    alertas del anexo no los repitan."""
    filas = []
    for item in items:
        if not isinstance(item, dict):
            continue
        title, finding, action, _ = _insight_text(item)
        if not finding or title.strip().lower() in cubiertos or title.strip().lower() in {traducir(x).lower() for x in _REDUNDANTES}:
            continue
        if ctx and ctx.get("mes_a"):
            finding = finding.replace(traducir("frente al periodo anterior"), traducir("en {mes} frente a {previo}", mes=ctx["mes_b"], previo=ctx["mes_a"]))
        tono = {"positive": "pos", "warning": "warn", "negative": "neg"}.get(item.get("kind"), "")
        accion = f"<p class='action'><b>→</b> {_esc(action)}</p>" if action else ""
        cubiertos.add(title.strip().lower())
        filas.append(f"<article class='finding {tono}'><span class='dot'></span><div><h3>{_esc(title)}</h3>"
                     f"<p>{_esc(finding)}</p>{_evidence_html(item)}{accion}</div></article>")
        if len(filas) >= maximo:
            break
    return f"<div class='findings'>{''.join(filas)}</div>" if filas else ""


def _alerts_table(alerts: list, cubiertos: set[str]) -> str:
    filas = []
    for a in alerts[:10]:
        if not isinstance(a, dict):
            continue
        if str(clean_display_text(a.get("title", ""))).strip().lower() in cubiertos:
            continue
        filas.append(
            f"<tr><td><span class='pill warn'>{_esc(traducir(str(clean_display_text(a.get('severity','')))))}</span></td>"
            f"<td><b>{_esc(clean_display_text(a.get('title','Hallazgo')))}</b><br>"
            f"<span class='muted'>{_esc(clean_display_text(a.get('text','')))}</span>{_evidence_html(a)}</td>"
            f"<td>{_esc(clean_display_text(a.get('action','')))}</td></tr>"
        )
    if not filas:
        return ""
    return ((f"<div class='table-card'><table><thead><tr><th>{traducir('Nivel')}</th><th>"
            f"{traducir('Alerta')}</th><th>{traducir('Qué hacer')}</th></tr></thead><tbody>"
            f"{''.join(filas)}</tbody></table></div>"))


def _quality_html(df, schema, quality, metrics, dims) -> str:
    kpis = "".join(f"<div class='kpi'><div class='kpi-label'>{_esc(c)}</div><div class='kpi-value'>{_esc(v)}</div>"
                   f"<div class='kpi-sub'>{_esc(s)}</div></div>" for c, v, s in quality)
    return ((f"<div class='kpis'>{kpis}</div><p class='note'>"
            + traducir("El motor reconoció {n_metrics} métrica(s), {n_dates} fecha(s), {n_dims} dimensión(es) y "
                "{n_ids} identificador(es). El informe no presupone una estructura fija: cada sección "
                "aparece solo si el archivo da para ella.",
                n_metrics=len(metrics), n_dates=len(schema.get('dates', [])), n_dims=len(dims), n_ids=len(schema.get('ids', [])))
            + "</p>"))


def _cover(kicker: str, titulo: str, lead: str, stats: list[tuple[str, str, str]], meta: list[tuple[str, str]]) -> str:
    stats_html = "".join(f"<div class='cover-stat {tono}'><b>{_esc(v)}</b><span>{_esc(l)}</span></div>"
                         for v, l, tono in stats if v not in (None, ""))
    meta_html = "".join(f"<span>{_esc(l)}: <b>{_esc(v)}</b></span>" for l, v in meta if v)
    return (f"<header class='cover'><div class='cover-kicker'>{_esc(kicker)}</div><h1>{_esc(titulo)}</h1>"
            f"<p class='lead'>{_esc(lead)}</p><div class='cover-stats'>{stats_html}</div>"
            f"<div class='cover-meta'>{meta_html}</div></header>")


def _primary_kpi(kpis: list, schema: dict):
    for k in kpis or []:
        if isinstance(k, dict) and k.get("kind") == "primary":
            return _kpi_value(k), _kpi_label(k, schema)
    return None, None


def build_html_report(df: pd.DataFrame, schema: dict, dashboard: dict, filename: str, sheet: str, scope_label: str | None = None) -> str:
    scope_label = scope_label or traducir("Selección actual")
    generated = _generado()
    metrics = metric_candidates(df, schema)
    dims = dimension_candidates(df, schema)
    primary = dashboard.get("primary_metric") or (metrics[0] if metrics else None)
    quality = _quality_cards(df, schema)
    narrative = _narrative_summary(df, schema, dashboard, primary, dims)
    plan = calcular_planes(df, schema, dashboard)
    cubiertos = _ya_cubiertos(plan)

    # ── Gráficos universales: los dos primeros arriba, el resto al anexo ──
    chart_blocks = _build_charts(df, schema, dashboard, include_geo=True)

    # ── Secciones de decisión (mismas que las pestañas del panel) ──────────
    # Si el informe no tuviera ningún gráfico universal, el primero de estos
    # carga el motor de Plotly: sin él, los demás quedarían en blanco.
    estado_js = {"pendiente": not chart_blocks, "n": len(chart_blocks)}

    def _numerar() -> int:
        estado_js["n"] += 1
        return estado_js["n"]

    def _bloque(titulo, subtitulo, fig, numero) -> str:
        incluir = estado_js["pendiente"]
        estado_js["pendiente"] = False
        return _chart_block(titulo, subtitulo, fig, numero, include_js=incluir)

    def _seguro(fn) -> str:
        try:
            return fn() or ""
        except Exception:
            return ""

    ctx = _contexto(df, schema, dashboard, filename, sheet, scope_label)

    def _fuente_de(columnas: str = "") -> str:
        return _fuente(ctx, columnas)

    gerencia_html = _seguro(lambda: bloque_gerencia(plan.get("gerencia"), fuente=_fuente_de))
    planes_html = _seguro(lambda: bloque_planes(df, schema, dashboard, plan, fuente=_fuente_de))
    estrategia_html = _seguro(lambda: bloque_estrategia(df, schema, fuente=_fuente_de))
    cuadro_html = _seguro(lambda: bloque_cuadro_comparativo(df, schema, primary, _bloque, _numerar, fuente=_fuente_de))
    cambio_html = _seguro(lambda: bloque_cambio_periodos(df, schema, primary, _bloque, _numerar, fuente=_fuente_de))

    resumen_html = _resumen_block(dashboard, plan, ctx=ctx)
    kpis = dashboard.get("kpis") or []
    kpi_cards = _kpis_html(kpis, schema, n_registros=len(df))
    indicadores_html = seccion(
        "resumen", traducir("Indicadores clave"),
        (traducir("Las cifras generales de {metrica} en todo el periodo analizado ({periodo_corto}).",
             metrica=ctx['metrica'].lower(), periodo_corto=ctx['periodo_corto'])
         if ctx.get("metrica") else traducir("Las cifras generales del periodo analizado.")),
        (f"<div class='kpis'>{kpi_cards}</div>" if kpi_cards else "")
        + (f"<div class='grid2' id='vista-principal' style='margin-top:14px'>{''.join(chart_blocks[:2])}</div>"
           if chart_blocks else ""),
        leer=traducir("Cada tarjeta dice debajo cómo se calculó su cifra. Los gráficos muestran la evolución "
                 "mes a mes y cómo se reparte el resultado entre los grupos."),
        fuente=_fuente(ctx, _col(ctx["metrica"]) if ctx.get("metrica") else ""),
    )
    concentracion_html = _concentration_block(dashboard, schema, df, primary, dims, ctx=ctx)
    hallazgos = _findings_html(dashboard.get("insights") or [], cubiertos, ctx=ctx)
    hallazgos_html = (seccion(
        "lectura", traducir("Otros hallazgos"), traducir("Patrones que detectó el análisis y que no necesitan un plan propio."), hallazgos,
        leer=traducir("El punto de color indica el tipo: verde es favorable, ámbar pide atención y gris es "
                 "informativo. Bajo cada hallazgo, los nombres y cifras que lo sustentan y, tras la "
                 "flecha, qué revisar."),
        fuente=_fuente(ctx) + f" {traducir('· Hallazgos generados por el análisis automático de la hoja.')}",
    ) if hallazgos else "")

    # ── Anexo plegado ──
    stats_html = _statistics_table(dashboard, schema)
    anomalies_html, n_atipicos = _anomalies_table(dashboard, schema)
    alerts_html = _alerts_table(dashboard.get("alerts") or [], cubiertos)
    otros = "".join(chart_blocks[2:])
    anexo_items = [
        ("estadistica", traducir("Estadística descriptiva"), stats_html, traducir("valor típico, dispersión y extremos de cada columna numérica")),
        ("atipicos", traducir("Valores atípicos"), anomalies_html, traducir("{n_atipicos} registros fuera de lo normal", n_atipicos=miles(n_atipicos)) if n_atipicos else ""),
        ("alertas", traducir("Otras alertas"), alerts_html, ""),
        ("graficos", traducir("Otros gráficos"), f"<div class='grid2'>{otros}</div>" if otros else "", traducir("{n_chart_blocks} vistas adicionales", n_chart_blocks=len(chart_blocks[2:]))),
        ("calidad", traducir("Calidad del dato"), _quality_html(df, schema, quality, metrics, dims), traducir("puntaje {quality}", quality=quality[0][1])),
    ]
    anexo_items = [a for a in anexo_items if a[2]]
    anexo_html = seccion(
        "anexo", traducir("Anexo técnico"), traducir("Material de soporte para quien quiera verificar las cifras."),
        "".join(desplegable(t, c, d, sid=sid) for sid, t, c, d in anexo_items),
        leer=traducir("Cada bloque se abre con un clic. Al imprimir o guardar en PDF salen todos desplegados."),
        fuente=_fuente(ctx),
    )

    # ── Orden del documento = orden del menú ──
    # (grupo, id, etiqueta del menú, qué dice en la agenda, html)
    cuerpo_secciones = [
        (traducir("Resumen"), "lectura-ejecutiva", traducir("Resumen para decidir"), traducir("Cómo cerró el resultado y los tres frentes más urgentes."), resumen_html),
        (traducir("Resumen"), "resumen", traducir("Indicadores clave"), traducir("Las cifras generales y su evolución mes a mes."), indicadores_html),
        (traducir("Decisión"), "por-que", traducir("Por qué y qué atacar"), traducir("Dónde nació el cambio, con qué palanca y qué vale más atacar."), gerencia_html),  # idioma: no
        (traducir("Decisión"), "planes", traducir("Planes de mejora"), traducir("Qué hacer, en orden de urgencia, con pasos concretos."), planes_html),
        (traducir("Decisión"), "estrategia", traducir("Estrategia por canal"), traducir("Cuánto pesa cada canal, hacia dónde va y qué jugada le toca."), estrategia_html),
        (traducir("Decisión"), "cuadro-comparativo", traducir("Cómo va cada uno"), traducir("Cada uno contra su meta o contra el promedio del grupo."), cuadro_html),
        (traducir("Decisión"), "cambio-periodos", traducir("Qué cambió y quién lo explica"), traducir("Quién sumó y quién restó entre los dos últimos meses."), cambio_html),
        (traducir("Contexto"), "concentracion", traducir("De dónde sale el resultado"), traducir("Cuánto depende el total de unos pocos."), concentracion_html),
        (traducir("Contexto"), "lectura", traducir("Otros hallazgos"), traducir("Patrones adicionales que detectó el análisis."), hallazgos_html),
        (traducir("Anexo"), "anexo", traducir("Anexo técnico"), traducir("Estadística, atípicos, alertas y calidad del dato."), anexo_html),
    ]
    agenda = [(etiqueta, desc) for _, _, etiqueta, desc, contenido in cuerpo_secciones if contenido]
    contexto_html = _contexto_block(ctx, agenda)
    cuerpo_secciones.insert(0, (traducir("Resumen"), "contexto", traducir("Sobre este informe"), "", contexto_html))

    grupos: dict[str, list] = {}
    for grupo, sid, etiqueta, _, contenido in cuerpo_secciones:
        if contenido:
            grupos.setdefault(grupo, []).append((sid, etiqueta))
    nav_html = nav(list(grupos.items()), traducir("Informe analítico"), sheet)

    valor, etiqueta_valor = _primary_kpi(kpis, schema)
    ex = dashboard.get("executive") or {}
    cambio = ex.get("change")
    criticos = sum(1 for p in plan.get("planes") or [] if p.get("estado") == "critico")
    stats = [
        (valor, traducir("{metrica} del periodo", metrica=etiqueta_valor or traducir("Indicador principal")), ""),
        ((f"{'▲' if cambio > 0 else '▼' if cambio < 0 else '='} {abs(cambio):.1f}%" if cambio is not None else None),
         f"{ctx['mes_b']} vs {ctx['mes_a']}" if ctx.get("mes_a") else traducir("vs periodo anterior"), _status(dashboard)),
        (miles(len(df)), traducir("Registros analizados"), ""),
        (str(criticos) if plan.get("planes") else None,
         tn(criticos, "Frente crítico", "Frentes críticos"), "neg" if criticos else "pos"),
    ]
    cover = _cover(traducir("{nombre_app} · Informe ejecutivo", nombre_app=NOMBRE_APP), sheet, narrative, stats,
                   [(traducir("Archivo"), filename), (traducir("Alcance"), _alcance(scope_label)), (traducir("Periodo"), ctx["periodo"]),
                    *([(traducir("Mes sin sumar"), ctx["mes_fuera"])] if ctx["mes_fuera"] else []),
                    (traducir("Generado"), generated)])
    cuerpo = (cover + "".join(c for *_, c in cuerpo_secciones if c)
              + ("<footer class='footer'>"
                + traducir("Generado por {nombre_app} · El contenido se adapta a la estructura real del Excel.",
                    nombre_app=NOMBRE_APP)
                + "</footer>"))
    return documento(traducir("Informe ejecutivo — {sheet} · {filename}", sheet=sheet, filename=filename), cuerpo, nav_html)


def _workbook_sheet_summary(sheet_name: str, df: pd.DataFrame, profile: dict) -> dict:
    schema = profile.get("schema", {}) if isinstance(profile, dict) else {}
    dashboard = build_dashboard(df, profile)
    metrics = metric_candidates(df, schema)
    dims = dimension_candidates(df, schema)
    quality = _quality_cards(df, schema)
    primary = dashboard.get("primary_metric") or (metrics[0] if metrics else None)
    total_value = None
    if primary and primary in df.columns:
        vals = pd.to_numeric(df[primary], errors="coerce")
        if vals.notna().any():
            total_value = vals.sum()
    return {
        "sheet": sheet_name,
        "df": df,
        "profile": profile,
        "schema": schema,
        "dashboard": dashboard,
        "metrics": metrics,
        "dims": dims,
        "quality": quality,
        "primary": primary,
        "total_value": total_value,
        "plan": calcular_planes(df, schema, dashboard),
    }


def build_workbook_html_report(workbook: dict) -> str:
    """Informe de todo el libro, independiente de los filtros activos.

    Abre con un tablero de una fila por hoja (cómo va, cuánto cambió, cuántos
    frentes críticos tiene) y las prioridades de todo el libro. Después, cada
    hoja muestra sus cifras, sus dos gráficos principales y qué hacer; el
    análisis completo de cada hoja queda plegado debajo.
    """
    generated = _generado()
    filename = workbook.get("filename", "Excel")
    sheets = workbook.get("sheets", {}) or {}
    reports = []
    for sheet_name, item in sheets.items():
        if not isinstance(item, dict):
            continue
        frame = item.get("processed")
        profile = item.get("profile") or {}
        if not isinstance(frame, pd.DataFrame) or frame.empty:
            continue
        try:
            reports.append(_workbook_sheet_summary(sheet_name, frame, profile))
        except Exception:
            # One malformed sheet must not prevent the rest of the workbook report.
            continue

    total_rows = sum(len(r["df"]) for r in reports)

    # Workbook-level quality is presented as a weighted view of all usable sheets.
    if reports:
        weighted_quality = sum(r["quality"][0][1].split("/")[0] and float(r["quality"][0][1].split("/")[0]) * len(r["df"]) for r in reports) / max(total_rows, 1)
    else:
        weighted_quality = 0.0

    used_slugs: dict = {}
    for r in reports:
        # Id único por hoja para el ancla del menú, incluso si dos hojas
        # comparten un nombre muy parecido tras normalizarlo.
        base_slug = _slug(r["sheet"])
        used_slugs[base_slug] = used_slugs.get(base_slug, 0) + 1
        r["_anchor"] = base_slug if used_slugs[base_slug] == 1 else f"{base_slug}-{used_slugs[base_slug]}"

    # ── Tablero por hoja: una fila por hoja, lo que un director mira primero ──
    board_rows = []
    todas_prioridades = []
    for r in reports:
        d, schema = r["dashboard"], r["schema"]
        ex = d.get("executive") or {}
        r["_ctx"] = _contexto(r["df"], schema, d, filename, r["sheet"], traducir("Hoja completa (sin filtros)"))
        planes = (r["plan"] or {}).get("planes") or []
        criticos = sum(1 for p in planes if p.get("estado") == "critico")
        atencion = sum(1 for p in planes if p.get("estado") == "atencion")
        for p in planes:
            if p.get("estado") in {"critico", "atencion"}:
                todas_prioridades.append({**p, "_hoja": r["sheet"]})
        cambio = ex.get("change")
        cambio_html = (f"<span class='kpi-delta {_status(d)}'>{'▲' if cambio > 0 else '▼' if cambio < 0 else '='} "
                       f"{abs(cambio):.1f}%</span>" if cambio is not None else "<span class='muted'>—</span>")
        frentes = []
        if criticos:
            frentes.append(f"<span class='pill neg'>{tn(criticos, '{n} crítico', '{n} críticos')}</span>")
        if atencion:
            frentes.append(f"<span class='pill warn'>{traducir('{atencion} en observación', atencion=atencion)}</span>")
        if not frentes:
            frentes.append(f"<span class='pill pos'>{traducir('Sin alertas')}</span>")
        metrica = _label(schema, r["primary"]) if r["primary"] else traducir("Sin métrica principal")
        board_rows.append(
            (f"<tr><td><b>{_esc(r['sheet'])}</b><br><span class='muted'>"
            + traducir("{n_df} registros · {metrica}", n_df=miles(len(r['df'])), metrica=_esc(metrica))
            + f"</span></td><td>{_esc(_titular(ex, r['_ctx'])[0] or '—')}</td><td class='num'>"
            f"{_fmt(r['total_value']) if r['total_value'] is not None else '—'}</td><td class='num'>"
            f"{cambio_html}</td><td>{' '.join(frentes)}</td><td><a class='go' href='#{r['_anchor']}'>"
            f"{traducir('Ver →')}</a></td></tr>")
        )
    orden = {"critico": 0, "atencion": 1}
    todas_prioridades.sort(key=lambda p: orden.get(p.get("estado"), 2))

    sin_hojas = f"<tr><td colspan=6>{traducir('No se encontraron hojas analizables.')}</td></tr>"
    tablero_html = seccion(
        "resumen-libro", traducir("Tablero por hoja"), traducir("Cómo va cada hoja del libro y cuántos frentes abiertos tiene."),
        f"<div class='table-card'><div class='table-scroll'><table><thead><tr><th>{traducir('Hoja')}</th>"
        f"<th>{traducir('Lectura')}</th><th class='num'>{traducir('Total principal')}</th>"
        f"<th class='num'>{traducir('Cambio')}</th><th>{traducir('Frentes')}</th><th></th></tr></thead>"
        f"<tbody>{''.join(board_rows) or sin_hojas}</tbody></table></div></div>",
        leer=traducir("Una fila por hoja. «Lectura» es el veredicto de su indicador principal, «Cambio» "
                 "compara su último mes con datos contra el anterior y «Frentes» cuenta los asuntos "
                 "críticos o en observación que encontró el análisis. «Ver →» lleva al detalle de la hoja."),
        fuente=traducir("{filename} · {n_reports} hoja(s) con datos · {total_rows} registros · sin filtros",
                   filename=_esc(filename), n_reports=miles(len(reports)), total_rows=miles(total_rows)),
    )
    prioridades_html = ""
    if todas_prioridades:
        prioridades_html = seccion(
            "hallazgos", traducir("Prioridades del libro"), traducir("Los frentes críticos y en observación de todas las hojas, en orden de atención."),
            prioridades(todas_prioridades, 6, con_hoja=True)
            + (("<p class='note'>"
               + traducir("Y {n_todas_prioridades} frente(s) más en el detalle de cada hoja.",
                   n_todas_prioridades=len(todas_prioridades) - 6)
               + "</p>")
               if len(todas_prioridades) > 6 else ""),
            leer=traducir("Cada fila es un frente de trabajo; la etiqueta roja indica la hoja de donde sale. "
                     "Debajo del título, el dato que lo originó y el primer paso para atenderlo."),
            fuente=traducir("{filename} · frentes generados por el análisis automático de cada hoja",
                       filename=_esc(filename)),
        )

    # ── Detalle por hoja ──
    sheet_sections = []
    chart_counter = 0
    # El motor de Plotly viaja en el PRIMER gráfico que se dibuje en todo el
    # documento, sea de la hoja que sea: si la primera hoja no tiene gráficos,
    # lo lleva el primero de la siguiente sección que sí los tenga.
    motor = {"pendiente": True}
    for r in reports:
        d = r["dashboard"]
        schema = r["schema"]
        df = r["df"]
        sheet_id = r["_anchor"]
        plan = r["plan"] or {}
        cubiertos = _ya_cubiertos(plan)
        ctx_h = r["_ctx"]

        def _fuente_hoja(columnas: str = "", _c=ctx_h) -> str:
            return _fuente(_c, columnas)

        kpi_html = _kpis_html(d.get("kpis") or [], schema, 4, n_registros=len(df))
        if not kpi_html:
            kpi_html = (f"<div class='kpi'><div class='kpi-label'>{traducir('Registros')}</div><div class='kpi-value'>"
                       f"{miles(len(df))}</div></div>")

        charts = _build_charts(df, schema, d, include_geo=True, incluir_motor=motor["pendiente"])
        if charts:
            motor["pendiente"] = False
        chart_counter += len(charts)
        primary_charts_html = "".join(charts[:2])
        secondary_charts_html = "".join(charts[2:8])

        # Mismas secciones de decisión que el informe individual, una por hoja.
        def _bloque_hoja(titulo, subtitulo, fig, numero):
            incluir = motor["pendiente"]
            motor["pendiente"] = False
            return _chart_block(titulo, subtitulo, fig, numero, include_js=incluir)

        def _numerar_hoja():
            nonlocal chart_counter
            chart_counter += 1
            return chart_counter

        secciones_hoja = []
        for constructor in (
            lambda: bloque_gerencia(plan.get("gerencia"), fuente=_fuente_hoja),
            lambda: bloque_planes(df, schema, d, plan, fuente=_fuente_hoja),
            lambda: bloque_estrategia(df, schema, fuente=_fuente_hoja),
            lambda: bloque_cuadro_comparativo(df, schema, r["primary"], _bloque_hoja, _numerar_hoja, fuente=_fuente_hoja),
            lambda: bloque_cambio_periodos(df, schema, r["primary"], _bloque_hoja, _numerar_hoja, fuente=_fuente_hoja),
            lambda: _concentration_block(d, schema, df, r["primary"], r["dims"], ctx=ctx_h),
        ):
            try:
                bloque = constructor()
            except Exception:
                bloque = ""
            if bloque:
                # El ancla ya la usa la sección del informe individual; en el
                # libro hay una por hoja, así que se hace única.
                bloque = bloque.replace('<section class="section" id="', f'<section class="section" id="{sheet_id}-', 1)
                bloque = bloque.replace('id="top-bottom"', f'id="{sheet_id}-top-bottom"')
                secciones_hoja.append(bloque)
        hallazgos = _findings_html(d.get("insights") or [], cubiertos, 4, ctx=ctx_h)
        if hallazgos:
            secciones_hoja.append(seccion(f"{sheet_id}-lectura", traducir("Otros hallazgos"),
                                          traducir("Patrones que detectó el análisis y que no necesitan un plan propio."), hallazgos,
                                          fuente=_fuente(ctx_h)))
        if secondary_charts_html:
            secciones_hoja.append(seccion(f"{sheet_id}-graficos", traducir("Otros gráficos"), "",
                                          f"<div class='grid2'>{secondary_charts_html}</div>"))
        secciones_hoja.append(seccion(f"{sheet_id}-calidad", traducir("Calidad del dato"), "",
                                      _quality_html(df, schema, r["quality"], r["metrics"], r["dims"])))

        ex = d.get("executive") or {}
        titular, detalle = _titular(ex, ctx_h)
        que_hacer = prioridades((plan.get("planes") or []), 3)
        status_pill = {"pos": f"<span class='pill pos'>{traducir('Mejora')}</span>", "neg": f"<span class='pill neg'>{traducir('Declive')}</span>"}.get(_status(d), "")
        sheet_sections.append(
            (f"<section class='sheet-section' id='{sheet_id}'><div class='sheet-heading'><div>"
            f"<span class='kicker'>{traducir('Hoja')}</span><h2>{_esc(r['sheet'])}</h2><p>"
            + traducir("{n_df} registros · {n_columns} columnas · {periodo}",
                n_df=miles(len(df)), n_columns=miles(len(df.columns)), periodo=_esc(ctx_h['periodo'])))
            + (f" {traducir('· indicador principal: «{metrica}»', metrica=_esc(ctx_h['metrica']))}" if ctx_h.get("metrica") else "")
            + (f"<br><b>{_esc(ctx_h['mes_fuera'])}</b>" if ctx_h.get("mes_fuera") else "")
            + f"</p></div>{status_pill}</div>"
            + (f"<div class='verdict {_status(d)}'><div><h3>{_esc(titular)}</h3>"
               f"<p>{_esc(detalle)}</p></div>{_delta_html(d)}</div>" if ex.get("headline") else "")
            + f"<div class='kpis' style='margin-top:12px'>{kpi_html}</div>"
            + (f"<div class='grid2' style='margin-top:12px'>{primary_charts_html}</div>" if primary_charts_html else "")
            + ((f"<div style='margin-top:16px'><p class='subhead'>{traducir('Qué hacer en esta hoja')}</p>"
               f"{que_hacer}</div>") if que_hacer else "")
            + desplegable(traducir("Análisis completo de esta hoja"), "".join(secciones_hoja),
                          traducir("plan, comparativos, cambios, hallazgos y calidad"), sid=f"{sheet_id}-detalle")  # idioma: no
            + f"<p class='fuente'>{traducir('<b>Fuente</b> {ctx_h}', ctx_h=_fuente(ctx_h))}</p>"
            + "</section>"
        )

    hojas_txt = ", ".join(r["sheet"] for r in reports[:6]) + (f" {traducir('y {n_reports} más', n_reports=len(reports) - 6)}" if len(reports) > 6 else "")
    ctx_libro = {"archivo": filename, "hoja": "", "registros": total_rows, "periodo": "", "alcance": "",
                 "metrica": None, "dim": None, "mes_a": None, "meta_col": None, "suma": True}
    agenda = ([(traducir("Tablero por hoja"), traducir("Cómo va cada hoja, en una fila, con sus frentes abiertos."))]
              + ([(traducir("Prioridades del libro"), traducir("Los frentes más urgentes de todas las hojas juntas."))] if prioridades_html else [])
              + [(traducir("Hoja «{sheet}»", sheet=r['sheet']), traducir("Veredicto, cifras, gráficos y qué hacer; el análisis completo va plegado."))
                 for r in reports])
    contexto_html = _contexto_block(
        ctx_libro, agenda,
        extra_mide=[traducir("Cada hoja se analiza por separado, con su propio indicador principal (el que aparece en "
                        "el tablero)."),
                    traducir("En cada hoja se compara su último mes con datos contra el mes anterior; el veredicto de "
                        "cada una nombra los meses que compara."),
                    traducir("Este informe no usa los filtros de la app: cada hoja se analiza completa.")],
        datos=[(traducir("Archivo"), filename), (traducir("Hojas"), hojas_txt), (traducir("Registros"), traducir("{total_rows} en total", total_rows=miles(total_rows))),
               (traducir("Filtros"), traducir("Ninguno: cada hoja completa"))],
    )
    nav_html = nav(
        [(traducir("Libro"), [("contexto", traducir("Sobre este informe")), ("resumen-libro", traducir("Tablero por hoja"))]
          + ([("hallazgos", traducir("Prioridades del libro"))] if prioridades_html else [])),
         (traducir("Hojas"), [(r["_anchor"], r["sheet"]) for r in reports])],
        traducir("Informe del libro"), filename,
    )
    criticos_total = sum(1 for r in reports for p in (r["plan"] or {}).get("planes") or [] if p.get("estado") == "critico")
    cover = _cover(
        traducir("{nombre_app} · Informe general", nombre_app=NOMBRE_APP),
        traducir("Resumen de todo el Excel"),
        traducir("Lectura completa del libro, sin depender de los filtros activos: cómo va cada hoja, qué "
            "atender primero y el detalle de cada una."),
        [(miles(len(reports)), traducir("Hojas con datos"), ""), (miles(total_rows), traducir("Registros"), ""),
         (str(criticos_total), traducir("Frentes críticos"), "neg" if criticos_total else "pos"),
         (f"{weighted_quality:.0f}/100", traducir("Calidad del dato"), "")],
        [(traducir("Archivo"), filename), (traducir("Generado"), generated)],
    )
    cuerpo = (cover + contexto_html + tablero_html + prioridades_html
              + ("".join(sheet_sections) or f"<section class=\"section\"><div class=\"empty\">{traducir('No se encontraron hojas con datos analizables.')}</div></section>")
              + ("<footer class='footer'>"
                + traducir("Generado por {nombre_app} · Resumen del libro completo · Los análisis se adaptan a cada "
                    "hoja.",
                    nombre_app=NOMBRE_APP)
                + "</footer>"))
    return documento(traducir("Informe general del Excel — {filename}", filename=filename), cuerpo, nav_html)


def build_comparison_html_report(comparison: dict, filters_summary: str | None = None) -> str:
    """Informe HTML de la vista "Comparativa": qué cambió entre N archivos,
    con los mismos filtros que el usuario tenga aplicados en pantalla. No es
    una foto del dashboard: se reconstruye de forma independiente, igual que
    los otros informes.
    """
    import plotly.express as px
    from core.comparison_engine import combined_records_table

    filters_summary = filters_summary or traducir("Sin filtros aplicados")
    files = comparison.get("files", [])
    generated = _generado()

    kpi_cards = []
    subieron = bajaron = 0
    for m in comparison.get("recent_metrics", []):
        cp = m["cambio_pct"]
        cp_txt = "—" if cp is None else f"{'▲' if cp > 0 else '▼' if cp < 0 else '='} {abs(cp):.1f}%"
        tone = "pos" if (cp or 0) > 0 else ("neg" if (cp or 0) < 0 else "")
        subieron += (cp or 0) > 0
        bajaron += (cp or 0) < 0
        kpi_cards.append(
            (f"<div class='kpi'><div class='kpi-label'>{_esc(m['nombre'])}</div><div class='kpi-value'>"
            f"{_fmt(m['actual'])}</div><div class='kpi-delta {tone}'>"
            f"{traducir('{cp_txt} vs. anterior', cp_txt=cp_txt)}</div></div>")
        )

    tonos = {"positive": "pos", "warning": "warn"}
    signals = comparison.get("signals", [])
    signals_html = "".join(
        f"<article class='finding {tonos.get(s['tipo'], '')}'><span class='dot'></span><div>"
        f"<p>{_esc(clean_display_text(s['texto']))}</p></div></article>"
        for s in signals[:6]
    )
    if len(signals) > 6:
        signals_html += desplegable(traducir("{n_signals} lectura(s) más", n_signals=len(signals) - 6), "".join(
            f"<article class='finding {tonos.get(s['tipo'], '')}'><span class='dot'></span><div>"
            f"<p>{_esc(clean_display_text(s['texto']))}</p></div></article>" for s in signals[6:]))

    dim_tables = []
    for dr in comparison.get("dimension_results", [])[:4]:
        t = dr["table"]
        # Se separa por signo: con pocas categorías, "las 5 que más bajaron"
        # incluía algunas que en realidad subieron.
        up = t[t["cambio"] > 0].sort_values("cambio", ascending=False).head(5)
        down = t[t["cambio"] < 0].sort_values("cambio", ascending=True).head(5)

        def _rows(sub):
            if sub.empty:
                return f"<tr><td colspan=4 class='muted'>{traducir('Ninguna.')}</td></tr>"
            out = []
            for _, r in sub.iterrows():
                cp = r["cambio_pct"]
                cp_txt = "—" if pd.isna(cp) else f"{cp:+.1f}%"
                tono = "" if pd.isna(cp) else ("pos" if cp > 0 else "neg" if cp < 0 else "")
                out.append(
                    f"<tr><td>{_esc(r['categoria'])}</td><td class='num'>{_fmt(r['anterior'])}</td>"
                    f"<td class='num'>{_fmt(r['actual'])}</td><td class='num'><span class='kpi-delta {tono}'>{cp_txt}</span></td></tr>"
                )
            return "".join(out)
        cab = (f"<thead><tr><th>{traducir('Categoría')}</th><th class='num'>{traducir('Antes')}</th>"
              f"<th class='num'>{traducir('Ahora')}</th><th class='num'>{traducir('Variación')}</th></tr>"
              "</thead>")
        dim_tables.append(
            (f"<div class='table-card'><h3 style='margin:0 0 10px;font-size:14.5px'>{_esc(dr['dimension'])}"
            f" · {_esc(dr['metric'])}</h3><div class='grid2'><div><p class='subhead'>"
            f"{traducir('Mayor mejora')}</p><table>{cab}<tbody>{_rows(up)}</tbody></table></div><div>"
            f"<p class='subhead'>{traducir('Mayor caída')}</p><table>{cab}<tbody>{_rows(down)}</tbody>"
            "</table></div></div></div>")
        )

    chart_blocks = []
    for i, h in enumerate(comparison.get("history", [])[:6]):
        series = h["serie"]
        fig = px.line(series, x="periodo", y="valor", markers=True)  # idioma: no
        fig.update_layout(
            height=300, margin=dict(l=10, r=20, t=10, b=10),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            xaxis_title=None, yaxis_title=None, font=dict(family="Inter,Segoe UI,Arial,sans-serif", size=12),
        )
        fig.update_yaxes(automargin=True, tickformat="~s", gridcolor="#eef2f7")
        fig.update_xaxes(automargin=True, showgrid=False)
        fig.update_traces(line_color="#4f46e5", marker_color="#4f46e5")
        chart_blocks.append(_chart_block(traducir("Evolución · {metrica}", metrica=h['metrica']), traducir("{operacion} por archivo comparado", operacion=h['operacion']), fig, i + 1, include_js=(i == 0)))

    matches = comparison.get("matches", [])
    match_rows = "".join(
        f"<tr><td>{_esc(m['a'])}</td><td>{_esc(m['b'])}</td><td class='num'>{m['score']*100:.0f}%</td><td>{_esc(_pretty_technical_safe(m.get('concept','')))}</td></tr>"
        for m in matches
    )

    records = combined_records_table(files, max_rows=300)
    records_html = ""
    if not records.empty:
        total_real = sum(len(f["df"]) for f in files)
        head_cols = "".join(f"<th>{_esc(c)}</th>" for c in records.columns)
        body_rows = "".join(
            "<tr>" + "".join(f"<td>{_esc(v) if pd.notna(v) else '—'}</td>" for v in row) + "</tr>"
            for row in records.itertuples(index=False)
        )
        note = (traducir("Primeros {n_records} de {total_real} registros. El CSV completo se descarga desde la "
                    "app.",
                    n_records=miles(len(records)), total_real=miles(total_real))
                if total_real > len(records) else traducir("{n_records} registros.", n_records=miles(len(records))))
        records_html = (f"<div class='table-card'><p class='note' style='margin:0 0 8px'>{note}</p>"
                        f"<div class='table-scroll'><table><thead><tr>{head_cols}</tr></thead><tbody>{body_rows}</tbody></table></div></div>")

    sin_pares = f"<tr><td colspan=4>{traducir('No se encontraron variables equivalentes.')}</td></tr>"
    secciones = [
        seccion("resumen", traducir("Resumen de cambios"), traducir("Cada métrica comparable, en el último archivo frente al anterior."),
                f"<div class='kpis'>{''.join(kpi_cards)}</div>" if kpi_cards
                else (f"<div class='empty'>{traducir('No se encontraron métricas comparables entre los archivos.')}"
                     "</div>")),
        seccion("lectura", traducir("Qué cambió"), traducir("Lo que más se movió entre archivos."), f"<div class='findings'>{signals_html}</div>") if signals_html else "",
        seccion("categorias", traducir("Quién mejoró y quién cayó"), traducir("Hasta cinco categorías que subieron y cinco que bajaron, por dimensión."),
                "".join(dim_tables)) if dim_tables else "",
        seccion("evolucion", traducir("Evolución a través de los archivos"), "",
                f"<div class='grid2'>{''.join(chart_blocks)}</div>") if chart_blocks else "",
        seccion("anexo", traducir("Anexo"), "",
                desplegable(traducir("Registros detallados"), records_html, "")
                + desplegable(traducir("Variables que se cruzaron entre archivos"),
                              f"<div class='table-card'><table><thead><tr><th>{traducir('Columna (primer archivo)')}</th>"
                              f"<th>{traducir('Equivalente (último)')}</th><th class='num'>{traducir('Coincidencia')}</th>"
                              f"<th>{traducir('Tipo')}</th></tr></thead><tbody>{match_rows or sin_pares}</tbody></table></div>",
                              traducir("{n_matches} variables", n_matches=len(matches)))),
    ]
    cover = _cover(
        traducir("{nombre_app} · Informe comparativo", nombre_app=NOMBRE_APP),
        traducir("Qué cambió entre {n_files} archivos", n_files=len(files)),
        " → ".join(clean_display_text(f["label"]) for f in files) or traducir("Comparación de archivos"),
        [(str(len(files)), traducir("Archivos"), ""), (str(subieron), traducir("Métricas al alza"), "pos" if subieron else ""),
         (str(bajaron), traducir("Métricas a la baja"), "neg" if bajaron else "")],
        [(traducir("Filtros"), _alcance(filters_summary)), (traducir("Generado"), generated)],
    )
    cuerpo = (cover + "".join(secciones)
              + ("<footer class='footer'>"
                + traducir("Generado por {nombre_app} · Refleja los filtros activos al exportar.", nombre_app=NOMBRE_APP)
                + "</footer>"))
    return documento(traducir("Informe comparativo — {n_files} archivos", n_files=len(files)), cuerpo)


def _pretty_technical_safe(value: str) -> str:
    try:
        from ui.labels import pretty_technical
        return pretty_technical(value)
    except Exception:
        return str(value)
