"""El menú, los íconos, «Ampliar» y la guía que lleva y señala (9.98).

Cuida lo que se rompió o casi se rompe al hacerlo: las luces del menú tumbaban la app con varios archivos (la firma del
panel lleva tablas adentro), una luz vieja seguía prendida al cambiar los filtros, dos rótulos salían uno encima del
otro al final de las líneas, y una pantalla nueva sin ícono o sin camino en la guía no se encuentra.
"""
import os
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ), str(RAIZ / "tests")]
os.environ.setdefault("ANALISTA_AUTOMATICO", str(RAIZ / "tests" / "_no_existe"))


def check(rotulo, condicion):
    if not condicion:
        raise AssertionError(rotulo)
    print("OK ", rotulo)


def catalogo_de_pantallas():
    from core.textos.guia import CAMINOS, VISTAS
    from ui.components import iconos
    from ui.guia import _SECCIONES
    en_guia = {v for s in _SECCIONES for v in s[-1]}
    check("cada pantalla con guía dice para qué sirve, y al revés", set(CAMINOS) == set(VISTAS))
    check(f"todas están en el mapa {set(CAMINOS) - en_guia or ''}", set(CAMINOS) == en_guia)
    sin_icono = [v for v in VISTAS if iconos.clave(v) == "chevron_right"]
    check(f"todas tienen ícono propio {sin_icono or ''}", not sin_icono)
    repetidas = [es for es, _en in CAMINOS.values()]
    check("ninguna necesidad se repite (no se sabría a cuál ir)", len(repetidas) == len(set(repetidas)))
    check("el nombre va sin emoji y conserva «¿»", iconos.nombre("🗺️ Georreferenciación") == "Georreferenciación"
          and iconos.nombre("⚖️ ¿Por qué no cuadra?") == "¿Por qué no cuadra?")
    check("el ícono se escapa de los traductores del navegador", 'translate="no"' in iconos.html_de("🧲 Clientes"))


def rotulos_sin_pisarse():
    from ui.components import graficos_svg as G
    filas = G._sin_pisarse([{"y": 50, "texto": "a"}, {"y": 52, "texto": "b"}, {"y": 54, "texto": "c"}, {"y": 199, "texto": "d"}], 200, 10)
    ys = [f["yt"] for f in filas]
    check("tres líneas que terminan juntas: cada nombre en su renglón", all(b - a >= 18.5 for a, b in zip(ys, ys[1:])))
    check("sin salirse de la gráfica", ys[0] >= 10 and ys[-1] <= 200)


def ampliar():
    from ui.components import ampliar as A
    from ui.components import lectura as L
    con = L.card("Tendencia", "<svg viewBox='0 0 10 10'></svg>", "sube")
    sin = L.card("Notas", "<p>Solo texto</p>", "")
    check("una tarjeta con gráfica trae el botón de ampliar", "data-ampliar" in con and A.es_grafica(con))
    check("una de solo texto no", "data-ampliar" not in sin)
    js = (RAIZ / "ui" / "web" / "ampliar.js").read_text(encoding="utf-8")
    check("se cierra con Esc y se pasa con flechas", all(x in js for x in ("Escape", "ArrowRight", "ArrowLeft")))


_APP = """
import sys
sys.path.insert(0, {tests!r})
import streamlit as st
if "workbook" not in st.session_state:
    from consola_test import _unidos
    st.session_state.workbook = _unidos()[0]
    st.session_state.app_started = True
    st.session_state.analysis_mode = "completo"
exec(open({app!r}, encoding="utf-8").read())
"""


def menu():
    from streamlit.testing.v1 import AppTest
    from core.idioma import fijar_idioma
    fijar_idioma("es")
    at = AppTest.from_string(_APP.format(tests=str(RAIZ / "tests"), app=str(RAIZ / "app.py")), default_timeout=240).run()

    def sano(donde):
        if at.exception:
            raise AssertionError(f"{donde}: {at.exception[0].message}")

    def css():
        return " ".join(m.value for m in at.markdown if "nav_sec_hoy button p::after" in m.value)
    sano("varios archivos")
    at.run()
    sano("segunda corrida con las luces guardadas")
    check("con varios archivos el menú no falla al comparar los datos", True)
    check("las secciones muestran su luz y su cifra", "--luz:" in css())
    etiquetas = [b.label for b in at.button if str(b.key).startswith("nav_sec_")]
    check("las secciones van con ícono de línea, sin emoji", etiquetas and all(re.match(r"[\w¿¡]", x) for x in etiquetas))
    at.button(key="nav_sec_equipo").click().run()
    sano("¿Quién va bien?")
    hijas = [b for b in at.button if str(b.key).startswith("nav_sub_")]
    check("la sección abierta despliega sus pantallas en el menú", len(hijas) >= 2)
    destino = hijas[-1]
    nombre = destino.label
    destino.click().run()
    sano(nombre)
    check("y abren la pantalla con un clic", nombre in at.session_state["nav_vista"])
    viejas = dict(at.session_state["nav_luces"])
    at.session_state["nav_luces"] = {**viejas, "clave": "otros datos"}
    at.button(key="nav_sec_datos").click().run()
    sano("Tus datos")
    check("con otros datos o filtros, la luz vieja no se muestra", "--luz:" not in css())

    at.button(key="nav_guia").click().run()
    sano("Guía")
    caminos = [b for b in at.button if str(b.key).startswith("guia_va_")]
    check(f"la guía pregunta «¿Qué necesitas?» con {len(caminos)} caminos", len(caminos) >= 20)
    from core.textos.guia import CAMINOS
    boton = next(b for b in caminos if CAMINOS["🧭 Tablero del mes"][0] in b.label)
    boton.click().run()
    sano("camino al Tablero")
    check("un camino lleva a su pantalla", at.session_state["nav_vista"] == "🧭 Tablero del mes")


def main():
    catalogo_de_pantallas()
    rotulos_sin_pisarse()
    ampliar()
    menu()
    print("\nTodo OK")


if __name__ == "__main__":
    main()
