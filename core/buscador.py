"""Qué ofrece el buscador de arriba, según las pantallas que tenga el archivo abierto.

El contenido (frases en los dos idiomas y las otras palabras con que la gente lo pide) está en
`core/textos/buscador.py`; el orden de los resultados lo decide `ui/web/buscador.js` mientras se escribe.
"""
from __future__ import annotations

import re

from .idioma import t
from .textos.buscador import ASUNTOS, POPULARES


def _partes(etiqueta: str) -> tuple[str, str]:
    """«🗺️ Georreferenciación» → («🗺️», «Georreferenciación»)."""
    nombre = re.sub(r"^[^\w¿¡]+", "", etiqueta)
    return etiqueta[:len(etiqueta) - len(nombre)].strip(), nombre


def opciones(secciones: dict[str, str], preguntas: dict[str, str] | None = None) -> list[dict]:
    """[{vista, icono, texto, donde, claves, popular}] de las pantallas de `secciones` = {pantalla: título de su sección}.

    `popular` es su puesto (1…) en lo que se muestra antes de escribir, o 0. Una pantalla sin frase propia se ofrece con
    la pregunta que responde (`preguntas`): nunca queda una pantalla imposible de encontrar."""
    salida = []
    for vista, seccion in secciones.items():
        icono, nombre = _partes(t(vista))
        # Las dos lenguas buscan: con el panel en inglés también se encuentra «quién va mal».
        asuntos = [(t(es), f"{claves} {es} {en}") for es, en, claves in ASUNTOS.get(vista, ())]
        if not asuntos:
            asuntos = [((preguntas or {}).get(vista) or nombre, "")]
        donde = " › ".join(x for x in (t(seccion) if seccion else "", nombre) if x)
        for i, (texto, claves) in enumerate(asuntos):
            salida.append({"vista": vista, "icono": icono, "texto": texto, "donde": donde, "claves": claves,
                           "popular": POPULARES.index(vista) + 1 if i == 0 and vista in POPULARES else 0})
    return salida
