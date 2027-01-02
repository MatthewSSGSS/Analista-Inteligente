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
        familia = next((r.font.name for r in parrafo.runs if r.font.name), "Calibri")
        lineas = 1
        while lineas < 60 and not cabe(parrafo.text, ancho, Pt(tam * 1.21 * lineas + 0.01), tam, True, familia=familia):
            lineas += 1
        usado += lineas * tam * 1.21
    if usado > alto / Pt(1) + 0.05:
        raise AssertionError(f"No cabe {marco.text} ({usado} puntos en {alto / Pt(1)})")


def comprobar(prs, nombre):
    titulos = []
    for n, s in enumerate(prs.slides):
        if n:
            titulos.append(s.shapes.title.text)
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


def generar(args, wb=None, estilo="ejecutivo", extension="completa"):
    errores = io.StringIO()
    with redirect_stderr(errores):
        datos = build_pptx_report(*args, workbook=wb, estilo=estilo, extension=extension)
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
    for seccion in ("Quién se movió", "Por qué cambió", "Hallazgos", "Finanzas", "Mes a mes"):
        check(seccion, obtener(prs, seccion))
    check("los avisos del mes no repiten los hallazgos", not any("ALERTAS" in texto(s).split("\n")[1:3] for s in prs.slides))
    from core.anio_vs_anio import comparar_tabla
    from core.contexto import metas_de
    from ui.report_estilo_excel import espanol
    df, schema = argumentos(libro(8000)["sheets"]["Ventas"], valor=True)[:2]
    metas, _ = metas_de(df, schema, "Valor")
    aa = comparar_tabla(df, schema, "Valor", metas)
    anual = obtener(prs, "Año contra año")
    check("titular del año igual al motor", anual.shapes.title.text == espanol(aa["titular"]))
    ch = max(graficos(anual), key=lambda g: len(g.series))     # el lado de cada gráfica cambia con el informe
    check("ejecución por mes igual al motor", list(ch.series[0].values) == [x["real"] for x in aa["meses"]])
    check("gráficos del año sin doble eje", all(len(g._chartSpace.xpath(".//c:valAx")) == 1
                                               for g in graficos(anual)))
    ranking = obtener(prs, "Cómo va cada uno")
    grafico = graficos(ranking)[0]
    check("ordenado por cumplimiento", "Supervisor 00" in ranking.shapes.title.text
          and "81,9 %" in texto(ranking) and list(grafico.series[0].values) == sorted(grafico.series[0].values))
    check("marca de meta y marca del panel", "Meta propia" in [x.name for x in grafico.series]
          and "DC2626" in grafico._chartSpace.xml)
    dona, barras = sorted(graficos(obtener(prs, "Canales")), key=lambda g: not g._chartSpace.xpath(".//c:doughnutChart"))
    check("nombres en la leyenda y porcentajes en la dona", dona.has_legend and dona.plots[0].data_labels.show_percentage)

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
    disenos()


def disenos():
    """Cada diseño se ve distinto y dice lo mismo; el automático cambia con el informe, no con cada descarga."""
    from ui.report_diseno_pptx import elegir_estilo
    args = argumentos(libro(3000)["sheets"]["Ventas"], valor=True)
    vistos = {}
    for estilo in ("tecnologico", "ejecutivo", "editorial"):
        prs = generar(args, estilo=estilo)
        comprobar(prs, estilo)
        letra = {r.font.name for s in prs.slides for p in s.shapes.title.text_frame.paragraphs for r in p.runs}
        vistos[estilo] = ([s.shapes.title.text.replace("\u00a0", " ") for s in prs.slides], letra,
                          [(s.shapes.title.left, s.shapes.title.top) for s in prs.slides])
    titulos, letras, sitios = zip(*vistos.values())
    check("los tres diseños cuentan lo mismo", titulos[0] == titulos[1] == titulos[2])
    check("con letra propia y otra composición", len({frozenset(x) for x in letras}) == 3
          and len({tuple(x) for x in sitios}) == 3)
    check("dentro de un diseño no todas las láminas son iguales", all(len(set(x)) >= 3 for x in sitios))
    corta = generar(args, extension="corta")
    comprobar(corta, "corta")
    check("la corta trae lo esencial y cierra con decisiones", 5 <= len(corta.slides) <= 8
          and "DECISIONES PARA EL COMITÉ" in texto(corta.slides[-1]) and len(corta.slides) < len(titulos[0]))
    meses = [elegir_estilo("automatico", "Ventas|", mes) for mes in range(12)]
    check("automático: el mismo informe sale igual", meses == [elegir_estilo("automatico", "Ventas|", m) for m in range(12)])
    check("automático: nunca se ve como el del mes pasado", all(a != b for a, b in zip(meses, meses[1:])) and len(set(meses)) == 3)
    check("el diseño elegido se respeta", elegir_estilo("editorial", "x") == "editorial")


if __name__ == "__main__":
    main()
