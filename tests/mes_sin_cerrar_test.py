"""El último mes de un archivo mensual que es una proyección no se suma como un cierre (core/mes_sin_cerrar.py).

Pasó con un histórico real: todos los meses traían cantidades enteras y diciembre, decimales. Era una
proyección. La app la acumulaba y otro informe de la misma base, que la dejaba aparte, daba otras cifras.

- se detecta en cada hoja, se deja por fuera y se dice (panel, HTML interactivo, Excel, PowerPoint, PDF);
- los acumulados llegan al mes anterior y la meta del mes que falta sigue midiendo el cierre del año;
- la persona decide: contarlo y volver a dejarlo por fuera; un mes con números enteros lo marca ella;
- no hay falsas alarmas: enteros en todos los meses, decimales en todos, datos diarios o poca historia.

PYTHONPATH=. python tests/mes_sin_cerrar_test.py
"""
import io
import sys
import warnings
from pathlib import Path

import pandas as pd

from core import depurar as D
from core import mes_sin_cerrar as M
from core.idioma import en_idioma
from core.profile import profile_sheet

warnings.filterwarnings("ignore")
RAIZ = Path(__file__).resolve().parents[1]


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print("OK  ", label)


def _tabla(proyectado=True, meses=24, factor=1, decimales=False):
    filas = []
    for i, mes in enumerate(pd.period_range("2025-01", periods=meses, freq="M")):
        for k, zona in enumerate(("Aurora", "Brisa", "Cumbre")):
            real = (100 + 10 * k + 3 * i) * factor + (0.37 if decimales else 0)
            if proyectado and i == meses - 1:
                real = 90.418 * factor + k + 0.153
            filas.append({"Agente": zona, "Fecha": mes.to_timestamp(), "Meta": (110 + 10 * k + 3 * i) * factor,
                          "Ejecucion": real})
    return pd.DataFrame(filas)


def _item(df, hoja="Pospago"):
    return profile_sheet(df, {"sheet_name": hoja, "workbook_name": "historico.xlsx"})


def _libro(**hojas):
    return {"filename": "historico.xlsx", "sheets": {n: _item(df, n) for n, df in hojas.items()}}


def test_deteccion():
    def señal(df):
        item = _item(df)
        return M.detectar(item["processed"], item["profile"]["schema"])

    x = señal(_tabla())
    check("reconoce la proyección de diciembre", x and x["mes"] == "2026-12" and x["metrica"] == "Ejecucion"
          and (x["con_decimales"], x["valores"]) == (3, 3))
    check("también en pesos", (señal(_tabla(factor=1_000_000)) or {}).get("mes") == "2026-12")
    check("todo entero: no avisa", señal(_tabla(proyectado=False)) is None)
    check("decimales en todos los meses: no avisa", señal(_tabla(proyectado=False, decimales=True)) is None)
    check("muy poca historia: no avisa", señal(_tabla(meses=3)) is None)
    diario = pd.DataFrame({"Agente": "Aurora", "Fecha": pd.date_range("2026-08-01", "2026-12-15"), "Ejecucion": 10.0})
    diario.loc[diario["Fecha"] >= "2026-12-01", "Ejecucion"] = 10.5
    check("con datos diarios manda el corte del día", señal(diario) is None)


def test_se_deja_por_fuera_en_todas_las_hojas():
    libro = _libro(Pospago=_tabla(), Hogar=_tabla(proyectado=False), Equipos=_tabla(factor=1_000_000))
    antes = {n: len(i["processed"]) for n, i in libro["sheets"].items()}
    M.revisar(libro)
    uso = D.libro_en_uso(libro)["sheets"]
    check("sale solo donde es proyección", [len(uso[n]["processed"]) for n in ("Pospago", "Hogar", "Equipos")] == [69, 72, 69])
    check("la hoja cargada no se toca", {n: len(i["processed"]) for n, i in libro["sheets"].items()} == antes)
    item = libro["sheets"]["Pospago"]
    df, schema = D.aplicar(item["processed"], item["profile"]["schema"], item["depuracion"])
    x = schema["mes_fuera"]
    check("cuenta lo que traía ese mes", x["mes"] == "2026-12" and x["hasta"] == "2026-11"
          and abs(x["real"] - (3 * 90.418 + 3 + 0.459)) < 1e-6 and x["meta"] == 110 * 3 + 30 + 3 * 3 * 23)
    check("la nota lo dice con cifras", "Diciembre de 2026 no está sumado" in M.nota(schema) and "567" in M.nota(schema))
    check("y hasta dónde suma", M.que_incluye(df, schema) == "Suma de enero de 2025 a noviembre de 2026 · 69 registros")
    check("la ficha de contexto", D.frase_ficha(item["depuracion"], item["processed"]) == "sin diciembre de 2026: no ha cerrado")
    L = D.lectura(item["processed"], item["profile"]["schema"], item["depuracion"], "Ejecucion", "Meta")
    check("«Qué usar del archivo» lo descuenta", L["n_fuera"] == 3)

    M.contar(item, True)
    check("la persona puede contarlo", not D.activa(item["depuracion"]) and M.aviso(item)["fuera"] is False)
    M.revisar(libro)
    check("y la app no se lo vuelve a quitar", not D.activa(item["depuracion"]))
    M.contar(item, False)
    check("o volver a dejarlo por fuera", item["depuracion"]["mes"] == "2026-12" and M.aviso(item)["fuera"] is True)

    entero = libro["sheets"]["Hogar"]
    check("un mes entero no avisa", M.aviso(entero) is None)
    M.contar(entero, False)
    _, s = D.aplicar(entero["processed"], entero["profile"]["schema"], entero["depuracion"])
    check("pero se puede marcar a mano", "se marcó como un mes sin cerrar" in M.nota(s))


def _en_uso():
    libro = _libro(Pospago=_tabla(), Equipos=_tabla(factor=1_000_000))
    M.revisar(libro)
    uso = D.libro_en_uso(libro)
    return libro, uso, uso["sheets"]["Pospago"]["processed"], uso["sheets"]["Pospago"]["profile"]["schema"]


def test_cifras_e_informes():
    from core.anio_vs_anio import comparar_tabla
    from core.contexto import metas_de
    from core.dashboard_engine import build_dashboard
    from ui.interactive_report import build_interactive_html_report
    from ui.report_excel import build_excel_report
    from ui.report_html import build_html_report, build_workbook_html_report
    from ui.report_pptx import build_pptx_report
    import openpyxl
    from pptx import Presentation
    libro, uso, df, schema = _en_uso()
    d = comparar_tabla(df, schema, "Ejecucion", metas_de(df, schema, "Ejecucion")[0])
    onces = _tabla()
    onces = onces[(onces["Fecha"] >= "2026-01-01") & (onces["Fecha"] < "2026-12-01")]
    check("el acumulado llega a noviembre", d["acumulado"]["real"] == onces["Ejecucion"].sum()
          and d["acumulado"]["meta"] == onces["Meta"].sum())
    check("el cierre del año conserva la meta de diciembre", d["proyeccion"]["nota_meta"] is None
          and d["proyeccion"]["meta"] == _tabla().query("Fecha >= '2026-01-01'")["Meta"].sum())

    for lengua, frase in (("es", "Diciembre de 2026 no está sumado"), ("en", "December 2026 is not added up")):
        with en_idioma(lengua):
            panel = build_dashboard(df, {"schema": schema})
            otra = uso["sheets"]["Equipos"]
            html = build_interactive_html_report(df, schema, "historico.xlsx", "Pospago", dashboard=panel,
                                                 hojas=[("Equipos", otra["processed"], otra["profile"]["schema"])])
            check(f"{lengua} · HTML interactivo, en cada hoja", html.count(frase) >= 3)
            check(f"{lengua} · informe HTML", frase in build_html_report(df, schema, panel, "historico.xlsx", "Pospago", ""))
            check(f"{lengua} · informe del libro", frase in build_workbook_html_report(uso))
            xl = openpyxl.load_workbook(io.BytesIO(build_excel_report(df, schema, panel, "historico.xlsx", "Pospago", "")))
            portada = " ".join(str(c.value) for f in xl.worksheets[0].iter_rows(max_row=5) for c in f if c.value)
            check(f"{lengua} · portada del Excel", frase in portada and "historico.xlsx" in portada)
            pp = Presentation(io.BytesIO(build_pptx_report(df, schema, panel, "historico.xlsx", "Pospago", "")))
            check(f"{lengua} · portada del PowerPoint",
                  frase in " ".join(s.text_frame.text for s in pp.slides[0].shapes if s.has_text_frame))


def test_el_cumplimiento_del_archivo_no_contradice():
    """«% Cumplimiento» por fila promediado decía «Real 1%» al lado del 100,8 % de verdad."""
    from ui.interactive_report import _preparar
    df = _tabla()
    df["% Cumplimiento"] = df["Ejecucion"] / df["Meta"]
    item = _item(df)
    c, _ = _preparar(item["processed"], item["profile"]["schema"])
    check("el cumplimiento por fila no se ofrece como otra cifra", [m["col"] for m in c["metricas"]] == ["Ejecucion", "__conteo__"])
    otra = _tabla()
    otra["% Devoluciones"] = [0.01 * (1 + i % 5) for i in range(len(otra))]
    item = _item(otra)
    c, _ = _preparar(item["processed"], item["profile"]["schema"])
    check("otro porcentaje sí", "% Devoluciones" in [m["col"] for m in c["metricas"]])


def test_punto_de_miles_en_los_informes():
    from core.idioma import fijar_idioma
    from ui.report_estilo_excel import espanol
    fijar_idioma("es")
    check("el punto de miles se respeta y el decimal pasa a coma",
          espanol("4.431 de 1.234.567, 5.7%, 6.4K, 243.8M, 0.125 y 1.088K. Fin 3.5.")
          == "4.431 de 1.234.567, 5,7 %, 6,4 mil, 243,8 M, 0,125 y 1,088 mil. Fin 3,5.")


def test_en_la_app():
    from streamlit.testing.v1 import AppTest
    import core.version as v
    from core.idioma import fijar_idioma
    sys._analista_commit = v.commit_actual() or ""
    fijar_idioma("es")
    at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=180)
    at.session_state["app_started"] = True
    at.session_state["analysis_mode"] = "completo"
    at.session_state["workbook"] = _libro(Pospago=_tabla(), Hogar=_tabla(proyectado=False))
    at.run()
    check("abre sin errores", not at.exception)

    def texto():
        return " ".join(str(m.value) for m in at.markdown)

    check("avisa en Inicio", "Diciembre de 2026 parece una proyección" in texto())
    check("y en la línea de contexto", "sin diciembre de 2026: no ha cerrado" in texto() and "69 registros" in texto())
    at.button(key="mes_decidir").click().run()
    check("«Ya cerró: contarlo» lo suma", not at.exception and "72 registros" in texto()
          and "Estás contando diciembre de 2026" in texto())
    at.button(key="mes_decidir").click().run()
    check("y se puede deshacer", not at.exception and "69 registros" in texto())
    at.session_state["view_mode_radio"] = "Analista"
    at.session_state["view_mode"] = "Analista"
    at.session_state["nav_seccion"], at.session_state["nav_vista"] = "datos", "✂️ Qué usar del archivo"
    at.run()
    check("también se decide en «Qué usar del archivo»", not at.exception and "¿Ya cerró diciembre de 2026?" in texto())
    at.button(key="dep_mes_contar").click().run()
    check("con el mismo efecto", not at.exception and "72 registros" in texto())
    for vista, seccion in (("🧭 Tablero del mes", "hoy"), ("🆚 Año contra año", "hoy"), ("⬇️ Exportar", None)):
        at.session_state["nav_vista"] = vista
        if seccion:
            at.session_state["nav_seccion"] = seccion
        at.run()
        check(f"{vista}: abre con el aviso", not at.exception and "Estás contando diciembre de 2026" in texto())


if __name__ == "__main__":
    test_deteccion()
    test_se_deja_por_fuera_en_todas_las_hojas()
    test_cifras_e_informes()
    test_el_cumplimiento_del_archivo_no_contradice()
    test_punto_de_miles_en_los_informes()
    test_en_la_app()
    print("\nTodo bien: un mes proyectado no se suma como si hubiera cerrado.")
