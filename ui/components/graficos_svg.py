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
    for a, b, color in ((0.0, c1, "var(--red)"), (c1, c2, "var(--amber)"), (c2, tope, "var(--green)")):
        if b > a:
            partes.append(f'<path d="{arco(a, b, r + 12)}" fill="none" stroke="{color}" stroke-width="4" opacity=".6"/>')
    etiquetas = sorted({0.0, 0.5, 1.0, round(tope, 6)} if tope <= 2 else {0.0, 1.0, 2.0, round(tope, 6)})
    for v in etiquetas:
        if v > tope + 1e-9:
            continue
        tx, ty = xy(v, r + 26)
        partes.append(f'<text x="{tx:.1f}" y="{ty + 3:.1f}" text-anchor="middle" class="rd-eje">{v * 100:.0f} %</text>')
    marca = esperado if esperado is not None else (1.0 if tope >= 1 else None)
    if marca is not None:
        (x1, y1), (x2, y2) = xy(marca, r - 10), xy(marca, r + 15)
        titulo = t("Lo normal hoy: {valor}", valor=pct(marca * 100, 0)) if esperado is not None else t("La meta")
        partes.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" class="rd-med-meta">'
                      f'<title>{e(titulo)}</title></line>')
    inicio, final = -math.degrees(ang(0.0)), -math.degrees(ang(hasta))
    partes.append(f'<g class="rd-med-aguja" style="--rd-start:{inicio:.2f}deg;transform:rotate({final:.2f}deg)">'
                  f'<line x1="{cx}" y1="{cy}" x2="{cx + r - 22}" y2="{cy}"/></g>'
                  f'<circle cx="{cx}" cy="{cy}" r="6" class="rd-med-eje"/>')
    return (f'<svg class="rd-med-svg" viewBox="0 0 {W} {H}" role="img" aria-label="{e(texto)} {e(sub)}">'
            f'{"".join(partes)}<text x="{cx}" y="{cy + 32}" text-anchor="middle" class="rd-med-t">{e(texto)}</text>'
            f'<text x="{cx}" y="{cy + 49}" text-anchor="middle" class="rd-med-s">{e(sub)}</text></svg>')


def medidor_mini(valor: float, ref: float, nombre: str, cifra: str) -> str:
    """Medidor compacto: el cumplimiento individual contra su propia referencia."""
    valor, ref = float(valor or 0), float(ref or 0)
    maximo = tope(max(1.2 * ref, valor * 1.1))
    maximo = max(maximo, 0.1)
    W, H, cx, cy, r = 120, 84, 60, 39, 30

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
    partes = [f'<path d="{arco(0, maximo, r)}" fill="none" class="rd-med-pista" stroke-width="7"/>']
    if hasta > 0:
        partes.append(f'<path d="{arco(0, hasta, r)}" fill="none" stroke="{_TONOS[tono]}" '
                      'stroke-width="7" class="rd-med-lleno"/>')
    if ref > 0:
        x1, y1 = xy(ref, r - 5)
        x2, y2 = xy(ref, r + 7)
        partes.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                      f'class="rd-med-meta"><title>{e(t("Meta de {nombre}", nombre=nombre))}</title></line>')
    inicio, final = -math.degrees(ang(0)), -math.degrees(ang(hasta))
    partes.append(f'<g class="rd-med-aguja" style="--rd-start:{inicio:.2f}deg;transform:rotate({final:.2f}deg)">'
                  f'<line x1="{cx}" y1="{cy}" x2="{cx + r - 5}" y2="{cy}"/></g>'
                  f'<circle cx="{cx}" cy="{cy}" r="3" class="rd-med-eje"/>')
    etiqueta = str(nombre)
    if len(etiqueta) > 18:
        etiqueta = etiqueta[:17] + "…"
    porcentaje = f"{valor * 100:.0f} %"
    aria = f"{nombre}: {porcentaje}; {cifra}"
    return (f'<svg class="rd-med-svg rd-med-mini" viewBox="0 0 {W} {H}" role="img" aria-label="{e(aria)}">'
            f'{"".join(partes)}<text x="{cx}" y="58" text-anchor="middle" class="rd-med-t">{e(porcentaje)}</text>'
            f'<text x="{cx}" y="70" text-anchor="middle" class="rd-med-s">{e(etiqueta)}</text>'
            f'<text x="{cx}" y="81" text-anchor="middle" class="rd-med-s">{e(cifra)}</text></svg>')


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
    W, H, L, R, T, B = 660, 230, 52, 16, 16, 28
    ancho, alto = W - L - R, H - T - B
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
    partes = [f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1">'
              f'<stop offset="0" stop-color="var(--vista)" stop-opacity=".3"/>'
              f'<stop offset="1" stop-color="var(--vista)" stop-opacity="0"/></linearGradient></defs>']
    partes += [f'<line x1="{L}" x2="{W - R}" y1="{y(tp * k / 4):.1f}" y2="{y(tp * k / 4):.1f}" class="rd-grid"/>'
               f'<text x="{L - 8}" y="{y(tp * k / 4) + 4:.1f}" text-anchor="end" class="rd-eje">{e(fmt(tp * k / 4))}</text>'
               for k in range(5)]
    if curva.get("meta"):
        ym = y(curva["meta"])
        partes.append(f'<line x1="{L}" x2="{W - R}" y1="{ym:.1f}" y2="{ym:.1f}" class="rd-meta"/>'
                      f'<text x="{L + 6}" y="{ym - 6:.1f}" class="rd-eje rd-fuerte">{t("Meta")} {e(fmt(curva["meta"]))}</text>')
    if esperado:
        dx, dv = esperado[-1]
        partes.append(f'<path d="{camino(esperado)}" class="rd-esperado"/>'
                      f'<text x="{x(dx) - 4:.1f}" y="{y(dv) - 5:.1f}" text-anchor="end" class="rd-eje">{t("lo normal")}</text>')
    if anterior:
        ax, av = anterior[-1]
        nombre_anterior = curva.get("nombre_anterior") or t("mes anterior")
        partes.append(f'<path d="{camino(anterior)}" class="rd-anterior"/>'
                      f'<text x="{x(ax) - 4:.1f}" y="{y(av) + 13:.1f}" text-anchor="end" class="rd-eje">'
                      f'{e(nombre_anterior)}</text>')
    area = camino(actual) + f" L{x(actual[-1][0]):.1f},{y(0):.1f} L{x(actual[0][0]):.1f},{y(0):.1f} Z"
    partes.append(f'<g class="rd-revela"><path d="{area}" fill="url(#{gid})"/><path d="{camino(actual)}" class="rd-linea"/></g>')
    ud, uv = actual[-1]
    proy, meta = curva.get("proyeccion"), curva.get("meta")
    if proy:
        partes.append(f'<path d="M{x(ud):.1f},{y(uv):.1f} L{x(n):.1f},{y(proy):.1f}" class="rd-proy"/>'
                      f'<text x="{W - R}" y="{y(proy) - 7:.1f}" text-anchor="end" class="rd-eje rd-proy-t">{e(fmt(proy))}</text>')
        if meta:
            yp, ym = y(proy), y(meta)
            if proy >= meta:
                tono, texto = "bien", t("+{valor} sobre la meta", valor=fmt(proy - meta))
            else:
                tono, texto = "alerta", t("faltan {valor}", valor=fmt(meta - proy))
            partes.append(f'<line x1="{W - R - 5}" x2="{W - R - 5}" y1="{yp:.1f}" y2="{ym:.1f}" class="rd-falta {tono}"/>'
                          f'<text x="{W - R - 10}" y="{(yp + ym) / 2 + 4:.1f}" text-anchor="end" class="rd-falta {tono}">'
                          f'{e(texto)}</text>')
    partes += [f'<circle cx="{x(d):.1f}" cy="{y(v):.1f}" r="7" class="rd-hover"><title>{t("Día {dia}", dia=d)}: {e(fmt(v))}</title></circle>'
               for d, v in actual]
    partes.append(f'<circle cx="{x(ud):.1f}" cy="{y(uv):.1f}" r="6" class="rd-onda"/>'
                  f'<circle cx="{x(ud):.1f}" cy="{y(uv):.1f}" r="5" class="rd-punto"/>'
                  f'<text x="{x(ud):.1f}" y="{y(uv) - 12:.1f}" text-anchor="middle" class="rd-eje rd-fuerte">{e(fmt(uv))}</text>')
    # «hoy» solo si no es el último día; y el último día solo si no queda encima de «hoy» (se pisaban).
    partes.append(f'<text x="{L}" y="{H - 6}" class="rd-eje">{t("día {dia}", dia=1)}</text>')
    if ud < n:
        partes.append(f'<text x="{x(ud):.1f}" y="{H - 6}" text-anchor="middle" class="rd-eje rd-fuerte">'
                      f'{t("hoy ({dia})", dia=ud)}</text>')
    if ud >= n or (n - ud) / n > 0.12:
        partes.append(f'<text x="{W - R}" y="{H - 6}" text-anchor="end" class="rd-eje">{t("día {dia}", dia=n)}</text>')
    return _desliza(f'<svg class="rd-svg" viewBox="0 0 {W} {H}" role="img" aria-label="{t("Acumulado del mes")}">{"".join(partes)}</svg>')


def barras_diarias(dias: list, dias_mes: int, fmt: Formato) -> str:
    """Lo de cada día del mes; los fines de semana más suaves y el último resaltado."""
    W, H, L, R, T, B = 660, 170, 52, 16, 12, 26
    ancho, alto = W - L - R, H - T - B
    tp = tope(max(d["valor"] for d in dias) * 1.05)
    paso = ancho / max(dias_mes, 1)
    prom = sum(d["valor"] for d in dias) / len(dias)
    partes = [f'<line x1="{L}" x2="{W - R}" y1="{_y(tp * k / 2, tp, alto, T):.1f}" y2="{_y(tp * k / 2, tp, alto, T):.1f}" '
              f'class="rd-grid"/><text x="{L - 8}" y="{_y(tp * k / 2, tp, alto, T) + 4:.1f}" text-anchor="end" '
              f'class="rd-eje">{e(fmt(tp * k / 2))}</text>' for k in range(3)]
    for i, d in enumerate(dias):
        h = d["valor"] / tp * alto
        clase = "rd-barra" + (" finde" if d["finde"] else "") + (" hoy" if i == len(dias) - 1 else "")  # idioma: no
        partes.append(f'<rect x="{L + (d["dia"] - 1) * paso + paso * 0.15:.1f}" y="{T + alto - h:.1f}" '
                      f'width="{paso * 0.7:.1f}" height="{max(h, 0.5):.1f}" rx="2" class="{clase}" '
                      f'style="animation-delay:{0.2 + i * 0.03:.2f}s"><title>{e(t(d["nombre"]))} {d["dia"]}: '
                      f'{e(fmt(d["valor"]))}</title></rect>')
    yp = _y(prom, tp, alto, T)
    partes.append(f'<line x1="{L}" x2="{W - R}" y1="{yp:.1f}" y2="{yp:.1f}" class="rd-prom"/>'
                  f'<text x="{W - R}" y="{yp - 5:.1f}" text-anchor="end" class="rd-eje">{e(t("promedio {valor}", valor=fmt(prom)))}</text>')
    partes.append(f'<text x="{L}" y="{H - 6}" class="rd-eje">1</text>'
                  f'<text x="{W - R}" y="{H - 6}" text-anchor="end" class="rd-eje">{dias_mes}</text>')
    return _desliza(f'<svg class="rd-svg" viewBox="0 0 {W} {H}" role="img" aria-label="{t("Lo de cada día")}">{"".join(partes)}</svg>')


def barras_h(filas: list, marca: Optional[float] = None, texto_marca: str = "") -> str:
    """Filas con barra horizontal: {nombre, valor, w (0-100), tono, nota}."""
    salida = []
    for i, f in enumerate(filas):
        tono = f.get("tono") or ""
        marca_html = (f'<i class="rd-marca" style="left:{marca:.1f}%" title="{e(texto_marca)}"></i>'
                      if marca is not None else "")
        extra = f'<span class="rd-var {f.get("var_tono", "")}">{e(f["var"])}</span>' if f.get("var") else ""
        salida.append(
            f'<div class="rd-hfila" title="{e(f.get("nota", ""))}"><span class="rd-hnom">{e(f["nombre"])}</span>'
            f'<span class="rd-pista"><span class="rd-hbarra {tono}" style="width:{f["w"]:.1f}%;animation-delay:'
            f'{0.15 + i * 0.05:.2f}s"></span>{marca_html}</span><b class="rd-hval {tono}">{e(f["valor"])}</b>{extra}</div>')
    return '<div class="rd-hbarras">' + "".join(salida) + "</div>"


def dona(filas: list) -> str:
    """Participación (part 0-1) en una dona hecha con arcos."""
    colores = ["var(--vista)", "#06B6D4", "#F59E0B", "#8B5CF6", "#64748B", "#EC4899"]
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
    return (f'<div class="rd-dona"><svg viewBox="0 0 120 120" role="img" aria-label="{t("Participación")}">{"".join(arcos)}</svg>'
            f'<div class="rd-leyenda">{leyenda}</div></div>')


def columnas_meses(meses: list, fmt: Formato) -> str:
    """Los últimos meses en columnas. Con meta, cada mes COMPLETO se pinta con el semáforo contra su meta
    (el mes a medias va rayado y no se juzga); la línea del promedio de los meses completos, una línea de
    tendencia, el mismo mes del año pasado (clave opcional `anio_pasado`) como punto gris y, al pasar el
    mouse, la variación frente al mes anterior completo. Debajo, una leyenda solo con lo que aparece."""
    if not meses:
        return ""
    W, H, L, R, T, B = 660, 200, 52, 10, 22, 28
    ancho, alto = W - L - R, H - T - B
    tp = tope(max([m["valor"] for m in meses] + [m.get("meta") or 0 for m in meses]
                  + [m.get("anio_pasado") or 0 for m in meses]) * 1.08)
    paso = ancho / len(meses)
    completos = [i for i, m in enumerate(meses) if not m.get("parcial")]
    mejor = max(completos, key=lambda i: meses[i]["valor"]) if completos else -1
    peor = min(completos, key=lambda i: meses[i]["valor"]) if completos else -1
    promedio = sum(meses[i]["valor"] for i in completos) / len(completos) if completos else None
    partes = ['<defs><pattern id="rd-raya" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
              '<rect width="3" height="6" fill="var(--vista)" opacity=".55"/></pattern></defs>']
    for k in range(5):
        yy = _y(tp * k / 4, tp, alto, T)
        partes.append(f'<line x1="{L}" x2="{W - R}" y1="{yy:.1f}" y2="{yy:.1f}" class="rd-grid"/>'
                      f'<text x="{L - 8}" y="{yy + 4:.1f}" text-anchor="end" class="rd-eje">{e(fmt(tp * k / 4))}</text>')
    tendencia, hay_semaforo = [], False
    for i, m in enumerate(meses):
        valor, parcial = float(m["valor"]), bool(m.get("parcial"))
        h = valor / tp * alto
        x0 = L + i * paso + paso * 0.18
        centro = x0 + paso * 0.32
        cumpl = valor / m["meta"] if m.get("meta") else None
        semaforo = ""
        if cumpl is not None and not parcial:
            semaforo = " bien" if cumpl >= 1 else " alerta" if cumpl >= 0.9 else " mal"
            hay_semaforo = True
        clase = "rd-col" + (" parcial" if parcial else "") + semaforo + (" mejor" if i == mejor else "")
        previo = next((meses[j] for j in range(i - 1, -1, -1) if not meses[j].get("parcial")), None)
        titulo = f"{m['mes']}: {m['valor_txt']}"
        if previo and previo["valor"] and not parcial:
            titulo += f" · {valor / previo['valor'] - 1:+.0%} vs {previo['mes']}"
        if cumpl is not None:
            titulo += " · " + t("{valor} de la meta", valor=pct(cumpl * 100, 0))
        pasado = m.get("anio_pasado")
        if pasado is not None:
            titulo += " · " + t("año pasado {valor}", valor=fmt(pasado)) + (f" ({valor / pasado - 1:+.0%})" if pasado else "")
        if parcial:
            titulo += t(" · va a medias")
        relleno = ' fill="url(#rd-raya)"' if parcial else ""
        partes.append(f'<rect x="{x0:.1f}" y="{T + alto - h:.1f}" width="{paso * 0.64:.1f}" height="{max(h, 0.5):.1f}" '
                      f'rx="3" class="{clase}"{relleno} style="animation-delay:{0.1 + i * 0.04:.2f}s">'
                      f'<title>{e(titulo)}</title></rect>')
        if m.get("meta"):
            ym = _y(m["meta"], tp, alto, T)
            partes.append(f'<line x1="{x0 - 3:.1f}" x2="{x0 + paso * 0.64 + 3:.1f}" y1="{ym:.1f}" y2="{ym:.1f}" class="rd-metam"/>')
        if pasado is not None:
            partes.append(f'<circle cx="{centro:.1f}" cy="{_y(pasado, tp, alto, T):.1f}" r="3" class="rd-anio">'
                          f'<title>{e(t("Año pasado: {valor}", valor=fmt(pasado)))}</title></circle>')
        if i in (mejor, peor, len(meses) - 1):
            partes.append(f'<text x="{centro:.1f}" y="{T + alto - h - 6:.1f}" text-anchor="middle" '
                          f'class="rd-eje rd-fuerte">{e(m["valor_txt"])}</text>')
        partes.append(f'<text x="{centro:.1f}" y="{H - 8}" text-anchor="middle" class="rd-eje">{e(m["mes"])}</text>')
        if not parcial:
            tendencia.append((centro, T + alto - h))
    if promedio is not None:
        yy = _y(promedio, tp, alto, T)
        # La cifra del promedio va en la leyenda: dentro del gráfico chocaba con las etiquetas de las columnas.
        partes.append(f'<line x1="{L}" x2="{W - R}" y1="{yy:.1f}" y2="{yy:.1f}" class="rd-prom">'
                      f'<title>{e(t("Promedio de los meses completos: {valor}", valor=fmt(promedio)))}</title></line>')
    if len(tendencia) > 1:
        partes.append('<polyline class="rd-tendencia rd-revela" points="'
                      + " ".join(f"{px:.1f},{py:.1f}" for px, py in tendencia) + '"/>')
    leyenda = [t("■ mes")]
    if any(m.get("parcial") for m in meses):
        leyenda.append(t("▨ va a medias"))
    if any(m.get("meta") for m in meses):
        leyenda.append(t("— meta"))
    if promedio is not None:
        leyenda.append(t("┄ promedio {valor}", valor=fmt(promedio)))
    if any(m.get("anio_pasado") is not None for m in meses):
        leyenda.append(t("• año pasado"))
    if hay_semaforo:
        leyenda.append(t("verde: cumplió · ámbar: 90–99 % · rojo: menos de 90 %"))
    return (f'<div class="rd-meses"><div class="rd-desliza"><svg class="rd-svg" viewBox="0 0 {W} {H}" role="img" aria-label="{t("Últimos meses")}">'
            f'{"".join(partes)}</svg></div><div class="rd-ley-meses">'
            + "".join(f"<span>{e(x)}</span>" for x in leyenda) + "</div></div>")


def anios_columnas(meses: list, fmt: Formato, anio, anio_ant) -> str:
    """Ejecución mes a mes de dos años: el anterior en gris y el actual en el color de la sección, una al
    lado de la otra (el mes a medias, rayado). Al pasar el cursor o tocar: las dos cifras y la variación."""
    vals = [m["real"] or 0 for m in meses] + [m["real_ant"] or 0 for m in meses]
    vals += [m.get("proyeccion") or 0 for m in meses]
    if not meses or max(vals) <= 0:
        return ""
    W, H, L, R, T, B = 660, 210, 52, 10, 18, 28
    ancho, alto = W - L - R, H - T - B
    tp = tope(max(vals) * 1.06)
    paso = ancho / len(meses)
    pid = f"rd-raya-aa{next(_IDS)}"
    partes = [f'<defs><pattern id="{pid}" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
              '<rect width="3" height="6" fill="var(--vista)" opacity=".55"/></pattern>'
              f'<pattern id="{pid}-pro" width="8" height="8" patternUnits="userSpaceOnUse" '
              'patternTransform="rotate(-45)"><rect width="2" height="8" fill="var(--vista)" '
              'opacity=".65"/></pattern></defs>']
    for k in range(5):
        yy = _y(tp * k / 4, tp, alto, T)
        partes.append(f'<line x1="{L}" x2="{W - R}" y1="{yy:.1f}" y2="{yy:.1f}" class="rd-grid"/>'
                      f'<text x="{L - 8}" y="{yy + 4:.1f}" text-anchor="end" class="rd-eje">{e(fmt(tp * k / 4))}</text>')
    w = paso * 0.34
    for i, m in enumerate(meses):
        x0 = L + i * paso + paso * 0.14
        titulo = f"{m['mes']} · {anio}: {fmt(m['real']) if m['real'] is not None else t('sin dato')}"
        titulo += f" · {anio_ant}: {fmt(m['real_ant']) if m['real_ant'] is not None else t('sin dato')}"
        if m.get("var") is not None:
            titulo += f" ({m['var']:+.0%})"
        if m.get("parcial"):
            titulo += t(" · va a medias")
        barras = [(x0, m["real_ant"], "rd-col ant", f"url(#{pid})" if m.get("parcial_ant") else ""),
                  (x0 + w + 2, m["real"], "rd-col act" + (" parcial" if m.get("parcial") else ""),
                   f"url(#{pid})" if m.get("parcial") else "")]
        if m.get("proyeccion") is not None:
            barras.insert(1, (x0 + w + 2, m["proyeccion"], "rd-col proyeccion", f"url(#{pid}-pro)"))
            titulo += " · " + t("proyección: {valor}", valor=fmt(m["proyeccion"]))
        for x, valor, clase, relleno in barras:
            if valor is None:
                continue
            h = max(float(valor), 0.0) / tp * alto
            estilo = f"animation-delay:{0.1 + i * 0.04:.2f}s;"
            if relleno:
                estilo += f"fill:{relleno};"
            if m.get("fuera_corte") and "proyeccion" not in clase:
                estilo += "opacity:.45;"
            partes.append(f'<rect x="{x:.1f}" y="{T + alto - h:.1f}" width="{w:.1f}" '
                          f'height="{max(h, 0.5):.1f}" rx="2" class="{clase}" style="{estilo}">'
                          f'<title>{e(titulo)}</title></rect>')
        partes.append(f'<text x="{x0 + w + 1:.1f}" y="{H - 8}" text-anchor="middle" class="rd-eje">{e(m["mes"])}</text>')
    leyenda = [f'<span><i class="rd-sw act"></i>{e(anio)}</span>', f'<span><i class="rd-sw ant"></i>{e(anio_ant)}</span>']
    if any(m.get("parcial") or m.get("parcial_ant") for m in meses):
        leyenda.append(f'<span>{t("▨ va a medias")}</span>')
    if any(m.get("proyeccion") is not None for m in meses):
        leyenda.append(f'<span>{t("▧ proyección")}</span>')
    return (f'<div class="rd-meses">' + _desliza(f'<svg class="rd-svg" viewBox="0 0 {W} {H}" role="img" '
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
    W, H, L, R, T, B = 660, 210, 52, 46, 16, 28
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
        partes.append(f'<line x1="{L}" x2="{W - R}" y1="{y(v):.1f}" y2="{y(v):.1f}" class="rd-grid"/>'
                      f'<text x="{L - 8}" y="{y(v) + 4:.1f}" text-anchor="end" class="rd-eje">{v * 100:.0f} %</text>')
    # La raya del 100 % se nombra en la leyenda: dentro del gráfico chocaba con las líneas.
    partes.append(f'<line x1="{L}" x2="{W - R}" y1="{y(1):.1f}" y2="{y(1):.1f}" class="rd-meta"/>')

    def camino(puntos):
        return " ".join(f"{'M' if k == 0 else 'L'}{x(i):.1f},{y(v):.1f}" for k, (i, v) in enumerate(puntos))

    if len(ant) > 1:
        partes.append(f'<path d="{camino(ant)}" class="rd-anterior"/>')
    for i, v in ant:
        partes.append(f'<circle cx="{x(i):.1f}" cy="{y(v):.1f}" r="3" class="rd-anio">'
                      f'<title>{e(meses[i]["mes"])} {e(anio_ant)}: {t("{valor} de la meta", valor=pct(v * 100, 0))}</title></circle>')
    if len(act) > 1:
        partes.append(f'<path d="{camino(act)}" class="rd-linea rd-revela"/>')
    for i, v in act:
        tono = "bien" if v >= 1 else "alerta" if v >= 0.9 else "mal"
        previo = meses[i].get("cumpl_ant")
        extra = f" · {anio_ant}: {pct(previo * 100, 0)}" if previo is not None else ""
        partes.append(f'<circle cx="{x(i):.1f}" cy="{y(v):.1f}" r="4.5" class="rd-pt {tono}">'
                      f'<title>{e(meses[i]["mes"])} {e(anio)}: {t("{valor} de la meta", valor=pct(v * 100, 0))}{e(extra)}</title></circle>')
    # Nombre de cada año al final de su línea; si quedan encima uno del otro, se separan.
    fines = [(act[-1], anio, "rd-fuerte") if act else None, (ant[-1], anio_ant, "") if ant else None]
    fines = [f for f in fines if f]
    if len(fines) == 2 and abs(y(fines[0][0][1]) - y(fines[1][0][1])) < 12:
        sube = 1 if fines[0][0][1] >= fines[1][0][1] else -1
        fines = [(fines[0][0], fines[0][1], fines[0][2], -6 * sube), (fines[1][0], fines[1][1], fines[1][2], 6 * sube)]
    else:
        fines = [(p, t, c, 0) for p, t, c in fines]
    for (i, v), texto, clase, dy in fines:
        partes.append(f'<text x="{x(i) + 8:.1f}" y="{y(v) + 4 + dy:.1f}" class="rd-eje {clase}">{e(texto)}</text>')
    for i, m in enumerate(meses):
        partes.append(f'<text x="{x(i):.1f}" y="{H - 8}" text-anchor="middle" class="rd-eje">{e(m["mes"])}</text>')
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
            cuerpo.append(f'<div class="rd-aa"><span class="n" title="{e(f["nombre"])}">{e(f["nombre"])}</span>'
                          f'<span>{e(f["cumpl_ant_txt"])}</span><span class="c {f["tono_cumpl"]}">{e(f["cumpl_txt"])}</span>'
                          f'<span class="d {f["tono"]}">{e(f["dif_txt"])}</span><span class="v">{e(f["var_txt"])}</span></div>')
        else:
            cuerpo.append(f'<div class="rd-aa"><span class="n" title="{e(f["nombre"])}">{e(f["nombre"])}</span>'
                          f'<span>{e(f["real_ant_txt"])}</span><span>{e(f["real_txt"])}</span>'
                          f'<span class="d {f["tono"]}">{e(f["var_txt"])}</span><span></span></div>')
    return '<div class="rd-aas">' + cab + "".join(cuerpo) + "</div>"


def proyeccion(puntos: list, fmt: Formato) -> str:
    """Lo real y lo estimado en columnas: los meses reales, llenos; el mes en curso, lo que lleva
    lleno y lo que le falta para su cierre estimado, rayado; los meses por venir, rayados, con una
    barra de rango («lo más probable»). Lo estimado nunca se confunde con un dato."""
    if not puntos:
        return ""
    W, H, L, R, T, B = 660, 220, 56, 10, 24, 30
    ancho, alto = W - L - R, H - T - B
    tp = tope(max([p["valor"] for p in puntos] + [p.get("hi") or 0 for p in puntos]) * 1.08)
    paso = ancho / len(puntos)
    partes = ['<defs><pattern id="rd-raya-p" width="6" height="6" patternUnits="userSpaceOnUse" '
              'patternTransform="rotate(45)"><rect width="3" height="6" fill="var(--purple, #7c3aed)" opacity=".55"/>'
              '</pattern></defs>']
    partes += [f'<line x1="{L}" x2="{W - R}" y1="{_y(tp * k / 4, tp, alto, T):.1f}" y2="{_y(tp * k / 4, tp, alto, T):.1f}" '
               f'class="rd-grid"/><text x="{L - 8}" y="{_y(tp * k / 4, tp, alto, T) + 4:.1f}" text-anchor="end" '
               f'class="rd-eje">{e(fmt(tp * k / 4))}</text>' for k in range(5)]
    for i, p in enumerate(puntos):
        x0 = L + i * paso + paso * 0.18
        w = paso * 0.64
        base = T + alto
        h = max(p["valor"], 0) / tp * alto
        demora = f"animation-delay:{0.1 + i * 0.04:.2f}s"
        if p["tipo"] == "real":
            partes.append(f'<rect x="{x0:.1f}" y="{base - h:.1f}" width="{w:.1f}" height="{max(h, .5):.1f}" rx="3" '
                          f'class="rd-col" style="{demora}"><title>{e(p["mes"])}: {e(fmt(p["valor"]))}</title></rect>')
        elif p["tipo"] == "en_curso":
            hl = max(p.get("lleva") or 0, 0) / tp * alto
            partes.append(f'<rect x="{x0:.1f}" y="{base - h:.1f}" width="{w:.1f}" height="{max(h - hl, .5):.1f}" rx="3" '
                          f'class="rd-col parcial" style="{demora};fill:url(#rd-raya-p)"><title>{e(p["mes"])}: '
                          f'{e(t("cierre estimado {valor}", valor=fmt(p["valor"])))}</title></rect>')
            partes.append(f'<rect x="{x0:.1f}" y="{base - hl:.1f}" width="{w:.1f}" height="{max(hl, .5):.1f}" rx="3" '
                          f'class="rd-col" style="{demora}"><title>{e(p["mes"])}: {e(t("lleva {valor}", valor=fmt(p.get("lleva") or 0)))}'
                          f'</title></rect>')
        else:
            partes.append(f'<rect x="{x0:.1f}" y="{base - h:.1f}" width="{w:.1f}" height="{max(h, .5):.1f}" rx="3" '
                          f'class="rd-col parcial" style="{demora};fill:url(#rd-raya-p)"><title>{e(p["mes"])}: '
                          f'{e(t("estimado {valor}", valor=fmt(p["valor"])))}</title></rect>')
            if p.get("lo") is not None and p.get("hi") is not None:
                y1, y2, xc = _y(max(p["lo"], 0), tp, alto, T), _y(p["hi"], tp, alto, T), x0 + w / 2
                partes.append(f'<line x1="{xc:.1f}" x2="{xc:.1f}" y1="{y1:.1f}" y2="{y2:.1f}" class="rd-rango"/>'
                              f'<line x1="{xc - 6:.1f}" x2="{xc + 6:.1f}" y1="{y1:.1f}" y2="{y1:.1f}" class="rd-rango"/>'
                              f'<line x1="{xc - 6:.1f}" x2="{xc + 6:.1f}" y1="{y2:.1f}" y2="{y2:.1f}" class="rd-rango">'
                              f'<title>{e(t("lo más probable: {bajo} – {alto}", bajo=fmt(p["lo"]), alto=fmt(p["hi"])))}</title></line>')
        etiqueta = ("≈ " if p["tipo"] != "real" else "") + fmt(p["valor"])
        futuros = [k for k, q in enumerate(puntos) if q["tipo"] == "futuro"]
        reales = [k for k, q in enumerate(puntos) if q["tipo"] == "real"]
        rotular = (p["tipo"] == "en_curso" or (futuros and i in (futuros[0], futuros[-1]))
                   or (reales and i == max(reales, key=lambda k: puntos[k]["valor"]))
                   or (reales and i == reales[-1] == len(puntos) - 1))
        if rotular:
            arriba = _y(p["hi"], tp, alto, T) if p.get("hi") is not None else base - h
            partes.append(f'<text x="{x0 + w / 2:.1f}" y="{arriba - 7:.1f}" text-anchor="middle" '
                          f'class="rd-eje rd-fuerte">{e(etiqueta)}</text>')
        partes.append(f'<text x="{x0 + w / 2:.1f}" y="{H - 10}" text-anchor="middle" class="rd-eje">{e(p["mes"])}</text>')
    return _desliza(f'<svg class="rd-svg" viewBox="0 0 {W} {H}" role="img" aria-label="{t("Proyección")}">{"".join(partes)}</svg>')


def barras_semana(dias: list) -> str:
    """Promedio por día de la semana: arriba del promedio en color, abajo en gris."""
    W, H, T, B = 320, 150, 16, 26
    alto = H - T - B
    tp = max(d["valor"] for d in dias) * 1.1 or 1
    paso = W / 7
    partes = []
    for i, d in enumerate(dias):
        h = d["valor"] / tp * alto
        clase = "rd-sem" + (" arriba" if d["rel"] >= 0 else "")
        partes.append(f'<rect x="{i * paso + paso * 0.2:.1f}" y="{T + alto - h:.1f}" width="{paso * 0.6:.1f}" '
                      f'height="{max(h, 0.5):.1f}" rx="3" class="{clase}" style="animation-delay:{0.1 + i * 0.05:.2f}s">'
                      f'<title>{e(t(d["dia"]))}: {e(t("{valor} en promedio", valor=d["valor_txt"]))}</title></rect>'
                      f'<text x="{i * paso + paso / 2:.1f}" y="{H - 8}" text-anchor="middle" class="rd-eje">{e(t(d["dia"]))}</text>'
                      f'<text x="{i * paso + paso / 2:.1f}" y="{T + alto - h - 5:.1f}" text-anchor="middle" '
                      f'class="rd-eje">{d["rel"] * 100:+.0f}%</text>')
    return f'<svg class="rd-svg" viewBox="0 0 {W} {H}" role="img" aria-label="{t("Por día de la semana")}">{"".join(partes)}</svg>'


def pareto(puntos: list, parte: float) -> str:
    """Curva de concentración: qué parte del total hace cada parte de los participantes."""
    W, H, L, R, T, B = 320, 170, 34, 10, 10, 26
    ancho, alto = W - L - R, H - T - B

    def xy(px, py):
        return L + px * ancho, T + (1 - py) * alto

    camino = " ".join(f"{'M' if i == 0 else 'L'}{xy(px, py)[0]:.1f},{xy(px, py)[1]:.1f}" for i, (px, py) in enumerate(puntos))
    x20, y20 = xy(0.2, parte)
    partes = [f'<line x1="{L}" y1="{T + alto}" x2="{L + ancho}" y2="{T}" class="rd-diag"/>',
              f'<g class="rd-revela"><path d="{camino} L{L + ancho:.1f},{T + alto:.1f} L{L},{T + alto} Z" class="rd-area"/>'
              f'<path d="{camino}" class="rd-linea"/></g>',
              f'<line x1="{x20:.1f}" x2="{x20:.1f}" y1="{T + alto}" y2="{y20:.1f}" class="rd-meta"/>',
              f'<circle cx="{x20:.1f}" cy="{y20:.1f}" r="4.5" class="rd-punto"/>',
              f'<text x="{x20 + 6:.1f}" y="{y20 + 14:.1f}" class="rd-eje rd-fuerte">{pct(20, 0)} → {pct(parte * 100, 0)}</text>',
              f'<text x="{L}" y="{H - 6}" class="rd-eje">{pct(0, 0)}</text>',
              f'<text x="{L + ancho}" y="{H - 6}" text-anchor="end" class="rd-eje">{t("100 % de participantes")}</text>',
              f'<text x="{L - 6}" y="{T + 8}" text-anchor="end" class="rd-eje">100</text>']
    return f'<svg class="rd-svg" viewBox="0 0 {W} {H}" role="img" aria-label="{t("Concentración")}">{"".join(partes)}</svg>'


def que_dice(frases: list) -> str:
    if not frases:
        return ""
    return '<ul class="rd-dice">' + "".join(f"<li>{negrita(f)}</li>" for f in frases) + "</ul>"


def tono_css(tono: str) -> str:
    return _TONOS.get(tono or "", "var(--text)")
