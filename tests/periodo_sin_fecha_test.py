"""Los registros sin fecha cuentan mientras nadie elija un periodo.

El selector de fechas del menú siempre deja una regla, aunque cubra el archivo
completo. Antes esa regla se aplicaba igual y sacaba en silencio las filas sin
fecha: en Estructura desaparecían los puntos sin ventas junto con su meta y el
cumplimiento salía mejor de lo que era (87 % en pantalla, 83 % en el Excel).

PYTHONPATH=. python tests/periodo_sin_fecha_test.py
"""
import sys
from pathlib import Path

import pandas as pd

from core.filter_engine import periodo_recorta, recortar_periodo, resumen_seleccion

RAIZ = Path(__file__).resolve().parents[1]
SIN_FECHA = 90


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print("OK  ", label)


def _regla(inicio, fin):
    # Como la deja app.py: del primer día a las 00:00 al último a las 23:59:59.
    return {"column": "Fecha", "start": pd.Timestamp(inicio),
            "end": pd.Timestamp(fin) + pd.Timedelta(days=1) - pd.Timedelta(nanoseconds=1)}


def test_motor():
    df = pd.DataFrame({"Fecha": pd.to_datetime(["2026-01-01 08:30", "2026-01-15 00:00", None, "2026-01-31 17:45"]),
                       "Meta": [10, 20, 30, 40]})
    completo = _regla("2026-01-01", "2026-01-31")
    check("el periodo completo no recorta", not periodo_recorta(df["Fecha"], completo))
    check("y deja la fila sin fecha con su meta", recortar_periodo(df, completo)["Meta"].sum() == 100)
    medio = recortar_periodo(df, _regla("2026-01-10", "2026-01-31"))
    check("un periodo elegido saca lo de antes y lo que no tiene fecha", medio["Meta"].tolist() == [20, 40])
    check("el último día entra completo, con su hora",
          recortar_periodo(df, _regla("2026-01-31", "2026-01-31"))["Meta"].tolist() == [40])
    check("quitar solo el último día sí es elegir un periodo",
          recortar_periodo(df, _regla("2026-01-01", "2026-01-30"))["Meta"].tolist() == [10, 20])
    check("sin regla o sin la columna, la tabla sigue igual",
          recortar_periodo(df, None) is df and recortar_periodo(df[["Meta"]], completo)["Meta"].sum() == 100)
    vacias = df.assign(Fecha=pd.NaT)
    check("sin ninguna fecha no se pierde nada", len(recortar_periodo(vacias, completo)) == 4)
    rango = (df["Fecha"].min(), df["Fecha"].max())
    check("el periodo completo no se anuncia como filtro",
          not resumen_seleccion({"__date__": completo}, 4, 4, rango)["filtrado"])


def test_seguimiento():
    import streamlit as st
    from ui.person_profile import _apply_current_filters
    df = pd.DataFrame({"Fecha": pd.to_datetime(["2026-01-01", None, "2026-01-31"]), "Meta": [1, 2, 4]})
    st.session_state["filters"] = {"__date__": _regla("2026-01-01", "2026-01-31")}
    check("el seguimiento también cuenta la fila sin fecha", _apply_current_filters(df)["Meta"].sum() == 7)
    st.session_state["filters"] = {"__date__": _regla("2026-01-02", "2026-01-31")}
    check("y la saca cuando hay periodo", _apply_current_filters(df)["Meta"].tolist() == [4])


def test_en_la_app():
    """Todas las vistas abren con filas sin fecha, y un periodo elegido las saca."""
    from streamlit.testing.v1 import AppTest
    codigo = "\n".join([
        "import sys", f"sys.path.insert(0, {str(RAIZ / 'tests')!r})", "import streamlit as st",
        "if 'workbook' not in st.session_state:",
        "    from core.profile import profile_sheet", "    from rendimiento_datos import libro, ventas",
        "    datos = ventas(3000)", "    col = next(c for c in datos.columns if 'fecha' in str(c).lower())",
        "    datos[col] = datos[col].astype(object)",
        f"    datos.loc[datos.index[::len(datos) // {SIN_FECHA}][:{SIN_FECHA}], col] = None",
        "    wb = libro(50)", "    wb['sheets'] = {'Ventas': profile_sheet(datos)}",
        "    st.session_state.workbook = wb", "    st.session_state.app_started = True",
        "    st.session_state.analysis_mode = 'completo'", "    st.session_state.view_mode_radio = 'Analista'",
        f"exec(open({str(RAIZ / 'app.py')!r}, encoding='utf-8').read())",
        "st.session_state['_prueba_filas'] = len(df)", ""])
    at = AppTest.from_string(codigo, default_timeout=240)
    at.run()
    check("la app abre con filas sin fecha", not at.exception)
    hoja = at.session_state["workbook"]["sheets"]["Ventas"]
    columna = at.session_state["filters"]["__date__"]["column"]
    check(f"el archivo tiene {SIN_FECHA} filas sin fecha", hoja["processed"][columna].isna().sum() == SIN_FECHA)
    check("sin elegir periodo cuentan todas", at.session_state["_prueba_filas"] == 3000)
    vistas = 0
    while any(b.key == "nav_sig" for b in at.button) and vistas < 60:
        at.button(key="nav_sig").click().run()
        if at.exception:
            raise AssertionError(f"{at.session_state['nav_vista']}: {at.exception[0].message}")
        vistas += 1
    check(f"las {vistas} vistas abren sin errores", vistas > 20)
    selector = next(d for d in at.date_input if isinstance(d.value, (tuple, list)) and len(d.value) == 2
                    and pd.Timestamp(d.value[0]) == at.session_state["filters"]["__date__"]["start"])
    selector.set_value((pd.Timestamp("2025-06-01").date(), pd.Timestamp("2025-06-30").date())).run()
    fechas = hoja["processed"][columna]
    junio = int(((fechas >= "2025-06-01") & (fechas < "2025-07-01")).sum())
    check(f"al elegir junio quedan solo sus {junio} registros",
          not at.exception and 0 < junio < 3000 and at.session_state["_prueba_filas"] == junio)


if __name__ == "__main__":
    test_motor()
    test_seguimiento()
    test_en_la_app()
    print("\nPeriodo sin fecha test completado sin errores.")
