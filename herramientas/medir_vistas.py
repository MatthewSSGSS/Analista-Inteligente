"""Mide arranque, vistas y exportes de la app real con AppTest."""
from __future__ import annotations

import argparse
import logging
import time
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")

RAIZ = Path(__file__).resolve().parents[1]
import sys

sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "tests"))

from types import SimpleNamespace

import streamlit.testing.v1.app_test as app_test

# AppTest necesita un archivo temporal ejecutable; dejamos su carpeta en el
# espacio de trabajo para que funcione también en entornos con TEMP restringido.
app_test.TMP_DIR._finalizer.detach()
app_test.TMP_DIR = SimpleNamespace(name=str(RAIZ / ".apptest"))
Path(app_test.TMP_DIR.name).mkdir(exist_ok=True)
AppTest = app_test.AppTest
logging.getLogger("streamlit").setLevel(logging.ERROR)


def estado(at, clave: str, predeterminado=None):
    try:
        return at.session_state[clave]
    except KeyError:
        return predeterminado


def medir(filas: int, modo: str) -> list[tuple[str, int, float, str]]:
    codigo = f'''\
import sys
sys.path.insert(0, {str(RAIZ / "tests")!r}); sys.path.insert(0, {str(RAIZ)!r})
import streamlit as st
if "workbook" not in st.session_state:
    from rendimiento_datos import libro
    st.session_state.workbook = libro({filas})
    st.session_state.app_started = True
    st.session_state.analysis_mode = "completo"
exec(open({str(RAIZ / "app.py")!r}, encoding="utf-8").read())
'''
    at = AppTest.from_string(codigo, default_timeout=900)
    at.session_state["view_mode_radio"] = modo
    resultados: list[tuple[str, int, float, str]] = []

    def tomar(nombre: str, vuelta: int, accion) -> None:
        inicio = time.perf_counter()
        error = ""
        try:
            accion()
            if at.exception:
                error = at.exception[0].message
        except Exception as exc:  # El medidor debe continuar aunque una vista falle.
            error = f"{type(exc).__name__}: {exc}"
        resultados.append((nombre, vuelta, time.perf_counter() - inicio, error))

    tomar("Arranque (perfil + tablero + Inicio)", 1, at.run)
    tomar("Clic / rerun de Inicio", 1, at.run)
    vistas: list[str] = []
    for vuelta in (1, 2):
        # Reinicia el recorrido y usa las etiquetas estables de la barra de vistas.
        if "nav_inicio" in [b.key for b in at.button]:
            tomar("Ir a Inicio", vuelta, lambda: at.button(key="nav_inicio").click().run())
        vistas_vuelta: set[str] = set()
        max_pasos = 100
        while max_pasos:
            max_pasos -= 1
            if not any(b.key == "nav_sig" for b in at.button):
                break
            tomar("Apertura de vista", vuelta, lambda: at.button(key="nav_sig").click().run())
            nombre = str(estado(at, "nav_vista", "Vista desconocida"))
            resultados[-1] = (nombre, vuelta, resultados[-1][2], resultados[-1][3])
            vistas_vuelta.add(nombre)
        if vuelta == 1:
            vistas = sorted(vistas_vuelta)

        # Asistente y Exportar son utilidades de la barra superior, no del recorrido.
        for clave, nombre in (("top_asistente", "Asistente"), ("top_exportar", "Exportar")):
            if any(b.key == clave for b in at.button):
                tomar(nombre, vuelta, lambda k=clave: at.button(key=k).click().run())
                if any(b.key == "nav_volver" for b in at.button):
                    tomar("Volver desde " + nombre, vuelta, lambda: at.button(key="nav_volver").click().run())

        # Cada exporte se arma explícitamente desde su botón Preparar.
        if any(b.key == "top_exportar" for b in at.button):
            tomar("Abrir Exportar para medir archivos", vuelta,
                  lambda: at.button(key="top_exportar").click().run())
            for clave, nombre in (("exp_btn_xlsx__preparar", "Excel"),
                                  ("exp_btn_pptx__preparar", "PowerPoint"),
                                  ("exp_btn_semana__preparar", "PDF de la semana"),
                                  ("exp_btn_fichas__preparar", "Fichas 1 a 1")):
                if any(b.key == clave for b in at.button):
                    tomar("Preparar descarga: " + nombre, vuelta,
                          lambda k=clave: at.button(key=k).click().run())
                    if not at.exception and estado(at, "nav_vista") is not None:
                        # Seguir en Exportar después del rerun de preparación.
                        if estado(at, "nav_vista") != "⬇️ Exportar":
                            tomar("Regresar a Exportar", vuelta,
                                  lambda: at.button(key="top_exportar").click().run())
            if any(b.key == "nav_volver" for b in at.button):
                tomar("Volver desde Exportar", vuelta, lambda: at.button(key="nav_volver").click().run())

    return resultados


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--filas", type=int, default=200_000)
    parser.add_argument("--modo", choices=("Analista", "Ejecutivo"), default="Analista")
    args = parser.parse_args()
    resultados = medir(args.filas, args.modo)
    print(f"\nMedición: {args.filas:,} filas · modo {args.modo}")
    print(f"{'Tiempo':>9}  {'Vuelta':>6}  Resultado")
    for nombre, vuelta, segundos, error in sorted(resultados, key=lambda x: x[2], reverse=True):
        print(f"{segundos:8.2f}s  {vuelta:>6}  {nombre}" + (f"  ERROR: {error}" if error else ""))


if __name__ == "__main__":
    main()
