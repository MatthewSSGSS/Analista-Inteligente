"""Informes guardados: un análisis se guarda con un nombre y se vuelve a abrir sin el archivo.

Lo pidió el usuario: «monto un archivo, lo analizo, le doy guardar con un nombre y después lo veo de nuevo sin
necesidad de ningún archivo». Se guarda en una carpeta del computador (core/guardados), con los datos y lo que se
corrigió del archivo; se abre con los filtros libres. Aquí se comprueba que vuelve IGUAL (mismas filas, tipos,
columnas descartadas), que un nombre repetido reemplaza, que se borra, que un archivo ajeno no se abre y el
recorrido completo en la app.
"""
import os
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / "tests")]

CARPETA = tempfile.mkdtemp(prefix="informes_prueba_")
os.environ["ANALISTA_INFORMES"] = CARPETA        # nunca la carpeta real del usuario

import pandas as pd  # noqa: E402

from core import guardados as G  # noqa: E402


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print(f"OK {label}")


def test_vuelve_igual():
    from rendimiento_datos import libro
    wb = libro(3000)
    item = wb["sheets"]["Ventas"]
    item["depuracion"] = {"columnas": ["Categoría"], "filas": []}
    ficha = G.guardar("Ventas de enero", wb, "Ventas")
    check("la ficha dice de qué es", ficha["registros"] == 3000 and ficha["hoja"] == "Ventas"
          and ficha["desde"] == "01/01/2025" and ficha["hasta"] == "17/02/2026")
    abierto = G.abrir(ficha["id"])
    otra = abierto["libro"]["sheets"]["Ventas"]
    pd.testing.assert_frame_equal(otra["processed"], item["processed"])
    check("los datos vuelven iguales, con sus tipos", True)
    check("el esquema y lo que se dejó fuera también",
          otra["profile"]["schema"] == item["profile"]["schema"] and otra["depuracion"] == item["depuracion"])
    check("aparece en la lista", [f["nombre"] for f in G.listar()] == ["Ventas de enero"])
    G.guardar("Ventas de enero", wb, "Ventas")
    check("un nombre repetido reemplaza, no duplica", len(G.listar()) == 1)
    G.guardar("Ventas de febrero", wb, "Ventas")
    check("el más reciente va primero", [f["nombre"] for f in G.listar()][0] == "Ventas de febrero")
    G.borrar(G.listar()[0]["id"])
    check("se borra", [f["nombre"] for f in G.listar()] == ["Ventas de enero"])
    (Path(CARPETA) / "ajeno.informe").write_bytes(b"no soy un informe")
    (Path(CARPETA) / "ajeno.json").write_text('{"id": "ajeno", "nombre": "Ajeno"}', encoding="utf-8")
    try:
        G.abrir("ajeno")
        abrio = True
    except ValueError:
        abrio = False
    check("un archivo que no escribió la app no se abre", not abrio)
    G.borrar("ajeno")
    for malo in ("", "   "):
        try:
            G.guardar(malo, wb, "Ventas")
            acepto = True
        except ValueError:
            acepto = False
        check(f"sin nombre no se guarda ({malo!r})", not acepto)


def test_en_la_app():
    from streamlit.testing.v1 import AppTest
    for f in G.listar():
        G.borrar(f["id"])
    codigo = "\n".join([
        "import os, sys", f"os.environ['ANALISTA_INFORMES'] = {CARPETA!r}",
        f"sys.path.insert(0, {str(RAIZ / 'tests')!r})", "import streamlit as st",
        "if 'workbook' not in st.session_state:", "    from rendimiento_datos import libro",
        "    st.session_state.workbook = libro(3000)", "    st.session_state.app_started = True",
        "    st.session_state.analysis_mode = 'completo'",
        f"exec(open({str(RAIZ / 'app.py')!r}, encoding='utf-8').read())", ""])
    at = AppTest.from_string(codigo, default_timeout=240)
    at.run()
    check("la app abre con el archivo", not at.exception)
    at.text_input(key="guardar_nombre").set_value("Comité de enero").run()
    at.button(key="guardar_btn").click().run()
    check("guarda con el nombre elegido", not at.exception and [f["nombre"] for f in G.listar()] == ["Comité de enero"])
    ident = G.listar()[0]["id"]

    # Otra sesión, sin ningún archivo: el informe se abre desde la lista.
    vacio = codigo.replace("    st.session_state.workbook = libro(3000)", "    st.session_state.workbook = None")
    at2 = AppTest.from_string(vacio, default_timeout=240)
    at2.run()
    check("sin archivo, la lista muestra el informe", not at2.exception
          and any(b.key == f"guardado_abrir_{ident}" for b in at2.button))
    check("y también la pantalla de inicio, a un clic", any(b.key == f"guardado_inicio_{ident}" for b in at2.button))
    at2.session_state["filters"] = {"Región": ["Región 1"]}
    at2.button(key=f"guardado_abrir_{ident}").click().run()
    check("se abre sin el archivo", not at2.exception and at2.session_state["workbook"] is not None
          and len(at2.session_state["workbook"]["sheets"]["Ventas"]["processed"]) == 3000)
    filtros = at2.session_state["filters"]
    fecha = filtros.get("__date__") or {}
    check("con los filtros libres (el periodo, completo)",
          not [c for c in filtros if not str(c).startswith("__")]
          and (not fecha or (fecha["start"].date().isoformat() == "2025-01-01"
                             and fecha["end"].date().isoformat() == "2026-02-17")))
    check("y dice que es un informe guardado",
          any("informe guardado «Comité de enero»" in str(c.value) for c in at2.caption))
    at2.button(key=f"guardado_borrar_{ident}").click().run()
    check("el primer clic en 🗑️ solo pide confirmar", [f["id"] for f in G.listar()] == [ident])
    at2.button(key=f"guardado_borrar_{ident}").click().run()
    check("el segundo lo borra", not at2.exception and G.listar() == [])


if __name__ == "__main__":
    test_vuelve_igual()
    test_en_la_app()
    print("\nInformes guardados: todo en orden.")
