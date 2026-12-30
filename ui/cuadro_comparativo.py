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
from visualization.charts import CATEGORY_PALETTE, PRIMARY, _base, metric_candidates, realzar_barras
from core.idioma import fecha_corta, pct as porcentaje, t as traducir, tn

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
    etiqueta = traducir(_ETIQUETA_CONTEO) if cuadro["conteo"] else str(cuadro["metrica"])
    if cuadro["base"] == "meta":
        vara = traducir("su meta («{meta}»)", meta=traducir("meta del archivo aparte") if cuadro.get("meta_externa") else cuadro["meta_col"])
    else:
        vara = traducir("el promedio de los {total} ({promedio}), no solo de los elegidos",
                   total=cuadro['total_grupo'],
                   promedio=_fmt(cuadro['promedio']))
    st.markdown(traducir("<div class=\"chart-reading\"><b>Cómo se compara:</b> {metrica} de cada {dimension} contra "
                    "{referencia}. Verde = por encima · amarillo = cerca (±{margen}) · rojo = por debajo.</div>",
                    metrica=html.escape(etiqueta),
                    dimension=html.escape(str(cuadro['dimension'])),
                    referencia=html.escape(vara),
                    margen=porcentaje(UMBRAL_PROMEDIO, 0).replace(" %", "%")),
                unsafe_allow_html=True)
    items = "".join(
        f'<div class="cuadro-base-item"><span class="cuadro-base-icono">{b["icono"]}</span>'
        f'<div><b>{html.escape(b["titulo"])}</b><div class="cuadro-base-texto">{html.escape(b["texto"])}</div></div></div>'
        for b in base_de_comparacion(cuadro, _filtros_activos())
    )
    with st.expander(traducir("Ver la base completa de la comparación (periodo, datos usados, a quiénes)"), expanded=False):
        st.markdown(f'<div class="cuadro-base"><div class="cuadro-base-titulo">{traducir("Base de la comparación")}</div>'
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
            traducir("Comparar por"), opciones, key=f"cuadro_dim_{hoja}",
            help=traducir("La columna que nombra a quienes se comparan: vendedores, asesores, regiones, puntos…"),
        )
    with b:
        # La clave incluye la métrica elegida en el menú lateral: si se cambia
        # allí, esta pestaña la sigue en vez de quedarse con la anterior.
        metrica = st.selectbox(
            traducir("Métrica"), metricas, key=f"cuadro_met_{hoja}_{schema.get('metrica_preferida')}",
            format_func=lambda m: traducir(_ETIQUETA_CONTEO) if m == METRICA_CONTEO else str(m),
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
        if st.button(traducir("Seleccionar los {total}", total=previo['total_opciones']), key=f"{clave_sel}_todos",
                     width="stretch"):
            st.session_state[clave_sel] = list(previo["opciones"])
    with t2:
        if st.button(traducir("Solo los {cantidad} primeros",
                         cantidad=min(len(previo['sugeridos']), previo['total_opciones'])),
                     key=f"{clave_sel}_sugeridos", width="stretch"):
            st.session_state[clave_sel] = list(previo["sugeridos"])
    elegidos = st.multiselect(
        traducir("Elementos a comparar · {total} disponibles", total=previo['total_opciones']),
        previo["opciones"],
        default=previo["sugeridos"] if clave_sel not in st.session_state else None,
        key=clave_sel,
        placeholder=traducir("Elige al menos dos…"),
        help=traducir("Sin tope: puedes elegir a todos. La lista va ordenada de mejor a peor resultado. Elegir solo decide a quiénes se muestra: el promedio, la participación y la posición se calculan siempre con todos."),
    )
    return dimension, metrica, elegidos, sorted(elegidos) != sorted(previo["sugeridos"])


def _puesto(fila: dict, cuadro: dict) -> str:
    """" · 5.º de 30", solo si no se eligió a todos (si están todos, la posición ya se ve en el orden)."""
    if fila.get("posicion_general") and len(cuadro["filas"]) < cuadro["total_grupo"]:
        return traducir(" · {posicion}.º de {total}",
                   posicion=fila['posicion_general'],
                   total=cuadro['total_grupo'])
    return ""


def _tarjetas(cuadro: dict) -> list[dict]:
    """Las cuatro tarjetas de arriba como datos (las dibuja el JS o, sin él, `_kpis`)."""
    filas = cuadro["filas"]
    primero, ultimo = filas[0], filas[-1]
    n = len(filas)
    # Cada cifra dice contra qué se mide: "492.5K" solo no dice si es mucho.
    if cuadro["base"] == "meta":
        cifra = lambda f: (traducir("{cumplimiento} de su meta · {real} de {meta}",
                            cumplimiento=_pct(f['cumplimiento']),
                            real=_fmt(f['valor']),
                            meta=_fmt(f['meta']))
                           + _puesto(f, cuadro)
                           if f["cumplimiento"] is not None else traducir("{real} · sin meta en el archivo",
                            real=_fmt(f['valor'])))
        # Quien no tiene meta queda al final del orden: la distancia se mide
        # entre los que sí la tienen.
        con_meta = [f for f in filas if f["cumplimiento"] is not None]
        brecha = f"{miles(abs(con_meta[0]['cumplimiento'] - con_meta[-1]['cumplimiento']))} pts"
        brecha_detalle = traducir("de cumplimiento: {primero} contra {ultimo}",
                            primero=_pct(con_meta[0]['cumplimiento']),
                            ultimo=_pct(con_meta[-1]['cumplimiento']))
        bien = sum(1 for f in filas if f["tono"] == "bueno")
        grupo = (traducir(" · el grupo completo ({total}) va al {cumplimiento}",
                     total=cuadro['total_grupo'],
                     cumplimiento=porcentaje(cuadro['cumplimiento_grupo'], 0).replace(" %", "%"))
                 if cuadro.get("cumplimiento_grupo") is not None else "")
        cuarta = (traducir("Dentro de su meta"), traducir("{cumplen} de {total}", cumplen=bien, total=n), "bueno" if bien == n else "malo" if bien == 0 else "medio",
                  traducir("con 100% o más{grupo}", grupo=grupo))
    else:
        def cifra(f):
            if f["vs_promedio"] is None:
                return _fmt(f["valor"])
            lado = "sobre" if f["vs_promedio"] >= 0 else "bajo"
            return traducir("{real} · {cambio} {lado} el promedio",
                       real=_fmt(f['valor']),
                       cambio=porcentaje(abs(f['vs_promedio']), 0).replace(" %", "%"),
                       lado=lado) + _puesto(f, cuadro)
        brecha = _fmt(abs(primero["valor"] - ultimo["valor"]))
        # Corto a propósito: la tarjeta tiene alto fijo y un texto largo se cortaba.
        proporcion = (traducir(" · último = {parte} del 1.º",
                          parte=porcentaje(ultimo['valor'] / primero['valor'] * 100, 0).replace(" %", "%"))
                      if primero["valor"] > 0 and not cuadro["menos_es_mejor"] else "")
        brecha_detalle = f"{_fmt(primero['valor'])} vs. {_fmt(ultimo['valor'])}{proporcion}"
        bien = sum(1 for f in filas if f["tono"] != "malo")
        cuarta = (traducir("En o sobre el promedio") if not cuadro["menos_es_mejor"] else traducir("En o bajo el promedio"),
                  traducir("{cumplen} de {total}", cumplen=bien, total=n), "bueno" if bien == n else "medio",
                  traducir("promedio de los {total} (todos): {promedio} (margen ±{margen})",
                      total=cuadro['total_grupo'],
                      promedio=_fmt(cuadro['promedio']),
                      margen=porcentaje(UMBRAL_PROMEDIO, 0).replace(" %", "%")))
    tono_kpi = {"bueno": "positive", "medio": "neutral", "malo": "negative"}
    tarjetas = [
        {"clave": "primero", "etiqueta": traducir("Va primero"), "valor": primero["nombre"], "detalle": cifra(primero),
         "tono": tono_kpi.get(primero["tono"], "neutral"), "chico": True},
        {"clave": "ultimo", "etiqueta": traducir("Va último"), "valor": ultimo["nombre"], "detalle": cifra(ultimo),
         # Ir de último no es ir mal: si cumple su meta, su tarjeta no se pinta de rojo.
         "tono": tono_kpi.get(ultimo["tono"], "neutral"), "chico": True},
    ]
    # Si hay variación del último mes, la tercera tarjeta es quién más cayó:
    # el acumulado esconde que el primero puede venir desplomándose (en el
    # archivo de prueba, la líder cayó 30% en julio y solo se veía en la tabla).
    movimientos = [f for f in filas if f.get("variacion") is not None and pd.notna(f.get("variacion"))]
    if cuadro.get("periodo_label") and movimientos:
        peor = min(movimientos, key=lambda f: f["variacion"] * (-1 if cuadro["menos_es_mejor"] else 1))
        mejor = max(movimientos, key=lambda f: f["variacion"] * (-1 if cuadro["menos_es_mejor"] else 1))
        malo = (peor["variacion"] > 0) if cuadro["menos_es_mejor"] else (peor["variacion"] < 0)
        tarjetas.append({"clave": "movio", "etiqueta": f"{traducir('Más cayó' if malo else 'Menos creció')} · {cuadro['periodo_label']}",
                         "valor": peor["nombre"],
                         "detalle": (traducir("{cambio} · el que más subió: {nombre} {mejor}",
                            cambio=_pct(peor['variacion'], signo=True),
                            nombre=mejor['nombre'],
                            mejor=_pct(mejor['variacion'], signo=True))),
                         "tono": "negative" if malo else "neutral", "chico": True})
    else:
        tarjetas.append({"clave": "distancia", "etiqueta": traducir("Distancia primero–último"), "valor": brecha,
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
    etiqueta = traducir(_ETIQUETA_CONTEO) if cuadro["conteo"] else str(cuadro["metrica"])
    con_meta = cuadro["base"] == "meta"
    tope_cumpl = max([100.0] + [f["cumplimiento"] for f in filas if f.get("cumplimiento") is not None])
    tope_valor = max([abs(f["valor"]) for f in filas if f.get("valor") is not None] + [1e-9])
    filas_js = []
    for f in filas:
        if con_meta and f.get("cumplimiento") is not None:
            principal, secundario = _pct(f["cumplimiento"]), traducir("{real} de {meta}",
                            real=_fmt(f['valor']),
                            meta=_fmt(f['meta']))
            barra = max(0.0, f["cumplimiento"]) / tope_cumpl * 100
        else:
            principal = _fmt(f["valor"])
            secundario = ("" if f.get("vs_promedio") is None else
                          traducir("{cambio} sobre el promedio" if f["vs_promedio"] >= 0 else "{cambio} bajo el promedio",
                       cambio=porcentaje(abs(f["vs_promedio"]), 0).replace(" %", "%")))
            barra = abs(f["valor"] or 0) / tope_valor * 100
        var = f.get("variacion")
        if var is not None and pd.notna(var):
            mejora = (var < 0) if cuadro["menos_es_mejor"] else (var > 0)
            variacion, var_tono = _pct(var, signo=True), ("pos" if mejora else "neg" if var else "neu")
        else:
            variacion, var_tono = "—", "neu"
        serie = [float(v) for _, v in sorted((f.get("serie") or {}).items()) if v is not None and pd.notna(v)][-12:]
        detalle = [(traducir("Posición"), traducir("{posicion}.º de {total}",
                            posicion=f['posicion_general'],
                            total=cuadro['total_grupo']) if f.get("posicion_general") else "—"),
                   (traducir("Registros"), miles(f['registros']))]
        if not cuadro["conteo"]:
            detalle.append((traducir("Por registro"), _fmt(f["por_registro"])))
        if f.get("participacion") is not None:
            detalle.append((traducir("Participación"), f"{f['participacion']:.1f}%"))
        if f.get("meta"):
            detalle.append((traducir("Meta"), _fmt(f["meta"])))
        if f.get("vs_promedio") is not None:
            detalle.append((traducir("Vs. promedio de los {total}", total=cuadro['total_grupo']), f"{f['vs_promedio']:+.0f}%"))
        if cuadro.get("periodo_label"):
            detalle.append((traducir("Variación {mes}", mes=cuadro['periodo_label']), variacion))
        filas_js.append({"nombre": str(f["nombre"]), "posicion": f.get("posicion") or len(filas_js) + 1,
                         "principal": principal, "secundario": secundario, "barra": round(barra, 1),
                         "marca": None, "estado": str(f.get("estado") or ""), "tono": f.get("tono") or "medio",
                         "variacion": variacion, "var_tono": var_tono, "serie": serie, "detalle": detalle})
    if con_meta:
        marca, marca_txt = round(100 / tope_cumpl * 100, 1), traducir("100% de la meta")
    else:
        marca = round(abs(cuadro["promedio"] or 0) / tope_valor * 100, 1) if cuadro.get("promedio") is not None else None
        marca_txt = traducir("promedio de los {total}", total=cuadro['total_grupo']) if marca is not None else ""
    for f in filas_js:
        f["marca"] = marca
    orden = traducir("de menor a mayor (aquí menos es mejor)") if cuadro["menos_es_mejor"] else traducir("de mayor a menor")
    medida = (traducir("Cumplimiento de meta ({metrica} ÷ {meta})", metrica=etiqueta, meta=traducir("meta del archivo aparte") if cuadro.get("meta_externa") else cuadro["meta_col"]) if con_meta else
              (traducir("Cantidad de registros") if cuadro["conteo"] else
               traducir("{etiqueta} total" if cuadro["aditiva"] else "{etiqueta} promedio", etiqueta=etiqueta)))
    periodo = (f" · {fecha_corta(cuadro['desde'])}–{fecha_corta(cuadro['hasta'])}" if cuadro["desde"] is not None else "")
    return {
        "kpis": _tarjetas(cuadro),
        "titulo": traducir("Cómo va cada uno · {dimension}", dimension=dimension),
        "subtitulo": traducir("{medida}, {orden} · {cantidad} de {total}{periodo}",
                         medida=medida,
                         orden=orden,
                         cantidad=len(filas),
                         total=cuadro['total_grupo'],
                         periodo=periodo),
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
    de = traducir(" de los {total}", total=total) if n < total else ""
    if cuadro["base"] == "meta":
        con_meta = [f for f in filas if f.get("cumplimiento") is not None]
        dentro = sum(1 for f in con_meta if f["cumplimiento"] >= 100)
        titular = (traducir("**{cumplen} de {total}** van dentro de su meta; **{primero}** lidera con {mayor} y "
                       "**{ultimo}** va en {menor}.",
                       cumplen=dentro,
                       total=len(con_meta),
                       primero=primero['nombre'],
                       mayor=_pct(primero['cumplimiento']),
                       ultimo=ultimo['nombre'],
                       menor=_pct(ultimo['cumplimiento'])))
        estado = "bien" if dentro == len(con_meta) else ("mal" if dentro * 2 < len(con_meta) else "alerta")
        grupo = cuadro.get("cumplimiento_grupo")
        lado = P.medidor(grupo / 100, None, _pct(grupo), traducir("el grupo")) if grupo is not None else ""
        texto = (traducir("El grupo completo ({total}) va al **{cumplimiento}** de su meta.",
                     total=total,
                     cumplimiento=_pct(grupo)) if grupo is not None else "")
    else:
        lado_txt = (traducir(", {cambio} sobre el promedio{grupo}",
                        cambio=porcentaje(abs(primero['vs_promedio']), 0),
                        grupo=de) if primero.get("vs_promedio") is not None else "")
        titular = (traducir("**{primero}** va primero con {mayor}{lado}; **{ultimo}** va último con {menor}.",
                       primero=primero['nombre'],
                       mayor=_fmt(primero['valor']),
                       lado=lado_txt,
                       ultimo=ultimo['nombre'],
                       menor=_fmt(ultimo['valor'])))
        estado = "neutro"
        lado = ""
        texto = traducir("El promedio de los {total} (todos, no solo los elegidos) es **{promedio}**.",
                    total=total,
                    promedio=_fmt(cuadro['promedio']))
    tono = {"positive": "bien", "negative": "mal", "neutral": ""}
    cifras = [{"etiqueta": t["etiqueta"], "valor": t["valor"], "nota": t["detalle"], "tono": tono.get(t["tono"], "")}
              for t in _tarjetas(cuadro)]
    acciones = []
    malos = [f for f in filas if f.get("tono") == "malo"]
    for f in malos[-3:][::-1]:
        if cuadro["base"] == "meta" and f.get("cumplimiento") is not None and f.get("meta"):
            falta = max(f["meta"] - f["valor"], 0)
            acciones.append({"titulo": traducir("Acompañar a {nombre}", nombre=f['nombre']), "texto": traducir("Va en {cumplimiento} de su meta; le faltan {falta}.",
                            cumplimiento=_pct(f['cumplimiento']),
                            falta=_fmt(falta)), "tono": "mal", "monto": _fmt(falta)})
        elif f.get("vs_promedio") is not None:
            acciones.append({"titulo": traducir("Acompañar a {nombre}", nombre=f["nombre"]),
                             "texto": traducir("Va {cambio} bajo el promedio{grupo}.",
                            cambio=porcentaje(abs(f['vs_promedio']), 0),
                            grupo=de), "tono": "mal"})
    if n >= 3 and primero.get("tono") == "bueno":
        acciones.append({"titulo": traducir("Copiar lo que hace {nombre}", nombre=primero['nombre']),
                         "texto": traducir("Es la referencia del grupo: llevar su práctica a los de abajo."), "tono": "bien"})
    return {"titular": titular, "texto": texto, "estado": estado, "lado": lado, "cifras": cifras, "acciones": acciones[:4]}


def figura_ranking(cuadro: dict):
    """Una barra por elemento, el mejor arriba, con la meta o el promedio como referencia."""
    filas = list(reversed(cuadro["filas"]))  # Plotly dibuja de abajo hacia arriba
    por_meta = cuadro["base"] == "meta"
    x = [f["cumplimiento"] if por_meta else f["valor"] for f in filas]
    # Junto a cada barra, la cifra Y contra qué se mide: sin la segunda parte
    # "492.5K" no dice si es mucho o poco.
    if por_meta:
        texto = [traducir("{cumplimiento} · {real} de {meta}", cumplimiento=_pct(f["cumplimiento"]),
                          real=_fmt(f["valor"]), meta=_fmt(f["meta"])) if f["meta"] else traducir("sin meta")
                 for f in filas]
    else:
        texto = [_fmt(f["valor"]) + (traducir(" · {cambio} vs. prom.",
                            cambio=porcentaje(f['vs_promedio'], 0, signo=True).replace(" %", "%")) if f["vs_promedio"] is not None else "")
                 for f in filas]
    detalle = [traducir("{cantidad} · {estado}", estado=f["estado"],
                        cantidad=tn(f["registros"], "{n} registro", "{miles} registros", miles=miles(f["registros"])))
               for f in filas]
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
    texto_ref = traducir("meta 100%") if por_meta else traducir("promedio de los {total} (todos): {promedio}",
                            total=cuadro['total_grupo'],
                            promedio=_fmt(referencia))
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
    # podía leer. Se resaltan el primero (color del panel) y el último (cian) del
    # cuadro y el resto va en gris fino. Son colores de identidad, no de semáforo:
    # el último puede ir cumpliendo su meta.
    enfasis = len(filas) > 3
    destacados = {filas[0]["nombre"]: PRIMARY, filas[-1]["nombre"]: "#06B6D4"} if enfasis else {}
    for i, f in enumerate(filas):
        puntos = sorted(f["serie"].items())
        color = destacados.get(f["nombre"]) or ("#C5CDD8" if enfasis else CATEGORY_PALETTE[i % len(CATEGORY_PALETTE)])
        resaltada = not enfasis or f["nombre"] in destacados
        fig.add_trace(go.Scatter(
            x=[p for p, _ in puntos], y=[v for _, v in puntos],
            mode="lines+markers" if resaltada else "lines", name=f["nombre"],
            line=dict(color=color, width=3 if resaltada else 1.4, shape="spline", smoothing=.6),
            marker=dict(size=8, color=color, line=dict(width=2, color="rgba(255,255,255,.85)")),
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
            x=[p for p, _ in prom], y=[v for _, v in prom], mode="lines", name=traducir("Promedio de los {total}",
                            total=cuadro['total_grupo']),
            line=dict(color="#475569", width=2.2, dash="dash"),
            customdata=[_fmt(v) for _, v in prom],
            hovertemplate=f"<b>{traducir('Promedio de los {total}', total=cuadro['total_grupo'])}</b>: "
                          "%{customdata}<extra></extra>",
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
        go.Bar(name=traducir("Resultado"), x=nombres, y=[f["valor"] for f in filas],
               marker_color=[COLOR_TONO[f["tono"]] for f in filas],
               text=[_fmt(f["valor"]) for f in filas], textposition="outside", cliponaxis=False,
               hovertemplate=f"<b>%{{x}}</b><br>{traducir('Resultado')}: %{{text}}<extra></extra>"),
        go.Bar(name=traducir("Meta"), x=nombres, y=[f["meta"] for f in filas], marker_color="#94A3B8",
               text=[_fmt(f["meta"]) for f in filas], textposition="outside", cliponaxis=False,
               hovertemplate=f"<b>%{{x}}</b><br>{traducir('Meta')}: %{{text}}<extra></extra>"),
    ])
    fig.update_layout(barmode="group", bargap=.28, bargroupgap=.08)
    fig.update_yaxes(tickformat="~s", title=None)
    return realzar_barras(_base(fig, 380).update_layout(margin=dict(b=_MARGEN_EJE)), horizontal=False)


def tabla_cuadro(cuadro: dict) -> pd.DataFrame:
    """El cuadro como tabla, con las columnas que aplican a este archivo."""
    etiqueta = traducir(_ETIQUETA_CONTEO) if cuadro["conteo"] else str(cuadro["metrica"])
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
        ajustes = st.popover(traducir("⚙️ Elegir a quiénes y cómo comparar"))
    from ui import cache_datos as CD
    firma = CD.firma(df, schema)
    with ajustes:
        dimension, metrica, elegidos, manual = _controles(df, schema, firma)
    if dimension is None:
        empty_state(traducir("Este archivo no tiene una columna con nombres o categorías para comparar entre sí."))
        return
    if elegidos is not None and len(elegidos) < 2:
        empty_state(traducir("Elige al menos dos elementos para armar el cuadro."))
        return
    # Si la lista sigue siendo la sugerida, se calcula como sugerida: así la
    # base de la comparación dice "los 8 con mejor resultado" y no "elegidos por ti".
    seleccion = elegidos if manual else None
    clave = (firma, tuple(seleccion or ()))
    cuadro = CD.cuadro_comparativo(clave, df, schema, dimension, metrica, seleccion)
    if cuadro is None:
        empty_state(traducir("Con la selección y los filtros actuales no quedan al menos dos elementos con datos para comparar."))
        return

    L = _lectura_cuadro(cuadro)
    hueco_conclusion.markdown(P.conclusion(traducir("Cómo va cada uno · por {dimension}", dimension=dimension), L["titular"], L["texto"], L["estado"],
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
                        sub=datos["subtitulo"] + (traducir(" · la raya es el {marca}", marca=datos['marca_txt']) if datos["marca_txt"] else ""),
                        ancha=True, lectura=datos["lectura"]),
              P.tarjeta(traducir("Qué hacer"), P.acciones(L["acciones"]), sub=traducir("a quién mirar primero")) if L["acciones"] else ""])
    if datos["aviso"]:
        st.caption("⚠️ " + datos["aviso"])
    en_js = True    # el ranking y la lectura ya se dibujaron arriba con la plantilla
    etiqueta = traducir(_ETIQUETA_CONTEO) if cuadro["conteo"] else str(cuadro["metrica"])
    n = len(cuadro["filas"])
    como = traducir("cantidad de registros") if cuadro["conteo"] else (
        traducir("{metrica} total (suma)", metrica=etiqueta) if cuadro["aditiva"] else traducir("{metrica} promedio", metrica=etiqueta))
    periodo = (f" · {fecha_corta(cuadro['desde'])}–{fecha_corta(cuadro['hasta'])}" if cuadro["desde"] is not None else "")

    orden = traducir("de menor a mayor (aquí menos es mejor)") if cuadro["menos_es_mejor"] else traducir("de mayor a menor")
    if cuadro["base"] == "meta":
        subtitulo = (traducir("Cumplimiento = {metrica} ÷ {meta}, {orden} · línea punteada = 100% de la meta{periodo}",
                         metrica=etiqueta,
                         meta=traducir("meta del archivo aparte") if cuadro.get("meta_externa") else cuadro["meta_col"],
                         orden=orden,
                         periodo=periodo))
    else:
        subtitulo = (traducir("{medida} por {dimension}, {orden} · línea punteada = promedio de los {total}, no solo "
                         "de los elegidos ({promedio}){periodo}",
                         medida=como,
                         dimension=dimension,
                         orden=orden,
                         total=cuadro['total_grupo'],
                         promedio=_fmt(cuadro['promedio']),
                         periodo=periodo))
    if not en_js:
        chart_card(traducir("Cómo va cada uno · {dimension}", dimension=dimension), subtitulo, figura_ranking(cuadro),
                   key="cuadro_ranking", visual_type=traducir("COMPARACIÓN"), badge_text=traducir("{cantidad} de {total}",
                            cantidad=n,
                            total=cuadro['total_grupo']))

    evolucion = figura_evolucion(cuadro)
    if evolucion is not None:
        suma_mes = traducir("sumada" if cuadro["aditiva"] else "promediada")
        resalta = (traducir(" · resaltados el primero y el último, en gris el resto (pasa el cursor o toca una línea para verlos)")
                   if len([f for f in cuadro["filas"] if f["serie"]]) > 3 else traducir(" · una línea por cada {dimension} elegido",
                            dimension=dimension))
        chart_card(traducir("Evolución mes a mes"),
                   traducir("{metrica} {medida} por mes{resaltado} · discontinua = promedio de los {total}",
                       metrica=etiqueta,
                       medida=suma_mes,
                       resaltado=resalta,
                       total=cuadro['total_grupo']),
                   evolucion, key="cuadro_evolucion", visual_type=traducir("TENDENCIA"),
                   badge_text=traducir("{cantidad} meses", cantidad=len(cuadro['periodos'])))
    meta = figura_meta(cuadro)
    if meta is not None:
        chart_card(traducir("Resultado frente a meta"),
                   traducir("Barra de color = {metrica} logrado · barra gris = {meta} (lo que se esperaba)",
                       metrica=etiqueta,
                       meta=traducir("meta del archivo aparte") if cuadro.get("meta_externa") else cuadro["meta_col"]),
                   meta, key="cuadro_meta", visual_type=traducir("META"), badge_text=traducir("Resultado vs. meta"))

    with P.detalle("📋 El cuadro completo, en tabla"):
        tabla = tabla_cuadro(cuadro)
        # Cada columna explica de dónde sale su cifra al pasar el cursor por el título.
        ayudas = {
            f"Posición (de {cuadro['total_grupo']})": (
                traducir("Puesto entre los {total} valores de la columna, no solo entre los elegidos",
                    total=cuadro['total_grupo'])
                + (traducir(", por cumplimiento de meta.") if cuadro["base"] == "meta" else ".")),
            etiqueta: (traducir("Cuántos registros tiene cada uno.") if cuadro["conteo"] else
                       traducir("{etiqueta} sumada de todos sus registros." if cuadro["aditiva"]
                                else "{etiqueta} promedio de todos sus registros.", etiqueta=etiqueta)),
            "Meta": traducir("Suma de la columna «{meta}» de cada uno." if cuadro["aditiva"]
                             else "Promedio de la columna «{meta}» de cada uno.", meta=cuadro["meta_col"]),
            "Registros": traducir("Cuántas filas del archivo tiene cada uno."),
            "Promedio por registro": traducir("{metrica} dividido entre sus registros: descuenta el tamaño de la "
                            "cartera.",
                            metrica=etiqueta),
            "Vs. promedio": (traducir("Diferencia contra el promedio de los {total} —todos, no solo los elegidos— "
                            "({promedio}).",
                            total=cuadro['total_grupo'],
                            promedio=_fmt(cuadro['promedio']))),
            "Estado": traducir("Veredicto según la meta o el promedio; ver «Cómo se lee el color» arriba."),
        }
        if cuadro["periodo_label"]:
            ayudas[f"Variación {cuadro['periodo_label']}"] = (
                traducir("Cambio de {actual} contra {anterior}.",
                    actual=cuadro['periodo_label'],
                    anterior=cuadro['periodo_anterior_label']))
        configuracion = {c: st.column_config.Column(traducir(c) if c != etiqueta else c, help=ayuda)
                         for c, ayuda in ayudas.items() if c in tabla}
        puesto = f"Posición (de {cuadro['total_grupo']})"  # idioma: no
        configuracion[puesto] = st.column_config.Column(
            traducir("Posición (de {total})", total=cuadro["total_grupo"]), help=ayudas[puesto])
        if cuadro["periodo_label"]:
            variacion = f"Variación {cuadro['periodo_label']}"  # idioma: no
            configuracion[variacion] = st.column_config.Column(
                traducir("Variación {mes}", mes=cuadro["periodo_label"]), help=ayudas[variacion])
        if "Cumplimiento" in tabla:
            tope = max(100.0, float(tabla["Cumplimiento"].max() or 0))
            configuracion["Cumplimiento"] = st.column_config.ProgressColumn(
                traducir("Cumplimiento"), format="%.0f%%", min_value=0, max_value=tope,
                help=traducir("{metrica} ÷ meta × 100. 100% = cumplió exactamente lo esperado.",
                         metrica=etiqueta))
        if "Participación" in tabla:
            configuracion["Participación"] = st.column_config.ProgressColumn(
                traducir("Participación"), format="%.1f%%", min_value=0,
                max_value=max(1.0, float(tabla["Participación"].max() or 0)),
                help=traducir("Qué parte del total de los {total} aporta cada uno.",
                         total=cuadro['total_grupo']))
        st.dataframe(tabla, width="stretch", hide_index=True, column_config=configuracion)
        st.download_button(traducir("⬇️ Descargar cuadro (CSV)"), tabla.to_csv(index=False).encode("utf-8-sig"),
                           file_name=f"cuadro_comparativo_{dimension}.csv", mime="text/csv", key="cuadro_descarga")

    if not en_js:
        st.markdown(section_header(traducir("Lectura"), compact=True), unsafe_allow_html=True)
        for frase in cuadro["lectura"]:
            st.markdown(f"- {frase}")
        if cuadro["aviso"]:
            st.warning(cuadro["aviso"])
    if cuadro["parcial"]:
        st.caption(traducir("El último mes parece incompleto, así que la variación compara los dos meses anteriores."))
