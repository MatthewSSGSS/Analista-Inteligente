"""PowerPoint para el comité: la presentación del mes, lista para proyectar.

Antes, alguien del área armaba las láminas a mano copiando cifras del panel. Este archivo las arma con el MISMO análisis
que la app, así que lo que se proyecta coincide con lo que se ve en pantalla y en el Excel. Los gráficos son nativos de
PowerPoint (se pueden editar, cambiar de color o de tipo) y el texto es texto, no imágenes.

Aquí está QUÉ dice cada lámina; CÓMO se ve (tres estilos, el título arriba o en un costado, fondos, tarjetas) lo decide
`ui/report_diseno_pptx.py`. Una lámina que no tiene qué contar no sale, y una lista vacía no ocupa sitio. Hay versión
completa y corta (`extension`): la corta deja lo que un gerente alcanza a oír en diez minutos.

Sin marca de ninguna empresa: colores neutros de la app o el «Color del panel».
"""
from __future__ import annotations

from core.diagnostics import miles
from core.mes_sin_cerrar import nota as nota_mes, que_incluye
from core.gramatica import singular
from core.idioma import fecha_larga, idioma, pct, t as traducir, tn

import re
import zlib
from os.path import commonprefix
from datetime import datetime

import pandas as pd
from lxml import etree
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION, XL_MARKER_STYLE, XL_TICK_LABEL_POSITION
from pptx.enum.dml import MSO_LINE_DASH_STYLE, MSO_PATTERN_TYPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

from core import historial as H
from core.marca import NOMBRE_APP
from core.explorador import calculo_automatico
from core.inicio import tono_cumplimiento
from ui.report_diseno_pptx import (ACENTO, AMBAR, BLANCO, BUENO, CABEZA, CIAN, FONDO_BUENO, FONDO_MALO, FONDO_MEDIO, GRIS, LINEA, MALO, MARGEN,
                                   MEDIO, MUTED, PANEL, PISTA, REJILLA, SERIE, TINTA, caja as _caja, cifra_caja as _cifra_caja, elegir_estilo,
                                   forma, medidor, panel, pastilla as _pastilla, que_dice as _que_dice, raya, rgb as _rgb, semaforo as _semaforo,
                                   tarjetas as tarjetas_en)
from ui.report_diseno_pptx import Mazo as _Mazo
from ui.report_estilo_excel import espanol, ordenar, personas_del_archivo, responsable, separar_plan
from ui.report_estilo_pptx import narrar
from ui.components.colores import tono as _en_color

PURPURA = "7C3AED"
_PRIORIDAD = {"alta": ("ALTA", MALO, FONDO_MALO), "media": ("MEDIA", MEDIO, FONDO_MEDIO),
              "positiva": ("VA BIEN", BUENO, FONDO_BUENO), "baja": ("INFO", MUTED, PANEL)}
# Lo que la presentación ya cuenta en otra lámina (metas) o en el anexo (calidad del dato), según cómo lo
# escriben los motores en cada idioma.
_MENCIONA_META = {"es": re.compile("meta", re.I), "en": re.compile(r"\bgoals?\b", re.I)}
_SIN_AVISO = {"es": re.compile("meta|repetido|atípico|incompleto", re.I),
              "en": re.compile(r"\bgoals?\b|duplicate|repeated|outlier|incomplete", re.I)}


# ── Texto y cifras ────────────────────────────────────────────────────────
def cifra(v, pct: bool = False, signo: bool = False) -> str:
    """Cifra corta en español: «150,2 M», «1,4 mil M», «+3,3 %»."""
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return "—"
    v = float(v)
    if idioma() == "en":
        return _cifra_en(v, pct, signo)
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


def _cifra_en(v: float, pct: bool, signo: bool) -> str:
    """La misma cifra en inglés: «150.2M», «1.4B», «+3.3%»."""
    if pct:
        return f"{v * 100:+.1f}%" if signo else f"{v * 100:.1f}%"
    a = abs(v)
    s = "+" if signo and v > 0 else ("-" if v < 0 else "")
    for base, sufijo in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if a >= base:
            return f"{s}{a / base:.1f}{sufijo}"
    return s + (miles(a) if a >= 100 or a.is_integer() else f"{a:.2f}")


def _puntos(v) -> str:
    """Diferencia entre dos cumplimientos: «+1,6 pp» / «+1.6 pts»."""
    return cifra(v, True, True).replace(" %", " pp").replace("%", " pts")


def _formato_pct(formato: str) -> str:
    """El formato de Office con el signo como lo escribe cada idioma: «5 %» / «5%»."""
    return formato.replace('" "%', "%").replace(' %"', '%"').replace(' pp"', ' pts"') if idioma() == "en" else formato


def _corto(texto: str, n: int) -> str:
    t = re.sub(r"\s+", " ", str(texto or "")).strip()
    return t if len(t) <= n else t[: n - 1].rsplit(" ", 1)[0] + "…"


# ── Gráficos nativos ──────────────────────────────────────────────────────
def _grafico(s, tipo, x, y, w, h, categorias, series):
    """Un gráfico de PowerPoint en pulgadas. `series`: [(nombre, valores), …]."""
    cd = CategoryChartData()
    cd.categories = categorias
    for nombre, valores in series:
        cd.add_series(nombre, valores)
    return s.shapes.add_chart(tipo, Inches(x), Inches(y), Inches(w), Inches(h), cd).chart


def _estilo_grafico(ch, formato: str, leyenda: bool = False, tam: int = 12):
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
        va.major_gridlines.format.line.color.rgb = _rgb(REJILLA)
        va.format.line.fill.background()
        ca = ch.category_axis
        ca.format.line.color.rgb = _rgb(LINEA)
        ca.has_major_gridlines = False
    except (AttributeError, ValueError):
        pass


def _rotulos(plot, formato, tam=12, color=TINTA):
    plot.has_data_labels = True
    d = plot.data_labels
    d.number_format, d.number_format_is_linked = formato, False
    d.font.size, d.font.bold, d.font.color.rgb = Pt(tam), True, _rgb(color)


def _pintar(serie, colores):
    """Cada barra con su color (también las negativas: PowerPoint las deja huecas si no se le dice)."""
    serie.invert_if_negative = False
    for k, color in enumerate(colores):
        relleno = serie.points[k].format.fill
        relleno.solid()
        relleno.fore_color.rgb = _rgb(color)
    _sin_invertir(serie)


def _rellenar(serie, color):
    serie.invert_if_negative = False
    serie.format.fill.solid()
    serie.format.fill.fore_color.rgb = _rgb(color)


def _nombres_abajo(ch):
    """Los nombres a la izquierda del gráfico, no sobre el cero (se montaban en las barras negativas)."""
    ch.category_axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW


def _limpio(ch):
    """Con el número escrito en cada barra, el eje de valores sobra."""
    ch.value_axis.visible = False
    ch.value_axis.has_major_gridlines = False


def _aire(ch, valores, parte: float = 0.22):
    """Deja sitio para el número al final de cada barra: si no, el de las negativas se monta en los nombres."""
    bajo, alto = min(0, *valores), max(0, *valores)
    largo = (alto - bajo) or 1
    ch.value_axis.minimum_scale = bajo - largo * parte if bajo < 0 else 0
    ch.value_axis.maximum_scale = alto + largo * parte if alto > 0 else 0


def _con_signo(formato: str) -> str:
    return formato.replace("#,##0", "+#,##0", 1) + ";" + formato.replace("#,##0", "-#,##0", 1)


def _linea(serie, color, ancho=3.0, guion=False):
    serie.smooth = False
    serie.format.line.color.rgb = _rgb(color)
    serie.format.line.width = Pt(ancho)
    if guion:
        serie.format.line.dash_style = MSO_LINE_DASH_STYLE.DASH


def _hoy() -> str:
    return fecha_larga(datetime.now()) if idioma() == "en" else f"{datetime.now():%d/%m/%Y}"


def _rango(a, b) -> str:
    """«1,76 mil M a 1,78 mil M»: con los decimales que hagan falta para que los extremos no se lean iguales."""
    for dec in (1, 2, 3):
        ta, tb = _con_decimales(a, dec), _con_decimales(b, dec)
        if ta != tb:
            break
    return traducir("{desde} a {hasta}", desde=ta, hasta=tb)


def _con_decimales(v, dec: int) -> str:
    if v is None:
        return "—"
    a = abs(float(v))
    for base, sufijo in ((1e9, " mil M"), (1e6, " M")):  # idioma: no (unidad; la inglesa va abajo)
        if a >= base:
            if idioma() == "en":
                return f"{'-' if v < 0 else ''}{a / base:.{dec}f}{'B' if base == 1e9 else 'M'}"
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
    unidades = (((1e9, ',,,"B"'), (1e6, ',,"M"'), (1e3, ',"K"')) if idioma() == "en" else
                ((1e9, ',,," mil M"'), (1e6, ',," M"'), (1e3, '," mil"')))
    for base, formato in unidades:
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
    lista = [(cifra(total["real"]), d["etiqueta"], traducir("Al corte"), "")]
    for k, etiqueta in (("var_anterior", traducir("Vs. mes anterior")), ("var_aa", traducir("Vs. año pasado"))):
        valor = total.get(k)
        if valor is not None:
            lista.append((cifra(valor, True, True), etiqueta, traducir("Al mismo día"), tono_cumplimiento(1 + valor)))
    if total.get("meta"):
        esperado = d["anillo"]["esperado"] or 1
        lista.append((cifra(total["cumplimiento"], True), traducir("Avance de meta"), traducir("Previsto {esperado}", esperado=f"{esperado:.0%}"),
                      tono_cumplimiento(total["cumplimiento"] / esperado)))
    return lista


def _portada(m, titulo, subtitulo, detalle, titular, tarjetas):
    s = m.nueva("portada")
    n = min(len(tarjetas), 4)
    editorial, tecno = m.estilo == "editorial", m.estilo == "tecnologico"
    fuerte, suave = (TINTA, MUTED) if editorial or tecno else (BLANCO, "CCD4E7")
    ceja = traducir("COMITÉ   /   INFORME EJECUTIVO")
    if editorial:
        # Como la tapa de una revista: el título enorme y la cifra del mes sobre el color de la marca.
        raya(s, 0.7, 0.8, 7.5, 0.04, TINTA)
        _caja(s, 0.7, 0.95, 7.4, 0.35, ceja, 13, True, _en_color(ACENTO))
        m.titular(s, titulo, 0.7, 1.55, 7.6, 2.3, 54)
        _caja(s, 0.7, 3.95, 7.4, 0.5, subtitulo, 20, False, MUTED)
        raya(s, 0.7, 4.75, 1.1, 0.05, _en_color(ACENTO))
        _caja(s, 0.7, 4.95, 7.3, 1.25, titular, 21, True, TINTA, fuente=m.fuente)
        valor, etiqueta, nota, _t = tarjetas[0]
        _caja(s, 9.25, 0.95, 3.6, 0.4, etiqueta, 15, True, BLANCO)
        _caja(s, 9.25, 1.35, 3.7, 1.1, valor, 54, True, BLANCO, fuente=m.fuente)
        _caja(s, 9.25, 2.45, 3.6, 0.35, nota, 13, False, BLANCO)
        for i, (valor, etiqueta, nota, tono) in enumerate(tarjetas[1:4]):
            y = 3.35 + i * 1.15
            raya(s, 9.25, y, 3.4, 0.015, BLANCO)
            _caja(s, 9.25, y + 0.13, 1.95, 0.55, valor, 25, True, BLANCO, fuente=m.fuente)
            _caja(s, 11.2, y + 0.14, 1.75, 0.8, [[(etiqueta, {"negrita": True})], [(_semaforo(tono)[1], {})]], 12, False, BLANCO)
    elif tecno:
        raya(s, MARGEN, 0.82, 0.5, 0.05, CIAN)
        _caja(s, MARGEN + 0.65, 0.68, 7, 0.35, ceja, 13, True, CIAN)
        m.titular(s, titulo, MARGEN, 1.3, 8.4, 1.75, 46)
        _caja(s, MARGEN, 3.1, 8.2, 0.45, subtitulo, 19, False, MUTED)
        _caja(s, MARGEN, 3.75, 7.9, 1.1, titular, 21, True, TINTA)
        tarjetas_en(s, MARGEN, 5.1, 12.13, 1.45, tarjetas, 4)
    else:
        raya(s, MARGEN, 1.18, 1.1, 0.09, _en_color(ACENTO))
        _caja(s, MARGEN, 1.5, 7.6, 0.35, ceja, 13, True, suave)
        m.titular(s, titulo, MARGEN, 1.95, 7.6, 1.45, 46, fuerte)
        _caja(s, MARGEN, 3.5, 7.6, 0.5, subtitulo, 20, False, suave)
        _caja(s, MARGEN, 4.5, 7.4, 1.4, titular, 22, True, BLANCO)
        for i, tarjeta in enumerate(tarjetas[:4]):
            _cifra_caja(s, 9.05, 3.75 - n * 0.8 + i * 1.6, 3.7, 1.41, *tarjeta)
    _caja(s, 0.7 if editorial else MARGEN, 6.72, 7.6, 0.55, detalle, 11, False, suave)


def _resumen_ejecutivo(m: _Mazo, d: dict, puntos: list):
    if not puntos:
        return
    c, t = d["corte"], d["total"]
    s = m.lamina("resumen", _plano(d["titular"]), traducir("Resumen ejecutivo · lo que hay que saber"),
                 (traducir("Corte {corte} · quedan {restantes} días del mes", corte=c['texto'], restantes=c['restantes']) if c["parcial"]
                  else traducir("{mes} · mes cerrado", mes=str(c['mes']).capitalize())))
    for p in puntos:
        narrar(s, p["titulo"], p.get("texto"))
    x, y, w, h = m.area
    frases = puntos[1:4] if len(puntos) >= 4 else puntos[:3]
    con_medidor = bool(t.get("meta"))
    if con_medidor:
        esperado = d["anillo"]["esperado"] or 1
        panel(s, x, y, 4.35, h)
        medidor(s, x + 0.35, y + 0.35, 3.65, t["cumplimiento"], esperado, tono_cumplimiento(t["cumplimiento"] / esperado),
                cifra(t["cumplimiento"], True), [traducir("{real} de {meta}", real=cifra(t["real"]), meta=cifra(t["meta"])),
                                                 traducir("La marca es lo normal a la fecha: {esperado}", esperado=cifra(esperado, True))])
        if t.get("proyeccion"):
            _caja(s, x + 0.25, y + h - 1.55, 3.85, 1.3,
                  [[(traducir("Cierre proyectado"), {"tam": 12.5, "color": MUTED, "negrita": True})], [(cifra(t["proyeccion"]), {"tam": 30, "negrita": True, "fuente": m.fuente})],
                   [(traducir("{porcentaje} de la meta", porcentaje=cifra(t["cumplimiento_proyectado"], True)) if t.get("cumplimiento_proyectado") else "", {"tam": 12.5, "color": MUTED})]],
                  alinear=PP_ALIGN.CENTER)
        x, w = x + 4.75, w - 4.75
        alto = h / max(len(frases), 1)
    else:
        tarjetas_en(s, x, y, w, 1.45, _tarjetas(d), 4)
        y, h = y + 1.75, h - 1.75
        alto = h / max(len(frases), 1)
    for i, p in enumerate(frases):
        yy = y + i * alto
        color, estado = _semaforo(p.get("tono"))
        if i:
            raya(s, x, yy - 0.06, w, 0.012, LINEA)
        _caja(s, x, yy + 0.06, 0.75, 0.6, f"{i + 1}", 34, True, _en_color(ACENTO), fuente=m.fuente)
        texto = [[(_plano(p["titulo"]), {"tam": 19, "negrita": True})]]
        if p.get("texto"):
            texto.append([(_corto(_plano(p["texto"]), 260), {"tam": 13, "color": MUTED})])
        _caja(s, x + 0.8, yy + 0.06, w - 2.1, alto - 0.2, texto)
        if estado:
            _caja(s, x + w - 1.25, yy + 0.1, 1.25, 0.35, estado, 12.5, True, color, PP_ALIGN.RIGHT)


def _mes_en_curso(m: _Mazo, d: dict):
    """El mes que va corriendo: la curva acumulada (si hay datos diarios) o, si el archivo trae un corte por
    mes, el desglose con su semáforo contra lo normal a esta altura. Al lado, las cifras del tablero."""
    if not d["corte"]["parcial"]:
        return
    b, pdim = d["bloques"].get("curva"), d["bloques"].get("por_dim")
    if not b and not pdim:
        return
    c, t = d["corte"], d["total"]
    titulo = (traducir("Faltan {por_dia} por día para alcanzar la meta", por_dia=cifra(t['por_dia'])) if t.get("por_dia")
              else traducir("El acumulado al {corte} alcanza {real}", corte=c['texto'], real=cifra(t['real'])))
    ceja = traducir("El mes en curso · corte {corte}", corte=c['texto'])
    kpis = [(kp["valor"], kp["etiqueta"], kp["nota"], kp["tono"]) for kp in d["kpis"][:4]]
    if b:
        s = m.lamina("mes", titulo, ceja, traducir("{etiqueta} acumulado día a día: este mes, lo esperado para la meta y el mes anterior",  # idioma: no
                                                   etiqueta=d['etiqueta']), heroe=kpis[0][:1] + (kpis[0][1], kpis[0][3]) if kpis else None)
        dias = list(range(1, int(b["dias_mes"]) + 1))
        curvas = [(traducir("Este mes"), dict(b["actual"]), _en_color(ACENTO), False, 4)]
        if b["meta_curva"]:
            curvas.append((traducir("Lo esperado para la meta"), dict(b["meta_curva"]), AMBAR, True, 2.25))
        if b["anterior"]:
            curvas.append((str(b["nombre_anterior"]).capitalize(), dict(b["anterior"]), GRIS, True, 2.25))

        def grafico(x, y, w, h):
            ch = _grafico(s, XL_CHART_TYPE.LINE, x, y, w, h, [str(z) for z in dias],
                          [(nombre, [v.get(z) for z in dias]) for nombre, v, *_r in curvas])
            _estilo_grafico(ch, _formato_eje(max([v for _n, z, *_r in curvas for v in z.values() if v] or [1])), leyenda=True)
            _cada_cuantos(ch, 5 if w > 7 else 6)
            for serie, (_n, _v, color, guion, ancho) in zip(ch.plots[0].series, curvas):
                _linea(serie, color, ancho, guion)
            _rotular_ultimo(ch.plots[0].series[0], max(b["actual"])[0] - 1, cifra(max(b["actual"])[1]), _en_color(ACENTO))
        lectura = (b.get("lectura") or [])[:2]
    else:
        filas = pdim["filas"][:12]
        s = m.lamina("mes", titulo, ceja,  # idioma: no
                     (traducir("Cumplimiento de cada uno en lo que va del mes · verde: al día; ámbar: cerca; rojo: atrasado · los {n}",
                               n=pdim['n']) if pdim["con_meta"] else traducir("Lo de cada uno en lo que va del mes · los {n}", n=pdim['n'])),
                     heroe=kpis[0][:1] + (kpis[0][1], kpis[0][3]) if kpis else None)

        def grafico(x, y, w, h):
            if pdim["con_meta"]:
                vals, fmt = [float(str(f["valor"]).replace(" %", "").replace("%", "")) / 100 for f in filas][::-1], _formato_pct('0" "%')
            else:
                vals, fmt = [f["w"] for f in filas][::-1], "0"
            ch = _grafico(s, XL_CHART_TYPE.BAR_CLUSTERED, x, y, w, min(h, 0.5 * len(filas) + 0.5), [_corto(f["nombre"], 26) for f in filas][::-1],
                          [(traducir("Cumplimiento") if pdim["con_meta"] else d["etiqueta"], vals)])
            _estilo_grafico(ch, fmt)
            _limpio(ch)
            ch.value_axis.minimum_scale = 0
            ch.plots[0].gap_width = 45
            _rotulos(ch.plots[0], fmt)
            _pintar(ch.plots[0].series[0], [{"bien": BUENO, "mal": MALO, "alerta": AMBAR}.get(f["tono"], _en_color(SERIE)) for f in filas[::-1]])
        lectura = (pdim.get("lectura") or [])[:2]
    angosta = m.area[2] < 10

    def con_lectura(x, y, w, h):
        grafico(x, y, w, h - 1.35)
        _que_dice(s, x, y + h - 1.2, w, 1.2, lectura)

    m.componer(con_lectura if lectura and not angosta else grafico,
               lambda x, y, w, h: tarjetas_en(s, x, y, w, h, kpis[1:] if angosta else kpis, 4), parte=0.68)
    if angosta:
        narrar(s, *[_plano(f) for f in lectura])


def _cada_cuantos(ch, n: int):
    """Un rótulo cada `n` categorías: 31 días en el eje no se leen."""
    eje = ch.category_axis._element
    for etiqueta in ("c:tickLblSkip", "c:tickMarkSkip"):
        for viejo in eje.findall(qn(etiqueta)):
            eje.remove(viejo)
        nodo = etree.SubElement(eje, qn(etiqueta))
        nodo.set("val", str(n))
        cola = eje.find(qn("c:noMultiLvlLbl"))
        if cola is not None:
            eje.remove(nodo)
            cola.addprevious(nodo)


def _rotular_ultimo(serie, i: int, texto: str, color: str):
    """El número al final de la línea: se lee sin buscarlo en el eje."""
    punto = serie.points[i]
    punto.marker.style, punto.marker.size = XL_MARKER_STYLE.CIRCLE, 11
    punto.marker.format.fill.solid()
    punto.marker.format.fill.fore_color.rgb = _rgb(color)
    punto.marker.format.line.color.rgb = _rgb(BLANCO)
    marco = punto.data_label.text_frame
    marco.text = espanol(texto)
    r = marco.paragraphs[0].runs[0]
    r.font.size, r.font.bold, r.font.color.rgb = Pt(15), True, _rgb(TINTA)
    punto.data_label.position = XL_LABEL_POSITION.ABOVE


def _kpis(m, r, cf, principal, metrica_txt):
    """El último mes cerrado dentro de su historia: la cifra, contra qué se compara y los meses de atrás."""
    cambio = principal.get("vs_mes_anterior")
    titulo = traducir("{mes_largo} cerró en {mes}", mes_largo=cf['mes_largo'].capitalize(), mes=cifra(principal['mes']))
    if cambio is not None:
        titulo += traducir(" ({cambio} frente a {mes_a})", cambio=cifra(cambio, True, True), mes_a=cf['mes_a'])
    serie = {p: v for p, v in (principal.get("serie") or {}).items() if v is not None and pd.notna(v)}
    meses, valores = list(serie)[-13:], list(serie.values())[-13:]
    tendencia = _titulo_tendencia(dict(principal, serie=dict(zip(meses, valores))))
    lista = []
    for clave, etiqueta in (("vs_mes_anterior", f"Vs. {cf['mes_a']}"), ("vs_anio_pasado", f"Vs. {cf['mes_ly']}"),
                            ("acumulado_vs", traducir("Acumulado interanual")), ("cumplimiento_mes", traducir("Cumplimiento"))):
        v = principal.get(clave)
        meta = clave == "cumplimiento_mes"
        if v is None:
            continue
        dato = cifra(v, True, not meta)
        if dato not in {t[0] for t in lista}:
            base = v if meta else 1 + (-v if principal.get("peor_si_sube") else v)
            lista.append((dato, etiqueta, "", tono_cumplimiento(base)))
    s = m.lamina("cifras", titulo, traducir("Cifras clave · {metrica_txt}", metrica_txt=metrica_txt), tendencia or traducir("Comparación entre meses completos"),
                 heroe=(cifra(principal["mes"]), cf["mes_corto"], ""))
    angosta = m.area[2] < 10
    if not angosta:
        lista.insert(0, (cifra(principal["mes"]), metrica_txt, cf["mes_corto"], ""))
    otros = [t for t in r["tablero"] if t is not principal][:3]
    for t in otros:
        narrar(s, f"{t['metrica']}: {cifra(t['mes'])} ({cifra(t.get('vs_mes_anterior'), True, True)})")

    def grafico(x, y, w, h):
        if len(valores) < 2:
            return
        ch = _grafico(s, XL_CHART_TYPE.COLUMN_CLUSTERED, x, y, w, h, [_mes_breve(p) for p in meses], [(metrica_txt, valores)])
        fmt = _formato_eje(max(abs(v) for v in valores))
        _estilo_grafico(ch, fmt)
        if min(valores) >= 0:
            ch.value_axis.minimum_scale = 0      # una barra que no parte de cero exagera la diferencia
        ch.plots[0].gap_width = 42
        mejor = max(range(len(valores)), key=lambda i: valores[i])
        ultimo = len(valores) - 1
        _pintar(ch.series[0], [_en_color(ACENTO) if i == ultimo else _en_color("A5B4FC") for i in range(len(valores))])
        for i in {mejor, ultimo}:
            _rotular_barra(ch.series[0], i, cifra(valores[i]))
    if angosta:
        m.componer(grafico, lambda x, y, w, h: tarjetas_en(s, x, y, w, h, lista, 4), alto_apoyo=1.35)
        return
    x, y, w, h = m.area
    tarjetas_en(s, x, y, w, 1.4, lista, 5)
    y, h = y + 1.65, h - 1.65
    if otros:
        grafico(x, y, 8.3, h)
        tarjetas_en(s, x + 8.65, y, w - 8.65, h, [(cifra(t["mes"]), t["metrica"], cifra(t.get("vs_mes_anterior"), True, True) + " vs. " + cf["mes_a"], "") for t in otros], 3)
    else:
        grafico(x, y, w, h)


def _rotular_barra(serie, i, texto):
    marco = serie.points[i].data_label.text_frame
    marco.text = espanol(texto)
    r = marco.paragraphs[0].runs[0]
    r.font.size, r.font.bold, r.font.color.rgb = Pt(13), True, _rgb(TINTA)
    serie.points[i].data_label.position = XL_LABEL_POSITION.OUTSIDE_END


def _celda(celda, texto, tam, negrita, color, fondo, alinear=PP_ALIGN.LEFT):
    celda.fill.solid()
    celda.fill.fore_color.rgb = _rgb(fondo)
    celda.margin_left = celda.margin_right = Inches(0.07)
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


def _hallazgos_agrupados(hall: list) -> list:
    """Seis hallazgos con la misma acción se leen como uno: «bajo la meta de forma sostenida: A, B y C»."""
    agrupados = {}
    for h in hall:
        agrupados.setdefault((h["severidad"], h["tipo"], h.get("accion") or ""), []).append(h)
    salida = []
    for grupo in agrupados.values():
        # Lo que dicen igual es el final de la frase, desde una palabra entera.
        resto = commonprefix([g["titulo"][::-1] for g in grupo])[::-1].partition(" ")[2]
        if len(grupo) == 1 or len(resto) < 6:
            salida.extend(grupo)
            continue
        nombres = [g["titulo"][:-len(resto)].strip().split(": ", 1)[-1] for g in grupo]
        quienes = ", ".join(nombres[:3]) + (traducir(" y {n_nombres} más", n_nombres=len(nombres) - 3) if len(nombres) > 3 else "")
        salida.append(dict(grupo[0], titulo=f"{resto[:1].upper()}{resto[1:]} ({len(nombres)}): {quienes}", quienes=nombres))
    return salida


def _importante(m: _Mazo, r: dict):
    hall = [h for h in r.get("hallazgos") or [] if h["tipo"] != "calidad"]
    calidad = next((h for h in r.get("hallazgos") or [] if h["tipo"] == "calidad"), None)
    if not hall:
        return
    alta = sum(1 for h in hall if h["severidad"] == "alta")
    s = m.lamina("hallazgos", tn(len(hall), "{n} hallazgo fuera de lo normal; ", "{n} hallazgos fuera de lo normal; ")
                 + (traducir("{alta} para atender ya", alta=alta) if alta else traducir("ninguno urgente")), traducir("Hallazgos del análisis a fondo"),
                 traducir("Lo que se sale de lo normal para cada segmento, con qué hacer."))
    filas = _hallazgos_agrupados(hall)
    x, y, w, h = m.area
    if calidad:
        h -= 0.62
        forma(s, x, y + h + 0.14, w, 0.48, FONDO_MEDIO)
        _caja(s, x + 0.15, y + h + 0.16, w - 0.3, 0.44,
              "⚠ " + _corto(traducir("{valor}. Se corrige en «Ordenar y corregir».", valor=calidad['texto'].split('. ')[0].rstrip('.')), 200),
              11, False, MEDIO, vertical=MSO_ANCHOR.MIDDLE)
    filas = filas[:6] if w > 10 else filas[:5]
    for z in filas:
        if z.get("quienes"):
            narrar(s, f"{z['titulo'].split(':')[0]}: {', '.join(z['quienes'])}.")
    if w > 10:                                   # tablero de tarjetas
        columnas = 3 if len(filas) > 4 or len(filas) == 3 else 2 if len(filas) > 1 else 1
        renglones = -(-len(filas) // columnas)
        aw, ah = (w + 0.25) / columnas, (h + 0.25) / renglones
        for i, z in enumerate(filas):
            etiqueta, color, fondo = _PRIORIDAD.get(z["severidad"], _PRIORIDAD["baja"])
            cx, cy, cw, al = x + (i % columnas) * aw, y + (i // columnas) * ah, aw - 0.25, ah - 0.25
            panel(s, cx, cy, cw, al, color)
            _pastilla(s, cx + 0.22, cy + 0.2, traducir(etiqueta), color, fondo)
            _caja(s, cx + 0.22, cy + 0.6, cw - 0.42, al - 0.72,
                  [[(_corto(z["titulo"], 150), {"tam": 16, "negrita": True})], [("", {"tam": 4})],
                   [(traducir("Qué hacer: "), {"tam": 12.5, "negrita": True, "color": MUTED}), (_corto(z.get("accion") or "", 150), {"tam": 12.5, "color": MUTED})]])
        return
    alto = min(1.5, h / len(filas))
    for i, z in enumerate(filas):
        etiqueta, color, fondo = _PRIORIDAD.get(z["severidad"], _PRIORIDAD["baja"])
        cy = y + i * alto
        raya(s, x, cy, w, 0.015, LINEA)
        _pastilla(s, x, cy + 0.17, traducir(etiqueta), color, fondo)
        _caja(s, x + 1.25, cy + 0.12, w - 1.25, alto - 0.18,
              [[(_corto(z["titulo"], 130), {"tam": 15, "negrita": True})],
               [(traducir("Qué hacer: "), {"tam": 12, "negrita": True, "color": MUTED}), (_corto(z.get("accion") or "", 150), {"tam": 12, "color": MUTED})]])


def _dimension_principal(r: dict):
    dims = [i for i in r.get("dimensiones") or [] if 3 <= i["n"] <= 15]
    if not dims:
        dims = [i for i in r.get("dimensiones") or [] if i["n"] >= 2]
    if not dims:
        return None
    sup = [i for i in dims if re.search(r"supervisor", f"{i['dimension']} {i['etiqueta']}", re.I)]
    from core.encabezados import RE_PERSONA_INGLES

    persona = [i for i in dims if re.search(r"jefe|gerente|asesor|vendedor|agente|" + RE_PERSONA_INGLES,
                                            f"{i['dimension']} {i['etiqueta']}", re.I)]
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
    criterio = traducir("de su meta") if con_meta else traducir("frente a {mes_a}", mes_a=cf['mes_a'])
    n = len(tabla)
    if con_meta:
        llegan = int((filas[clave] >= 1).sum())
        cabeza = (traducir("Ninguno de los {n} llega a su meta", n=n) if not llegan else
                  traducir("Todos los {n} llegan a su meta", n=n) if llegan == len(filas) else traducir("{llegan} de {n} llegan a su meta", llegan=llegan, n=n))
        titulo = traducir("{cabeza}; el mejor, {segmento}, va en {primero}", cabeza=cabeza, segmento=primero.segmento, primero=cifra(primero[clave], True))
    else:
        suben = int((filas[clave] > 0).sum())
        titulo = traducir("{suben} de {n} crecen {criterio}; {segmento} lidera con {primero}", suben=suben, n=n, criterio=criterio,
                          segmento=primero.segmento, primero=cifra(primero[clave], True, True))
    if len(filas) > 8:
        filas = pd.concat([filas.head(4), filas.tail(4)])
    marca = traducir("La marca oscura indica el 100 % de la meta propia.") if con_meta else traducir("Cambio frente al cierre anterior.")
    if con_meta and m.oscura("cada_uno"):
        marca = traducir("La marca clara indica el 100 % de la meta propia.")
    s = m.lamina("cada_uno", titulo, traducir("Cómo va cada uno · {etiqueta} · {mes_corto}", etiqueta=info['etiqueta'], mes_corto=cf['mes_corto']),
                 f"{metrica_txt}   ·   {traducir('{a} de {b}', a=len(filas), b=n)}   ·   {marca}")
    x, y, w, h = m.area
    ancho_texto = 4.0 if w > 10 else 2.75
    h = min(h, 1.15 * len(filas))
    y += (m.area[3] - h) / 2
    valores = filas[clave].to_list()[::-1]
    nombres = [_corto(nombre, 24) for nombre in filas.segmento][::-1]
    if con_meta:
        # Barra apilada con una marca estrecha centrada en el 100 % de la meta de cada persona.
        ch = _grafico(s, XL_CHART_TYPE.BAR_STACKED, x, y, w - ancho_texto - 0.2, h, nombres,
                      [(traducir("Cumplimiento"), [min(v, 0.995) for v in valores]), (traducir("Distancia"), [max(0, 0.995 - v) for v in valores]),
                       (traducir("Meta propia"), [0.01] * len(valores)), (traducir("Excedente"), [max(0, v - 1.005) for v in valores])])
    else:
        ch = _grafico(s, XL_CHART_TYPE.BAR_CLUSTERED, x, y, w - ancho_texto - 0.2, h, nombres, [(traducir("Cambio"), valores)])
    _estilo_grafico(ch, _formato_pct('0" "%'), tam=13)
    _nombres_abajo(ch)
    _limpio(ch)
    ch.plots[0].gap_width = 55
    if min(valores) >= 0:
        ch.value_axis.minimum_scale = 0
    for serie, color in zip(ch.series, (_en_color(ACENTO), PISTA, TINTA, _en_color(ACENTO))):
        _rellenar(serie, color)
    alto = (h - 0.3) / len(filas)
    for k, (_, f) in enumerate(filas.iterrows()):
        cy = y + 0.15 + (k + 0.5) * alto - 0.24
        v = f[clave]
        color, etiqueta = _semaforo(tono_cumplimiento(v if con_meta else 1 + v))
        x0 = x + w - ancho_texto
        _caja(s, x0, cy, 1.25, 0.48, cifra(v, True, not con_meta), 19, True, color, vertical=MSO_ANCHOR.MIDDLE)
        pesa = traducir("Pesa {participacion}", participacion=cifra(f.participacion, True)) if pd.notna(f.get("participacion")) else ""
        if ancho_texto > 3:
            _caja(s, x0 + 1.3, cy, 1.3, 0.48, etiqueta, 13, True, color, vertical=MSO_ANCHOR.MIDDLE)
            _caja(s, x0 + 2.65, cy, 1.35, 0.48, pesa, 12, False, MUTED, vertical=MSO_ANCHOR.MIDDLE)
        else:
            _caja(s, x0 + 1.3, cy - 0.03, 1.45, 0.54, [[(etiqueta, {"negrita": True, "color": color, "tam": 12})], [(pesa, {"tam": 11, "color": MUTED})]],
                  vertical=MSO_ANCHOR.MIDDLE)
        narrar(s, traducir("{segmento} registra {v} {criterio}.", segmento=f.segmento, v=cifra(v, True, not con_meta), criterio=criterio))


def _quien_se_movio(m: _Mazo, r: dict, cf: dict, d: dict | None):
    """Quién suma y quién resta (barras) y, al lado, lo que se sale de lo normal: quién dejó de registrar y quién cambió
    de ritmo. Solo se dibujan las listas que traen a alguien."""
    mov = r.get("movimientos") or {}
    etq = {i["dimension"]: i["etiqueta"] for i in r.get("dimensiones") or []}

    def todos(clave):
        return [(dim, it) for dim, items in (mov.get(clave) or {}).items() for it in items]

    def ritmo(dim, it):
        propio = it.get('vs_anio_pasado') if it.get('vs_anio_pasado') is not None else it.get('ultimos3_vs')
        grupo = it.get('grupo_vs_anio_pasado') if it.get('grupo_vs_anio_pasado') is not None else it.get('grupo_ultimos3_vs')
        return traducir("{etq} · {vs_anio_pasado} vs {grupo_vs_anio_pasado} del grupo", etq=etq.get(dim, dim),
                        vs_anio_pasado=cifra(propio, pct=True, signo=True), grupo_vs_anio_pasado=cifra(grupo, pct=True, signo=True))

    dejaron = sorted(todos("dejaron"), key=lambda z: -z[1].get("aporte_mes", 0))
    caen = sorted(todos("caen"), key=lambda z: z[1].get("brecha_3m", 0))
    suben = sorted(todos("suben"), key=lambda z: -z[1].get("brecha_3m", 0))
    listas = [(traducir("Dejaron de registrar"), MALO, FONDO_MALO,
               [(it["segmento"], traducir("{etq} · {meses_sin} mes(es) sin registrar · aportaba {aporte_mes}/mes", etq=etq.get(dim, dim),
                                          meses_sin=it['meses_sin'], aporte_mes=cifra(it['aporte_mes']))) for dim, it in dejaron]),
              (traducir("Caen más que el grupo"), MEDIO, FONDO_MEDIO, [(it["segmento"], ritmo(dim, it)) for dim, it in caen]),
              (traducir("Crecen más que el grupo"), BUENO, FONDO_BUENO, [(it["segmento"], ritmo(dim, it)) for dim, it in suben])]
    listas = [z for z in listas if z[3]]
    aportes = ((d or {}).get("bloques") or {}).get("movimientos")
    if aportes:
        aportes = dict(aportes, suben=(aportes.get("suben") or [])[:4], bajan=(aportes.get("bajan") or [])[:4])
        filas = [(f, _numero_corto(f["delta"])) for f in aportes["suben"] + aportes["bajan"]]
        if not filas or any(v is None for _f, v in filas):
            aportes = None
    if not listas and not aportes:
        return
    titulo = (espanol(_plano(aportes["lectura"][0])) if aportes else
              traducir("Hay {n_dejaron} casos sin registro y {n_caen} con cambio de ritmo", n_dejaron=len(dejaron), n_caen=len(caen) + len(suben)))
    s = m.lamina("movio", titulo, traducir("Quién se movió · {dim}", dim=aportes['dim']) if aportes else traducir("Quién se movió · movimientos"),
                 traducir("Cambio frente a {contra} · {como} · verde suma, rojo resta", contra=aportes['contra'], como=aportes['como']) if aportes
                 else traducir("Solo lo que se sale de lo normal para cada uno (no las variaciones de todos los meses)."))

    def grafico(x, y, w, h):
        orden = sorted(filas, key=lambda z: z[1])
        ch = _grafico(s, XL_CHART_TYPE.BAR_CLUSTERED, x, y, w, min(h, 0.85 * len(orden) + 0.4), [_corto(f["nombre"], 26) for f, _v in orden],
                      [(traducir("Cambio"), [v for _f, v in orden])])
        fmt = _formato_eje(max(abs(v) for _f, v in orden))
        if "0.0" not in fmt and max(abs(v) for _f, v in orden) < 20 * (1e6 if "M" in fmt else 1e3):
            fmt = fmt.replace("#,##0", "#,##0.0")
        _estilo_grafico(ch, fmt, tam=13)
        _nombres_abajo(ch)
        _limpio(ch)
        ch.plots[0].gap_width = 50
        _rotulos(ch.plots[0], _con_signo(fmt), 13)
        _aire(ch, [v for _f, v in orden])
        _pintar(ch.plots[0].series[0], [BUENO if v >= 0 else MALO for _f, v in orden])

    def apoyo(x, y, w, h):
        columnas = len(listas) if w > 6 else 1
        aw, ah = (w + 0.3) / columnas, h / (len(listas) if columnas == 1 else 1)
        for k, (nombre, color, fondo, items) in enumerate(listas):
            cx, cy = (x + k * aw, y) if columnas > 1 else (x, y + k * ah)
            cw = aw - 0.3
            forma(s, cx, cy, cw, 0.48, fondo)
            _caja(s, cx + 0.16, cy, cw - 0.3, 0.48, f"{nombre} · {len(items)}", 14, True, color, vertical=MSO_ANCHOR.MIDDLE)
            caben = max(1, int((ah - 0.55) // 0.76))
            paso = min(1.0, (ah - 0.55) / max(1, min(caben, len(items))))
            for j, (quien, detalle) in enumerate(items[:caben]):
                _caja(s, cx + 0.16, cy + 0.57 + j * paso, cw - 0.24, 0.72,
                      [[(_corto(quien, 40), {"tam": 15, "negrita": True})], [(_corto(detalle, 90), {"tam": 11.5, "color": MUTED})]])

    if aportes and listas:
        m.componer(grafico, apoyo, parte=0.58, alto_apoyo=2.4)
    elif aportes:
        def dicho(x, y, w, h):
            lineas = []
            for clave, nombre in (("suben", traducir("Empujan")), ("bajan", traducir("Frenan"))):
                lineas += [f"**{nombre}**: " + ", ".join(f"{f['nombre']} {espanol(f['delta'])} ({f['var']})" for f in aportes[clave])] if aportes[clave] else []
            _que_dice(s, x, y, w, min(h, 3.4), lineas + [str(f) for f in aportes["lectura"][1:2]], tam=14)
        m.componer(grafico, dicho, parte=0.64, alto_apoyo=1.9)
    else:
        m.componer(apoyo)


def _mezcla(m: _Mazo, r: dict, metrica_txt: str):
    """De un cierre al otro en cascada: cuánto puso (o quitó) el volumen, la mezcla y el precio."""
    mx = r.get("mezcla")
    if not mx:
        return
    t = mx["total"]
    vals = [t["volumen"], t["mezcla"], t["precio"]]
    mayor = max(zip((traducir("del volumen"), traducir("de la mezcla"), traducir("del precio")), vals), key=lambda z: abs(z[1] or 0))
    desde, _, hasta = mx["base"].partition(" → ")
    s = m.lamina("porque", traducir("El cambio de {cambio} vino sobre todo {mayor} ({mayor2})", cambio=cifra(t['cambio'], signo=True), mayor=mayor[0],
                                    mayor2=cifra(mayor[1], signo=True)), traducir("Por qué cambió · volumen, mezcla y precio"),
                 f"{metrica_txt} · {mx['base']}",
                 heroe=(cifra(t["cambio"] / t["antes"], True, True), traducir("cambio total"), "") if t["antes"] else None)
    uni = str(mx["unidades"]).lower()
    partes = [(traducir("Volumen"), vals[0], traducir("{uni} {unidades_vs}. Vender más o menos unidades.", uni=uni, unidades_vs=cifra(t.get('unidades_vs'), pct=True, signo=True))),
              (traducir("Mezcla"), vals[1], traducir("vender más de lo caro o de lo barato (por {mezcla_por}).", mezcla_por=singular(mx['mezcla_por'])) if mx.get("mezcla_por")
               else traducir("vender más de lo caro o de lo barato.")),
              (traducir("Precio"), vals[2], traducir("valor por unidad {precio_unidad_vs} en cada tipo.", precio_unidad_vs=cifra(t.get('precio_unidad_vs'), pct=True, signo=True)))]
    pasos, corre = [], t["antes"]
    for v in vals:
        pasos.append((min(corre, corre + v), v))
        corre += v
    cascada = bool(hasta) and t["antes"] > 0 and min(b for b, _v in pasos) >= 0 and max(map(abs, vals)) >= 0.04 * t["antes"]

    def grafico(x, y, w, h):
        if cascada:
            nada = [None] * 5
            base, total, suma, resta = [nada[:] for _ in range(4)]
            total[0], total[4] = t["antes"], t["antes"] + t["cambio"]
            for i, (b, v) in enumerate(pasos, 1):
                base[i] = b
                (suma if v >= 0 else resta)[i] = abs(v)
            ch = _grafico(s, XL_CHART_TYPE.COLUMN_STACKED, x, y, w, h, [desde, *[f"{n}\n{espanol(cifra(v, signo=True))}" for n, v, _x in partes], hasta],
                          [(traducir("Base"), base), (traducir("Cierre"), total), (traducir("Aumento"), suma), (traducir("Disminución"), resta)])
            fmt = _formato_eje(t["antes"])
            _estilo_grafico(ch, fmt, tam=13)
            _limpio(ch)
            ch.value_axis.minimum_scale = 0
            ch.plots[0].gap_width, ch.plots[0].overlap = 40, 100
            ch.series[0].format.fill.background()
            for serie, color in zip(list(ch.series)[1:], (_en_color(SERIE), BUENO, MALO)):
                _rellenar(serie, color)
            for i in (0, 4):
                _rotular_paso(ch.series[1], i, cifra(total[i]), BLANCO)
            return
        ch = _grafico(s, XL_CHART_TYPE.COLUMN_CLUSTERED, x, y, w, h, [p[0] for p in partes], [(traducir("Efecto"), vals)])
        fmt = _formato_eje(max(abs(v) for v in vals))
        _estilo_grafico(ch, fmt, tam=13)
        _limpio(ch)
        ch.plots[0].gap_width = 60
        _rotulos(ch.plots[0], _con_signo(fmt), 14)
        _nombres_abajo(ch)
        _pintar(ch.plots[0].series[0], [BUENO if v >= 0 else MALO for v in vals])

    def apoyo(x, y, w, h):
        _que_dice(s, x, y, w, min(h, 4.3) if w < 6 else h, [f"**{n} {cifra(v, signo=True)}**: {x_}" for n, v, x_ in partes]
                  + ([traducir("Las tres partes suman exacto el cambio total.")] if w < 6 else []), tam=14 if w < 6 else 12)
    m.componer(grafico, apoyo, parte=0.64, alto_apoyo=1.75)


def _rotular_paso(serie, i, texto, color):
    marco = serie.points[i].data_label.text_frame
    marco.text = espanol(texto)
    r = marco.paragraphs[0].runs[0]
    r.font.size, r.font.bold, r.font.color.rgb = Pt(14), True, _rgb(color)


def _tres_columnas(m, s, columnas):
    """Listas lado a lado; una lista vacía no ocupa sitio."""
    columnas = [z for z in columnas if z[3]]
    x, y, w, h = m.area
    aw = (w + 0.3) / len(columnas)
    for k, (nombre, color, fondo, items, total) in enumerate(columnas):
        cx, cw = x + k * aw, aw - 0.3
        forma(s, cx, y, cw, 0.85, fondo)
        _caja(s, cx + 0.18, y, 0.95, 0.85, str(total), 32, True, color, vertical=MSO_ANCHOR.MIDDLE, fuente=m.fuente)
        _caja(s, cx + 1.1, y, cw - 1.2, 0.85, nombre, 16, True, color, vertical=MSO_ANCHOR.MIDDLE)
        paso = min(1.05, (h - 1.0) / len(items))
        for j, (texto, detalle) in enumerate(items):
            _caja(s, cx + 0.18, y + 1.0 + j * paso, cw - 0.3, paso - 0.06,
                  [[(_corto(texto, 75 if len(columnas) > 1 else 160), {"tam": 13, "negrita": True})]] + ([[(detalle, {"tam": 11.5, "color": MUTED})]] if detalle else []))


def _frente_al_mes_pasado(m: _Mazo, comp: dict):
    if not comp:
        return
    resumen = comp["resumen"].split(": ", 1)[-1]
    resumen = resumen[:1].upper() + resumen[1:]
    nuevos = [h for h in comp["nuevos"] if h["tipo"] in H.PROBLEMAS]
    resueltos = comp["resueltos"]
    siguen = [h for h in comp["siguen"] if h["tipo"] in H.PROBLEMAS]
    if not (nuevos or resueltos or siguen):
        datos = [i for i in comp.get("indicadores", []) if i.get("antes") is not None and i.get("ahora") is not None][:4]
        if datos:
            s = m.lamina("mes_a_mes", traducir("No aparecen problemas nuevos entre los dos cierres"), traducir("Mes a mes"), resumen)
            x, y, w, h = m.area
            alto = min(1.3, h / len(datos))
            for i, dato in enumerate(datos):
                cy = y + i * alto
                raya(s, x, cy, w, 0.015, LINEA)
                _caja(s, x, cy + 0.1, w * .35, alto - 0.2, dato["metrica"], 19, True, vertical=MSO_ANCHOR.MIDDLE)
                _caja(s, x + w * .37, cy + 0.1, w * .63, alto - 0.2, f"{cifra(dato['antes'])}   →   {cifra(dato['ahora'])}", 26, True, _en_color(ACENTO),
                      vertical=MSO_ANCHOR.MIDDLE, fuente=m.fuente)
        return
    s = m.lamina("mes_a_mes", resumen, traducir("Mes a mes"), traducir("Frente al informe de {mes}", mes=H.mes_txt(comp['anterior']['mes'])))
    _tres_columnas(m, s, [
        (traducir("Nuevos"), MALO, FONDO_MALO, [(h["titulo"], "") for h in nuevos[:5]], len(nuevos)),
        (traducir("Ya no aparecen"), BUENO, FONDO_BUENO, [(h["titulo"], h.get("nota", "").capitalize()) for h in resueltos[:5]], len(resueltos)),
        (traducir("Siguen igual"), MEDIO, FONDO_MEDIO,
         [(h["titulo"], traducir("Desde hace {meses} meses", meses=h['meses'])
           + (traducir(" o más") if h["meses"] >= comp.get("meses_historial", 99) else "")) for h in siguen[:5]], len(siguen))])


def _alertas(m: _Mazo, resultados: list[dict]):
    disparadas = [z for z in resultados or [] if z["disparos"]]
    if not disparadas:
        return
    s = m.lamina("alertas", traducir("Se activaron {n_disparadas} alertas del área", n_disparadas=len(disparadas)), traducir("Alertas del área"),
                 traducir("{n_disparadas} de las alertas definidas por el área se dispararon este mes.", n_disparadas=len(disparadas)))
    fichas = []
    for z in disparadas[:6]:
        casos = z["disparos"]
        lista = ", ".join(c["segmento"] + (f" ({c['cifra']})" if c["cifra"] else "") for c in casos[:8])
        if len(casos) > 8:
            lista += traducir(" y {n_casos} más", n_casos=len(casos) - 8)
        fichas.append((_corto(z["texto"], 120), _corto(lista, 220), tn(len(casos), "{n} caso", "{n} casos")))
    _fichas(m, s, fichas)


def _avisos(m, alertas):
    if not alertas:
        return
    s = m.lamina("alertas", traducir("Conviene revisar {n_alertas} señales de desempeño", n_alertas=len(alertas)), traducir("Alertas del periodo"),
                 traducir("Señales comerciales del panel para revisar en el siguiente corte"))
    _fichas(m, s, [(titulo, texto, "") for titulo, texto in alertas[:3]])


def _fichas(m, s, fichas):
    """De una a seis fichas que llenan la lámina: título, a quién toca y cuántos son."""
    x, y, w, h = m.area
    columnas = min(3, len(fichas)) if len(fichas) != 4 else 2
    renglones = -(-len(fichas) // columnas)
    aw, ah = (w + 0.25) / columnas, min((h + 0.25) / renglones, 3.9)
    for i, (titulo, texto, cuantos) in enumerate(fichas):
        cx, cy, cw, al = x + (i % columnas) * aw, y + (i // columnas) * ah, aw - 0.25, ah - 0.25
        panel(s, cx, cy, cw, al, MEDIO)
        arriba = 0.2
        if cuantos:
            _pastilla(s, cx + 0.24, cy + 0.22, cuantos, MEDIO, FONDO_MEDIO, 1.2)
            arriba = 0.62
        _caja(s, cx + 0.24, cy + arriba, cw - 0.46, al - arriba - 0.12,
              [[(titulo, {"tam": 18, "negrita": True, "fuente": m.fuente})], [("", {"tam": 5})], [(texto, {"tam": 15, "color": MUTED})]])


def _por_grupos(m: _Mazo, g: dict):
    if not g or len([f for f in g["filas"] if f["nivel"] == 0]) < 2:
        return
    arriba = [f for f in g["filas"] if f["nivel"] == 0]
    con_meta = any(f.get("cumplimiento") is not None for f in arriba)
    en_curso = any(f.get("cumpl_en_curso") is not None for f in g["filas"])
    if con_meta:
        orden = sorted([f for f in arriba if f["cumplimiento"] is not None], key=lambda f: -f["cumplimiento"])
        titulo = (traducir("{nombre} va en {cumplimiento} de su meta; {nombre2}, en {cumplimiento2}",
                           nombre=orden[0]['nombre'],
                           cumplimiento=f"{orden[0]['cumplimiento']:.0%}",
                           nombre2=orden[-1]['nombre'],
                           cumplimiento2=f"{orden[-1]['cumplimiento']:.0%}")) if len(orden) >= 2 else traducir("Por grupos")
    else:
        orden = sorted([f for f in arriba if f["var"] is not None], key=lambda f: -f["var"])
        cae = len(orden) >= 2 and orden[-1]["var"] < 0
        titulo = traducir("{primero} crece {cambio}; {ultimo} cae {cambio_ultimo}" if cae else
                          "{primero} crece {cambio}; {ultimo} sube {cambio_ultimo}",
                          primero=orden[0]["nombre"], cambio=f"{orden[0]['var']:+.0%}", ultimo=orden[-1]["nombre"],
                          cambio_ultimo=f"{orden[-1]['var']:+.0%}") if len(orden) >= 2 else traducir("Por grupos")
    niveles = " › ".join(map(str, g["niveles"]))
    s = m.lamina("grupos", titulo, traducir("Por grupos · {niveles}", niveles=niveles),
                 traducir("{mes} frente a {anterior} · {n_arriba} grupos", mes=str(g['meses']['mes']).capitalize(), anterior=g['meses']['anterior'],
                          n_arriba=len(arriba))
                 + (traducir(" · lo normal hoy es {normal_hoy}", normal_hoy=f"{g['normal_hoy']:.0%}") if en_curso and g.get("normal_hoy") else ""))
    # Filas: cada grupo y, debajo, quien va más atrás en él (contra su meta, si no contra su mes anterior).
    miembros, padre = {}, None
    for f in g["filas"]:
        if f["nivel"] == 0:
            padre = f["nombre"]
        elif f["nivel"] == 1 and padre is not None:
            miembros.setdefault(padre, []).append(f)
    clave_m = "cumplimiento" if con_meta else "var"
    filas = [dict(g["total"], nombre=traducir("Total"), nivel=-1, lectura="")]
    grupos_vistos = (orden or arriba)[:10]
    for f in grupos_vistos:
        filas.append(f)
        hijos = [h for h in miembros.get(f["nombre"], []) if h.get(clave_m) is not None]
        if hijos and len(hijos) > 1 and len(grupos_vistos) <= 5:
            atras = min(hijos, key=lambda h: h[clave_m])
            filas.append(dict(atras, nombre=traducir("↳ más atrás: {nombre}", nombre=atras['nombre'])))
    x, y, w, h = m.area
    cols = [(traducir("Grupo"), 3.0), (traducir("Cierre"), 1.45), (traducir("Cambio"), 1.25)]
    if con_meta:
        cols += [(traducir("Meta"), 1.4), (traducir("Cumpl."), 1.25)]
    if en_curso:
        cols += [(traducir("Meta a la fecha"), 1.75)]
    cols += [(traducir("Lectura"), w - sum(a for _, a in cols))]
    alto = min(0.5, (h - 0.02) / (len(filas) + 1))
    letra = 13 if alto >= 0.42 else 11.5 if alto >= 0.37 else 10.5
    tabla = s.shapes.add_table(len(filas) + 1, len(cols), Inches(x), Inches(y), Inches(w), Inches(alto * (len(filas) + 1))).table
    tabla._tbl.tblPr.find(qn("a:tableStyleId")).text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"      # sin cuadrícula  # idioma: no
    for fila in tabla.rows:
        fila.height = Inches(alto)
    for j, (t, a) in enumerate(cols):
        tabla.columns[j].width = Inches(a)
        _celda(tabla.cell(0, j), t, letra, True, BLANCO, CABEZA, PP_ALIGN.LEFT if j in (0, len(cols) - 1) else PP_ALIGN.RIGHT)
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
            valores += [(cifra(ce, pct=True) if ce is not None else "—", tono.get(f.get("tono_en_curso"), MUTED), PP_ALIGN.RIGHT)]
        base = f.get("cumplimiento")
        if base is None and f.get("var") is not None:
            base = 1 + f["var"]
        color, texto = _semaforo(tono_cumplimiento(base))
        valores += [(texto, color, PP_ALIGN.LEFT)]
        for j, (texto, color, alinear) in enumerate(valores):
            _celda(tabla.cell(i, j), texto, letra - (0.5 if f["nivel"] > 0 else 0), grupo or j == len(valores) - 1, color, fondo, alinear)


def _canales(m: _Mazo, L: dict, matriz: dict):
    if not L or not L["peso"]:
        return
    s = m.lamina("canales", _plano(L["titular"]), traducir("Canales · por {canal}", canal=singular(matriz['canal'])), _plano(L["texto"]))
    paleta = [_en_color(ACENTO), "0E7490", "64748B", _en_color(PURPURA), "0891B2", "865185", "94A3B8"]
    colores = {str(p["nombre"]): paleta[i % len(paleta)] for i, p in enumerate(L["peso"])}
    m.colores.update(colores)
    x, y, w, h = m.area
    alto = h - 1.45
    ch = _grafico(s, XL_CHART_TYPE.DOUGHNUT, x, y, 4.5, alto, [p["nombre"] for p in L["peso"]], [(traducir("Parte del total"), [p["part"] for p in L["peso"]])])
    ch.has_title, ch.has_legend = False, True
    ch.legend.position, ch.legend.include_in_layout = XL_LEGEND_POSITION.BOTTOM, False
    ch.legend.font.size, ch.legend.font.color.rgb = Pt(12), _rgb(MUTED)
    plot = ch.plots[0]
    _rotulos(plot, _formato_pct('0" "%'), 13, BLANCO)
    plot.data_labels.show_percentage = True
    plot.data_labels.show_value = False
    _pintar(plot.series[0], [colores[str(p["nombre"])] for p in L["peso"]])
    filas = sorted([f for f in matriz["filas"] if f["crecimiento"] is not None], key=lambda f: -f["crecimiento"])[:8]
    if not filas:
        return
    vals = [f["crecimiento"] / 100 for f in filas][::-1]
    _caja(s, x + 4.6, y, 3.7, 0.35, traducir("Cambio frente al mes anterior"), 13, True)
    ch2 = _grafico(s, XL_CHART_TYPE.BAR_CLUSTERED, x + 4.5, y + 0.35, 3.9, min(alto - 0.35, 0.62 * len(filas) + 0.3),
                   [_corto(str(f["canal"]), 24) for f in filas][::-1], [(traducir("Cambio"), vals)])
    _estilo_grafico(ch2, _formato_pct('0" "%'))
    _limpio(ch2)
    _nombres_abajo(ch2)
    ch2.plots[0].gap_width = 50
    _rotulos(ch2.plots[0], _formato_pct('+0" "%;-0" "%;0" "%'), 13)
    _aire(ch2, vals, 0.3)
    _pintar(ch2.plots[0].series[0], [colores.get(str(f["canal"]), GRIS) for f in filas[::-1]])
    _que_dice(s, x + 8.7, y, w - 8.7, alto, L["lectura_rumbo"], tam=14)
    acciones = [f"**{a['titulo']}** · {a['texto']}" for a in L["acciones"] if not _MENCIONA_META[idioma()].search(a["texto"])]
    if not acciones:
        acciones = [f"**{f['titulo']}** · {f['texto']}" for f in L["mueve"]]
    _que_dice(s, x, y + h - 1.25, w, 1.25, [_plano(a) if a.count("**") % 2 else a for a in acciones[:2]], traducir("Qué revisar"), 12.5)


def _cambio_canales(m, matriz, lectura):
    filas = sorted(matriz["filas"], key=lambda f: abs(f["delta"]), reverse=True)[:8]
    if not filas or not filas[0]["delta"]:
        return
    mayor = filas[0]
    s = m.lamina("porque", traducir("{canal} explica el mayor cambio ({delta})", canal=mayor['canal'], delta=cifra(mayor['delta'], signo=True)),
                 traducir("Por qué cambió"), _plano(lectura["lectura_aporte"][0]))

    def grafico(x, y, w, h):
        ch = _grafico(s, XL_CHART_TYPE.BAR_CLUSTERED, x, y, w, min(h, 0.85 * len(filas) + 0.4), [str(f["canal"]) for f in filas][::-1],
                      [(traducir("Aporte"), [f["delta"] for f in filas][::-1])])
        fmt = _formato_eje(abs(mayor["delta"]))
        _estilo_grafico(ch, fmt, tam=13)
        _limpio(ch)
        _nombres_abajo(ch)
        ch.plots[0].gap_width = 50
        _rotulos(ch.plots[0], _con_signo(fmt), 13)
        _aire(ch, [f["delta"] for f in filas])
        _pintar(ch.series[0], [m.colores.get(str(f["canal"]), _en_color(SERIE)) for f in filas[::-1]])
    datos = [f"**{p['titulo']}** · {_plano(p['texto'])}" for p in lectura["mueve"]] or [f"**{p['nombre']}** · {_plano(p['nota'])}" for p in lectura["aporte"]]
    m.componer(grafico, lambda x, y, w, h: _que_dice(s, x, y, w, h, datos[:4], traducir("Desglose"), 14), parte=0.58, alto_apoyo=2.2)


def _finanzas(m: _Mazo, L: dict):
    if not L or not L.get("cifras") or L["columnas"]["ingreso"] == L["columnas"].get("cantidad"):
        return
    s = m.lamina("finanzas", _plano(L["titular"]), traducir("Finanzas · {mes}", mes=L['mes']), _plano(L["texto"]))
    x, y, w, h = m.area
    if L.get("margen") is None or not L.get("por_dim"):
        tarjetas_en(s, x, y, w, 1.6, [(c["valor"], c["etiqueta"], c["nota"], "") for c in L["cifras"][:4]], 4)
        frases = (L.get("concentracion") or {}).get("lectura", []) + L.get("reparto", [])[:1]
        frases = frases or L.get("lectura_ingresos") or L.get("frases") or [L["texto"]]
        _que_dice(s, x, y + 1.9, w, h - 1.9, frases, traducir("Lectura del cierre"), 17)
        return
    tarjetas_en(s, x, y, w, 1.4, [(c["valor"], c["etiqueta"], c["nota"], c["tono"]) for c in L["cifras"][:4]], 4)
    pdim = L["por_dim"]
    filas = pdim["filas"][:10]
    vals = [float(f["valor"].replace("%", "").strip()) / 100 if f["valor"].endswith("%") else 0 for f in filas][::-1]
    fmt = _formato_pct('0" "%')
    ch = _grafico(s, XL_CHART_TYPE.BAR_CLUSTERED, x, y + 1.6, 7.4, h - 1.6, [_corto(f["nombre"], 24) for f in filas][::-1], [(traducir("Margen"), vals)])
    _estilo_grafico(ch, fmt, tam=13)
    _limpio(ch)
    _nombres_abajo(ch)
    if min(vals) >= 0:
        ch.value_axis.minimum_scale = 0         # un eje que arranca en 31 % hacía ver triple una diferencia de un punto
    ch.plots[0].gap_width = 50
    _rotulos(ch.plots[0], fmt, 13)
    _pintar(ch.plots[0].series[0], [{"mal": MALO, "bien": BUENO}.get(f["tono"], _en_color(SERIE)) for f in filas[::-1]])
    acciones = [f"**{_plano(a['titulo'])}**: {_plano(a['texto'])}" for a in L["acciones"][:3]]
    frases = pdim["lectura"] + acciones
    if len(frases) < 3:
        frases += ((L.get("concentracion") or {}).get("lectura") or []) + (L.get("lectura_ingresos") or [])
    _que_dice(s, x + 7.75, y + 1.65, w - 7.75, h - 1.65, list(dict.fromkeys(frases))[:4], traducir("Qué dice y qué hacer"), 13)


def _futuro(m, s, pts, futuros, lista):
    """Los meses cerrados y, en claro, lo que se espera: la misma barra para lo que lleva el mes y lo que le falta."""
    def grafico(x, y, w, h):
        real = [p["valor"] if p["tipo"] == "real" else (p.get("lleva") if p["tipo"] == "en_curso" else None) for p in pts]
        est = [None if p["tipo"] == "real" else (p["valor"] - (p.get("lleva") or 0) if p["tipo"] == "en_curso" else p["valor"]) for p in pts]
        ch = _grafico(s, XL_CHART_TYPE.COLUMN_STACKED, x, y, w, h, [p["mes"] for p in pts], [(traducir("Real"), real), (traducir("Estimado"), est)])
        _estilo_grafico(ch, _formato_eje(max(p["valor"] for p in pts)), leyenda=True)
        ch.value_axis.minimum_scale = 0
        ch.plots[0].gap_width = 45
        for serie, color in zip(ch.plots[0].series, (_en_color(SERIE), _en_color("A5B4FC"))):
            _rellenar(serie, color)
    m.componer(grafico, lambda x, y, w, h: tarjetas_en(s, x, y, w, h, lista, 3), alto_apoyo=1.5)


def _proyeccion_nueva(m: _Mazo, L: dict, metrica_txt: str):
    if not L:
        return
    reales = [p for p in L["puntos"] if p["tipo"] == "real"][-8:]
    futuros = [p for p in L["puntos"] if p["tipo"] != "real"][:3]
    if not futuros:
        return
    s = m.lamina("proyeccion", _plano(L["titular"]).split(";")[0], traducir("Hacia dónde va"),
                 traducir("{metrica_txt} · La parte clara es una estimación. El rango indica la incertidumbre del pronóstico.", metrica_txt=metrica_txt),
                 heroe=(cifra(futuros[0]["valor"]), futuros[0]["mes"] + traducir("   ·   Estimación"), ""))
    narrar(s, L["texto"])
    lista = [(cifra(p["valor"]), p["mes"] + traducir("   ·   Estimación"),
              _rango(p["lo"], p["hi"]) if p.get("lo") is not None else traducir("Al corte lleva {lleva}", lleva=cifra(p.get('lleva'))), "") for p in futuros]
    _futuro(m, s, reales + futuros, futuros, lista)


def _proyeccion(m: _Mazo, df, schema, r: dict, metrica_txt: str, cf: dict):
    """La misma lámina para un informe que trae los meses en columnas."""
    from core.forecast import proyeccion_cierre
    ctx = r.get("contexto") or {}
    metrica = r.get("metrica")
    if not metrica or metrica not in df.columns or not ctx.get("columna"):
        return
    suma = calculo_automatico(df, schema, metrica) == "Suma"
    proy = proyeccion_cierre(df, schema, metrica, ctx["columna"], ctx["mes_b"], bool(ctx.get("parcial")), suma)
    res = proy["res"]
    filas = [f for f in proy["filas"] if f["tipo"] in {"mes", "en_curso"}][:3]
    if not res.get("viable") or not filas:
        return
    s = m.lamina("proyeccion", traducir("El próximo cierre se estima en {estimado}", estimado=cifra(filas[0]['estimado'])), traducir("Hacia dónde va"),
                 traducir("{metrica_txt}, con el error medido sobre los propios datos (confianza {confianza}).", metrica_txt=metrica_txt,
                          confianza=res.get('confianza', 'baja')),
                 heroe=(cifra(filas[0]["estimado"]), H.mes_txt(str(filas[0]["periodo"]), True), ""))
    pts = [{"mes": _mes_breve(pd.Period(i, "M")), "tipo": "real", "valor": float(v)} for i, v in res["historico"].tail(8).items()]
    pts += [{"mes": _mes_breve(f["periodo"]), "tipo": f["tipo"], "valor": f["estimado"], "lleva": f.get("lleva")} for f in filas]
    lista = []
    for f in proy["filas"]:
        if f["tipo"] == "anio":
            titulo = traducir("Cierre del año {year}", year=f['periodo'].year)
        elif f["tipo"] == "en_curso":
            titulo = traducir("Cierre de {periodo} (en curso)", periodo=H.mes_txt(str(f['periodo'])))
        elif f is filas[0]:
            titulo = H.mes_txt(str(f['periodo'])).capitalize()
        else:
            continue
        rango = _rango(f['probable_min'], f['probable_max']) if f.get("probable_min") is not None else _rango(f["minimo"], f["maximo"])
        lista.append((f"≈ {cifra(f['estimado'])}", titulo, rango, ""))
    _futuro(m, s, pts, filas, lista)


def _anio_vs_anio(m: _Mazo, d):
    if not d:
        return
    a, b = d["anio"], d["anio_ant"]
    meses = d["meses"]
    acum = d["acumulado"] or {}
    sub = traducir("Mismos meses completos")
    if acum:
        sub += traducir(" · {real} frente a {real_ant}", real=cifra(acum['real']), real_ant=cifra(acum['real_ant']))
        if acum.get("dif") is not None:
            sub += traducir(" · {puntos} de cumplimiento", puntos=_puntos(acum["dif"]))
    if any(x["parcial"] or x["parcial_ant"] for x in meses):
        sub += traducir(" · * mes a medias, rayado")
    s = m.lamina("anio", d["titular"], traducir("Año contra año · {a} contra {b}", a=a, b=b), sub)
    pdim = d["por_dim"] or {}
    clave = "dif" if pdim.get("con_meta") else "var"
    filas = [x for x in pdim.get("filas", []) if x[clave] is not None][:8]

    def grafico(x, y, w, h):
        ch = _grafico(s, XL_CHART_TYPE.COLUMN_CLUSTERED, x, y, w, h, [z["mes"] + ("*" if z["parcial"] or z["parcial_ant"] else "") for z in meses],
                      [(str(a), [z["real"] for z in meses]), (str(b), [z["real_ant"] for z in meses])])
        valores = [z[k] or 0 for z in meses for k in ("real", "real_ant")]
        _estilo_grafico(ch, _formato_eje(max(abs(v) for v in valores)), True, 12)
        ch.plots[0].gap_width, ch.plots[0].overlap = 45, -5
        if min(valores) >= 0:
            ch.value_axis.minimum_scale = 0
        for serie, color in zip(ch.series, (_en_color(SERIE), GRIS)):
            _rellenar(serie, color)
        for i, z in enumerate(meses):
            for j, parte, color in ((0, "parcial", _en_color(SERIE)), (1, "parcial_ant", GRIS)):
                if z[parte]:
                    relleno = ch.series[j].points[i].format.fill
                    relleno.patterned()
                    relleno.pattern = MSO_PATTERN_TYPE.LIGHT_DOWNWARD_DIAGONAL
                    relleno.fore_color.rgb = _rgb(color)
                    relleno.back_color.rgb = _rgb(BLANCO)
        for serie in ch.series:
            _sin_invertir(serie)

    def apoyo(x, y, w, h):
        if not filas:
            _que_dice(s, x, y, w, h, d["lectura"], tam=14)
            return
        _caja(s, x, y, w, 0.38, traducir("Diferencia contra su meta (pp)") if clave == "dif" else traducir("Variación de su ejecución"), 14, True)
        g = _grafico(s, XL_CHART_TYPE.BAR_CLUSTERED, x, y + 0.4, w, min(h - 0.4, 0.8 * len(filas) + 0.3), [_corto(z["nombre"], 23) for z in filas[::-1]],
                     [(traducir("Δ pp") if clave == "dif" else traducir("Variación"), [z[clave] * 100 for z in filas[::-1]])])
        fmt = _formato_pct('0.0" pp"' if clave == "dif" else '0.0" %"')
        _estilo_grafico(g, fmt, False, 12)
        _limpio(g)
        _nombres_abajo(g)
        g.plots[0].gap_width = 50
        _rotulos(g.plots[0], "+" + fmt + ";-" + fmt, 12)
        _aire(g, [z[clave] * 100 for z in filas], 0.35)
        _pintar(g.series[0], [BUENO if z[clave] >= 0 else MALO for z in filas[::-1]])
    m.componer(grafico, apoyo, parte=0.62, alto_apoyo=2.3)
    narrar(s, *d["lectura"], *pdim.get("lectura", []),
           *([traducir("Acumulado {rango}: {real} frente a {real_ant}.", rango=acum['rango'], real=cifra(acum['real']), real_ant=cifra(acum['real_ant']))]
             if acum else []))


def _cierre_anual(m: _Mazo, d):
    """Una sola cifra que se recuerde: en cuánto cerraría el año."""
    proy = (d or {}).get("proyeccion")
    if not proy:
        return
    a, b = d["anio"], d["anio_ant"]
    s = m.lamina("anual", proy["lectura"], traducir("Proyección del año"), traducir("Estimación de cierre anual"))
    x, y, w, h = m.area
    puntos = [traducir("Lo que ya se vendió más lo estimado para los meses que faltan hasta diciembre.")]
    if proy.get("minimo") is not None and proy.get("maximo") is not None:
        puntos.insert(0, traducir("Rango probable: {minimo}.", minimo=_rango(proy['minimo'], proy['maximo'])))
    if proy.get("nota_meta"):
        puntos.append(proy["nota_meta"])
    if proy.get("estimado") is None:
        _caja(s, x, y + 0.5, w, 2.5, proy["lectura"], 30, True, fuente=m.fuente)
        return
    _caja(s, x, y + 0.2, 7.4, 0.4, f"{traducir('Cierre estimado')} · {traducir('Año {a}', a=a)}", 16, True, MUTED)
    _caja(s, x, y + 0.6, 7.6, 1.75, cifra(proy["estimado"]), 96, True, TINTA, fuente=m.fuente)
    raya(s, x + 0.03, y + 2.55, 1.2, 0.05, _en_color(ACENTO))
    _caja(s, x, y + 2.8, 6.9, 1.8, puntos, 17, False, MUTED)
    lista = []
    if proy.get("cumpl") is not None:
        lista.append((cifra(proy["cumpl"], True), traducir("Cumplimiento proyectado"), traducir("Meta de {a}: {meta}", a=a, meta=cifra(proy['meta'])),
                      tono_cumplimiento(proy["cumpl"])))
    if proy.get("var") is not None:
        lista.append((cifra(proy["var"], True, True), traducir("Frente a {b}", b=b), traducir("Cierre estimado contra ese año"), tono_cumplimiento(1 + proy["var"])))
    if proy.get("real_ant") is not None:
        lista.append((cifra(proy["real_ant"]), traducir("Ejecución {b}", b=b), traducir("Año completo") if proy.get("meses_ant") == 12
                      else traducir("{meses_ant} meses con datos", meses_ant=proy.get('meses_ant')), ""))
    tarjetas_en(s, x + 8.0, y + 0.1, w - 8.0, h - 0.1, lista, 3)


def _valor_de(p) -> str:
    """Lo que vale un frente en plata, o nada: «Sin estimar» en grande no le sirve a nadie."""
    return cifra(p["impacto"]) if p.get("impacto") else ""


def _plan(m, plan):
    planes = plan.get("planes", [])[:3]
    if not planes:
        return
    primero = planes[0]
    valor = traducir(" (vale {impacto} al mes)", impacto=cifra(primero['impacto'])) if primero.get("impacto") else ""
    que_hacer = primero["titulo"][0].lower() + primero["titulo"][1:]
    titulo = traducir("Primero: {que_hacer}{valor}", que_hacer=que_hacer, valor=valor)
    if (primero.get("casos") or [{}])[0].get("nombre"):
        titulo = traducir("Primero: {que_hacer} en {nombre}{valor}", que_hacer=que_hacer, nombre=primero['casos'][0]['nombre'], valor=valor)
    s = m.lamina("plan", titulo, traducir("Plan de acción"), traducir("{n_planes} frentes en orden de atención · controles para la próxima revisión", n_planes=len(planes)))
    x, y, w, h = m.area
    columnas = m.estilo != "ejecutivo"        # en columnas o en filas, según el estilo
    for i, p in enumerate(planes):
        narrar(s, p.get("situacion"), *(p.get("pasos") or []), p.get("medir"))
        medida = p.get("medir") or ""
        if p.get("casos"):
            medida = traducir("+{semanal} por semana", semanal=cifra(sum(c["semanal"] for c in p["casos"])))
        quien, paso = responsable(p, m.personas), (p.get("pasos") or [p.get("situacion")])[0]
        if columnas:
            aw = (w + 0.25) / len(planes)
            cx, cw = x + i * aw, aw - 0.25
            panel(s, cx, y, cw, h, _en_color(ACENTO))
            _caja(s, cx + 0.24, y + 0.18, 1, 0.75, f"{i + 1}", 40, True, _en_color(ACENTO), fuente=m.fuente)
            _caja(s, cx + 1.0, y + 0.26, cw - 1.2, 0.7, p["titulo"], 17, True, vertical=MSO_ANCHOR.MIDDLE)
            _caja(s, cx + 0.24, y + 1.08, cw - 0.46, 2.0, paso, 14, False, MUTED)
            raya(s, cx + 0.24, y + h - 1.55, cw - 0.48, 0.015, LINEA)
            _caja(s, cx + 0.24, y + h - 1.45, cw - 0.46, 0.5, quien, 12.5, True, TINTA)
            _caja(s, cx + 0.24, y + h - 0.95, cw - 0.46, 0.82, medida, 13.5, True, _en_color(ACENTO))
        else:
            alto = (h + 0.2) / len(planes)
            cy, al = y + i * alto, alto - 0.2
            panel(s, x, cy, w, al, _en_color(ACENTO))
            _caja(s, x + 0.25, cy + 0.14, 0.7, 0.65, f"{i + 1}", 34, True, _en_color(ACENTO), fuente=m.fuente)
            _caja(s, x + 1.0, cy + 0.18, 2.8, al - 0.62, p["titulo"], 17, True)
            _caja(s, x + 1.0, cy + al - 0.42, 2.9, 0.34, quien, 11.5, True, _en_color(ACENTO))
            _caja(s, x + 4.1, cy + 0.18, 5.2, al - 0.3, paso, 14, vertical=MSO_ANCHOR.MIDDLE)
            _caja(s, x + 9.55, cy + 0.18, w - 9.8, al - 0.3, medida, 15, True, _en_color(ACENTO), vertical=MSO_ANCHOR.MIDDLE)


def _decisiones(m, plan):
    planes = plan.get("planes", [])[:3]
    if not planes:
        return
    s = m.lamina("decisiones", traducir("Acordar responsables y revisar el avance semanal"), traducir("Decisiones para el comité"),
                 traducir("Responsables propuestos. El valor mensual indica la brecha a recuperar, sin sumar casos."))
    x, y, w, h = m.area
    alto = min(1.6, h / len(planes))
    for i, p in enumerate(planes):
        cy = y + i * alto
        casos = p.get("casos") or []
        decision = (traducir("Acordar una meta mensual de {objetivo}", objetivo=cifra(casos[0]['objetivo'])) if len(casos) == 1
                    else (p.get("pasos") or [p["titulo"]])[0])
        valor = _valor_de(p)
        raya(s, x, cy, w, 0.015, LINEA)
        _caja(s, x, cy + 0.14, 0.9, alto - 0.3, f"{i + 1}", 48, True, _en_color(ACENTO), fuente=m.fuente)
        ancho = w - 1.0 - (2.7 if valor else 0)
        _caja(s, x + 1.0, cy + 0.14, ancho, alto - 0.68, decision, 20, True)
        _caja(s, x + 1.0, cy + alto - 0.5, ancho, 0.38, _quien(responsable(p, m.personas)), 14, True, _en_color(ACENTO))
        if valor:
            _caja(s, x + w - 2.5, cy + 0.14, 2.5, 0.72, valor, 34, True, TINTA, PP_ALIGN.RIGHT, fuente=m.fuente)
            _caja(s, x + w - 2.5, cy + 0.86, 2.5, 0.3, traducir("Valor mensual"), 12, True, MUTED, PP_ALIGN.RIGHT)
        narrar(s, p["titulo"], p.get("medir"))


def _quien(nombre: str) -> str:
    return nombre if nombre.startswith(traducir("Responsable de {nombres}", nombres="").rstrip()) else traducir("Responsable propuesto  ·  {nombre}", nombre=nombre)


def _renglones(m, s, items, tam=20):
    """Dos o tres ideas con aire: título y texto, una debajo de otra."""
    x, y, w, h = m.area
    alto = min(h / len(items), 2.9)
    for i, (titulo, texto) in enumerate(items):
        cy = y + i * alto
        raya(s, x, cy, w, 0.03 if not i else 0.015, _en_color(ACENTO) if not i else LINEA)
        if titulo:
            _caja(s, x, cy + 0.16, w, 0.5, titulo, tam, True, _en_color(ACENTO), fuente=m.fuente)
        arriba = 0.7 if titulo else 0.2
        _caja(s, x, cy + arriba, w, alto - arriba - 0.1, texto, 15 if titulo else tam)


def _controles(m, controles, alcance=""):
    if not controles:
        return
    s = m.lamina("calidad", traducir("Validar los registros señalados antes de actuar"), traducir("Anexo · Calidad del dato"),
                 traducir("Son indicios para revisar con el archivo original."))
    _renglones(m, s, [(p["titulo"], [p.get("situacion") or "", (p.get("pasos") or [""])[0]]) for p in controles[:2]]
               + ([(traducir("Qué suma este informe"), alcance)] if alcance else []))


def _causa(m, ger):
    datos = [f for f in ger.get("frases", []) if f]
    if not datos:
        return
    s = m.lamina("causa", _plano(datos[0]), traducir("Por qué cambió"), _plano(ger.get("titular") or ""))
    _renglones(m, s, [("", _plano(f)) for f in (datos[1:] or datos)[:4]], 18)


def _numero_corto(texto):
    """«+8.8M» → 8 800 000; «-541.6K» → -541 600 (las cifras de los motores vienen escritas así)."""
    t = str(texto or "").replace(" ", "").replace("\u2212", "-")
    if idioma() == "en":
        t = t.replace(",", "")        # «1,088» son mil ochenta y ocho
    hallado = re.fullmatch(r"([+-]?)(\d+(?:[.,]\d+)?)(milM|M|K|B|mil)?", t)
    if not hallado:
        return None
    signo, num, suf = hallado.groups()
    v = float(num.replace(",", ".")) * {"milM": 1e9, "B": 1e9, "M": 1e6, "K": 1e3, "mil": 1e3, None: 1}[suf]
    return -v if signo == "-" else v


def _plano(texto: str) -> str:
    return str(texto or "").replace("**", "")


def _titulo_tendencia(principal: dict) -> str | None:
    serie = [v for v in (principal.get("serie") or {}).values() if v is not None]
    if len(serie) < 3:
        return None
    ultimo, promedio = serie[-1], sum(serie) / len(serie)
    if ultimo >= max(serie):
        return traducir("El último mes fue el mejor de los últimos {n_serie}",
                        n_serie=len(serie))
    dif = (ultimo / promedio - 1) if promedio else 0
    return traducir("El último mes está {dif} por encima del promedio de {n} meses" if dif >= 0 else
                    "El último mes está {dif} por debajo del promedio de {n} meses",
                    dif=pct(abs(dif) * 100, 0), n=len(serie))


# ── Punto de entrada ──────────────────────────────────────────────────────
def build_pptx_report(df: pd.DataFrame, schema: dict, dashboard: dict, filename: str, sheet: str,
                      scope_label: str = "", resultados_alertas: list | None = None,
                      comparacion: dict | None = None, workbook: dict | None = None, filtros: dict | None = None,
                      anio_vs=None, estilo: str | None = "automatico", extension: str | None = "completa") -> bytes:
    """La presentación .pptx completa, en formato de comité: cada lámina con su título-conclusión (la
    frase que hay que llevarse), un gráfico nativo editable y «qué dice». Usa las MISMAS lecturas que
    la app (core/inicio, core/resumen_dia, core/grupos, core/comercial, core/finanzas,
    core/forecast.lectura_proyeccion), así que lo que se proyecta coincide con la pantalla y el Excel.
    `estilo`: uno de `report_estilos.ESTILOS`; `extension`: «completa» o «corta».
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
    metrica_txt = principal["metrica"] if principal else traducir("Registros")
    mb = ctx.get("mes_b")
    cf = {"mes_largo": H.mes_txt(str(mb)) if mb is not None else "", "mes_corto": H.mes_txt(str(mb), True) if mb is not None else "",
          "mes_a": H.mes_txt(str(ctx["mes_a"]), True) if ctx.get("mes_a") is not None else "",
          "mes_ly": H.mes_txt(str(ctx["mes_ly"]), True) if ctx.get("mes_ly") is not None else "",
          "anio": mb.year if mb is not None else ""}
    pie = f"{NOMBRE_APP} · {sheet}" + \
          (f" · {scope_label}" if scope_label and scope_label not in {traducir("Sin filtros aplicados"), traducir("Hoja completa")} else "")
    semilla, turno = f"{sheet}|{scope_label}", mb.year * 12 + mb.month if mb is not None else 0
    m = _Mazo(_corto(pie, 110), elegir_estilo(estilo, semilla, turno), (zlib.crc32(semilla.encode("utf-8")) + turno) % 2)
    corta = extension == "corta"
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
    tarjetas = _tarjetas(d or {}) or [(miles(len(df)), traducir("Registros"), traducir("Selección actual"), ""),
                                      (str(len(df.columns)), traducir("Columnas"), traducir("Archivo de origen"), "")]
    _portada(m, traducir("Informe de {metrica}", metrica=metrica_txt.lower() if idioma() == "es" else metrica_txt) if principal else traducir("Informe · {sheet}", sheet=sheet),
             (periodo.capitalize() + " · " if periodo else "") + str(sheet),
             traducir("{filename} · {valor} · Preparado el {valor2}", filename=filename, valor=scope_label or traducir("Hoja completa"),
                      valor2=_hoy()) + "\n" + (nota_mes(analisis_schema) or que_incluye(analisis_df, analisis_schema)), titular, tarjetas)
    if not fecha and not principal:
        s = m.lamina("calidad", traducir("El archivo no contiene dos cierres comparables"), traducir("Alcance del informe"))
        _renglones(m, s, [(traducir("Qué revisar"), r.get("aviso") or traducir("Se necesitan fechas para comparar dos meses completos.")),
                          (traducir("Columnas disponibles"), ", ".join(map(str, df.columns[:10])))])
        return m.guardar(cifra)

    # Cómo vamos
    if d:
        seguro(lambda: _resumen_ejecutivo(m, d, puntos))
    antes = len(m.prs.slides)
    if d:
        seguro(lambda: _mes_en_curso(m, d))
    if principal and ctx and not (corta and len(m.prs.slides) > antes):
        seguro(lambda: _kpis(m, r, cf, principal, metrica_txt))
    aa = None
    if col_metrica:
        from core.anio_vs_anio import comparar_tabla
        aa = seguro(lambda: comparar_tabla(analisis_df, analisis_schema, col_metrica, metas, **(anio_vs or {})))
        seguro(lambda: _anio_vs_anio(m, aa))
    # Quién
    antes = len(m.prs.slides)
    seguro(lambda: _cada_uno(m, r, cf, metrica_txt))
    if largo is None and col_metrica and not (corta and len(m.prs.slides) > antes):
        g = seguro(lambda: CD.grupos_principales(df, schema, col_metrica, metas))
        if g:
            seguro(lambda: _por_grupos(m, g))
    matriz = None
    if largo is None:
        from core.comercial import lectura_canales, matriz_comercial
        matriz = seguro(lambda: matriz_comercial(df, schema, metrica=col_metrica))
        if matriz and not corta:
            seguro(lambda: _canales(m, lectura_canales(matriz), matriz))
    if not corta:
        seguro(lambda: _quien_se_movio(m, r, cf, d))
    # Por qué
    antes = len(m.prs.slides)
    if r.get("mezcla"):
        seguro(lambda: _mezcla(m, r, metrica_txt))
    elif matriz:
        seguro(lambda: _cambio_canales(m, matriz, lectura_canales(matriz)))
    if len(m.prs.slides) == antes and ger:
        seguro(lambda: _causa(m, ger))
    con_hallazgos = not corta and any(h["tipo"] != "calidad" for h in r.get("hallazgos") or [])
    if not corta:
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
    elif d and not corta and not con_hallazgos:       # con hallazgos, estas señales ya se contaron
        avisos = [(a["titulo"], a["texto"]) for a in d.get("alertas", [])
                  if not _SIN_AVISO[idioma()].search(a["titulo"] + a["texto"])]
        for dim, casos in (r.get("movimientos", {}).get("bajo_meta") or {}).items():
            if casos:
                nombres = ", ".join(f"{c['segmento']} ({cifra(c['cumplimiento_3m'], True)})" for c in casos[:4])
                avisos.append((traducir("{dim} · bajo meta tres meses", dim=dim), nombres))
        seguro(lambda: _avisos(m, avisos))
    # Qué sigue
    if largo is None and col_metrica:
        clave_proy = CD.firma(df, schema, col_metrica, fecha, None, "proyeccion", CD.firma_tabla(metas))
        proyeccion = seguro(lambda: CD.lectura_proyeccion(clave_proy, df, schema, col_metrica, metas))
        seguro(lambda: _proyeccion_nueva(m, proyeccion, metrica_txt))
    else:
        seguro(lambda: _proyeccion(m, analisis_df, analisis_schema, r, metrica_txt, cf))
    if not corta:
        seguro(lambda: _cierre_anual(m, aa))
    plan = seguro(lambda: __import__("ui.report_secciones", fromlist=["calcular_planes"]).calcular_planes(
        df, schema, dashboard), {}) or {}
    plan = separar_plan(plan, r, metas)
    if principal:
        if not corta:
            seguro(lambda: _plan(m, plan))
            seguro(lambda: _controles(m, [p for p in plan["calidad"] if p["estado"] in ("critico", "atencion")],
                                      que_incluye(analisis_df, analisis_schema)))
        seguro(lambda: _decisiones(m, plan))
    if len(m.prs.slides) == 1:
        s = m.lamina("calidad", traducir("Faltan cierres comparables para medir el cambio"), traducir("Alcance del informe"),
                     r.get("aviso") or traducir("El archivo no da para un informe por meses."))
        _renglones(m, s, [(traducir("Qué revisar"),
                           [traducir("El archivo contiene {n_df} registros y {n_columns} columnas.", n_df=miles(len(df)), n_columns=len(df.columns)),
                            traducir("Para comparar resultados se necesitan fechas de dos meses completos.")])])
    return m.guardar(cifra)


def nombre_archivo(sheet: str) -> str:
    base = re.sub(r"[^A-Za-z0-9_-]+", "_", str(sheet)).strip("_") or traducir("datos")
    return traducir("presentacion_{hoja}_{fecha}.pptx", hoja=base, fecha=datetime.now().strftime("%Y-%m-%d"))
