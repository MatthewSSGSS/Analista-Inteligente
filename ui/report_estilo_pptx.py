"""Medición tipográfica y accesibilidad de las láminas de comité."""
from functools import lru_cache

from PIL import ImageFont
from pptx.util import Pt

from core.idioma import t as traducir
from ui.report_estilo_excel import espanol


_ARCHIVOS = {"Calibri": ("calibri.ttf", "calibrib.ttf"), "Georgia": ("georgia.ttf", "georgiab.ttf"),
             "Century Gothic": ("GOTHIC.TTF", "GOTHICB.TTF")}


@lru_cache(maxsize=8)
def _fuente(negrita, familia="Calibri"):
    for nombre in (_ARCHIVOS.get(familia, _ARCHIVOS["Calibri"])[bool(negrita)], "DejaVuSans-Bold.ttf" if negrita else "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(nombre, 100)
        except OSError:
            continue
    return None


@lru_cache(maxsize=8192)
def _ancho(palabra, negrita, familia="Calibri"):
    fuente = _fuente(negrita, familia)
    return fuente.getlength(palabra) / 100 if fuente else len(palabra) * 0.64


def cabe(texto, ancho, alto, tam, negrita, familia="Calibri"):
    """Cuenta líneas por palabras, con reserva para la sustitución de fuentes de Office."""
    limite = ancho / Pt(1) * 0.96
    lineas = 0
    for parrafo in texto.split("\n"):
        usado = 0
        lineas += 1
        for palabra in parrafo.replace("\u2011", "-").split(" "):
            largo = _ancho(palabra, negrita, familia) * tam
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
            r.font.name = r.font.name or "Calibri"
    familia = next((r.font.name for p in marco.paragraphs for r in p.runs), "Calibri")
    while True:
        total = 0
        for p in marco.paragraphs:
            tam = max((r.font.size.pt for r in p.runs), default=9)
            lineas = 1
            while lineas < 60 and not cabe(p.text, ancho, Pt(tam * lineas * 1.21 + 0.01), tam, True, familia):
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
    while texto and not cabe(texto + "…", ancho, alto, 10, True, familia):
        texto = texto.rsplit(" ", 1)[0] if " " in texto else texto[:-1]
    primero = marco.paragraphs[0].runs[0]
    color, negrita = primero.font.color.rgb, primero.font.bold
    marco.clear()
    r = marco.paragraphs[0].add_run()
    r.text = texto + "…"
    r.font.name, r.font.size, r.font.bold, r.font.color.rgb = familia, Pt(10), negrita, color


def narrar(lamina, *frases):
    notas = lamina.notes_slide.notes_text_frame
    for frase in frases:
        if frase:
            notas.add_paragraph().text = espanol(frase)


def terminar(lamina, cifra):
    """Los gráficos describen la serie y sus valores aun con lector de pantalla."""
    for forma in lamina.shapes:
        if forma.has_chart:
            nodo = forma._element.xpath("./p:nvGraphicFramePr/p:cNvPr")[0]
            if nodo.get("descr"):       # el medidor ya dice lo suyo: sus tramos son dibujo, no datos
                narrar(lamina, nodo.get("descr"))
                continue
            grafico = forma.chart
            categorias = [str(c.label) for c in grafico.plots[0].categories]
            series = []
            for serie in grafico.series:
                if serie.name in {traducir(x) for x in ("Distancia", "Meta propia", "Excedente", "Base")}:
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
            nodo.set("descr", descripcion)
            narrar(lamina, descripcion)
        elif forma.has_table:
            tabla = forma.table
            for fila in tabla.rows:
                narrar(lamina, " · ".join(c.text for c in fila.cells))
                for celda, columna in zip(fila.cells, tabla.columns):
                    ajustar(celda.text_frame, columna.width, fila.height)
        elif forma.has_text_frame and forma.text:
            ajustar(forma.text_frame, forma.width, forma.height)
