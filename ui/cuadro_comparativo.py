"""Pestaña "📊 Cuadro comparativo": varios elementos, la misma vara, un vistazo.

El cálculo vive en `core/cuadro_comparativo.py`; aquí solo se pinta. El orden
de la pantalla es el de la pregunta "¿cómo va cada uno?":

1. Qué se compara: por qué columna, con qué métrica y a quiénes.
1b. La base de la comparación en palabras: a quiénes, qué se mide, contra
   qué, en qué periodo, cómo se lee el color y con cuántos registros. Sin
   esto el ranking decía quién iba primero pero no "primero en qué".
2. Cuatro tarjetas: quién va primero, quién va último, la distancia entre
   ellos y cuántos están bien.
3. El gráfico de cómo va cada uno, con la meta o el promedio como línea de
   referencia, y su evolución mes a mes si el archivo tiene fechas.
4. El cuadro con todas las cifras y el veredicto de cada uno en palabras.
5. La lectura: las conclusiones con nombre y cifra.

Los colores dicen lo mismo que la columna Estado —verde bien, ámbar cerca,
rojo mal— para que se lea igual sin distinguir colores.
"""
from __future__ import annotations

import html

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core.cuadro_comparativo import (UMBRAL_PROMEDIO, base_de_comparacion,
                                     opciones_de_comparacion)
from core.diagnostics import METRICA_CONTEO, _fmt, miles
from core.filter_engine import describir_regla
from ui.components.cards import kpi_card
from ui.components.charts import chart_card, empty_state
from ui.components.section import section_header
from visualization.charts import CATEGORY_PALETTE, _base, metric_candidates, realzar_barras

# Misma paleta de salud que la Estrategia por canal (ui/comercial.py).
COLOR_TONO = {"bueno": "#22A06B", "medio": "#F59E0B", "malo": "#E4002B"}
ICONO_TONO = {"bueno": "🟢", "medio": "🟡", "malo": "🔴"}
_ETIQUETA_CONTEO = "Cantidad de registros"
# Margen inferior de los gráficos. La caja .stPlotlyChart del tema suma
# relleno sobre la altura de la figura y, con el margen corto de _base, las
# etiquetas del eje de abajo quedaban cortadas a la mitad.
_MARGEN_EJE = 44


def _pct(v, signo=False) -> str:
    if v is None or pd.isna(v):
        return "—"
    return f"{v:+.1f}%" if signo else f"{miles(v)}%"


def _css() -> None:
    # Solo variables del tema: así el bloque se ve bien en Claro y en Oscuro.
    st.markdown(
        """
        <style>
        .cuadro-base{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius-md);
          padding:14px 16px 12px;margin:6px 0 14px;box-shadow:var(--shadow-sm)}
        .cuadro-base-titulo{font-size:10.5px;font-weight:800;letter-spacing:.09em;text-transform:uppercase;
          color:var(--muted);margin-bottom:10px}
        /* Tres columnas: las seis preguntas quedan en dos filas parejas. */
        .cuadro-base-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px 22px}
        @media (max-width:900px){.cuadro-base-grid{grid-template-columns:1fr}}
        .cuadro-base-item{display:flex;gap:9px;align-items:flex-start}
        .cuadro-base-icono{font-size:16px;line-height:1.3}
        .cuadro-base-item b{display:block;font-size:12px;color:var(--text);margin-bottom:3px}
        .cuadro-base-item .cuadro-base-texto{display:block;font-size:12.5px;line-height:1.5 !important;
          color:var(--muted);margin:0}
        /* Los nombres de punto de venta ocupan dos líneas y la regla general
           de .kpi-card (altura al 100% de la fila) cortaba la cifra de abajo.
           Solo en esta pestaña, las tarjetas crecen con su texto. */
        .st-key-cuadro_kpis .kpi-card{height:auto !important;min-height:100%}
        .st-key-cuadro_kpis{padding-bottom:22px}
        .st-key-cuadro_kpis [data-testid="stElementContainer"]:has(.kpi-card) > div,
        .st-key-cuadro_kpis [data-testid="stElementContainer"]:has(.kpi-card) > div > div,
        .st-key-cuadro_kpis [data-testid="stElementContainer"]:has(.kpi-card) > div > div > div{height:auto !important}
        </style>
        """,
        unsafe_allow_html=True,
    )


def _filtros_activos() -> list[str]:
    """Los filtros del menú lateral en frases, igual que bajo el contador de filtros."""
    try:
        reglas = st.session_state.get("filters", {}) or {}
    except Exception:
        return []
    frases = [describir_regla(c, r) for c, r in reglas.items() if not str(c).startswith("__")]
    return [f for f in frases if f]


def _base_de_comparacion(cuadro: dict) -> None:
    """Contra qué se compara: una línea a la vista y el detalle plegado.

    Eran seis párrafos fijos encima de los resultados; un gerente no los lee
    y empujaban las cifras hacia abajo. La línea dice lo esencial (qué se
    mide y contra qué); el resto sigue a un clic."""
    etiqueta = _ETIQUETA_CONTEO if cuadro["conteo"] else str(cuadro["metrica"])
    if cuadro["base"] == "meta":
        vara = f"su meta («{cuadro['meta_col']}»)"
    else:
        vara = f"el promedio de los {cuadro['total_grupo']} ({_fmt(cuadro['promedio'])}), no solo de los elegidos"
    st.markdown(f'<div class="chart-reading"><b>Cómo se compara:</b> {html.escape(etiqueta)} de cada '
                f'{html.escape(str(cuadro["dimension"]))} contra {html.escape(vara)}. '
                f'Verde = por encima · amarillo = cerca (±{UMBRAL_PROMEDIO:.0f}%) · rojo = por debajo.</div>',
                unsafe_allow_html=True)
    items = "".join(
        f'<div class="cuadro-base-item"><span class="cuadro-base-icono">{b["icono"]}</span>'
        f'<div><b>{html.escape(b["titulo"])}</b><div class="cuadro-base-texto">{html.escape(b["texto"])}</div></div></div>'
        for b in base_de_comparacion(cuadro, _filtros_activos())
    )
    with st.expander("Ver la base completa de la comparación (periodo, datos usados, a quiénes)", expanded=False):
        st.markdown(f'<div class="cuadro-base"><div class="cuadro-base-titulo">Base de la comparación</div>'
                    f'<div class="cuadro-base-grid">{items}</div></div>', unsafe_allow_html=True)


def _controles(df: pd.DataFrame, schema: dict, firma):
    """Por qué columna, con qué métrica y a quiénes.

    Devuelve (dimensión, métrica, elegidos, manual). `manual` dice si la
    lista la armó el usuario o sigue siendo la sugerida, para que la base de
    la comparación explique por qué están esos y no otros.
    """
    hoja = st.session_state.get("active_sheet", "")
    from ui import cache_datos as CD
    opciones = CD.calculo(firma, opciones_de_comparacion, (df, schema))
    if not opciones:
        return None, None, None, False
    metricas = [m for m in metric_candidates(df, schema) if m in df.columns] + [METRICA_CONTEO]

    a, b = st.columns(2)
    with a:
        dimension = st.selectbox(
            "Comparar por", opciones, key=f"cuadro_dim_{hoja}",
            help="La columna que nombra a quienes se comparan: vendedores, asesores, regiones, puntos…",
        )
    with b:
        # La clave incluye la métrica elegida en el menú lateral: si se cambia
        # allí, esta pestaña la sigue en vez de quedarse con la anterior.
        metrica = st.selectbox(
            "Métrica", metricas, key=f"cuadro_met_{hoja}_{schema.get('metrica_preferida')}",
            format_func=lambda m: _ETIQUETA_CONTEO if m == METRICA_CONTEO else str(m),
        )

    # Primero se calcula con la sugerencia, solo para conocer el orden de
    # todos los elementos y ofrecerlos en ese orden en la lista.
    previo = CD.cuadro_comparativo((firma, ()), df, schema, dimension, metrica, None)
    if previo is None:
        return dimension, metrica, None, False

    clave_sel = f"cuadro_sel_{hoja}_{dimension}"
    # Los filtros pueden dejar fuera a alguien que estaba elegido: Streamlit
    # falla si el valor guardado no está entre las opciones, así que se limpia
    # antes de dibujar la lista. Solo se toca si de verdad sobra alguien: si
    # fue el usuario quien dejó uno solo, se respeta y se le pide otro.
    if clave_sel in st.session_state:
        guardados = list(st.session_state[clave_sel])
        vigentes = [n for n in guardados if n in previo["opciones"]]
        if len(vigentes) != len(guardados):
            if len(vigentes) < 2:
                st.session_state.pop(clave_sel)
            else:
                st.session_state[clave_sel] = vigentes
    # Atajos para no tener que elegir de a uno. Van antes de la lista porque
    # Streamlit solo deja cambiar el valor de un widget antes de dibujarlo.
    t1, t2, _ = st.columns([1, 1, 3])
    with t1:
        if st.button(f"Seleccionar los {previo['total_opciones']}", key=f"{clave_sel}_todos",
                     width="stretch"):
            st.session_state[clave_sel] = list(previo["opciones"])
    with t2:
        if st.button(f"Solo los {min(len(previo['sugeridos']), previo['total_opciones'])} primeros",
                     key=f"{clave_sel}_sugeridos", width="stretch"):
            st.session_state[clave_sel] = list(previo["sugeridos"])
    elegidos = st.multiselect(
        f"Elementos a comparar · {previo['total_opciones']} disponibles",
        previo["opciones"],
        default=previo["sugeridos"] if clave_sel not in st.session_state else None,
        key=clave_sel,
        placeholder="Elige al menos dos…",
        help="Sin tope: puedes elegir a todos. La lista va ordenada de mejor a peor resultado. "
             "Elegir solo decide a quiénes se muestra: el promedio, la participación y la posición "
             "se calculan siempre con todos.",
    )
    return dimension, metrica, elegidos, sorted(elegidos) != sorted(previo["sugeridos"])


def _puesto(fila: dict, cuadro: dict) -> str:
    """" · 5.º de 30", solo si no se eligió a todos (si están todos, la posición ya se ve en el orden)."""
    if fila.get("posicion_general") and len(cuadro["filas"]) < cuadro["total_grupo"]:
        return f" · {fila['posicion_general']}.º de {cuadro['total_grupo']}"
    return ""


def _tarjetas(cuadro: dict) -> list[dict]:
    """Las cuatro tarjetas de arriba como datos (las dibuja el JS o, sin él, `_kpis`)."""
    filas = cuadro["filas"]
    primero, ultimo = filas[0], filas[-1]
    n = len(filas)
    # Cada cifra dice contra qué se mide: "492.5K" solo no dice si es mucho.
    if cuadro["base"] == "meta":
        cifra = lambda f: (f"{_pct(f['cumplimiento'])} de su meta · {_fmt(f['valor'])} de {_fmt(f['meta'])}"
                           + _puesto(f, cuadro)
                           if f["cumplimiento"] is not None else f"{_fmt(f['valor'])} · sin meta en el archivo")
        # Quien no tiene meta queda al final del orden: la distancia se mide
        # entre los que sí la tienen.
        con_meta = [f for f in filas if f["cumplimiento"] is not None]
        brecha = f"{miles(abs(con_meta[0]['cumplimiento'] - con_meta[-1]['cumplimiento']))} pts"
        brecha_detalle = f"de cumplimiento: {_pct(con_meta[0]['cumplimiento'])} contra {_pct(con_meta[-1]['cumplimiento'])}"
        bien = sum(1 for f in filas if f["tono"] == "bueno")
        grupo = (f" · el grupo completo ({cuadro['total_grupo']}) va al {cuadro['cumplimiento_grupo']:.0f}%"
                 if cuadro.get("cumplimiento_grupo") is not None else "")
        cuarta = ("Dentro de su meta", f"{bien} de {n}", "bueno" if bien == n else "malo" if bien == 0 else "medio",
                  f"con 100% o más{grupo}")
    else:
        def cifra(f):
            if f["vs_promedio"] is None:
                return _fmt(f["valor"])
            lado = "sobre" if f["vs_promedio"] >= 0 else "bajo"
            return f"{_fmt(f['valor'])} · {abs(f['vs_promedio']):.0f}% {lado} el promedio" + _puesto(f, cuadro)
        brecha = _fmt(abs(primero["valor"] - ultimo["valor"]))
        # Corto a propósito: la tarjeta tiene alto fijo y un texto largo se cortaba.
        proporcion = (f" · último = {ultimo['valor'] / primero['valor'] * 100:.0f}% del 1.º"
                      if primero["valor"] > 0 and not cuadro["menos_es_mejor"] else "")
        brecha_detalle = f"{_fmt(primero['valor'])} vs. {_fmt(ultimo['valor'])}{proporcion}"
        bien = sum(1 for f in filas if f["tono"] != "malo")
        cuarta = ("En o sobre el promedio" if not cuadro["menos_es_mejor"] else "En o bajo el promedio",
                  f"{bien} de {n}", "bueno" if bien == n else "medio",
                  f"promedio de los {cuadro['total_grupo']} (todos): {_fmt(cuadro['promedio'])} "
                  f"(margen ±{UMBRAL_PROMEDIO:.0f}%)")
    tono_kpi = {"bueno": "positive", "medio": "neutral", "malo": "negative"}
    tarjetas = [
        {"clave": "primero", "etiqueta": "Va primero", "valor": primero["nombre"], "detalle": cifra(primero),
         "tono": "positive", "chico": True},
        {"clave": "ultimo", "etiqueta": "Va último", "valor": ultimo["nombre"], "detalle": cifra(ultimo),
         "tono": "negative", "chico": True},
    ]
    # Si hay variación del último mes, la tercera tarjeta es quién más cayó:
    # el acumulado esconde que el primero puede venir desplomándose (en el
    # archivo de prueba, la líder cayó 30% en julio y solo se veía en la tabla).
    movimientos = [f for f in filas if f.get("variacion") is not None and pd.notna(f.get("variacion"))]
    if cuadro.get("periodo_label") and movimientos:
        peor = min(movimientos, key=lambda f: f["variacion"] * (-1 if cuadro["menos_es_mejor"] else 1))
        mejor = max(movimientos, key=lambda f: f["variacion"] * (-1 if cuadro["menos_es_mejor"] else 1))
        malo = (peor["variacion"] > 0) if cuadro["menos_es_mejor"] else (peor["variacion"] < 0)
        tarjetas.append({"clave": "movio", "etiqueta": f"{'Más cayó' if malo else 'Menos creció'} · {cuadro['periodo_label']}",
                         "valor": peor["nombre"],
                         "detalle": (f"{_pct(peor['variacion'], signo=True)} · el que más subió: "
                                     f"{mejor['nombre']} {_pct(mejor['variacion'], signo=True)}"),
                         "tono": "negative" if malo else "neutral", "chico": True})
    else:
        tarjetas.append({"clave": "distancia", "etiqueta": "Distancia primero–último", "valor": brecha,
                         "detalle": brecha_detalle, "tono": "neutral"})
    tarjetas.append({"clave": "grupo", "etiqueta": cuarta[0], "valor": cuarta[1], "detalle": cuarta[3],
                     "tono": tono_kpi[cuarta[2]]})
    return tarjetas


def _kpis(cuadro: dict) -> None:
    # El key da la clase .st-key-cuadro_kpis que usa el CSS de _css().
    with st.container(key="cuadro_kpis"):
        columnas = st.columns(4)
    for col, t in zip(columnas, _tarjetas(cuadro)):
        etiqueta = ("🥇 " if t["clave"] == "primero" else "") + t["etiqueta"]  # el JS pone su propio ícono
        col.markdown(kpi_card(html.escape(etiqueta), html.escape(t["valor"]), delta=html.escape(t["detalle"]),
                              tone=t["tono"], small_value=t.get("chico", False)), unsafe_allow_html=True)


def _datos_cuadro(cuadro: dict) -> dict:
    """Lo que dibuja «Cómo va cada uno» en JavaScript (ui/web/cuadro.*)."""
    filas = cuadro["filas"]
    dimension = cuadro["dimension"]
    etiqueta = _ETIQUETA_CONTEO if cuadro["conteo"] else str(cuadro["metrica"])
    con_meta = cuadro["base"] == "meta"
    tope_cumpl = max([100.0] + [f["cumplimiento"] for f in filas if f.get("cumplimiento") is not None])
    tope_valor = max([abs(f["valor"]) for f in filas if f.get("valor") is not None] + [1e-9])
    filas_js = []
    for f in filas:
        if con_meta and f.get("cumplimiento") is not None:
            principal, secundario = _pct(f["cumplimiento"]), f"{_fmt(f['valor'])} de {_fmt(f['meta'])}"
            barra = max(0.0, f["cumplimiento"]) / tope_cumpl * 100
        else:
            principal = _fmt(f["valor"])
            secundario = ("" if f.get("vs_promedio") is None else
                          f"{abs(f['vs_promedio']):.0f}% {'sobre' if f['vs_promedio'] >= 0 else 'bajo'} el promedio")
            barra = abs(f["valor"] or 0) / tope_valor * 100
        var = f.get("variacion")
        if var is not None and pd.notna(var):
            mejora = (var < 0) if cuadro["menos_es_mejor"] else (var > 0)
            variacion, var_tono = _pct(var, signo=True), ("pos" if mejora else "neg" if var else "neu")
        else:
            variacion, var_tono = "—", "neu"
        serie = [float(v) for _, v in sorted((f.get("serie") or {}).items()) if v is not None and pd.notna(v)][-12:]
        detalle = [("Posición", f"{f['posicion_general']}.º de {cuadro['total_grupo']}" if f.get("posicion_general") else "—"),
                   ("Registros", miles(f['registros']))]
        if not cuadro["conteo"]:
            detalle.append(("Por registro", _fmt(f["por_registro"])))
        if f.get("participacion") is not None:
            detalle.append(("Participación", f"{f['participacion']:.1f}%"))
        if f.get("meta"):
            detalle.append(("Meta", _fmt(f["meta"])))
        if f.get("vs_promedio") is not None:
            detalle.append((f"Vs. promedio de los {cuadro['total_grupo']}", f"{f['vs_promedio']:+.0f}%"))
        if cuadro.get("periodo_label"):
            detalle.append((f"Variación {cuadro['periodo_label']}", variacion))
        filas_js.append({"nombre": str(f["nombre"]), "posicion": f.get("posicion") or len(filas_js) + 1,
                         "principal": principal, "secundario": secundario, "barra": round(barra, 1),
                         "marca": None, "estado": str(f.get("estado") or ""), "tono": f.get("tono") or "medio",
                         "variacion": variacion, "var_tono": var_tono, "serie": serie, "detalle": detalle})
    if con_meta:
        marca, marca_txt = round(100 / tope_cumpl * 100, 1), "100% de la meta"
    else:
        marca = round(abs(cuadro["promedio"] or 0) / tope_valor * 100, 1) if cuadro.get("promedio") is not None else None
        marca_txt = f"promedio de los {cuadro['total_grupo']}" if marca is not None else ""
    for f in filas_js:
        f["marca"] = marca
    orden = "de menor a mayor (aquí menos es mejor)" if cuadro["menos_es_mejor"] else "de mayor a menor"
    medida = (f"Cumplimiento de meta ({etiqueta} ÷ {cuadro['meta_col']})" if con_meta else
              ("Cantidad de registros" if cuadro["conteo"] else
               f"{etiqueta} {'total' if cuadro['aditiva'] else 'promedio'}"))
    periodo = (f" · {cuadro['desde']:%d/%m/%Y}–{cuadro['hasta']:%d/%m/%Y}" if cuadro["desde"] is not None else "")
    return {
        "kpis": _tarjetas(cuadro),
        "titulo": f"Cómo va cada uno · {dimension}",
        "subtitulo": f"{medida}, {orden} · {len(filas)} de {cuadro['total_grupo']}{periodo}",
        "marca_txt": marca_txt,
        "filas": filas_js,
        "lectura": [str(x) for x in cuadro.get("lectura") or []],
        "aviso": str(cuadro["aviso"]) if cuadro.get("aviso") else "",
    }


def _lectura_cuadro(cuadro: dict) -> dict:
    """La conclusión, las cifras y qué hacer de «Cómo va cada uno» (plantilla de lectura). La referencia
    (promedio, posición, cumplimiento del grupo) es SIEMPRE el grupo completo, no los elegidos."""
    from ui.components import plantilla as P
    filas = cuadro["filas"]
    primero, ultimo = filas[0], filas[-1]
    n, total = len(filas), cuadro["total_grupo"]
    de = f" de los {total}" if n < total else ""
    if cuadro["base"] == "meta":
        con_meta = [f for f in filas if f.get("cumplimiento") is not None]
        dentro = sum(1 for f in con_meta if f["cumplimiento"] >= 100)
        titular = (f"**{dentro} de {len(con_meta)}** van dentro de su meta; **{primero['nombre']}** lidera con "
                   f"{_pct(primero['cumplimiento'])} y **{ultimo['nombre']}** va en {_pct(ultimo['cumplimiento'])}.")
        estado = "bien" if dentro == len(con_meta) else ("mal" if dentro * 2 < len(con_meta) else "alerta")
        grupo = cuadro.get("cumplimiento_grupo")
        lado = P.medidor(grupo / 100, None, _pct(grupo), "el grupo") if grupo is not None else ""
        texto = (f"El grupo completo ({total}) va al **{_pct(grupo)}** de su meta." if grupo is not None else "")
    else:
        lado_txt = (f", {abs(primero['vs_promedio']):.0f} % sobre el promedio{de}" if primero.get("vs_promedio") is not None else "")
        titular = (f"**{primero['nombre']}** va primero con {_fmt(primero['valor'])}{lado_txt}; "
                   f"**{ultimo['nombre']}** va último con {_fmt(ultimo['valor'])}.")
        estado = "neutro"
        lado = ""
        texto = f"El promedio de los {total} (todos, no solo los elegidos) es **{_fmt(cuadro['promedio'])}**."
    tono = {"positive": "bien", "negative": "mal", "neutral": ""}
    cifras = [{"etiqueta": t["etiqueta"], "valor": t["valor"], "nota": t["detalle"], "tono": tono.get(t["tono"], "")}
              for t in _tarjetas(cuadro)]
    acciones = []
    malos = [f for f in filas if f.get("tono") == "malo"]
    for f in malos[-3:][::-1]:
        if cuadro["base"] == "meta" and f.get("cumplimiento") is not None and f.get("meta"):
            falta = max(f["meta"] - f["valor"], 0)
            acciones.append({"titulo": f"Acompañar a {f['nombre']}", "texto": f"Va en {_pct(f['cumplimiento'])} de su meta; "
                             f"le faltan {_fmt(falta)}.", "tono": "mal", "monto": _fmt(falta)})
        elif f.get("vs_promedio") is not None:
            acciones.append({"titulo": f"Acompañar a {f['nombre']}",
                             "texto": f"Va {abs(f['vs_promedio']):.0f} % bajo el promedio{de}.", "tono": "mal"})
    if n >= 3 and primero.get("tono") == "bueno":
        acciones.append({"titulo": f"Copiar lo que hace {primero['nombre']}",
                         "texto": "Es la referencia del grupo: llevar su práctica a los de abajo.", "tono": "bien"})
    return {"titular": titular, "texto": texto, "estado": estado, "lado": lado, "cifras": cifras, "acciones": acciones[:4]}


def figura_ranking(cuadro: dict):
    """Una barra por elemento, el mejor arriba, con la meta o el promedio como referencia."""
    filas = list(reversed(cuadro["filas"]))  # Plotly dibuja de abajo hacia arriba
    por_meta = cuadro["base"] == "meta"
    x = [f["cumplimiento"] if por_meta else f["valor"] for f in filas]
    # Junto a cada barra, la cifra Y contra qué se mide: sin la segunda parte
    # "492.5K" no dice si es mucho o poco.
    if por_meta:
        texto = [f"{_pct(f['cumplimiento'])} · {_fmt(f['valor'])} de {_fmt(f['meta'])}" if f["meta"] else "sin meta"
                 for f in filas]
    else:
        texto = [_fmt(f["valor"]) + (f" · {f['vs_promedio']:+.0f}% vs. prom." if f["vs_promedio"] is not None else "")
                 for f in filas]
    detalle = [f"{miles(f['registros'])} registro{'' if f['registros'] == 1 else 's'} · {f['estado']}" for f in filas]
    fig = go.Figure(go.Bar(
        x=x, y=[f["nombre"] for f in filas], orientation="h",
        marker=dict(color=[COLOR_TONO[f["tono"]] for f in filas], line=dict(width=0)),
        text=texto, textposition="outside", cliponaxis=False, customdata=detalle,
        hovertemplate="<b>%{y}</b><br>%{text}<br>%{customdata}<extra></extra>",
    ))
    fig.update_layout(showlegend=False, bargap=.3)
    fig.update_xaxes(tickformat="~s" if not por_meta else None, ticksuffix="%" if por_meta else "")
    # Sin tope de elegidos: con 30 o 60 nombres cada barra conserva un alto legible.
    fig = _base(fig, max(300, (42 if len(filas) <= 15 else 30) * len(filas) + 110), show_xgrid=True)
    # _base pone el hover unificado por eje, pensado para series en el
    # tiempo; en un ranking cada barra es su propio dato. Margen arriba para
    # el rótulo de la referencia.
    fig.update_layout(hovermode="closest", margin=dict(t=40, b=_MARGEN_EJE))
    # Espacio a la derecha para el texto de la barra más larga.
    validos = [v for v in x if v is not None and pd.notna(v)]
    if validos and min(validos) >= 0:
        fig.update_xaxes(range=[0, max(max(validos), cuadro["referencia"]) * 1.3])
    referencia = cuadro["referencia"]
    fig = realzar_barras(fig, referencia=referencia)
    # El rótulo de la línea va por encima del gráfico y no dentro: dentro
    # quedaba montado sobre la primera barra y no se leía.
    texto_ref = "meta 100%" if por_meta else f"promedio de los {cuadro['total_grupo']} (todos): {_fmt(referencia)}"
    fig.add_annotation(x=referencia, y=1, xref="x", yref="paper", yanchor="bottom", showarrow=False,
                       text=f"┆ {texto_ref}", font=dict(size=11, color="#64748B"))
    return fig


def figura_evolucion(cuadro: dict):
    """Una línea por elemento, mes a mes. None si hay menos de dos meses."""
    if len(cuadro["periodos"]) < 2:
        return None
    fig = go.Figure()
    filas = [f for f in cuadro["filas"] if f["serie"]]
    # Con más de tres líneas de colores el gráfico era un enredo que no se
    # podía leer. Se resaltan el primero (verde) y el último (rojo) del cuadro
    # y el resto va en gris fino: siguen ahí (cursor y leyenda), pero la
    # lectura de un vistazo es «quién va arriba, quién va abajo y el promedio».
    enfasis = len(filas) > 3
    destacados = {filas[0]["nombre"]: "#16A34A", filas[-1]["nombre"]: "#DC2626"} if enfasis else {}
    for i, f in enumerate(filas):
        puntos = sorted(f["serie"].items())
        color = destacados.get(f["nombre"]) or ("#C5CDD8" if enfasis else CATEGORY_PALETTE[i % len(CATEGORY_PALETTE)])
        resaltada = not enfasis or f["nombre"] in destacados
        fig.add_trace(go.Scatter(
            x=[p for p, _ in puntos], y=[v for _, v in puntos],
            mode="lines+markers" if resaltada else "lines", name=f["nombre"],
            line=dict(color=color, width=2.8 if resaltada else 1.4), marker=dict(size=6, color=color),
            opacity=1 if resaltada else 0.9,
            customdata=[_fmt(v) for _, v in puntos],
            hovertemplate=f"<b>{html.escape(f['nombre'])}</b>: %{{customdata}}<extra></extra>",
        ))
        if enfasis and resaltada:
            # El nombre al final de la línea: no hace falta ir a la leyenda.
            fig.add_annotation(x=puntos[-1][0], y=puntos[-1][1], text=f"  {html.escape(f['nombre'])}",
                               showarrow=False, xanchor="left", font=dict(size=11, color=color))
    if not fig.data:
        return None
    # Referencia: el promedio mensual de TODO el grupo, no de las líneas visibles.
    prom = sorted((cuadro.get("promedio_mensual") or {}).items())
    if len(prom) >= 2:
        fig.add_trace(go.Scatter(
            x=[p for p, _ in prom], y=[v for _, v in prom], mode="lines", name=f"Promedio de los {cuadro['total_grupo']}",
            line=dict(color="#475569", width=2.2, dash="dash"),
            customdata=[_fmt(v) for _, v in prom],
            hovertemplate=f"<b>Promedio de los {cuadro['total_grupo']}</b>: %{{customdata}}<extra></extra>",
        ))
    # Una marca por mes: con pocos meses Plotly repetía la misma etiqueta.
    fig.update_xaxes(tickformat="%b %Y", dtick="M1")
    fig.update_yaxes(tickformat="~s", title=None)
    # Margen derecho para el nombre escrito al final de las líneas resaltadas.
    return _base(fig, 380).update_layout(margin=dict(b=_MARGEN_EJE, r=110 if enfasis else 18))


def figura_meta(cuadro: dict):
    """Resultado contra meta, en barras pareadas. None si no hay meta."""
    filas = [f for f in cuadro["filas"] if f["meta"] is not None]
    if cuadro["base"] != "meta" or len(filas) < 2:
        return None
    nombres = [f["nombre"] for f in filas]
    fig = go.Figure([
        go.Bar(name="Resultado", x=nombres, y=[f["valor"] for f in filas],
               marker_color=[COLOR_TONO[f["tono"]] for f in filas],
               text=[_fmt(f["valor"]) for f in filas], textposition="outside", cliponaxis=False,
               hovertemplate="<b>%{x}</b><br>Resultado: %{text}<extra></extra>"),
        go.Bar(name="Meta", x=nombres, y=[f["meta"] for f in filas], marker_color="#94A3B8",
               text=[_fmt(f["meta"]) for f in filas], textposition="outside", cliponaxis=False,
               hovertemplate="<b>%{x}</b><br>Meta: %{text}<extra></extra>"),
    ])
    fig.update_layout(barmode="group", bargap=.28, bargroupgap=.08)
    fig.update_yaxes(tickformat="~s", title=None)
    return realzar_barras(_base(fig, 380).update_layout(margin=dict(b=_MARGEN_EJE)), horizontal=False)


def tabla_cuadro(cuadro: dict) -> pd.DataFrame:
    """El cuadro como tabla, con las columnas que aplican a este archivo."""
    etiqueta = _ETIQUETA_CONTEO if cuadro["conteo"] else str(cuadro["metrica"])
    filas = []
    for f in cuadro["filas"]:
        fila = {f"Posición (de {cuadro['total_grupo']})": f["posicion_general"],
                str(cuadro["dimension"]): f["nombre"], etiqueta: _fmt(f["valor"])}
        if cuadro["base"] == "meta":
            fila["Meta"] = _fmt(f["meta"])
            fila["Cumplimiento"] = round(f["cumplimiento"], 1) if f["cumplimiento"] is not None else None
        if cuadro["aditiva"]:
            fila["Participación"] = round(f["participacion"], 1) if f["participacion"] is not None else None
        if not cuadro["conteo"]:
            fila["Registros"] = f["registros"]
            if cuadro["aviso"]:
                fila["Promedio por registro"] = _fmt(f["por_registro"])
        if cuadro["base"] != "meta":
            fila["Vs. promedio"] = _pct(f["vs_promedio"], signo=True)
        if cuadro["periodo_label"]:
            fila[f"Variación {cuadro['periodo_label']}"] = _pct(f["variacion"], signo=True)
        fila["Estado"] = f"{ICONO_TONO[f['tono']]} {f['estado']}"
        filas.append(fila)
    return pd.DataFrame(filas)


def render_cuadro_comparativo(df: pd.DataFrame, schema: dict) -> None:
    from ui.components import graficos_svg as G
    from ui.components import plantilla as P
    P.estilos()
    _css()
    # La conclusión y las cifras van arriba; a quiénes comparar y cómo, en «⚙️ Ajustar».
    hueco_conclusion, hueco_cifras = st.empty(), st.empty()
    with st.container(key="cuadro_acciones", horizontal=True, gap="small", vertical_alignment="center"):
        ajustes = st.popover("⚙️ Elegir a quiénes y cómo comparar")
    from ui import cache_datos as CD
    firma = CD.firma(df, schema)
    with ajustes:
        dimension, metrica, elegidos, manual = _controles(df, schema, firma)
    if dimension is None:
        empty_state("Este archivo no tiene una columna con nombres o categorías para comparar entre sí.")
        return
    if elegidos is not None and len(elegidos) < 2:
        empty_state("Elige al menos dos elementos para armar el cuadro.")
        return
    # Si la lista sigue siendo la sugerida, se calcula como sugerida: así la
    # base de la comparación dice "los 8 con mejor resultado" y no "elegidos por ti".
    seleccion = elegidos if manual else None
    clave = (firma, tuple(seleccion or ()))
    cuadro = CD.cuadro_comparativo(clave, df, schema, dimension, metrica, seleccion)
    if cuadro is None:
        empty_state("Con la selección y los filtros actuales no quedan al menos dos elementos con datos para comparar.")
        return

    L = _lectura_cuadro(cuadro)
    hueco_conclusion.markdown(P.conclusion(f"Cómo va cada uno · por {dimension}", L["titular"], L["texto"], L["estado"],
                                           lado_html=L["lado"]), unsafe_allow_html=True)
    hueco_cifras.markdown(P.cifras(L["cifras"]), unsafe_allow_html=True)
    _base_de_comparacion(cuadro)
    datos = _datos_cuadro(cuadro)
    filas_svg = []
    for f in datos["filas"]:
        filas_svg.append({"nombre": f"{f['posicion']}. {f['nombre']}", "valor": f["principal"], "w": f["barra"],
                          "tono": {"bueno": "bien", "malo": "mal", "medio": "alerta"}.get(f["tono"], ""),
                          "nota": f["secundario"], "var": "" if f["variacion"] == "—" else f["variacion"],
                          "var_tono": {"pos": "bien", "neg": "mal"}.get(f["var_tono"], "")})
    marca = datos["filas"][0]["marca"] if datos["filas"] else None
    P.grilla([P.tarjeta(datos["titulo"], G.barras_h(filas_svg, marca, datos["marca_txt"]),
                        sub=datos["subtitulo"] + (f" · la raya es el {datos['marca_txt']}" if datos["marca_txt"] else ""),
                        ancha=True, lectura=datos["lectura"]),
              P.tarjeta("Qué hacer", P.acciones(L["acciones"]), sub="a quién mirar primero") if L["acciones"] else ""])
    if datos["aviso"]:
        st.caption("⚠️ " + datos["aviso"])
    en_js = True    # el ranking y la lectura ya se dibujaron arriba con la plantilla
    etiqueta = _ETIQUETA_CONTEO if cuadro["conteo"] else str(cuadro["metrica"])
    n = len(cuadro["filas"])
    como = "cantidad de registros" if cuadro["conteo"] else (
        f"{etiqueta} total (suma)" if cuadro["aditiva"] else f"{etiqueta} promedio")
    periodo = (f" · {cuadro['desde']:%d/%m/%Y}–{cuadro['hasta']:%d/%m/%Y}" if cuadro["desde"] is not None else "")

    orden = "de menor a mayor (aquí menos es mejor)" if cuadro["menos_es_mejor"] else "de mayor a menor"
    if cuadro["base"] == "meta":
        subtitulo = (f"Cumplimiento = {etiqueta} ÷ {cuadro['meta_col']}, {orden} · "
                     f"línea punteada = 100% de la meta{periodo}")
    else:
        subtitulo = (f"{como} por {dimension}, {orden} · línea punteada = promedio de los {cuadro['total_grupo']}, "
                     f"no solo de los elegidos ({_fmt(cuadro['promedio'])}){periodo}")
    if not en_js:
        chart_card(f"Cómo va cada uno · {dimension}", subtitulo, figura_ranking(cuadro),
                   key="cuadro_ranking", visual_type="COMPARACIÓN", badge_text=f"{n} de {cuadro['total_grupo']}")

    evolucion = figura_evolucion(cuadro)
    if evolucion is not None:
        suma_mes = "sumada" if cuadro["aditiva"] else "promediada"
        resalta = (" · en verde el primero, en rojo el último y en gris el resto (pasa el cursor o toca una línea para verlos)"
                   if len([f for f in cuadro["filas"] if f["serie"]]) > 3 else f" · una línea por cada {dimension} elegido")
        chart_card("Evolución mes a mes",
                   f"{etiqueta} {suma_mes} por mes{resalta} · "
                   f"discontinua = promedio de los {cuadro['total_grupo']}",
                   evolucion, key="cuadro_evolucion", visual_type="TENDENCIA",
                   badge_text=f"{len(cuadro['periodos'])} meses")
    meta = figura_meta(cuadro)
    if meta is not None:
        chart_card("Resultado frente a meta",
                   f"Barra de color = {etiqueta} logrado · barra gris = {cuadro['meta_col']} (lo que se esperaba)",
                   meta, key="cuadro_meta", visual_type="META", badge_text="Resultado vs. meta")

    with P.detalle("📋 El cuadro completo, en tabla"):
        tabla = tabla_cuadro(cuadro)
        # Cada columna explica de dónde sale su cifra al pasar el cursor por el título.
        ayudas = {
            f"Posición (de {cuadro['total_grupo']})": (
                f"Puesto entre los {cuadro['total_grupo']} valores de la columna, no solo entre los elegidos"
                + (", por cumplimiento de meta." if cuadro["base"] == "meta" else ".")),
            etiqueta: ("Cuántos registros tiene cada uno." if cuadro["conteo"] else
                       f"{etiqueta} {'sumada de' if cuadro['aditiva'] else 'promedio de'} todos sus registros."),
            "Meta": f"{'Suma' if cuadro['aditiva'] else 'Promedio'} de la columna «{cuadro['meta_col']}» de cada uno.",
            "Registros": "Cuántas filas del archivo tiene cada uno.",
            "Promedio por registro": f"{etiqueta} dividido entre sus registros: descuenta el tamaño de la cartera.",
            "Vs. promedio": (f"Diferencia contra el promedio de los {cuadro['total_grupo']} —todos, no solo los "
                             f"elegidos— ({_fmt(cuadro['promedio'])})."),
            "Estado": "Veredicto según la meta o el promedio; ver «Cómo se lee el color» arriba.",
        }
        if cuadro["periodo_label"]:
            ayudas[f"Variación {cuadro['periodo_label']}"] = (
                f"Cambio de {cuadro['periodo_label']} contra {cuadro['periodo_anterior_label']}.")
        configuracion = {c: st.column_config.Column(c, help=t) for c, t in ayudas.items() if c in tabla}
        if "Cumplimiento" in tabla:
            tope = max(100.0, float(tabla["Cumplimiento"].max() or 0))
            configuracion["Cumplimiento"] = st.column_config.ProgressColumn(
                "Cumplimiento", format="%.0f%%", min_value=0, max_value=tope,
                help=f"{etiqueta} ÷ meta × 100. 100% = cumplió exactamente lo esperado.")
        if "Participación" in tabla:
            configuracion["Participación"] = st.column_config.ProgressColumn(
                "Participación", format="%.1f%%", min_value=0,
                max_value=max(1.0, float(tabla["Participación"].max() or 0)),
                help=f"Qué parte del total de los {cuadro['total_grupo']} aporta cada uno.")
        st.dataframe(tabla, width="stretch", hide_index=True, column_config=configuracion)
        st.download_button("⬇️ Descargar cuadro (CSV)", tabla.to_csv(index=False).encode("utf-8-sig"),
                           file_name=f"cuadro_comparativo_{dimension}.csv", mime="text/csv", key="cuadro_descarga")

    if not en_js:
        st.markdown(section_header("Lectura", compact=True), unsafe_allow_html=True)
        for frase in cuadro["lectura"]:
            st.markdown(f"- {frase}")
        if cuadro["aviso"]:
            st.warning(cuadro["aviso"])
    if cuadro["parcial"]:
        st.caption("El último mes parece incompleto, así que la variación compara los dos meses anteriores.")
