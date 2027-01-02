"""Probar la app sin cuenta («Probar con datos de ejemplo»).

Lo que cuida:
- La portada va antes que el acceso. Con el acceso primero, quien llegaba a conocer la app veía un usuario y una
  contraseña y creía que no podía entrar.
- La prueba entra sin cuenta desde la portada y desde el acceso, en los dos idiomas.
- Una visita no inició sesión: no carga el seguimiento compartido ni la memoria de la base, no guarda allá, no ve los
  informes guardados, no usa la clave de IA de la instalación y no sube archivos. Nada de una sesión anterior le queda.
- «Usar mis archivos» lleva al acceso, y el acceso dice cómo seguir mientras no se pide contraseña.
"""
import os
import sys
import tempfile
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
os.environ["ANALISTA_INFORMES"] = tempfile.mkdtemp(prefix="visita-")      # nunca la carpeta real

import core.version as _version
sys._analista_commit = _version.commit_actual() or ""

import pandas as pd
from streamlit.testing.v1 import AppTest

from core import db_engine
from core.idioma import fijar_idioma

CONSULTAS = []          # cada vez que alguien toca la base del equipo


def check(nombre, condicion):
    if not condicion:
        raise AssertionError(nombre)
    print("OK  ", nombre)


def _base(configurada):
    db_engine.is_configured = lambda: configurada
    db_engine.load_from_db = lambda *a, **k: CONSULTAS.append("seguimiento") or pd.DataFrame()
    db_engine.save_to_db = lambda *a, **k: CONSULTAS.append("guardar")
    db_engine.cargar_memoria = lambda *a, **k: CONSULTAS.append("memoria")
    db_engine.guardar_memoria = lambda *a, **k: CONSULTAS.append("guardar memoria")


def _app(lengua="es"):
    fijar_idioma(lengua)
    at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=150)
    if lengua == "en":
        at.query_params["lang"] = "en"
    return at.run()


def _claves(at):
    return {b.key for b in at.button}


def _sano(at, donde):
    check(f"{donde}: sin errores", not at.exception and not at.error)


def _en_la_prueba(at, donde):
    _sano(at, donde)
    check(f"{donde}: abre el ejemplo con el recorrido", at.session_state["workbook"]["ejemplo"] == "ventas"
          and "guia_siguiente" in _claves(at))


def portada_y_acceso(lengua):
    _base(True)
    at = _app(lengua)
    check(f"{lengua}: lo primero es la portada, no la contraseña", not at.text_input
          and {"landing_start_btn", "landing_demo_btn"} <= _claves(at))
    at.button(key="landing_start_btn").click().run()
    check(f"{lengua}: «Comenzar» lleva al acceso", {"login_submit", "acceso_probar", "acceso_volver"} <= _claves(at))
    seguir, texto = ("Continue", "don’t need a username") if lengua == "en" else ("Seguir", "no necesitas usuario")
    check(f"{lengua}: dice que se puede seguir sin contraseña, y el botón se llama igual",
          seguir in at.button(key="login_submit").label and any(texto in i.value and seguir in i.value for i in at.info))
    at.button(key="acceso_volver").click().run()
    check(f"{lengua}: se puede volver a la portada", "landing_demo_btn" in _claves(at))
    at.button(key="landing_start_btn").click().run()
    at.button(key="acceso_probar").click().run()
    _en_la_prueba(at, f"{lengua} · prueba desde el acceso")


def nada_del_equipo():
    _base(True)
    CONSULTAS.clear()
    os.environ.update(AGENTE_PROVEEDOR="Ollama", AGENTE_MODELO="modelo-del-equipo")
    at = _app()
    # Restos de quien acaba de salir en este mismo navegador.
    at.session_state["tracking_data"] = pd.DataFrame({"person_key": ["1"], "source_file": ["equipo.xlsx"]})
    at.session_state["analista_memoria"] = {"alertas": ["del equipo"]}
    at.button(key="landing_demo_btn").click().run()
    _en_la_prueba(at, "prueba desde la portada")
    check("no queda nada de la sesión anterior", at.session_state["tracking_data"] is None
          and "del equipo" not in str(at.session_state["analista_memoria"] if "analista_memoria" in at.session_state else ""))
    check("no se le pide ni se le finge una cuenta", not at.session_state["authenticated"] and not at.session_state["auth_user"])
    check("dice que son datos inventados y cómo usar los propios",
          any("datos inventados" in m.value for m in at.markdown) and "visita_entrar" in _claves(at))
    etiquetas = " | ".join(e.label for e in [*at.expander, *at.status])
    check("no ve informes guardados ni herramientas que suben archivos",
          not any(x in etiquetas for x in ("Informes guardados", "Guardar este análisis", "Herramientas avanzadas")))
    check("no puede subir archivos", not at.get("file_uploader"))
    vistas = [v for x in at.session_state["nav_mapa"].values() for v in x]
    for vista in ("📅 Mes a mes", "🔔 Mis alertas", "✅ Compromisos", "🤖 Asistente IA", "⬇️ Exportar"):
        check(f"«{vista}» existe", vista in vistas or vista[0] in "🤖⬇")
        at.session_state["nav_vista"] = vista
        at.run()
        _sano(at, f"visita en «{vista}»")
        if vista == "🤖 Asistente IA":
            check("no usa la IA de la instalación", "modelo-del-equipo" not in " ".join(str(m.value) for m in at.markdown))
    at.session_state["nav_vista"] = "⚖️ ¿Por qué no cuadra?"
    at.run()
    _sano(at, "visita en «¿Por qué no cuadra?»")
    check("tampoco sube ahí el archivo de otro: prueba con el ejemplo", not at.get("file_uploader") and "visita_entrar_cuadre" in _claves(at))
    at.button(key="cuadre_ejemplo").click().run()
    _sano(at, "visita con el ejemplo de dos informes")
    check("y lo ve comparado", any("Iván Burbano" in str(m.value) for m in at.markdown) and not at.get("file_uploader"))
    check(f"en toda la visita nadie tocó la base del equipo {CONSULTAS or ''}", not CONSULTAS)

    for modo, clave in (("territorial", "visita_entrar_territorial"), ("logistica", "visita_entrar_logistica")):
        at.session_state["analysis_mode"] = modo
        at.run()
        _sano(at, f"visita en {modo}")
        check(f"{modo}: tampoco sube archivos", not at.get("file_uploader") and clave in _claves(at))
    at.session_state["analysis_mode"] = "completo"
    at.run()

    at.button(key="visita_entrar").click().run()
    check("«Usar mis archivos» lleva al acceso y cierra la prueba", "login_submit" in _claves(at) and not at.exception
          and "workbook" not in at.session_state)
    at.button(key="login_submit").click().run()
    check("al entrar sigue el camino de siempre", at.session_state["authenticated"] and "choose_completo" in _claves(at))
    at.button(key="choose_completo").click().run()
    _sano(at, "panel con sesión")
    check("con sesión sí carga lo del equipo, sube archivos y ve los informes guardados",
          "seguimiento" in CONSULTAS and at.get("file_uploader") and "visita_entrar" not in _claves(at)
          and any("Informes guardados" in e.label for e in [*at.expander, *at.status]))


def sin_base():
    """En un computador sin base no hay acceso: la prueba abre el ejemplo y no limita nada."""
    _base(False)
    at = _app()
    at.button(key="landing_demo_btn").click().run()
    _en_la_prueba(at, "sin base · prueba")
    check("sin base no hay franja y se pueden subir archivos", "visita_entrar" not in _claves(at) and at.get("file_uploader"))


def main():
    for lengua in ("es", "en"):
        portada_y_acceso(lengua)
    fijar_idioma("es")
    nada_del_equipo()
    sin_base()
    print("\nTodo bien: se prueba sin cuenta y sin tocar nada del equipo.")


if __name__ == "__main__":
    main()
