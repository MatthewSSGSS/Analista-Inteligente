"""Los gráficos de Plotly siguen el «Color del panel» y el rojo solo dice «va mal».

Nace de un problema: «🔬 Explorar a fondo» y las comparaciones salían en rojo fijo aunque el panel estuviera en azul,
así que una línea normal parecía una alarma. Al cambiarlo no se puede perder lo contrario: las caídas siguen en rojo,
los datos no se tocan y dos series no pueden quedar casi del mismo color.
"""
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402

from core.profile import profile_sheet  # noqa: E402
from ui.components import colores as K  # noqa: E402
from visualization import charts as C  # noqa: E402

ROJO_VIEJO = "#E4002B"


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print(f"OK {label}")


def _datos():
    rng = np.random.default_rng(7)
    n = 360
    df = pd.DataFrame({"Fecha": pd.date_range("2025-01-01", periods=n, freq="D"), "Región": rng.choice(list("ABCDEFG"), n),
                       "Ventas": rng.integers(100, 900, n), "Unidades": rng.integers(1, 30, n), "Costo": rng.integers(50, 400, n)})
    item = profile_sheet(df, {"sheet_name": "H", "workbook_name": "h.xlsx"})
    return item["processed"], item["profile"]["schema"]


def test_todos_los_graficos_siguen_el_color():
    df, schema = _datos()
    figuras = {"tendencia": C.trend(df, schema, "Ventas", "Mes", "Automático", False), "dispersión": C.scatter(df, schema, "Unidades", "Ventas"),
               "histograma": C.histogram(df, schema, "Ventas"), "dona": C.donut(df, schema, "Ventas", "Región"),
               "relaciones": C.correlation(df, schema, ["Ventas", "Unidades", "Costo"]),
               "comparación": C.comparison(df, schema, "Ventas", "Mes"), "ranking": C.ranking(df, schema, "Ventas", "Región"),
               "mapa de calor": C.heatmap(df, schema, "Ventas", "Región")}
    for nombre, fig in figuras.items():
        check(f"{nombre}: el gráfico se arma", fig is not None)
        original = fig.to_json()
        azul = K.tenir_figura(fig, "#2563EB", oscuro=False)
        texto = azul.to_json().lower()
        check(f"{nombre}: sin el rojo fijo de antes", ROJO_VIEJO.lower() not in original.lower())
        check(f"{nombre}: toma el color elegido", "#2563eb" in texto or "37,99,235" in texto)
        check(f"{nombre}: no queda índigo de la marca", "#4f46e5" not in texto and "79,70,229" not in texto)
        # Solo lo dibujado: la lista de colores para varias series sí puede traer índigo de repuesto.
        verde = str([t.to_plotly_json() for t in K.tenir_figura(fig, "#16A34A", oscuro=False).data]).lower()
        check(f"{nombre}: con el panel verde no queda azul ni índigo de relleno",
              "47,128,237" not in verde and (nombre == "dona" or "#4f46e5" not in verde))
        check(f"{nombre}: la figura original no cambia", fig.to_json() == original)


def test_los_datos_y_el_semaforo_no_cambian():
    fig = go.Figure(go.Bar(x=["#4F46E5", "B"], y=[1.5, 2], text=["#4F46E5", ""], customdata=[["#4F46E5"], ["x"]],
                           marker_color=[C.PRIMARY, C.GREEN]))
    fig.add_bar(x=["C"], y=[3], marker_color=C.RED, name="#4F46E5")
    fig.add_bar(x=["D"], y=[4], marker_color=C.AMBER)
    salida = K.tenir_figura(fig, "#0D9488", oscuro=False)
    check("un dato que parece un color queda igual", list(salida.data[0].x) == ["#4F46E5", "B"]
          and salida.data[0].text[0] == "#4F46E5" and salida.data[0].customdata[0][0] == "#4F46E5" and salida.data[1].name == "#4F46E5")
    check("la barra de marca toma el color", salida.data[0].marker.color[0] == "#0d9488")
    check("verde, rojo y ámbar no se tocan", salida.data[0].marker.color[1] == C.GREEN
          and salida.data[1].marker.color == C.RED and salida.data[2].marker.color == C.AMBER)
    cambio = {"additive": True, "before": 100, "after": 90, "delta": -10, "factors": [{"label": "A", "delta": -15}, {"label": "B", "delta": 5}]}
    for color in K.PALETAS.values():
        cascada = K.tenir_figura(C.cascada(cambio), color or K.POR_DEFECTO, oscuro=False)
        check(f"la caída de la cascada sigue en rojo con {color or 'un color por sección'}",
              cascada.data[0].decreasing.marker.color == C.MALO and cascada.data[0].increasing.marker.color == C.GREEN)


def test_las_series_se_distinguen():
    semaforo = {C.GREEN, C.AMBER, C.RED, C.MALO}
    check("el semáforo no se usa como color de una serie", not semaforo & set(C.CATEGORY_PALETTE))
    elegibles = {c for c in K.PALETAS.values() if c} | {c for _, c in K._COLORES}
    for color in sorted(elegibles):
        mapa = K._mapa_graficos(color)
        serie = [mapa.get(c.lower(), c.lower()) for c in C.CATEGORY_PALETTE[:6]]
        minimo = min(K._distancia(a, b) for i, a in enumerate(serie) for b in serie[i + 1:])
        check(f"con {color} las seis primeras series se distinguen ({minimo:.0f})", len(set(serie)) == 6 and minimo >= 12)


def test_los_informes_conservan_el_rojo():
    with K.informe_en_color("#0D9488"):
        check("en un informe el rojo sigue diciendo «va mal»", K.tono(ROJO_VIEJO) == ROJO_VIEJO
              and K.tenir_hex(f"<b style='color:{ROJO_VIEJO}'>") == f"<b style='color:{ROJO_VIEJO}'>")
    for archivo in ("ui/comparison.py", "ui/person_compare.py", "ui/georeferencing.py"):
        check(f"{archivo} no fija el rojo en sus gráficos", ROJO_VIEJO not in (RAIZ / archivo).read_text(encoding="utf-8"))


def test_territorial_y_pwa_siguen_la_marca():
    from ui.georeferencing import _map_figure
    # Se comprueba la figura que realmente dibuja la vista territorial, sin
    # levantar Streamlit ni cambiar el mapa pydeck.
    fuente = (RAIZ / "ui/territorial.py").read_text(encoding="utf-8")
    check("territorial tiñe las dos figuras al dibujar",
          fuente.count("st.plotly_chart(tenir_figura(fig)") == 2)
    check("territorial usa PRIMARY en ambas líneas de la serie",
          fuente.count("line=dict(color=PRIMARY") == 2)
    check("georreferenciación tiñe el mapa Plotly",
          "tenir_figura(fig)," in (RAIZ / "ui/georeferencing.py").read_text(encoding="utf-8"))
    tabla = pd.DataFrame({"_geo_lat": [4.6, 5, 6], "_geo_lon": [-74, -73, -75],
                          "_geo_metric": [10, 20, 30], "share_pct": [17, 33, 50],
                          "_geo_label": ["A", "B", "C"]})
    mapa = _map_figure({"table": tabla}, None)
    mapa_azul = K.tenir_figura(mapa, "#2563EB", oscuro=False)
    check("el mapa Plotly usa la escala de marca", mapa.data[0].marker.color == C.PRIMARY
          and mapa_azul.data[0].marker.color == "#2563eb")
    fig = go.Figure(go.Scatter(y=[1, 2], line=dict(color=C.PRIMARY)))
    fig.add_bar(y=[3, -2], marker_color=["#22c55e", "#ef4444"])
    salida = K.tenir_figura(fig, "#2563EB", oscuro=False)
    check("la serie territorial cambia y el movimiento conserva el semáforo",
          salida.data[0].line.color == "#2563eb"
          and list(salida.data[1].marker.color) == ["#22c55e", "#ef4444"])
    html = (RAIZ / "docs/index.html").read_text(encoding="utf-8").lower()
    check("la PWA usa índigo de marca", "--marca:#4f46e5" in html and "#e4002b" not in html)


if __name__ == "__main__":
    test_territorial_y_pwa_siguen_la_marca()
    os.chdir(RAIZ)
    test_todos_los_graficos_siguen_el_color()
    test_los_datos_y_el_semaforo_no_cambian()
    test_las_series_se_distinguen()
    test_los_informes_conservan_el_rojo()
    print("\nColor de gráficos test completado sin errores.")
