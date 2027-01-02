"""El diseño de la presentación: estilos, marcos y piezas. El contenido de cada lámina está en `ui/report_pptx.py`.

Antes las veinte láminas eran la misma plantilla (título arriba, franja a la izquierda, tarjetas grises). Ahora hay tres
ESTILOS que cambian fondo, letra, tarjetas y composición, y varios MARCOS (título arriba, título en un costado, lámina de
impacto). Una lámina no fija posiciones: pide su `area` y reparte ahí su gráfico y su apoyo (`componer`), así la misma
lectura se arma distinto según el estilo y nunca queda media lámina vacía.

Los colores se escriben con los nombres de siempre (TINTA, PANEL, BUENO…) y al guardar se cambian por los del estilo
(`recolorear`): en el oscuro el texto pasa a claro y el semáforo se aclara para que se lea. El fondo es una imagen (no
se selecciona al editar) y sigue el «Color del panel»; los gráficos son nativos de PowerPoint.
"""
from __future__ import annotations

import io
import re
import zlib
from contextvars import ContextVar
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls, qn
from pptx.util import Inches, Pt

from core.idioma import t as traducir
from ui.components.colores import tono as _en_color
from ui.report_estilo_excel import espanol
from ui.report_estilo_pptx import narrar

TINTA, MUTED, LINEA, PANEL, BLANCO = "131826", "5B6473", "D8DCE6", "F1F3F7", "FFFFFF"
SERIE, GRIS, ACENTO = "4F46E5", "9AA4B2", "4F46E5"
REJILLA, PISTA, CABEZA = "E8EBF1", "E7EBF3", "1B2238"
BUENO, MEDIO, MALO, AMBAR = "0F7A4E", "B7791F", "C8001F", "D9A21B"
FONDO_BUENO, FONDO_MEDIO, FONDO_MALO = "E7F7EF", "FDF2E2", "FDEAEE"
CIAN = "22D3EE"                       # solo luz del estilo tecnológico, nunca un estado
ANCHO, ALTO = Inches(13.333), Inches(7.5)
MARGEN = 0.6

_OSCURO_TEXTO = {TINTA: "F4F6FF", MUTED: "B4BEDA", GRIS: "8D99BC", BUENO: "3DD68C", MEDIO: "F5B83D", MALO: "FF7A8E"}
_OSCURO_RELLENO = {TINTA: "F4F6FF", PANEL: "161E3A", LINEA: "2C3760", REJILLA: "232D4E", PISTA: "26315A", CABEZA: "26315A",
                   GRIS: "7F8CB0", BUENO: "22B573", MEDIO: "E0A030", MALO: "F0465F", AMBAR: "F0B429",
                   FONDO_BUENO: "10342C", FONDO_MEDIO: "3A2D10", FONDO_MALO: "431A2A", BLANCO: "0B1020", "E8E7FB": "2A3470"}
_PAPEL = {PANEL: "F0EADF", LINEA: "D6CDBD", REJILLA: "E6DFD2", PISTA: "E4DCCD", "E8E7FB": "E4DCCD", BLANCO: "FAF7F1", CABEZA: "2A2620"}

_ESTILO = {
    "tecnologico": {"titulo": "Century Gothic", "oscuro": True, "marcos": {
        "cifras": "lado", "porque": "lado_der", "calidad": "lado", "causa": "lado", "anual": "impacto", "decisiones": "impacto"}},
    "ejecutivo": {"titulo": "Calibri", "oscuro": False, "marcos": {
        "cada_uno": "lado", "proyeccion": "lado_der", "calidad": "lado", "causa": "lado", "anual": "impacto", "decisiones": "impacto"}},
    "editorial": {"titulo": "Georgia", "oscuro": False, "marcos": {
        "mes": "lado", "cada_uno": "lado_der", "porque": "lado", "hallazgos": "lado_der", "calidad": "lado", "causa": "lado",
        "anual": "impacto", "decisiones": "impacto"}},
}
# La historia que cuenta el informe, en orden: cada lámina dice en qué parte va.
CAPITULOS = ("¿Cómo vamos?", "¿Quién?", "¿Por qué?", "¿Qué sigue?")  # idioma: no
_CAPITULO = {"resumen": 0, "mes": 0, "cifras": 0, "anio": 0, "anual": 3, "grupos": 1, "cada_uno": 1, "canales": 1, "movio": 1,
             "porque": 2, "causa": 2, "hallazgos": 2, "finanzas": 2, "mes_a_mes": 2, "alertas": 2, "proyeccion": 3, "plan": 3,
             "calidad": 3, "decisiones": 3}
_en_curso: ContextVar[str] = ContextVar("estilo_pptx", default="ejecutivo")


def elegir_estilo(estilo: str | None, semilla: str, turno: int = 0) -> str:
    """«automatico» reparte los estilos según la hoja y los filtros (`semilla`) y avanza uno por mes (`turno`): el informe
    de este mes nunca se ve como el del mes pasado, pero el mismo informe sale siempre igual."""
    if estilo in _ESTILO:
        return estilo
    return tuple(_ESTILO)[(zlib.crc32(semilla.encode("utf-8")) + turno) % len(_ESTILO)]


def rgb(h: str) -> RGBColor:
    return RGBColor.from_string(h)


# ── Fondos ────────────────────────────────────────────────────────────────
def _v(h: str) -> np.ndarray:
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=float)


@lru_cache(maxsize=48)
def _fondo(estilo: str, marco: str, acento: str, hondo: str) -> bytes:
    """La imagen de fondo (JPEG de 1600 × 900): degradados, rejilla, órbitas o papel, con el color de la marca."""
    w, h = 1600, 900
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    a, b = _v(acento), _v(hondo)

    def luz(base, cx, cy, rx, ry, color, fuerza):
        d = np.clip(1 - np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2), 0, 1)[..., None] ** 1.6 * fuerza
        return base * (1 - d) + color * d

    def rejilla(base, color, fuerza, paso=50):
        m = ((xx % paso < 1) | (yy % paso < 1))[..., None] * fuerza
        return base * (1 - m) + color * m

    panel = int(w * 4.35 / 13.333)
    oscuro = estilo == "tecnologico" or marco == "impacto"
    if oscuro:
        t = (yy / h)[..., None]
        img = (_v("1A1713") if estilo == "editorial" else _v("0D1330")) * (1 - t) + (_v("0E0C0A") if estilo == "editorial" else _v("070B18")) * t
        fuerte = {"impacto": .62, "portada": .55}.get(marco, .34)
        img = luz(img, w * .92, h * .02, w * .62, h * .95, a, fuerte)
        if estilo != "editorial":
            img = luz(img, w * .02, h * 1.02, w * .42, h * .6, _v(CIAN), .16)
            img = rejilla(img, _v("94A3FF"), .055)
        if marco == "lado":
            m = (xx < panel)[..., None]
            img = np.where(m, img * .72 + a * .28 * (1 - .55 * t) + _v("0B1020") * .28 * .55 * t, img)
            img[:, panel:panel + 3] = _v(CIAN) * .75 + a * .25
    elif estilo == "editorial":
        img = np.broadcast_to(_v("FAF7F1"), (h, w, 3)).copy()
        if marco == "lado":
            img[:, :panel] = _v("F0EADF")
            img[:, panel:panel + 2] = a
        elif marco == "portada":
            img[:, int(w * .66):] = a
    else:
        img = np.broadcast_to(_v("FFFFFF"), (h, w, 3)).copy()
        if marco in {"lado", "portada"}:
            corte = panel if marco == "lado" else int(w * 8.55 / 13.333)
            t = np.clip(yy / h * .75 + xx / w * .45, 0, 1)[..., None]
            if marco == "lado":
                img = np.where((xx < corte)[..., None], b * (1 - t) + a * t, img)
            else:
                img = np.where((xx < corte)[..., None], _v(TINTA), b * (1 - t) + a * t)
                img = np.where((xx < corte)[..., None], luz(img, 0, h, w * .5, h * .9, a, .35), img)
        else:
            img = luz(img, w, 0, w * .5, h * .7, a, .09)
    imagen = Image.fromarray(np.clip(img, 0, 255).astype("uint8"))
    if marco in {"portada", "impacto"} and estilo != "editorial":
        imagen = _orbitas(imagen, .83 if marco == "portada" else .9, .5 if marco == "portada" else .34, acento, estilo == "tecnologico")
    salida = io.BytesIO()
    imagen.save(salida, "JPEG", quality=91, subsampling=0)
    return salida.getvalue()


def _orbitas(imagen: Image.Image, cx: float, cy: float, acento: str, brillo: bool) -> Image.Image:
    """Tres órbitas con su planeta: la marca de la app, muy suave."""
    k = 2
    capa = Image.new("RGBA", (imagen.width * k, imagen.height * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    x, y = cx * capa.width, cy * capa.height
    for i, (r, punto) in enumerate(((300, .12), (520, .58), (760, .36))):
        d.ellipse((x - r, y - r, x + r, y + r), outline=(255, 255, 255, 46 - i * 9), width=3)
        ang = punto * 2 * np.pi
        px, py, p = x + r * np.cos(ang), y + r * np.sin(ang), 15 - i * 3
        d.ellipse((px - p, py - p, px + p, py + p), fill=(34, 211, 238, 230) if brillo else (255, 255, 255, 150))
    return Image.alpha_composite(imagen.convert("RGBA"), capa.resize(imagen.size, Image.LANCZOS)).convert("RGB")


def poner_fondo(s, marco: str) -> None:
    espejo = marco == "lado_der"
    datos = _fondo(_en_curso.get(), "lado" if espejo else marco, _en_color(ACENTO), _en_color("3730A3"))
    if espejo:
        datos = _voltear(datos)
    _parte, rid = s.part.get_or_add_image_part(io.BytesIO(datos))
    cSld = s._element.cSld
    for viejo in cSld.findall(qn("p:bg")):
        cSld.remove(viejo)
    cSld.insert(0, parse_xml(f'<p:bg {nsdecls("p", "a", "r")}><p:bgPr><a:blipFill dpi="0" rotWithShape="1"><a:blip r:embed="{rid}"/><a:srcRect/>'
                             '<a:stretch><a:fillRect/></a:stretch></a:blipFill><a:effectLst/></p:bgPr></p:bg>'))


@lru_cache(maxsize=16)
def _voltear(datos: bytes) -> bytes:
    salida = io.BytesIO()
    Image.open(io.BytesIO(datos)).transpose(Image.FLIP_LEFT_RIGHT).save(salida, "JPEG", quality=91, subsampling=0)
    return salida.getvalue()


# ── Piezas ────────────────────────────────────────────────────────────────
def es_oscura(s) -> bool:
    return getattr(s.part, "_oscura", False)


def _escribir(tf, texto, tam, negrita, color, alinear, italica, fuente):
    lineas = texto if isinstance(texto, list) else [texto]
    for k, linea in enumerate(lineas):
        p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        p.alignment = alinear
        for parte, estilo in (linea if isinstance(linea, list) else [(linea, {})]):
            run = p.add_run()
            run.text = espanol(str(parte)) or "\u00a0"      # un renglón vacío de verdad volvería a los 18 puntos de Office
            f = run.font
            f.size, f.bold = Pt(estilo.get("tam", tam)), estilo.get("negrita", negrita)
            f.italic = estilo.get("italica", italica)
            f.name = estilo.get("fuente", fuente) or "Calibri"
            f.color.rgb = rgb(estilo.get("color", color))


def caja(s, x, y, w, h, texto="", tam=14, negrita=False, color=TINTA, alinear=PP_ALIGN.LEFT, vertical=MSO_ANCHOR.TOP,
         italica=False, fuente=None):
    """Texto en pulgadas. `texto`: una cadena, o renglones de partes (texto, {tam, negrita, color})."""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap, tf.auto_size = True, None
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = vertical
    _escribir(tf, texto, tam, negrita, color, alinear, italica, fuente)
    if tb.text_frame.text and tam > 9:
        narrar(s, tb.text_frame.text)
    return tb


def forma(s, x, y, w, h, relleno=PANEL, borde=None, redondeo=0.08, tipo=MSO_SHAPE.ROUNDED_RECTANGLE):
    f = s.shapes.add_shape(tipo, Inches(x), Inches(y), Inches(w), Inches(h))
    f.shadow.inherit = False
    if relleno:
        f.fill.solid()
        f.fill.fore_color.rgb = rgb(relleno)
    else:
        f.fill.background()
    if borde:
        f.line.color.rgb, f.line.width = rgb(borde), Pt(1)
    else:
        f.line.fill.background()
    if tipo == MSO_SHAPE.ROUNDED_RECTANGLE:
        f.adjustments[0] = min(0.5, redondeo * min(1.0, 1.3 / max(min(w, h), 0.1)))
    return f


def raya(s, x, y, w, h, color):
    return forma(s, x, y, w, h, color, tipo=MSO_SHAPE.RECTANGLE)


def panel(s, x, y, w, h, color=None):
    """El fondo de un bloque, como lo dibuja cada estilo: placa, placa con filo de luz o solo una raya arriba."""
    estilo = _en_curso.get()
    if estilo == "editorial" and not es_oscura(s):
        raya(s, x, y, w, 0.025, color or TINTA)
    elif es_oscura(s):
        forma(s, x, y, w, h, PANEL, LINEA, 0.07)
        raya(s, x + 0.14, y, min(0.9, w * .3), 0.035, color or _en_color(ACENTO))
    else:
        forma(s, x, y, w, h, PANEL)
        raya(s, x, y + 0.1, 0.06, h - 0.2, color or _en_color(ACENTO))


def pastilla(s, x, y, texto, color, fondo, ancho=1.05):
    f = forma(s, x, y, ancho, 0.3, fondo, redondeo=0.5)
    tf = f.text_frame
    tf.margin_left = tf.margin_right = Inches(0.04)
    tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    _escribir(tf, texto, 10, True, color, PP_ALIGN.CENTER, False, None)
    return f


def semaforo(tono):
    return {"bien": (BUENO, traducir("● Bien")), "mal": (MALO, traducir("● Mal")),
            "alerta": (MEDIO, traducir("● En riesgo"))}.get(tono, (_en_color(ACENTO), ""))


def cifra_caja(s, x, y, w, h, valor, etiqueta, nota="", tono=""):
    """Una cifra con su estado. El número crece con la caja."""
    color, estado = semaforo(tono)
    panel(s, x, y, w, h, color)
    limpio = _en_curso.get() == "editorial" and not es_oscura(s)
    dx = 0.0 if limpio else 0.2
    pie = "   ·   ".join(z for z in (estado, nota) if z)
    if h < 1.1:            # bajita: la nota va al lado de la cifra, no debajo
        caja(s, x + dx, y + 0.07, w - dx - 0.08, 0.26, etiqueta, 11.5, True, MUTED)
        caja(s, x + dx, y + 0.34, (w - dx) * .52, h - 0.38, valor, 21, True, color if tono else TINTA, fuente=_ESTILO[_en_curso.get()]["titulo"])
        if pie:
            caja(s, x + dx + (w - dx) * .52, y + 0.34, (w - dx) * .48 - 0.1, h - 0.38, pie, 11.5, True, color if tono else MUTED, PP_ALIGN.RIGHT, MSO_ANCHOR.MIDDLE)
        return
    grande = min(40, max(20, h * 19))
    alto_n = grande * 1.28 / 72
    arriba = y + max(0.08, (h - 0.27 - alto_n - 0.3) / 2)
    caja(s, x + dx, arriba, w - dx - 0.08, 0.27, etiqueta, 11.5, True, MUTED)
    caja(s, x + dx, arriba + 0.27, w - dx - 0.08, alto_n, valor, grande, True, color if tono else TINTA, fuente=_ESTILO[_en_curso.get()]["titulo"])
    if pie:
        caja(s, x + dx, arriba + 0.27 + alto_n, w - dx - 0.08, 0.27, pie, 11, True, color if tono else MUTED)


def tarjetas(s, x, y, w, h, lista, maximo=5):
    """Las cifras en fila o en columna, según la forma del espacio."""
    lista = lista[:maximo]
    if not lista:
        return
    n, hueco = len(lista), 0.18
    if w / n >= 1.5 and w > h * 1.25:
        paso = (w + hueco) / n
        for i, z in enumerate(lista):
            cifra_caja(s, x + i * paso, y, paso - hueco, min(h, 1.75), *z)
    else:
        alto = min(1.75, (h + hueco) / n - hueco)
        for i, z in enumerate(lista):
            cifra_caja(s, x, y + i * (alto + hueco), w, alto, *z)


def _md(texto: str, tam: float, color: str = MUTED, fuerte: str = TINTA) -> list:
    """«Llevamos **48 M** de…» → partes de una línea, la negrita en color fuerte."""
    partes = str(texto or "").split("**")
    return [(t, {"tam": tam, "color": fuerte if i % 2 else color, "negrita": bool(i % 2)}) for i, t in enumerate(partes) if t]


def que_dice(s, x, y, w, h, frases, titulo=None, tam=13):
    frases = [f for f in frases if f]
    if not frases:
        return
    panel(s, x, y, w, h)
    dx = 0.02 if _en_curso.get() == "editorial" and not es_oscura(s) else 0.24
    lineas = [[((titulo or traducir("Qué dice")).upper(), {"tam": 10.5, "negrita": True, "color": _en_color(ACENTO)})]]
    for f in frases:
        lineas += [[("", {"tam": 4})], _md(f, tam)]
    caja(s, x + dx, y + 0.13, w - dx - 0.14, h - 0.2, lineas, vertical=MSO_ANCHOR.TOP if h > 1.3 else MSO_ANCHOR.MIDDLE)


def medidor(s, x, y, w, valor, esperado, tono, texto, notas=()):
    """El velocímetro de la app, nativo: una dona partida a la mitad (se edita como cualquier gráfico). Color = estado;
    la marca es lo que toca a la fecha."""
    from pptx.chart.data import CategoryChartData
    from pptx.enum.chart import XL_CHART_TYPE
    tope, d = 1.2, 0.008
    v, n = max(0.0, min(valor, tope)), max(0.02, min(esperado, tope - 0.02))
    color, _ = semaforo(tono)
    if v < n - d:
        tramos = [(v, color), (n - d - v, PISTA), (2 * d, TINTA), (tope - n - d, PISTA)]
    else:
        tramos = [(n - d, color), (2 * d, TINTA), (max(v - n - d, 0), color), (tope - max(v, n + d), PISTA)]
    tramos.append((tope, None))
    cd = CategoryChartData()
    cd.categories = ["·" * (i + 1) for i in range(len(tramos))]
    cd.add_series(traducir("Avance de meta"), [round(t, 4) for t, _c in tramos])
    marco = s.shapes.add_chart(XL_CHART_TYPE.DOUGHNUT, Inches(x), Inches(y), Inches(w), Inches(w), cd)
    ch = marco.chart
    ch.has_title = ch.has_legend = False
    dona = ch._chartSpace.xpath(".//c:doughnutChart")[0]
    for etiqueta, valor_x in (("c:firstSliceAng", "270"), ("c:holeSize", "74")):
        nodo = dona.find(qn(etiqueta))
        if nodo is None:
            nodo = parse_xml(f'<{etiqueta} {nsdecls("c")} val="0"/>')
            dona.append(nodo)
        nodo.set("val", valor_x)
    for punto, (_t, c) in zip(ch.plots[0].series[0].points, tramos):
        punto.format.line.fill.background()
        if c:
            punto.format.fill.solid()
            punto.format.fill.fore_color.rgb = rgb(c)
        else:
            punto.format.fill.background()
    frase = ". ".join(z for z in (texto, *notas) if z)
    marco._element.xpath("./p:nvGraphicFramePr/p:cNvPr")[0].set("descr", traducir("Avance de meta") + ": " + espanol(frase))
    caja(s, x + w * .16, y + w * .29, w * .68, w * .2, texto, min(54, w * 12), True, color, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE,
         fuente=_ESTILO[_en_curso.get()]["titulo"])
    for i, nota in enumerate(z for z in notas if z):
        caja(s, x, y + w * .5 + 0.06 + i * 0.32, w, 0.32, nota, 14 if i == 0 else 12.5, i == 0, TINTA if i == 0 else MUTED, PP_ALIGN.CENTER)


# ── Recolorear al guardar ─────────────────────────────────────────────────
def recolorear(raiz, oscura: bool) -> None:
    """Cambia los colores de una lámina o de un gráfico por los del estilo. El mismo blanco es letra en un sitio y fondo
    en otro: se mira dónde está."""
    if oscura:
        acento = _en_color(ACENTO)
        texto = dict(_OSCURO_TEXTO, **{acento: _en_color("818CF8")})
        relleno = dict(_OSCURO_RELLENO, **{acento: _en_color("6366F1")})
    elif _en_curso.get() == "editorial":
        texto, relleno = {}, _PAPEL
    else:
        return
    letra = {qn("a:rPr"), qn("a:defRPr"), qn("a:endParaRPr")}
    for nodo in raiz.iter(qn("a:srgbClr")):
        es_letra = any(p.tag in letra for p in nodo.iterancestors())
        nuevo = (texto if es_letra else relleno).get(nodo.get("val"))
        if nuevo:
            nodo.set("val", nuevo)


# ── El mazo ───────────────────────────────────────────────────────────────
class Mazo:
    """La presentación: agrega láminas con su marco y deja en `area` (x, y, ancho, alto, en pulgadas) el espacio libre."""

    def __init__(self, pie: str, estilo: str = "ejecutivo", semilla: int = 0):
        from pptx import Presentation
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = ANCHO, ALTO
        self.pie, self.estilo, self.semilla = pie, estilo, semilla
        self.colores: dict[str, str] = {}
        self.personas = None      # nombres de personas del archivo: el «quién» de una acción (responsable)
        self.area = (MARGEN, 1.85, 12.13, 4.9)
        self.fuente = _ESTILO[estilo]["titulo"]
        _en_curso.set(estilo)

    def oscura(self, clave: str) -> bool:
        return _ESTILO[self.estilo]["oscuro"] or _ESTILO[self.estilo]["marcos"].get(clave) == "impacto"

    def nueva(self, marco: str):
        """Una lámina vacía con su fondo y su título (el de verdad: sirve para el esquema y el lector de pantalla)."""
        s = self.prs.slides.add_slide(self.prs.slide_layouts[5])
        s.part._oscura = _ESTILO[self.estilo]["oscuro"] or marco == "impacto"
        poner_fondo(s, marco)
        return s

    @staticmethod
    def _juntos(texto: str) -> str:
        """En un título angosto, «-45,1 M» y «95,9 %» no se parten en dos renglones."""
        return re.sub(r"(?<=\d) (?=(?:%|M|mil|pp|pts)\b|%)", "\u00a0", re.sub(r"(?<![\w])-(?=\d)", "\u2011", espanol(texto)))

    def titular(self, s, texto, x, y, w, h, tam, color=TINTA, vertical=MSO_ANCHOR.TOP):
        titulo = s.shapes.title
        titulo.left, titulo.top, titulo.width, titulo.height = Inches(x), Inches(y), Inches(w), Inches(h)
        tf = titulo.text_frame
        tf.word_wrap, tf.auto_size = True, MSO_AUTO_SIZE.NONE
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0.02)
        tf.vertical_anchor = vertical
        _escribir(tf, texto, tam, True, color, PP_ALIGN.LEFT, False, self.fuente)
        narrar(s, tf.text)
        return titulo

    def lamina(self, clave: str, titulo: str, ceja: str = "", subtitulo: str = "", heroe: tuple | None = None):
        """`heroe` = (valor, etiqueta, tono): el número grande que acompaña al título cuando va en el costado."""
        marco = _ESTILO[self.estilo]["marcos"].get(clave, "alto")
        s = self.nueva(marco)
        largo = len(titulo)
        if marco in {"lado", "lado_der"}:
            x0 = MARGEN - 0.08 if marco == "lado" else 13.333 - 4.35 + 0.35
            sobre_marca = self.estilo == "ejecutivo"
            fuerte, suave, marca = (BLANCO, "DCE3F5", "DCE3F5") if sobre_marca else (TINTA, MUTED, _en_color(ACENTO))
            self.titular(s, self._juntos(titulo), x0, 1.12, 3.5, 2.75 if heroe else 3.3, 28 if largo <= 60 else 24 if largo <= 90 else 20, fuerte)
            caja(s, x0, 0.66, 3.5, 0.34, ceja.upper(), 11, True, marca)
            raya(s, x0 + 0.02, 1.02, 0.7, 0.04, marca)
            caja(s, x0, 4.0 if heroe else 4.55, 3.5, 1.2 if heroe else 1.9, subtitulo, 13, False, suave)
            if heroe:
                valor, etiqueta, tono = heroe
                color, estado = semaforo(tono)
                caja(s, x0, 5.3, 3.5, 0.82, valor, 44, True, fuerte if sobre_marca or not tono else color, fuente=self.fuente)
                caja(s, x0, 6.12, 3.5, 0.55, "   ·   ".join(z for z in (estado, etiqueta) if z), 12.5, True, suave if sobre_marca or not tono else color)
            self.area = (4.8 if marco == "lado" else MARGEN, 0.66, 7.93, 6.1)
        else:
            tam = 28 if largo <= 52 else 24 if largo <= 66 else 21 if largo <= 80 else 18
            dx, editorial = 0.0, self.estilo == "editorial" and marco == "alto"
            if editorial:
                raya(s, MARGEN, 0.42, 12.13, 0.03, TINTA)
                tam += 2
            elif self.estilo == "ejecutivo" and marco == "alto":
                raya(s, MARGEN, 0.47, 0.08, 0.92, _en_color(ACENTO))
                dx = 0.24
            self.titular(s, titulo, MARGEN + dx, 0.76, 12.13 - dx, 0.66, tam)
            caja(s, MARGEN + dx, 0.46, 10.5, 0.3, ceja.upper(), 11, True, _en_color(ACENTO))
            if subtitulo:
                caja(s, MARGEN + dx, 1.42, 12.13 - dx, 0.36, subtitulo, 13, False, MUTED)
            self.area = (MARGEN, 2.0, 12.13, 4.75)
        self._pie(s, clave, marco)
        return s

    def _pie(self, s, clave, marco):
        x0 = self.area[0]
        actual = _CAPITULO.get(clave, 0)
        for i, _ in enumerate(CAPITULOS):
            raya(s, x0 + i * 0.46, 7.1, 0.4, 0.05, _en_color(ACENTO) if i == actual else LINEA)
        caja(s, x0 + 1.98, 6.98, 1.5, 0.28, traducir(CAPITULOS[actual]), 9, True, MUTED)
        ancho = self.area[2] - 4.5
        caja(s, x0 + 3.45, 6.98, ancho, 0.28, self.pie, 9, False, GRIS)
        caja(s, x0 + self.area[2] - 0.8, 6.98, 0.8, 0.28, str(len(self.prs.slides)), 9, True, GRIS, PP_ALIGN.RIGHT)

    def componer(self, grafico, apoyo=None, parte: float = 0.67, alto_apoyo: float = 1.3) -> None:
        """Reparte el área: gráfico y apoyo lado a lado (alternando de qué lado queda) o uno sobre otro si es angosta.
        `grafico` y `apoyo` reciben (x, y, ancho, alto)."""
        x, y, w, h = self.area
        if apoyo is None:
            return grafico(x, y, w, h)
        hueco = 0.3
        if w < 10:
            grafico(x, y, w, h - alto_apoyo - 0.2)
            apoyo(x, y + h - alto_apoyo, w, alto_apoyo)
            return None
        ancho = w * parte
        if (len(self.prs.slides) + self.semilla) % 2:
            grafico(x, y, ancho, h)
            apoyo(x + ancho + hueco, y, w - ancho - hueco, h)
        else:
            apoyo(x, y, w - ancho - hueco, h)
            grafico(x + w - ancho, y, ancho, h)
        return None

    def guardar(self, cifra) -> bytes:
        from ui.report_estilo_pptx import terminar
        for s in self.prs.slides:
            terminar(s, cifra)
            oscura = es_oscura(s)
            recolorear(s._element, oscura)
            for f in s.shapes:
                if f.has_chart:
                    recolorear(f.chart._chartSpace, oscura)
        salida = io.BytesIO()
        self.prs.save(salida)
        return salida.getvalue()
