"""Medición tipográfica y accesibilidad de las láminas de comité."""
from functools import lru_cache

from PIL import ImageFont
from pptx.util import Pt

from core.idioma import t as traducir
from ui.report_estilo_excel import espanol


@lru_cache(maxsize=2)
def _fuente(negrita):
    for nombre in (("calibrib.ttf", "DejaVuSans-Bold.ttf") if negrita else ("calibri.ttf", "DejaVuSans.ttf")):
        try:
            return ImageFont.truetype(nombre, 100)
        except OSError:
            continue
    return None


@lru_cache(maxsize=8192)
def _ancho(palabra, negrita):
    fuente = _fuente(negrita)
    return fuente.getlength(palabra) / 100 if fuente else len(palabra) * 0.64


def cabe(texto, ancho, alto, tam, negrita):
    """Cuenta líneas por palabras, con reserva para la sustitución de fuentes de Office."""
    limite = ancho / Pt(1) * 0.96
    lineas = 0
    for parrafo in texto.split("\n"):
        usado = 0
        lineas += 1
        for palabra in parrafo.split():
            largo = _ancho(palabra, negrita) * tam
            if largo > limite:
                return False
            if usado and usado + largo > limite:
                lineas += 1
                usado = 0
            usado += largo + tam * 0.25
    return lineas * tam * 1.21 <= alto / Pt(1)


def ajustar(marco, ancho, alto):
    """Mantiene los énfasis y la lectura completa en notas si hace falta abreviar."""
    ancho -= marco.margin_left + marco.margin_right
    alto -= marco.margin_top + marco.margin_bottom
    for p in marco.paragraphs:
        p.space_before = p.space_after = Pt(0)
        for r in p.runs:
            r.font.name = "Calibri"
    while True:
        total = 0
        for p in marco.paragraphs:
            tam = max((r.font.size.pt for r in p.runs), default=9)
            lineas = 1
            while lineas < 60 and not cabe(p.text, ancho, Pt(tam * lineas * 1.21 + 0.01), tam, True):
                lineas += 1
            total += lineas * tam * 1.21
        if total <= alto / Pt(1):
            return
        grandes = [r for p in marco.paragraphs for r in p.runs if r.font.size.pt > 10]
        if not grandes:
            break
        for r in grandes:
            r.font.size = Pt(max(10, r.font.size.pt - 1))
    texto = " ".join(marco.text.split())
    while texto and not cabe(texto + "…", ancho, alto, 10, True):
        texto = texto.rsplit(" ", 1)[0] if " " in texto else texto[:-1]
    primero = marco.paragraphs[0].runs[0]
    color, negrita = primero.font.color.rgb, primero.font.bold
    marco.clear()
    r = marco.paragraphs[0].add_run()
    r.text = texto + "…"
    r.font.name, r.font.size, r.font.bold, r.font.color.rgb = "Calibri", Pt(10), negrita, color


def narrar(lamina, *frases):
    notas = lamina.notes_slide.notes_text_frame
    for frase in frases:
        if frase:
            notas.add_paragraph().text = espanol(frase)


def terminar(lamina, cifra):
    """Los gráficos describen la serie y sus valores aun con lector de pantalla."""
    for forma in lamina.shapes:
        if forma.has_chart:
            grafico = forma.chart
            categorias = [str(c.label) for c in grafico.plots[0].categories]
            series = []
            for serie in grafico.series:
                if serie.name in {traducir(x) for x in ("Distancia", "Meta propia", "Excedente")}:
                    continue        # piezas de dibujo de la marca de meta, no datos
                pct = serie.name in {traducir(x) for x in ("Cambio", "Margen", "Parte del total", "Cumplimiento")}
                if serie.name == traducir("Δ pp"):
                    datos = [f"{nombre} {cifra(valor / 100, pct=True, signo=True).replace(' %', ' pp').replace('%', ' pts')}"
                             for nombre, valor in zip(categorias, serie.values) if valor is not None]
                else:
                    datos = [f"{nombre} {cifra(valor, pct=pct)}"
                             for nombre, valor in zip(categorias, serie.values) if valor is not None]
                series.append(f"{serie.name}. " + ", ".join(datos))
            descripcion = ". ".join(series)
            forma._element.xpath("./p:nvGraphicFramePr/p:cNvPr")[0].set("descr", descripcion)
            narrar(lamina, descripcion)
        elif forma.has_table:
            tabla = forma.table
            for fila in tabla.rows:
                narrar(lamina, " · ".join(c.text for c in fila.cells))
                for celda, columna in zip(fila.cells, tabla.columns):
                    ajustar(celda.text_frame, columna.width, fila.height)
        elif forma.has_text_frame and forma.text:
            ajustar(forma.text_frame, forma.width, forma.height)
