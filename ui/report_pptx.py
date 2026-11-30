"""PowerPoint para el comité: la presentación del mes, lista para proyectar.

Antes, alguien del área armaba las láminas a mano copiando cifras del panel. Este archivo las arma
con el MISMO análisis que la app (core/profundo, core/planes, core/forecast.proyeccion_cierre),
así que lo que se proyecta coincide con lo que se ve en pantalla y en el Excel. Los gráficos son
nativos de PowerPoint (se pueden editar, cambiar de color o de tipo) y el texto es texto, no
imágenes.

Láminas (cada una se omite si el archivo no da para ella):
 1. Portada · 2. Cómo vamos (cifras clave) · 3. Tendencia · 4. Lo más importante (hallazgos con
 qué hacer) · 5. Cómo va cada uno · 6. Quién se movió · 7. Por qué cambió (volumen, mezcla y
 precio) · 8. Frente al mes pasado (si hay historial) · 9. Mis alertas (si se dispararon)
 · 10. Hacia dónde va (proyección y cierre del año) · 11. Qué hacer (los frentes del plan).

Sin marca de ninguna empresa: colores neutros de la app.
"""
from __future__ import annotations

import io
import re
from datetime import datetime

import pandas as pd
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION, XL_MARKER_STYLE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

from core import historial as H
from core.cuadro_comparativo import CERCA_DE_META
from core.explorador import calculo_automatico

TINTA, MUTED, LINEA, PANEL, BLANCO = "131826", "5B6473", "D8DCE6", "F1F3F7", "FFFFFF"
SERIE, GRIS, ACENTO = "2A78D6", "9AA4B2", "E4002B"
BUENO, MEDIO, MALO = "0F7A4E", "B7791F", "C8001F"
FONDO_BUENO, FONDO_MEDIO, FONDO_MALO = "E7F7EF", "FDF2E2", "FDEAEE"
_PRIORIDAD = {"alta": ("ALTA", MALO, FONDO_MALO), "media": ("MEDIA", MEDIO, FONDO_MEDIO),
              "positiva": ("VA BIEN", BUENO, FONDO_BUENO), "baja": ("INFO", MUTED, PANEL)}
_ESTADO_PLAN = {"critico": ("CRÍTICO", MALO, FONDO_MALO), "atencion": ("ATENCIÓN", MEDIO, FONDO_MEDIO),
                "mejora": ("MEJORA", BUENO, FONDO_BUENO)}
ANCHO, ALTO = Inches(13.333), Inches(7.5)
MARGEN = Inches(0.6)


# ── Texto y cifras ────────────────────────────────────────────────────────
def _rgb(h: str) -> RGBColor:
    return RGBColor.from_string(h)


def cifra(v, pct: bool = False, signo: bool = False) -> str:
    """Cifra corta en español: «150,2 M», «1,4 mil M», «+3,3 %»."""
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return "—"
    v = float(v)
    if pct:
        t = f"{v * 100:+.1f} %" if signo else f"{v * 100:.1f} %"
        return t.replace(".", ",")
    a = abs(v)
    s = "+" if signo and v > 0 else ("-" if v < 0 else "")
    if a >= 1e9:
        t = f"{a / 1e9:.1f} mil M"
    elif a >= 1e6:
        t = f"{a / 1e6:.1f} M"
    elif a >= 1e4:
        t = f"{a / 1e3:.0f} mil"
    elif a >= 100 or float(a).is_integer():
        t = f"{a:,.0f}".replace(",", ".")
        return s + t
    else:
        t = f"{a:.2f}"
    return s + t.replace(".", ",")


def _corto(texto: str, n: int) -> str:
    t = re.sub(r"\s+", " ", str(texto or "")).strip()
    return t if len(t) <= n else t[: n - 1].rsplit(" ", 1)[0] + "…"


def _caja(slide, x, y, w, h, texto="", tam=14, negrita=False, color=TINTA, alinear=PP_ALIGN.LEFT,
          vertical=MSO_ANCHOR.TOP, italica=False):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.02)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = vertical
    lineas = texto if isinstance(texto, list) else [texto]
    for k, linea in enumerate(lineas):
        p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        p.alignment = alinear
        partes = linea if isinstance(linea, list) else [(linea, {})]
        for parte, estilo in partes:
            run = p.add_run()
            run.text = str(parte)
            f = run.font
            f.size = Pt(estilo.get("tam", tam))
            f.bold = estilo.get("negrita", negrita)
            f.italic = estilo.get("italica", italica)
            f.color.rgb = _rgb(estilo.get("color", color))
    return tb


def _forma(slide, x, y, w, h, relleno=PANEL, borde=None, redondeo=0.08, forma=MSO_SHAPE.ROUNDED_RECTANGLE):
    s = slide.shapes.add_shape(forma, x, y, w, h)
    s.shadow.inherit = False
    s.fill.solid()
    s.fill.fore_color.rgb = _rgb(relleno)
    if borde:
        s.line.color.rgb = _rgb(borde)
        s.line.width = Pt(1)
    else:
        s.line.fill.background()
    if forma == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = redondeo
    return s


def _pastilla(slide, x, y, texto, color, fondo, ancho=Inches(1.05)):
    s = _forma(slide, x, y, ancho, Inches(0.3), fondo, redondeo=0.5)
    tf = s.text_frame
    tf.margin_left = tf.margin_right = Inches(0.04)
    tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = texto
    r.font.size, r.font.bold, r.font.color.rgb = Pt(10), True, _rgb(color)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    return s


class _Mazo:
    """Presentación con su pie de página y numeración."""

    def __init__(self, pie: str):
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = ANCHO, ALTO
        self.pie = pie

    def lamina(self, titulo: str, ceja: str = "", subtitulo: str = ""):
        s = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        _forma(s, 0, 0, Inches(0.16), ALTO, ACENTO, forma=MSO_SHAPE.RECTANGLE)
        if ceja:
            _caja(s, MARGEN, Inches(0.38), Inches(10), Inches(0.3), ceja.upper(), 11, True, ACENTO)
        _caja(s, MARGEN, Inches(0.62), ANCHO - 2 * MARGEN, Inches(0.7), titulo, 28, True, TINTA)
        if subtitulo:
            _caja(s, MARGEN, Inches(1.28), ANCHO - 2 * MARGEN, Inches(0.45), subtitulo, 14, False, MUTED)
        n = len(self.prs.slides)
        _caja(s, MARGEN, ALTO - Inches(0.45), Inches(9), Inches(0.3), self.pie, 9, False, GRIS)
        _caja(s, ANCHO - Inches(1.4), ALTO - Inches(0.45), Inches(0.8), Inches(0.3), str(n), 9, False, GRIS,
              PP_ALIGN.RIGHT)
        return s

    def guardar(self) -> bytes:
        salida = io.BytesIO()
        self.prs.save(salida)
        return salida.getvalue()


def _estilo_grafico(ch, formato: str, leyenda: bool = False, tam: int = 11):
    ch.has_title = False            # el título de la lámina ya dice qué es
    ch.font.size = Pt(tam)
    ch.font.color.rgb = _rgb(MUTED)
    ch.has_legend = leyenda
    if leyenda:
        ch.legend.position = XL_LEGEND_POSITION.BOTTOM
        ch.legend.include_in_layout = False
        ch.legend.font.size = Pt(tam)
    try:
        va = ch.value_axis
        va.tick_labels.number_format = formato
        va.tick_labels.number_format_is_linked = False
        va.has_major_gridlines = True
        va.major_gridlines.format.line.color.rgb = _rgb("E8EBF1")
        va.format.line.fill.background()
        ca = ch.category_axis
        ca.format.line.color.rgb = _rgb(LINEA)
        ca.has_major_gridlines = False
    except (AttributeError, ValueError):
        pass


def _rango(a, b) -> str:
    """«1,76 mil M a 1,78 mil M»: con los decimales que hagan falta para que los extremos no se lean iguales."""
    for dec in (1, 2, 3):
        ta, tb = _con_decimales(a, dec), _con_decimales(b, dec)
        if ta != tb:
            return f"{ta} a {tb}"
    return f"{ta} a {tb}"


def _con_decimales(v, dec: int) -> str:
    if v is None:
        return "—"
    a = abs(float(v))
    for base, sufijo in ((1e9, " mil M"), (1e6, " M")):
        if a >= base:
            return (("-" if v < 0 else "") + f"{a / base:.{dec}f}{sufijo}").replace(".", ",")
    return cifra(v)


def _sin_invertir(serie) -> None:
    """Cada barra con color propio lleva su <c:dPt>; sin invertIfNegative=0 adentro, PowerPoint pinta
    huecas las negativas aunque la serie diga lo contrario."""
    from pptx.oxml.ns import qn
    from lxml import etree
    for dpt in serie._element.findall(qn("c:dPt")):
        if dpt.find(qn("c:invertIfNegative")) is None:
            nodo = etree.SubElement(dpt, qn("c:invertIfNegative"))
            nodo.set("val", "0")
            dpt.remove(nodo)
            dpt.insert(1, nodo)        # va justo después de <c:idx>


def _formato_eje(maximo: float) -> str:
    a = abs(maximo or 0)
    if a >= 1e9:
        return '#,##0.0,,,"mil M"'
    if a >= 1e6:
        return '#,##0.0,,"M"'
    if a >= 1e4:
        return '#,##0,"mil"'
    return "#,##0"


# ── Láminas ───────────────────────────────────────────────────────────────
def _portada(m: _Mazo, titulo: str, subtitulo: str, detalle: str):
    s = m.prs.slides.add_slide(m.prs.slide_layouts[6])
    _forma(s, 0, 0, ANCHO, ALTO, TINTA, forma=MSO_SHAPE.RECTANGLE)
    _forma(s, MARGEN, Inches(2.35), Inches(1.1), Inches(0.09), ACENTO, forma=MSO_SHAPE.RECTANGLE)
    _caja(s, MARGEN, Inches(2.6), Inches(11.5), Inches(1.3), titulo, 44, True, BLANCO)
    _caja(s, MARGEN, Inches(3.85), Inches(11.5), Inches(0.6), subtitulo, 20, False, "C9CFDA")
    _caja(s, MARGEN, ALTO - Inches(1.1), Inches(11.5), Inches(0.5), detalle, 12, False, "9AA4B2")


def _kpis(m: _Mazo, r: dict, cf: dict, principal: dict, metrica_txt: str):
    s = m.lamina(f"Cómo vamos en {cf['mes_largo']}", "Cifras clave", r["contexto"]["texto"])
    tarjetas = [(cifra(principal.get("mes")), f"{metrica_txt} de {cf['mes_corto']}", None)]
    for clave, etiqueta in (("vs_mes_anterior", f"vs {cf['mes_a']}"), ("vs_anio_pasado", f"vs {cf['mes_ly']}"),
                            ("acumulado_vs", f"Acumulado {cf['anio']} vs año pasado")):
        v = principal.get(clave)
        if v is not None:
            malo = (v > 0) == bool(principal.get("peor_si_sube"))
            tarjetas.append((cifra(v, pct=True, signo=True), etiqueta, MALO if malo and abs(v) > 0.005 else BUENO))
    if principal.get("cumplimiento_mes") is not None:
        c = principal["cumplimiento_mes"]
        tarjetas.append((cifra(c, pct=True), "Cumplimiento de la meta",
                         BUENO if c >= 1 else MEDIO if c >= CERCA_DE_META / 100 else MALO))
    tarjetas = tarjetas[:5]
    n = len(tarjetas)
    hueco = Inches(0.25)
    w = int((ANCHO - 2 * MARGEN - hueco * (n - 1)) / n)
    for k, (valor, etiqueta, color) in enumerate(tarjetas):
        x = MARGEN + k * (w + hueco)
        _forma(s, x, Inches(2.0), w, Inches(1.65), PANEL)
        _caja(s, x + Inches(0.2), Inches(2.18), w - Inches(0.4), Inches(0.75), valor, 30, True, color or TINTA)
        _caja(s, x + Inches(0.2), Inches(2.95), w - Inches(0.4), Inches(0.6), etiqueta, 12, False, MUTED)
    # Los demás indicadores, en una tabla.
    otros = [t for t in r.get("tablero") or [] if t is not principal][:6]
    if otros:
        filas = len(otros) + 1
        tabla = s.shapes.add_table(filas, 4, MARGEN, Inches(4.1), ANCHO - 2 * MARGEN, Inches(0.36) * filas).table
        enc = ["Indicador", cf["mes_corto"], f"vs {cf['mes_a']}", f"vs {cf['mes_ly']}" if cf["mes_ly"] else "vs año pasado"]
        anchos = [Inches(5.6), Inches(2.4), Inches(2.0), Inches(2.13)]
        for j, a in enumerate(anchos):
            tabla.columns[j].width = a
        for j, t in enumerate(enc):
            _celda(tabla.cell(0, j), t, 11, True, BLANCO, TINTA, PP_ALIGN.LEFT if j == 0 else PP_ALIGN.RIGHT)
        for i, t in enumerate(otros, 1):
            fondo = BLANCO if i % 2 else "F6F7F9"
            nombre = t["metrica"] + ("  (menos es mejor)" if t.get("peor_si_sube") else "")
            _celda(tabla.cell(i, 0), nombre, 11, False, TINTA, fondo)
            _celda(tabla.cell(i, 1), cifra(t.get("mes")), 11, True, TINTA, fondo, PP_ALIGN.RIGHT)
            for j, clave in ((2, "vs_mes_anterior"), (3, "vs_anio_pasado")):
                v = t.get(clave)
                color = MUTED if v is None else (MALO if (v > 0) == bool(t.get("peor_si_sube")) else BUENO)
                _celda(tabla.cell(i, j), cifra(v, pct=True, signo=True), 11, True, color, fondo, PP_ALIGN.RIGHT)


def _celda(celda, texto, tam, negrita, color, fondo, alinear=PP_ALIGN.LEFT):
    celda.fill.solid()
    celda.fill.fore_color.rgb = _rgb(fondo)
    celda.margin_left = celda.margin_right = Inches(0.1)
    celda.margin_top = celda.margin_bottom = Inches(0.03)
    tf = celda.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = alinear
    p.text = ""
    run = p.add_run()
    run.text = str(texto)
    run.font.size, run.font.bold, run.font.color.rgb = Pt(tam), negrita, _rgb(color)
    celda.vertical_anchor = MSO_ANCHOR.MIDDLE


def _tendencia(m: _Mazo, principal: dict, metrica_txt: str, cf: dict):
    serie = {p: v for p, v in (principal.get("serie") or {}).items() if v is not None}
    if len(serie) < 3:
        return
    meses = list(serie)
    valores = [serie[p] for p in meses]
    s = m.lamina(f"{metrica_txt}: los últimos {len(meses)} meses", "Tendencia")
    cd = CategoryChartData()
    cd.categories = [H.mes_txt(str(p), True) for p in meses]
    cd.add_series(metrica_txt, valores)
    gf = s.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, MARGEN, Inches(1.5), Inches(8.6), Inches(5.2), cd)
    ch = gf.chart
    _estilo_grafico(ch, _formato_eje(max(abs(v) for v in valores)))
    serie_g = ch.plots[0].series[0]
    serie_g.smooth = False
    serie_g.format.line.color.rgb = _rgb(SERIE)
    serie_g.format.line.width = Pt(3)
    serie_g.marker.style = XL_MARKER_STYLE.CIRCLE
    serie_g.marker.size = 7
    serie_g.marker.format.fill.solid()
    serie_g.marker.format.fill.fore_color.rgb = _rgb(SERIE)
    serie_g.marker.format.line.color.rgb = _rgb(BLANCO)
    mejor = max(range(len(valores)), key=lambda i: valores[i])
    peor = min(range(len(valores)), key=lambda i: valores[i])
    promedio = sum(valores) / len(valores)
    x = MARGEN + Inches(8.9)
    datos = [("Último mes", cifra(valores[-1]), H.mes_txt(str(meses[-1]))),
             ("Mejor mes", cifra(valores[mejor]), H.mes_txt(str(meses[mejor]))),
             ("Mes más bajo", cifra(valores[peor]), H.mes_txt(str(meses[peor]))),
             ("Promedio", cifra(promedio), f"de los {len(valores)} meses")]
    for k, (titulo, valor, detalle) in enumerate(datos):
        y = Inches(1.6) + k * Inches(1.27)
        _forma(s, x, y, Inches(3.2), Inches(1.1), PANEL)
        _caja(s, x + Inches(0.18), y + Inches(0.08), Inches(2.9), Inches(0.3), titulo, 11, False, MUTED)
        _caja(s, x + Inches(0.18), y + Inches(0.36), Inches(2.9), Inches(0.45), valor, 22, True, TINTA)
        _caja(s, x + Inches(0.18), y + Inches(0.78), Inches(2.9), Inches(0.28), detalle, 10, False, MUTED)


def _importante(m: _Mazo, r: dict):
    hall = [h for h in r.get("hallazgos") or [] if h["tipo"] != "calidad"]
    calidad = next((h for h in r.get("hallazgos") or [] if h["tipo"] == "calidad"), None)
    if not hall:
        return
    s = m.lamina("Lo más importante", "Hallazgos del análisis a fondo",
                 "Lo que se sale de lo normal para cada segmento, con qué hacer.")
    y = Inches(1.9)
    alto_fila = Inches(0.78)
    filas = hall[:5] if calidad else hall[:6]
    for h in filas:
        etiqueta, color, fondo = _PRIORIDAD.get(h["severidad"], _PRIORIDAD["baja"])
        _pastilla(s, MARGEN, y + Inches(0.06), etiqueta, color, fondo)
        _caja(s, MARGEN + Inches(1.25), y, Inches(10.9), Inches(0.36), _corto(h["titulo"], 120), 15, True, TINTA)
        _caja(s, MARGEN + Inches(1.25), y + Inches(0.36), Inches(10.9), Inches(0.36),
              [[("Qué hacer: ", {"negrita": True, "color": TINTA, "tam": 12}),
                (_corto(h.get("accion") or "", 150), {"tam": 12, "color": MUTED})]])
        y += alto_fila
    if calidad:
        _forma(s, MARGEN, ALTO - Inches(1.05), ANCHO - 2 * MARGEN, Inches(0.48), FONDO_MEDIO)
        _caja(s, MARGEN + Inches(0.15), ALTO - Inches(1.0), ANCHO - 2 * MARGEN - Inches(0.3), Inches(0.4),
              "⚠ " + _corto(calidad["texto"].split(". ")[0].rstrip(".") + ". Se corrige en «Ordenar y corregir».", 200),
              11, False, MEDIO, vertical=MSO_ANCHOR.MIDDLE)


def _dimension_principal(r: dict):
    dims = [i for i in r.get("dimensiones") or [] if 3 <= i["n"] <= 15]
    if not dims:
        dims = [i for i in r.get("dimensiones") or [] if i["n"] >= 2]
    if not dims:
        return None
    sup = [i for i in dims if re.search(r"supervisor", f"{i['dimension']} {i['etiqueta']}", re.I)]
    persona = [i for i in dims if re.search(r"jefe|gerente|asesor|vendedor|agente", f"{i['dimension']} {i['etiqueta']}", re.I)]
    return (sup or persona or sorted(dims, key=lambda i: -i["n"]))[0]


def _cada_uno(m: _Mazo, r: dict, cf: dict, metrica_txt: str):
    info = _dimension_principal(r)
    if info is None:
        return
    tabla = info["tabla"]
    malos = {str(e["valor"]) for e in (r.get("calidad") or {}).get("errores") or [] if e["columna"] == info["dimension"]}
    tabla = tabla[~tabla["segmento"].astype(str).isin(malos)]
    usa_meta = "cumplimiento_mes" in tabla.columns and tabla["cumplimiento_mes"].notna().sum() >= 2
    col = "cumplimiento_mes" if usa_meta else "mes"
    t = tabla.dropna(subset=[col]).sort_values(col, ascending=False).head(15)
    if len(t) < 2:
        return
    n = int(info["n"])
    titulo = (f"Cumplimiento de la meta por {info['etiqueta'].lower()}" if usa_meta
              else f"{metrica_txt} por {info['etiqueta'].lower()}")
    sub = (f"{cf['mes_largo']} · {len(t)} de {n}" + (f" · verde: cumple; ámbar: {CERCA_DE_META:.0f}% o más; rojo: debajo"
                                                     if usa_meta else ""))
    s = m.lamina(titulo, "Cómo va cada uno", sub)
    cd = CategoryChartData()
    cd.categories = [_corto(x, 28) for x in t["segmento"].astype(str)][::-1]
    valores = [float(v) for v in t[col]][::-1]
    cd.add_series("Cumplimiento" if usa_meta else metrica_txt, valores)
    alto = min(Inches(5.3), Inches(0.42) * len(t) + Inches(0.6))
    gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, MARGEN, Inches(1.85), Inches(8.4), alto, cd)
    ch = gf.chart
    _estilo_grafico(ch, "0%" if usa_meta else _formato_eje(max(abs(v) for v in valores)))
    plot = ch.plots[0]
    plot.gap_width = 45
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.number_format = "0%" if usa_meta else _formato_eje(max(abs(v) for v in valores))
    dl.number_format_is_linked = False
    dl.font.size = Pt(10)
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    serie = plot.series[0]
    for k, v in enumerate(valores):
        punto = serie.points[k]
        punto.format.fill.solid()
        color = SERIE if not usa_meta else (BUENO if v >= 1 else "D9A21B" if v >= CERCA_DE_META / 100 else MALO)
        punto.format.fill.fore_color.rgb = _rgb(color)
    _sin_invertir(serie)
    # Lectura al lado.
    x = MARGEN + Inches(8.7)
    if usa_meta:
        cumplen = int((tabla["cumplimiento_mes"] >= 1).sum())
        lineas = [[(f"{cumplen} de {n}", {"tam": 30, "negrita": True})], [("cumplen la meta del mes", {"tam": 13, "color": MUTED})]]
        grupo = principal_cumplimiento(r)
        if grupo is not None:
            lineas += [[("", {"tam": 8})], [(cifra(grupo, pct=True), {"tam": 30, "negrita": True})],
                       [("cumplimiento del total", {"tam": 13, "color": MUTED})]]
    else:
        total = float(tabla["mes"].sum())
        lider = t.iloc[0]
        lineas = [[(_corto(str(lider["segmento"]), 30), {"tam": 20, "negrita": True})],
                  [(f"va primero con {cifra(lider['mes'])}", {"tam": 13, "color": MUTED})]]
        if total and info["suma"]:
            lineas += [[("", {"tam": 8})], [(cifra(lider["mes"] / total, pct=True), {"tam": 30, "negrita": True})],
                       [(f"del total (de {n})", {"tam": 13, "color": MUTED})]]
    _forma(s, x, Inches(1.9), Inches(3.4), Inches(3.2), PANEL)
    _caja(s, x + Inches(0.25), Inches(2.1), Inches(3.0), Inches(2.9), lineas)


def principal_cumplimiento(r: dict):
    p = next((t for t in r.get("tablero") or [] if t.get("columna") == r.get("metrica")), None)
    return (p or {}).get("cumplimiento_mes")


def _movimientos(m: _Mazo, r: dict, cf: dict):
    mov = r.get("movimientos") or {}
    etq = {i["dimension"]: i["etiqueta"] for i in r.get("dimensiones") or []}

    def todos(clave):
        return [(d, it) for d, items in (mov.get(clave) or {}).items() for it in items]

    dejaron = sorted(todos("dejaron"), key=lambda x: -x[1].get("aporte_mes", 0))
    caen = sorted(todos("caen"), key=lambda x: x[1].get("brecha_3m", 0))
    suben = sorted(todos("suben"), key=lambda x: -x[1].get("brecha_3m", 0))
    if not (dejaron or caen or suben):
        return
    s = m.lamina("Quién se movió", "Movimientos",
                 "Solo lo que se sale de lo normal para cada uno (no las variaciones de todos los meses).")
    columnas = [("Dejaron de registrar", MALO, FONDO_MALO,
                 [(it["segmento"], f"{etq.get(d, d)} · {it['meses_sin']} mes(es) sin registrar · aportaba "
                                   f"{cifra(it['aporte_mes'])}/mes") for d, it in dejaron[:5]]),
                ("Caen más que el grupo", MEDIO, FONDO_MEDIO,
                 [(it["segmento"], f"{etq.get(d, d)} · {cifra(it.get('vs_anio_pasado') if it.get('vs_anio_pasado') is not None else it.get('ultimos3_vs'), pct=True, signo=True)}"
                                   f" vs {cifra(it.get('grupo_vs_anio_pasado') if it.get('grupo_vs_anio_pasado') is not None else it.get('grupo_ultimos3_vs'), pct=True, signo=True)} del grupo")
                  for d, it in caen[:5]]),
                ("Crecen más que el grupo", BUENO, FONDO_BUENO,
                 [(it["segmento"], f"{etq.get(d, d)} · {cifra(it.get('vs_anio_pasado') if it.get('vs_anio_pasado') is not None else it.get('ultimos3_vs'), pct=True, signo=True)}"
                                   f" vs {cifra(it.get('grupo_vs_anio_pasado') if it.get('grupo_vs_anio_pasado') is not None else it.get('grupo_ultimos3_vs'), pct=True, signo=True)} del grupo")
                  for d, it in suben[:5]])]
    hueco = Inches(0.3)
    w = int((ANCHO - 2 * MARGEN - 2 * hueco) / 3)
    for k, (titulo, color, fondo, items) in enumerate(columnas):
        x = MARGEN + k * (w + hueco)
        _forma(s, x, Inches(1.9), w, Inches(0.55), fondo)
        _caja(s, x + Inches(0.18), Inches(1.9), w - Inches(0.3), Inches(0.55), f"{titulo} · {len(items)}", 15, True,
              color, vertical=MSO_ANCHOR.MIDDLE)
        if not items:
            _caja(s, x + Inches(0.18), Inches(2.65), w - Inches(0.3), Inches(0.5), "Nadie este mes.", 12, False, MUTED,
                  italica=True)
        for j, (nombre, detalle) in enumerate(items):
            y = Inches(2.6) + j * Inches(0.82)
            _caja(s, x + Inches(0.18), y, w - Inches(0.3), Inches(0.75),
                  [[(_corto(nombre, 40), {"tam": 14, "negrita": True})], [(_corto(detalle, 90), {"tam": 11, "color": MUTED})]])


def _mezcla(m: _Mazo, r: dict, metrica_txt: str):
    mx = r.get("mezcla")
    if not mx:
        return
    t = mx["total"]
    s = m.lamina("Por qué cambió", "Volumen, mezcla y precio",
                 f"{metrica_txt} · {mx['base']}: {cifra(t['cambio'], signo=True)} "
                 f"({cifra(t['cambio'] / t['antes'], pct=True, signo=True) if t['antes'] else '—'})")
    cd = CategoryChartData()
    cd.categories = ["Volumen", "Mezcla", "Precio"]
    vals = [t["volumen"], t["mezcla"], t["precio"]]
    cd.add_series("Efecto", vals)
    gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, MARGEN, Inches(1.9), Inches(7.2), Inches(4.8), cd)
    ch = gf.chart
    fmt = _formato_eje(max(abs(v) for v in vals))
    _estilo_grafico(ch, fmt)
    plot = ch.plots[0]
    plot.gap_width = 70
    plot.has_data_labels = True
    plot.data_labels.number_format = fmt.replace("#,##0", "+#,##0", 1) + ";" + fmt.replace("#,##0", "-#,##0", 1)
    plot.data_labels.number_format_is_linked = False
    plot.data_labels.font.size = Pt(12)
    plot.data_labels.font.bold = True
    serie = plot.series[0]
    serie.invert_if_negative = False
    for k, v in enumerate(vals):
        p = serie.points[k]
        p.format.fill.solid()
        p.format.fill.fore_color.rgb = _rgb(SERIE if v >= 0 else "E8846F")
    _sin_invertir(serie)
    from pptx.enum.chart import XL_TICK_LABEL_POSITION
    ch.category_axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW
    uni = str(mx["unidades"]).lower()
    lineas = [[("Volumen: ", {"negrita": True}), (f"{uni} {cifra(t.get('unidades_vs'), pct=True, signo=True)}. "
                                                   "Vender más o menos unidades.", {"color": MUTED})],
              [("", {"tam": 6})],
              [("Mezcla: ", {"negrita": True}), ("vender más de lo caro o de lo barato"
                                                 + (f" (por {str(mx['mezcla_por']).lower()})" if mx.get("mezcla_por") else "")
                                                 + ".", {"color": MUTED})],
              [("", {"tam": 6})],
              [("Precio: ", {"negrita": True}), (f"valor por unidad {cifra(t.get('precio_unidad_vs'), pct=True, signo=True)}"
                                                 " en cada tipo.", {"color": MUTED})],
              [("", {"tam": 6})],
              [("Las tres partes suman exacto el cambio total.", {"tam": 11, "italica": True, "color": MUTED})]]
    _caja(s, MARGEN + Inches(7.6), Inches(2.1), Inches(4.4), Inches(4.3), lineas, 14)


def _frente_al_mes_pasado(m: _Mazo, comp: dict):
    if not comp:
        return
    resumen = comp["resumen"].split(": ", 1)[-1]
    s = m.lamina(f"Frente al informe de {H.mes_txt(comp['anterior']['mes'])}", "Mes a mes", resumen[:1].upper() + resumen[1:])
    nuevos = [h for h in comp["nuevos"] if h["tipo"] in H.PROBLEMAS]
    resueltos = comp["resueltos"]
    siguen = [h for h in comp["siguen"] if h["tipo"] in H.PROBLEMAS]
    columnas = [("Nuevos", MALO, FONDO_MALO, [(h["titulo"], "") for h in nuevos[:5]]),
                ("Ya no aparecen", BUENO, FONDO_BUENO,
                 [(h["titulo"], h.get("nota", "").capitalize()) for h in resueltos[:5]]),
                ("Siguen igual", MEDIO, FONDO_MEDIO,
                 [(h["titulo"], f"Desde hace {h['meses']} meses"
                   + (" o más" if h["meses"] >= comp.get("meses_historial", 99) else "")) for h in siguen[:5]])]
    hueco = Inches(0.3)
    w = int((ANCHO - 2 * MARGEN - 2 * hueco) / 3)
    for k, (titulo, color, fondo, items) in enumerate(columnas):
        x = MARGEN + k * (w + hueco)
        total = {0: len(nuevos), 1: len(resueltos), 2: len(siguen)}[k]
        _forma(s, x, Inches(2.0), w, Inches(0.55), fondo)
        _caja(s, x + Inches(0.18), Inches(2.0), w - Inches(0.3), Inches(0.55), f"{titulo} · {total}", 15, True, color,
              vertical=MSO_ANCHOR.MIDDLE)
        for j, (t, detalle) in enumerate(items):
            y = Inches(2.7) + j * Inches(0.8)
            _caja(s, x + Inches(0.18), y, w - Inches(0.3), Inches(0.75),
                  [[(_corto(t, 75), {"tam": 12, "negrita": True})]] + ([[(detalle, {"tam": 11, "color": MUTED})]] if detalle else []))


def _alertas(m: _Mazo, resultados: list[dict]):
    disparadas = [x for x in resultados or [] if x["disparos"]]
    if not disparadas:
        return
    s = m.lamina("Mis alertas", "Alertas del área",
                 f"{len(disparadas)} de las alertas definidas por el área se dispararon este mes.")
    y = Inches(1.95)
    for x in disparadas[:6]:
        casos = x["disparos"]
        _pastilla(s, MARGEN, y + Inches(0.04), f"{len(casos)} caso{'s' if len(casos) != 1 else ''}", MEDIO, FONDO_MEDIO,
                  Inches(1.2))
        _caja(s, MARGEN + Inches(1.4), y, Inches(10.7), Inches(0.36), _corto(x["texto"], 120), 15, True, TINTA)
        lista = ", ".join(d["segmento"] + (f" ({d['cifra']})" if d["cifra"] else "") for d in casos[:8])
        if len(casos) > 8:
            lista += f" y {len(casos) - 8} más"
        _caja(s, MARGEN + Inches(1.4), y + Inches(0.38), Inches(10.7), Inches(0.36), _corto(lista, 170), 12, False, MUTED)
        y += Inches(0.82)


def _proyeccion(m: _Mazo, df, schema, r: dict, metrica_txt: str, cf: dict):
    from core.forecast import proyeccion_cierre
    ctx = r.get("contexto") or {}
    metrica = r.get("metrica")
    if not metrica or metrica not in df.columns or not ctx.get("columna"):
        return
    suma = calculo_automatico(df, schema, metrica) == "Suma"
    proy = proyeccion_cierre(df, schema, metrica, ctx["columna"], ctx["mes_b"], bool(ctx.get("parcial")), suma)
    res = proy["res"]
    if not res.get("viable"):
        return
    hist = res["historico"].tail(12)
    filas_mes = [f for f in proy["filas"] if f["tipo"] in {"mes", "en_curso"}]
    s = m.lamina("Hacia dónde va", "Proyección",
                 f"{metrica_txt}, con el error medido sobre los propios datos (confianza {res.get('confianza', 'baja')}).")
    cd = CategoryChartData()
    cd.categories = [H.mes_txt(str(pd.Period(i, "M")), True) for i in hist.index] + \
                    [H.mes_txt(str(f["periodo"]), True) for f in filas_mes]
    real = [float(v) for v in hist.values] + [None] * len(filas_mes)
    est = [None] * (len(hist) - 1) + [float(hist.values[-1])] + [f["estimado"] for f in filas_mes]
    cd.add_series("Real", real)
    cd.add_series("Proyectado", est)
    gf = s.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, MARGEN, Inches(1.8), Inches(8.4), Inches(5.0), cd)
    ch = gf.chart
    _estilo_grafico(ch, _formato_eje(max([v for v in real if v is not None] + [f["estimado"] for f in filas_mes])),
                    leyenda=True)
    for serie, color, guion in ((ch.plots[0].series[0], SERIE, False), (ch.plots[0].series[1], ACENTO, True)):
        serie.smooth = False
        serie.format.line.color.rgb = _rgb(color)
        serie.format.line.width = Pt(3)
        if guion:
            from pptx.enum.dml import MSO_LINE_DASH_STYLE
            serie.format.line.dash_style = MSO_LINE_DASH_STYLE.DASH
        serie.marker.style = XL_MARKER_STYLE.CIRCLE
        serie.marker.size = 7
        serie.marker.format.fill.solid()
        serie.marker.format.fill.fore_color.rgb = _rgb(color)
        serie.marker.format.line.color.rgb = _rgb(BLANCO)
    x = MARGEN + Inches(8.7)
    y = Inches(1.9)
    for f in proy["filas"]:
        if f["tipo"] not in {"en_curso", "anio"} and not (f is filas_mes[0] if filas_mes else False):
            continue
        if f["tipo"] == "anio":
            titulo = f"Cierre del año {f['periodo'].year}"
            detalle = (f"Real hasta {cf['mes_corto']}: {cifra(proy['real_anio'])} + {proy['meses_faltan']} mes(es) "
                       "proyectado(s)")
        elif f["tipo"] == "en_curso":
            titulo = f"Cierre de {H.mes_txt(str(f['periodo']))} (en curso)"
            detalle = f"Lleva {cifra(f['lleva'])} a la fecha" if f.get("lleva") is not None else ""
        else:
            titulo = f"{H.mes_txt(str(f['periodo'])).capitalize()}"
            detalle = ""
        rango = (f"Lo más probable: {_rango(f['probable_min'], f['probable_max'])}"
                 if f.get("probable_min") is not None else f"Entre {_rango(f['minimo'], f['maximo'])}".replace(" a ", " y "))
        _forma(s, x, y, Inches(3.4), Inches(1.55), PANEL)
        _caja(s, x + Inches(0.2), y + Inches(0.1), Inches(3.0), Inches(1.4),
              [[(titulo, {"tam": 12, "color": MUTED})], [(f"≈ {cifra(f['estimado'])}", {"tam": 26, "negrita": True})],
               [(rango, {"tam": 10.5, "color": MUTED})]] + ([[(detalle, {"tam": 10, "color": MUTED, "italica": True})]]
                                                             if detalle else []))
        y += Inches(1.7)
        if y > Inches(5.5):
            break


def _plan(m: _Mazo, plan: dict):
    planes = (plan or {}).get("planes") or []
    if not planes:
        return
    s = m.lamina("Qué hacer", "Plan de acción", _corto(plan.get("resumen") or "Los frentes en orden de urgencia.", 160))
    top = planes[:3]
    hueco = Inches(0.3)
    w = int((ANCHO - 2 * MARGEN - hueco * (len(top) - 1)) / len(top))
    for k, p in enumerate(top):
        x = MARGEN + k * (w + hueco)
        _forma(s, x, Inches(1.9), w, Inches(4.85), PANEL)
        etiqueta, color, fondo = _ESTADO_PLAN.get(p.get("estado"), ("FRENTE", MUTED, BLANCO))
        _pastilla(s, x + Inches(0.2), Inches(2.08), etiqueta, color, fondo, Inches(1.3))
        lineas = [[(_corto(p.get("titulo"), 70), {"tam": 16, "negrita": True})], [("", {"tam": 5})],
                  [(_corto(p.get("situacion"), 170), {"tam": 11.5, "color": MUTED})], [("", {"tam": 6})]]
        for j, paso in enumerate((p.get("pasos") or [])[:3], 1):
            lineas.append([(f"{j}. ", {"tam": 11.5, "negrita": True}), (_corto(paso, 120), {"tam": 11.5})])
        _caja(s, x + Inches(0.2), Inches(2.5), w - Inches(0.4), Inches(3.6), lineas)
        if p.get("impacto"):
            _caja(s, x + Inches(0.2), Inches(6.2), w - Inches(0.4), Inches(0.4),
                  [[("Vale ≈ ", {"tam": 12, "color": MUTED}), (f"{cifra(p['impacto'])} al mes", {"tam": 13, "negrita": True})]])


# ── Punto de entrada ──────────────────────────────────────────────────────
def build_pptx_report(df: pd.DataFrame, schema: dict, dashboard: dict, filename: str, sheet: str,
                      scope_label: str = "", resultados_alertas: list | None = None,
                      comparacion: dict | None = None) -> bytes:
    """La presentación .pptx completa. Una lámina que no se puede armar se omite; nunca falla entera."""
    from core.meses_largo import meses_a_filas
    from core.profundo import analisis_profundo
    schema, dashboard = schema or {}, dashboard or {}
    analisis_df, analisis_schema = df, schema
    try:
        largo = meses_a_filas(df, schema, filename, sheet)
    except Exception:
        largo = None
    if largo is not None:
        analisis_df, analisis_schema = largo
    metrica = dashboard.get("primary_metric") if largo is None else None
    r = analisis_profundo(analisis_df, analisis_schema, metrica=metrica if metrica in analisis_df.columns else None)
    ctx = r.get("contexto") or {}
    principal = next((t for t in r.get("tablero") or [] if t.get("columna") == r.get("metrica")), None)
    metrica_txt = principal["metrica"] if principal else "Registros"
    mb = ctx.get("mes_b")
    cf = {"mes_largo": H.mes_txt(str(mb)) if mb is not None else "", "mes_corto": H.mes_txt(str(mb), True) if mb is not None else "",
          "mes_a": H.mes_txt(str(ctx["mes_a"]), True) if ctx.get("mes_a") is not None else "",
          "mes_ly": H.mes_txt(str(ctx["mes_ly"]), True) if ctx.get("mes_ly") is not None else "",
          "anio": mb.year if mb is not None else ""}
    pie = f"Analista Inteligente · {sheet}" + (f" · {cf['mes_largo']}" if cf["mes_largo"] else "") + \
          (f" · {scope_label}" if scope_label and scope_label not in {"Sin filtros aplicados", "Hoja completa"} else "")
    m = _Mazo(_corto(pie, 140))
    _portada(m, f"Informe de {metrica_txt.lower()}" if principal else f"Informe · {sheet}",
             (cf["mes_largo"].capitalize() + " · " if cf["mes_largo"] else "") + str(sheet),
             f"{filename} · {scope_label or 'Hoja completa'} · Preparado el {datetime.now():%d/%m/%Y}")

    def seguro(fn):
        try:
            fn()
        except Exception:
            pass

    if principal and ctx:
        seguro(lambda: _kpis(m, r, cf, principal, metrica_txt))
        seguro(lambda: _tendencia(m, principal, metrica_txt, cf))
    seguro(lambda: _importante(m, r))
    seguro(lambda: _cada_uno(m, r, cf, metrica_txt))
    seguro(lambda: _movimientos(m, r, cf))
    seguro(lambda: _mezcla(m, r, metrica_txt))
    seguro(lambda: _frente_al_mes_pasado(m, comparacion))
    seguro(lambda: _alertas(m, resultados_alertas))
    seguro(lambda: _proyeccion(m, analisis_df, analisis_schema, r, metrica_txt, cf))
    try:
        from ui.report_secciones import calcular_planes
        plan = calcular_planes(df, schema, dashboard)
    except Exception:
        plan = {}
    seguro(lambda: _plan(m, plan))
    if len(m.prs.slides) == 1:
        s = m.lamina("Sin comparaciones", "Aviso", r.get("aviso") or "El archivo no da para un informe por meses.")
    return m.guardar()


def nombre_archivo(sheet: str) -> str:
    base = re.sub(r"[^A-Za-z0-9_-]+", "_", str(sheet)).strip("_") or "datos"
    return f"presentacion_{base}_{datetime.now():%Y-%m-%d}.pptx"
