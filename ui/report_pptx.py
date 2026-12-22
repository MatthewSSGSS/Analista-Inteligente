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

from core.diagnostics import miles
from core.gramatica import singular

import io
import re
from datetime import datetime

import pandas as pd
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_MARKER_STYLE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

from core import historial as H
from core.explorador import calculo_automatico
from core.inicio import tono_cumplimiento
from ui.report_estilo_excel import espanol, ordenar, personas_del_archivo, responsable, separar_plan
from ui.report_estilo_pptx import narrar, terminar
from ui.components.colores import tono as _en_color

TINTA, MUTED, LINEA, PANEL, BLANCO = "131826", "5B6473", "D8DCE6", "F1F3F7", "FFFFFF"
SERIE, GRIS, ACENTO = "4F46E5", "9AA4B2", "4F46E5"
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
    elif a >= 1e3:
        t = f"{a / 1e3:.1f} mil"
    elif a >= 100 or float(a).is_integer():
        t = miles(a)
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
    tf.auto_size = None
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
            run.text = espanol(str(parte))
            f = run.font
            f.size = Pt(estilo.get("tam", tam))
            f.bold = estilo.get("negrita", negrita)
            f.italic = estilo.get("italica", italica)
            f.color.rgb = _rgb(estilo.get("color", color))
    if tb.text and tam > 9:
        narrar(slide, tb.text)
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
        self.colores = {}
        self.personas = None      # nombres de personas del archivo: el «quién» de una acción (responsable)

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
        for lamina in self.prs.slides:
            terminar(lamina, cifra)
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
    """«450 M», no «450,0 M»: el decimal solo cuando la escala es chica (1,5 M) y sin él los rótulos se repetirían."""
    a = abs(maximo or 0)
    for base, formato in ((1e9, ',,," mil M"'), (1e6, ',," M"'), (1e3, '," mil"')):
        if a >= base:
            return ("#,##0.0" if a / base < 3 else "#,##0") + formato
    return "#,##0"


def _mes_breve(p) -> str:
    """«ene 25»: con 13 meses en el eje, «ene 2025» se parte en dos renglones."""
    texto = H.mes_txt(str(p), True)
    return texto[:-4] + texto[-2:] if texto[-4:].isdigit() else texto


# ── Láminas ───────────────────────────────────────────────────────────────
def _tarjetas(d):
    total = d.get("total", {})
    if not total:
        return []
    lista = [(cifra(total["real"]), d["etiqueta"], "Al corte", "")]
    for k, etiqueta in (("var_anterior", "Vs. mes anterior"), ("var_aa", "Vs. año pasado")):
        valor = total.get(k)
        if valor is not None:
            lista.append((cifra(valor, True, True), etiqueta, "Al mismo día", tono_cumplimiento(1 + valor)))
    if total.get("meta"):
        esperado = d["anillo"]["esperado"] or 1
        lista.append((cifra(total["cumplimiento"], True), "Avance de meta", f"Previsto {esperado:.0%}",
                      tono_cumplimiento(total["cumplimiento"] / esperado)))
    return lista


def _portada(m, titulo, subtitulo, detalle, titular, tarjetas):
    s = m.prs.slides.add_slide(m.prs.slide_layouts[6])
    _forma(s, 0, 0, ANCHO, ALTO, TINTA, forma=MSO_SHAPE.RECTANGLE)
    _forma(s, Inches(8.6), 0, ANCHO - Inches(8.6), ALTO, _en_color("3730A3"), forma=MSO_SHAPE.RECTANGLE)
    _forma(s, MARGEN, Inches(1.18), Inches(1.1), Inches(0.09), _en_color(ACENTO), forma=MSO_SHAPE.RECTANGLE)
    _caja(s, MARGEN, Inches(1.58), Inches(7.6), Inches(0.35), "COMITÉ   /   INFORME EJECUTIVO", 13, True, "CCD4E7")
    _caja(s, MARGEN, Inches(2.1), Inches(7.7), Inches(1.3), titulo, 42, True, BLANCO)
    _caja(s, MARGEN, Inches(3.47), Inches(7.7), Inches(0.72), subtitulo, 19, False, "CCD4E7")
    _caja(s, MARGEN, Inches(4.65), Inches(7.5), Inches(1.35), titular, 20, True, BLANCO)
    _caja(s, MARGEN, Inches(6.62), Inches(7.6), Inches(0.55), detalle, 11, False, "CCD4E7")
    for i, tarjeta in enumerate(tarjetas[:4]):
        y = 3.75 - min(len(tarjetas), 4) * 0.8 + i * 1.6
        _cifra_caja(s, Inches(9.05), Inches(y), Inches(3.8), Inches(1.41), *tarjeta)


def _fila_tarjetas(s, tarjetas):
    ancho = (ANCHO - 2 * MARGEN + Inches(0.2)) // len(tarjetas)
    for k, tarjeta in enumerate(tarjetas):
        _cifra_caja(s, MARGEN + k * ancho, Inches(1.85), ancho - Inches(0.2), Inches(1.48), *tarjeta)


def _kpis(m, r, cf, principal, metrica_txt):
    cambio = principal.get("vs_mes_anterior")
    titulo = f"{cf['mes_largo'].capitalize()} cerró en {cifra(principal['mes'])}"
    if cambio is not None:
        titulo += f" ({cifra(cambio, True, True)} frente a {cf['mes_a']})"
    s = m.lamina(titulo, f"Cifras clave · {metrica_txt}", "Comparación entre meses completos")
    tarjetas = [(cifra(principal["mes"]), metrica_txt, cf["mes_corto"], "")]
    for clave, etiqueta in (("vs_mes_anterior", f"Vs. {cf['mes_a']}"), ("vs_anio_pasado", f"Vs. {cf['mes_ly']}"),
                            ("acumulado_vs", "Acumulado interanual"), ("cumplimiento_mes", "Cumplimiento")):
        v = principal.get(clave)
        meta = clave == "cumplimiento_mes"
        if v is None:
            continue
        dato = cifra(v, True, not meta)
        if dato not in {t[0] for t in tarjetas}:
            base = v if meta else 1 + (-v if principal.get("peor_si_sube") else v)
            tarjetas.append((dato, etiqueta, "", tono_cumplimiento(base)))
    _fila_tarjetas(s, tarjetas)
    serie = [(H.mes_txt(str(p), True), v) for p, v in principal["serie"].items() if pd.notna(v)][-6:]
    if not serie:
        return
    otros = [t for t in r["tablero"] if t is not principal][:3]
    cd = CategoryChartData()
    cd.categories = [p for p, _ in serie]
    cd.add_series(metrica_txt, [v for _, v in serie])
    ch = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, MARGEN, Inches(3.72),
                            Inches(7.8 if otros else 12), Inches(3.0), cd).chart
    _estilo_grafico(ch, _formato_eje(max(abs(v) for _, v in serie)))
    if min(v for _, v in serie) >= 0:
        ch.value_axis.minimum_scale = 0      # una barra que no parte de cero exagera la diferencia
    barras = ch.series[0]
    barras.format.fill.solid()
    barras.format.fill.fore_color.rgb = _rgb(_en_color(ACENTO))
    barras.invert_if_negative = False
    for k, t in enumerate(otros):
        nota = cifra(t.get("vs_mes_anterior"), True, True)
        _cifra_caja(s, Inches(8.8), Inches(3.55 + k * 1.13), Inches(3.9), Inches(1.05),
                    cifra(t["mes"]), t["metrica"] + "   ·   " + nota)


def _celda(celda, texto, tam, negrita, color, fondo, alinear=PP_ALIGN.LEFT):
    celda.fill.solid()
    celda.fill.fore_color.rgb = _rgb(fondo)
    celda.margin_left = celda.margin_right = Inches(0.05)
    celda.margin_top = celda.margin_bottom = Inches(0.03)
    tf = celda.text_frame
    tf.word_wrap = True
    tf.auto_size = None
    p = tf.paragraphs[0]
    p.alignment = alinear
    p.text = ""
    run = p.add_run()
    run.text = espanol(str(texto))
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
    cd.categories = [_mes_breve(p) for p in meses]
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
    # Seis hallazgos con la misma acción se leen como uno: «bajo la meta de forma sostenida: A, B y C».
    agrupados = {}
    for h in hall:
        clave = (h["severidad"], h.get("accion") or "", re.sub(r"^[^:]+:\s*\S+(\s\S+)?\s", "", h["titulo"]))
        agrupados.setdefault(clave, []).append(h)
    hall = []
    for (sev, accion, resto), grupo in agrupados.items():
        if len(grupo) == 1 or not resto:
            hall.extend(grupo)
            continue
        nombres = [re.sub(r"\s" + re.escape(resto) + "$", "", g["titulo"]).split(": ", 1)[-1] for g in grupo]
        quienes = ", ".join(nombres[:3]) + (f" y {len(nombres) - 3} más" if len(nombres) > 3 else "")
        hall.append(dict(grupo[0], titulo=f"{len(nombres)} {resto}: {quienes}", quienes=nombres))
    filas = hall[:5] if calidad else hall[:6]
    for h in filas:
        etiqueta, color, fondo = _PRIORIDAD.get(h["severidad"], _PRIORIDAD["baja"])
        _pastilla(s, MARGEN, y + Inches(0.06), etiqueta, color, fondo)
        _caja(s, MARGEN + Inches(1.25), y, Inches(10.9), Inches(0.36), _corto(h["titulo"], 120), 15, True, TINTA)
        _caja(s, MARGEN + Inches(1.25), y + Inches(0.36), Inches(10.9), Inches(0.36),
              [[("Qué hacer: ", {"negrita": True, "color": TINTA, "tam": 12}),
                (_corto(h.get("accion") or "", 150), {"tam": 12, "color": MUTED})]])
        if h.get("quienes"):
            narrar(s, f"{h['titulo'].split(':')[0]}: {', '.join(h['quienes'])}.")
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


def _cada_uno(m, r, cf, metrica_txt):
    info = _dimension_principal(r)
    if not info:
        return
    tabla = ordenar(info["tabla"])
    con_meta = "cumplimiento_mes" in tabla and tabla.cumplimiento_mes.notna().any()
    clave = "cumplimiento_mes" if con_meta else "vs_mes_anterior"
    if clave not in tabla:
        return
    filas = tabla.dropna(subset=[clave]).sort_values(clave, ascending=False)
    if filas.empty:
        return
    primero = filas.iloc[0]
    criterio = "de su meta" if con_meta else f"frente a {cf['mes_a']}"
    n = len(tabla)
    if con_meta:
        llegan = int((filas[clave] >= 1).sum())
        cabeza = (f"Ninguno de los {n} llega a su meta" if not llegan else
                  f"Todos los {n} llegan a su meta" if llegan == len(filas) else f"{llegan} de {n} llegan a su meta")
        titulo = f"{cabeza}; el mejor, {primero.segmento}, va en {cifra(primero[clave], True)}"
    else:
        suben = int((filas[clave] > 0).sum())
        titulo = (f"{suben} de {n} crecen {criterio}; {primero.segmento} lidera con "
                  f"{cifra(primero[clave], True, True)}")
    if len(filas) > 8:
        filas = pd.concat([filas.head(4), filas.tail(4)])
    marca = "La marca oscura indica el 100 % de la meta propia." if con_meta else "Cambio frente al cierre anterior."
    s = m.lamina(titulo, f"Cómo va cada uno · {info['etiqueta']} · {cf['mes_corto']}",
                 f"{metrica_txt}   ·   {len(filas)} de {n}   ·   {marca}")
    cd = CategoryChartData()
    cd.categories = [_corto(nombre, 24) for nombre in filas.segmento][::-1]
    valores = filas[clave].to_list()[::-1]
    if con_meta:
        # Barra apilada con una marca estrecha centrada en el 100 % de la meta de cada persona.
        cd.add_series("Cumplimiento", [min(v, 0.995) for v in valores])
        cd.add_series("Distancia", [max(0, 0.995 - v) for v in valores])
        cd.add_series("Meta propia", [0.01] * len(valores))
        cd.add_series("Excedente", [max(0, v - 1.005) for v in valores])
    else:
        cd.add_series("Cambio", valores)
    tipo = XL_CHART_TYPE.BAR_STACKED if con_meta else XL_CHART_TYPE.BAR_CLUSTERED
    ch = s.shapes.add_chart(tipo, MARGEN, Inches(1.87), Inches(7.8), Inches(4.97), cd).chart
    _estilo_grafico(ch, '0" "%')
    from pptx.enum.chart import XL_TICK_LABEL_POSITION
    ch.category_axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW
    ch.plots[0].gap_width = 70
    if min(valores) >= 0:
        ch.value_axis.minimum_scale = 0
    for serie, color in zip(ch.series, (_en_color(ACENTO), "E7EBF3", TINTA, _en_color(ACENTO))):
        serie.invert_if_negative = False
        serie.format.fill.solid()
        serie.format.fill.fore_color.rgb = _rgb(color)
    alto = 4.58 / len(filas)
    for k, (_, f) in enumerate(filas.iterrows()):
        y = Inches(1.89 + (k + 0.5) * alto - 0.2)
        v = f[clave]
        tono = tono_cumplimiento(v if con_meta else 1 + v)
        color, etiqueta = _semaforo(tono)
        _caja(s, Inches(8.6), y, Inches(1.16), Inches(0.37), cifra(v, True, not con_meta), 14, True, color)
        _caja(s, Inches(9.78), y, Inches(1.46), Inches(0.37), etiqueta, 12, True, color)
        if pd.notna(f.get("participacion")):
            _caja(s, Inches(11.3), y, Inches(1.48), Inches(0.37), f"Pesa {cifra(f.participacion, True)}",
                  11, False, MUTED)
        narrar(s, f"{f.segmento} registra {cifra(v, True, not con_meta)} {criterio}.")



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
    s = m.lamina(f"Hay {len(dejaron)} casos sin registro y {len(caen) + len(suben)} con cambio de ritmo",
                 "Quién se movió · movimientos",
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
    mayor = max((("del volumen", t["volumen"]), ("de la mezcla", t["mezcla"]), ("del precio", t["precio"])),
                key=lambda z: abs(z[1] or 0))
    s = m.lamina(f"El cambio de {cifra(t['cambio'], signo=True)} vino sobre todo {mayor[0]} "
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
                                                 + (f" (por {singular(mx['mezcla_por'])})" if mx.get("mezcla_por") else "")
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
    nuevos = [h for h in comp["nuevos"] if h["tipo"] in H.PROBLEMAS]
    resueltos = comp["resueltos"]
    siguen = [h for h in comp["siguen"] if h["tipo"] in H.PROBLEMAS]
    if not (nuevos or resueltos or siguen):
        indicadores = [i for i in comp.get("indicadores", []) if i.get("antes") is not None and i.get("ahora") is not None]
        if indicadores:
            s = m.lamina("No aparecen problemas nuevos entre los dos cierres", "Mes a mes", resumen)
            for i, dato in enumerate(indicadores[:4]):
                y = Inches(2.05 + i * 1.16)
                _caja(s, MARGEN, y, Inches(4.2), Inches(0.75), dato["metrica"], 18, True)
                detalle = f"{cifra(dato['antes'])}   →   {cifra(dato['ahora'])}"
                _caja(s, Inches(5), y, Inches(7), Inches(0.75), detalle, 21, True, _en_color(ACENTO))
        return
    s = m.lamina(resumen[:1].upper() + resumen[1:], "Mes a mes",
                 f"Frente al informe de {H.mes_txt(comp['anterior']['mes'])}")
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
    s = m.lamina(f"Se activaron {len(disparadas)} alertas del área", "Alertas del área",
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
    filas_mes = [f for f in proy["filas"] if f["tipo"] in {"mes", "en_curso"}][:3]
    s = m.lamina(f"El próximo cierre se estima en {cifra(filas_mes[0]['estimado'])}", "Hacia dónde va",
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


def _plan(m, plan):
    planes = plan.get("planes", [])[:3]
    if not planes:
        return
    primero = planes[0]
    valor = f" (vale {cifra(primero['impacto'])} al mes)" if primero.get("impacto") else ""
    titulo = f"Primero: {primero['titulo'][0].lower()}{primero['titulo'][1:]}{valor}"
    if (primero.get("casos") or [{}])[0].get("nombre"):
        titulo = f"Primero: {primero['titulo'][0].lower()}{primero['titulo'][1:]} en {primero['casos'][0]['nombre']}{valor}"
    s = m.lamina(titulo, "Plan de acción", f"{len(planes)} frentes en orden de atención · controles para la próxima revisión")
    for i, p in enumerate(planes):
        y = Inches(1.95 + 1.64 * i)
        _forma(s, MARGEN, y, ANCHO - 2 * MARGEN, Inches(1.45), PANEL)
        _caja(s, Inches(0.86), y + Inches(0.22), Inches(3.1), Inches(0.77), p["titulo"], 16, True)
        _caja(s, Inches(0.86), y + Inches(1.02), Inches(3.1), Inches(0.33), responsable(p, m.personas), 12, True,
              _en_color(ACENTO))
        paso = (p.get("pasos") or [p.get("situacion")])[0]
        _caja(s, Inches(4.1), y + Inches(0.19), Inches(5.45), Inches(1.12), paso, 14)
        medida = p.get("medir")
        if p.get("casos"):
            semanal = sum(c["semanal"] for c in p["casos"])
            medida = f"+{cifra(semanal)} por semana"
        _caja(s, Inches(9.85), y + Inches(0.21), Inches(2.54), Inches(1.03), medida, 14, True, _en_color(ACENTO))
        narrar(s, p.get("situacion"), *(p.get("pasos") or []), p.get("medir"))


def _decisiones(m, plan):
    planes = plan.get("planes", [])[:3]
    if not planes:
        return
    s = m.lamina("Acordar responsables y revisar el avance semanal", "Decisiones para el comité",
                 "Responsables propuestos. El valor mensual indica la brecha a recuperar, sin sumar casos.")
    for i, p in enumerate(planes):
        y = Inches(2.0 + i * 1.53)
        casos = p.get("casos") or []
        decision = (f"Acordar una meta mensual de {cifra(casos[0]['objetivo'])}" if len(casos) == 1
                    else (p.get("pasos") or [p["titulo"]])[0])
        _forma(s, MARGEN, y, Inches(0.74), Inches(0.74), _en_color(ACENTO))
        _caja(s, MARGEN, y, Inches(0.74), Inches(0.74), f"{i + 1:02}", 17, True, BLANCO,
              PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
        _caja(s, Inches(1.63), y, Inches(7.43), Inches(0.77), decision, 18, True)
        _caja(s, Inches(1.63), y + Inches(0.81), Inches(7.45), Inches(0.4),
              _quien(responsable(p, m.personas)), 14, True, _en_color(ACENTO))
        valor = cifra(p["impacto"]) if p.get("impacto") else "Sin estimar"
        _cifra_caja(s, Inches(9.6), y, Inches(3.1), Inches(1.19), valor, "Valor mensual")
        narrar(s, p["titulo"], p.get("medir"))


def _quien(nombre: str) -> str:
    return nombre if nombre.startswith("Responsable de") else f"Responsable propuesto  ·  {nombre}"


def _controles(m, controles):
    if not controles:
        return
    s = m.lamina("Validar los registros señalados antes de actuar", "Anexo · Calidad del dato",
                 "Son indicios para revisar con el archivo original.")
    for i, p in enumerate(controles[:3]):
        y = Inches(2 + i * 1.55)
        _caja(s, MARGEN, y, Inches(3.55), Inches(1.22), p["titulo"], 17, True, _en_color(ACENTO))
        _caja(s, Inches(4.3), y, Inches(8.42), Inches(1.25),
              [p.get("situacion"), (p.get("pasos") or [""])[0]], 14)


def _aportes(m, d):
    mov = ((d or {}).get("bloques") or {}).get("movimientos")
    if not mov:
        return
    s = m.lamina(espanol(_plano(mov["lectura"][0])), f"Quién se movió · {mov['dim']}",
                 f"Cambio frente a {mov['contra']} · {mov['como']} · verde suma, rojo resta")
    filas = list(mov.get("suben") or []) + list(mov.get("bajan") or [])
    valores = [_numero_corto(f["delta"]) for f in filas]
    if filas and all(v is not None for v in valores):
        orden = sorted(zip(filas, valores), key=lambda z: z[1])
        cd = CategoryChartData()
        cd.categories = [_corto(f["nombre"], 26) for f, _ in orden]
        cd.add_series("Cambio", [v for _, v in orden])
        ch = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, MARGEN, Inches(1.9), Inches(8.2), Inches(4.9), cd).chart
        fmt = _formato_eje(max(abs(v) for _, v in orden))
        _estilo_grafico(ch, fmt)
        from pptx.enum.chart import XL_TICK_LABEL_POSITION
        ch.category_axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW
        plot = ch.plots[0]
        plot.gap_width = 60
        plot.has_data_labels = True
        plot.data_labels.number_format = fmt.replace("#,##0", "+#,##0", 1) + ";" + fmt.replace("#,##0", "-#,##0", 1)
        plot.data_labels.number_format_is_linked = False
        plot.data_labels.font.size = Pt(12)
        plot.data_labels.font.bold = True
        serie = plot.series[0]
        serie.invert_if_negative = False
        for k, (_, v) in enumerate(orden):
            punto = serie.points[k]
            punto.format.fill.solid()
            punto.format.fill.fore_color.rgb = _rgb(BUENO if v >= 0 else MALO)
        _sin_invertir(serie)
        x = Inches(9.2)
    else:
        x = MARGEN
    lineas = []
    for clave, titulo in (("suben", "Empujan"), ("bajan", "Frenan")):
        if mov.get(clave):
            lineas.append([(titulo, {"negrita": True, "color": _en_color(ACENTO), "tam": 15})])
            for f in mov[clave]:
                lineas.append([(f"{f['nombre']}  ", {"negrita": True}),
                               (f"{espanol(f['delta'])} ({f['var']})", {"color": MUTED})])
            lineas.append([("", {"tam": 6})])
    _forma(s, x, Inches(1.95), ANCHO - MARGEN - x, Inches(4.7), PANEL)
    _caja(s, x + Inches(0.25), Inches(2.15), ANCHO - MARGEN - x - Inches(0.5), Inches(4.3), lineas, 13)


def _numero_corto(texto):
    """«+8.8M» → 8 800 000; «-541.6K» → -541 600 (las cifras de los motores vienen escritas así)."""
    import re as _re
    t = str(texto or "").replace(" ", "").replace("\u2212", "-")
    hallado = _re.fullmatch(r"([+-]?)(\d+(?:[.,]\d+)?)(milM|M|K|mil)?", t)
    if not hallado:
        return None
    signo, num, suf = hallado.groups()
    v = float(num.replace(",", ".")) * {"milM": 1e9, "M": 1e6, "K": 1e3, "mil": 1e3, None: 1}[suf]
    return -v if signo == "-" else v


def _causa(m, ger):
    datos = [f for f in ger.get("frases", []) if f]
    if not datos:
        return
    s = m.lamina(datos[0], "Por qué cambió", ger.get("titular"))
    _que_dice(s, MARGEN, Inches(2), ANCHO - 2 * MARGEN, Inches(4.5), datos[1:] or datos, "Aportes al cambio", 17)


def _avisos(m, alertas):
    if not alertas:
        return
    s = m.lamina(f"Conviene revisar {len(alertas)} señales de desempeño", "Alertas del periodo", "Señales comerciales del panel para revisar en el siguiente corte")
    for i, (titulo, texto) in enumerate(alertas[:3]):
        y = Inches(1.95 + i * 1.62)
        _caja(s, MARGEN, y, Inches(3.7), Inches(1.35), titulo, 16, True, _en_color(ACENTO))
        _caja(s, Inches(4.55), y, Inches(8.1), Inches(1.4), texto, 15)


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


def _semaforo(tono):
    return {"bien": (BUENO, "● Bien"), "mal": (MALO, "● Mal"),
            "alerta": (MEDIO, "● En riesgo")}.get(tono, (_en_color(ACENTO), ""))


def _cifra_caja(s, x, y, w, h, valor, etiqueta, nota="", tono=""):
    color, estado = _semaforo(tono)
    _forma(s, x, y, w, h, PANEL)
    _forma(s, x, y, Inches(0.065), h, color, forma=MSO_SHAPE.RECTANGLE)
    _caja(s, x + Inches(0.19), y + Inches(0.07), w - Inches(0.31), Inches(0.27), etiqueta, 11, True, MUTED)
    _caja(s, x + Inches(0.19), y + Inches(0.35), w - Inches(0.31), Inches(0.47), valor, 24, True, color)
    pie = "   ·   ".join(x for x in (estado, nota) if x)
    if pie:
        _caja(s, x + Inches(0.19), y + h - Inches(0.31), w - Inches(0.3), Inches(0.28), pie, 11, True, color)


def _resumen_ejecutivo(m: _Mazo, d: dict, puntos: list):
    if not puntos:
        return
    c = d["corte"]
    s = m.lamina(_plano(d["titular"]), "Resumen ejecutivo · lo que hay que saber",
                 (f"Corte {c['texto']} · quedan {c['restantes']} días del mes" if c["parcial"]
                  else f"{str(c['mes']).capitalize()} · mes cerrado"))
    _fila_tarjetas(s, _tarjetas(d))
    for p in puntos:
        narrar(s, p["titulo"], p.get("texto"))
    frases = puntos[1:4] if len(puntos) >= 4 else puntos[:3]
    for i, p in enumerate(frases):
        y = Inches(3.65 + i * 1.05)
        _caja(s, MARGEN, y, Inches(0.72), Inches(0.6), f"0{i + 1}", 22, True, _en_color(ACENTO))
        _caja(s, Inches(1.43), y, Inches(11.17), Inches(0.85), p["titulo"], 18, True)


def _mes_en_curso(m: _Mazo, d: dict):
    """El mes que va corriendo: la curva acumulada (si hay datos diarios) o, si el archivo trae un corte por
    mes, el desglose con su semáforo contra lo normal a esta altura. Al lado, las cifras del tablero."""
    if not d["corte"]["parcial"]:
        return
    b, pdim = d["bloques"].get("curva"), d["bloques"].get("por_dim")
    if not b and not pdim:
        return
    c = d["corte"]
    t = d["total"]
    titulo = (f"Faltan {cifra(t['por_dia'])} por día para alcanzar la meta" if t.get("por_dia")
              else f"El acumulado al {c['texto']} alcanza {cifra(t['real'])}")
    if b:
        s = m.lamina(titulo, f"El mes en curso · corte {c['texto']}",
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
        s = m.lamina(titulo, f"El mes en curso · corte {c['texto']}",
                     (f"Cumplimiento de cada uno en lo que va del mes · verde: al día; ámbar: cerca; rojo: atrasado · "
                      f"los {pdim['n']}" if pdim["con_meta"] else f"Lo de cada uno en lo que va del mes · los {pdim['n']}"))
        filas = pdim["filas"][:12]
        cd = CategoryChartData()
        cd.categories = [_corto(f["nombre"], 26) for f in filas][::-1]
        if pdim["con_meta"]:
            vals = [float(str(f["valor"]).replace(" %", "").replace("%", "")) / 100 for f in filas][::-1]
            fmt = '0" "%'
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
    s = m.lamina(titulo, f"Por grupos · {niveles}",
                 f"{str(g['meses']['mes']).capitalize()} frente a {g['meses']['anterior']} · {len(arriba)} grupos"
                 + (f" · lo normal hoy es {g['normal_hoy']:.0%}" if en_curso and g.get("normal_hoy") else ""))
    # Filas: cada grupo y, debajo, quien va más atrás en él (contra su meta, si no contra su mes anterior).
    miembros, padre = {}, None
    for f in g["filas"]:
        if f["nivel"] == 0:
            padre = f["nombre"]
        elif f["nivel"] == 1 and padre is not None:
            miembros.setdefault(padre, []).append(f)
    clave_m = "cumplimiento" if con_meta else "var"
    filas = [dict(g["total"], nombre="Total", nivel=-1, lectura="")]
    grupos_vistos = (orden or arriba)[:10]
    for f in grupos_vistos:
        filas.append(f)
        hijos = [h for h in miembros.get(f["nombre"], []) if h.get(clave_m) is not None]
        if hijos and len(hijos) > 1 and len(grupos_vistos) <= 6:
            atras = min(hijos, key=lambda h: h[clave_m])
            filas.append(dict(atras, nombre=f"↳ más atrás: {atras['nombre']}"))
    cols = [("Grupo", 2.55), ("Cierre", 1.36), ("Cambio", 1.14)]
    if con_meta:
        cols += [("Meta", 1.22), ("Cumpl.", 1.12)]
    if en_curso:
        cols += [("Meta a la fecha", 1.65)]
    cols += [("Lectura", 0)]
    usado = sum(a for _, a in cols)
    cols[-1] = ("Lectura", 12.13 - usado)
    tabla = s.shapes.add_table(len(filas) + 1, len(cols), MARGEN, Inches(1.85), ANCHO - 2 * MARGEN,
                               Inches(0.41) * (len(filas) + 1)).table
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
                         MUTED if c_ is None else (BUENO if c_ >= 1 else MEDIO if c_ >= 0.9 else MALO), PP_ALIGN.RIGHT)]
        if en_curso:
            ce = f.get("cumpl_en_curso")
            valores += [(cifra(ce, pct=True) if ce is not None else "—",
                         tono.get(f.get("tono_en_curso"), MUTED), PP_ALIGN.RIGHT)]
        base = f.get("cumplimiento")
        if base is None and f.get("var") is not None:
            base = 1 + f["var"]
        color, texto = _semaforo(tono_cumplimiento(base))
        valores += [(texto, color, PP_ALIGN.LEFT)]
        for j, (texto, color, alinear) in enumerate(valores):
            _celda(tabla.cell(i, j), texto, 10 if f["nivel"] > 0 else 10.5,
                   grupo or (j == len(valores) - 1 and bool(f.get("tono"))), color, fondo, alinear)


def _canales(m: _Mazo, L: dict, matriz: dict):
    if not L or not L["peso"]:
        return
    s = m.lamina(_plano(L["titular"]), f"Canales · por {singular(matriz['canal'])}", _plano(L["texto"]))
    cd = CategoryChartData()
    cd.categories = [p["nombre"] for p in L["peso"]]
    cd.add_series("Parte del total", [p["part"] for p in L["peso"]])
    gf = s.shapes.add_chart(XL_CHART_TYPE.DOUGHNUT, MARGEN, Inches(1.9), Inches(4.2), Inches(3.6), cd)
    ch = gf.chart
    ch.has_title = False
    ch.has_legend = False
    plot = ch.plots[0]
    plot.has_data_labels = True
    etiquetas = plot.data_labels
    etiquetas.show_category_name = True
    etiquetas.show_percentage = True
    etiquetas.show_value = False
    etiquetas.number_format = '0" "%'
    etiquetas.number_format_is_linked = False
    etiquetas.font.size = Pt(10)
    etiquetas.font.bold = True
    etiquetas.font.color.rgb = _rgb(BLANCO)
    paleta = [_en_color(ACENTO), "0E7490", "475569", _en_color(PURPURA), "155E75", "865185", "64748B"]
    colores = {str(p["nombre"]): paleta[i % len(paleta)] for i, p in enumerate(L["peso"])}
    m.colores.update(colores)
    for k, pt in enumerate(ch.plots[0].series[0].points):
        pt.format.fill.solid()
        pt.format.fill.fore_color.rgb = _rgb(paleta[k % len(paleta)])
    _sin_invertir(ch.plots[0].series[0])
    filas = [f for f in matriz["filas"] if f["crecimiento"] is not None]
    filas.sort(key=lambda f: -f["crecimiento"])
    filas = filas[:8]
    if not filas:
        return
    cd2 = CategoryChartData()
    cd2.categories = [_corto(str(f["canal"]), 24) for f in filas][::-1]
    vals = [f["crecimiento"] / 100 for f in filas][::-1]
    cd2.add_series("Cambio", vals)
    gf2 = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, MARGEN + Inches(4.4), Inches(1.9), Inches(4.0),
                             min(Inches(3.6), Inches(0.5) * len(filas) + Inches(0.6)), cd2)
    ch2 = gf2.chart
    _estilo_grafico(ch2, '0" "%')
    plot = ch2.plots[0]
    plot.gap_width = 50
    plot.has_data_labels = True
    plot.data_labels.number_format = '+0" "%;-0" "%;0" "%'
    plot.data_labels.number_format_is_linked = False
    plot.data_labels.font.size = Pt(10)
    serie = plot.series[0]
    serie.invert_if_negative = False
    for k, v in enumerate(vals):
        pt = serie.points[k]
        pt.format.fill.solid()
        pt.format.fill.fore_color.rgb = _rgb(colores.get(str(filas[::-1][k]["canal"]), GRIS))
    _sin_invertir(serie)
    from pptx.enum.chart import XL_TICK_LABEL_POSITION
    ch2.category_axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW
    x = MARGEN + Inches(8.7)
    w = ANCHO - MARGEN - x
    _que_dice(s, x, Inches(1.9), w, Inches(3.6), L["lectura_rumbo"], "Qué dice", 12)
    acciones = [f"{a['titulo']} · {a['texto']}" for a in L["acciones"] if "meta" not in a["texto"].lower()]
    if not acciones:
        acciones = [f"{f['titulo']} · {f['texto']}" for f in L["mueve"]]
    _que_dice(s, MARGEN, Inches(5.7), ANCHO - 2 * MARGEN, Inches(1.25), acciones[:2], "Qué revisar", 11)


def _cambio_canales(m, matriz, lectura):
    filas = sorted(matriz["filas"], key=lambda f: abs(f["delta"]), reverse=True)
    if not filas or not filas[0]["delta"]:
        return
    mayor = filas[0]
    titulo = f"{mayor['canal']} explica el mayor cambio ({cifra(mayor['delta'], signo=True)})"
    s = m.lamina(titulo, "Por qué cambió", _plano(lectura["lectura_aporte"][0]))
    cd = CategoryChartData()
    cd.categories = [str(f["canal"]) for f in filas[:8]][::-1]
    cd.add_series("Aporte", [f["delta"] for f in filas[:8]][::-1])
    ch = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, MARGEN, Inches(1.94), Inches(6.45), Inches(4.72), cd).chart
    _estilo_grafico(ch, _formato_eje(abs(mayor["delta"])))
    from pptx.enum.chart import XL_TICK_LABEL_POSITION
    ch.category_axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW
    for i, f in enumerate(filas[:8][::-1]):
        relleno = ch.series[0].points[i].format.fill
        relleno.solid()
        relleno.fore_color.rgb = _rgb(m.colores.get(str(f["canal"]), GRIS))
    _sin_invertir(ch.series[0])
    datos = [f"{p['titulo']} · {p['texto']}" for p in lectura["mueve"]]
    if not datos:
        datos = [f"{p['nombre']} · {p['nota']}" for p in lectura["aporte"]]
    _que_dice(s, Inches(7.35), Inches(1.94), Inches(5.3), Inches(4.72), datos[:4], "Desglose", 14)


def _finanzas(m: _Mazo, L: dict):
    if not L or not L.get("cifras") or L["columnas"]["ingreso"] == L["columnas"].get("cantidad"):
        return
    s = m.lamina(_plano(L["titular"]), f"Finanzas · {L['mes']}", _plano(L["texto"]))
    if L.get("margen") is None or not L.get("por_dim"):
        _fila_tarjetas(s, [(c["valor"], c["etiqueta"], c["nota"], "") for c in L["cifras"][:4]])
        frases = (L.get("concentracion") or {}).get("lectura", []) + L.get("reparto", [])[:1]
        frases = frases or L.get("lectura_ingresos") or L.get("frases") or [L["texto"]]
        _que_dice(s, MARGEN, Inches(3.85), ANCHO - 2 * MARGEN, Inches(2.62), frases,
                  "Lectura del cierre", 15)
        return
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
    _estilo_grafico(ch, '0" "%')
    plot = ch.plots[0]
    plot.gap_width = 50
    plot.has_data_labels = True
    plot.data_labels.number_format = '0" "%'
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
    if not L:
        return
    reales = [p for p in L["puntos"] if p["tipo"] == "real"][-6:]
    futuros = [p for p in L["puntos"] if p["tipo"] != "real"][:3]
    if not futuros:
        return
    titulo = _plano(L["titular"]).split(";")[0]
    s = m.lamina(titulo, "Hacia dónde va",
                 f"{metrica_txt} · La parte clara es una estimación. El rango indica la incertidumbre del pronóstico.")
    narrar(s, L["texto"])
    pts = reales + futuros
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
    for serie, color in zip(ch.plots[0].series, (_en_color(SERIE), _en_color("818CF8"))):
        serie.format.fill.solid()
        serie.format.fill.fore_color.rgb = _rgb(color)
    x = MARGEN + Inches(8.5)
    w = ANCHO - MARGEN - x
    for k, p in enumerate(futuros):
        detalle = (_rango(p["lo"], p["hi"]) if p.get("lo") is not None
                   else f"Al corte lleva {cifra(p.get('lleva'))}")
        _cifra_caja(s, x, Inches(1.95 + k * 1.59), w, Inches(1.41), cifra(p["valor"]),
                    p["mes"] + "   ·   Estimación", detalle)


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
def _anio_vs_anio(m: _Mazo, d):
    if not d:
        return
    a, b = d["anio"], d["anio_ant"]
    from pptx.enum.dml import MSO_PATTERN_TYPE
    meses = d["meses"]
    acum = d["acumulado"] or {}
    sub = "Mismos meses completos"
    if acum:
        sub += f" · {cifra(acum['real'])} frente a {cifra(acum['real_ant'])}"
        if acum.get("dif") is not None:
            puntos = cifra(acum["dif"], True, True).replace(" %", " pp")
            sub += f" · {puntos} de cumplimiento"
    if any(x["parcial"] or x["parcial_ant"] for x in meses):
        sub += " · * mes a medias, rayado"
    s = m.lamina(d["titular"], f"Año contra año · {a} contra {b}", sub)
    cd = CategoryChartData()
    cd.categories = [x["mes"] + ("*" if x["parcial"] or x["parcial_ant"] else "") for x in meses]
    cd.add_series(str(a), [x["real"] for x in meses])
    cd.add_series(str(b), [x["real_ant"] for x in meses])
    ch = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, MARGEN, Inches(1.85),
                            Inches(7.3), Inches(4.6), cd).chart
    valores = [x[k] or 0 for x in meses for k in ("real", "real_ant")]
    _estilo_grafico(ch, _formato_eje(max(abs(v) for v in valores)), True, 10)
    if min(valores) >= 0:
        ch.value_axis.minimum_scale = 0
    for serie, color in zip(ch.series, (_en_color(SERIE), GRIS)):
        serie.format.fill.solid()
        serie.format.fill.fore_color.rgb = _rgb(color)
    for i, x in enumerate(meses):
        for j, clave, color in ((0, "parcial", _en_color(SERIE)), (1, "parcial_ant", GRIS)):
            if x[clave]:
                relleno = ch.series[j].points[i].format.fill
                relleno.patterned()
                relleno.pattern = MSO_PATTERN_TYPE.LIGHT_DOWNWARD_DIAGONAL
                relleno.fore_color.rgb = _rgb(color)
                relleno.back_color.rgb = _rgb(BLANCO)
    pdim = d["por_dim"] or {}
    clave = "dif" if pdim.get("con_meta") else "var"
    filas = [x for x in pdim.get("filas", []) if x[clave] is not None][:8]
    if filas:
        cd = CategoryChartData()
        cd.categories = [_corto(x["nombre"], 23) for x in filas[::-1]]
        cd.add_series("Δ pp" if clave == "dif" else "Variación",
                      [x[clave] * 100 for x in filas[::-1]])
        g = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(8.05), Inches(2.6),
                               Inches(4.7), Inches(3.85), cd).chart
        _estilo_grafico(g, '0.0" pp"' if clave == "dif" else '0.0" %"', False, 10)
        for punto, x in zip(g.series[0].points, filas[::-1]):
            punto.format.fill.solid()
            punto.format.fill.fore_color.rgb = _rgb(BUENO if x[clave] >= 0 else MALO)
        _sin_invertir(g.series[0])
        from pptx.enum.chart import XL_TICK_LABEL_POSITION
        # Los nombres a la izquierda del gráfico, no sobre el cero (se montaban en las barras negativas).
        g.category_axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW
        _caja(s, Inches(8.05), Inches(1.95), Inches(4.7), Inches(.6),
              "Diferencia contra su meta (pp)" if clave == "dif" else "Variación de su ejecución", 13, True)
    else:
        _que_dice(s, Inches(8.05), Inches(2), Inches(4.7), Inches(4.4), d["lectura"], "Qué dice", 14)
    narrar(s, *d["lectura"], *pdim.get("lectura", []),
           *([f"Acumulado {acum['rango']}: {cifra(acum['real'])} frente a {cifra(acum['real_ant'])}."] if acum else []))
    proy = d.get("proyeccion")
    if proy:
        s = m.lamina(proy["lectura"], "Proyección del año", "Estimación de cierre anual")
        if proy.get("estimado") is not None:
            tarjetas = [(cifra(proy["estimado"]), "Cierre estimado", f"Año {a}", "")]
            if proy.get("cumpl") is not None:
                tarjetas.append((cifra(proy["cumpl"], True), "Cumplimiento proyectado",
                                 f"Meta de {a}: {cifra(proy['meta'])}", ""))
            if proy.get("real_ant") is not None:
                completo = proy.get("meses_ant") == 12
                tarjetas.append((cifra(proy["real_ant"]), f"Ejecución {b}",
                                 "Año completo" if completo else f"{proy.get('meses_ant')} meses con datos", ""))
            if proy.get("var") is not None:
                tarjetas.append((cifra(proy["var"], True, True), f"Frente a {b}", "Cierre estimado contra ese año", ""))
            _fila_tarjetas(s, tarjetas[:4])
            puntos = ["Lo que ya se vendió más lo estimado para los meses que faltan hasta diciembre."]
            if proy.get("minimo") is not None and proy.get("maximo") is not None:
                puntos.insert(0, f"Rango probable: {_rango(proy['minimo'], proy['maximo'])}.")
            if proy.get("nota_meta"):
                puntos.append(proy["nota_meta"])
            _que_dice(s, MARGEN, Inches(3.85), ANCHO - 2 * MARGEN, Inches(2.5), puntos, "Proyección", 16)
        else:
            _que_dice(s, MARGEN, Inches(2), ANCHO - 2 * MARGEN, Inches(4),
                      [proy["lectura"]], "Proyección", 16)
        narrar(s, proy["lectura"])


def build_pptx_report(df: pd.DataFrame, schema: dict, dashboard: dict, filename: str, sheet: str,
                      scope_label: str = "", resultados_alertas: list | None = None,
                      comparacion: dict | None = None, workbook: dict | None = None, filtros: dict | None = None,
                      anio_vs=None) -> bytes:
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
    from core.contexto import metas_externas
    externas = metas_externas(workbook, sheet, filtros) if workbook else schema.get("metas_externas", {})
    if externas and largo is None:
        schema = analisis_schema = dict(schema, metas_externas=externas)
    r = CD.fondo(analisis_df, analisis_schema, metrica_real)
    ctx = r.get("contexto") or {}
    principal = next((t for t in r.get("tablero") or [] if t.get("columna") == r.get("metrica")), None)
    metrica_txt = principal["metrica"] if principal else "Registros"
    mb = ctx.get("mes_b")
    cf = {"mes_largo": H.mes_txt(str(mb)) if mb is not None else "", "mes_corto": H.mes_txt(str(mb), True) if mb is not None else "",
          "mes_a": H.mes_txt(str(ctx["mes_a"]), True) if ctx.get("mes_a") is not None else "",
          "mes_ly": H.mes_txt(str(ctx["mes_ly"]), True) if ctx.get("mes_ly") is not None else "",
          "anio": mb.year if mb is not None else ""}
    pie = f"Analista Inteligente · {sheet}" + \
          (f" · {scope_label}" if scope_label and scope_label not in {"Sin filtros aplicados", "Hoja completa"} else "")
    m = _Mazo(_corto(pie, 140))
    m.personas = personas_del_archivo(df, schema)

    def seguro(fn, defecto=None):
        antes = len(m.prs.slides)
        try:
            return fn()
        except Exception:
            # Una lámina a medio construir no debe quedar en el archivo.
            while len(m.prs.slides) > antes:
                ids = m.prs.slides._sldIdLst
                m.prs.part.drop_rel(ids[-1].rId)
                ids.remove(ids[-1])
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
    if col_metrica in externas:
        metas = externas[col_metrica]
    if largo is None and col_metrica and fecha:
        from core.inicio import lo_que_tienes_que_saber
        d = seguro(lambda: CD.resumen_informe(df, schema, dashboard, metas, col_metrica, fecha))
        puntos = seguro(lambda: lo_que_tienes_que_saber(d, dashboard), []) if d else []

    titular = _plano((d or {}).get("titular") or ger.get("titular") or r.get("aviso"))
    periodo = (d or {}).get("corte", {}).get("mes") or cf["mes_largo"]
    tarjetas = _tarjetas(d or {}) or [(miles(len(df)), "Registros", "Selección actual", ""),
                                      (str(len(df.columns)), "Columnas", "Archivo de origen", "")]
    _portada(m, f"Informe de {metrica_txt.lower()}" if principal else f"Informe · {sheet}",
             (periodo.capitalize() + " · " if periodo else "") + str(sheet),
             f"{filename} · {scope_label or 'Hoja completa'} · Preparado el {datetime.now():%d/%m/%Y}", titular, tarjetas)
    if not fecha and not principal:
        s = m.lamina("El archivo no contiene dos cierres comparables", "Alcance del informe")
        _que_dice(s, MARGEN, Inches(2), ANCHO - 2 * MARGEN, Inches(3.9),
                  [r.get("aviso") or "Se necesitan fechas para comparar dos meses completos.",
                   "Columnas disponibles · " + ", ".join(map(str, df.columns[:10]))], "Qué revisar", 17)
        return m.guardar()

    if d:
        seguro(lambda: _resumen_ejecutivo(m, d, puntos))
        seguro(lambda: _mes_en_curso(m, d))
    g = None
    if largo is None and col_metrica:
        g = seguro(lambda: CD.grupos_principales(df, schema, col_metrica, metas))
    if principal and ctx:
        seguro(lambda: _kpis(m, r, cf, principal, metrica_txt))
        seguro(lambda: _tendencia(m, principal, metrica_txt, cf))
    if col_metrica:
        from core.anio_vs_anio import comparar_tabla
        aa = seguro(lambda: comparar_tabla(analisis_df, analisis_schema, col_metrica, metas, **(anio_vs or {})))
        seguro(lambda: _anio_vs_anio(m, aa))
    if g:
        seguro(lambda: _por_grupos(m, g))
    seguro(lambda: _cada_uno(m, r, cf, metrica_txt))
    matriz = None
    if largo is None:
        from core.comercial import lectura_canales, matriz_comercial
        matriz = seguro(lambda: matriz_comercial(df, schema, metrica=col_metrica))
        if matriz:
            seguro(lambda: _canales(m, lectura_canales(matriz), matriz))
    cantidad = len(m.prs.slides)
    seguro(lambda: _movimientos(m, r, cf))
    if cantidad == len(m.prs.slides):
        seguro(lambda: _aportes(m, d))
    if r.get("mezcla"):
        seguro(lambda: _mezcla(m, r, metrica_txt))
    elif matriz:
        seguro(lambda: _cambio_canales(m, matriz, lectura_canales(matriz)))
    elif ger:
        seguro(lambda: _causa(m, ger))
    seguro(lambda: _importante(m, r))
    if largo is None and principal:
        clave_fin = CD.firma(df, schema, dashboard.get("primary_metric"), fecha, "finanzas")
        seguro(lambda: _finanzas(m, CD.lectura_financiera(clave_fin, df, schema, dashboard)))
    if comparacion is None and principal:
        fotos = seguro(lambda: H.fotos_desde_datos(
            analisis_df, analisis_schema, r, meses_atras=1,
            analizar=lambda parte, esquema, met, corte: CD.fondo(parte, esquema, met)))
        comparacion = seguro(lambda: H.comparar(fotos)) if fotos else None
    seguro(lambda: _frente_al_mes_pasado(m, comparacion))
    if any(a.get("disparos") for a in resultados_alertas or []):
        seguro(lambda: _alertas(m, resultados_alertas))
    elif d:
        avisos = [(a["titulo"], a["texto"]) for a in d.get("alertas", [])
                  if not re.search("meta|repetido|atípico|incompleto", a["titulo"] + a["texto"], re.I)]
        for dim, casos in (r.get("movimientos", {}).get("bajo_meta") or {}).items():
            if casos:
                nombres = ", ".join(f"{c['segmento']} ({cifra(c['cumplimiento_3m'], True)})" for c in casos[:4])
                avisos.append((f"{dim} · bajo meta tres meses", nombres))
        seguro(lambda: _avisos(m, avisos))
    if largo is None and col_metrica:
        clave_proy = CD.firma(df, schema, col_metrica, fecha, None, "proyeccion", CD.firma_tabla(metas))
        proyeccion = seguro(lambda: CD.lectura_proyeccion(clave_proy, df, schema, col_metrica, metas))
        seguro(lambda: _proyeccion_nueva(m, proyeccion, metrica_txt))
    else:
        seguro(lambda: _proyeccion(m, analisis_df, analisis_schema, r, metrica_txt, cf))
    plan = seguro(lambda: __import__("ui.report_secciones", fromlist=["calcular_planes"]).calcular_planes(
        df, schema, dashboard), {}) or {}
    plan = separar_plan(plan, r, metas)
    if principal:
        seguro(lambda: _plan(m, plan))
        controles = [p for p in plan["calidad"] if p["estado"] in ("critico", "atencion")]
        seguro(lambda: _controles(m, controles))
        seguro(lambda: _decisiones(m, plan))
    if len(m.prs.slides) == 1:
        s = m.lamina("Faltan cierres comparables para medir el cambio", "Alcance del informe",
                     r.get("aviso") or "El archivo no da para un informe por meses.")
        _que_dice(s, MARGEN, Inches(2.1), ANCHO - 2 * MARGEN, Inches(3.8),
                  [f"El archivo contiene {miles(len(df))} registros y {len(df.columns)} columnas.",
                   "Para comparar resultados se necesitan fechas de dos meses completos."], "Qué revisar", 18)
    return m.guardar()


def nombre_archivo(sheet: str) -> str:
    base = re.sub(r"[^A-Za-z0-9_-]+", "_", str(sheet)).strip("_") or "datos"
    return f"presentacion_{base}_{datetime.now():%Y-%m-%d}.pptx"
