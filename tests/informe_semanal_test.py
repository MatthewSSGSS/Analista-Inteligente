"""Datos y PDF del informe ejecutivo de una página para el comité."""
from __future__ import annotations

import re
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


def _panel_unido():
    from consola_test import _unidos
    from core.dashboard_engine import build_dashboard
    from core.resumen_dia import metas_disponibles

    wb, crudo = _unidos()
    item = wb["sheets"]["Consolidado"]
    df, perfil = item["processed"], item["profile"]
    schema = perfil["schema"]
    dashboard = build_dashboard(df, perfil)
    metas, _origen, _aviso = metas_disponibles(df, schema, "Valor venta", "Fecha", wb, "Consolidado", {})
    return df, schema, dashboard, metas, wb, crudo


def test_datos_del_panel():
    from core.informe_semanal import datos_informe
    from core.resumen_dia import resumen_del_dia

    df, schema, dashboard, metas, wb, _crudo = _panel_unido()
    informe = datos_informe(df, schema, dashboard, metas, "Valor venta", wb, "Consolidado", {})
    resumen = resumen_del_dia(df, schema, dashboard, metas, "Valor venta")
    check("el titular coincide con el Tablero", informe["conclusion"]["titular"] == resumen["titular"])
    check("el medidor reutiliza el anillo", informe["medidor"] == resumen["anillo"])
    filas = informe["equipo"]["filas"]
    check("el grupo informa su tamaño completo", informe["equipo"]["n"] == resumen["bloques"]["por_dim"]["n"])
    check("ningún integrante se pierde con un grupo pequeño",
          len(filas) == informe["equipo"]["n"] if informe["equipo"]["n"] <= 12 else len(filas) == 12)
    check("sin cruce no figura como actor", all(f["nombre"] != "(sin cruce)" for f in filas))
    representacion = repr(informe)
    check("la salida no contiene faltantes como texto",
          "<NA>" not in representacion and "nan" not in representacion.lower())
    check("sin fecha devuelve None", datos_informe(df.drop(columns=["Fecha"]),
          {**schema, "dates": []}, dashboard, metas, "Valor venta") is None)


def test_pdf():
    from core.informe_semanal import datos_informe
    from ui.report_pdf import build_pdf_semanal

    df, schema, dashboard, metas, wb, _crudo = _panel_unido()
    informe = datos_informe(df, schema, dashboard, metas, "Valor venta", wb, "Consolidado", {})
    pdf = build_pdf_semanal(informe, comprimir=False)
    paginas = len(re.findall(rb"/Type\s*/Page\b", pdf))
    check("el PDF comienza con su firma", pdf.startswith(b"%PDF"))
    check("el PDF tiene una o dos páginas", paginas in (1, 2))
    titular = informe["conclusion"]["titular"].replace("≈", "~").replace("»", '"').replace("«", '"')
    # Los literales PDF de Helvetica usan WinAnsi y escapan algunos paréntesis.
    esperado = titular.encode("cp1252", errors="replace")
    check("el inicio del titular aparece como texto en el PDF sin comprimir", esperado[:25] in pdf)


def test_bloque_clientes():
    from core.informe_semanal import datos_informe
    from core.profile import profile_sheet
    from clientes_datos import ventas
    from core.dashboard_engine import build_dashboard

    df, _verdad = ventas()
    perfil = profile_sheet(df)
    schema = perfil["profile"]["schema"]
    informe = datos_informe(df, schema, build_dashboard(df, perfil["profile"]))
    from ui.report_pdf import build_pdf_semanal
    pdf = build_pdf_semanal(informe, comprimir=False)
    check("la lectura de clientes y las llamadas aparecen en los datos", informe["clientes"] is not None
          and informe["clientes"]["titular"] and informe["clientes"]["llamar"])
    check("el bloque de clientes aparece en el PDF", b"Clientes por llamar" in pdf)


def test_exportacion_ofrece_pdf():
    from streamlit.testing.v1 import AppTest
    from consola_test import _APP

    codigo = _APP.format(tests=str(RAIZ / "tests"), app=str(RAIZ / "app.py"))
    at = AppTest.from_string(codigo, default_timeout=240)
    at.run()
    check("Exportar abre sin errores", not at.exception)
    at.button(key="top_exportar").click().run()
    check("Exportar ofrece preparar el informe semanal", not at.exception
          and any(b.key == "exp_btn_semana__preparar" for b in at.button))


def main():
    test_datos_del_panel()
    test_pdf()
    test_bloque_clientes()
    test_exportacion_ofrece_pdf()
    print("\nInforme semanal: test completado sin errores.")


if __name__ == "__main__":
    main()
