"""El rediseño «tablero de control» (9.90): que se vea tecnológico sin perder a nadie.

Protege lo que se rompería en silencio: el buscador de pantallas («no encuentro la
georreferenciación entre tantos botones»), el botón claro/oscuro, la pantalla de carga con el nombre
del archivo escapado, las tarjetas que dejaban medio renglón vacío, que ir de último cumpliendo la
meta no se pinte de rojo, y que un archivo mensual (fechado el día 1) no quede «a medias» en Clientes
y Metas mientras el Tablero lo da por cerrado.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
for ruta in (str(RAIZ), str(RAIZ / "tests")):
    if ruta not in sys.path:
        sys.path.insert(0, ruta)


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print(f"OK  {label}")


def test_mes_a_medias():
    from core import como_vamos as CV
    from core.lectura_comun import mes_a_medias
    casos = {
        "mensual fechado el día 1": (pd.date_range("2026-01-01", "2026-10-01", freq="MS"), False),
        "diario hasta el 18": (pd.date_range("2026-09-01", "2026-10-18"), True),
        "un corte con fecha 18": ([pd.Timestamp("2026-09-30"), pd.Timestamp("2026-10-18")], True),
        "diario hasta fin de mes": (pd.date_range("2026-09-01", "2026-10-31"), False),
    }
    for nombre, (fechas, esperado) in casos.items():
        df = pd.DataFrame({"f": pd.to_datetime(list(fechas)), "v": 1.0})
        check(f"{nombre}: a medias = {esperado}, igual que el Tablero",
              mes_a_medias(df["f"]) is esperado and CV.corte(df, "f", "v")["parcial"] is esperado)
    check("sin fechas no está a medias", mes_a_medias([]) is False)


def test_tarjetas_sin_huecos():
    from ui.components.lectura import _ancho, sin_huecos
    una, dos, toda = ('<div class="rd-card">a</div>', '<div class="rd-card rd-ancha">b</div>', '<div class="rd-card rd-toda">c</div>')
    for caso in ([una], [una, una], [dos], [una, dos], [una, una, una, una], [toda, una], [dos, una, una]):
        salida = sin_huecos(caso)
        total = sum(_ancho(x) for x in salida)
        check(f"{[_ancho(x) for x in caso]} → {[_ancho(x) for x in salida]}: renglones llenos", total % 2 == 0)
    evolucion = '<div class="rd-card"><div class="rd-desliza"><svg></svg></div></div>'
    salida = sin_huecos([una, evolucion, una])
    check("una evolución va sola a todo el ancho y las otras dos hacen pareja",
          "rd-toda" in salida[1] and "rd-toda" not in salida[0] + salida[2])


def test_barras_y_nombre():
    from core.marca import NOMBRE_APP
    from ui.components import graficos_svg as G
    check("la app se llama ClearSift, también en la app instalable",
          NOMBRE_APP == "ClearSift" and '"name": "ClearSift"' in (RAIZ / "docs" / "manifest.webmanifest").read_text(encoding="utf-8"))
    sube = {"nombre": "Ana", "delta": "+10", "w": 100.0, "tono": "bien"}
    baja = {"nombre": "Luis", "delta": "-4", "w": 40.0, "tono": "mal"}
    html = G.empujan_y_frenan({"suben": [sube], "bajan": [baja]})
    check("empujan y frenan son barras en la misma escala", "width:100.0%" in html and "width:40.0%" in html)
    check("sin nadie que frene no queda un grupo vacío", "Frenan" not in G.empujan_y_frenan({"suben": [sube], "bajan": []}))
    check("un cero no dibuja barra", "rd-hbarra " not in G.barras_h([{"nombre": "x", "valor": "0", "w": 0}]))


def test_ir_de_ultimo_no_es_ir_mal():
    from core.cuadro_comparativo import cuadro_comparativo
    from ui.cuadro_comparativo import _tarjetas, figura_evolucion
    meses = pd.date_range("2026-01-01", periods=4, freq="MS")
    filas = [{"Mes": m, "Asesor": a, "Ventas": v + i, "Meta": 100.0}
             for i, m in enumerate(meses) for a, v in (("Ana", 130.0), ("Beto", 120.0), ("Caro", 110.0), ("Dora", 104.0))]
    df = pd.DataFrame(filas)
    schema = {"dates": ["Mes"], "categorical": ["Asesor"], "metrics": ["Ventas", "Meta"], "numeric": ["Ventas", "Meta"],
              "ids": [], "geography": []}
    cuadro = cuadro_comparativo(df, schema, "Asesor", "Ventas")
    check("todos cumplen su meta", cuadro["base"] == "meta" and all(f["cumplimiento"] >= 100 for f in cuadro["filas"]))
    ultimo = next(t for t in _tarjetas(cuadro) if t["clave"] == "ultimo")
    check("«Va último» cumpliendo su meta no va en rojo", ultimo["tono"] != "negative")
    colores = {t.line.color for t in figura_evolucion(cuadro).data}
    check("la evolución usa colores de identidad, no el semáforo", not colores & {"#DC2626", "#16A34A"})


def test_pantalla_de_carga():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_string("import streamlit as st\nfrom ui.components.carga import mostrar\n"
                             "mostrar(st.empty(), '<b>ventas</b>.xlsx')").run()
    texto = " ".join(m.value for m in at.markdown)
    check("la carga dice qué archivo lee, escapado", not at.exception and "&lt;b&gt;ventas" in texto and "<b>ventas" not in texto)


def test_buscador_y_tema():
    from streamlit.testing.v1 import AppTest
    from consola_test import _APP
    at = AppTest.from_string(_APP.format(tests=str(RAIZ / "tests"), app=str(RAIZ / "app.py")), default_timeout=240).run()
    check("el panel abre", not at.exception)
    buscador = at.selectbox(key="nav_buscar")
    check("el buscador dice la pregunta de cada pantalla y encuentra «mapa»",
          any("Georreferenciación" in o and "mapa" in o.lower() for o in buscador.options))
    buscador.set_value("🗺️ Georreferenciación").run()
    check("elegirla la abre, con su sección", not at.exception and at.session_state["nav_vista"] == "🗺️ Georreferenciación"
          and next(b for b in at.button if b.key == "nav_sec_donde").proto.type == "primary")
    check("y el buscador queda listo para otra", at.session_state["nav_buscar"] is None)
    antes = at.session_state["theme_mode"] if "theme_mode" in at.session_state else "light"
    at.button(key="top_tema").click().run()
    check("el botón de la barra cambia claro/oscuro", not at.exception and at.session_state["theme_mode"] != antes)


def main():
    test_mes_a_medias()
    test_tarjetas_sin_huecos()
    test_barras_y_nombre()
    test_ir_de_ultimo_no_es_ir_mal()
    test_pantalla_de_carga()
    test_buscador_y_tema()
    print("\nDiseño tecnológico: buscador, tema, carga y tarjetas en orden.")


if __name__ == "__main__":
    main()
