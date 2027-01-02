"""Gráficos SVG livianos y animados para las pantallas de lectura del panel.

Cada función recibe datos ya calculados (números y textos planos) y devuelve
un texto HTML/SVG listo para `st.markdown(..., unsafe_allow_html=True)`. Sin
lógica de negocio ni lectura de `core/`.

Las animaciones (la línea que se dibuja, las barras que crecen, el anillo que
se llena) son CSS de la vista (`rd-*`, ver ui/resumen_dia.py) y solo animan
`transform`, `clip-path` u opacidad. Todas usan `animation` con solo el
estado inicial (`from`): si el navegador no anima, el gráfico queda en su
estado final, nunca vacío. Nada depende de `pathLength`, que el sanitizador
de Markdown puede perder.

Colores: la línea principal usa `var(--vista)` (el color de la sección); el
verde y el rojo quedan para bien/mal.
"""
from __future__ import annotations

from core.idioma import pct, t
from ui.components.origen import atributo

import html
import itertools
import math
from typing import Callable, Optional

Formato = Callable[[float], str]

_TONOS = {"bien": "var(--green)", "mal": "var(--red)", "alerta": "var(--amber)"}
_IDS = itertools.count()


def e(texto) -> str:
    return html.escape(str(texto), quote=True)


def negrita(texto) -> str:
    """Escapa y convierte `**así**` en negrita."""
    partes = e(texto).split("**")
    return "".join(f"<b>{p}</b>" if i % 2 else p for i, p in enumerate(partes))


def tope(v: float) -> float:
    """Un máximo «redondo» para el eje (1, 2, 2.5, 5 × 10^n)."""
    if v <= 0:
        return 1.0
    base = 10 ** math.floor(math.log10(v))
    for m in (1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10):
        if v <= m * base:
            return m * base
    return 10 * base


def _y(v, tope_, alto, arriba) -> float:
    return arriba + (1 - (v / tope_ if tope_ else 0)) * alto


def _desliza(svg: str) -> str:
    """Los gráficos anchos (meses, días, curva del mes): en el celular no se encogen hasta
    volverse ilegibles; quedan a un ancho mínimo y se deslizan de lado, abiertos en lo más
    reciente (la derecha). La regla vive en lectura.CSS (`.rd-desliza`)."""
    return f'<div class="rd-desliza">{svg}</div>'


def _suave(puntos: list) -> str:
    """Trazo suave que pasa por todos los puntos y nunca los rebasa (cúbica monótona): una curva que se
    «pasa» dibujaría un pico o un bajón que no existe en los datos."""
    if not puntos:
        return ""
    if len(puntos) < 3:
        return " ".join(f"{'M' if i == 0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y) in enumerate(puntos))
    n = len(puntos)
    pend = [(puntos[i + 1][1] - puntos[i][1]) / ((puntos[i + 1][0] - puntos[i][0]) or 1) for i in range(n - 1)]
    m = [pend[0]] + [0.0 if pend[i - 1] * pend[i] <= 0 else 2 * pend[i - 1] * pend[i] / (pend[i - 1] + pend[i])
                     for i in range(1, n - 1)] + [pend[-1]]
    d = f"M{puntos[0][0]:.1f},{puntos[0][1]:.1f}"
    for i in range(n - 1):
        (x0, y0), (x1, y1) = puntos[i], puntos[i + 1]
        h = (x1 - x0) / 3
        d += f" C{x0 + h:.1f},{y0 + m[i] * h:.1f} {x1 - h:.1f},{y1 - m[i + 1] * h:.1f} {x1:.1f},{y1:.1f}"
    return d


def _eje(valores: list) -> tuple[float, list]:
    """Desde dónde arranca el eje y sus líneas. En una línea lo que importa es el cambio: si todos los
    valores son altos y parecidos, el eje se acerca (y la leyenda lo dice); si no, arranca en cero."""
    hi, lo = max(valores), min(valores)
    if lo >= 0 and (hi <= 0 or lo < 0.55 * hi):
        paso = tope(hi * 1.08) / 4
        return 0.0, [paso * k for k in range(5)]
    bajo = min(lo - (hi - lo) * 0.45, hi * 0.82) if lo >= 0 else lo
    paso = tope((hi - bajo) / 4)
    base = math.floor(bajo / paso) * paso
    n = max(2, math.ceil((hi - base) / paso - 1e-9))
    return base, [base + paso * k for k in range(n + 1)]


def _luces(gid: str, x0: float, x1: float, color: str = "var(--vista)") -> str:
    """Los degradados de una línea: el trazo (color de la sección → cian) y el área que se apaga."""
    return (f'<linearGradient id="{gid}-t" gradientUnits="userSpaceOnUse" x1="{x0:.0f}" y1="0" x2="{x1:.0f}" y2="0">'
            f'<stop offset="0" stop-color="{color}"/><stop offset="1" stop-color="var(--rd-luz,#22d3ee)"/></linearGradient>'
            f'<linearGradient id="{gid}-a" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{color}" stop-opacity=".34"/>'
            f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></linearGradient>')


def _rejilla(ticks: list, y, fmt: Formato, L: float, x1: float) -> list:
    return [f'<line x1="{L}" x2="{x1}" y1="{y(v):.1f}" y2="{y(v):.1f}" class="rd-grid"/>'
            f'<text x="{L - 8}" y="{y(v) + 4:.1f}" text-anchor="end" class="rd-eje">{e(fmt(v))}</text>' for v in ticks]


def _celda(x: float, y: float, w: float, texto: str, tono: str = "") -> str:
    """Una celda de la tira de lectura que va debajo de los meses."""
    letra = (f'<text x="{x + w / 2:.1f}" y="{y + 16.5:.1f}" text-anchor="middle" class="rd-celda-t {tono}">{e(texto)}</text>'
             if texto and w >= 34 else "")
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="24" rx="6" class="rd-celda {tono}"/>{letra}'


def _variacion(actual, antes) -> str:
    if not antes:
        return ""
    v = actual / antes - 1
    return f"{v:+.0%}" if abs(v) < 9.995 else ("▲" if v > 0 else "▼")


def _muestra(clase: str, texto: str) -> str:
    """Una entrada de la leyenda con su muestra dibujada."""
    return f'<span><i class="rd-mu {clase}"></i>{e(texto)}</span>'


def _sin_pisarse(rotulos: list[dict], alto: float, arriba: float, paso: float = 19) -> list[dict]:
    """Los nombres al final de varias líneas que terminan juntas: cada uno en su renglón, lo más cerca posible de la
    suya (antes «302.6M», «lo normal» y «faltan 1.7M» salían uno encima del otro)."""
    filas = sorted((dict(x, yt=max(arriba, min(x["y"], alto))) for x in rotulos), key=lambda x: x["yt"])
    for _ in range(40):
        movio = False
        for a, b in zip(filas, filas[1:]):
            falta = paso - (b["yt"] - a["yt"])
            if falta > 0.1:
                a["yt"], b["yt"], movio = a["yt"] - falta / 2, b["yt"] + falta / 2, True
        if filas and filas[0]["yt"] < arriba:
            filas[0]["yt"], movio = arriba, True
        if filas and filas[-1]["yt"] > alto:
            filas[-1]["yt"], movio = alto, True
        if not movio:
            break
    return filas


def _relleno(gid: str, color: str) -> str:
    """El degradado de una barra: encendida arriba, apagada en la base."""
    return (f'<linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{color}"/>'
            f'<stop offset="1" stop-color="{color}" stop-opacity=".38"/></linearGradient>')


def sparkline(valores: list, color: str = "var(--vista)") -> str:
    vals = [float(v) for v in valores if v is not None]
    if len(vals) < 2:
        return ""
    lo, hi = min(vals), max(vals)
    rango = (hi - lo) or 1.0
    pts = " ".join(f"{i / (len(vals) - 1) * 100:.1f},{22 - (v - lo) / rango * 20:.1f}" for i, v in enumerate(vals))
    return (f'<svg class="rd-spark" viewBox="0 0 100 24" preserveAspectRatio="none" aria-hidden="true">'
            f'<polyline class="rd-revela" points="{pts}" fill="none" stroke="{color}" stroke-width="2" '
            f'vector-effect="non-scaling-stroke" stroke-linejoin="round"/></svg>')


def pulso(meses: list, fmt: Formato) -> str:
    """La línea de los últimos meses completos, para un recuadro oscuro: sin ejes, con el primero y el último
    rotulados. Es la misma serie de `columnas_meses`, no un adorno."""
    serie = [m for m in meses if not m.get("parcial")]
    if len(serie) < 4:
        return ""
    W, H, L, T = 360, 128, 26, 30
    vals = [float(m["valor"]) for m in serie]
    lo, hi = min(vals), max(vals)
    pts = [(L + i / (len(vals) - 1) * (W - 2 * L), T + (1 - (v - lo) / ((hi - lo) or 1)) * 56) for i, v in enumerate(vals)]
    gid = f"rd-pul-{next(_IDS)}"
    camino = _suave(pts)
    puntos = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{4.5 if i == len(pts) - 1 else 2.4}" class="p{" u" if i == len(pts) - 1 else ""}">'
                     f'<title>{e(serie[i]["mes"])}: {e(serie[i]["valor_txt"])}</title></circle>' for i, (x, y) in enumerate(pts))
    rotulos = "".join(f'<text x="{pts[k][0]:.1f}" y="{H - 6}" text-anchor="middle">{e(serie[k]["mes"])}</text>'
                      f'<text x="{pts[k][0]:.1f}" y="{pts[k][1] - 11:.1f}" text-anchor="middle" class="v">{e(serie[k]["valor_txt"])}</text>'
                      for k in (0, -1))
    return (f'<svg class="rd-pulso-svg" viewBox="0 0 {W} {H}" role="img" aria-label="{t("Últimos meses")}">'
            f'<defs>{_luces(gid, L, W - L, "#818cf8")}</defs>'
            f'<g class="rd-revela"><path d="{camino} L{pts[-1][0]:.1f},{H - 20} L{pts[0][0]:.1f},{H - 20} Z" fill="url(#{gid}-a)"/>'
            f'<path d="{camino}" fill="none" stroke="url(#{gid}-t)" stroke-width="3" stroke-linecap="round"/></g>'
            f'<circle cx="{pts[-1][0]:.1f}" cy="{pts[-1][1]:.1f}" r="5" class="o"/>{puntos}{rotulos}</svg>')


def anillo(valor: float, esperado: Optional[float], texto: str, sub: str) -> str:
    """Cumplimiento en un anillo, con una marca donde «debería ir» hoy."""
    r, c = 56, 2 * math.pi * 56
    lleno = max(0.0, min(1.0, valor)) * c
    marca = ""
    if esperado is not None:
        a = math.radians(-90 + max(0.0, min(1.0, esperado)) * 360)
        x1, y1 = 70 + 46 * math.cos(a), 70 + 46 * math.sin(a)
        x2, y2 = 70 + 66 * math.cos(a), 70 + 66 * math.sin(a)
        marca = (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#fff" stroke-width="3" '
                 f'stroke-linecap="round"><title>{t("Lo normal hoy")}</title></line>')
    extra = ""
    if valor > 1:
        extra = (f'<circle cx="70" cy="70" r="{r}" fill="none" stroke="#3ecf8e" stroke-width="12" '
                 f'stroke-dasharray="{min(valor - 1, 1) * c:.1f} {c:.1f}" transform="rotate(-90 70 70)" '
                 f'stroke-linecap="round" class="rd-anillo" opacity=".85"/>')
    return (f'<svg class="rd-anillo-svg" viewBox="0 0 140 140" role="img" aria-label="{e(texto)} {e(sub)}">'
            f'<circle cx="70" cy="70" r="{r}" fill="none" stroke="rgba(255,255,255,.1)" stroke-width="12"/>'
            f'<circle class="rd-anillo" cx="70" cy="70" r="{r}" fill="none" stroke="var(--rd-claro)" stroke-width="12" '
            f'stroke-linecap="round" stroke-dasharray="{lleno:.1f} {c:.1f}" transform="rotate(-90 70 70)"/>{extra}{marca}'
            f'<text x="70" y="72" text-anchor="middle" class="rd-anillo-t">{e(texto)}</text>'
            f'<text x="70" y="91" text-anchor="middle" class="rd-anillo-s">{e(sub)}</text></svg>')


def medidor(valor: float, esperado: Optional[float], texto: str, sub: str, tope: Optional[float] = None) -> str:
    """Cumplimiento en un medidor tipo velocímetro (semicírculo de 0 a `tope`).

    Se lee de un vistazo: el arco se llena hasta el valor en UN solo color, el de su estado contra lo que
    toca (verde ≥ 100 %, ámbar 90–99 %, rojo < 90 % de `esperado`, o de la meta si no hay «lo normal
    hoy»); las zonas del semáforo van como una franja fina por fuera, de referencia; una raya cruza el arco
    en lo que toca; la aguja gira desde 0. El número va DEBAJO del eje, para que la aguja nunca lo tache."""
    valor = float(valor or 0)
    tope = float(tope) if tope is not None else math.ceil(max(1.2, valor * 1.1) * 10) / 10
    tope = max(tope, 0.1)
    W, H, cx, cy, r = 240, 178, 120, 118, 84

    def ang(v):
        return math.pi - max(0.0, min(tope, v)) / tope * math.pi

    def xy(v, radio):
        return cx + radio * math.cos(ang(v)), cy - radio * math.sin(ang(v))

    def arco(a, b, radio):
        (x1, y1), (x2, y2) = xy(a, radio), xy(b, radio)
        return f"M{x1:.2f},{y1:.2f} A{radio},{radio} 0 0 1 {x2:.2f},{y2:.2f}"

    ref = float(esperado) if esperado is not None else 1.0
    c1, c2 = max(0.0, min(tope, ref * 0.9)), max(0.0, min(tope, ref))
    hasta = max(0.0, min(valor, tope))
    cumpl = valor / ref if ref else None
    tono = "bien" if cumpl is None or cumpl >= 1 else "alerta" if cumpl >= 0.9 else "mal"
    partes = [f'<path d="{arco(0.0, tope, r)}" fill="none" class="rd-med-pista" stroke-width="14"/>']
    if hasta > 0:
        partes.append(f'<path d="{arco(0.0, hasta, r)}" fill="none" stroke="{_TONOS[tono]}" stroke-width="14" '
                      f'class="rd-med-lleno"/>')
    # Las marcas del tablero van por DENTRO del arco: la barra queda lisa y se lee de una.
    for k in range(25):
        larga = k % 6 == 0
        (xa, ya), (xb, yb) = xy(tope * k / 24, r - 12), xy(tope * k / 24, r - (19 if larga else 15))
        partes.append(f'<line x1="{xa:.1f}" y1="{ya:.1f}" x2="{xb:.1f}" y2="{yb:.1f}" class="rd-med-tick{" larga" if larga else ""}"/>')
    for a, b, color in ((0.0, c1, "var(--red)"), (c1, c2, "var(--amber)"), (c2, tope, "var(--green)")):
        if b > a:
            partes.append(f'<path d="{arco(a, b, r + 12)}" fill="none" stroke="{color}" stroke-width="4" opacity=".6"/>')
    etiquetas = sorted({0.0, 0.5, 1.0, round(tope, 6)} if tope <= 2 else {0.0, 1.0, 2.0, round(tope, 6)})
    for v in etiquetas:
        if v > tope + 1e-9:
            continue
        tx, ty = xy(v, r + 19)
        lado = math.cos(ang(v))
        ancla = "start" if lado > 0.25 else "end" if lado < -0.25 else "middle"
        partes.append(
            f'<text x="{tx:.1f}" y="{ty + 3:.1f}" text-anchor="{ancla}" class="rd-eje">{pct(v * 100, 0)}</text>'
        )
    marca = esperado if esperado is not None else (1.0 if tope >= 1 else None)
    if marca is not None:
        (x1, y1), (x2, y2) = xy(marca, r - 10), xy(marca, r + 15)
        titulo = t("Lo normal hoy: {valor}", valor=pct(marca * 100, 0)) if esperado is not None else t("La meta")
        partes.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" class="rd-med-meta">'
                      f'<title>{e(titulo)}</title></line>')
    inicio, final = -math.degrees(ang(0.0)), -math.degrees(ang(hasta))
    partes.append(f'<g class="rd-med-aguja" style="--rd-start:{inicio:.2f}deg;transform:rotate({final:.2f}deg)">'
                  f'<line x1="{cx}" y1="{cy}" x2="{cx + r - 24}" y2="{cy}"/></g>'
                  f'<circle cx="{cx}" cy="{cy}" r="6" class="rd-med-eje"/>')
    return (f'<svg class="rd-med-svg" viewBox="0 0 {W} {H}" role="img" aria-label="{e(texto)} {e(sub)}">'
            f'{"".join(partes)}<text x="{cx}" y="{cy + 32}" text-anchor="middle" class="rd-med-t">{e(texto)}</text>'
            f'<text x="{cx}" y="{cy + 49}" text-anchor="middle" class="rd-med-s">{e(sub)}</text></svg>')


def medidor_mini(valor: float, ref: float, nombre: str, cifra: str) -> str:
    """Medidor compacto: el cumplimiento individual contra su propia referencia."""
    valor, ref = float(valor or 0), float(ref or 0)
    maximo = tope(max(1.2 * ref, valor * 1.1))
    maximo = max(maximo, 0.1)
    W, H, cx, cy, r = 150, 118, 75, 66, 56

    def ang(v):
        return math.pi - max(0.0, min(maximo, v)) / maximo * math.pi

    def xy(v, radio):
        return cx + radio * math.cos(ang(v)), cy - radio * math.sin(ang(v))

    def arco(a, b, radio):
        (x1, y1), (x2, y2) = xy(a, radio), xy(b, radio)
        return f"M{x1:.2f},{y1:.2f} A{radio},{radio} 0 0 1 {x2:.2f},{y2:.2f}"

    relacion = valor / ref if ref > 0 else 1.0
    tono = "bien" if relacion >= 1 else "alerta" if relacion >= 0.9 else "mal"
    hasta = max(0.0, min(valor, maximo))
    partes = [f'<path d="{arco(0, maximo, r)}" fill="none" class="rd-med-pista" stroke-width="12"/>']
    if hasta > 0:
        partes.append(f'<path d="{arco(0, hasta, r)}" fill="none" stroke="{_TONOS[tono]}" '
                      'stroke-width="12" class="rd-med-lleno"/>')
    if ref > 0:
        x1, y1 = xy(ref, r - 9)
        x2, y2 = xy(ref, r + 9)
        partes.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                      f'class="rd-med-meta"><title>{e(t("Meta de {nombre}", nombre=nombre))}</title></line>')
    inicio, final = -math.degrees(ang(0)), -math.degrees(ang(hasta))
    partes.append(f'<g class="rd-med-aguja" style="--rd-start:{inicio:.2f}deg;transform:rotate({final:.2f}deg)">'
                  f'<line x1="{cx}" y1="{cy}" x2="{cx + r - 16}" y2="{cy}"/></g>'
                  f'<circle cx="{cx}" cy="{cy}" r="4" class="rd-med-eje"/>')
    etiqueta = str(nombre)
    if len(etiqueta) > 18:
        etiqueta = etiqueta[:17] + "…"
    porcentaje = pct(valor * 100, 0)
    aria = f"{nombre}: {porcentaje}; {cifra}"
    return (f'<svg class="rd-med-svg rd-med-mini" viewBox="0 0 {W} {H}" role="img" aria-label="{e(aria)}">'
            f'{"".join(partes)}<text x="{cx}" y="89" text-anchor="middle" class="rd-med-t">{e(porcentaje)}</text>'
            f'<text x="{cx}" y="103" text-anchor="middle" class="rd-med-s nombre">{e(etiqueta)}</text>'
            f'<text x="{cx}" y="115" text-anchor="middle" class="rd-med-s">{e(cifra)}</text></svg>')


def fila_medidores(filas: list[dict]) -> str:
    """Dibuja una fila de dos a seis cumplimientos medidos contra su propia meta."""
    if not 2 <= len(filas) <= 6:
        return ""
    return '<div class="rd-medidores">' + "".join(
        medidor_mini(f["valor"], f["ref"], f["nombre"], f["cifra"]) for f in filas
    ) + "</div>"


def linea_acumulada(curva: dict, fmt: Formato) -> str:
    """El mes acumulado día a día: real (con su área degradada), el mes anterior, lo normal y la
    proyección, cada línea con su nombre al final, y cuánto falta (o sobra) para la meta al cierre."""
    W, H, L, R, T, B = 1000, 360, 76, 138, 26, 36
    ancho, alto = W - L - R, H - T - B
    rotulos: list[dict] = []
    n = max(int(curva["dias_mes"]), 2)
    actual, anterior, esperado = curva["actual"], curva.get("anterior") or [], curva.get("meta_curva") or []
    valores = [v for _, v in actual + anterior + esperado] + [curva.get("meta") or 0, curva.get("proyeccion") or 0]
    tp = tope(max(valores) * 1.04)

    def x(d):
        return L + (d - 1) / (n - 1) * ancho

    def y(v):
        return _y(v, tp, alto, T)

    def camino(puntos):
        return " ".join(f"{'M' if i == 0 else 'L'}{x(d):.1f},{y(v):.1f}" for i, (d, v) in enumerate(puntos))

    gid = f"rd-grad-{next(_IDS)}"       # único: varios gráficos en la misma página no deben chocar
    partes = [f"<defs>{_luces(gid, L, W - R)}</defs>"]
    partes += [f'<line x1="{L}" x2="{W - R}" y1="{y(tp * k / 4):.1f}" y2="{y(tp * k / 4):.1f}" class="rd-grid"/>'
               f'<text x="{L - 8}" y="{y(tp * k / 4) + 4:.1f}" text-anchor="end" class="rd-eje">{e(fmt(tp * k / 4))}</text>'
               for k in range(5)]
    if curva.get("meta"):
        ym = y(curva["meta"])
        partes.append(f'<line x1="{L}" x2="{W - R}" y1="{ym:.1f}" y2="{ym:.1f}" class="rd-meta"/>'
                      f'<text x="{L + 6}" y="{ym - 6:.1f}" class="rd-eje rd-fuerte">{t("Meta")} {e(fmt(curva["meta"]))}</text>')
    if esperado:
        dx, dv = esperado[-1]
        partes.append(f'<path d="{camino(esperado)}" class="rd-esperado"/>')
        rotulos.append({"x": x(dx), "y": y(dv), "texto": t("lo normal"), "clase": ""})
    if anterior:
        ax, av = anterior[-1]
        nombre_anterior = curva.get("nombre_anterior") or t("mes anterior")
        partes.append(f'<path d="{camino(anterior)}" class="rd-anterior"/>')
        rotulos.append({"x": x(ax), "y": y(av), "texto": nombre_anterior, "clase": ""})
    area = camino(actual) + f" L{x(actual[-1][0]):.1f},{y(0):.1f} L{x(actual[0][0]):.1f},{y(0):.1f} Z"
    partes.append(f'<g class="rd-revela"><path d="{area}" fill="url(#{gid}-a)"/>'
                  f'<path d="{camino(actual)}" class="rd-pulso" stroke="url(#{gid}-t)"/></g>')
    ud, uv = actual[-1]
    proy, meta = curva.get("proyeccion"), curva.get("meta")
    if proy:
        partes.append(f'<path d="M{x(ud):.1f},{y(uv):.1f} L{x(n):.1f},{y(proy):.1f}" class="rd-proy"/>'
                      f'<circle cx="{x(n):.1f}" cy="{y(proy):.1f}" r="5" class="rd-nodo futuro"/>')
        rotulos.append({"x": x(n), "y": y(proy), "texto": "≈ " + fmt(proy), "clase": "rd-proy-t rd-grande"})
        if meta:
            if proy >= meta:
                tono, texto = "bien", t("+{valor} sobre la meta", valor=fmt(proy - meta))
            else:
                tono, texto = "alerta", t("faltan {valor}", valor=fmt(meta - proy))
            partes.append(f'<line x1="{x(n):.1f}" x2="{x(n):.1f}" y1="{y(proy):.1f}" y2="{y(meta):.1f}" class="rd-falta {tono}"/>')
            rotulos.append({"x": x(n), "y": y(proy) + .5, "texto": texto, "clase": f"rd-falta {tono}", "suelto": True})
    for z in _sin_pisarse(rotulos, T + alto - 4, T + 2):
        guia = ("" if z.get("suelto") else f'<path d="M{z["x"] + 5:.1f},{z["y"]:.1f} L{x(n) + 12:.1f},{z["yt"]:.1f}" class="rd-guia"/>')
        partes.append(f'{guia}<text x="{x(n) + 17:.1f}" y="{z["yt"] + 4.5:.1f}" class="rd-eje {z["clase"]}">{e(z["texto"])}</text>')
    partes += [f'<circle cx="{x(d):.1f}" cy="{y(v):.1f}" r="7" class="rd-hover"><title>{t("Día {dia}", dia=d)}: {e(fmt(v))}</title></circle>'
               for d, v in actual]
    partes.append(f'<circle cx="{x(ud):.1f}" cy="{y(uv):.1f}" r="6" class="rd-onda"/>'
                  f'<circle cx="{x(ud):.1f}" cy="{y(uv):.1f}" r="6.5" class="rd-punto"/>'
                  f'<text x="{x(ud):.1f}" y="{y(uv) - 15:.1f}" text-anchor="middle" class="rd-eje rd-fuerte">{e(fmt(uv))}</text>')
    # «hoy» solo si no es el último día; y el último día solo si no queda encima de «hoy» (se pisaban).
    partes.append(f'<text x="{L}" y="{H - 9}" class="rd-eje">{t("día {dia}", dia=1)}</text>')
    if ud < n:
        partes.append(f'<text x="{x(ud):.1f}" y="{H - 9}" text-anchor="middle" class="rd-eje rd-fuerte">'
                      f'{t("hoy ({dia})", dia=ud)}</text>')
    if ud >= n or (n - ud) / n > 0.12:
        partes.append(f'<text x="{W - R}" y="{H - 9}" text-anchor="end" class="rd-eje">{t("día {dia}", dia=n)}</text>')
    return _desliza(f'<svg class="rd-svg" viewBox="0 0 {W} {H}" role="img" aria-label="{t("Acumulado del mes")}">{"".join(partes)}</svg>')


def barras_diarias(dias: list, dias_mes: int, fmt: Formato) -> str:
    """Lo de cada día del mes; los fines de semana más suaves y el último resaltado."""
    W, H, L, R, T, B = 1000, 290, 76, 22, 30, 34
    ancho, alto = W - L - R, H - T - B
    tp = tope(max(d["valor"] for d in dias) * 1.05)
    paso = ancho / max(dias_mes, 1)
    prom = sum(d["valor"] for d in dias) / len(dias)
    partes = [f'<line x1="{L}" x2="{W - R}" y1="{_y(tp * k / 2, tp, alto, T):.1f}" y2="{_y(tp * k / 2, tp, alto, T):.1f}" '
              f'class="rd-grid"/><text x="{L - 8}" y="{_y(tp * k / 2, tp, alto, T) + 4:.1f}" text-anchor="end" '
              f'class="rd-eje">{e(fmt(tp * k / 2))}</text>' for k in range(3)]
    gid = f"rd-dia-{next(_IDS)}"
    partes.insert(0, f"<defs>{_relleno(gid, 'var(--vista)')}{_relleno(gid + 'h', '#22d3ee')}</defs>")
    mejor = max(range(len(dias)), key=lambda i: dias[i]["valor"])
    for i, d in enumerate(dias):
        h, ultimo = d["valor"] / tp * alto, i == len(dias) - 1
        cx, arriba = L + (d["dia"] - 0.5) * paso, T + alto - max(d["valor"] / tp * alto, 0.5)
        clase = "rd-barra" + (" finde" if d["finde"] else "") + (" hoy" if ultimo else "")  # idioma: no
        partes.append(f'<rect x="{cx - paso * 0.38:.1f}" y="{arriba:.1f}" width="{paso * 0.76:.1f}" height="{max(h, 0.5):.1f}" rx="6" '
                      f'class="{clase}" style="fill:url(#{gid}{"h" if ultimo else ""});animation-delay:{0.2 + i * 0.03:.2f}s">'
                      f'<title>{e(d["nombre"])} {d["dia"]}: {e(fmt(d["valor"]))}</title></rect>')
        if i == mejor or ultimo:
            partes.append(f'<text x="{cx:.1f}" y="{arriba - 8:.1f}" text-anchor="middle" class="rd-eje rd-fuerte rd-halo">{e(fmt(d["valor"]))}</text>')
        if d["dia"] in (1, 5, 10, 15, 20, 25) or ultimo:
            partes.append(f'<text x="{cx:.1f}" y="{H - 9}" text-anchor="middle" class="rd-eje{" rd-fuerte" if ultimo else ""}">{d["dia"]}</text>')
    yp = _y(prom, tp, alto, T)
    partes.append(f'<line x1="{L}" x2="{W - R}" y1="{yp:.1f}" y2="{yp:.1f}" class="rd-prom"/>'
                  f'<text x="{W - R}" y="{yp - 7:.1f}" text-anchor="end" class="rd-eje rd-halo">{e(t("promedio {valor}", valor=fmt(prom)))}</text>')
    vistos = {d["dia"] for d in dias}
    partes += [f'<text x="{L + (k - 0.5) * paso:.1f}" y="{H - 9}" text-anchor="middle" class="rd-eje">{k}</text>'
               for k in (1, 5, 10, 15, 20, 25, dias_mes) if k not in vistos and (k == dias_mes or k <= dias_mes - 2) and abs(k - dias[-1]["dia"]) > 1]
    return _desliza(f'<svg class="rd-svg" viewBox="0 0 {W} {H}" role="img" aria-label="{t("Lo de cada día")}">{"".join(partes)}</svg>')


def barras_h(filas: list, marca: Optional[float] = None, texto_marca: str = "") -> str:
    """Filas con barra horizontal: {nombre, valor, w (0-100), tono, nota}."""
    salida = []
    for i, f in enumerate(filas):
        tono = f.get("tono") or ""
        marca_html = (f'<i class="rd-marca" style="left:{marca:.1f}%" title="{e(texto_marca)}"></i>'
                      if marca is not None else "")
        extra = f'<span class="rd-var {f.get("var_tono", "")}">{e(f["var"])}</span>' if f.get("var") else ""
        barra = (f'<span class="rd-hbarra {tono}" style="width:{f["w"]:.1f}%;animation-delay:{0.15 + i * 0.05:.2f}s"></span>'
                 if f["w"] > 0 else "")
        salida.append(
            f'<div class="rd-hfila" title="{e(f.get("nota", ""))}"{atributo(f.get("origen"))}><span class="rd-hnom">{e(f["nombre"])}</span>'
            f'<span class="rd-pista">{barra}{marca_html}</span><b class="rd-hval {tono}">{e(f["valor"])}</b>{extra}</div>')
    return '<div class="rd-hbarras">' + "".join(salida) + "</div>"


def empujan_y_frenan(mov: dict) -> str:
    """Quién empuja y quién frena, con las barras en UNA misma escala: se ve si lo que sube alcanza a tapar lo que baja."""
    partes = []
    for titulo, filas in ((t("Empujan"), mov["suben"]), (t("Frenan"), mov["bajan"])):
        if filas:
            partes.append(f'<div class="rd-h4">{e(titulo)}</div>'
                          + barras_h([{"nombre": f["nombre"], "valor": f["delta"], "w": f["w"], "tono": f["tono"]} for f in filas]))
    return '<div class="rd-mov">' + "".join(partes) + "</div>"


def dona(filas: list) -> str:
    """Participación (part 0-1) en una dona hecha con arcos."""
    # Sin ámbar, verde ni rojo: esos colores dicen cómo va algo, no quién es.
    colores = ["var(--vista)", "#06B6D4", "#EC4899", "#8B5CF6", "#64748B", "#3B82F6"]
    cx = cy = 60
    r = 44
    a0 = -math.pi / 2
    arcos = []
    for i, f in enumerate(filas):
        frac = max(0.0, min(1.0, float(f["part"])))
        if frac <= 0:
            continue
        a1 = a0 + frac * 2 * math.pi - (0.0 if frac >= 0.999 else 0.03)
        if frac >= 0.999:
            arcos.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{colores[i % 6]}" stroke-width="18"/>')
        else:
            x0, y0, x1, y1 = cx + r * math.cos(a0), cy + r * math.sin(a0), cx + r * math.cos(a1), cy + r * math.sin(a1)
            grande = 1 if (a1 - a0) > math.pi else 0
            arcos.append(f'<path d="M{x0:.2f},{y0:.2f} A{r},{r} 0 {grande} 1 {x1:.2f},{y1:.2f}" fill="none" '
                         f'stroke="{colores[i % 6]}" stroke-width="18" class="rd-arco" style="animation-delay:{i * 0.12:.2f}s">'
                         f'<title>{e(f["nombre"])}: {e(f["part_txt"])}</title></path>')
        a0 += frac * 2 * math.pi
    leyenda = "".join(f'<div class="rd-ley"><i style="background:{colores[i % 6]}"></i><span>{e(f["nombre"])}</span>'
                      f'<b>{e(f["part_txt"])}</b><em class="{f.get("tono", "")}">{e(f.get("var", ""))}</em></div>'
                      for i, f in enumerate(filas))
    mayor = max(filas, key=lambda f: float(f["part"]), default=None)
    centro = ""
    if mayor:
        nombre = str(mayor["nombre"])
        centro = (f'<text x="60" y="63" text-anchor="middle" class="rd-dona-t">{e(mayor["part_txt"])}</text>'
                  f'<text x="60" y="73" text-anchor="middle" class="rd-dona-s">{e(nombre if len(nombre) <= 14 else nombre[:13] + "…")}</text>')
    return (f'<div class="rd-dona"><svg viewBox="0 0 120 120" role="img" aria-label="{t("Participación")}">'
            f'<circle cx="60" cy="60" r="56.5" class="rd-dona-aro"/>{"".join(arcos)}{centro}</svg>'
            f'<div class="rd-leyenda">{leyenda}</div></div>')


def columnas_meses(meses: list, fmt: Formato) -> str:
    """La evolución mes a mes, en una línea con luz: cada mes COMPLETO es un punto con el semáforo contra su
    meta (sin meta, del color de la sección), la meta va escalonada, el año pasado en una línea tenue y el
    promedio punteado. El mes a medias es un punto hueco y suelto: no se une a la línea (parecería una
    caída) ni se juzga. Debajo, una tira que se lee de corrido: el cumplimiento de cada mes o, sin meta,
    su cambio contra el mes anterior. Al pasar el cursor, una guía marca el mes con todas sus cifras."""
    if not meses:
        return ""
    W, H, L, R, T, B = 1000, 370, 82, 18, 36, 66
    alto = H - T - B
    x1 = W - R
    paso = (x1 - L) / len(meses)
    completos = [i for i, m in enumerate(meses) if not m.get("parcial")]
    vistos = [float(meses[i]["valor"]) for i in completos] or [float(m["valor"]) for m in meses]
    vistos += [float(m[k]) for m in meses for k in ("meta", "anio_pasado") if m.get(k)]
    base, ticks = _eje(vistos)
    techo = max(ticks[-1], max(vistos))
    fondo = T + alto

    def x(i):
        return L + (i + 0.5) * paso

    def y(v):
        return min(fondo, T + (techo - v) / ((techo - base) or 1) * alto)

    mejor = max(completos, key=lambda i: meses[i]["valor"]) if completos else -1
    peor = min(completos, key=lambda i: meses[i]["valor"]) if completos else -1
    promedio = sum(meses[i]["valor"] for i in completos) / len(completos) if completos else None
    con_meta = any(meses[i].get("meta") for i in completos)
    gid = f"rd-evo-{next(_IDS)}"
    partes = [f"<defs>{_luces(gid, L, x1)}</defs>"] + _rejilla(ticks, y, fmt, L, x1)

    puntos = [(x(i), y(float(meses[i]["valor"]))) for i in completos]
    if len(puntos) > 1:
        partes.append(f'<path d="{_suave(puntos)} L{puntos[-1][0]:.1f},{fondo:.1f} L{puntos[0][0]:.1f},{fondo:.1f} Z" '
                      f'fill="url(#{gid}-a)" class="rd-revela"/>')
    partes += [f'<line x1="{px:.1f}" x2="{px:.1f}" y1="{py:.1f}" y2="{fondo:.1f}" class="rd-tallo"/>' for px, py in puntos]

    # La meta: un escalón por mes, unidos cuando los meses son seguidos.
    camino, previo_i = "", None
    for i, m in enumerate(meses):
        if m.get("meta"):
            ym = y(float(m["meta"]))
            union = "L" if previo_i == i - 1 else "M"
            camino += f"{union}{L + i * paso:.1f},{ym:.1f} L{L + (i + 1) * paso:.1f},{ym:.1f} "
            previo_i = i
    if camino:
        partes.append(f'<path d="{camino.strip()}" class="rd-metam"/>')

    pasados = [(i, float(m["anio_pasado"])) for i, m in enumerate(meses) if m.get("anio_pasado") is not None]
    if len(pasados) > 1:
        partes.append(f'<path d="{_suave([(x(i), y(v)) for i, v in pasados])}" class="rd-anterior"/>')
    partes += [f'<circle cx="{x(i):.1f}" cy="{y(v):.1f}" r="3.4" class="rd-anio"/>' for i, v in pasados]
    if promedio is not None:
        # La cifra del promedio va en la leyenda: dentro del gráfico chocaba con las etiquetas de los puntos.
        partes.append(f'<line x1="{L}" x2="{x1}" y1="{y(promedio):.1f}" y2="{y(promedio):.1f}" class="rd-prom"/>')
    if len(puntos) > 1:
        partes.append(f'<path d="{_suave(puntos)}" class="rd-pulso rd-revela" stroke="url(#{gid}-t)"/>')

    hay_semaforo = False
    # A lo ancho caben todas las cifras; con muchos meses, solo las que cuentan la historia.
    rotulados = (set(range(len(meses))) if paso >= 62 else
                 {mejor, peor, len(meses) - 1, completos[-1] if completos else -1})
    ultimo_rotulo = None
    for i, m in enumerate(meses):
        valor, parcial, cx = float(m["valor"]), bool(m.get("parcial")), x(i)
        cy = y(valor)
        cumpl = valor / m["meta"] if m.get("meta") else None
        semaforo = ""
        if cumpl is not None and not parcial:
            semaforo = " bien" if cumpl >= 1 else " alerta" if cumpl >= 0.9 else " mal"
            hay_semaforo = True
        previo = next((meses[j] for j in range(i - 1, -1, -1) if not meses[j].get("parcial")), None)
        cambio = _variacion(valor, previo["valor"]) if previo and not parcial else ""
        titulo = f"{m['mes']}: {m['valor_txt']}"
        if cambio:
            titulo += f" · {cambio} vs {previo['mes']}"
        if cumpl is not None:
            titulo += " · " + t("{valor} de la meta", valor=pct(cumpl * 100, 0))
        pasado = m.get("anio_pasado")
        if pasado is not None:
            titulo += " · " + t("año pasado {valor}", valor=fmt(pasado)) + (f" ({valor / pasado - 1:+.0%})" if pasado else "")
        if parcial:
            titulo += t(" · va a medias")
        if parcial:
            partes.append(f'<line x1="{cx:.1f}" x2="{cx:.1f}" y1="{min(cy, fondo - 5):.1f}" y2="{fondo:.1f}" class="rd-tallo parcial"/>'
                          f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="7" class="rd-onda"/>'
                          f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="7" class="rd-nodo parcial"/>')
        else:
            partes.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{8.5 if i == mejor else 6.8}" class="rd-nodo{semaforo}" '
                          f'style="animation-delay:{0.5 + i * 0.08:.2f}s"/>')
        fijo = i in rotulados and not (ultimo_rotulo == i - 1 and paso < 56 and i not in (mejor, len(meses) - 1))
        if fijo:
            ultimo_rotulo = i
        ancla = "end" if cx > x1 - 30 else "middle"
        numero = (f'<text x="{min(cx + 8, x1) if ancla == "end" else cx:.1f}" y="{cy - 15:.1f}" text-anchor="{ancla}" '
                  f'class="rd-eje rd-fuerte rd-val{" fijo" if fijo else ""}">{e(m["valor_txt"])}</text>')
        if paso >= 50 or (len(meses) - 1 - i) % 2 == 0:
            partes.append(f'<text x="{cx:.1f}" y="{fondo + 21:.1f}" text-anchor="middle" '
                          f'class="rd-eje{" rd-fuerte" if i == len(meses) - 1 else ""}">{e(m["mes"])}</text>')
        ancho_c = max(paso - 6, 3)
        texto = pct(cumpl * 100, 0) if con_meta and cumpl is not None else ("" if con_meta else cambio)
        if parcial:
            texto = "…"
        partes.append(_celda(cx - ancho_c / 2, fondo + 34, ancho_c, texto, semaforo.strip() or ("parcial" if parcial else "")))
        partes.append(f'<g class="rd-mes"{atributo(m.get("origen"))}><rect x="{L + i * paso:.1f}" y="{T - 14}" width="{paso:.1f}" height="{H - T + 14:.1f}" '
                      f'class="rd-zona"/><line x1="{cx:.1f}" x2="{cx:.1f}" y1="{T - 8}" y2="{fondo:.1f}" class="rd-cruz"/>'
                      f'{numero}<title>{e(titulo)}</title></g>')
    partes.append(f'<text x="{L - 8}" y="{fondo + 50.5:.1f}" text-anchor="end" class="rd-eje">'
                  f'{e(t("vs meta") if con_meta else t("cambio"))}</text>')

    leyenda = [_muestra("linea", t("mes completo"))]
    if any(m.get("parcial") for m in meses):
        leyenda.append(_muestra("hueco", t("va a medias")))
    if any(m.get("meta") for m in meses):
        leyenda.append(_muestra("meta", t("meta")))
    if promedio is not None:
        leyenda.append(_muestra("prom", t("promedio {valor}", valor=fmt(promedio))))
    if pasados:
        leyenda.append(_muestra("pasado", t("año pasado")))
    if hay_semaforo:
        leyenda.append(f'<span>{e(t("verde: cumplió · ámbar: 90–99 % · rojo: menos de 90 %"))}</span>')
    if base > 0:
        leyenda.append(f'<span>{e(t("el eje arranca en {valor}", valor=fmt(base)))}</span>')
    return (f'<div class="rd-meses"><div class="rd-desliza"><svg class="rd-svg" viewBox="0 0 {W} {H}" role="img" aria-label="{t("Últimos meses")}">'
            f'{"".join(partes)}</svg></div><div class="rd-ley-meses">{"".join(leyenda)}</div></div>')


def anios_columnas(meses: list, fmt: Formato, anio, anio_ant) -> str:
    """Ejecución mes a mes de dos años: el actual en una línea con luz y el anterior en gris punteado, con el
    espacio entre los dos a la vista. El mes a medias va hueco y suelto; lo que falta del año, proyectado en
    violeta. Debajo, el cambio de cada mes completo contra el mismo mes del año anterior."""
    vals = [m["real"] or 0 for m in meses] + [m["real_ant"] or 0 for m in meses]
    vals += [m.get("proyeccion") or 0 for m in meses]
    if not meses or max(vals) <= 0:
        return ""
    W, H, L, R, T, B = 1000, 360, 82, 18, 34, 66
    alto, x1 = H - T - B, W - R
    paso, fondo = (x1 - L) / len(meses), T + alto
    firmes = [float(v) for m in meses for v in (
        None if m.get("parcial") else m["real"], None if m.get("parcial_ant") else m["real_ant"], m.get("proyeccion"))
        if v is not None]
    base, ticks = _eje(firmes or vals)
    techo = max(ticks[-1], max(firmes or vals))

    def x(i):
        return L + (i + 0.5) * paso

    def y(v):
        return min(fondo, T + (techo - v) / ((techo - base) or 1) * alto)

    def tramos(clave, medias):
        """Meses seguidos con dato y completos: un mes sin dato corta la línea, no la baja a cero."""
        salida, tramo = [], []
        for i, m in enumerate(meses):
            if m.get(clave) is None or m.get(medias):
                if tramo:
                    salida.append(tramo)
                tramo = []
            else:
                tramo.append((x(i), y(float(m[clave]))))
        return salida + ([tramo] if tramo else [])

    gid = f"rd-aa-{next(_IDS)}"
    partes = [f"<defs>{_luces(gid, L, x1)}</defs>"] + _rejilla(ticks, y, fmt, L, x1)
    for tramo in tramos("real_ant", "parcial_ant"):
        partes.append(f'<path d="{_suave(tramo)}" class="rd-anterior ancho"/>')
    actuales = tramos("real", "parcial")
    for tramo in actuales:
        if len(tramo) > 1:
            partes.append(f'<path d="{_suave(tramo)} L{tramo[-1][0]:.1f},{fondo:.1f} L{tramo[0][0]:.1f},{fondo:.1f} Z" '
                          f'fill="url(#{gid}-a)" class="rd-revela"/>'
                          f'<path d="{_suave(tramo)}" class="rd-pulso rd-revela" stroke="url(#{gid}-t)"/>')
    futuros = [(x(i), y(float(m["proyeccion"]))) for i, m in enumerate(meses) if m.get("proyeccion") is not None]
    if futuros:
        # La proyección arranca del último mes completo, si va antes.
        desde = [actuales[-1][-1]] if actuales and actuales[-1][-1][0] < futuros[0][0] else []
        partes.append(f'<path d="{_suave(desde + futuros)}" class="rd-proy"/>')
        partes += [f'<circle cx="{px:.1f}" cy="{py:.1f}" r="6" class="rd-nodo futuro"/>' for px, py in futuros]
    for i, m in enumerate(meses):
        cx, real, ant = x(i), m["real"], m["real_ant"]
        titulo = f"{m['mes']} · {anio}: {fmt(real) if real is not None else t('sin dato')}"
        titulo += f" · {anio_ant}: {fmt(ant) if ant is not None else t('sin dato')}"
        if m.get("var") is not None:
            titulo += f" ({m['var']:+.0%})"
        if m.get("parcial"):
            titulo += t(" · va a medias")
        if m.get("proyeccion") is not None:
            titulo += " · " + t("proyección: {valor}", valor=fmt(m["proyeccion"]))
        suave = ' style="opacity:.5"' if m.get("fuera_corte") else ""
        if ant is not None:
            partes.append(f'<circle cx="{cx:.1f}" cy="{y(float(ant)):.1f}" r="4.4" '
                          f'class="rd-nodo ant{" parcial" if m.get("parcial_ant") else ""}"{suave}/>')
        if real is not None:
            partes.append(f'<circle cx="{cx:.1f}" cy="{y(float(real)):.1f}" r="6.8" '
                          f'class="rd-nodo{" parcial" if m.get("parcial") else ""}"{suave}/>')
        partes.append(f'<text x="{cx:.1f}" y="{fondo + 21:.1f}" text-anchor="middle" class="rd-eje">{e(m["mes"])}</text>')
        v = m.get("var") if not m.get("parcial") else None
        tono = "" if v is None else "bien" if v >= 0 else "alerta" if v >= -0.1 else "mal"
        partes.append(_celda(cx - (paso - 6) / 2, fondo + 34, paso - 6, f"{v:+.0%}" if v is not None else "", tono))
        cifra = real if real is not None else m.get("proyeccion")
        fijo = " fijo" if paso >= 62 else ""
        numero = (f'<text x="{cx:.1f}" y="{y(float(cifra)) - 15:.1f}" text-anchor="middle" class="rd-eje rd-fuerte rd-val{fijo}">'
                  f'{e(fmt(cifra))}</text>' if cifra is not None else "")
        partes.append(f'<g class="rd-mes"{atributo(m.get("origen"))}><rect x="{L + i * paso:.1f}" y="{T - 12}" width="{paso:.1f}" height="{H - T + 12:.1f}" '
                      f'class="rd-zona"/><line x1="{cx:.1f}" x2="{cx:.1f}" y1="{T - 6}" y2="{fondo:.1f}" class="rd-cruz"/>'
                      f'{numero}<title>{e(titulo)}</title></g>')
    partes.append(f'<text x="{L - 8}" y="{fondo + 50.5:.1f}" text-anchor="end" class="rd-eje">{e(t("cambio"))}</text>')
    leyenda = [_muestra("linea", str(anio)), _muestra("pasado", str(anio_ant))]
    if any(m.get("parcial") or m.get("parcial_ant") for m in meses):
        leyenda.append(_muestra("hueco", t("va a medias")))
    if futuros:
        leyenda.append(_muestra("futuro", t("proyección")))
    if base > 0:
        leyenda.append(f'<span>{e(t("el eje arranca en {valor}", valor=fmt(base)))}</span>')
    return ('<div class="rd-meses">' + _desliza(f'<svg class="rd-svg" viewBox="0 0 {W} {H}" role="img" '
            f'aria-label="{e(t("Ejecución {anio} contra {anterior}", anio=anio, anterior=anio_ant))}">{"".join(partes)}</svg>')
            + '<div class="rd-ley-meses">' + "".join(leyenda) + "</div></div>")


def cumplimiento_acumulado_anios(meses: list, anio, anio_ant) -> str:
    return cumplimiento_anios([dict(m, cumpl=m["acum"], cumpl_ant=m["acum_ant"]) for m in meses],
                              anio, anio_ant)


def cumplimiento_anios(meses: list, anio, anio_ant) -> str:
    """Cumplimiento de meta mes a mes de dos años, en líneas (%), con la raya del 100 %. Los puntos del año
    actual llevan el semáforo; el mes a medias no se dibuja (no se juzga)."""
    act = [(i, m["cumpl"]) for i, m in enumerate(meses) if m.get("cumpl") is not None]
    ant = [(i, m["cumpl_ant"]) for i, m in enumerate(meses) if m.get("cumpl_ant") is not None]
    if not act and not ant:
        return ""
    W, H, L, R, T, B = 1000, 300, 76, 62, 22, 36
    ancho, alto = W - L - R, H - T - B
    todos = [v for _, v in act + ant] + [1.0]
    bajo, alto_v = math.floor((min(todos) - 0.03) * 20) / 20, math.ceil((max(todos) + 0.03) * 20) / 20
    paso = ancho / len(meses)

    def x(i):
        return L + (i + 0.5) * paso

    def y(v):
        return T + (alto_v - v) / (alto_v - bajo) * alto

    partes = []
    for k in range(5):
        v = bajo + (alto_v - bajo) * k / 4
        partes.append(
            f'<line x1="{L}" x2="{W - R}" y1="{y(v):.1f}" y2="{y(v):.1f}" class="rd-grid"/>'
            f'<text x="{L - 8}" y="{y(v) + 4:.1f}" text-anchor="end" class="rd-eje">{pct(v * 100, 0)}</text>'
        )
    # La raya del 100 % se nombra en la leyenda: dentro del gráfico chocaba con las líneas.
    partes.append(f'<line x1="{L}" x2="{W - R}" y1="{y(1):.1f}" y2="{y(1):.1f}" class="rd-meta"/>')

    def camino(puntos):
        return " ".join(f"{'M' if k == 0 else 'L'}{x(i):.1f},{y(v):.1f}" for k, (i, v) in enumerate(puntos))

    if len(ant) > 1:
        partes.append(f'<path d="{camino(ant)}" class="rd-anterior"/>')
    for i, v in ant:
        partes.append(f'<circle cx="{x(i):.1f}" cy="{y(v):.1f}" r="4.2" class="rd-anio">'
                      f'<title>{e(meses[i]["mes"])} {e(anio_ant)}: {t("{valor} de la meta", valor=pct(v * 100, 0))}</title></circle>')
    if len(act) > 1:
        partes.append(f'<path d="{camino(act)}" class="rd-linea rd-revela"/>')
    for i, v in act:
        tono = "bien" if v >= 1 else "alerta" if v >= 0.9 else "mal"
        previo = meses[i].get("cumpl_ant")
        extra = f" · {anio_ant}: {pct(previo * 100, 0)}" if previo is not None else ""
        partes.append(f'<circle cx="{x(i):.1f}" cy="{y(v):.1f}" r="6.8" class="rd-pt {tono}">'
                      f'<title>{e(meses[i]["mes"])} {e(anio)}: {t("{valor} de la meta", valor=pct(v * 100, 0))}{e(extra)}</title></circle>')
        # La cifra va del lado libre: arriba, o abajo cuando la línea del año anterior pasa por encima.
        debajo = previo is not None and 0 < y(v) - y(previo) < 34 and y(v) + 24 < T + alto
        partes.append(f'<text x="{x(i):.1f}" y="{y(v) + (24 if debajo else -14):.1f}" text-anchor="middle" '
                      f'class="rd-eje rd-fuerte rd-halo">{pct(v * 100, 0)}</text>')
    # Nombre de cada año al final de su línea; si quedan encima uno del otro, se separan.
    fines = [(act[-1], anio, "rd-fuerte") if act else None, (ant[-1], anio_ant, "") if ant else None]
    fines = [f for f in fines if f]
    if len(fines) == 2 and abs(y(fines[0][0][1]) - y(fines[1][0][1])) < 16:
        sube = 1 if fines[0][0][1] >= fines[1][0][1] else -1
        fines = [(fines[0][0], fines[0][1], fines[0][2], -8 * sube), (fines[1][0], fines[1][1], fines[1][2], 8 * sube)]
    else:
        fines = [(p, t, c, 0) for p, t, c in fines]
    for (i, v), texto, clase, dy in fines:
        partes.append(f'<text x="{x(i) + 12:.1f}" y="{y(v) + 4 + dy:.1f}" class="rd-eje {clase}">{e(texto)}</text>')
    for i, m in enumerate(meses):
        partes.append(f'<text x="{x(i):.1f}" y="{H - 9}" text-anchor="middle" class="rd-eje">{e(m["mes"])}</text>')
    leyenda = [f'<span><i class="rd-sw act"></i>{e(anio)}</span>', f'<span><i class="rd-sw lin-ant"></i>{e(anio_ant)}</span>',
               f'<span>{t("┄ meta 100 %")}</span>', f'<span>{t("verde: cumplió · ámbar: 90–99 % · rojo: menos de 90 %")}</span>']
    return (f'<div class="rd-meses">' + _desliza(f'<svg class="rd-svg" viewBox="0 0 {W} {H}" role="img" '
            f'aria-label="{e(t("Cumplimiento {anio} contra {anterior}", anio=anio, anterior=anio_ant))}">{"".join(partes)}</svg>')
            + '<div class="rd-ley-meses">' + "".join(leyenda) + "</div></div>")


def anios_por_elemento(filas: list, con_meta: bool, anio, anio_ant) -> str:
    """Cada elemento frente a sí mismo el año anterior: cumplimiento de su meta en los dos años (o su
    ejecución, sin meta) y la diferencia con el semáforo."""
    if not filas:
        return ""
    cab = (f'<div class="rd-aa cab"><span></span><span>{e(anio_ant)}</span><span>{e(anio)}</span><span>{t("Dif.")}</span>'
           f'<span title="{t("Ejecución frente al año anterior")}">{t("Ejec.")}</span></div>' if con_meta else
           f'<div class="rd-aa cab"><span></span><span>{e(anio_ant)}</span><span>{e(anio)}</span><span>{t("Cambio")}</span>'
           f'<span></span></div>')
    cuerpo = []
    for f in filas:
        if con_meta:
            cuerpo.append(f'<div class="rd-aa"{atributo(f.get("origen"))}><span class="n" title="{e(f["nombre"])}">{e(f["nombre"])}</span>'
                          f'<span>{e(f["cumpl_ant_txt"])}</span><span class="c {f["tono_cumpl"]}">{e(f["cumpl_txt"])}</span>'
                          f'<span class="d {f["tono"]}">{e(f["dif_txt"])}</span><span class="v">{e(f["var_txt"])}</span></div>')
        else:
            cuerpo.append(f'<div class="rd-aa"{atributo(f.get("origen"))}><span class="n" title="{e(f["nombre"])}">{e(f["nombre"])}</span>'
                          f'<span>{e(f["real_ant_txt"])}</span><span>{e(f["real_txt"])}</span>'
                          f'<span class="d {f["tono"]}">{e(f["var_txt"])}</span><span></span></div>')
    return '<div class="rd-aas">' + cab + "".join(cuerpo) + "</div>"


def proyeccion(puntos: list, fmt: Formato) -> str:
    """Lo real y lo estimado: los meses reales en una línea con luz; el mes en curso, con lo que lleva (punto
    lleno) y su cierre estimado (hueco); los meses por venir en violeta punteado dentro de un abanico, «lo más
    probable». Lo estimado nunca se confunde con un dato."""
    if not puntos:
        return ""
    W, H, L, R, T, B = 1000, 360, 82, 20, 40, 38
    alto, x1 = H - T - B, W - R
    paso, fondo = (x1 - L) / len(puntos), T + alto
    # Lo que lleva el mes en curso no estira el eje: a comienzo de mes aplastaría todo lo demás.
    vals = [max(float(p["valor"]), 0) for p in puntos] + [max(float(p[k]), 0) for p in puntos for k in ("lo", "hi")
                                                          if p.get(k) is not None]
    base, ticks = _eje(vals)
    techo = max(ticks[-1], max(vals))

    def x(i):
        return L + (i + 0.5) * paso

    def y(v):
        return min(fondo, T + (techo - max(float(v), 0)) / ((techo - base) or 1) * alto)

    gid = f"rd-pro-{next(_IDS)}"
    partes = [f"<defs>{_luces(gid, L, x1)}</defs>"] + _rejilla(ticks, y, fmt, L, x1)
    reales = [i for i, p in enumerate(puntos) if p["tipo"] == "real"]
    estimados = [i for i, p in enumerate(puntos) if p["tipo"] != "real"]
    futuros = [i for i, p in enumerate(puntos) if p["tipo"] == "futuro"]
    if estimados:
        zx = L + estimados[0] * paso
        partes.append(f'<rect x="{zx:.1f}" y="{T - 24}" width="{x1 - zx:.1f}" height="{alto + 24:.1f}" class="rd-porvenir"/>'
                      f'<text x="{zx + 10:.1f}" y="{T - 8}" class="rd-eje rd-proy-t">{e(t("estimado"))}</text>')
    con_rango = [i for i in futuros if puntos[i].get("lo") is not None and puntos[i].get("hi") is not None]
    if con_rango:
        i0 = con_rango[0] - 1
        ancla = [(x(i0), y(puntos[i0]["valor"]))] if i0 >= 0 else []
        arriba = ancla + [(x(i), y(puntos[i]["hi"])) for i in con_rango]
        abajo = [(x(i), y(puntos[i]["lo"])) for i in reversed(con_rango)]
        partes.append('<polygon class="rd-abanico" points="' + " ".join(f"{a:.1f},{b:.1f}" for a, b in arriba + abajo) + '"/>')
    linea = [(x(i), y(puntos[i]["valor"])) for i in reales]
    if len(linea) > 1:
        partes.append(f'<path d="{_suave(linea)} L{linea[-1][0]:.1f},{fondo:.1f} L{linea[0][0]:.1f},{fondo:.1f} Z" '
                      f'fill="url(#{gid}-a)" class="rd-revela"/>'
                      f'<path d="{_suave(linea)}" class="rd-pulso rd-revela" stroke="url(#{gid}-t)"/>')
    if estimados:
        partes.append(f'<path d="{_suave(linea[-1:] + [(x(i), y(puntos[i]["valor"])) for i in estimados])}" class="rd-proy"/>')
    mejor = max(reales, key=lambda k: puntos[k]["valor"]) if reales else -1
    for i, p in enumerate(puntos):
        cx, cy = x(i), y(p["valor"])
        if p["tipo"] == "real":
            titulo = f'{p["mes"]}: {fmt(p["valor"])}'
            partes.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="6.4" class="rd-nodo" style="animation-delay:{0.5 + i * 0.07:.2f}s"/>')
        elif p["tipo"] == "en_curso":
            lleva = p.get("lleva") or 0
            titulo = (f'{p["mes"]}: ' + t("lleva {valor}", valor=fmt(lleva)) + " · "
                      + t("cierre estimado {valor}", valor=fmt(p["valor"])))
            partes.append(f'<line x1="{cx:.1f}" x2="{cx:.1f}" y1="{fondo:.1f}" y2="{y(lleva):.1f}" class="rd-lleva"/>'
                          f'<circle cx="{cx:.1f}" cy="{y(lleva):.1f}" r="6.4" class="rd-nodo"/>'
                          f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="7" class="rd-nodo futuro"/>')
        else:
            titulo = f'{p["mes"]}: ' + t("estimado {valor}", valor=fmt(p["valor"]))
            if i in con_rango:
                titulo += " · " + t("lo más probable: {bajo} – {alto}", bajo=fmt(p["lo"]), alto=fmt(p["hi"]))
            partes.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="6.6" class="rd-nodo futuro"/>')
        fijo = (paso >= 62 or p["tipo"] == "en_curso" or (futuros and i in (futuros[0], futuros[-1])) or i == mejor
                or (reales and i == reales[-1] == len(puntos) - 1))
        etiqueta = ("≈ " if p["tipo"] != "real" else "") + fmt(p["valor"])
        partes.append(f'<text x="{cx:.1f}" y="{H - 11}" text-anchor="middle" class="rd-eje">{e(p["mes"])}</text>')
        partes.append(f'<g class="rd-mes"><rect x="{L + i * paso:.1f}" y="{T - 24}" width="{paso:.1f}" height="{H - T + 24:.1f}" '
                      f'class="rd-zona"/><line x1="{cx:.1f}" x2="{cx:.1f}" y1="{T - 10}" y2="{fondo:.1f}" class="rd-cruz"/>'
                      f'<text x="{cx:.1f}" y="{cy - 15:.1f}" text-anchor="middle" class="rd-eje rd-fuerte rd-val'
                      f'{" fijo" if fijo else ""}">{e(etiqueta)}</text><title>{e(titulo)}</title></g>')
    return _desliza(f'<svg class="rd-svg" viewBox="0 0 {W} {H}" role="img" aria-label="{t("Proyección")}">{"".join(partes)}</svg>')


def barras_semana(dias: list) -> str:
    """Promedio por día de la semana: arriba del promedio en color, abajo en gris."""
    W, H, T, B = 560, 270, 26, 34
    alto = H - T - B
    tp = max(d["valor"] for d in dias) * 1.1 or 1
    paso = W / 7
    gid = f"rd-sem-{next(_IDS)}"
    partes = [f"<defs>{_relleno(gid, 'var(--vista)')}</defs>"]
    for i, d in enumerate(dias):
        h = d["valor"] / tp * alto
        clase = "rd-sem" + (" arriba" if d["rel"] >= 0 else "")
        partes.append(
            f'<rect x="{i * paso + paso * 0.18:.1f}" y="{T + alto - h:.1f}" width="{paso * 0.64:.1f}" '
            f'height="{max(h, 0.5):.1f}" rx="7" class="{clase}" style="{f"fill:url(#{gid});" if d["rel"] >= 0 else ""}animation-delay:{0.1 + i * 0.05:.2f}s">'
            f'<title>{e(d["dia"])}: {e(t("{valor} en promedio", valor=d["valor_txt"]))}</title></rect>'
            f'<text x="{i * paso + paso / 2:.1f}" y="{H - 10}" text-anchor="middle" class="rd-eje">{e(d["dia"])}</text>'
            f'<text x="{i * paso + paso / 2:.1f}" y="{T + alto - h - 8:.1f}" text-anchor="middle" '
            f'class="rd-eje">{d["rel"] * 100:+.0f}%</text>'
        )
    return f'<svg class="rd-svg" viewBox="0 0 {W} {H}" role="img" aria-label="{t("Por día de la semana")}">{"".join(partes)}</svg>'


def pareto(puntos: list, parte: float) -> str:
    """Curva de concentración: qué parte del total hace cada parte de los participantes."""
    W, H, L, R, T, B = 560, 290, 44, 14, 16, 36
    ancho, alto = W - L - R, H - T - B

    def xy(px, py):
        return L + px * ancho, T + (1 - py) * alto

    camino = " ".join(f"{'M' if i == 0 else 'L'}{xy(px, py)[0]:.1f},{xy(px, py)[1]:.1f}" for i, (px, py) in enumerate(puntos))
    x20, y20 = xy(0.2, parte)
    partes = [f'<line x1="{L}" y1="{T + alto}" x2="{L + ancho}" y2="{T}" class="rd-diag"/>',
              f'<g class="rd-revela"><path d="{camino} L{L + ancho:.1f},{T + alto:.1f} L{L},{T + alto} Z" class="rd-area"/>'
              f'<path d="{camino}" class="rd-linea"/></g>',
              f'<line x1="{x20:.1f}" x2="{x20:.1f}" y1="{T + alto}" y2="{y20:.1f}" class="rd-meta"/>',
              f'<circle cx="{x20:.1f}" cy="{y20:.1f}" r="6.5" class="rd-punto"/>',
              f'<text x="{x20 + 11:.1f}" y="{y20 + 20:.1f}" class="rd-eje rd-fuerte">{pct(20, 0)} → {pct(parte * 100, 0)}</text>',
              f'<text x="{L}" y="{H - 9}" class="rd-eje">{pct(0, 0)}</text>',
              f'<text x="{L + ancho}" y="{H - 9}" text-anchor="end" class="rd-eje">{t("100 % de participantes")}</text>',
              f'<text x="{L - 8}" y="{T + 8}" text-anchor="end" class="rd-eje">100</text>']
    return f'<svg class="rd-svg" viewBox="0 0 {W} {H}" role="img" aria-label="{t("Concentración")}">{"".join(partes)}</svg>'


def que_dice(frases: list) -> str:
    if not frases:
        return ""
    return '<ul class="rd-dice">' + "".join(f"<li>{negrita(f)}</li>" for f in frases) + "</ul>"


def tono_css(tono: str) -> str:
    return _TONOS.get(tono or "", "var(--text)")
