"""«Color del panel» (⚙️ Ajustes): solo estético.

Lo que se protege:

- con un color elegido, toda la marca (la familia índigo del tema: botones, logo, degradados, el giro
  del deslizador) y TODAS las secciones toman ese color;
- el semáforo NO cambia: el verde, el ámbar y el rojo siguen diciendo bien, en riesgo y mal;
- «un color por sección» deja todo como siempre (cada vista con su color).

PYTHONPATH=. python tests/color_panel_test.py
"""
import sys
from pathlib import Path

from ui.components import colores as C
from ui.styles import theme as T

RAIZ = Path(__file__).resolve().parents[1]


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print("OK  ", label)


def test_tenir():
    css = T.base_layer_css(False) + T.pulido_css() + T.consola_css()
    naranja = C.PALETAS["🟠 Naranja"].lower()
    t = T.tenir(css, naranja)
    check("sin color elegido no cambia nada", T.tenir(css, None) == css)
    check("la marca índigo desaparece", "#4f46e5" not in t.lower() and "#6366f1" not in t.lower())
    check("y aparece el color elegido", naranja in t.lower())
    for semaforo in ("--green:#189a63", "--red:#e0223f", "--amber:#c8790a"):
        check(f"el semáforo no cambia ({semaforo})", semaforo in t)
    check("el deslizador gira al tono del color", "hue-rotate(245deg)" not in t and "hue-rotate(" in t)


def test_secciones():
    import streamlit as st
    st.session_state.pop(C.CLAVE_ESTADO, None)
    check("un color por sección: cada vista con el suyo", C.color_de("📈 Canales") != C.color_de("🔍 A fondo"))


def test_en_la_app():
    from streamlit.testing.v1 import AppTest
    sys.path.insert(0, str(RAIZ / "tests"))
    from consola_test import _APP
    at = AppTest.from_string(_APP.format(tests=str(RAIZ / "tests"), app=str(RAIZ / "app.py")), default_timeout=240)
    at.session_state[C.CLAVE_ESTADO] = "🔴 Rojo"
    at.run()
    check("la app abre en rojo sin errores", not at.exception)
    css = " ".join(str(m.value) for m in at.markdown)
    rojo = C.PALETAS["🔴 Rojo"].lower()
    check("el tema usa el rojo elegido", rojo in css.lower())
    check("y la sección activa también (--vista)", f"--vista:{C.PALETAS['🔴 Rojo']}" in css)
    check("el ajuste está en la barra lateral", any(s.key == "color_panel_select" for s in at.selectbox))
    # Cambiar el color o el tema no puede sacar a nadie de donde está: la recarga pasaba antes de dibujar el nivel de
    # detalle, se perdía «Analista» y la vista abierta (que solo existe ahí) terminaba en Inicio.
    at.radio(key="view_mode_radio").set_value("Analista").run()
    at.button(key="nav_sec_porque").click().run()
    next(b for b in at.button if b.label == "🧾 Descripción").click().run()
    check("Descripción está abierta", at.session_state["nav_vista"] == "🧾 Descripción")
    at.selectbox(key="color_panel_select").set_value("🟢 Verde").run()
    check("cambiar el color no saca de la vista ni del nivel Analista", not at.exception
          and at.session_state["nav_vista"] == "🧾 Descripción" and at.session_state["view_mode"] == "Analista")
    at.radio(key="theme_mode_radio").set_value("🌙 Oscuro").run()
    check("cambiar el tema tampoco", not at.exception
          and at.session_state["nav_vista"] == "🧾 Descripción" and at.session_state["view_mode"] == "Analista")


def main():
    test_tenir()
    test_secciones()
    test_en_la_app()
    print("\nColor del panel: todo en orden.")


if __name__ == "__main__":
    main()
