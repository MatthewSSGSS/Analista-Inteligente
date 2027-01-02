"""Los informes descargados siguen el «Color del panel» (⚙️ Ajustes).

Antes el panel podía estar en rojo y el HTML, el interactivo, la presentación, los PDF y el Excel seguían
saliendo en el índigo de siempre. Lo que se protege:

- `preparar_y_descargar` arma cada archivo dentro de `colores.informe_en_color(color_elegido())` y el color va
  en la firma: lo preparado en índigo deja de servir cuando el panel pasa a rojo;
- con un color elegido, la marca de cada informe (CSS, JS, acentos y series de PowerPoint/Excel, el índigo de
  los PDF) toma ese color y el índigo desaparece;
- sin color elegido todo queda igual (índigo);
- el semáforo (verde, ámbar, rojo) no cambia y los DATOS del interactivo no se tocan;
- el reemplazo es de una sola pasada: con «🍇 Morado» (#7c3aed, que también es un tono de la marca) el color
  elegido no se vuelve a oscurecer.

PYTHONPATH=".;tests" python tests/color_informes_test.py
"""
from __future__ import annotations

import io
import re
import sys
import zipfile

from ui.components import colores as C
from ui.styles import theme as T

ROJO = C.PALETAS["🔴 Rojo"].lower()        # #dc2626
MORADO = C.PALETAS["🍇 Morado"].lower()    # #7c3aed


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print("OK  ", label)


def _panel():
    from consola_test import _unidos
    from core.dashboard_engine import build_dashboard
    wb, _crudo = _unidos()
    item = wb["sheets"]["Consolidado"]
    df, perfil = item["processed"], item["profile"]
    return df, perfil["schema"], build_dashboard(df, perfil), wb


def test_ayudantes():
    check("sin color elegido, tono no cambia", C.tono("4F46E5") == "4F46E5" and C.tono("#4f46e5") == "#4f46e5")
    with C.informe_en_color(ROJO):
        check("con rojo, la marca pasa a rojo (mismo formato)",
              C.tono("4F46E5") == "DC2626" and C.tono("#4f46e5") == "#dc2626")
        check("el verde del semáforo no cambia", C.tono("0F7A4E") == "0F7A4E" and C.tono("#15803D") == "#15803D")
        texto = 'stroke="#4F46E5" data=[79,70,229] fill="#22c55e"'
        t = C.tenir_hex(texto)
        check("tenir_hex cambia el hex de la marca", 'stroke="#DC2626"' in t)
        check("tenir_hex no toca números de datos ni el semáforo", "[79,70,229]" in t and "#22c55e" in t)
        check("el verde azulado del territorial también sigue el color", C.tenir_hex("#0f8a85") == ROJO)
    check("al salir del bloque vuelve el índigo", C.color_informe() is None and C.tono("4F46E5") == "4F46E5")


def test_una_sola_pasada():
    css = ":root{--brand:#4f46e5;--violeta:#7c3aed}"
    t = T.tenir(css, MORADO)
    check("con Morado, la marca queda en el morado elegido (no oscurecido)", f"--brand:{MORADO}" in t)


def test_interactivo():
    from ui.interactive_report import build_interactive_html_report
    df, schema, dashboard, _wb = _panel()
    normal = build_interactive_html_report(df, schema, "prueba.xlsx", "Consolidado", dashboard=dashboard)
    with C.informe_en_color(ROJO):
        rojo = build_interactive_html_report(df, schema, "prueba.xlsx", "Consolidado", dashboard=dashboard)
    check("sin color, el interactivo es índigo", "#4f46e5" in normal.lower())
    estilos = re.search(r"<style>(.*?)</style>", rojo, re.S).group(1)
    app = rojo.rsplit("<script>", 1)[1]
    check("con rojo, su CSS no trae índigo", "#4f46e5" not in estilos.lower() and "#3730a3" not in estilos.lower())
    check("y su JS tampoco", "#4f46e5" not in app.lower())
    check("el rojo elegido aparece en CSS y JS", ROJO in estilos.lower() and ROJO in app.lower())
    datos = lambda h: re.search(r"window\.__DATA=(.*?);</script>", h, re.S).group(1)
    check("los datos del interactivo no cambian", datos(normal) == datos(rojo))


def test_html():
    from ui.report_html import build_html_report
    df, schema, dashboard, _wb = _panel()
    with C.informe_en_color(ROJO):
        html = build_html_report(df, schema, dashboard, "prueba.xlsx", "Consolidado", "Sin filtros")
    estilos = "".join(re.findall(r"<style>(.*?)</style>", html, re.S))
    check("el informe HTML toma el rojo", f"--brand:{ROJO}" in estilos)
    check("y deja el índigo", "#4f46e5" not in estilos.lower())
    check("el semáforo del informe no cambia", "--pos:#0f8a5f" in estilos and "--neg:#be123c" in estilos)


def _xml_pptx(contenido: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(contenido)) as z:
        return "".join(z.read(n).decode("utf-8", "ignore") for n in z.namelist()
                       if n.startswith("ppt/slides/") or n.startswith("ppt/charts/"))


def test_pptx():
    from ui.report_pptx import build_pptx_report
    df, schema, dashboard, wb = _panel()
    normal = _xml_pptx(build_pptx_report(df, schema, dashboard, "prueba.xlsx", "Consolidado", "Sin filtros",
                                         workbook=wb, filtros={}, estilo="ejecutivo"))
    with C.informe_en_color(ROJO):
        rojo = _xml_pptx(build_pptx_report(df, schema, dashboard, "prueba.xlsx", "Consolidado", "Sin filtros",
                                           workbook=wb, filtros={}, estilo="ejecutivo"))
    check("sin color, la presentación lleva el índigo", "4F46E5" in normal)
    check("con rojo, el índigo y el azul de la serie desaparecen", "4F46E5" not in rojo and "2A78D6" not in rojo)
    check("y aparece el rojo", "DC2626" in rojo)
    check("el verde del semáforo se mantiene", ("0F7A4E" in normal) == ("0F7A4E" in rojo))


def test_pdf():
    from core.informe_semanal import datos_informe
    from core.resumen_dia import metas_disponibles
    from ui.report_pdf import build_pdf_semanal
    df, schema, dashboard, wb = _panel()
    metas, _o, _a = metas_disponibles(df, schema, "Valor venta", "Fecha", wb, "Consolidado", {})
    datos = datos_informe(df, schema, dashboard, metas, "Valor venta", wb, "Consolidado", {})
    indigo = b".309804 .27451 .898039"
    normal = build_pdf_semanal(datos, comprimir=False)
    with C.informe_en_color(ROJO):
        rojo = build_pdf_semanal(datos, comprimir=False)
    check("sin color, el PDF usa el índigo", indigo in normal)
    check("con rojo, el índigo desaparece del PDF", indigo not in rojo)
    check("y aparece el rojo", b".862745 .14902 .14902" in rojo)


def test_excel():
    from ui.report_excel import build_excel_report
    df, schema, dashboard, wb = _panel()
    with C.informe_en_color(ROJO):
        contenido = build_excel_report(df, schema, dashboard, "prueba.xlsx", "Consolidado", "Sin filtros")
    with zipfile.ZipFile(io.BytesIO(contenido)) as z:
        xml = "".join(z.read(n).decode("utf-8", "ignore") for n in z.namelist() if n.endswith(".xml"))
    check("el Excel deja el índigo", "4F46E5" not in xml)
    check("y lleva el rojo elegido", "DC2626" in xml)


def test_preparar_sigue_el_color():
    from streamlit.testing.v1 import AppTest

    def app():
        import streamlit as st
        from ui.components import colores
        from ui.components.descarga import preparar_y_descargar
        preparar_y_descargar("prueba", ("misma", "firma"), lambda: (colores.color_informe() or "indigo").encode(),
                             "x.txt", "text/plain", preparar="Preparar", descargar="Descargar", ayuda="")
        st.write(st.session_state.get("_preparado__prueba", {}).get("datos"))

    at = AppTest.from_function(app)
    at.session_state[C.CLAVE_ESTADO] = "🔴 Rojo"
    at.run()
    at.button(key="prueba__preparar").click().run()
    check("el archivo se arma en el color del panel",
          at.session_state["_preparado__prueba"]["datos"].lower() == ROJO.encode())
    check("y queda listo para descargar", len(at.get("download_button")) == 1)
    at.session_state[C.CLAVE_ESTADO] = "🔵 Azul"
    at.run()
    check("si cambia el color, lo preparado deja de servir", len(at.get("download_button")) == 0
          and at.button(key="prueba__preparar") is not None)


def main():
    test_ayudantes()
    test_una_sola_pasada()
    test_interactivo()
    test_html()
    test_pptx()
    test_pdf()
    test_excel()
    test_preparar_sigue_el_color()
    print("\nTodo OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
