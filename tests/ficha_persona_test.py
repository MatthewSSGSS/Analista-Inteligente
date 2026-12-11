"""Regresiones para la ficha de reunión y sus descargas."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "tests"))


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print(f"OK  {label}")


def _consolidado():
    from consola_test import _unidos
    from core.dashboard_engine import build_dashboard
    from core.resumen_dia import metas_disponibles
    wb, crudo = _unidos()
    item = wb["sheets"]["Consolidado"]
    df, schema = item["processed"], item["profile"]["schema"]
    db = build_dashboard(df, item["profile"])
    metas = metas_disponibles(df, schema, "Valor venta", "Fecha", wb, "Consolidado", {})[0]
    return df, schema, db, metas, crudo


def test_motor_y_orden():
    from core import como_vamos as CV
    from core.ficha_persona import datos_ficha, datos_fichas
    df, schema, db, metas, _ = _consolidado()
    cv = CV.como_vamos(df, "Fecha", "Valor venta", metas, "Supervisor")
    nombre = cv["por_dim"].iloc[0]["nombre"]
    ficha = datos_ficha(df, schema, db, metas, "Supervisor", nombre, "Valor venta")
    fila = cv["por_dim"].loc[cv["por_dim"]["nombre"].eq(nombre)].iloc[0]
    check("cumplimiento, lo normal hoy y falta por día vienen de como_vamos",
          ficha["estado"]["cumplimiento"] == fila["cumplimiento"] and
          ficha["estado"]["lo_normal_hoy"] == fila["deberia"] and
          ficha["estado"]["por_dia"] == fila["por_dia"])
    check("el puesto se calcula contra todo el grupo", ficha["puesto"]["total"] == len(cv["por_dim"]))
    check("hay hasta seis meses completos y no aparece el mes actual",
          len(ficha["meses"]) <= 6 and all(x["mes"] < cv["corte"]["mes"] for x in ficha["meses"]))
    fichas = datos_fichas(df, schema, db, metas, "Supervisor", "Valor venta")
    check("el grupo queda ordenado del más atrasado al más adelantado",
          [x["estado"]["cumplimiento"] for x in fichas] ==
          sorted(x["estado"]["cumplimiento"] for x in fichas))
    check("ninguna ficha incluye sin cruce", all(x["encabezado"]["nombre"] != "(sin cruce)" for x in fichas))
    atrasada = next((x for x in fichas if x["estado"].get("por_dia") is not None), None)
    check("quien va atrás acuerda primero su meta diaria", bool(atrasada and atrasada["acordar"] and
          atrasada["acordar"][0]["tipo"] == "meta"))


def test_clientes_brechas_y_compromisos():
    from core import ficha_persona
    from core.compromisos import nuevo
    from brechas_datos import datos_sembrados
    from clientes_datos import ventas
    df, verdad = ventas()
    schema = {"dates": ["Fecha"], "categorical": ["Cliente", "Asesor", "Región", "Producto"],
              "ids": [], "metrics": ["Valor"], "numeric": ["Valor"]}
    ficha = ficha_persona.datos_ficha(df, schema, {}, None, "Asesor", "Asesor 4", "Valor")
    dormido = "Cliente 003"
    check("el dormido de mayor valor queda en la lista y en acuerdos",
          any(c["cliente"] == dormido for c in ficha["clientes"]) and
          any(dormido in a["texto"] for a in ficha["acordar"]))
    bdf, bschema = datos_sembrados()
    brecha = ficha_persona.datos_ficha(bdf, bschema, {}, None, "Nombre asesor", "Ana Gómez", "Ventas")
    check("Ana ve Producto B y Nora como quien enseña",
          any(x["producto"] == "Producto B" and x["quien_ensena"] == "Nora Vega"
              for x in brecha["brechas"]))
    compromiso = {"tipo": "libre", "objetivo": "Asesor 2", "responsable": "Asesor 2",
                  "que": "Revisar cartera", "creado": "2026-02-18", "vence": "2027-12-31",
                  "base": {}, "cerrado_a_mano": False}
    con_compromiso = ficha_persona.datos_ficha(df, schema, {}, None, "Asesor", "Asesor 2", "Valor",
                                               [compromiso])
    check("el compromiso aparece con su evaluación", con_compromiso["compromisos"] and
          con_compromiso["compromisos"][0]["estado"] == "en_curso")


def test_pdf():
    from ui.report_pdf import build_pdf_fichas
    import re
    fichas = [{"encabezado": {"nombre": f"Persona {i}", "dimension": "Asesor", "corte": "al 18 de noviembre de 2026"},
               "estado": {}, "puesto": {"texto": f"{i} de 3"}, "meses": [], "clientes": [], "brechas": [],
               "compromisos": [], "acordar": [], "con_meta": False} for i in range(1, 4)]
    pdf = build_pdf_fichas(fichas, comprimir=False)
    paginas = len(re.findall(rb"/Type\s*/Page\b", pdf))
    check("el PDF tiene firma y exactamente una página por persona", pdf.startswith(b"%PDF") and paginas == 3)
    check("el PDF sin comprimir incluye los tres nombres",
          all(f"Persona {i}".encode("cp1252") in pdf for i in range(1, 4)))


def test_app_descargas():
    from streamlit.testing.v1 import AppTest
    codigo = ("import sys\n"
              f"sys.path.insert(0, {str(RAIZ / 'tests')!r})\n"
              "import streamlit as st\n"
              "from consola_test import _unidos\n"
              "st.session_state.workbook = _unidos()[0]\n"
              "st.session_state.app_started = True\n"
              "st.session_state.analysis_mode = 'completo'\n"
              f"exec(open({str(RAIZ / 'app.py')!r}, encoding='utf-8').read())\n")
    at = AppTest.from_string(codigo, default_timeout=240).run()
    check("la app carga para revisar las descargas", not at.exception)
    at.button(key="top_exportar").click().run()
    check("Exportar ofrece preparar las fichas",
          any(b.key == "exp_btn_fichas__preparar" for b in at.button))
    at.button(key="nav_sec_equipo").click().run()
    at.button(key="nav_btn_seguimiento_de_un_caso").click().run()
    check("el caso ofrece descargar su ficha",
          any(b.key == "caso_ficha_pdf" for b in at.download_button))


def main():
    test_motor_y_orden()
    test_clientes_brechas_y_compromisos()
    test_pdf()
    test_app_descargas()


if __name__ == "__main__":
    main()
