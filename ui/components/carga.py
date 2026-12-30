"""La pantalla de carga: mientras se lee el archivo y se hace el primer cálculo.

Ese primer cálculo tarda unos segundos y la página quedaba vacía. Se dibuja un
tacómetro que barre y los pasos del análisis. Solo pinta: `mostrar` recibe el
hueco (`st.empty()`) y quien llama lo vacía al terminar. Si algo falla antes de
vaciarlo, el CSS la desvanece solo y nunca captura clics (theme.tecno_css).
"""
from __future__ import annotations

import html
import math

from core.idioma import t

_PASOS = ("Leyendo la tabla", "Reconociendo cada columna", "Calculando indicadores", "Buscando qué se movió y por qué")


def _tacometro() -> str:
    marcas = []
    for i in range(41):
        a = math.radians(150 + i * 6)
        r1, r2 = (78, 92) if i % 5 == 0 else (84, 92)
        marcas.append(f'<line x1="{110 + r1 * math.cos(a):.1f}" y1="{110 + r1 * math.sin(a):.1f}" '
                      f'x2="{110 + r2 * math.cos(a):.1f}" y2="{110 + r2 * math.sin(a):.1f}" '
                      f'style="animation-delay:{i * 0.04:.2f}s"/>')
    return (f'<svg viewBox="0 0 220 220" aria-hidden="true"><circle cx="110" cy="110" r="102" class="aro"/>'
            f'<g class="marcas">{"".join(marcas)}</g><g class="aguja"><line x1="110" y1="110" x2="178" y2="110"/></g>'
            f'<circle cx="110" cy="110" r="7" class="eje"/></svg>')


def mostrar(hueco, archivo: str = "") -> None:
    pasos = "".join(f'<li style="--i:{i}">{html.escape(t(p))}</li>' for i, p in enumerate(_PASOS))
    nombre = f'<span class="carga-arch">{html.escape(archivo)}</span>' if archivo else ""
    hueco.markdown(
        f'<div class="carga" role="status"><div class="carga-caja">{_tacometro()}<div class="carga-tit">{t("Armando tu tablero")}</div>'
        f'{nombre}<ol>{pasos}</ol></div></div>', unsafe_allow_html=True)
