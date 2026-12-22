"""La presentación usa cierres comparables y cuadros medidos a su tamaño de lectura."""
import io
import os
import re
from contextlib import redirect_stderr

from pptx import Presentation
from pptx.util import Pt

from excel_diseno_test import argumentos, check, escenarios
from rendimiento_datos import libro
from ui.components.colores import informe_en_color
from ui.report_estilo_pptx import cabe
from ui.report_pptx import build_pptx_report


def texto(lamina):
    return "\n".join(f.text for f in lamina.shapes if f.has_text_frame)


def obtener(prs, seccion):
    return next(s for s in prs.slides if seccion.upper() in texto(s))


def graficos(lamina):
    return [f.chart for f in lamina.shapes if f.has_chart]


def revisar_caja(marco, ancho, alto):
    ancho -= marco.margin_left + marco.margin_right
    alto -= marco.margin_top + marco.margin_bottom
    usado = 0
    for parrafo in marco.paragraphs:
        tam = max((r.font.size.pt for r in parrafo.runs), default=9)
        lineas = 1
        while lineas < 60 and not cabe(parrafo.text, ancho, Pt(tam * 1.21 * lineas + 0.01), tam, True):
            lineas += 1
        usado += lineas * tam * 1.21
    if usado > alto / Pt(1) + 0.05:
        raise AssertionError(f"No cabe {marco.text} ({usado} puntos en {alto / Pt(1)})")


def comprobar(prs, nombre):
    titulos = []
    for n, s in enumerate(prs.slides):
        if n:
            titulos.append(s.shapes[2].text)
        assert s.notes_slide.notes_text_frame.text.strip()
        assert not re.search(r"\d\.\d+(?:\s*%|M|K)|\d%", texto(s)), texto(s)
        for f in s.shapes:
            assert f.left >= 0 and f.top >= 0 and f.left + f.width <= prs.slide_width + 2
            assert f.top + f.height <= prs.slide_height + 2
            if f.has_text_frame and f.text:
                revisar_caja(f.text_frame, f.width, f.height)
            if f.has_table:
                for fila in f.table.rows:
                    for celda, col in zip(fila.cells, f.table.columns):
                        revisar_caja(celda.text_frame, col.width, fila.height)
            if f.has_chart:
                assert f._element.xpath("./p:nvGraphicFramePr/p:cNvPr/@descr")
    check(nombre + " · títulos distintos, notas, formato y cajas", len(prs.slides) >= 2
          and all(titulos) and len(set(titulos)) == len(titulos))


def generar(args, wb=None):
    errores = io.StringIO()
    with redirect_stderr(errores):
        datos = build_pptx_report(*args, workbook=wb)
    if "Traceback" in errores.getvalue():
        raise AssertionError(errores.getvalue()[-1600:])
    return Presentation(io.BytesIO(datos))


def main():
    os.environ["PPT_DEPURAR"] = "1"
    with informe_en_color("#dc2626"):
        prs = generar(argumentos(libro(8000)["sheets"]["Ventas"], valor=True))
    comprobar(prs, "Valor")
    check("tablero después de la portada", "RESUMEN EJECUTIVO" in texto(prs.slides[1]))
    check("color de tarjeta y semáforo independiente", "DC2626" in prs.slides[1]._element.xml
          and "0F7A4E" in prs.slides[1]._element.xml and "C8001F" in prs.slides[1]._element.xml)
    for seccion in ("Quién se movió", "Por qué cambió", "Hallazgos", "Finanzas", "Mes a mes", "Alertas"):
        check(seccion, obtener(prs, seccion))
    from core.anio_vs_anio import comparar_tabla
    from core.contexto import metas_de
    from ui.report_estilo_excel import espanol
    df, schema = argumentos(libro(8000)["sheets"]["Ventas"], valor=True)[:2]
    metas, _ = metas_de(df, schema, "Valor")
    aa = comparar_tabla(df, schema, "Valor", metas)
    anual = obtener(prs, "Año contra año")
    check("titular del año igual al motor", anual.shapes[2].text == espanol(aa["titular"]))
    ch = graficos(anual)[0]
    check("ejecución por mes igual al motor", list(ch.series[0].values) == [x["real"] for x in aa["meses"]])
    check("gráficos del año sin doble eje", all(len(g._chartSpace.xpath(".//c:valAx")) == 1
                                               for g in graficos(anual)))
    ranking = obtener(prs, "Cómo va cada uno")
    grafico = graficos(ranking)[0]
    check("ordenado por cumplimiento", "Supervisor 00" in ranking.shapes[2].text
          and "81,9 %" in texto(ranking) and list(grafico.series[0].values) == sorted(grafico.series[0].values))
    check("marca de meta y marca del panel", grafico.series[2].name == "Meta propia"
          and "DC2626" in grafico._chartSpace.xml)
    dona, barras = graficos(obtener(prs, "Canales"))
    etiquetas = dona.plots[0].data_labels
    check("nombres y porcentajes", etiquetas.show_category_name and etiquetas.show_percentage)

    def colores(ch):
        return {c.label: p.format.fill.fore_color.rgb for c, p in zip(ch.plots[0].categories, ch.series[0].points)}

    check("mismo elemento y mismo color", colores(dona) == colores(barras))
    cierre = obtener(prs, "Hacia dónde va")
    check("hasta tres estimaciones con rango", sum(v is not None for v in graficos(cierre)[0].series[1].values) <= 3
          and "282,3 M a 324,2 M" in texto(cierre))
    # Los avisos de calidad del dato (atípicos, identificadores) van al anexo, nunca al plan comercial; y una cifra
    # (ventas) con montos repetidos no es un «identificador repetido».
    check("calidad aparte", "atípicos" not in texto(obtener(prs, "Plan de acción"))
          and "atípicos" in texto(obtener(prs, "Calidad del dato"))
          and "Identificador repetido" not in " ".join(texto(s) for s in prs.slides))
    check("decisiones al cierre", "DECISIONES PARA EL COMITÉ" in texto(prs.slides[-1])
          and sum(1 for sh in prs.slides[-1].shapes if sh.has_text_frame
                  and sh.text_frame.text.startswith(("Responsable de", "Responsable propuesto"))) == 3
          and "Responsable de Región 4" in texto(prs.slides[-1]))
    for nombre, args, wb in escenarios():
        prs = generar(args, wb)
        comprobar(prs, nombre)
        if nombre == "externas":
            check("meta externa", "meta" in texto(obtener(prs, "Cómo va cada uno")).lower())
        elif nombre == "sin meta":
            check("historia propia", "frente a" in texto(obtener(prs, "Cómo va cada uno")))


if __name__ == "__main__":
    main()
