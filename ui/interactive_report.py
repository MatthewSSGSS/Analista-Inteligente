"""Informe HTML interactivo: un tablero de análisis que funciona sin la app.

El tablero recalcula la selección dentro del archivo. Los controles cambian
lo que se muestra, nunca el grupo que sirve de referencia.

Qué se decide aquí (Python) y qué en el navegador (JS):

- Python elige, con el mismo motor del panel, las columnas que importan
  (métricas, dimensiones, fecha, meta de cada métrica, si una métrica se suma
  o se promedia y si «menos es mejor») y empaqueta los datos por columnas y
  con diccionario, para que 60.000 filas no pesen lo que pesaría un JSON por
  fila. También arma, con `core/gerencia` y `core/planes`, el diagnóstico del
  archivo COMPLETO (por qué se movió y planes de mejora): esa parte es fija y
  así se rotula.
- El navegador repite, sobre lo filtrado, las reglas del proyecto:
  un faltante no es cero (una suma sin datos queda vacía, no en 0); las
  referencias —promedio, participación, posición, cumplimiento del grupo— se
  calculan sobre TODOS los elementos visibles con los filtros, nunca sobre
  una selección; si el último mes llega con menos días de lo habitual se
  comparan los dos anteriores; «recuperar» promete volver al promedio de
  sus 3 meses previos y «nivelar» la mitad del camino a la mediana.

Hacer clic en una barra, una celda del mapa de calor o una fila abre la
ficha de ese elemento (su posición entre todos, su evolución contra el
promedio del grupo y en qué se descompone); desde ahí se puede filtrar.
"""
from __future__ import annotations

from core.diagnostics import miles
import json
import math
import re
from datetime import datetime

import pandas as pd

from core.dates import a_datetime
from core.contexto import metas_de
from core.mes_sin_cerrar import con_meta_del_mes, nota as nota_mes, que_incluye
from core.sin_cruce import sin_actor
from core.explorador import calculo_automatico, columna_fecha
from core.idioma import fecha_larga as fecha_en_texto, idioma, plantilla_en_singular, t as traducir
from core.meses_largo import meses_a_filas
from core.numeric import numeric_valid
from core.universal_analysis import semantic_map
from ui.components.colores import tenir_informe
from ui.report_base import esc, fecha_larga
from visualization.charts import _label, dimension_candidates, metric_candidates

MAX_ROWS = 60_000          # filas incrustadas (el archivo abre sin internet; más filas lo vuelven pesado)
MAX_VALORES_DIM = 5_000    # una columna con más valores distintos es un código, no algo que comparar
CONTEO = "__conteo__"


def _json(obj) -> str:
    """JSON seguro dentro de <script>: sin NaN (no es JSON válido) y sin que
    un texto con «</script>» cierre la etiqueta antes de tiempo."""
    return (json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
            .replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))


def _es_nulo(v) -> bool:
    """¿Celda vacía? Reconoce todos los vacíos de pandas: None, NaN, NaT y
    `pd.NA` (el de las columnas Int64/string con faltantes). Solo comparar con
    None y NaN dejaba pasar `pd.NA`: `float(pd.NA)` tumbaba el interactivo de
    un archivo real y `str(pd.NA)` creaba un grupo llamado «<NA>»."""
    try:
        return bool(pd.isna(v))
    except (TypeError, ValueError):
        return False  # una lista u otro objeto: no es un vacío


def _numeros(serie: pd.Series) -> list:
    valores = numeric_valid(serie)
    salida = []
    for v in valores.tolist():
        if _es_nulo(v) or (isinstance(v, float) and not math.isfinite(v)):
            salida.append(None)
        else:
            f = float(v)
            if not math.isfinite(f):
                salida.append(None)
                continue
            salida.append(int(f) if f.is_integer() and abs(f) < 2**53 else round(f, 6))
    return salida


def _codificar(serie: pd.Series) -> dict:
    """Columna de texto por diccionario: los valores distintos una vez y un
    código por fila (-1 = vacío)."""
    texto = serie.astype(object).map(lambda v: None if _es_nulo(v) else str(v).strip())
    texto = texto.where(texto.astype(str).str.len() > 0)
    codigos, valores = pd.factorize(texto, sort=True)
    return {"v": [str(v) for v in valores.tolist()], "c": codigos.astype(int).tolist()}


def _es_porcentaje(df: pd.DataFrame, schema: dict, col) -> tuple[bool, bool]:
    """(es porcentaje, viene como fracción 0–1)."""
    sem = semantic_map(schema).get(col, "")
    nombre = str(col).lower()
    es_pct = sem == "percentage" or "%" in nombre or "porcentaje" in nombre or "particip" in nombre
    if not es_pct:
        return False, False
    v = numeric_valid(df[col]).dropna()
    return True, bool(len(v) and float(v.abs().max()) <= 1.5)


def _es_su_cumplimiento(df: pd.DataFrame, col, real, meta) -> bool:
    """¿La columna es el cumplimiento de cada fila (real ÷ meta)? El tablero ya lo calcula sobre los totales;
    promediar los porcentajes de las filas da otro número y parecía que el informe se contradecía."""
    if col in (real, meta) or not _es_porcentaje(df, {}, col)[0]:
        return False
    v, r, m = (numeric_valid(df[c]).astype("float64") for c in (col, real, meta))
    razon = (r / m.where(m != 0)).where(v.notna()).dropna()
    if len(razon) < 3:
        return False
    v = v[razon.index]
    return any(((v / escala - razon).abs() <= 0.006 + razon.abs() * 0.001).mean() >= 0.95 for escala in (1, 100))


def _preparar(df: pd.DataFrame, schema: dict, primaria=None, max_filas=MAX_ROWS) -> tuple[dict, dict]:
    """Configuración del tablero y datos empaquetados por columna."""
    from core.cuadro_comparativo import opciones_de_comparacion
    from core.gramatica import singular
    from core.diagnostics import PEOR_SI_SUBE
    from core.performance import columna_meta

    df = sin_actor(df)
    fecha = columna_fecha(df, schema)
    metricas = [m for m in metric_candidates(df, schema) if m in df.columns]
    # La meta de cada métrica viaja como dato, no como métrica elegible:
    # «Meta» contra «Meta» no dice nada.
    metas = {}
    for m in metricas:
        try:
            meta = columna_meta(df, schema, m)
        except Exception:
            meta = None
        if meta is not None and meta in df.columns and meta != m:
            metas[m] = meta
    columnas_meta = set(metas.values())
    elegibles = [m for m in metricas if m not in columnas_meta
                 and not any(_es_su_cumplimiento(df, m, real, meta) for real, meta in metas.items())]
    if primaria in elegibles:
        elegibles.remove(primaria)
        elegibles.insert(0, primaria)

    dims = []
    try:
        preferidas = [d for d in opciones_de_comparacion(df, schema) if d in df.columns]
    except Exception:
        preferidas = []
    for d in preferidas + [d for d in dimension_candidates(df, schema) if d in df.columns]:
        if d in dims or d == fecha or d in metricas:
            continue
        distintos = df[d].nunique(dropna=True)
        if 2 <= distintos <= MAX_VALORES_DIM:
            dims.append(d)
    vista = dims[0] if dims else None

    datos_df = df.iloc[:max_filas]
    if fecha and len(df) > max_filas:
        # Si no cabe todo, van las filas MÁS RECIENTES: el año contra año y el corte viven del final.
        orden = a_datetime(df[fecha], errors="coerce").sort_values(kind="stable", na_position="first").index
        datos_df = df.loc[orden[-max_filas:]].sort_index()
    data = {"n": int(len(datos_df)), "fecha": None, "dims": {}, "met": {}}
    if fecha:
        fechas = a_datetime(datos_df[fecha], errors="coerce")
        data["fecha"] = _codificar(fechas.dt.strftime("%Y-%m-%d"))
    for d in dims:
        data["dims"][str(d)] = _codificar(datos_df[d])
    for m in list(dict.fromkeys(elegibles + list(columnas_meta))):
        data["met"][str(m)] = _numeros(datos_df[m])

    data["objetivos"] = {}
    config_metricas = []
    for m in elegibles:
        es_pct, fraccion = _es_porcentaje(df, schema, m)
        try:
            calculo = calculo_automatico(df, schema, m)
        except Exception:
            calculo = "Suma"
        # Conservar la columna original para el detalle. Para el tablero se
        # toma la meta una sola vez por dueño y mes, también si viene aparte.
        externa = (schema.get("metas_externas") or {}).get(m)
        meta = str(metas[m]) if m in metas else None
        if fecha and (meta or externa is not None):
            tabla, _ = metas_de(datos_df, schema, m)
            if tabla is not None and not tabla.empty:
                tabla = sin_actor(tabla)
                if externa is not None:
                    meta = "Meta"
                data["objetivos"][str(m)] = {
                    "mes": _codificar(tabla["_mes"].astype("string")),
                    "valor": _numeros(tabla["Meta"]),
                    "dims": {str(d): _codificar(tabla[d]) for d in dims if d in tabla},
                }
        config_metricas.append({
            "col": str(m), "label": _label(schema, m), "agg": "mean" if calculo == "Promedio" else "sum",
            "menos": bool(PEOR_SI_SUBE.search(str(m))), "meta": meta,
            "metaLabel": _label(schema, metas[m]) if m in metas else meta,
            "pct": es_pct, "fraccion": fraccion,
        })
    config_metricas.append({"col": CONTEO, "label": traducir("Cantidad de registros"), "agg": "sum", "menos": False,
                            "meta": None, "metaLabel": None, "pct": False, "fraccion": False})

    for opcion in config_metricas:
        opcion["ranking"] = "cumplimiento" if opcion["meta"] else "crecimiento"

    desde = hasta = None
    if fecha:
        validas = a_datetime(df[fecha], errors="coerce").dropna()
        if not validas.empty:
            desde, hasta = validas.min(), validas.max()
    config = {
        "limiteRanking": 10, "limiteParticipacion": 6, "otros": traducir("Otros"), "idioma": idioma(),
        "fechaLabel": _label(schema, fecha) if fecha else None,
        "dims": [{"col": str(d), "label": _label(schema, d),
                  "singular": singular(_label(schema, d))} for d in dims],
        "vista": str(vista) if vista is not None else None,
        "metricas": config_metricas,
        "principal": config_metricas[0]["col"],
        "incluye": que_incluye(df, schema), "mesFuera": nota_mes(schema),
        "totalFilas": int(len(df)),
        "incluidas": int(len(datos_df)),
        "periodo": (traducir("del {desde} al {hasta}", desde=fecha_larga(desde), hasta=fecha_larga(hasta))
                    if desde is not None else traducir("sin fechas")),
    }
    if fecha:
        from core.anio_vs_anio import años_disponibles, comparar_anios
        from core.como_vamos import corte, _real
        data["proyecciones"] = {}
        data["proyecciones_elementos"] = {}
        data["cortes"] = {}
        f = a_datetime(datos_df[fecha], errors="coerce")
        años = años_disponibles(f)
        for m in config_metricas:
            col = m["col"]
            c = corte(datos_df, fecha, col)
            if not c:
                continue
            data["cortes"][col] = [str(c["mes"]), c["parcial"]]
            anteriores = [a for a in años if a != c["mes"].year]
            if not anteriores or m["agg"] != "sum":
                continue
            tabla, _ = metas_de(datos_df, schema, col) if col in datos_df.columns else (None, None)
            tabla = con_meta_del_mes(tabla, schema, col)
            d = comparar_anios(f, _real(datos_df, col), c["mes"], c["parcial"], tabla,
                               contra=anteriores[-1])
            def guardar_proyeccion(d):
                return {"anio": d["anio"], "cierre": d["proyeccion"],
                        "meses": [x.get("proyeccion") for x in d["meses"]]}

            if d and d["proyeccion"]:
                data["proyecciones"][col] = guardar_proyeccion(d)
            if not d or not d["proyeccion"] or d["proyeccion"].get("estimado") is None:
                continue
            # Las dimensiones de gestión caben en el HTML con su propio cierre.
            # Una dimensión de miles de códigos conservará la proyección de Todos.
            por_dim = {}
            for dim in dims:
                if len(data["dims"][str(dim)]["v"]) > 60:
                    continue
                grupos = {}
                metas_dim = ({str(k): t for k, t in tabla.groupby(tabla[dim].astype("string").str.strip(), sort=False)}
                             if tabla is not None and dim in tabla.columns else None)
                ultimo_mes = f.dt.to_period("M")
                for nombre, parte in datos_df.groupby(datos_df[dim].astype("string").str.strip(), sort=False):
                    # Solo quien tiene datos en el mes del corte (lo mismo que pedía `corte`, sin recalcularlo).
                    if not (ultimo_mes.loc[parte.index] == c["mes"]).any():
                        continue
                    mp = metas_dim.get(str(nombre), tabla.iloc[0:0]) if metas_dim is not None else None
                    dp = comparar_anios(f.loc[parte.index], _real(parte, col),
                                        c["mes"], c["parcial"],
                                        mp, contra=anteriores[-1], proyeccion="ritmo")
                    if dp and dp["proyeccion"]:
                        grupos[str(nombre)] = guardar_proyeccion(dp)
                por_dim[str(dim)] = grupos
            data["proyecciones_elementos"][col] = por_dim
    return config, data


def _diagnostico(df: pd.DataFrame, schema: dict, dashboard: dict | None, archivo: str, hoja: str) -> tuple[str, str]:
    """El «por qué» y los planes del archivo completo, con el mismo motor que
    los demás informes. Devuelve (html por qué, html planes); vacío si el
    archivo no da para ellos."""
    try:
        from core.dashboard_engine import build_dashboard
        from ui.report_secciones import bloque_gerencia, bloque_planes, calcular_planes
        if dashboard is None:
            dashboard = build_dashboard(df, {"schema": schema})
        plan = calcular_planes(df, schema, dashboard)
    except Exception:
        return "", ""

    def fuente(columnas: str = "") -> str:
        partes = [traducir("Hoja «{hoja}» de {archivo}", hoja=esc(hoja), archivo=esc(archivo))] + ([columnas] if columnas else [])
        partes.append(traducir("{n} registros · archivo completo al exportar, no cambia con los filtros", n=miles(len(df))))
        return " · ".join(partes)

    try:
        por_que = bloque_gerencia(plan.get("gerencia") or dashboard.get("gerencia"), fuente=fuente) or ""
    except Exception:
        por_que = ""
    try:
        planes = bloque_planes(df, schema, dashboard, plan, fuente=fuente) or ""
    except Exception:
        planes = ""
    return por_que, planes


def _repartir_filas(tamaños: list, total: int = MAX_ROWS) -> list:
    """Reparte el cupo de filas entre las hojas: la que cabe entra entera y lo que sobra pasa a las
    grandes (repartir por partes iguales le quitaba meses a la hoja grande por culpa de las chicas)."""
    cupos, resto, pendientes = [0] * len(tamaños), total, sorted(range(len(tamaños)), key=lambda i: tamaños[i])
    for k, i in enumerate(pendientes):
        cupos[i] = min(tamaños[i], resto // (len(pendientes) - k))
        resto -= cupos[i]
    return cupos


def _textos_js() -> dict:
    """Traducción de cada texto que el JavaScript escribe con `T("…")`; en español no viaja nada."""
    return {} if idioma() == "es" else {c: traducir(c) for c in _claves_js()}


def _claves_js() -> list:
    return list(dict.fromkeys(json.loads(f'"{c}"') for c in re.findall(r'\bT\("((?:[^"\\]|\\.)*)"', _JS_APP)))


def _singulares_js() -> dict:
    """«1 registro»: las plantillas con {n} como quedan cuando n es 1, en el idioma del informe."""
    return {c: plantilla_en_singular(c, frozenset({"n"})) for c in _claves_js() if "{n}" in c}


def _franja_incluye(config: dict) -> str:
    """Hasta dónde suma el tablero y qué mes no está: lo primero que se mira cuando dos informes no cuadran."""
    fuera = f'<br><b>{esc(config["mesFuera"])}</b>' if config["mesFuera"] else ""
    config["franja"] = f'<p class="banda">{esc(config["archivo"])} · {esc(config["hoja"])} · {esc(config["incluye"])}{fuera}</p>'
    return config["franja"]


def _generado() -> str:
    ahora = datetime.now()
    if idioma() == "es":
        return ahora.strftime("%d/%m/%Y %H:%M")
    return f"{fecha_en_texto(ahora)}, {ahora:%H:%M}"


def _rotular_tabla_de_meses(config: dict) -> None:
    """«Fecha» y «Valor» las crea la app al voltear los meses en columnas: no son nombres del archivo."""
    config["fechaLabel"] = traducir("Fecha")
    for m in config["metricas"]:
        if m["col"] == "Valor":
            m["label"] = traducir("Valor")


def build_interactive_html_report(df: pd.DataFrame, schema: dict, filename: str, sheet: str,
                                  dashboard: dict | None = None, hojas=None) -> str:
    schema = schema or {}
    largo = None
    try:
        largo = meses_a_filas(df, schema, filename, sheet)
    except Exception:
        largo = None
    base_df, base_schema = largo if largo is not None else (df, schema)
    primaria = "Valor" if largo is not None else (
        (dashboard or {}).get("primary_metric") or schema.get("metrica_preferida") or schema.get("metrica_sugerida")
    )
    hojas = list(hojas or [])
    transformadas = []
    for nombre, tabla, esquema in hojas:
        transformada = meses_a_filas(tabla, esquema, filename, nombre)
        transformadas.append(transformada if transformada is not None else (tabla, esquema))
    cupos = _repartir_filas([len(base_df)] + [len(t[0]) for t in transformadas])
    config, data = _preparar(base_df, base_schema, primaria, cupos[0])
    if largo is not None:
        _rotular_tabla_de_meses(config)
    config.update({"archivo": str(filename), "hoja": str(sheet), "generado": _generado()})
    por_que, planes = _diagnostico(sin_actor(df), schema, dashboard, str(filename), str(sheet))

    adicionales = []
    for (nombre, tabla, esquema), (df_h, schema_h), cupo in zip(hojas, transformadas, cupos[1:]):
        cfg_h, data_h = _preparar(df_h, schema_h, "Valor" if df_h is not tabla else None, cupo)
        if df_h is not tabla:
            _rotular_tabla_de_meses(cfg_h)
        cfg_h.update({"hoja": str(nombre), "archivo": str(filename), "generado": config["generado"]})
        _franja_incluye(cfg_h)
        pq, pl = _diagnostico(sin_actor(tabla), esquema, None, str(filename), str(nombre))
        adicionales.append({"config": cfg_h, "data": data_h, "diagnostico": pq + pl})
    config["hojas"] = adicionales
    config["diagnostico"] = por_que + planes
    fuente = f"{esc(filename)} · {esc(sheet)}"
    etiquetas = " · ".join(esc(m["label"]) for m in config["metricas"] if m["col"] != CONTEO)
    aviso = ""
    if config["incluidas"] < config["totalFilas"]:
        aviso = '<p class="banda">' + traducir(
            "Por tamaño, el tablero incluye las {n} filas más recientes de {total}. El diagnóstico usa el archivo completo.",
            n=miles(config["incluidas"]), total=miles(config["totalFilas"])) + "</p>"
    oculto = "" if por_que or planes else " hidden"
    franja = _franja_incluye(config)
    planes = planes or '<section id="planes" hidden></section>'
    textos = _textos_js()
    textos_js = (f"window.__TXT={_json(textos)};" if textos else "") + f"window.__UNO={_json(_singulares_js())};"
    T = traducir
    return f"""<!doctype html>
<html lang="{idioma()}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{T("Tablero ejecutivo")} · {fuente}</title><style>{tenir_informe(_CSS)}</style></head>
<body>
<header><h1>{T("Tablero ejecutivo de seguimiento")}</h1>
<p id="fuente-actual">{fuente} · {etiquetas or T("Cantidad de registros")} · {esc(config["periodo"])}
 · {T("Generado el {fecha}", fecha=esc(config["generado"]))}</p></header>
<main>
<div id="hojas"></div><div id="incluye">{franja}</div><div id="aviso-hoja">{aviso}</div>
<section class="ctrl" id="filtros" aria-label="{T("Controles del informe")}">
  <div><label>{T("Métrica")}</label><div class="seg" id="f_metrica"></div></div>
  <div id="w_vista"><label for="f_vista">{T("Ver por")}</label><select id="f_vista"></select></div>
  <div id="w_elemento"><label for="f_elemento">{T("Elemento")}</label>
    <select id="f_elemento"><option value="-1">{T("Todos")}</option></select></div>
  <div id="w_anio"><label>{T("Año foco")}</label><div class="seg" id="f_anio"></div></div>
  <div id="w_contra"><label for="f_contra">{T("Comparar contra")}</label><select id="f_contra"></select></div>
  <div id="w_corte"><label for="f_corte">{T("Corte acumulado hasta")}</label><select id="f_corte"></select></div>
  <div id="nota" aria-live="polite"></div>
</section>
<section id="resumen">
  <div class="banda" id="individual" hidden></div>
  <div class="grid kpis" id="kpis"></div>
  <div class="grid tarjetas" id="metricas"></div>
  <section id="anio-vs-anio"></section>
  <section id="cada-uno">
    <div id="ranking"></div><div id="peso"></div>
    <section id="graficos"></section>
    <div class="grid dos" id="mensual"></div>
    <div id="calor-metricas"></div>
  </section>
  <section id="fx" hidden></section>
  <section id="conclusiones" class="grid dos">
    <article class="card ejecutivas"><h2>{T("Conclusiones ejecutivas")}</h2><ul id="ejecutivas"></ul></article>
    <article class="card"><h2>{T("Lectura de la selección")}</h2><ul id="lectura"></ul></article>
  </section>
</section>
<section id="atacar"></section>
<section id="alertas"></section>
<section id="detalle">
  <div id="participacion"></div><div id="detalle-mensual"></div>
  <details class="card bloque" id="registros"><summary>{T("Registros de la selección")}</summary>
    <div id="filas" class="scroll"></div><div id="paginas"></div>
  </details>
</section>
<section id="diagnostico"{oculto}>
  <h3>{T("Diagnóstico del archivo completo")}</h3>
  <p class="banda"><b>{T("No cambia con los filtros.")}</b> {T("Análisis de toda la hoja al exportar.")}</p>
  {por_que}{planes}
</section>
<footer><span id="pie-hoja">{T("Fuente · {fuente} · {n} registros incluidos.", fuente=fuente, n=miles(config["incluidas"]))}</span><br>
{T("Cumplimiento = real ÷ meta de los mismos meses con ambos datos. Δ pp mide la diferencia en puntos porcentuales.")}
{T("Las participaciones usan el total del grupo, incluidos los registros sin asignar.")}
{T("«n/d» indica que falta un dato o una base comparable.")}</footer>
</main><div id="tip" role="tooltip" hidden></div>
<script>{textos_js}window.__CFG={_json(config)};window.__DATA={_json(data)};</script>
<script>{tenir_informe(_JS_APP)}</script></body></html>"""


_CSS = """
:root{--marca:#4F46E5;--oscuro:#3730A3;--tinta:#1e2330;--gris:#626b7c;--borde:#e5e7eb;
 --pos:#14804d;--warn:#b86a00;--neg:#c8323d;--suave:#eef0ff;--fondo:#f4f5f8}
*{box-sizing:border-box}
[hidden]{display:none!important}
body{margin:0;font:13px/1.4 "Segoe UI",Calibri,Arial,sans-serif;color:var(--tinta);background:var(--fondo);
 overflow-wrap:anywhere;font-variant-numeric:tabular-nums}
header{background:linear-gradient(100deg,var(--marca),var(--oscuro));color:white;padding:15px 28px}
header p{opacity:.93;margin:2px 0 0}
h1,h2,h3,p{margin:0}h1{font-size:22px}h2{font-size:14px}
h3{font-size:15px;margin:21px 0 4px;border-left:5px solid var(--marca);padding-left:10px}
main{max-width:1280px;margin:auto;padding:18px 20px 40px}
.ctrl,.card,.plan,.gx-card,.gx-opp,.callout{background:white;border-radius:12px;padding:14px 16px;
 box-shadow:0 1px 4px #19203613;min-width:0}
.ctrl,.linea,.leyenda,.gx-top,.plan-head,#paginas{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.ctrl{position:sticky;top:0;z-index:5;gap:12px 18px;padding:12px 16px;max-height:40vh;overflow:auto}
.ctrl>div{min-width:0;max-width:100%}
.ctrl label,.kpi small,.plan-lbl{display:block;text-transform:uppercase;color:var(--gris);letter-spacing:.5px;
 font-size:10.5px;font-weight:600;margin-bottom:4px}
.seg{display:flex;border:1px solid var(--borde);border-radius:9px;overflow:auto;max-width:min(460px,100%)}
button,select{font:inherit;background:white;border:0;color:inherit;padding:0;cursor:pointer;overflow-wrap:inherit}
select,.accion{border:1px solid var(--borde);border-radius:9px;padding:7px 10px;max-width:min(190px,100%)}
.seg button{padding:7px 13px;white-space:nowrap}
.seg .on,.accion:hover{background:var(--marca);color:white;font-weight:600}
.accion{color:var(--oscuro);font-weight:600;padding:5px 10px;font-size:12px}
#nota,.sub,.fuente,.leer,.gx-sub,.note,footer,.leyenda,.fila{color:var(--gris);font-size:12px}
.ctrl #nota{margin-left:auto;flex:1 1 180px;max-width:300px}
.banda,.plan-meta{background:var(--suave);border-left:4px solid var(--marca);padding:10px 14px;
 border-radius:8px;margin:12px 0}
.banda button{float:right}
.grid,.planes-grid,.gx-grid,.gx-opps{display:grid;gap:14px;margin-top:12px}
.bloque,.section,.plan-lbl,.callout,#paginas,.leer,.fuente,.gx-row,.subhead{margin-top:14px}
.kpis{grid-template-columns:repeat(6,minmax(0,1fr))}
.dos,.planes-grid,.gx-grid{grid-template-columns:repeat(2,minmax(0,1fr))}
.dos>:only-child,.gx-grid>:only-child,.dos>.ancho{grid-column:1/-1}
.dos>.ancho svg,.dos>:only-child svg{max-height:330px}
.tarjetas{grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr))}
#hojas .card{border:1px solid var(--borde);text-align:left;padding:14px}
#hojas .card.on{border-color:var(--marca);box-shadow:0 0 0 2px var(--suave)}
#hojas{margin-bottom:12px}
.kpi:first-child{border-top:4px solid var(--marca)}
.valor{font-weight:700;font-size:clamp(20px,1.9vw,25px);line-height:1.2;margin:4px 0}
.pos{color:var(--pos)}.neg{color:var(--neg)}.warn{color:var(--warn)}
.metrica{display:block;width:100%;text-align:left;border:2px solid transparent;transition:border-color .15s}
.metrica:hover{border-color:#b9b6ff}.metrica.on{border-color:var(--marca)}
.linea,.fila,.gx-top,.plan-head{justify-content:space-between}
.fila{display:flex;flex-wrap:wrap;gap:3px 8px;margin-top:3px}
.etiqueta,.pill,.chip{font-size:12px;padding:2px 8px;border-radius:10px;font-weight:600;white-space:nowrap}
.etiqueta{background:#687287;color:white}
.etiqueta.pos{background:var(--pos)}.etiqueta.warn{background:var(--warn)}.etiqueta.neg{background:var(--neg)}
.barra,.gx-bar,.franja{display:block;position:relative;background:#eceef3;height:13px;border-radius:8px;
 margin:8px 0}
.barra i,.gx-bar i{display:block;height:100%;border-radius:inherit}
.barra b,.barra u{position:absolute;width:2px;bottom:-3px;top:-3px;background:#111}
.barra u{background:#818896;width:3px;top:-2px;bottom:-2px}
.franja{display:flex;overflow:hidden;height:17px;margin:9px 0 12px}
.lista{display:grid;gap:6px;margin-top:8px}
.item{display:block;text-align:left;width:100%;border-radius:8px;padding:5px;font-size:12px}
.item .linea{font-weight:600;flex-wrap:nowrap;font-size:13px}
.item .fila{font-size:11.5px}.item .barra{height:14px;margin:6px 0}
.item:hover,button:hover:not(.on,.metrica,.accion,.etiqueta),tr:hover{background-color:#f3f4ff}
.puesto,.gx-num{border-radius:16px;background:#293143;color:white;padding:3px 8px;font-size:11px;flex:none}
.lista>:first-child .puesto{background:var(--marca)}
.nombre{flex:1;min-width:0;text-align:left}
.total{border-top:1px dashed #c7cbd5;margin-top:3px;padding-top:9px;font-weight:600}
.punto{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:5px}
svg{width:100%;height:auto;display:block;margin-top:9px}
svg text{font:12px "Segoe UI",sans-serif;fill:var(--gris)}
svg .rotulo{fill:white;font-size:11px;pointer-events:none}
.leyenda{gap:6px 13px;margin-top:7px}
[data-accion],summary{cursor:pointer}
[data-tip]:hover{filter:brightness(.94)}
.scroll,.table-scroll{max-width:100%;overflow:auto;margin-top:9px;max-height:460px}
table{width:100%;border-collapse:collapse;font-size:12.5px}
th,td{padding:7px 8px;text-align:right;white-space:nowrap;border-bottom:1px solid var(--borde)}
th{background:#292e39;color:white;font-weight:600}
th:first-child,td:first-child{text-align:left}
thead{position:sticky;top:0;z-index:2}th button{background:transparent}th button:hover{color:var(--oscuro)}
tfoot,.suma{font-weight:700;background:#f1f2f7}
.calor{border-spacing:3px;border-collapse:separate;font-size:11px}
.calor td,.calor th{text-align:center;border:0;padding:0}
.calor th,.calor td:first-child{background:white;color:var(--gris);padding:3px}
.calor td:first-child{position:sticky;left:0;text-align:left;font-weight:600;z-index:1}
.calor .etiqueta{width:100%;font-size:11px;padding:7px 3px;border-radius:5px}
.calor .on{outline:2px solid #292e39;outline-offset:-2px}
.futuro{opacity:.46}
.rayado,.calor .rayado{background:repeating-linear-gradient(45deg,#e0e3ff 0 3px,#fff 3px 6px);
 color:var(--oscuro)}
.ejecutivas{border-left:5px solid var(--marca)}
ul,ol{margin:6px 0 0;padding-left:18px;line-height:1.55}li{margin-bottom:5px}
#tip{position:fixed;pointer-events:none;background:#202333;color:white;padding:8px 11px;border-radius:8px;
 font-size:12px;z-index:20;max-width:min(275px,90vw);white-space:pre-line}
summary,.subhead,.plan-valor,.gx-monto,.plan-num{font-weight:700}
.chip,.pill,.plan-ctrl,.gx-acc,.leer{display:inline-block;padding:6px 9px;background:var(--suave);
 border-radius:7px;margin:3px;white-space:normal}
.leer b,.gx-monto b{margin-right:6px}
.gx-opp,.gx-lever{display:grid;grid-template-columns:auto 1fr auto;align-items:center;gap:12px}
.gx-opp p,.note,.plan-valor,.gx-card p,.section details{margin:8px 0}
.gx-monto,.plan-valor{color:var(--oscuro);font-size:16px}
.gx-bar{height:8px}.plan h3{color:var(--tinta);margin:10px 0}.plan{color:var(--tinta)}
.gx-card .subhead{margin-top:0}
footer{font-size:11.5px;text-align:center;margin-top:20px;line-height:1.6}
@media(max-width:1100px){
 .kpis{grid-template-columns:repeat(3,minmax(0,1fr))}
 .ctrl{gap:9px}.ctrl #nota{max-width:none}
}
@media(max-width:900px){.dos,.planes-grid,.gx-grid{grid-template-columns:1fr}}
@media(max-width:640px){
 header{padding:13px 14px}h1{font-size:19px}header p{font-size:12px}
 main{padding:10px}.grid{gap:9px}.card,.plan,.ctrl{padding:11px}
 .kpis{grid-template-columns:repeat(2,minmax(0,1fr))}
 .ctrl{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));max-height:36vh}
 .ctrl>div:first-child,#nota{grid-column:1/-1}.ctrl label{letter-spacing:0;font-size:10px}
 select,.seg button{padding:6px;font-size:16px}.gx-opp{grid-template-columns:1fr}
 .gx-num{display:none}.valor{font-size:20px}.seg{max-width:100%}
 svg text{font-size:14px}
}
@media print{
 .ctrl,#tip,.accion,#registros{display:none!important}
 body{background:white;print-color-adjust:exact;-webkit-print-color-adjust:exact}
 main{padding:0}.scroll,.table-scroll{max-height:none;overflow:visible}
 th,td,.calor .etiqueta{font-size:9px;padding:3px;white-space:normal}
 .card,.plan,.gx-card{break-inside:avoid;border:1px solid var(--borde)}
}
"""


_JS_APP = r"""
(function(){
"use strict";
let C=window.__CFG, D=window.__DATA, metricas=C.metricas;
const hojas=[{config:C,data:D,diagnostico:C.diagnostico},...(C.hojas||[])];
let hojaActiva=0;
const $=id=>document.getElementById(id);
// Los textos se escriben en español; en otro idioma Python manda su traducción (window.__TXT).
const T=(texto,campos)=>{
  const uno=campos&&String(campos.n)==="1"?(window.__UNO||{})[texto]:null;
  const s=uno??(window.__TXT||{})[texto]??texto;
  return campos?s.replace(/\{(\w+)\}/g,(_,n)=>campos[n]):s;
};
const INGLES=C.idioma==="en";
const MESES=T("Enero Febrero Marzo Abril Mayo Junio Julio Agosto Septiembre Octubre Noviembre Diciembre").split(" ");
const MARCA="#4F46E5", GRIS="#9099a9", TINTA="#282c36";
const PALETA=[MARCA,"#1675bb","#8850ab","#22617c","#6474bc","#a45790"];
const colores={pos:"#14804d",warn:"#d18408",neg:"#c8323d","":GRIS};
const nd=T("n/d"), hay=Number.isFinite;
const esc=v=>String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const tip=t=>`data-tip="${esc(t)}"`;
function poner(id,html){
  $(id).hidden=!html;
  $(id).innerHTML=html;
}
const unir=(xs,fn)=>xs.map(fn).join("");
const suma=xs=>xs.reduce((a,b)=>a+b,0);
function media(xs){
  const validos=xs.filter(hay);
  return validos.length?suma(validos)/validos.length:null;
}
function mediana(xs){
  const v=xs.filter(hay).sort((a,b)=>a-b), n=v.length;
  return n?(v[Math.floor(n/2)]+v[Math.floor((n-1)/2)])/2:null;
}
const cociente=(v,b)=>hay(v)&&b>0?v/b:null;
const resta=(v,b)=>hay(v)&&hay(b)?v-b:null;
const cambio=(v,b)=>hay(b)&&b!==0&&hay(v)?(v-b)/Math.abs(b):null;
// Mismo formato que el resto de la app (core/diagnostics._fmt): punto decimal, «6.4K», «243.8M», «1.6 mil M».
const entero=new Intl.NumberFormat(INGLES?"en-US":"es-CO",{maximumFractionDigits:0,useGrouping:"always"});
const formato=[0,1,2].map(d=>new Intl.NumberFormat("en-US",{maximumFractionDigits:d,useGrouping:INGLES}));
const num=(v,d=0)=>d===0||Number.isInteger(v)?entero.format(v):formato[d].format(v);
const uno=new Intl.NumberFormat("en-US",{minimumFractionDigits:1,maximumFractionDigits:1,useGrouping:false});
function compacto(v){
  if(!hay(v)) return nd;
  const a=Math.abs(v);
  if(a>=1e9) return uno.format(v/1e9)+T(" mil M");
  if(a>=1e6) return uno.format(v/1e6)+"M";
  if(a>=1e3) return uno.format(v/1e3)+"K";
  return num(v,a<10?2:a<100?1:0);
}
function fmtM(v,m){
  if(!hay(v)) return nd;
  return m.pct?num(m.fraccion?v*100:v,1)+"%":compacto(v);
}
const signo=v=>v>0?"+":"";
const fmtPct=(f,conSigno=false)=>hay(f)?(conSigno?signo(f):"")+num(f*100,1)+"%":nd;
const pp=v=>hay(v)?signo(v)+num(v*100,1)+T(" pp"):nd;
const tono=(v,m)=>!hay(v)?"":m.menos?(v<=1?"pos":v<=1.1?"warn":"neg"):(v>=1?"pos":v>=.9?"warn":"neg");
// Sin meta, el semáforo mide contra su propia historia: ≥ 0 bien, hasta −10 % en riesgo, peor mal.
const semCrec=(v,m)=>{if(!hay(v)) return ""; const x=m.menos?-v:v; return x>=0?"pos":x>=-.1?"warn":"neg";};
const tendencia=(v,m)=>!hay(v)||v===0?"":(v>0)!==m.menos?"pos":"neg";
const etiqueta=(t,c)=>`<span class="etiqueta ${c}">${t}</span>`;
const linea=(a,b)=>`<span class="fila"><span>${a}</span><span>${b}</span></span>`;
const punto=c=>`<i class="punto" style="background:${c}"></i>`;
const tarjeta=(titulo,nota,cuerpo)=>`<article class="card"><h2>${titulo}</h2>
  <div class="sub">${nota}</div>${cuerpo}</article>`;
const bloque=(t,html)=>html?`<h3>${t}</h3>${html}`:"";
const accion=(tipo,n,j="")=>`data-accion="${tipo}" data-n="${n}" data-j="${j}"`;
const boton=(tipo,n,t,j="",clase="accion")=>`<button class="${clase}" ${accion(tipo,n,j)}>${t}</button>`;

// Meses consecutivos, incluso cuando hay huecos en el archivo.
const clave=s=>Number(s.slice(0,4))*12+Number(s.slice(5,7))-1;
const anio=k=>Math.floor(k/12);
const mes=k=>MESES[k%12].slice(0,3);
const fecha=k=>mes(k)+" "+anio(k);
let fechas, conFecha, calendario, ultimo, fin, anios, filas, periodo, parcial, cerrados, inicial, S, columnas;
function cargarHoja(indice, elemento=null){
  const anterior=S?{...S,col:metricas[S.j].col}:null;
  hojaActiva=indice;
  C=hojas[indice].config; D=hojas[indice].data; metricas=C.metricas;
  fechas=D.fecha?.v||[]; conFecha=fechas.length>0;
  calendario=[...new Set(fechas.map(clave))].sort((a,b)=>a-b);
  ultimo=calendario.at(-1); fin=conFecha?anio(ultimo):0;
  anios=[...new Set(calendario.map(anio))];
  filas=Array.from({length:D.n},(_,i)=>i);
  periodo=conFecha?D.fecha.c.map(c=>c<0?null:clave(fechas[c])):filas.map(()=>0);
  const jPrincipal=Math.max(0,metricas.findIndex(m=>m.col===C.principal));
  parcial=mesEnCurso(metricas[jPrincipal]); cerrados=calendario.filter(k=>k!==parcial);
  inicial=cortePorDefecto(metricas[jPrincipal],fin);
  S={j:jPrincipal,dim:0,cod:-1,
     y:fin,contra:anios.includes(fin-1)?fin-1:anios.at(-2)??fin-1,
     corte:inicial??0,abiertos:new Set(),pagina:0};
  if(anterior){
    if(anios.includes(anterior.y)) S.y=anterior.y;
    if(anios.includes(anterior.contra)&&anterior.contra!==S.y) S.contra=anterior.contra;
    else if(S.contra===S.y) S.contra=anios.filter(y=>y!==S.y).at(-1)??S.y-1;
    if(anio(anterior.corte)===S.y) S.corte=anterior.corte;
    else S.corte=S.y===fin?inicial:S.y*12+11;
    const j=metricas.findIndex(m=>m.col===anterior.col);
    if(j>=0) S.j=j;
    parcial=mesEnCurso(metricas[S.j]);
    cerrados=calendario.filter(k=>k!==parcial);
  }
  if(elemento!==null){
    const eje=C.dims.findIndex(d=>D.dims[d.col].v.includes(elemento));
    if(eje>=0){S.dim=eje;S.cod=D.dims[C.dims[eje].col].v.indexOf(elemento);}
  }
  columnas=columnasDeHoja();
  if(hojas.length>1){
    $("fuente-actual").textContent=C.archivo+" · "+C.hoja+" · "+C.periodo+" · "+T("Generado el {fecha}",{fecha:C.generado});
    $("pie-hoja").textContent=T("Fuente · {fuente} · {n} registros incluidos.",{fuente:C.archivo+" · "+C.hoja,n:num(C.incluidas)});
    poner("diagnostico",hojas[indice].diagnostico?
      '<h3>'+T("Diagnóstico del archivo completo")+'</h3><p>'+T("No cambia con los filtros.")+'</p>'+hojas[indice].diagnostico:"");
    poner("incluye",C.franja);
    poner("aviso-hoja",C.incluidas<C.totalFilas?
      '<p class="banda">'+T("Por tamaño se incluyen las {n} filas más recientes de {total}.",{n:num(C.incluidas),total:num(C.totalFilas)})+'</p>':"");
  }
}
function cortePorDefecto(m,y){
  if(!conFecha) return 0;
  if(y!==fin) return y*12+11;
  const c=D.cortes?.[m.col];
  return c&&anio(clave(c[0]))===y?clave(c[0])-Number(c[1]):(cerrados.at(-1)??ultimo);
}
function mesEnCurso(m){
  if(!conFecha) return null;
  const c=D.cortes?.[m?.col];
  if(c) return c[1]?clave(c[0]):null;
  const dias=new Map();
  for(const s of fechas) dias.set(clave(s),Number(s.slice(8,10)));
  const dia=dias.get(ultimo), habitual=mediana([...dias.values()].slice(0,-1));
  const cierre=new Date(fin,ultimo%12+1,0).getDate();
  return (dia!==1&&dia<cierre)||(habitual>=20&&dia<habitual*.7)?ultimo:null;
}
const desfase=()=>12*(S.y-S.contra);
const vista=()=>D.dims[C.dims[S.dim]?.col];
const nombre=cod=>cod<0?T("Grupo"):vista().v[cod];
const individual=()=>S.cod>=0;
const real=(m,i)=>m.col==="__conteo__"?1:D.met[m.col][i];
const mesesDe=y=>calendario.filter(k=>anio(k)===y);
function periodoFoco(){
  if(!conFecha) return {meses:[],claves:[0],historia:[],texto:T("Toda la hoja"),anterior:false};
  const datos=mesesDe(S.y), primero=S.y*12;
  const meses=Array.from({length:12},(_,i)=>primero+i);
  const claves=datos.filter(k=>k<=S.corte), historia=cerrados.filter(k=>k<=S.corte);
  const texto=S.corte<primero?T("Sin meses cerrados"):(primero===S.corte?"":mes(primero)+" – ")+fecha(S.corte);
  return {meses,claves,historia,texto,anterior:claves.some(k=>calendario.includes(k-desfase()))};
}

// Se acumulan suma y cantidad por mes, para no promediar promedios.
function agregar(mapa,k,v,meta=false){
  if(!hay(v)||k===null) return;
  if(!mapa.has(k)) mapa.set(k,{s:0,n:0,t:0,q:0});
  const a=mapa.get(k);
  if(meta){a.t+=v;a.q++;}else{a.s+=v;a.n++;}
}
function agrupar(m){
  const total=new Map(), grupos=(vista()?.v||[]).map(()=>new Map());
  const obj=D.objetivos[m.col], dim=vista();
  function incluir(k,c,v,meta){
    agregar(total,k,v,meta);
    if(c>=0) agregar(grupos[c],k,v,meta);
  }
  for(const i of filas){
    incluir(periodo[i],dim?.c[i],real(m,i),false);
    if(m.meta&&!obj) incluir(periodo[i],dim?.c[i],D.met[m.meta][i],true);
  }
  // Una meta de supervisor no se copia a cada producto.
  if(obj){
    const eje=obj.dims[C.dims[S.dim]?.col];
    const codigos=new Map(dim?.v.map((v,i)=>[v,i]));
    const meses=obj.mes.v.map(clave);
    obj.valor.forEach((v,i)=>{
      const k=meses[obj.mes.c[i]];
      if(hay(k)) incluir(k,eje?codigos.get(eje.v[eje.c[i]]):-1,v,true);
    });
  }
  return {total,grupos,metaPorElemento:!!m.meta&&(!obj||!!obj.dims[C.dims[S.dim]?.col])};
}
function acumular(datos,claves,m){
  let s=0,n=0,t=0,q=0,conMeta=0,nConMeta=0;
  const media=m.agg==="mean";
  for(const k of claves){
    const a=datos.get(k);
    if(!a) continue;
    s+=a.s;n+=a.n;
    if(a.n&&a.q&&a.t>0){
      t+=a.t;q+=a.q;conMeta+=a.s;nConMeta+=a.n;
    }
  }
  const v=n?s/(media?n:1):null, meta=q?t/(media?q:1):null;
  const comparable=nConMeta?conMeta/(media?nConMeta:1):null;
  const abierto=claves.includes(parcial);
  const pc=abierto?null:cociente(comparable,meta);
  return {v,meta,pc,brecha:hay(pc)?comparable-meta:null,abierto};
}
function comparar(datos,claves,m){
  const actual=acumular(datos,claves,m);
  const ant=acumular(datos,claves.map(k=>k-desfase()),m);
  // No enfrentar acumulados con distinta cobertura ni juzgar el mes abierto.
  const iguales=claves.every(k=>!!datos.get(k)?.n===!!datos.get(k-desfase())?.n);
  const varAnual=!actual.abierto&&iguales?cambio(actual.v,ant.v):null;
  const mismasMetas=iguales&&claves.every(k=>(datos.get(k)?.t>0)===(datos.get(k-desfase())?.t>0));
  return {...actual,ant,varAnual,delta:mismasMetas?resta(actual.pc,ant.pc):null};
}
function modelo(m,j,p){
  const {total,grupos,metaPorElemento}=agrupar(m);
  const criterio=metaPorElemento?m.ranking:"crecimiento";
  const dos=p.historia.slice(-2);
  const interanual=p.anterior;
  function resumen(datos,cod){
    const x=comparar(datos,p.claves,m);
    const valor=k=>acumular(datos,[k],m).v;
    const previo=valor(dos[0]), reciente=valor(dos[1]);
    const crecimiento=interanual?x.varAnual:cambio(reciente,previo);
    const indice=criterio==="cumplimiento"?x.pc:crecimiento;
    return {...x,datos,cod,valor,crecimiento,indice,pos:null};
  }
  const grupo=resumen(total,-1), todos=grupos.map(resumen);
  const seleccion=individual()?todos[S.cod]:grupo;
  const visibles=todos.filter(x=>hay(x.v));
  const sumable=m.agg==="sum";
  const admitePeso=sumable&&grupo.v>0&&visibles.every(x=>x.v>=0);
  for(const x of [grupo,...todos]){
    x.peso=admitePeso?cociente(x.v,grupo.v):null;
    x.pesoAnt=sumable&&!x.abierto?cociente(x.ant.v,grupo.ant.v):null;
  }
  const orden=visibles.filter(x=>hay(x.indice)).sort((a,b)=>(m.menos?1:-1)*(a.indice-b.indice));
  orden.forEach((x,i)=>x.pos=i&&orden[i-1].indice===x.indice?orden[i-1].pos:i+1);
  const pesos=visibles.slice().sort((a,b)=>b.v-a.v);
  const base=interanual?T("mismo periodo de {anio}",{anio:S.contra}):dos.length===2?fecha(dos[1])+" vs "+fecha(dos[0]):T("sin base");
  const descripcion=criterio==="cumplimiento"?T("cumplimiento de su meta"):T("crecimiento propio · {base}",{base});
  return {m,j,p,grupo,todos,seleccion,visibles,orden,pesos,criterio,descripcion,base,admitePeso,sumable,
          n:visibles.length,meta:individual()?metaPorElemento:!!m.meta};
}
const puesto=(x,a)=>x.pos?T("#{pos} de {n}",{pos:x.pos,n:a.n}):T("Sin puesto");
const nivel=(x,a)=>a.criterio==="cumplimiento"?fmtPct(x.pc):fmtPct(x.crecimiento,true);
const estado=(x,a)=>a.criterio==="cumplimiento"?tono(x.pc,a.m):semCrec(x.crecimiento,a.m);
const mensual=(x,k,m)=>comparar(x.datos,[k],m);
const nombreM=a=>esc(a.m.label);
const quien=()=>esc(nombre(S.cod));
const serie=(a,x=a.seleccion)=>a.p.meses.map(k=>mensual(x,k,a.m));

function controles(a){
  const opciones=(vs,actual)=>unir(vs,([n,t])=>`<option value="${n}" ${n===actual?"selected":""}>${esc(t)}</option>`);
  const segmento=(tipo,n,t,actual)=>boton(tipo,n,esc(t),"",n===actual?"on":"");
  poner("f_metrica",unir(metricas,(m,j)=>segmento("metrica",j,m.label,S.j)));
  $("w_vista").hidden=C.dims.length<2;
  poner("f_vista",opciones(C.dims.map((d,i)=>[i,d.label]),S.dim));
  $("w_elemento").hidden=!vista();
  poner("f_elemento",opciones([[-1,T("Todos")],...(vista()?.v||[]).map((v,i)=>[i,v])],S.cod));
  $("w_anio").hidden=$("w_corte").hidden=!conFecha;
  poner("f_anio",unir(anios,y=>segmento("anio",y,y,S.y)));
  $("w_contra").hidden=anios.length<2;
  poner("f_contra",opciones(anios.filter(y=>y!==S.y).map(y=>[y,y]),S.contra));
  const cortes=Array.from({length:S.y===fin?ultimo%12+1:12},(_,i)=>S.y*12+i);
  const opcionesCorte=cortes.map(k=>[k,MESES[k%12]+(k===parcial?T(" (en curso)"):"")]);
  if(S.y===fin&&parcial===S.y*12) opcionesCorte.unshift([S.y*12-1,T("Sin meses cerrados")]);
  poner("f_corte",opciones(opcionesCorte,S.corte));
  let nota=a.p.texto+". ";
  if(a.seleccion.abierto) nota+=T("Corte parcial sin evaluación. Las alertas usan meses cerrados.");
  else if(conFecha) nota+=a.p.anterior?T("Comparación con los mismos meses de {anio}.",{anio:S.contra})
    :a.p.historia.length>=2?T("Crecimiento entre cierres · {base}.",{base:a.base}):T("Sin periodo anterior comparable.");
  if(a.m.menos) nota+=" "+T("Menos es mejor.");
  $("nota").textContent=nota;
  poner("individual",individual()?boton("elemento",-1,T("Ver todos"))+`<b>${T("Vista individual · {quien}",{quien:quien()})}</b>
    ${T("Solo se muestran sus datos. El puesto y las referencias usan el grupo completo.")}`:"");
}

function indicadores(a){
  const {m,seleccion:x,p}=a, f=v=>fmtM(v,m);
  function k(t,v,nota,c=""){
    return `<div class="card kpi"><small>${t}</small><div class="valor ${c}">${v}</div>
      <div class="sub">${nota}</div></div>`;
  }
  const antes=v=>!conFecha?T("Toda la hoja"):v===nd?T("Sin {anio} en el archivo",{anio:S.contra}):(S.contra)+" · "+v;
  const meses=p.claves.filter(k=>k!==parcial).map(k=>mensual(x,k,m));
  const cuenta=vs=>{
    const base=vs.filter(hay);
    return base.length?T("{a} de {b}",{a:base.filter(v=>tono(v,m)==="pos").length,b:base.length}):nd;
  };
  const prom=media(meses.map(r=>r.v)), ultimo=meses.at(-1)?.v;
  const mediaPrevia=media(meses.slice(0,-1).map(r=>r.v)), dif=cambio(ultimo,mediaPrevia);
  const hist=meses.map(r=>r.varAnual);
  const real=k(m.agg==="mean"?T("Real promedio"):T("Real acumulado"),f(x.v),conFecha?antes(f(x.ant.v)):p.texto);
  const peso=a.sumable?k(T("Participación en el grupo"),fmtPct(x.peso),
    individual()?(hay(x.pesoAnt)?antes(fmtPct(x.pesoAnt))+" · "+pp(resta(x.peso,x.pesoAnt)):antes(nd))
      :T("{n} elementos con datos",{n:a.n}))
    :k(T("Registros"),num(elegidas.length),T("Base del promedio"));
  const crecimiento=k(T("Crecimiento"),fmtPct(x.crecimiento,true),a.base,semCrec(x.crecimiento,m));
  let html="";
  if(a.meta){
    html=k(T("Cumplimiento acumulado"),fmtPct(x.pc),
      hay(x.ant.pc)?antes(fmtPct(x.ant.pc))+" · "+pp(x.delta):antes(nd),tono(x.pc,m))
      +k(T("Meta acumulada"),f(x.meta),antes(f(x.ant.meta)))+real;
    if(conFecha) html+=crecimiento+k(m.menos?T("Meses dentro del límite"):T("Meses ≥ 100 %"),cuenta(meses.map(r=>r.pc)),
      antes(cuenta(meses.map(r=>r.ant.pc))));
  }else if(conFecha){
    html=real+k(T("Promedio mensual"),f(prom),T("Meses cerrados"))+crecimiento+
      (hay(dif)?k(T("Último cierre vs promedio"),fmtPct(dif,true),T("Promedio previo · {valor}",{valor:f(mediaPrevia)}),semCrec(dif,m))
       :k(T("Meses cerrados"),num(meses.filter(r=>hay(r.v)).length),T("En {anio}",{anio:S.y})))+
      (hist.some(hay)?k(T("Meses con mejora"),cuenta(hist.map(v=>hay(v)?1+v:null)),T("Vs mismo mes de {anio}",{anio:S.contra}))
       :k(T("Meses con datos"),num(meses.filter(r=>hay(r.v)).length),T("Hasta el último cierre")));
  }else{
    html=real+k(T("Elementos con datos"),num(a.n),vista()?esc(C.dims[S.dim].label):T("Sin dimensión"));
  }
  poner("kpis",html+peso);
}
function barra(v,max,color,meta,ant,texto){
  const ancho=n=>Math.min(100,Math.max(0,100*n/max));
  return `<span class="barra" ${tip(texto)}><i style="width:${ancho(v)}%;background:${color}"></i>
    ${hay(ant)?`<u style="left:${ancho(ant)}%"></u>`:""}
    ${hay(meta)?`<b style="left:${ancho(meta)}%"></b>`:""}</span>`;
}
function fichaMetrica(a){
  const {m,seleccion:x,j}=a, f=v=>fmtM(v,m), brecha=x.brecha;
  const color=a.meta?tono(x.pc,m):semCrec(x.crecimiento,m);
  const valor=a.meta?fmtPct(x.pc):hay(x.crecimiento)?fmtPct(x.crecimiento,true):f(x.v);
  let cuerpo=`<span class="linea"><strong>${nombreM(a)} · ${quien()}</strong>${etiqueta(valor,color)}</span>`;
  if(a.meta){
    if(hay(x.pc)) cuerpo+=barra(x.pc,Math.max(1.3,x.pc),colores[color],1,null,
      T("Real {real} · Meta {meta} · {pct}",{real:f(x.v),meta:f(x.meta),pct:fmtPct(x.pc)}));
    if(conFecha&&hay(x.ant.pc)) cuerpo+=linea(S.contra+" · "+fmtPct(x.ant.pc),pp(x.delta));
    if(hay(brecha)){
      const label=m.menos?(brecha>0?T("Exceso vs meta"):T("Margen vs meta")):(brecha>=0?T("Superávit vs meta"):T("Brecha vs meta"));
      cuerpo+=linea(label,`<b class="${color}">${signo(brecha)}${f(brecha)}</b>`);
    }else cuerpo+=linea(T("Real {valor}",{valor:f(x.v)}),x.abierto?T("En curso"):T("Sin meta comparable"));
  }else{
    const ref=a.p.anterior?x.ant.v:x.valor(a.p.historia.at(-2));
    const v=a.p.anterior?x.v:x.valor(a.p.historia.at(-1));
    if(hay(v)&&hay(ref)) cuerpo+=barra(v,Math.max(v,ref,1)*1.1,MARCA,null,ref,a.base+" · "+f(v)+" vs "+f(ref));
    cuerpo+=linea(T("Real · {valor}",{valor:f(x.v)}),conFecha?a.base:a.p.texto);
    if(hay(ref)) cuerpo+=linea(T("Anterior · {valor}",{valor:f(ref)}),T("Último · {valor}",{valor:f(v)}));
  }
  return boton("metrica",j,cuerpo,"","card metrica"+(j===S.j?" on":""));
}
function ranking(a){
  if(!a.orden.length||a.seleccion.abierto) return "";
  const {orden,m,j,grupo}=a,f=v=>fmtM(v,m), expandido=S.abiertos.has(j);
  const max=Math.max(1,...orden.flatMap(x=>[x.v,x.meta,x.ant.v]))*1.05;
  const limite=C.limiteRanking;
  const lista=orden.slice(0,expandido?orden.length:limite);
  const html=unir(lista,x=>{
    const peso=hay(x.peso)?T("Pesa {pct} del grupo",{pct:fmtPct(x.peso)}):T("Real · {valor}",{valor:f(x.v)});
    const ref=(a.criterio==="cumplimiento"?T("Meta {valor}",{valor:f(x.meta)})+" · ":"")+f(x.v);
    const ayuda=nombre(x.cod)+" · "+puesto(x,a)+"\n"+ref+" · "+nivel(x,a)+
      (hay(x.ant.v)?"\n"+(S.contra)+" · "+f(x.ant.v):"");
    return boton("elemento",x.cod,`<span class="linea" ${tip(ayuda)}>
      <span class="puesto">${puesto(x,a)}</span><span class="nombre">${esc(nombre(x.cod))}</span>
      ${etiqueta(nivel(x,a),estado(x,a))}</span>`+
      barra(x.v,max,colores[estado(x,a)],x.meta,x.ant.v,ayuda)+linea(peso,ref),j,"item");
  });
  const mas=orden.length>limite?boton("expandir",j,expandido?T("Ver menos"):T("Ver los {n}",{n:orden.length})):"";
  const faltan=a.n-orden.length;
  const nota=T("Orden por {criterio}",{criterio:a.descripcion})+(m.menos?" · "+T("Menos es mejor"):"")+
    (faltan?" · "+T("{n} sin referencia",{n:faltan}):"");
  const pie=`<div class="total">Σ ${T("Grupo")} · ${f(grupo.v)} ${nivel(grupo,a)}
    ${linea(hay(grupo.meta)?T("Meta {valor}",{valor:f(grupo.meta)}):"",hay(grupo.ant.v)?S.contra+" · "+f(grupo.ant.v):"")}</div>`;
  return tarjeta(nombreM(a),nota,`<div class="lista">${html}${mas}${pie}</div>`);
}
// Se conserva el mismo conjunto de elementos y colores en toda la serie mensual.
function partes(a){
  const primeros=a.pesos.length<=8?a.pesos:a.pesos.slice(0,C.limiteParticipacion);
  const franjas=primeros.map((x,i)=>({cod:x.cod,n:nombre(x.cod),c:PALETA[i],x}));
  if(a.pesos.length>primeros.length){
    const resto=a.todos.filter(x=>!primeros.includes(x));
    function agregado(fn){
      const vs=resto.map(fn).filter(hay);
      return vs.length?suma(vs):null;
    }
    franjas.push({cod:-2,n:C.otros,c:GRIS,x:{v:agregado(x=>x.v),peso:agregado(x=>x.peso),
      pesoAnt:agregado(x=>x.pesoAnt),valor:k=>agregado(x=>x.valor(k))}});
  }
  return franjas;
}
function peso(a){
  if(!a.admitePeso||!a.n) return "";
  const lista=partes(a);
  const max=Math.max(...lista.flatMap(t=>[t.x.peso,t.x.pesoAnt]),.01)*1.05;
  const franja=unir(lista,({x,c,n,cod})=>{
    const atrib=cod>=0?accion("elemento",cod,a.j):"";
    return `<span ${atrib} ${tip(n+" · "+fmtPct(x.peso))} style="width:${100*x.peso}%;background:${c}"></span>`;
  });
  const html=unir(lista,({x,c,n,cod})=>{
    const sub=hay(x.pesoAnt)?S.contra+" · "+fmtPct(x.pesoAnt)+" · "+pp(resta(x.peso,x.pesoAnt)):"";
    const ayuda=n+" · "+fmtPct(x.peso)+"\n"+sub;
    const contenido=`<span class="linea"><span>${punto(c)}${esc(n)}</span><b>${fmtPct(x.peso)}</b></span>`
      +barra(x.peso,max,c,null,x.pesoAnt,ayuda)+linea(T("Real · {valor}",{valor:fmtM(x.v,a.m)}),sub);
    return cod>=0?boton("elemento",cod,contenido,a.j,"item"):`<div class="item">${contenido}</div>`;
  });
  const sinAsignar=1-suma(lista.map(t=>t.x.peso));
  const nota=sinAsignar>.00001?" · "+T("Sin asignar {pct}",{pct:fmtPct(sinAsignar)}):"";
  return tarjeta(nombreM(a),T("Total del grupo · {valor}",{valor:fmtM(a.grupo.v,a.m)})+nota,
    `<div class="franja">${franja}</div>${html}`);
}
function comparaciones(modelos){
  const coleccion=(titulo,sub,fn)=>{
    const html=individual()?"":unir(modelos,fn);
    return html?bloque(titulo,`<p class="sub">${sub}</p><div class="grid tarjetas">${html}</div>`):"";
  };
  poner("metricas",unir(modelos,fichaMetrica));
  poner("ranking",coleccion(T("Ranking por métrica"),T("Marca negra = meta · Trazo gris = año anterior. El tamaño de la barra muestra el real. El puesto depende del desempeño de cada elemento."),ranking));
  poner("peso",coleccion(T("Cuánto pesa cada uno"),T("Participación en el total del grupo · El trazo gris indica la participación del año anterior."),peso));
}

// Un solo trazador SVG para barras, líneas, ejes y participación apilada.
let contador=0;
function grafico(a,titulo,sub,series,op={}){
  const datos=series.filter(s=>s.v.some(hay));
  if(!datos.length) return "";
  const meses=a.p.meses, W=640, H=276, izq=70, der=623;
  const alto=224, pie=242, paso=(der-izq)/meses.length, x=i=>izq+paso*(i+.5);
  const id="rayas"+(++contador);
  let svg=`<svg viewBox="0 0 ${W} ${H}" aria-label="${esc(titulo)}" role="img">
    <defs><pattern id="${id}" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
    <rect width="3" height="7" fill="white" opacity=".8"/></pattern></defs>`;
  const linea=(x1,y1,x2,y2,c,estilo="")=>`<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}"
    stroke="${c}" ${estilo}/>`;
  const texto=(x,y,t,ancla="middle",clase="")=>`<text x="${x}" y="${y}" text-anchor="${ancla}"
    class="${clase}">${esc(t)}</text>`;
  const formato=v=>fmtM(v,a.m);
  function eje(){
    const vs=datos.flatMap(s=>s.v).filter(hay);
    const ref=op.ref, fmt=op.pct?fmtPct:formato;
    if(hay(ref)) vs.push(ref);
    const barras=datos.some(s=>s.barra);
    if(barras) vs.push(0);
    let min=Math.min(...vs), max=Math.max(...vs);
    const pad=(max-min||Math.abs(max)||1)*.1;
    if(!barras||min<0) min-=pad;
    if(!barras||max>=0) max+=pad;
    if(op.apilar){min=0;max=1;}
    const y=v=>pie-(v-min)*alto/(max-min);
    for(let i=0;i<=4;i++){
      const valor=min+(max-min)*i/4;
      svg+=linea(izq,y(valor),der,y(valor),"#e8ebf1");
      svg+=texto(izq-6,y(valor)+4,fmt(valor),"end");
    }
    if(hay(ref)) svg+=linea(izq,y(ref),der,y(ref),TINTA,'stroke-dasharray="4 4"');
    return y;
  }
  const y=eje();
  const barras=datos.filter(s=>s.barra), ancho=Math.min(64,paso*.74/(op.apilar?1:barras.length));
  const bases=meses.map(()=>0);
  meses.forEach((k,i)=>{
    svg+=`<g ${accion("corte",k)} opacity="${k>S.corte?.5:1}">${texto(x(i),264,mes(k))}</g>`;
    if(k===S.corte) svg+=linea(x(i),18,x(i),pie,MARCA,'stroke-dasharray="3 4" opacity=".32"');
    if(k===parcial) svg+=`<rect x="${x(i)-paso/2}" y="18" width="${paso}" height="224" fill="#eef0ff"/>
      <rect x="${x(i)-paso/2}" y="18" width="${paso}" height="224" fill="url(#${id})"/>`;
  });
  for(const s of datos){
    const escala=y;
    let anterior=null;
    s.v.forEach((v,i)=>{
      if(!hay(v)){anterior=null;return;}
      const k=meses[i], cx=x(i), cy=escala(v), color=s.color?s.color(v):s.c;
      const valor=op.pct?fmtPct(v):formato(v);
      const seleccionado=s.cod>=0?accion("elemento",s.cod):accion("corte",k);
      const ayuda=fecha(k)+(k===parcial?T(" (en curso)"):"")+" · "+s.n+"\n"+valor;
      svg+=`<g ${seleccionado} ${tip(ayuda)} opacity="${k>S.corte&&k!==parcial?.38:1}">`;
      if(s.barra){
        const bx=cx+(op.apilar?-.5:barras.indexOf(s)-barras.length/2)*ancho;
        const inicio=bases[i], fin=inicio+v, arriba=Math.min(y(inicio),y(fin));
        const h=Math.abs(y(inicio)-y(fin));
        const rect=`x="${bx}" y="${arriba}" width="${ancho-1}" height="${Math.max(1,h)}" rx="2"`;
        svg+=`<rect ${rect} fill="${color}"/>`;
        if(k===parcial||s.proyeccion) svg+=`<rect ${rect} fill="url(#${id})"/>`;
        if(op.apilar){
          bases[i]=fin;
          if(h>21&&k!==parcial) svg+=texto(cx,arriba+h/2+4,num(v*100)+"%","middle","rotulo");
        }else if(op.etiquetas) svg+=texto(cx,v>=0?cy-5:cy+13,num(v*100)+"%");
      }else{
        if(anterior) svg+=linea(anterior[0],anterior[1],cx,cy,s.c,
          'stroke-width="2.6"'+(s.punteada?' stroke-dasharray="4 4"':""));
        svg+=`<circle cx="${cx}" cy="${cy}" r="5.4" fill="${color}" stroke="white" stroke-width="1.6"/>`;
        anterior=[cx,cy];
      }
      svg+="</g>";
    });
  }
  const leyenda=unir(datos,s=>{
    const t=punto(s.c)+esc(s.n);
    return s.cod>=0?boton("elemento",s.cod,t,"",""):`<span>${t}</span>`;
  });
  const rayas=meses.includes(parcial)?'<span class="rayado">▧ '+T("En curso")+'</span>':"";
  return tarjeta(esc(titulo),sub,svg+`</svg><div class="leyenda">${leyenda}${rayas}</div>`);
}
function evolucion(a){
  const {p,m,seleccion:x}=a, vs=serie(a);
  if(!vs.some(r=>hay(r.v))) return "";
  const real=vs.map(r=>r.v), anterior=vs.map(r=>r.ant.v);
  const base=a.meta?vs.map(r=>r.meta):anterior;
  const razon=vs.map(r=>a.meta?r.pc:r.abierto?null:cociente(r.v,r.ant.v));
  const nota=T("Cifras mensuales");
  const nombreBase=a.meta?T("Meta"):String(S.contra);
  const par=(v,w)=>[{v:w,n:String(S.contra),c:GRIS},{v,n:String(S.y),c:MARCA}];
  let html=grafico(a,base.some(hay)?(a.meta?T("Meta vs real por mes"):T("Real vs {anio} por mes",{anio:nombreBase})):T("Real por mes"),
    m.menos?T("Menos es mejor")+" · "+(a.meta?T("Límite del 100 %"):T("Evolución mensual")):nota,[
      {v:base,n:nombreBase,c:"#c3c9d4",barra:true},{v:real,n:T("Real"),c:MARCA,barra:true}]);
  const opciones=a.meta?{pct:true,ref:1}:{};
  if(a.meta||anterior.some(hay)){
    html+=grafico(a,a.meta?T("Cumplimiento mensual"):T("Real mensual por año"),
      a.meta?T("La línea punteada marca el 100 %"):T("Comparación del mismo mes"),
      a.meta?par(razon,vs.map(r=>r.ant.pc)):par(real,anterior),opciones);
  }
  html+=grafico(a,T("Variación frente al año anterior"),T("Cambio frente al mismo mes del año anterior"),
    [{v:vs.map(r=>r.varAnual),n:T("Variación"),c:TINTA,barra:true,color:v=>colores[semCrec(v,m)]}],
    {ref:0,pct:true,etiquetas:true});
  const acumulado=desfase=>p.meses.map((k,i)=>{
    const claves=p.meses.slice(0,i+1).map(t=>t-desfase);
    if(!x.datos.get(k-desfase)?.n) return null;
    const r=acumular(x.datos,claves,m);
    return a.meta?r.pc:r.v;
  });
  html+=grafico(a,a.meta?T("Cumplimiento acumulado"):T("Real acumulado"),a.meta?
    T("Real y meta de los mismos meses"):T("Desde {mes} hasta cada mes",{mes:mes(p.meses[0])}),
    par(acumulado(0),acumulado(desfase())),opciones);
  return bloque(T("Evolución de la selección")+" · "+quien()+" · "+nombreM(a)+" · "+S.y,
    `<div class="grid dos">${html}</div>`);
}
function participacionMensual(a){
  if(!a.sumable||!vista()) return "";
  const lista=individual()?[{cod:S.cod,c:MARCA,n:nombre(S.cod),x:a.seleccion}]:partes(a);
  const ss=lista.map(({cod,c,n,x})=>({cod,c,n,barra:true,
    v:a.p.meses.map(k=>cociente(x.valor(k),a.grupo.valor(k)))}));
  a.p.meses.forEach((_,i)=>{
    if(ss.some(s=>s.v[i]<0)||suma(ss.map(s=>s.v[i]))>1.00001) ss.forEach(s=>s.v[i]=null);
  });
  return grafico(a,T("Participación mensual")+" · "+a.m.label,
    individual()?T("Peso en el grupo completo"):T("Porcentaje del total de cada mes. El espacio libre queda sin asignar."),
    ss,{apilar:true,pct:true});
}
function tabla(cabecera,filas,pie="",clase=""){
  return `<div class="scroll"><table class="${clase}"><thead>${cabecera}</thead>
    <tbody>${filas}</tbody>${pie?"<tfoot>"+pie+"</tfoot>":""}</table></div>`;
}
const encabezado=ts=>"<tr>"+unir(ts,t=>"<th>"+t+"</th>")+"</tr>";
function calor(a,modelos,porMetrica){
  if(!a.p.meses.length||(!porMetrica&&(individual()||!a.n))) return "";
  const filas=porMetrica?modelos.map(b=>[b,b.seleccion]):[...a.pesos,a.grupo].map(x=>[a,x]);
  const titulo=porMetrica?T("Mapa de calor por métrica")+" · "+quien():T("Mapa de calor por elemento")+" · "+nombreM(a);
  const cabecera=encabezado(["",...a.p.meses.map(mes)]);
  let hayDatos=false;
  const contenido=unir(filas,([b,x])=>{
    const etq=porMetrica?b.m.label:nombre(x.cod);
    const filtro=porMetrica?accion("metrica",b.j):accion("elemento",x.cod);
    const meta=porMetrica?b.meta:b.criterio==="cumplimiento";
    const celdas=unir(b.p.meses,k=>{
      const r=mensual(x,k,b.m);
      if(hay(r.v)) hayDatos=true;
      const anual=calendario.includes(k-desfase());
      const dif=anual?r.varAnual:cambio(r.v,x.valor(k-1));
      const v=r.abierto?null:meta?r.pc:dif;
      const color=r.abierto?"rayado":meta?tono(v,b.m):semCrec(v,b.m);
      const t=hay(v)?fmtPct(v,!meta):r.abierto&&hay(r.v)?T("en curso"):nd;
      const info=etq+" · "+fecha(k)+"\n"+T("Real {valor}",{valor:fmtM(r.v,b.m)})+(r.abierto?T(" (en curso)"):
        meta?" · "+T("Meta {valor}",{valor:fmtM(r.meta,b.m)}):" · vs "+fecha(k-(anual?desfase():1))+" "+fmtPct(dif,true));
      const activo=porMetrica&&b.j===S.j?" on":"";
      return `<td class="${k>S.corte&&!r.abierto?"futuro":""}"><button ${filtro} ${tip(info)}
        class="etiqueta ${color}${activo}">${t}</button></td>`;
    });
    return `<tr><td><button ${filtro}>${esc(etq)}</button></td>${celdas}</tr>`;
  });
  const ayuda=T("Con meta se muestra cumplimiento. Sin meta, variación interanual o frente al mes previo. Gris = sin referencia.");
  return hayDatos?tarjeta(titulo,ayuda,tabla(cabecera,contenido,"","calor")):"";
}

function ficha(a){
  if(!individual()) return "";
  const {p,m,seleccion:x,todos}=a, promedio=media(todos.map(t=>t.v));
  const nota=puesto(x,a)+" · "+a.descripcion+" · "+T("Promedio del grupo {valor}",{valor:fmtM(promedio,m)});
  const graf=p.meses.length?grafico(a,T("Evolución frente al promedio del grupo"),nota,[
    {v:p.meses.map(k=>media(todos.map(t=>t.valor(k)))),n:T("Promedio del grupo"),c:GRIS},
    {v:p.meses.map(x.valor),n:nombre(S.cod),c:MARCA}]):"";
  const cuerpo=unir(C.dims,(d,j)=>{
    if(j===S.dim) return "";
    const dim=D.dims[d.col], mapa=new Map();
    for(const i of elegidas) if(dim.c[i]>=0) agregar(mapa,dim.c[i],real(m,i));
    const valores=[...mapa.keys()].map(c=>[c,acumular(mapa,[c],m).v]).sort((u,v)=>v[1]-u[1]);
    if(!valores.length) return "";
    const max=Math.max(1,...valores.map(v=>v[1]));
    const barras=unir(valores.slice(0,8),([c,v])=>boton("eje",c,
      linea(esc(dim.v[c]),fmtM(v,m))+barra(v,max,MARCA,null,null,dim.v[c]+" · "+fmtM(v,m)),j,"item"));
    return tarjeta(T("Por {dim}",{dim:esc(d.singular)}),valores.length>8?T("Los 8 de mayor peso"):T("Composición al corte"),barras);
  });
  return bloque(T("Ficha de {quien}",{quien:quien()})+" · "+nombreM(a),`<p class="sub">${nota}</p>
    <div class="grid dos">${graf}${cuerpo}</div>`);
}
const vinetas=lista=>unir(lista,t=>`<li>${t}</li>`);
function conclusiones(a,modelos){
  const ejecutivas=modelos.map(b=>{
    const x=b.seleccion;
    let t=`<b>${nombreM(b)}</b> · ${quien()}`;
    if(!hay(x.v)) return t+T(" no registra datos al corte.");
    t+=T(" registra <b>{valor}</b> en el periodo.",{valor:fmtM(x.v,b.m)});
    if(x.abierto) return t+T(" El mes en curso aún no se evalúa.");
    if(b.meta&&hay(x.pc)){
      t+=hay(x.delta)?T(" Alcanza el <b>{pct}</b> de la meta (<b>{delta}</b> frente a {anio}).",{pct:fmtPct(x.pc),delta:pp(x.delta),anio:S.contra})
        :T(" Alcanza el <b>{pct}</b> de la meta.",{pct:fmtPct(x.pc)});
    }else if(hay(x.crecimiento)){
      t+=T(" La variación es de <b>{pct}</b> ({base}).",{pct:fmtPct(x.crecimiento,true),base:b.base});
    }
    if(individual()&&x.pos) t+=T(" Ocupa el puesto <b>{puesto}</b> por {criterio}.",{puesto:puesto(x,b),criterio:b.descripcion});
    else if(!individual()&&b.orden.length>1){
      const primero=b.orden[0], empatados=b.orden.filter(e=>e.pos===1);
      if(empatados.length===1) t+=T(" Destaca <b>{nombre}</b> con <b>{nivel}</b> de {criterio}.",
        {nombre:esc(nombre(primero.cod)),nivel:nivel(primero,b),criterio:b.descripcion});
      else t+=T(" Comparten el primer puesto <b>{n}</b> elementos.",{n:empatados.length});
    }
    return t;
  });
  poner("ejecutivas",vinetas(ejecutivas));
  const {m,p,seleccion:x}=a, f=v=>fmtM(v,m), lectura=[];
  lectura.push(T("<b>{metrica} · {periodo}</b> para {quien} · {n} registros.",
    {metrica:nombreM(a),periodo:p.texto,quien:quien(),n:num(elegidas.length)}));
  if(x.abierto) lectura.push(T("La cifra incluye el mes en curso. Las comparaciones mensuales usan solo cierres."));
  if(hay(x.brecha)){
    const cifras={valor:f(Math.abs(x.brecha)),meta:f(x.meta)};
    lectura.push(m.menos?(x.brecha>0?T("Exceso de <b>{valor}</b> frente a una meta de <b>{meta}</b>.",cifras)
        :T("Margen de <b>{valor}</b> frente a una meta de <b>{meta}</b>.",cifras))
      :(x.brecha<0?T("Brecha de <b>{valor}</b> frente a una meta de <b>{meta}</b>.",cifras)
        :T("Superávit de <b>{valor}</b> frente a una meta de <b>{meta}</b>.",cifras)));
  }
  if(hay(x.varAnual)) lectura.push(T("El real varió <b>{pct}</b> frente a <b>{valor}</b> en los mismos meses de {anio}.",
    {pct:fmtPct(x.varAnual,true),valor:f(x.ant.v),anio:S.contra}));
  if(individual()&&hay(x.peso)) lectura.push(T("Aporta <b>{pct}</b> del total del grupo.",{pct:fmtPct(x.peso)}));
  if(!individual()&&a.admitePeso&&a.n){
    const t=a.pesos[0];
    lectura.push(T("El mayor aporte corresponde a <b>{nombre}</b> con <b>{pct}</b> del grupo.",{nombre:esc(nombre(t.cod)),pct:fmtPct(t.peso)}));
  }
  const meses=p.meses.filter(k=>k<=S.corte&&k!==parcial);
  const evaluados=meses.map(k=>{
    const r=mensual(x,k,m);
    return {k,v:a.meta?r.pc:p.anterior?r.varAnual:cambio(r.v,x.valor(k-1))};
  }).filter(r=>hay(r.v)).sort((u,v)=>(m.menos?1:-1)*(u.v-v.v));
  if(evaluados.length>1){
    const t=r=>`<b>${mes(r.k)} (${fmtPct(r.v,!a.meta)})</b>`;
    const criterio=a.meta?T("cumplimiento"):p.anterior?T("variación interanual"):T("variación mensual");
    if(evaluados[0].v!==evaluados.at(-1).v) lectura.push(T("El mejor resultado por {criterio} fue {mejor} y el más débil fue {debil}.",
      {criterio,mejor:t(evaluados[0]),debil:t(evaluados.at(-1))}));
  }
  const [previo,actual]=p.historia.slice(-2);
  const dif=resta(x.valor(actual),x.valor(previo));
  if(hay(dif)){
    let texto=T("Entre {antes} y {ahora} el real cambió <b>{valor}</b>.",{antes:fecha(previo),ahora:fecha(actual),valor:signo(dif)+f(dif)});
    if(!individual()&&a.sumable&&dif){
      const cambios=a.todos.map(g=>({g,d:resta(g.valor(actual),g.valor(previo))}))
        .filter(t=>hay(t.d)&&t.d*dif>0).sort((u,v)=>Math.abs(v.d)-Math.abs(u.d));
      if(cambios.length){
        const {g,d}=cambios[0];
        texto+=T(" El mayor cambio en esa dirección fue de <b>{nombre}</b> ({valor}).",{nombre:esc(nombre(g.cod)),valor:signo(d)+f(d)});
      }
    }
    lectura.push(texto);
  }
  poner("lectura",vinetas(lectura));
}

// Las oportunidades usan los últimos cierres, incluso si hay cambio de año.
// El acumulado y la posición siguen usando el año foco y el corte elegidos.
function acciones(a){
  const {m,p,todos,seleccion:x}=a, cierres=p.historia, k=cierres.at(-1), anterior=cierres.at(-2);
  const grupo=individual()?[x]:todos, casos=[], avisos=[], f=v=>fmtM(v,m);
  const alertar=(t,html)=>avisos.push(tarjeta(t,"",html));
  const enlace=g=>boton("elemento",g.cod,esc(nombre(g.cod)),"","accion");
  if(parcial!==null&&anio(parcial)===S.y) alertar(T("El último mes está incompleto"),
    T("{mes} se muestra rayado. Solo se evalúan meses cerrados.",{mes:fecha(parcial)}));
  if(cierres.length>=3&&a.sumable){
    const base=mediana(cierres.slice(0,-1).map(x.valor));
    if(base>0&&hay(x.valor(k))&&x.valor(k)<base*.5) alertar(T("¿El último cierre está completo?"),
      T("{mes} tiene menos de la mitad del valor habitual. Conviene verificar la carga.",{mes:fecha(k)}));
  }
  const filas=grupo.map(g=>{
    const v=g.valor(k), previo=g.valor(anterior);
    const historia=cierres.slice(-4,-1).map(g.valor).filter(hay);
    const habitual=historia.length>=2?media(historia):null;
    return {g,v,previo,habitual,dif:cambio(v,previo),meta:mensual(g,k,m).meta};
  });
  const med=mediana(todos.map(g=>g.valor(k)));
  const conCifra=filas.filter(t=>hay(t.v));
  function oportunidad(titulo,nota,calcular){
    const lista=conCifra.map(t=>({...t,monto:calcular(t)})).filter(t=>t.monto>0).sort((u,v)=>v.monto-u.monto);
    if(!lista.length) return;
    const monto=suma(lista.map(t=>t.monto));
    const detalle=unir(lista,t=>`<li>${enlace(t.g)} · ${f(t.monto)}</li>`);
    casos.push({monto,html:tarjeta(titulo,nota,`<div class="valor">${f(monto)}</div>
      <details><summary>${T("Ver casos ({n})",{n:lista.length})}</summary><ul>${detalle}</ul></details>`)});
  }
  if(a.sumable&&hay(k)){
    oportunidad(T("Recuperar lo perdido"),T("Volver al promedio de hasta tres cierres anteriores."),t=>
      t.habitual>0&&(m.menos?t.v>1.1*t.habitual:t.v<.9*t.habitual)?Math.abs(t.v-t.habitual):null);
    oportunidad(T("Llevar a la meta"),T("Cerrar la diferencia de cada caso con su meta mensual."),t=>
      t.meta>0?(m.menos?t.v-t.meta:t.meta-t.v):null);
    if(!m.menos&&!a.meta&&todos.filter(g=>hay(g.valor(k))).length>=4)
      oportunidad(T("Nivelar"),T("Recorrer la mitad del camino a la mediana del grupo ({valor}).",{valor:f(med)}),t=>(med-t.v)/2);
  }
  if(hay(anterior)){
    const total=a.grupo.valor(anterior);
    const fuertes=conCifra.filter(t=>hay(t.dif)&&(m.menos?t.dif>=.2:t.dif<=-.2)
      &&(!a.sumable||!total||t.previo/total>=.03)).sort((u,v)=>Math.abs(v.dif)-Math.abs(u.dif));
    fuertes.slice(0,5).forEach(t=>alertar(T("{pct} en {mes}",{pct:fmtPct(t.dif,true),mes:fecha(k)}),
      T("{quien} pasó de {antes} a {ahora} frente a {mes}.",{quien:enlace(t.g),antes:f(t.previo),ahora:f(t.v),mes:fecha(anterior)})));
    const racha=grupo.filter(g=>{
      const vs=[k-3,k-2,k-1,k].map(g.valor);
      return vs.every((v,i)=>hay(v)&&(!i||(m.menos?v>vs[i-1]:v<vs[i-1])));
    });
    function lista(t,gs){
      if(gs.length) alertar(t(gs.length),gs.slice(0,6).map(enlace).join(" ")+(gs.length>6?" …":""));
    }
    lista(n=>T("{n} con tres meses seguidos empeorando",{n}),racha);
    if(a.sumable){
      lista(n=>T("{n} sin registros en {mes}",{n,mes:fecha(k)}),filas.filter(t=>t.previo>0&&!hay(t.v)).map(t=>t.g));
      lista(n=>T("{n} con actividad nueva en {mes}",{n,mes:fecha(k)}),conCifra.filter(t=>!hay(t.previo)&&t.v>0).map(t=>t.g));
    }
  }
  const lejos=grupo.filter(g=>tono(g.pc,m)==="neg");
  if(lejos.length) alertar(T("{n} lejos de su meta",{n:lejos.length}),
    lejos.slice(0,6).map(g=>enlace(g)+" "+fmtPct(g.pc)).join(" · "));
  const html=casos.sort((u,v)=>v.monto-u.monto).map(t=>t.html).join("");
  poner("atacar",html?bloque(T("Qué atacar primero")+" · "+fecha(k),
    `<p class="sub">${T("Oportunidades por valor. Pueden coincidir, por lo que no se suman.")}</p>
    <div class="grid tarjetas">${html}</div>`):"");
  poner("alertas",avisos.length?bloque(T("Alertas"),`<div class="grid tarjetas">${avisos.join("")}</div>`):"");
}

function tablaParticipacion(a,modelos){
  const ms=modelos.filter(b=>b.admitePeso);
  if(!vista()||!ms.length) return "";
  const ant=a.p.anterior;
  const cab=`<tr><th rowspan="2">${T("Elemento")}</th>${unir(ms,b=>`<th colspan="${ant?4:2}">
    ${boton("metrica",b.j,nombreM(b),"","")}</th>`)}</tr>`+
    encabezado(ms.flatMap(()=>[T("Real"),T("Participación"),...(ant?[T("Part. {anio}",{anio:S.contra}),T("Δ pp")]:[])]));
  function fila(cod){
    const etiqueta=cod<0?"Σ "+T("Grupo"):boton("elemento",cod,esc(nombre(cod)),"","");
    return `<tr><td>${etiqueta}</td>${unir(ms,b=>{
      const x=cod<0?b.grupo:b.todos[cod];
      const celdas=[fmtM(x.v,b.m),"<b>"+fmtPct(x.peso)+"</b>"];
      if(ant) celdas.push(fmtPct(x.pesoAnt),pp(resta(x.peso,x.pesoAnt)));
      return unir(celdas,t=>`<td ${accion("elemento",cod,b.j)}>${t}</td>`);
    })}</tr>`;
  }
  const codigos=individual()?[S.cod]:a.todos.filter(x=>ms.some(b=>hay(b.todos[x.cod].v))).map(x=>x.cod);
  return tarjeta(T("Participación por elemento y métrica"),a.p.texto+" · "+T("Real del elemento ÷ real del grupo"),
    tabla(cab,unir(codigos,fila),individual()?"":fila(-1)));
}
function tablaMensual(a){
  const {m,p,seleccion:x,meta}=a, vs=serie(a);
  if(!vs.some(r=>hay(r.v))) return "";
  const ant=vs.some(r=>hay(r.ant.v)), f=v=>fmtM(v,m);
  const campos=y=>meta?[T("Meta {anio}",{anio:y}),T("Real {anio}",{anio:y}),"% "+y]:[T("Real {anio}",{anio:y})];
  const cab=[T("Mes"),...(ant?campos(S.contra):[]),...campos(S.y)];
  if(ant) cab.push(...(meta?[T("Δ pp")]:[]),T("Variación"));
  const celdas=r=>meta?[f(r.meta),f(r.v),etiqueta(fmtPct(r.pc),tono(r.pc,m))]:[f(r.v)];
  function fila(r,k){
    const t=hay(k)?mes(k)+(r.abierto?T(" (en curso)"):""):T("Acumulado a {mes}",{mes:mes(S.corte)});
    const c=[t,...(ant?celdas(r.ant):[]),...celdas(r)];
    if(ant){
      if(meta) c.push(`<b class="${tendencia(r.delta,m)}">${pp(r.delta)}</b>`);
      c.push(`<b class="${semCrec(r.varAnual,m)}">${fmtPct(r.varAnual,true)}</b>`);
    }
    const estilo=r.abierto?"rayado":k>S.corte?"futuro":"";
    return `<tr class="${estilo}" ${hay(k)?accion("corte",k):""}>${unir(c,v=>`<td>${v}</td>`)}</tr>`;
  }
  return tarjeta(T("Detalle mensual")+" · "+quien()+" · "+nombreM(a),T("Los meses posteriores al corte se atenúan."),
    tabla(encabezado(cab),unir(vs,(r,i)=>fila(r,p.meses[i])),fila(x)));
}
let elegidas=[];
function columnasDeHoja(){return [
  ...(conFecha?[{t:C.fechaLabel,v:i=>fechas[D.fecha.c[i]]}]:[]),
  ...C.dims.map(d=>({t:d.label,v:i=>D.dims[d.col].v[D.dims[d.col].c[i]]})),
  ...Object.keys(D.met).map(c=>({t:metricas.find(m=>m.col===c)?.label||c,v:i=>D.met[c][i]}))
];}
function registros(){
  $("registros").hidden=!elegidas.length||!columnas.length;
  const cab=encabezado(columnas.map((c,i)=>boton("ordenar",i,esc(c.t),"","")));
  const inicio=S.pagina*50, fin=inicio+50;
  const contenido=unir(elegidas.slice(inicio,fin),i=>"<tr>"+unir(columnas,c=>{
    const v=c.v(i);
    return "<td>"+(hay(v)?num(v,2):esc(v??nd))+"</td>";
  })+"</tr>");
  poner("filas",tabla(cab,contenido));
  poner("paginas",(inicio?boton("pagina",-1,T("Anterior")):"")+T("{a} – {b} de {n}",{a:num(inicio+1),
    b:num(Math.min(fin,elegidas.length)),n:num(elegidas.length)})+
    (fin<elegidas.length?boton("pagina",1,T("Siguiente")):"")+boton("csv",0,T("Descargar CSV filtrado")));
}
function descargar(){
  function celda(v){
    const seguro=typeof v==="string"&&/^[\s]*[=+@-]/.test(v)?"'"+v:v;
    return '"'+String(seguro??"").replace(/"/g,'""')+'"';
  }
  const lineas=[columnas.map(c=>celda(c.t)).join(","),...elegidas.map(i=>columnas.map(c=>celda(c.v(i))).join(","))];
  const enlace=document.createElement("a");
  enlace.href=URL.createObjectURL(new Blob(["\ufeff",lineas.join("\r\n")],{type:"text/csv;charset=utf-8"}));
  enlace.download=T("datos_filtrados.csv");
  enlace.click();
  setTimeout(()=>URL.revokeObjectURL(enlace.href),1000);
}
function sinHuecos(){
  if(typeof document.querySelectorAll!=="function") return;
  const visible=c=>!c.hidden&&(typeof getComputedStyle!=="function"||getComputedStyle(c).display!=="none");
  document.querySelectorAll(".dos").forEach(g=>{
    const vis=[...g.children].filter(visible);
    vis.forEach(c=>c.classList.remove("ancho"));
    if(vis.length%2) vis.at(-1).classList.add("ancho");
  });
}
function datosAnuales(datos, m, y, contra, corte, abierto, clavesElegidas=null){
  const antes=y*12, otro=contra*12;
  const claves=Array.from({length:12},(_,i)=>antes+i);
  const valor=(k)=>datos.get(k)?.n?datos.get(k).s:null;
  const meta=k=>datos.get(k)?.t>0?datos.get(k).t:null;
  const filas=claves.map((k,i)=>{
    const ka=otro+i, r=valor(k), ra=valor(ka), t=meta(k), ta=meta(ka);
    const c=k!==abierto?cociente(r,t):null, ca=ka!==abierto?cociente(ra,ta):null;
    return {k,ka,r,ra,t,ta,c,ca,dif:resta(c,ca),
            var:k!==abierto&&ka!==abierto&&ra&&hay(r)?r/ra-1:null};
  });
  const comparables=filas.filter(x=>x.k<=corte&&x.k!==abierto&&x.ka!==abierto&&hay(x.r)&&hay(x.ra)
    &&(!clavesElegidas||clavesElegidas.includes(x.k)));
  const acum=xs=>{
    const real=xs.length?suma(xs.map(x=>x.r)):null;
    const anterior=xs.length?suma(xs.map(x=>x.ra)):null;
    const con=xs.filter(x=>hay(x.c)), ant=xs.filter(x=>hay(x.ca));
    const t=con.length?suma(con.map(x=>x.t)):null, ta=ant.length?suma(ant.map(x=>x.ta)):null;
    const c=cociente(suma(con.map(x=>x.r)),t), ca=cociente(suma(ant.map(x=>x.ra)),ta);
    return {r:real,ra:anterior,t,ta,c,ca,dif:resta(c,ca),var:anterior&&hay(real)?real/anterior-1:null,
            n:con.filter(x=>x.c>=1).length,na:ant.filter(x=>x.ca>=1).length,
            con:con.length,ant:ant.length,brecha:hay(c)?suma(con.map(x=>x.r))-t:null};
  };
  return {filas,acum:acum(comparables),claves:comparables.map(x=>x.k)};
}
function anioContraAnio(a){
  if(!conFecha||anios.length<2) return "";
  const m=a.m, seleccionado=a.seleccion, c=D.cortes?.[m.col];
  const abierto=c&&c[1]?clave(c[0]):null;
  const d=datosAnuales(seleccionado.datos,m,S.y,S.contra,S.corte,abierto);
  const g=datosAnuales(a.grupo.datos,m,S.y,S.contra,S.corte,abierto,d.claves).acum;
  const x=d.acum, f=v=>fmtM(v,m), peso=cociente(x.r,g.r), pesoAnt=cociente(x.ra,g.ra);
  window.__ANIO=x;
  const k=(t,v,n)=>'<div class="card kpi"><small>'+t+'</small><div class="valor">'+v+
    '</div><div class="sub">'+n+'</div></div>';
  const en=valor=>T("{valor} en {anio}",{valor,anio:S.contra});
  const cifras=k(T("Cumplimiento acumulado"),fmtPct(x.c),fmtPct(x.ca)+" · "+pp(x.dif))+
    k(T("Meta acumulada"),f(x.t),f(x.ta)+" · "+fmtPct(cambio(x.t,x.ta),true))+
    k(T("Ejecución acumulada"),f(x.r),en(f(x.ra)))+
    k(T("Crecimiento"),fmtPct(x.var,true),T("Frente a {anio}",{anio:S.contra}))+
    k(T("Meses ≥ 100 %"),T("{a} de {b}",{a:x.n,b:x.con}),en(T("{a} de {b}",{a:x.na,b:x.ant})))+
    k(T("Participación en el total"),fmtPct(peso),en(fmtPct(pesoAnt)));
  const filas=d.filas, vs=campo=>filas.map(x=>x[campo]);
  const par=(v,w)=>[{v:w,n:String(S.contra),c:GRIS,punteada:true},{v,n:String(S.y),c:MARCA}];
  const almacen=individual()?D.proyecciones_elementos?.[m.col]?.[C.dims[S.dim]?.col]?.[nombre(S.cod)]:
    D.proyecciones?.[m.col];
  const proy=almacen?.anio===S.y?almacen:null;
  const series=[{v:vs("t"),n:T("Meta"),c:GRIS,barra:true},{v:vs("r"),n:T("Ejecución"),c:MARCA,barra:true}];
  if(proy) series.push({v:proy.meses,n:T("Proyección"),c:MARCA,barra:true,proyeccion:true});
  let charts=grafico(a,T("Meta vs ejecución mensual"),T("Meses posteriores al corte atenuados"),series);
  charts+=grafico(a,T("Cumplimiento mensual"),T("Cada año frente a su meta"),par(vs("c"),vs("ca")),{pct:true,ref:1});
  charts+=grafico(a,T("Variación mensual"),T("Frente al mismo mes de {anio}",{anio:S.contra}),
    [{v:vs("var"),n:T("Variación"),c:MARCA,barra:true,color:v=>colores[semCrec(v,m)]}],{pct:true,ref:0});
  const curva=(ant=false)=>{
    let r=0,t=0;
    return filas.map(z=>{
      const c=ant?z.ca:z.c;
      if(!hay(c)) return null;
      r+=ant?z.ra:z.r;t+=ant?z.ta:z.t;return cociente(r,t);
    });
  };
  charts+=grafico(a,T("Cumplimiento acumulado en el año"),T("De enero a cada mes completo"),
    par(curva(),curva(true)),{pct:true,ref:1});
  const campos=z=>[f(z.t),f(z.r),fmtPct(z.c),f(z.ta),f(z.ra),fmtPct(z.ca),pp(z.dif),fmtPct(z.var,true)];
  const fila=(nombre,z,clase)=>'<tr class="'+clase+'">'+unir([nombre,...campos(z)],v=>'<td>'+v+'</td>')+'</tr>';
  const cab=encabezado([T("Mes"),...[S.y,S.contra].flatMap(anio=>
    [T("Meta {anio}",{anio}),T("Ejecución {anio}",{anio}),"% "+anio]),T("Δ pp"),T("Variación")]);
  const etiquetaAcum=S.corte<S.y*12?T("Sin meses cerrados"):T("Acum. a {mes}",{mes:mes(S.corte)});
  const detalle=tabla(cab,unir(filas,z=>fila(mes(z.k),z,z.k===abierto||z.ka===abierto?"rayado":
    z.k>S.corte?"futuro":"")),fila(etiquetaAcum,x,""));
  const lectura=hay(x.c)?T("Cumplimiento {a} frente a {b} ({dif}).",{a:fmtPct(x.c),b:fmtPct(x.ca),dif:pp(x.dif)}):
    T("Sin meta comparable, ejecución frente a {anio}.",{anio:S.contra});
  const crecimiento=hay(x.var)?" "+T("Ejecución {pct} ({a} frente a {b}).",{pct:fmtPct(x.var,true),a:f(x.r),b:f(x.ra)}):"";
  const brecha=hay(x.brecha)?" "+(x.brecha>=0?T("Superávit {valor}",{valor:f(x.brecha)}):T("Brecha {valor}",{valor:f(-x.brecha)}))+".":"";
  const pronostico=proy?.cierre?.estimado!==undefined?
    tarjeta(T("¿Cómo cerraría el año?"),individual()?T("Proyección de la selección"):T("Proyección del grupo completo"),
      '<p><b>'+f(proy.cierre.estimado)+'</b>'+(hay(proy.cierre.cumpl)?' · '+T("{pct} de la meta del año",{pct:fmtPct(proy.cierre.cumpl)}):'')+'</p>'+
      (hay(proy.cierre.minimo)&&hay(proy.cierre.maximo)&&f(proy.cierre.minimo)!==f(proy.cierre.maximo)?
        '<p>'+T("Rango probable {a} – {b}",{a:f(proy.cierre.minimo),b:f(proy.cierre.maximo)})+'</p>':"")+
      (hay(proy.cierre.meta)?"":"<p>"+T("Falta parte de la meta del año: el cierre no se mide contra ella.")+"</p>")+
      (filas.filter(z=>hay(z.ra)).length===12?'<p>'+T("{pct} frente al año completo {anio}.",{pct:fmtPct(cambio(proy.cierre.estimado,
        suma(filas.map(z=>z.ra??0))),true),anio:S.contra})+'</p>':
        '<p>'+T("{anio} no tiene los 12 meses: el cierre no se compara con él.",{anio:S.contra})+'</p>')):
    (proy?.cierre?.lectura?tarjeta(T("¿Cómo cerraría el año?"),T("Proyección"),esc(proy.cierre.lectura)):
     individual()&&D.proyecciones?.[m.col]?.anio===S.y?
       '<p>'+T("Proyección de esta selección no disponible. Elige Todos para ver el cierre del grupo.")+'</p>':"");
  return '<h3>'+T("Año contra año · {a} contra {b}",{a:S.y,b:S.contra})+' · '+quien()+'</h3>'+
    '<div class="grid kpis">'+cifras+'</div><p>'+lectura+crecimiento+brecha+'</p>'+pronostico+
    '<div class="grid dos">'+charts+'</div>'+tarjeta(T("Detalle mes a mes"),T("Mismos meses completos"),detalle);
}
function tarjetasHojas(){
  if(hojas.length<2) return "";
  const selector='<div class="seg">'+unir(hojas,(h,i)=>boton("hoja",i,esc(h.config.hoja),"",
    i===hojaActiva?"on":""))+'</div>';
  return selector+'<div class="grid tarjetas">'+unir(hojas,(h,i)=>{
    const cfg=h.config, data=h.data, m=cfg.metricas.find(m=>m.col===metricas[S.j].col)||cfg.metricas[0];
    const mapa=new Map(), fechas=data.fecha?.v||[], obj=data.objetivos[m.col];
    for(let j=0;j<data.n;j++){
      const f=fechas[data.fecha?.c[j]];
      if(f) agregar(mapa,clave(f),m.col==="__conteo__"?1:data.met[m.col][j]??0);
    }
    if(obj) obj.valor.forEach((v,j)=>agregar(mapa,clave(obj.mes.v[obj.mes.c[j]]),v,true));
    const c=data.cortes?.[m.col], abierto=c&&c[1]?clave(c[0]):null;
    const x=datosAnuales(mapa,m,S.y,S.contra,S.corte,abierto).acum;
    return boton("hoja",i,'<b>'+esc(cfg.hoja)+'</b><br>'+T("{a} frente a {b}",{a:fmtPct(x.c),b:fmtPct(x.ca)})+
      ' · '+pp(x.dif)+'<br>'+(hay(x.brecha)?(x.brecha>=0?T("Superávit {valor}",{valor:fmtM(x.brecha,m)}):
        T("Brecha {valor}",{valor:fmtM(-x.brecha,m)})):T("Sin meta: ejecución {pct}",{pct:fmtPct(x.var,true)})),'',i===hojaActiva?"card on":"card");
  })+'</div>';
}
function render(){
  const p=periodoFoco(), modelos=metricas.map((m,j)=>modelo(m,j,p)), a=modelos[S.j];
  S.pagina=0;contador=0;
  elegidas=filas.filter(i=>p.claves.includes(periodo[i])&&(!individual()||vista().c[i]===S.cod));
  controles(a);
  indicadores(a);
  poner("hojas",tarjetasHojas());
  poner("anio-vs-anio",anioContraAnio(a));
  comparaciones(modelos);
  poner("graficos",evolucion(a));
  poner("mensual",participacionMensual(a)+calor(a,modelos,false));
  poner("calor-metricas",calor(a,modelos,true));
  poner("fx",ficha(a));
  conclusiones(a,modelos);
  acciones(a);
  poner("participacion",tablaParticipacion(a,modelos));
  poner("detalle-mensual",tablaMensual(a));
  registros();
  sinHuecos();
}
const globo=$("tip");
document.addEventListener("mousemove",e=>{
  const el=e.target.closest("[data-tip]");
  globo.hidden=!el;
  if(!el) return;
  globo.textContent=el.dataset.tip;
  globo.style.left=Math.max(4,Math.min(e.clientX+14,window.innerWidth-globo.offsetWidth-8))+"px";
  globo.style.top=Math.max(4,Math.min(e.clientY+14,window.innerHeight-globo.offsetHeight-8))+"px";
});
document.addEventListener("mouseleave",()=>globo.hidden=true);
function elegir(tipo,n,j){
  globo.hidden=true;
  switch(tipo){
    case "metrica": {
      const eraDefecto=S.corte===cortePorDefecto(metricas[S.j],S.y);
      S.j=n;parcial=mesEnCurso(metricas[S.j]);cerrados=calendario.filter(k=>k!==parcial);
      if(eraDefecto) S.corte=cortePorDefecto(metricas[S.j],S.y);
      break;
    }
    case "eje": S.dim=j;S.cod=n;S.abiertos.clear();break;
    case "elemento": S.cod=n;if(hay(j)) S.j=j;break;
    case "hoja": cargarHoja(n,individual()?nombre(S.cod):null);break;
    case "contra": S.contra=n;break;
    case "anio":{
      S.y=n;
      if(S.contra===n) S.contra=anios.filter(y=>y!==n).at(-1)??n-1;
      S.corte=cortePorDefecto(metricas[S.j],n);
      break;
    }
    case "corte": if(anio(n)!==S.y&&n!==S.y*12-1) return;S.corte=n;break;
    case "expandir": if(S.abiertos.has(n)) S.abiertos.delete(n);else S.abiertos.add(n);break;
    case "pagina": S.pagina+=n;return registros();
    case "ordenar":{
      const valor=columnas[n].v;
      S.sentido=S.orden===n?-S.sentido:1;S.orden=n;S.pagina=0;
      elegidas.sort((i,j)=>String(valor(i)??"").localeCompare(String(valor(j)??""),C.idioma||"es",{numeric:true})*S.sentido);
      return registros();
    }
    case "csv":return descargar();
  }
  render();
  if(tipo==="elemento"||tipo==="eje") window.scrollTo?.(0,0);
}
document.addEventListener("click",e=>{
  const el=e.target.closest("[data-accion]");
  if(!el) return;
  const {accion,n,j}=el.dataset;
  elegir(accion,+n,j===""||j===undefined?null:+j);
});
$("f_vista").onchange=e=>elegir("eje",-1,+e.target.value);
$("f_elemento").onchange=e=>elegir("elemento",+e.target.value);
$("f_corte").onchange=e=>elegir("corte",+e.target.value);
$("f_contra").onchange=e=>elegir("contra",+e.target.value);
cargarHoja(0);
render();
})();
"""
