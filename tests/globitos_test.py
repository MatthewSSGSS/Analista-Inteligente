"""Los globitos de Plotly reciben cifras españolas ya escritas."""
from __future__ import annotations

import logging
import re
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
import streamlit as st

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "tests"))

from consola_test import _unidos
from rendimiento_datos import libro
from core.comercial import matriz_comercial
from core.diagnostics import _fmt, miles
from core.executive import explain_change
from core.geo_engine import geographic_summary
from core.profile import profile_sheet
from core import territorio as T
from ui import comercial, comparison, dashboard, explorer, georeferencing, person_compare, territorial
from visualization import charts as C


def check(label, cond):
    if not cond:
        raise AssertionError(label)
    print(f"OK  {label}")


def textos(valor):
    if isinstance(valor, str):
        yield valor
    elif isinstance(valor, (list, tuple, np.ndarray)):
        for elemento in valor:
            yield from textos(elemento)


def comprobar(nombre, fig, cifra_grande=True):
    check(f"{nombre}: figura construida", fig is not None and len(fig.data) > 0)
    datos = fig.to_dict()
    plantillas = [traza.get("hovertemplate", "") or "" for traza in datos["data"]]
    check(f"{nombre}: plantillas sin coma de miles", any(plantillas) and all(":," not in p for p in plantillas))
    check(f"{nombre}: sin separadores globales", "separators" not in datos["layout"])
    cifras = []
    for traza, plantilla in zip(datos["data"], plantillas):
        if not plantilla:
            continue
        # Extraer solo las columnas de texto realmente usadas por la plantilla.
        for campo in ("customdata", "text", "hovertext"):
            if campo not in traza:
                continue
            for indice in re.findall(r"%\{" + campo + r"\[(\d+)\]\}", plantilla):
                cifras.extend(textos([fila[int(indice)] for fila in traza[campo]]))
            if "%{" + campo + "}" in plantilla:
                cifras.extend(textos(traza[campo]))
    check(f"{nombre}: cifras preformateadas sin comas", bool(cifras) and
          not any(re.search(r"\d,\d{3}\b", t) for t in cifras))
    if cifra_grande:
        check(f"{nombre}: aparece una cifra grande española",
              any(re.search(r"\d\.\d{3}\b|\d\.\d+\s?(?:K|M|mil)", t) for t in cifras))


def test_motor(df, schema, muestra, esquema_muestra):
    m, dim = "Valor", "Supervisor"
    figuras = {
        "multi_trend": C.multi_trend(df, schema, [m, "Unidades"]),
        "grouped_trend": C.grouped_trend(df, schema, m, dim),
        "trend": C.trend(df, schema, m, comparison=True),
        "ranking": C.ranking(df, schema, m, dim),
        "heatmap": C.heatmap(df, schema, m, dim),
        "donut": C.donut(df, schema, m, dim),
        "histogram": C.histogram(df, schema, m, bins=2),
        "rangos": C.rangos(df, schema, m),
        "cascada": C.cascada(explain_change(df, schema, m)),
        "comparison": C.comparison(df, schema, m),
        "scatter por puntos": C.scatter(muestra, esquema_muestra, "Valor venta", "Unidades"),
        "scatter agrupado": C.scatter(df, schema, m, "Unidades"),
    }
    # Un grupo por registro activa la variante de barras de la dona.
    reparto = df.assign(Grupo=df.index.astype(str))
    esquema_reparto = {**schema, "categorical": [*schema["categorical"], "Grupo"]}
    figuras["donut en barras"] = C.donut(reparto, esquema_reparto, m, "Grupo")
    for nombre, fig in figuras.items():
        comprobar(nombre, fig)
    hist = figuras["histogram"].to_dict()["data"][0]
    check("el histograma muestra el conteo exacto con puntos",
          [fila[1] for fila in hist["customdata"]] == [miles(v) for v in figuras["histogram"].data[0].y])
    rank = figuras["ranking"].to_dict()["data"][0]
    check("ranking conserva las dos columnas del clic y agrega la cifra",
          all(fila[0] == dim and fila[1] == nombre and fila[2] == _fmt(v)
              for fila, nombre, v in zip(rank["customdata"], figuras["ranking"].data[0].y,
                                         figuras["ranking"].data[0].x)))
    unidades = C.ranking(df, schema, "Unidades", dim)
    comprobar("ranking de unidades", unidades)
    check("el ranking de unidades muestra conteos completos",
          all(fila[2] == miles(v) for fila, v in zip(unidades.data[0].customdata, unidades.data[0].x)))
    check("la participación mantiene un decimal",
          "%{customdata[2]:.1f}%" in figuras["donut"].data[0].hovertemplate)
    ancho = df.groupby(["Supervisor", df["Fecha"].dt.month])["Valor"].sum().unstack(fill_value=0)
    ancho = ancho.rename(columns=C.MONTHS).reset_index()
    item = profile_sheet(ancho)
    comprobar("wide_month_chart por grupo", C.wide_month_chart(item["processed"], item["profile"]["schema"])[0])
    ancho = ancho.drop(columns="Supervisor")
    item = profile_sheet(ancho)
    comprobar("wide_month_chart total", C.wide_month_chart(item["processed"], item["profile"]["schema"])[0])


def test_vistas(df, schema, muestra, esquema_muestra):
    matriz = matriz_comercial(muestra, esquema_muestra, "Supervisor", "Valor venta")
    comprobar("Canales: contribución", comercial._aporte_figura(matriz, esquema_muestra))
    comprobar("Descripción: barras temporales", dashboard._temporal_bar(df, schema, "Valor", "Mes", "Suma"))

    # El motor da los extremos reales. Se fuerza la rama sin base para cubrir
    # el respaldo de Descripción, conservando las cifras de demostración.
    from core.performance import analyze
    resultado = analyze(df, schema, "Valor", "Supervisor")
    resultado["base"] = None
    with patch("core.performance.analyze", return_value=resultado), patch.object(dashboard, "_chart_card") as carta:
        dashboard._performance_panel(df, {"schema": schema, "primary_metric": "Valor",
                                          "performance": {"dimension": "Supervisor"}})
        check("Desempeño: se dibujó el respaldo", carta.called)
        comprobar("Desempeño: extremos", carta.call_args.args[2])

    # Las lentes tienen una versión clásica soportada si la escena JS no está.
    with patch.object(explorer, "_en_js", return_value=False), patch.object(explorer, "_tabla"), \
         patch.object(explorer, "chart_card") as carta:
        explorer._lente_evolucion(df, schema, "Asesor", "Valor", "Suma", "Mes", "evo", [])
        comprobar("Analítica: evolución y promedio", carta.call_args.args[2])
        check("Analítica: figura con promedio del grupo",
              any("Promedio de los" in t.name for t in carta.call_args.args[2].data))
        explorer._lente_relacion(df, schema, "Supervisor", "Valor", "Suma", ["Valor", "Unidades"], "rel", [])
        comprobar("Analítica: relación", carta.call_args.args[2])

    esquema_personas = {**schema, "full_name": {"column": "Asesor"}}
    with patch.object(person_compare, "chart_card") as carta:
        person_compare.render_person_compare(df, esquema_personas)
        comprobar("Comparar personas: barras", carta.call_args.args[2])

    with patch.object(st, "selectbox", side_effect=lambda etiqueta, opciones, **kw:
                      "Barras 100%" if kw.get("key") == "ab_chart_type_v52" else opciones[0]), \
         patch.object(person_compare, "chart_card") as carta:
        person_compare.render_person_compare(df, esquema_personas)
        comprobar("Comparar personas: barras 100%", carta.call_args.args[2])
        person_compare.render_person_compare(df, {**esquema_personas, "dates": []})
        comprobar("Comparar personas: barras sin fechas", carta.call_args.args[2])

    from core.comparison_engine import build_comparison, prepare_comparison
    anterior, actual = libro(8000), libro(8000)
    anterior["filename"], actual["filename"] = "Anterior.xlsx", "Actual.xlsx"
    resultado = build_comparison(prepare_comparison([anterior, actual]))
    comprobar("Archivos: comparación directa",
              comparison._direct_comparison_chart(resultado["metrics"], "Antes", "Ahora", schema))
    with patch.object(st, "plotly_chart") as pintar, patch.object(st, "download_button"):
        comparison.render_comparison(resultado, show_filter_panel=False)
        historias = [llamada.args[0] for llamada in pintar.call_args_list if "_history_" in llamada.kwargs["key"]]
        check("Archivos: se dibujó la evolución", bool(historias))
        for i, fig in enumerate(historias):
            comprobar(f"Archivos: evolución {i+1}", fig, cifra_grande=False)


def test_mapas(df):
    # Se asignan ciudades reales a las regiones sintéticas para activar los
    # mapas y conservar las ventas, fechas, productos y asesores de la muestra.
    ciudades = ["Bogotá", "Medellín", "Cali", "Barranquilla", "Cartagena"]
    geo = df.assign(Ciudad=df["Región"].map({f"Región {i}": c for i, c in enumerate(ciudades)}))
    item = profile_sheet(geo)
    geo, schema = item["processed"], item["profile"]["schema"]
    resumen = geographic_summary(geo, schema, "Valor")
    resumen["schema"] = schema
    mapa = georeferencing._map_figure(resumen, "Valor")
    comprobar("Georreferenciación: mapa clásico", mapa)
    check("cada punto mantiene su propio lugar y su cifra",
          all(fila[3] == traza.name and fila[4] == _fmt(fila[1])
              for traza in mapa.data for fila in traza.customdata))
    comprobar("Mapa geográfico resumido", C.geo_summary_map(resumen))
    resumen_conteo = geographic_summary(geo, {**schema, "metrics": [],
                                                       "semantic": {**schema["semantic"], "metrics": []}})
    mapa_conteo = georeferencing._map_figure(resumen_conteo, None)
    comprobar("Georreferenciación: conteo de registros", mapa_conteo)
    check("el mapa muestra conteos completos",
          all(fila[4] == miles(fila[1]) for traza in mapa_conteo.data for fila in traza.customdata))
    geo = geo.assign(Latitud=4.5, Longitud=-74.1)
    comprobar("Mapa de coordenadas", C.geo(geo, schema, "Valor"))
    with patch.object(georeferencing, "_geo_card") as carta:
        georeferencing._detail_panel(resumen["data"], resumen, str(resumen["table"].iloc[0]["_geo_label"]), schema, "Valor")
        check("Georreferenciación: cinco gráficos del detalle", carta.call_count == 5)
        for llamada in carta.call_args_list:
            comprobar(llamada.args[0], llamada.args[2])

    ubicados, _ = T.ubicar(geo, schema)
    zonas = T.zonas(ubicados, "Valor", "Suma", "municipio", "Fecha")
    clave = str(zonas["tabla"].iloc[0]["zona"])
    with patch.object(st, "plotly_chart") as pintar:
        territorial._ficha(ubicados, {"nivel": "municipio", "zona": clave}, zonas, {},
                           "Valor", "Valor", "Suma", "Fecha", ["Producto"], ["Producto"])
        motivos = [llamada.args[0] for llamada in pintar.call_args_list
                   if llamada.kwargs.get("key") == "territorial_ficha_porque"]
        check("Territorial: se dibujó el porqué", bool(motivos))
        comprobar("Territorial: cambio de la zona", motivos[0])


def main():
    logging.disable(logging.WARNING)
    check("el redondeo al millar no introduce una coma", _fmt(999.8) == "1.000")
    wb, _ = _unidos()
    item = wb["sheets"]["Consolidado"]
    muestra, esquema_muestra = item["processed"], item["profile"]["schema"]
    item = libro(8000)["sheets"]["Ventas"]
    df, schema = item["processed"], item["profile"]["schema"]
    test_motor(df, schema, muestra, esquema_muestra)
    test_vistas(df, schema, muestra, esquema_muestra)
    test_mapas(df)
    print("Pruebas de globitos en español completadas.")


if __name__ == "__main__":
    main()
