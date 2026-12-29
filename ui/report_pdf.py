"""Informe ejecutivo semanal en PDF, dibujado con formas y texto nativos."""
from __future__ import annotations

from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen import canvas
from reportlab.graphics.shapes import Drawing, Line, Path, String
from reportlab.graphics import renderPDF
from reportlab.platypus import Paragraph

from core.idioma import fecha_larga, idioma, pct, t
from core.marca import NOMBRE_APP
from ui.components.colores import tono as _en_color


MARCA = "#4F46E5"


def _indigo():
    """La marca: índigo, o el «Color del panel» elegido."""
    return colors.HexColor(_en_color(MARCA))


TONOS = {"bien": colors.HexColor("#15803D"), "alerta": colors.HexColor("#B45309"),
         "mal": colors.HexColor("#B91C1C"), "neutro": colors.HexColor("#64748B")}
TINTA = colors.HexColor("#172033")
MUTED = colors.HexColor("#64748B")
LINEA = colors.HexColor("#D9DEE8")
BLANCO = colors.white
ANCHO, ALTO = A4


def _color(tono):
    return TONOS.get(str(tono or "neutro").lower(), TONOS["neutro"])


def _hoy():
    from datetime import date
    hoy = date.today()
    return hoy.strftime("%d/%m/%Y") if idioma() == "es" else fecha_larga(hoy)


def _limpio(valor):
    texto = str(valor or "")
    # Helvetica no contiene estos dos glifos; usa sustitutos legibles en PDF.
    return texto.replace("≈", "~").replace("»", '"').replace("«", '"')


def _md(texto):
    """Escapa texto plano y luego conserva las negritas markdown del motor."""
    partes = str(texto or "").split("**")
    return "".join(escape(_limpio(p)) if i % 2 == 0 else f"<b>{escape(_limpio(p))}</b>"
                   for i, p in enumerate(partes))


def _parrafo(c, texto, x, y_top, ancho, alto, *, tam=8.5, color=TINTA, leading=None, negrita=False):
    estilo = ParagraphStyle("informe", fontName="Helvetica-Bold" if negrita else "Helvetica", fontSize=tam,
                            leading=leading or tam * 1.25, textColor=color, alignment=TA_LEFT,
                            spaceAfter=0, spaceBefore=0)
    p = Paragraph(_md(texto), estilo)
    _, h = p.wrap(ancho, alto)
    if h > alto:
        fragmentos = p.split(ancho, alto)
        if fragmentos:
            p = fragmentos[0]
            _, h = p.wrap(ancho, alto)
    p.drawOn(c, x, y_top - h)
    return h


def _medidor(c, datos, x, y, w, h):
    """El mismo medidor del panel (`graficos_svg.medidor`): semicírculo de 0 a `tope`, relleno desde la
    izquierda en UN color (el del estado contra lo que toca), raya en «lo normal hoy» y el número DEBAJO del
    eje, para que la aguja nunca lo tache."""
    import math
    valor = max(0.0, float(datos.get("valor") or 0.0))
    esperado = datos.get("esperado")
    ref = float(esperado) if esperado is not None else 1.0
    tope = math.ceil(max(1.2, valor * 1.1, ref * 1.15) * 10) / 10
    tono = "bien" if valor >= ref else "alerta" if valor >= ref * 0.9 else "mal"
    cx, cy = x + w / 2, y + 30
    r = min(w / 2 - 10, h - 42)

    def angulo(v):  # 180° (izquierda, 0) → 0° (derecha, tope)
        return 180.0 - max(0.0, min(tope, v)) / tope * 180.0

    c.saveState()
    c.setLineCap(1)
    c.setLineWidth(9)
    c.setStrokeColor(colors.HexColor("#E7EAF1"))
    c.arc(cx - r, cy - r, cx + r, cy + r, 0, 180)
    if valor > 0:
        c.setStrokeColor(_color(tono))
        c.arc(cx - r, cy - r, cx + r, cy + r, 180, -(180.0 - angulo(valor)))
    # Raya en lo que toca (lo normal hoy o la meta).
    a = math.radians(angulo(ref))
    c.setLineCap(0)
    c.setLineWidth(1.8)
    c.setStrokeColor(TINTA)
    c.line(cx + (r - 8) * math.cos(a), cy + (r - 8) * math.sin(a), cx + (r + 8) * math.cos(a),
           cy + (r + 8) * math.sin(a))
    # Aguja y eje.
    a = math.radians(angulo(valor))
    c.setLineWidth(1.6)
    c.line(cx, cy, cx + (r - 12) * math.cos(a), cy + (r - 12) * math.sin(a))
    c.setFillColor(TINTA)
    c.circle(cx, cy, 2.6, fill=1, stroke=0)
    c.setFont("Helvetica-Bold", 12)
    c.drawCentredString(cx, cy - 15, _limpio(datos.get("texto", "")))
    c.setFillColor(MUTED)
    c.setFont("Helvetica", 7)
    pie = _limpio(datos.get("sub", ""))
    if esperado is not None:
        pie += t(" · raya: lo normal hoy {pct}", pct=pct(ref * 100, 0))
    c.drawCentredString(cx, cy - 25, pie)
    c.restoreState()


def _corta(texto, ancho, fuente="Helvetica", tam=8):
    """Recorta al ancho disponible con «…» (en vez de salirse de la tarjeta)."""
    from reportlab.pdfbase.pdfmetrics import stringWidth
    texto = _limpio(texto)
    if stringWidth(texto, fuente, tam) <= ancho:
        return texto
    while texto and stringWidth(texto + "…", fuente, tam) > ancho:
        texto = texto[:-1]
    return texto.rstrip() + "…"


def _linea(c, x, y, ancho):
    c.setStrokeColor(LINEA)
    c.setLineWidth(.5)
    c.line(x, y, x + ancho, y)


def _equipo(c, equipo, y):
    x, ancho = 40, ANCHO - 80
    filas = equipo.get("filas", [])
    medibles = equipo.get("con_meta") or any(f.get("var") for f in filas)
    if not filas or not medibles:
        if filas:
            c.setFillColor(MUTED)
            c.setFont("Helvetica", 8)
            c.drawString(x, y, t("Cómo va cada uno: sin meta ni un mes anterior comparable para medir a cada uno."))
            y -= 14
        return y
    c.setFillColor(TINTA)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(x, y, t("Cómo va cada uno"))
    c.setFont("Helvetica", 8)
    c.setFillColor(MUTED)
    c.drawRightString(x + ancho, y, t("{dim} · {n} en total", dim=equipo.get("dim") or t("Grupo"), n=equipo.get("n", 0)))
    y -= 16
    alto_fila = 15
    barra_x, barra_w = x + 155, ancho - 220
    marca = equipo.get("marca")
    for fila in filas:
        tono = _color(fila.get("tono"))
        c.setFillColor(TINTA)
        c.setFont("Helvetica", 8)
        nombre = _limpio(fila.get("nombre", ""))
        c.drawString(x, y, nombre[:30])
        c.setFillColor(colors.HexColor("#EEF0F5"))
        c.roundRect(barra_x, y - 2, barra_w, 6, 3, fill=1, stroke=0)
        if equipo.get("con_meta"):
            ancho_lleno = barra_w * max(0, min(1, float(fila.get("w") or 0) / 100))
            inicio_barra = barra_x
        else:
            centro = barra_x + barra_w / 2
            valor_barra = barra_w / 2 * max(0, min(1, float(fila.get("barra") or 0) / 100))
            inicio_barra = centro if str(fila.get("var", "")).startswith("+") else centro - valor_barra
            ancho_lleno = valor_barra
        c.setFillColor(tono)
        if ancho_lleno:
            c.roundRect(inicio_barra, y - 2, ancho_lleno, 6, 3, fill=1, stroke=0)
        if marca is not None and equipo.get("con_meta"):
            marca_x = barra_x + barra_w * max(0, min(1, float(marca) / 100))
            c.setStrokeColor(MUTED)
            c.setLineWidth(1)
            c.line(marca_x, y - 4, marca_x, y + 6)
        elif not equipo.get("con_meta"):
            c.setStrokeColor(MUTED)
            c.setLineWidth(.7)
            c.line(barra_x + barra_w / 2, y - 4, barra_x + barra_w / 2, y + 6)
        valor = fila.get("valor", "") if equipo.get("con_meta") else fila.get("var", "") or t("Sin historia")
        c.setFillColor(tono)
        c.setFont("Helvetica-Bold", 8)
        c.drawRightString(x + ancho, y, _limpio(valor))
        y -= alto_fila
    if equipo.get("nota"):
        c.setFillColor(MUTED)
        c.setFont("Helvetica-Oblique", 8)
        c.drawString(x, y, _limpio(equipo["nota"]))
        y -= alto_fila
    return y


def build_pdf_semanal(datos: dict, comprimir: bool = True) -> bytes:
    """Genera un PDF A4 de una o dos páginas como máximo."""
    salida = BytesIO()
    c = canvas.Canvas(salida, pagesize=A4, pageCompression=1 if comprimir else 0, invariant=1)
    c.setTitle(_limpio(datos.get("titulo") or t("Informe de la semana")))
    margen = 40
    ancho = ANCHO - 2 * margen
    y = ALTO - 36
    c.setFillColor(_indigo())
    c.setFont("Helvetica-Bold", 8)
    c.drawString(margen, y, _limpio(NOMBRE_APP))
    c.setFillColor(MUTED)
    c.setFont("Helvetica", 8)
    c.drawRightString(ANCHO - margen, y, _limpio(datos.get("generado", "")))
    y -= 25
    c.setFillColor(TINTA)
    c.setFont("Helvetica-Bold", 19)
    c.drawString(margen, y, _limpio(datos.get("titulo") or t("Informe de la semana")))
    y -= 18
    c.setFillColor(MUTED)
    c.setFont("Helvetica", 8)
    c.drawString(margen, y, _limpio(datos.get("alcance") or t("Vista completa")))
    y -= 15

    concl = datos.get("conclusion") or {}
    medidor = datos.get("medidor")
    bloque_h = 90
    c.setFillColor(_color(concl.get("estado")))
    c.rect(margen, y - bloque_h, 4, bloque_h, fill=1, stroke=0)
    texto_w = ancho - (145 if medidor else 12)
    h = _parrafo(c, concl.get("titular", ""), margen + 12, y - 4, texto_w, 42,
                 tam=13, leading=15, negrita=True)
    _parrafo(c, concl.get("texto", ""), margen + 12, y - h - 10, texto_w, 40, tam=8.3)
    if medidor:
        _medidor(c, medidor, ANCHO - margen - 132, y - bloque_h + 5, 122, 80)
    y -= bloque_h + 9

    kpis = datos.get("kpis") or []
    gap = 6
    card_w = (ancho - gap * 3) / 4
    card_h = 49
    for i, kpi in enumerate(kpis[:4]):
        xx = margen + i * (card_w + gap)
        c.setFillColor(colors.HexColor("#F6F7FA"))
        c.roundRect(xx, y - card_h, card_w, card_h, 5, fill=1, stroke=0)
        c.setFillColor(_color(kpi.get("tono")))
        c.rect(xx, y - card_h, 3, card_h, fill=1, stroke=0)
        c.setFillColor(MUTED)
        c.setFont("Helvetica", 8)
        c.drawString(xx + 8, y - 12, _corta(kpi.get("etiqueta", ""), card_w - 14))
        c.setFillColor(TINTA)
        c.setFont("Helvetica-Bold", 11)
        c.drawString(xx + 8, y - 27, _corta(kpi.get("valor", ""), card_w - 14, "Helvetica-Bold", 11))
        c.setFillColor(MUTED)
        c.setFont("Helvetica", 8)
        c.drawString(xx + 8, y - 40, _corta(kpi.get("nota", ""), card_w - 14))
    y -= card_h + 17

    y = _equipo(c, datos.get("equipo") or {}, y)
    y -= 2
    _linea(c, margen, y, ancho)
    y -= 15
    jugadas = datos.get("jugadas") or []
    if jugadas:
        c.setFillColor(TINTA)
        c.setFont("Helvetica-Bold", 10)
        c.drawString(margen, y, t("Qué hacer esta semana"))
        y -= 14
    for i, jugada in enumerate(jugadas[:3], 1):
        c.setFillColor(_indigo())
        c.setFont("Helvetica-Bold", 8)
        c.drawString(margen + 2, y, f"{i}.")
        titulo = jugada.get("titulo") or jugada.get("accion", "")
        accion = jugada.get("accion", "")
        texto_jugada = f"**{titulo}**" + (f" · {accion}" if accion and accion != titulo else "")
        _parrafo(c, texto_jugada, margen + 18, y + 3, ancho - 100, 28, tam=8)
        c.setFillColor(MUTED)
        c.setFont("Helvetica", 8)
        c.drawRightString(ANCHO - margen, y, t("{valor} al mes", valor=_limpio(jugada.get("monto", ""))))
        y -= 25
    clientes = datos.get("clientes")
    if clientes and clientes.get("llamar"):
        y -= 1
        c.setFillColor(TINTA)
        c.setFont("Helvetica-Bold", 9)
        c.drawString(margen, y, t("Clientes por llamar"))
        y -= 13
        if clientes.get("titular"):
            alto = _parrafo(c, clientes["titular"], margen, y + 3, ancho, 24, tam=8, color=MUTED)
            y -= alto + 6
        for llamada in clientes["llamar"][:5]:
            c.setFillColor(TINTA)
            c.setFont("Helvetica-Bold", 8)
            c.drawString(margen, y, _limpio(llamada.get("cliente", ""))[:25])
            desc = llamada.get("que_decirle", "")
            _parrafo(c, desc, margen + 130, y + 8, ancho - 205, 22, tam=8)
            c.setFillColor(MUTED)
            c.setFont("Helvetica", 8)
            referencia = " · ".join(v for v in (_limpio(llamada.get("responsable", "")),
                                                   _limpio(llamada.get("valor", ""))) if v)
            c.drawRightString(ANCHO - margen, y, referencia[:22])
            y -= 14
    mensajes = datos.get("mensajes")
    if mensajes and mensajes.get("n"):
        y -= 1
        resumen_mensajes = t("Mensajes: {al_dia} al día · {cerca} cerca · {atras} atrás de {n}.", al_dia=mensajes["al_dia"],
                             cerca=mensajes["cerca"], atras=mensajes["atras"], n=mensajes["n"])
        _parrafo(c, resumen_mensajes, margen, y + 3, ancho, 18, tam=8, color=MUTED)
        y -= 14
    alertas = datos.get("alertas") or []
    if alertas:
        y -= 2
        c.setFillColor(TINTA)
        c.setFont("Helvetica-Bold", 9)
        c.drawString(margen, y, t("Alertas"))
        y -= 13
        for alerta in alertas[:3]:
            c.setFillColor(_color("mal"))
            c.circle(margen + 3, y + 2, 2, fill=1, stroke=0)
            texto = f"{alerta.get('titulo', '')}: {alerta.get('texto', '')}"
            alto = _parrafo(c, texto, margen + 12, y + 5, ancho - 12, 25, tam=8)
            y -= max(12, alto + 2)

    # Si el contenido variable rebasa el pie, continúa en una segunda hoja a tamaño legible.
    if y < 42:
        c.showPage()
        y = ALTO - 45
        c.setFillColor(TINTA)
        c.setFont("Helvetica-Bold", 13)
        c.drawString(margen, y, t("Continuación · informe de la semana"))
        y -= 25
        for alerta in alertas[3:]:
            y -= _parrafo(c, f"{alerta.get('titulo', '')}: {alerta.get('texto', '')}", margen, y, ancho, 40, tam=8) + 8
    c.setStrokeColor(LINEA)
    c.line(margen, 30, ANCHO - margen, 30)
    c.setFillColor(MUTED)
    c.setFont("Helvetica", 8)
    pie = t("Cifras del panel al {corte}. Cada uno se mide contra su meta (o su historia si no tiene).",
            corte=_limpio(datos.get("corte", "")))
    c.drawString(margen, 19, pie)
    c.drawRightString(ANCHO - margen, 19, f"{c.getPageNumber()}")
    c.save()
    return salida.getvalue()


def _ficha_pagina(c, datos, pagina, total):
    """Una ficha en una página A4: quién es, dónde va contra lo suyo, cómo le fue, qué acordar y con qué."""
    from core.diagnostics import _fmt
    margen, ancho = 40, ANCHO - 80
    enc, estado = datos.get("encabezado") or {}, datos.get("estado") or {}
    con_meta = bool(datos.get("con_meta") and estado.get("medidor"))
    y = ALTO - 36
    c.setFillColor(_indigo())
    c.setFont("Helvetica-Bold", 8)
    c.drawString(margen, y, _limpio(NOMBRE_APP) + " · " + t("Reunión 1 a 1"))
    c.setFillColor(MUTED)
    c.setFont("Helvetica", 8)
    c.drawRightString(ANCHO - margen, y, _hoy())
    y -= 30
    c.setFillColor(TINTA)
    c.setFont("Helvetica-Bold", 24)
    c.drawString(margen, y, _corta(enc.get("nombre", ""), ancho - 120, "Helvetica-Bold", 24))
    puesto = (datos.get("puesto") or {}).get("texto")
    if puesto:  # reunión privada: aquí sí va el puesto, también si va atrás
        c.setFillColor(_color(estado.get("tono")))
        c.setFont("Helvetica-Bold", 10)
        c.drawRightString(ANCHO - margen, y + 4, t("Puesto {puesto}", puesto=puesto))
    y -= 17
    c.setFillColor(MUTED)
    c.setFont("Helvetica", 9)
    c.drawString(margen, y, _corta(t("Cifras {corte} · {alcance}", corte=enc.get("corte", ""),
                                      alcance=enc.get("alcance", "")), ancho))
    y -= 16

    # 1. Dónde va: el medidor con sus cifras (con meta) o su historia (sin meta).
    alto = 120
    c.setFillColor(colors.HexColor("#F6F7FA"))
    c.roundRect(margen, y - alto, ancho, alto, 8, fill=1, stroke=0)
    c.setFillColor(_color(estado.get("tono")))
    c.rect(margen, y - alto, 4, alto, fill=1, stroke=0)
    if con_meta:
        _medidor(c, estado["medidor"], margen + 14, y - alto + 8, 150, 108)
        cifras = [(t("Lleva"), _fmt(estado.get("real"))), (t("Meta del mes"), _fmt(estado.get("meta"))),
                  (t("Si sigue así cierra en"), _fmt(estado.get("proyeccion"))),
                  (t("Le falta por día"), _fmt(estado.get("por_dia")) if estado.get("por_dia") else "—")]
        x0 = margen + 180
    else:
        h = estado.get("historia") or {}
        cifras = [(t("Lleva este mes"), _fmt(estado.get("real"))),
                  (h.get("ultimo_txt") or t("Último mes"), _fmt(h.get("ultimo")) if h else "—"),
                  (h.get("previo_txt") or t("El anterior"), _fmt(h.get("previo")) if h else "—"),
                  (t("Variación"), estado.get("variacion_texto") or "—")]
        x0 = margen + 18
    col_w = (ANCHO - margen - x0 - 10) / 2
    for k, (etiqueta, valor) in enumerate(cifras):
        xx, yy = x0 + (k % 2) * col_w, y - 26 - (k // 2) * 44
        c.setFillColor(MUTED)
        c.setFont("Helvetica", 8)
        c.drawString(xx, yy, _corta(etiqueta, col_w - 8, tam=8))
        c.setFillColor(TINTA if k else _color(estado.get("tono")))
        c.setFont("Helvetica-Bold", 15)
        c.drawString(xx, yy - 18, _corta(valor, col_w - 8, "Helvetica-Bold", 15))
    c.setFillColor(MUTED)
    c.setFont("Helvetica", 8)
    pie = (t("Va en {pct} de su meta; a esta altura lo normal es {normal}.",
             pct=estado.get("cumplimiento_texto", ""), normal=_fmt(estado.get("lo_normal_hoy"))) if con_meta else
           t("Sin meta: se compara con su propia historia (meses cerrados)."))
    c.drawString(x0, y - alto + 12, _corta(pie, ANCHO - margen - x0 - 10, tam=8))
    y -= alto + 22

    # 2. Cómo le fue: sus últimos meses cerrados, con la cifra arriba y el % de su meta abajo.
    meses = datos.get("meses") or []
    if meses:
        c.setFillColor(TINTA)
        c.setFont("Helvetica-Bold", 11)
        c.drawString(margen, y, t("Sus últimos meses cerrados"))
        y -= 14
        espacio = ancho / len(meses)
        maximo = max((float(m.get("valor") or 0) for m in meses), default=1) or 1
        base = y - 62
        for k, mes in enumerate(meses):
            xx = margen + k * espacio
            valor = float(mes.get("valor") or 0)
            barra_h = max(1.5, 50 * valor / maximo)
            c.setFillColor(_color(mes.get("tono")) if mes.get("meta") else colors.HexColor(_en_color("#A5B4FC")))
            c.roundRect(xx + 10, base, espacio - 20, barra_h, 2, fill=1, stroke=0)
            c.setFillColor(TINTA)
            c.setFont("Helvetica-Bold", 7.5)
            c.drawCentredString(xx + espacio / 2, base + barra_h + 3, _corta(_fmt(valor), espacio - 4, tam=7.5))
            c.setFillColor(MUTED)
            c.setFont("Helvetica", 7)
            c.drawCentredString(xx + espacio / 2, base - 10, _corta(mes.get("mes_txt", ""), espacio - 4, tam=7))
            if mes.get("meta") and mes.get("cumplimiento") is not None:
                c.setFillColor(_color(mes.get("tono")))
                c.setFont("Helvetica-Bold", 7)
                c.drawCentredString(xx + espacio / 2, base - 20, t("{pct} de su meta", pct=pct(mes["cumplimiento"] * 100, 0)))
        y = base - 44

    # 3. Para acordar hoy: tres compromisos concretos con casilla para marcar a mano.
    acordar = datos.get("acordar") or []
    if acordar:
        c.setFillColor(TINTA)
        c.setFont("Helvetica-Bold", 12)
        c.drawString(margen, y, t("Para acordar hoy"))
        y -= 18
        for k, item in enumerate(acordar[:3], 1):
            c.setStrokeColor(TINTA)
            c.setLineWidth(.9)
            c.rect(margen + 2, y - 3, 10, 10, fill=0, stroke=1)
            alto_p = _parrafo(c, f"**{k}.** {item.get('texto', '')}", margen + 20, y + 8, ancho - 22, 34, tam=10,
                              leading=13)
            y -= max(22, alto_p + 8)
        y -= 6

    # 4. Con qué: clientes por llamar, producto a empujar y lo que se comprometió (solo si hay).
    def bloque(titulo, filas, texto, derecha=None):
        nonlocal y
        if not filas or y < 90:
            return
        c.setStrokeColor(LINEA)
        c.line(margen, y + 6, ANCHO - margen, y + 6)
        c.setFillColor(TINTA)
        c.setFont("Helvetica-Bold", 10)
        c.drawString(margen, y - 8, titulo)
        y -= 22
        for fila in filas[:3]:
            if y < 60:
                break
            ancho_t = ancho - (80 if derecha else 4)
            alto_p = _parrafo(c, texto(fila), margen + 2, y + 8, ancho_t, 26, tam=8.5)
            if derecha:
                c.setFillColor(MUTED)
                c.setFont("Helvetica-Bold", 8.5)
                c.drawRightString(ANCHO - margen, y, _corta(derecha(fila), 76, "Helvetica-Bold", 8.5))
            y -= max(14, alto_p + 4)
        y -= 6

    bloque(t("Clientes por llamar"), datos.get("clientes"),
           lambda x: f"**{x.get('cliente', '')}** · {x.get('que_decirle') or ''}",
           lambda x: t("{valor} al mes", valor=x.get("valor_texto", "")))
    bloque(t("Producto a empujar"), datos.get("brechas"),
           lambda x: (t("**{producto}**: vende el {parte} de su venta frente al {grupo} del equipo",
                        producto=x.get("producto", ""), parte=pct(float(x.get("parte") or 0) * 100, 0),
                        grupo=pct(float(x.get("parte_grupo") or 0) * 100, 0))
                      + (t("; que {quien} le cuente cómo lo vende", quien=x["quien_ensena"])
                         if x.get("quien_ensena") else "")),
           lambda x: t("{valor} al mes", valor=x.get("valor_texto", "")))
    bloque(t("Lo que se comprometió"), datos.get("compromisos"),
           lambda x: f"**{x.get('que', '')}** · {x.get('resultado', '')}",
           lambda x: {"cumplido": t("Dio resultado"), "vencido": t("Venció"), "en_curso": t("En curso"),
                      "sin_datos": t("Sin datos aún")}.get(x.get("estado"), ""))
    nuevos = datos.get("nuevos_sin_segunda_compra") or []
    if nuevos and y > 60:
        c.setFillColor(MUTED)
        c.setFont("Helvetica", 8)
        c.drawString(margen, y, _corta(t("Nuevos sin segunda compra: {lista}", lista=", ".join(nuevos[:5])), ancho, tam=8))

    c.setStrokeColor(LINEA)
    c.line(margen, 30, ANCHO - margen, 30)
    c.setFillColor(MUTED)
    c.setFont("Helvetica", 7)
    c.drawString(margen, 18, _limpio(t("Ficha con las cifras del panel {corte}. Cada uno se mide contra su meta "
                                       "(o su historia si no tiene).", corte=enc.get("corte", ""))))
    c.drawRightString(ANCHO - margen, 18, f"{pagina} / {total}")


def build_pdf_ficha(datos, comprimir: bool = True) -> bytes:
    """Genera una ficha individual de una página A4."""
    return build_pdf_fichas([datos], comprimir=comprimir)


def build_pdf_fichas(lista, comprimir: bool = True) -> bytes:
    """Genera un solo PDF con una página por persona."""
    salida = BytesIO()
    c = canvas.Canvas(salida, pagesize=A4, pageCompression=1 if comprimir else 0, invariant=1)
    fichas = list(lista or [])
    c.setTitle(t("Fichas para reuniones 1 a 1"))
    for i, datos in enumerate(fichas, 1):
        _ficha_pagina(c, datos, i, len(fichas))
        if i < len(fichas):
            c.showPage()
    c.save()
    return salida.getvalue()
