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
from pptx.util import Inches, Pt

from core import historial as H
from core.cuadro_comparativo import CERCA_DE_META
from core.explorador import calculo_automatico
from ui.components.colores import tono as _en_color

TINTA, MUTED, LINEA, PANEL, BLANCO = "131826", "5B6473", "D8DCE6", "F1F3F7", "FFFFFF"
SERIE, GRIS, ACENTO = "2A78D6", "9AA4B2", "4F46E5"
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
        _forma(s, 0, 0, Inches(0.16), ALTO, _en_color(ACENTO), forma=MSO_SHAPE.RECTANGLE)
        if ceja:
            _caja(s, MARGEN, Inches(0.38), Inches(10), Inches(0.3), ceja.upper(), 11, True, _en_color(ACENTO))
        # El título es la conclusión de la lámina: cabe en una línea bajando la letra si es largo.
        largo = len(str(titulo))
        tam = 28 if largo <= 52 else 24 if largo <= 66 else 21 if largo <= 80 else 18
        _caja(s, MARGEN, Inches(0.62), ANCHO - 2 * MARGEN, Inches(0.7), _corto(titulo, 100), tam, True, TINTA)
        if subtitulo:
            _caja(s, MARGEN, Inches(1.28), ANCHO - 2 * MARGEN, Inches(0.45), _corto(subtitulo, 230), 13, False, MUTED)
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
def _portada(m: _Mazo, titulo: str, subtitulo: str, detalle: str, titular: str = ""):
    s = m.prs.slides.add_slide(m.prs.slide_layouts[6])
    _forma(s, 0, 0, ANCHO, ALTO, TINTA, forma=MSO_SHAPE.RECTANGLE)
    _forma(s, ANCHO - Inches(4.2), 0, Inches(4.2), ALTO, "1B2140", forma=MSO_SHAPE.RECTANGLE)
    _forma(s, MARGEN, Inches(2.1), Inches(1.1), Inches(0.09), _en_color(ACENTO), forma=MSO_SHAPE.RECTANGLE)
    _caja(s, MARGEN, Inches(2.35), Inches(8.3), Inches(1.3), titulo, 44, True, BLANCO)
    _caja(s, MARGEN, Inches(3.6), Inches(8.3), Inches(0.6), subtitulo, 20, False, "C9CFDA")
    if titular:
        _caja(s, MARGEN, Inches(4.45), Inches(8.0), Inches(1.2), _corto(titular, 160), 16, False, "E6E9EF", italica=True)
    _caja(s, MARGEN, ALTO - Inches(1.1), Inches(11.5), Inches(0.5), detalle, 12, False, "9AA4B2")


def _kpis(m: _Mazo, r: dict, cf: dict, principal: dict, metrica_txt: str, titulo: str | None = None,
          extra: list | None = None):
    s = m.lamina(titulo or f"Cómo vamos en {cf['mes_largo']}", f"Cifras clave · {cf['mes_largo']}", r["contexto"]["texto"])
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
    tarjetas += [t for t in (extra or []) if t[1] not in {x[1] for x in tarjetas}]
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
    s = m.lamina(_titulo_tendencia(principal) or f"{metrica_txt}: los últimos {len(meses)} meses",
                 f"Tendencia · {metrica_txt}, últimos {len(meses)} meses completos")
    cd = CategoryChartData()
    cd.categories = [H.mes_txt(str(p), True) for p in meses]
    cd.add_series(metrica_txt, valores)
    gf = s.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, MARGEN, Inches(1.5), Inches(8.6), Inches(5.2), cd)
    ch = gf.chart
    _estilo_grafico(ch, _formato_eje(max(abs(v) for v in valores)))
    serie_g = ch.plots[0].series[0]
    serie_g.smooth = False
    serie_g.format.line.color.rgb = _rgb(_en_color(SERIE))
    serie_g.format.line.width = Pt(3)
    serie_g.marker.style = XL_MARKER_STYLE.CIRCLE
    serie_g.marker.size = 7
    serie_g.marker.format.fill.solid()
    serie_g.marker.format.fill.fore_color.rgb = _rgb(_en_color(SERIE))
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
    alta = sum(1 for h in hall if h["severidad"] == "alta")
    s = m.lamina(f"{len(hall)} hallazgo{'s' if len(hall) != 1 else ''} fuera de lo normal; "
                 + (f"{alta} para atender ya" if alta else "ninguno urgente"), "Hallazgos del análisis a fondo",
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
    if usa_meta:
        cumplen_t = int((tabla["cumplimiento_mes"] >= 1).sum())
        conclusion = f"{cumplen_t} de {n} cumplen la meta de {cf['mes_largo']}"
    else:
        lider_t = t.iloc[0]
        total_t = float(tabla["mes"].sum())
        conclusion = (f"{_corto(str(lider_t['segmento']), 40)} va primero con {cifra(lider_t['mes'])}"
                      + (f" ({cifra(lider_t['mes'] / total_t, pct=True)} del total)" if total_t and info["suma"] else ""))
    s = m.lamina(conclusion, f"Cómo va cada uno · {titulo}", sub)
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
        color = _en_color(SERIE) if not usa_meta else (BUENO if v >= 1 else "D9A21B" if v >= CERCA_DE_META / 100 else MALO)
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
    mayor = max((("el volumen", t["volumen"]), ("la mezcla", t["mezcla"]), ("el precio", t["precio"])),
                key=lambda z: abs(z[1] or 0))
    s = m.lamina(f"El cambio de {cifra(t['cambio'], signo=True)} vino sobre todo de {mayor[0]} "
                 f"({cifra(mayor[1], signo=True)})", "Por qué cambió · volumen, mezcla y precio",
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
        p.format.fill.fore_color.rgb = _rgb(_en_color(SERIE) if v >= 0 else "E8846F")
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
    for serie, color, guion in ((ch.plots[0].series[0], _en_color(SERIE), False), (ch.plots[0].series[1], _en_color(ACENTO), True)):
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
    criticos = sum(1 for p in planes if p.get("estado") == "critico")
    titulo = (f"Qué hacer: {criticos} frente{'s' if criticos != 1 else ''} crítico{'s' if criticos != 1 else ''} primero"
              if criticos else f"Qué hacer: {len(planes[:3])} frentes, en orden de lo que más vale")
    s = m.lamina(titulo, "Plan de acción", _corto(plan.get("resumen") or "Los frentes en orden de urgencia.", 160))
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


# ── Piezas de la lámina de comité: título-conclusión, cifras y «qué dice» ──
PURPURA = "7C3AED"


def _md(texto: str, tam: float = 12, color: str = MUTED, fuerte: str = TINTA) -> list:
    """«Llevamos **48 M** de…» → partes de una línea, la negrita en color fuerte."""
    partes = str(texto or "").split("**")
    return [(t, {"tam": tam, "color": fuerte if i % 2 else color, "negrita": bool(i % 2)}) for i, t in enumerate(partes) if t]


def _plano(texto: str) -> str:
    return str(texto or "").replace("**", "")


def _que_dice(s, x, y, w, h, frases: list, titulo: str = "Qué dice", tam: float = 12):
    frases = [f for f in frases if f]
    if not frases:
        return
    _forma(s, x, y, w, h, PANEL)
    lineas = [[(titulo.upper(), {"tam": 10, "negrita": True, "color": _en_color(ACENTO)})], [("", {"tam": 4})]]
    for f in frases:
        lineas.append([("•  ", {"tam": tam, "color": _en_color(ACENTO), "negrita": True})] + _md(_corto(f, 230), tam))
        lineas.append([("", {"tam": 4})])
    _caja(s, x + Inches(0.2), y + Inches(0.14), w - Inches(0.4), h - Inches(0.2), lineas)


def _cifra_caja(s, x, y, w, h, valor: str, etiqueta: str, nota: str = "", tono: str = ""):
    color = {"bien": BUENO, "mal": MALO, "alerta": MEDIO}.get(tono, TINTA)
    _forma(s, x, y, w, h, PANEL)
    _forma(s, x, y, Inches(0.07), h, {"bien": BUENO, "mal": MALO, "alerta": MEDIO}.get(tono, _en_color(ACENTO)),
           forma=MSO_SHAPE.RECTANGLE)
    _caja(s, x + Inches(0.22), y + Inches(0.1), w - Inches(0.35), Inches(0.3), etiqueta, 11, False, MUTED)
    _caja(s, x + Inches(0.22), y + Inches(0.38), w - Inches(0.35), Inches(0.55), valor, 24, True, color)
    if nota:
        _caja(s, x + Inches(0.22), y + h - Inches(0.42), w - Inches(0.35), Inches(0.36), _corto(nota, 60), 10, False, MUTED)


def _resumen_ejecutivo(m: _Mazo, d: dict, puntos: list):
    if not puntos:
        return
    c = d["corte"]
    s = m.lamina(_plano(d["titular"]), "Resumen ejecutivo · lo que hay que saber",
                 (f"Corte {c['texto']} · quedan {c['restantes']} días del mes" if c["parcial"]
                  else f"{str(c['mes']).capitalize()} · mes cerrado"))
    y = Inches(1.95)
    alto = int((ALTO - Inches(2.6)) / max(len(puntos), 1))
    for i, p in enumerate(puntos, 1):
        circulo = _forma(s, MARGEN, y + Inches(0.05), Inches(0.5), Inches(0.5), _en_color(ACENTO), forma=MSO_SHAPE.OVAL)
        tf = circulo.text_frame
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER
        r = tf.paragraphs[0].add_run()
        r.text = str(i)
        r.font.size, r.font.bold, r.font.color.rgb = Pt(16), True, _rgb(BLANCO)
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        _caja(s, MARGEN + Inches(0.75), y, Inches(11.3), Inches(0.42), [_md(_corto(p["titulo"], 150), 16, TINTA, _en_color(ACENTO))])
        if p.get("texto"):
            _caja(s, MARGEN + Inches(0.75), y + Inches(0.42), Inches(11.3), Inches(0.36),
                  [_md(_corto(p["texto"], 190), 12, MUTED, TINTA)])
        y += alto


def _mes_en_curso(m: _Mazo, d: dict):
    """El mes que va corriendo: la curva acumulada (si hay datos diarios) o, si el archivo trae un corte por
    mes, el desglose con su semáforo contra lo normal a esta altura. Al lado, las cifras del tablero."""
    if not d["corte"]["parcial"]:
        return
    b, pdim = d["bloques"].get("curva"), d["bloques"].get("por_dim")
    if not b and not pdim:
        return
    c = d["corte"]
    if b:
        s = m.lamina(_plano(d["titular"]), f"El mes en curso · corte {c['texto']}",
                     f"{d['etiqueta']} acumulado día a día: este mes, lo esperado para la meta y el mes anterior")
        dias = list(range(1, int(b["dias_mes"]) + 1))
        cd = CategoryChartData()
        cd.categories = [str(x) for x in dias]
        act = dict(b["actual"])
        cd.add_series("Este mes", [act.get(x) for x in dias])
        series = [("Este mes", _en_color(ACENTO), False, 3.5)]
        if b["meta_curva"]:
            meta = dict(b["meta_curva"])
            cd.add_series("Lo esperado para la meta", [meta.get(x) for x in dias])
            series.append(("meta", "D9A21B", True, 2))
        if b["anterior"]:
            ant = dict(b["anterior"])
            cd.add_series(f"{str(b['nombre_anterior']).capitalize()}", [ant.get(x) for x in dias])
            series.append(("anterior", GRIS, True, 2))
        gf = s.shapes.add_chart(XL_CHART_TYPE.LINE, MARGEN, Inches(1.85), Inches(7.9), Inches(4.0), cd)
        ch = gf.chart
        valores = [v for v in list(act.values()) + [x for _, x in b["meta_curva"]] + [x for _, x in b["anterior"]] if v]
        _estilo_grafico(ch, _formato_eje(max(valores) if valores else 1), leyenda=True)
        from pptx.enum.dml import MSO_LINE_DASH_STYLE
        for serie, (_n, color, guion, ancho) in zip(ch.plots[0].series, series):
            serie.smooth = False
            serie.format.line.color.rgb = _rgb(color)
            serie.format.line.width = Pt(ancho)
            if guion:
                serie.format.line.dash_style = MSO_LINE_DASH_STYLE.DASH
        lectura = (b.get("lectura") or [])[:2]
    else:
        s = m.lamina(_plano(d["titular"]), f"El mes en curso · corte {c['texto']}",
                     (f"Cumplimiento de cada uno en lo que va del mes · verde: al día; ámbar: cerca; rojo: atrasado · "
                      f"los {pdim['n']}" if pdim["con_meta"] else f"Lo de cada uno en lo que va del mes · los {pdim['n']}"))
        filas = pdim["filas"][:12]
        cd = CategoryChartData()
        cd.categories = [_corto(f["nombre"], 26) for f in filas][::-1]
        if pdim["con_meta"]:
            vals = [float(str(f["valor"]).replace(" %", "").replace("%", "")) / 100 for f in filas][::-1]
            fmt = "0%"
        else:
            vals = [f["w"] for f in filas][::-1]
            fmt = "0"
        cd.add_series("Cumplimiento" if pdim["con_meta"] else d["etiqueta"], vals)
        gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, MARGEN, Inches(1.85),
                                Inches(7.9), min(Inches(4.0), Inches(0.36) * len(filas) + Inches(0.6)), cd)
        ch = gf.chart
        _estilo_grafico(ch, fmt)
        plot = ch.plots[0]
        plot.gap_width = 45
        plot.has_data_labels = True
        plot.data_labels.number_format = fmt
        plot.data_labels.number_format_is_linked = False
        plot.data_labels.font.size = Pt(10)
        for k, f in enumerate(filas[::-1]):
            pt = plot.series[0].points[k]
            pt.format.fill.solid()
            pt.format.fill.fore_color.rgb = _rgb({"bien": BUENO, "mal": MALO, "alerta": "D9A21B"}.get(f["tono"], _en_color(SERIE)))
        _sin_invertir(plot.series[0])
        lectura = (pdim.get("lectura") or [])[:2]
    _que_dice(s, MARGEN, Inches(5.85), Inches(7.9), Inches(1.15), lectura, "Qué dice", 11)
    x = MARGEN + Inches(8.2)
    w = ANCHO - MARGEN - x
    for k, kp in enumerate(d["kpis"][:4]):
        _cifra_caja(s, x, Inches(1.85) + k * Inches(1.3), w, Inches(1.18), kp["valor"], kp["etiqueta"], kp["nota"], kp["tono"])


def _por_grupos(m: _Mazo, g: dict):
    if not g or len([f for f in g["filas"] if f["nivel"] == 0]) < 2:
        return
    arriba = [f for f in g["filas"] if f["nivel"] == 0]
    con_meta = any(f.get("cumplimiento") is not None for f in arriba)
    en_curso = any(f.get("cumpl_en_curso") is not None for f in g["filas"])
    if con_meta:
        orden = sorted([f for f in arriba if f["cumplimiento"] is not None], key=lambda f: -f["cumplimiento"])
        titulo = (f"{orden[0]['nombre']} va en {orden[0]['cumplimiento']:.0%} de su meta; "
                  f"{orden[-1]['nombre']}, en {orden[-1]['cumplimiento']:.0%}") if len(orden) >= 2 else "Por grupos"
    else:
        orden = sorted([f for f in arriba if f["var"] is not None], key=lambda f: -f["var"])
        titulo = (f"{orden[0]['nombre']} crece {orden[0]['var']:+.0%}; {orden[-1]['nombre']} "
                  f"{'cae' if orden[-1]['var'] < 0 else 'sube'} {orden[-1]['var']:+.0%}") if len(orden) >= 2 else "Por grupos"
    niveles = " › ".join(map(str, g["niveles"]))
    s = m.lamina(titulo.replace("%", " %"), f"Por grupos · {niveles}",
                 f"{str(g['meses']['mes']).capitalize()} frente a {g['meses']['anterior']} · cada grupo con su subtotal y "
                 "sus miembros · la lectura compara con SU grupo"
                 + (f" · el mes en curso, contra lo normal hoy ({g['normal_hoy']:.0%})" if en_curso and g.get("normal_hoy")
                    else "") + " · el detalle completo, en la hoja «Por grupos» del Excel")
    # Filas: cada grupo y, si caben, sus miembros (hasta 3 por grupo).
    filas = [dict(g["total"], nombre="Total", nivel=-1, lectura="")]
    por_grupo = 2 if len(arriba) > 3 else 3
    for f in arriba[:6]:
        filas.append(f)
        hijos = [h for h in g["filas"] if h["nivel"] == 1 and h["ruta"][:1] == f["ruta"]]
        filas += hijos[:por_grupo]
    filas = filas[:13]
    cols = [("Grupo", 2.9), (str(g["meses"]["mes"]).capitalize(), 1.35), ("Cambio", 1.0)]
    if con_meta:
        cols += [("Meta", 1.1), ("Cumpl.", 0.95)]
    if en_curso:
        cols += [(f"{str(g['meses']['en_curso']).split(' ')[0].capitalize()} a la fecha", 1.3)]
    cols += [("Lectura", 0)]
    usado = sum(a for _, a in cols)
    cols[-1] = ("Lectura", 12.13 - usado)
    tabla = s.shapes.add_table(len(filas) + 1, len(cols), MARGEN, Inches(1.85), ANCHO - 2 * MARGEN,
                               Inches(0.34) * (len(filas) + 1)).table
    for j, (t, a) in enumerate(cols):
        tabla.columns[j].width = Inches(a)
        _celda(tabla.cell(0, j), t, 10.5, True, BLANCO, TINTA, PP_ALIGN.LEFT if j in (0, len(cols) - 1) else PP_ALIGN.RIGHT)
    tono = {"malo": MALO, "bueno": BUENO, "medio": MEDIO}
    for i, f in enumerate(filas, 1):
        grupo = f["nivel"] <= 0
        fondo = ("E8E7FB" if f["nivel"] < 0 else PANEL) if grupo else BLANCO
        nombre = ("    " if f["nivel"] > 0 else "") + _corto(f["nombre"], 40)
        valores = [(nombre, TINTA, PP_ALIGN.LEFT), (cifra(f["mes"]), TINTA, PP_ALIGN.RIGHT),
                   (cifra(f["var"], pct=True, signo=True), MUTED if f["var"] is None else (BUENO if f["var"] >= 0 else MALO),
                    PP_ALIGN.RIGHT)]
        if con_meta:
            c_ = f.get("cumplimiento")
            valores += [(cifra(f.get("meta")) if f.get("meta") else "—", TINTA, PP_ALIGN.RIGHT),
                        (cifra(c_, pct=True) if c_ is not None else "—",
                         MUTED if c_ is None else (BUENO if c_ >= 1 else MEDIO if c_ >= 0.95 else MALO), PP_ALIGN.RIGHT)]
        if en_curso:
            ce = f.get("cumpl_en_curso")
            valores += [(cifra(ce, pct=True) if ce is not None else "—",
                         tono.get(f.get("tono_en_curso"), MUTED), PP_ALIGN.RIGHT)]
        lectura = (f.get("lectura") or "").replace("En " + str(g["meses"]["mes"]).split(" ")[0] + ", ", "")
        lectura = lectura[:1].upper() + lectura[1:]
        valores += [(_corto(lectura, 70), tono.get(f.get("tono"), MUTED), PP_ALIGN.LEFT)]
        for j, (texto, color, alinear) in enumerate(valores):
            _celda(tabla.cell(i, j), texto, 10 if f["nivel"] > 0 else 10.5,
                   grupo or (j == len(valores) - 1 and bool(f.get("tono"))), color, fondo, alinear)


def _canales(m: _Mazo, L: dict, matriz: dict):
    if not L:
        return
    s = m.lamina(_plano(L["titular"]), f"Canales · por {matriz['canal']}", _plano(L["texto"]))
    cd = CategoryChartData()
    cd.categories = [p["nombre"] for p in L["peso"]]
    cd.add_series("Parte del total", [p["part"] for p in L["peso"]])
    gf = s.shapes.add_chart(XL_CHART_TYPE.DOUGHNUT, MARGEN, Inches(1.9), Inches(4.2), Inches(3.6), cd)
    ch = gf.chart
    ch.has_title = False
    ch.has_legend = True
    ch.legend.position = XL_LEGEND_POSITION.BOTTOM
    ch.legend.include_in_layout = False
    ch.legend.font.size = Pt(10)
    ch.plots[0].has_data_labels = True
    ch.plots[0].data_labels.number_format = "0%"
    ch.plots[0].data_labels.number_format_is_linked = False
    ch.plots[0].data_labels.font.size = Pt(10)
    paleta = [_en_color(ACENTO), "06B6D4", "F59E0B", _en_color(PURPURA), "64748B", "EC4899", "94A3B8"]
    for k, pt in enumerate(ch.plots[0].series[0].points):
        pt.format.fill.solid()
        pt.format.fill.fore_color.rgb = _rgb(paleta[k % len(paleta)])
    _sin_invertir(ch.plots[0].series[0])
    filas = [f for f in matriz["filas"] if f["crecimiento"] is not None]
    filas.sort(key=lambda f: -f["crecimiento"])
    cd2 = CategoryChartData()
    cd2.categories = [_corto(str(f["canal"]), 24) for f in filas][::-1]
    vals = [f["crecimiento"] / 100 for f in filas][::-1]
    cd2.add_series("Cambio", vals)
    gf2 = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, MARGEN + Inches(4.4), Inches(1.9), Inches(4.0),
                             min(Inches(3.6), Inches(0.5) * len(filas) + Inches(0.6)), cd2)
    ch2 = gf2.chart
    _estilo_grafico(ch2, "0%")
    plot = ch2.plots[0]
    plot.gap_width = 50
    plot.has_data_labels = True
    plot.data_labels.number_format = "+0%;-0%;0%"
    plot.data_labels.number_format_is_linked = False
    plot.data_labels.font.size = Pt(10)
    serie = plot.series[0]
    for k, v in enumerate(vals):
        pt = serie.points[k]
        pt.format.fill.solid()
        pt.format.fill.fore_color.rgb = _rgb(BUENO if v >= 0.01 else MALO if v <= -0.01 else GRIS)
    _sin_invertir(serie)
    from pptx.enum.chart import XL_TICK_LABEL_POSITION
    ch2.category_axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW
    x = MARGEN + Inches(8.7)
    w = ANCHO - MARGEN - x
    _que_dice(s, x, Inches(1.9), w, Inches(3.6), (L["lectura_rumbo"] or []) + (L["lectura_aporte"] or []), "Qué dice", 11)
    acciones = [f"**{_plano(a['titulo'])}**: {_plano(a['texto'])}" + (f" (≈ {a['monto']})" if a.get("monto") else "")
                for a in L["acciones"][:2]]
    _que_dice(s, MARGEN, Inches(5.7), ANCHO - 2 * MARGEN, Inches(1.25), acciones, "Qué hacer", 11)


def _finanzas(m: _Mazo, L: dict):
    if not L or L.get("margen") is None or not L.get("por_dim"):
        return
    s = m.lamina(_plano(L["titular"]), f"Finanzas · {L['mes']}", _plano(L["texto"]))
    for k, c in enumerate(L["cifras"][:4]):
        w = int((ANCHO - 2 * MARGEN - Inches(0.75)) / 4)
        _cifra_caja(s, MARGEN + k * (w + Inches(0.25)), Inches(1.9), w, Inches(1.15), c["valor"], c["etiqueta"], c["nota"],
                    c["tono"])
    pdim = L["por_dim"]
    filas = pdim["filas"][:10]
    cd = CategoryChartData()
    cd.categories = [_corto(f["nombre"], 24) for f in filas][::-1]
    vals = [float(f["valor"].replace(" %", "")) / 100 if f["valor"].endswith("%") else 0 for f in filas][::-1]
    cd.add_series("Margen", vals)
    gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, MARGEN, Inches(3.25), Inches(7.6), Inches(3.6), cd)
    ch = gf.chart
    _estilo_grafico(ch, "0%")
    plot = ch.plots[0]
    plot.gap_width = 50
    plot.has_data_labels = True
    plot.data_labels.number_format = "0%"
    plot.data_labels.number_format_is_linked = False
    plot.data_labels.font.size = Pt(10)
    for k, f in enumerate(filas[::-1]):
        pt = plot.series[0].points[k]
        pt.format.fill.solid()
        pt.format.fill.fore_color.rgb = _rgb({"mal": MALO, "bien": BUENO}.get(f["tono"], _en_color(SERIE)))
    _sin_invertir(plot.series[0])
    x = MARGEN + Inches(7.9)
    acciones = [f"**{_plano(a['titulo'])}**: {_plano(a['texto'])}" for a in L["acciones"][:3]]
    _que_dice(s, x, Inches(3.25), ANCHO - MARGEN - x, Inches(3.6), pdim["lectura"] + acciones, "Qué dice y qué hacer", 11)


def _proyeccion_nueva(m: _Mazo, L: dict, metrica_txt: str):
    """Lo real y lo estimado en columnas apiladas: el mes en curso, lo que lleva (lleno) y lo que le falta
    para su cierre (claro); los meses por venir, estimados. Misma lectura que la vista «🔮 Proyección»."""
    if not L or len(L["puntos"]) < 2:
        return
    s = m.lamina(_plano(L["titular"]), "Hacia dónde va", _corto(_plano(L["texto"]), 220))
    pts = L["puntos"]
    cd = CategoryChartData()
    cd.categories = [p["mes"] for p in pts]
    real = [p["valor"] if p["tipo"] == "real" else (p.get("lleva") if p["tipo"] == "en_curso" else None) for p in pts]
    est = [None if p["tipo"] == "real" else (p["valor"] - (p.get("lleva") or 0) if p["tipo"] == "en_curso" else p["valor"])
           for p in pts]
    cd.add_series("Real", real)
    cd.add_series("Estimado", est)
    gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_STACKED, MARGEN, Inches(1.85), Inches(8.2), Inches(5.0), cd)
    ch = gf.chart
    _estilo_grafico(ch, _formato_eje(max(p["valor"] for p in pts)), leyenda=True)
    ch.plots[0].gap_width = 45
    for serie, color in zip(ch.plots[0].series, (_en_color(SERIE), _en_color("C4B5FD"))):
        serie.format.fill.solid()
        serie.format.fill.fore_color.rgb = _rgb(color)
    x = MARGEN + Inches(8.5)
    w = ANCHO - MARGEN - x
    for k, c in enumerate(L["cifras"][:4]):
        _cifra_caja(s, x, Inches(1.85) + k * Inches(1.27), w, Inches(1.15), c["valor"], c["etiqueta"], c["nota"], c["tono"])


def _titulo_tendencia(principal: dict) -> str | None:
    serie = [v for v in (principal.get("serie") or {}).values() if v is not None]
    if len(serie) < 3:
        return None
    ultimo, promedio = serie[-1], sum(serie) / len(serie)
    if ultimo >= max(serie):
        return f"El último mes fue el mejor de los últimos {len(serie)}"
    dif = (ultimo / promedio - 1) if promedio else 0
    return f"El último mes está {abs(dif) * 100:.0f} % {'por encima' if dif >= 0 else 'por debajo'} del promedio de {len(serie)} meses"


# ── Punto de entrada ──────────────────────────────────────────────────────
def build_pptx_report(df: pd.DataFrame, schema: dict, dashboard: dict, filename: str, sheet: str,
                      scope_label: str = "", resultados_alertas: list | None = None,
                      comparacion: dict | None = None, workbook: dict | None = None, filtros: dict | None = None) -> bytes:
    """La presentación .pptx completa, en formato de comité: cada lámina con su título-conclusión (la
    frase que hay que llevarse), un gráfico nativo editable y «qué dice». Usa las MISMAS lecturas que
    la app (core/inicio, core/resumen_dia, core/grupos, core/comercial, core/finanzas,
    core/forecast.lectura_proyeccion), así que lo que se proyecta coincide con la pantalla y el Excel.
    `workbook`/`filtros` dejan cruzar las metas de un archivo aparte. Una lámina que no se puede armar
    se omite; nunca falla entera."""
    from ui import cache_datos as CD
    schema, dashboard = schema or {}, dashboard or {}
    analisis_df, analisis_schema = df, schema
    clave_datos = CD.firma(df, schema, None, None, None, "meses_largo", filename, sheet)
    try:
        largo = CD.meses_largo(clave_datos, df, schema, filename, sheet)
    except Exception:
        largo = None
    if largo is not None:
        analisis_df, analisis_schema = largo
    metrica = dashboard.get("primary_metric") if largo is None else None
    metrica_real = metrica if metrica in analisis_df.columns else None
    r = CD.fondo(analisis_df, analisis_schema, metrica_real)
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

    def seguro(fn, defecto=None):
        try:
            return fn()
        except Exception:
            import os
            if os.environ.get("PPT_DEPURAR"):
                import traceback
                traceback.print_exc()
            return defecto

    # Las lecturas de la app, una vez.
    ger = dashboard.get("gerencia") or {}
    col_metrica = r.get("metrica") if r.get("metrica") in analisis_df.columns else None
    fecha = ctx.get("columna")
    metas = None
    if largo is None and col_metrica and fecha:
        from core.resumen_dia import metas_disponibles
        metas = seguro(lambda: metas_disponibles(df, schema, col_metrica, fecha, workbook, sheet, filtros)[0])
    d = puntos = None
    if largo is None and col_metrica and fecha:
        from core.inicio import lo_que_tienes_que_saber
        d = seguro(lambda: CD.resumen_informe(df, schema, dashboard, metas, col_metrica, fecha))
        puntos = seguro(lambda: lo_que_tienes_que_saber(d, dashboard), []) if d else []

    titular = _plano(ger.get("titular") or (d or {}).get("titular") or "")
    _portada(m, f"Informe de {metrica_txt.lower()}" if principal else f"Informe · {sheet}",
             (cf["mes_largo"].capitalize() + " · " if cf["mes_largo"] else "") + str(sheet),
             f"{filename} · {scope_label or 'Hoja completa'} · Preparado el {datetime.now():%d/%m/%Y}", titular)

    if d:
        seguro(lambda: _resumen_ejecutivo(m, d, puntos))
        seguro(lambda: _mes_en_curso(m, d))
    g = None
    if largo is None and col_metrica:
        g = seguro(lambda: CD.grupos_principales(df, schema, col_metrica, metas))
    if principal and ctx:
        extra = []
        tot = (g or {}).get("total") or {}
        if tot.get("cumplimiento") is not None and principal.get("cumplimiento_mes") is None:
            c_ = tot["cumplimiento"]
            extra.append((cifra(c_, pct=True), f"Cumplimiento de la meta · {cf['mes_corto']}",
                          BUENO if c_ >= 1 else MEDIO if c_ >= CERCA_DE_META / 100 else MALO))
        if tot.get("cumpl_anio") is not None:
            c_ = tot["cumpl_anio"]
            extra.append((cifra(c_, pct=True), f"Cumplimiento {g['meses'].get('anio_meta') or 'del año'}",
                          BUENO if c_ >= 1 else MEDIO if c_ >= CERCA_DE_META / 100 else MALO))
        if tot.get("meta"):
            extra.append((cifra(tot["meta"]), f"Meta de {cf['mes_corto']}", None))
        seguro(lambda: _kpis(m, r, cf, principal, metrica_txt, _plano(ger.get("titular")) or None, extra))
        seguro(lambda: _tendencia(m, principal, metrica_txt, cf))
    if g:
        seguro(lambda: _por_grupos(m, g))
    seguro(lambda: _cada_uno(m, r, cf, metrica_txt))
    if largo is None:
        from core.comercial import lectura_canales, matriz_comercial
        matriz = seguro(lambda: matriz_comercial(df, schema, metrica=col_metrica))
        if matriz:
            seguro(lambda: _canales(m, lectura_canales(matriz), matriz))
    seguro(lambda: _movimientos(m, r, cf))
    seguro(lambda: _mezcla(m, r, metrica_txt))
    seguro(lambda: _importante(m, r))
    if largo is None:
        clave_fin = CD.firma(df, schema, dashboard.get("primary_metric"), fecha, "finanzas")
        seguro(lambda: _finanzas(m, CD.lectura_financiera(clave_fin, df, schema, dashboard)))
    seguro(lambda: _frente_al_mes_pasado(m, comparacion))
    seguro(lambda: _alertas(m, resultados_alertas))
    if largo is None and col_metrica:
        clave_proy = CD.firma(df, schema, col_metrica, fecha, None, "proyeccion", CD.firma_tabla(metas))
        proyeccion = seguro(lambda: CD.lectura_proyeccion(clave_proy, df, schema, col_metrica, metas))
        seguro(lambda: _proyeccion_nueva(m, proyeccion, metrica_txt))
    else:
        seguro(lambda: _proyeccion(m, analisis_df, analisis_schema, r, metrica_txt, cf))
    plan = seguro(lambda: __import__("ui.report_secciones", fromlist=["calcular_planes"]).calcular_planes(
        df, schema, dashboard), {}) or {}
    seguro(lambda: _plan(m, plan))
    if len(m.prs.slides) == 1:
        m.lamina("Sin comparaciones", "Aviso", r.get("aviso") or "El archivo no da para un informe por meses.")
    return m.guardar()


def nombre_archivo(sheet: str) -> str:
    base = re.sub(r"[^A-Za-z0-9_-]+", "_", str(sheet)).strip("_") or "datos"
    return f"presentacion_{base}_{datetime.now():%Y-%m-%d}.pptx"
