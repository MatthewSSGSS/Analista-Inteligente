"""Límites generosos de rendimiento y referencias pequeñas del panel."""
from __future__ import annotations

import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "tests"))


def check(etiqueta, condicion):
    if not condicion:
        raise AssertionError(etiqueta)
    print(f"OK  {etiqueta}")


def medir(etiqueta, funcion):
    inicio = time.perf_counter()
    resultado = funcion()
    segundos = time.perf_counter() - inicio
    check(f"{etiqueta} en {segundos:.2f} s (< 6 s)", segundos < 6)
    return resultado


def test_rendimiento_y_referencias():
    import pandas as pd
    from rendimiento_datos import libro
    from clientes_datos import ventas as ventas_clientes
    from core.como_vamos import como_vamos
    from core.dashboard_engine import build_dashboard
    from core.resumen_dia import resumen_del_dia
    from core.profundo import analisis_profundo
    from core.clientes import analisis_clientes, retencion
    from core.mensajes import mensajes_del_dia
    from core.brechas import brechas
    from core import periodos, metas_sugeridas, informe_semanal, ficha_persona
    from core.agente import sugerencias, responder_sin_ia
    from core.agente_herramientas import Contexto

    datos = libro(60_000)
    item = datos["sheets"]["Ventas"]
    df, perfil = item["processed"], item["profile"]
    schema = perfil["schema"]
    dashboard = medir("build_dashboard", lambda: build_dashboard(df, perfil))
    metrica = dashboard.get("primary_metric") or "Valor"
    from visualization.charts import scatter
    scatter_fig = scatter(df, schema, schema["metrics"][0], schema["metrics"][1])
    check("la dispersión grafica celdas agregadas, no más de 2.500 puntos",
          scatter_fig is not None and all(len(traza.x) <= 2_500 for traza in scatter_fig.data if traza.x is not None))
    pocos = df.head(300)
    fig_pocos = scatter(pocos, schema, schema["metrics"][0], schema["metrics"][1])
    check("con pocos registros la dispersión usa los valores exactos",
          sorted(fig_pocos.data[0].x) == sorted(pocos[schema["metrics"][0]].astype("float64")))
    fecha = next((c for c in schema.get("dates", []) if c in df), "Fecha")
    dim = "Asesor"
    metas = None
    cv = medir("como_vamos", lambda: como_vamos(df, fecha, metrica, metas, dim))
    inicio = time.perf_counter()
    resumen = resumen_del_dia(df, schema, dashboard, metas, metrica, dim)
    segundos_resumen = time.perf_counter() - inicio
    check(f"resumen_del_dia en {segundos_resumen:.2f} s (< 2 s)", segundos_resumen < 2)
    check("resumen_del_dia devuelve los bloques del tablero", resumen is not None and "semana" in resumen["bloques"])
    profundo = medir("analisis_profundo", lambda: analisis_profundo(df, schema, metrica, dashboard))
    medir("analisis_clientes", lambda: analisis_clientes(df, schema, metrica))
    medir("retencion", lambda: retencion(df, schema, metrica))
    medir("mensajes_del_dia", lambda: mensajes_del_dia(df, schema, metas, metrica, dim, dashboard))
    medir("brechas", lambda: brechas(df, schema, metrica))
    presets = medir("periodos.presets", lambda: periodos.presets(df, schema))
    if presets:
        medir("periodos.comparar", lambda: periodos.comparar(
            df, schema, metrica, presets[0]["a"], presets[0]["b"], dim))
    medir("metas_sugeridas.sugerir", lambda: metas_sugeridas.sugerir(df, schema, metrica, dim, metas))
    medir("informe_semanal.datos_informe", lambda: informe_semanal.datos_informe(
        df, schema, dashboard, metas, metrica, datos, "Ventas"))
    medir("ficha_persona.datos_fichas", lambda: ficha_persona.datos_fichas(
        df, schema, dashboard, metas, dim, metrica))
    contexto = Contexto(df, schema, dashboard, workbook=datos, sheet="Ventas", profundo=lambda: profundo)
    medir("agente.sugerencias", lambda: sugerencias(contexto))
    for pregunta in ("¿Cómo vamos?", "¿Quién va peor?", "¿Por qué cayó?", "¿Qué hacemos?", "¿Cómo va Asesor 01?"):
        medir(f"agente.responder_sin_ia: {pregunta}", lambda p=pregunta: responder_sin_ia(p, contexto))

    hoy = cv["corte"]["mes"]
    actual = pd.to_datetime(df[fecha], errors="coerce").dt.to_period("M").eq(hoy)
    esperado = df.loc[actual].groupby(dim)[metrica].sum()
    observado = cv["por_dim"].set_index("nombre")["real"]
    check("desglose de como_vamos coincide con groupby de referencia",
          all(abs(float(observado.get(k, 0)) - float(v)) < 1e-8 for k, v in esperado.items()))

    from consola_test import _unidos
    from core.resumen_dia import metas_disponibles
    libro_pequeno, _ = _unidos()
    muestra = libro_pequeno["sheets"]["Consolidado"]
    df_pequeno, schema_pequeno = muestra["processed"], muestra["profile"]["schema"]
    fecha_pequena, metrica_pequena, dim_pequena = "Fecha", "Valor venta", "Supervisor"
    metas_pequenas = metas_disponibles(
        df_pequeno, schema_pequeno, metrica_pequena, fecha_pequena, libro_pequeno, "Consolidado", {}
    )[0]
    cv_pequeno = como_vamos(
        df_pequeno, fecha_pequena, metrica_pequena, metas_pequenas, dim_pequena
    )
    mes_pequeno = cv_pequeno["corte"]["mes"]
    fechas_pequenas = pd.to_datetime(df_pequeno[fecha_pequena], errors="coerce").dt.to_period("M")
    from core.sin_cruce import sin_actor
    df_referencia = sin_actor(df_pequeno)
    referencia = df_referencia.loc[fechas_pequenas.eq(mes_pequeno)].groupby(
        dim_pequena, dropna=True
    )[metrica_pequena].sum()
    salida = cv_pequeno["por_dim"].set_index("nombre")["real"]
    check("desglose de como_vamos igual al groupby de consola_test._unidos()",
          all(abs(float(salida.get(k, 0)) - float(v)) < 1e-8 for k, v in referencia.items()))

    df_clientes, verdad = ventas_clientes()
    schema_clientes = {"dates": ["Fecha"], "categorical": ["Cliente", "Asesor", "Región", "Producto"],
                       "ids": [], "metrics": ["Valor"], "numeric": ["Valor"]}
    cartera = medir("referencia analisis_clientes", lambda: analisis_clientes(
        df_clientes, schema_clientes, "Valor"))
    tabla = cartera["tabla"].set_index("cliente")
    check("segmentos de clientes coinciden con la verdad sembrada",
          all(tabla.loc[n, "segmento"] == segmento for n, segmento in verdad.items()))


def test_semana_igual_a_la_referencia_por_fila():
    import pandas as pd
    from rendimiento_datos import ventas
    from core import como_vamos as CV
    from core import resumen_dia as RD

    df = ventas(4_000)
    f = pd.to_datetime(df["Fecha"], errors="coerce")
    v = CV._real(df, "Valor").astype("float64")
    cv = CV.como_vamos(df, "Fecha", "Valor", None, "Asesor")
    corte = cv["corte"]
    esperado = None
    if corte["diario"]:
        dias_mes = CV._dias_por_mes(f)
        diarios = f.dt.to_period("M").map(
            lambda p: dias_mes.get(p, 0) >= 10 if pd.notna(p) else False
        ).astype(bool)
        ventana = (f > corte["fecha"] - pd.Timedelta(days=84)) & (f <= corte["fecha"] + pd.Timedelta(days=1))
        diario = v[ventana & diarios].groupby(f[ventana & diarios].dt.normalize()).sum()
        if len(diario) >= 21:
            todos = pd.date_range(diario.index.min(), diario.index.max(), freq="D")
            diario = diario.reindex(todos, fill_value=0.0)
            promedio = diario.groupby(diario.index.dayofweek).mean().reindex(range(7), fill_value=0.0)
            media = float(promedio.mean()) or 1.0
            dias = [{"dia": RD._DIAS_CORTO[i], "valor": float(promedio[i]),
                     "valor_txt": RD._fmt(promedio[i]), "rel": float(promedio[i]) / media - 1}
                    for i in range(7)]
            fuerte = max(range(7), key=lambda i: promedio[i])
            debil = min(range(7), key=lambda i: promedio[i])
            lectura = [
                f"El día más fuerte es el **{RD._DIAS[fuerte]}** "
                f"({RD._pct(promedio[fuerte] / media - 1, True)} sobre el promedio).",
                f"El más flojo, el **{RD._DIAS[debil]}** ({RD._pct(promedio[debil] / media - 1, True)}).",
            ]
            esperado = {"dias": dias, "lectura": lectura, "semanas": int(len(diario) // 7)}
    esquema = {"dates": ["Fecha"], "metrics": ["Valor"], "categorical": ["Asesor"], "ids": []}
    resumen = RD.resumen_del_dia(df, esquema, {}, None, "Valor", "Asesor", _cv=cv)
    check("los bloques semana del resumen conservan la referencia por fila",
          resumen["bloques"]["semana"] == esperado)


def test_tipos_de_columna_con_libros_de_prueba():
    import sys
    sys.path.insert(0, str(RAIZ / "tests"))
    from clientes_datos import ventas as ventas_clientes
    from varios_archivos_datos import archivos
    from core.loader import load_workbook
    from core.profile import profile_sheet
    from consola_test import _unidos

    def firma(schema):
        return (tuple(schema.get("dates", [])), tuple(schema.get("metrics", [])),
                tuple(schema.get("categorical", [])), tuple(schema.get("ids", [])),
                tuple(schema.get("geography", [])),
                tuple((x["column"], x["semantic_type"])
                      for x in schema.get("semantic", {}).get("columns", [])))

    df_clientes, _ = ventas_clientes()
    clientes = firma(profile_sheet(df_clientes)["profile"]["schema"])
    check("profile_sheet conserva los papeles del libro de clientes",
          clientes == (("Fecha",), ("Valor",), ("Asesor", "Región", "Producto", "Cliente"), (),
                       ("Región",), (("Fecha", "date"), ("Cliente", "customer"), ("Asesor", "employee"),
                                     ("Región", "region"), ("Producto", "product"), ("Valor", "revenue"))))

    subidas, _ = archivos()
    cargado = load_workbook(subidas[0])["sheets"]
    schema_varios = firma(next(iter(cargado.values()))["profile"]["schema"])
    check("profile_sheet conserva los papeles del archivo de ventas de varios_archivos_datos",
          schema_varios == (("Fecha",), ("Unidades", "Valor venta"), ("Producto",), ("Cod Asesor",), (),
                           (("Fecha", "date"), ("Cod Asesor", "id"), ("Producto", "product"),
                            ("Unidades", "quantity"), ("Valor venta", "revenue"))))

    unidos, _ = _unidos()
    schema_unidos = firma(unidos["sheets"]["Consolidado"]["profile"]["schema"])
    check("profile_sheet conserva los papeles del libro consola_test._unidos()",
          schema_unidos == (("Fecha",), ("Unidades", "Valor venta"),
                            ("Producto", "Nombre asesor", "Supervisor", "Región", "Categoría"),
                            ("Cod Asesor",), ("Región",),
                            (("Fecha", "date"), ("Cod Asesor", "id"), ("Producto", "product"),
                             ("Unidades", "quantity"), ("Valor venta", "revenue"),
                             ("Archivo de origen", "text"), ("Nombre asesor", "name"),
                             ("Supervisor", "unknown"), ("Región", "region"), ("Categoría", "category"))))



def test_firma_ve_un_valor_corregido():
    """«Ordenar y corregir» cambia un valor sin cambiar forma, suma ni fechas: la firma debe cambiar igual."""
    from rendimiento_datos import ventas
    from ui.cache_datos import firma
    df = ventas(5_000)
    schema = {"dates": ["Fecha"], "metrics": ["Valor"]}
    corregido = df.copy()
    fila = len(df) // 3
    corregido.loc[fila, "Región"] = str(df.loc[fila, "Región"]) + " corregida"
    check("la firma cambia al corregir un valor de una fila del medio",
          firma(df, schema, "Valor", "Fecha") != firma(corregido, schema, "Valor", "Fecha"))
    check("la firma es estable con los mismos datos",
          firma(df, schema, "Valor", "Fecha") == firma(df.copy(), schema, "Valor", "Fecha"))


def test_geografia_reparte_sin_recorrer_filas():
    """El costo estaba en repartir la ubicación fila por fila: 20 s con 200 mil filas."""
    from time import perf_counter
    from unittest.mock import patch
    import pandas as pd
    from core import geo_engine as G

    lugares = ["Norte", " Centro ", "Antioquia", "", None] * 12_000
    df = pd.DataFrame({"Región": lugares, "Valor": 1.0}, index=range(10, 10 + len(lugares)))
    schema = {"semantic": {"columns": [{"column": "Región", "semantic_type": "region", "confidence": 1}]},
              "metrics": ["Valor"], "geography": ["Región"], "categorical": ["Región"], "dates": []}

    def conocido(nombre, region="", pais="", contexto=None):
        coordenadas = {"Norte": (1.0, 2.0), "Antioquia": (6.2, -75.6)}.get(nombre)
        return {"status": "ok", "lat": coordenadas[0], "lon": coordenadas[1]} if coordenadas else {"status": "unresolved"}

    with patch.object(G, "ubicar_lugar", conocido):
        inicio = perf_counter()
        salida, meta = G._enriquecer(df, schema)
        segundos = perf_counter() - inicio
    check(f"ubicar 60 mil filas en {segundos:.2f} s (< 3 s)", segundos < 3)
    check("cada fila conserva su índice y las vacías quedan sin estado",
          salida.index.equals(df.index) and (salida["_geo_status"].iloc[3:5] == "").all())
    check("cada lugar recibe su propia ubicación",
          salida["_geo_lat"].iloc[0] == 1.0 and salida["_geo_label"].iloc[0] == "Norte"
          and salida["_geo_label"].iloc[2] == "Antioquia" and salida["_geo_lat"].iloc[2] != 1.0)
    check("el conteo por estado cubre todas las filas", sum(meta["rows"].values()) == len(df))


def test_excel_60_mil_conserva_estructura_y_datos():
    import io
    from openpyxl import load_workbook
    from rendimiento_datos import libro
    from core.dashboard_engine import build_dashboard
    from ui.report_excel import build_excel_report

    datos = libro(60_000)
    item = datos["sheets"]["Ventas"]
    df, perfil = item["processed"], item["profile"]
    dashboard = build_dashboard(df, perfil)
    archivo = build_excel_report(df, perfil["schema"], dashboard, "ventas.xlsx", "Ventas")
    wb = load_workbook(io.BytesIO(archivo), data_only=False)
    # «Valor» se lee como venta (core/semantic_engine): con dinero y unidades salen además A fondo, Movimientos y
    # Volumen, precio y mezcla.
    esperado = ["Inicio", "Resumen", "Por grupos", "Plan de acción", "A fondo", "Indicadores", "Tendencia", "Año contra año", "Por Asesor",
                "Por Supervisor", "Por dimensión", "Movimientos", "Fichas", "Volumen, precio y mezcla", "Proyección",
                "Matriz", "Dinámica por mes", "Dinámica detalle", "Hallazgos", "Estadística", "Calidad del dato",
                "Diccionario", "Datos"]
    check("Excel de 60.000 filas conserva las hojas del informe", wb.sheetnames == esperado)
    ws = wb["Datos"]
    check("Excel de 60.000 filas conserva encabezados y columna de periodo",
          [c.value for c in ws[1]] == list(df.columns) + ["Periodo (mes)"])
    check("Excel de 60.000 filas conserva todos los registros en Datos", ws.max_row - 1 == len(df))
    tabla = ws.tables["TablaDatos"]
    check("Datos mantiene la tabla, sus filtros y la fila fija",
          tabla.ref == tabla.autoFilter.ref == "A1:K60001" and ws.freeze_panes == "A2")
    check("las dos dinámicas leen la tabla completa",
          [p.cache.cacheSource.worksheetSource.ref for h in wb for p in h._pivots] == [tabla.ref] * 2)
    check("el importe conserva todas las ventas", sum(c.value for c in ws["I"][1:]) == df["Valor"].sum())


def test_excel_comparar_rutas():
    import io
    from unittest.mock import patch
    from openpyxl import load_workbook
    from rendimiento_datos import libro
    from core.dashboard_engine import build_dashboard
    from ui import report_excel as excel

    item = libro(350)["sheets"]["Ventas"]
    df, perfil = item["processed"].copy(), item["profile"]
    df["Texto"] = ["=1+1", " A & B < C > ", "áéíóú · ¿Ñ?", None, "dos\nlíneas"] * 70
    df.loc[0, "Fecha"] = None
    df.loc[1, "Valor"] = None
    dashboard = build_dashboard(df, perfil)

    def generar(umbral):
        with patch.object(excel, "UMBRAL_DATOS_XML", umbral):
            archivo = excel.build_excel_report(df, perfil["schema"], dashboard, "ventas.xlsx", "Ventas")
        return load_workbook(io.BytesIO(archivo), data_only=False)

    anterior, rapido = generar(10**9), generar(1)
    check("ambas rutas conservan todas las hojas", anterior.sheetnames == rapido.sheetnames)
    a, b = anterior["Datos"], rapido["Datos"]
    check("mismas dimensiones, filtros y estilo de tabla",
          a.dimensions == b.dimensions and a.tables["TablaDatos"] == b.tables["TablaDatos"])
    def celdas(ws):
        return [[(c.value, c.data_type, c.number_format) for c in fila] for fila in ws.rows]
    check("mismos valores, tipos y formatos en Datos, incluidos vacíos y texto con igual", celdas(a) == celdas(b))
    check("las dos rutas conservan las fórmulas de las hojas del informe",
          [(h.title, c.coordinate, c.value) for h in anterior for fila in h for c in fila if c.data_type == "f"]
          == [(h.title, c.coordinate, c.value) for h in rapido for fila in h for c in fila if c.data_type == "f"])


def test_build_dashboard_conserva_senales_de_referencia():
    import hashlib
    import json
    from clientes_datos import ventas as ventas_clientes
    from consola_test import _unidos
    from core.dashboard_engine import build_dashboard
    from core.profile import profile_sheet

    casos = []
    unidos, _ = _unidos()
    casos.append(("consola_test._unidos()", unidos["sheets"]["Consolidado"]["processed"],
                  unidos["sheets"]["Consolidado"]["profile"],
                  "d9377cf51a7aae6aa8ede533f708075fa262cff5f70edf59611d31b905a75cc8"))
    df_clientes, _ = ventas_clientes()
    perfil_clientes = profile_sheet(df_clientes)["profile"]
    casos.append(("clientes_datos", df_clientes, perfil_clientes,
                  "4949ee28736978adc6b083c1cac293f090097d1de7f53148fc59586d21a97720"))
    for nombre, df, perfil, esperado in casos:
        salida = build_dashboard(df, perfil)
        datos = {k: salida.get(k) for k in ("insights", "alerts", "primary_metric")}
        serializado = json.dumps(datos, ensure_ascii=False, sort_keys=True, default=str, separators=(",", ":"))
        huella = hashlib.sha256(serializado.encode("utf-8")).hexdigest()
        check(f"build_dashboard conserva insights, alerts y primary_metric de {nombre}", huella == esperado)

if __name__ == "__main__":
    test_rendimiento_y_referencias()
    test_semana_igual_a_la_referencia_por_fila()
    test_tipos_de_columna_con_libros_de_prueba()
    test_firma_ve_un_valor_corregido()
    test_build_dashboard_conserva_senales_de_referencia()
    test_geografia_reparte_sin_recorrer_filas()
    test_excel_comparar_rutas()
    test_excel_60_mil_conserva_estructura_y_datos()
