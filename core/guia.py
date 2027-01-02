"""La guía de uso, ya en el idioma del panel. El contenido (con sus dos idiomas) está en `core/textos/guia.py`."""
from __future__ import annotations

from .idioma import t
from .textos.guia import CAMINOS, EJEMPLOS, SENALES, TEMAS, VISTAS


def guia_de(vista: str | None) -> dict | None:
    """{que, pasos, prueba, ejemplo} de una pantalla, o None si no tiene guía."""
    if vista not in VISTAS:
        return None
    que, pasos, prueba, ejemplo = VISTAS[vista]
    return {"que": t(que[0]), "pasos": [t(p[0]) for p in pasos], "prueba": t(prueba[0]), "ejemplo": ejemplo}


def temas() -> list[dict]:
    return [{"titulo": t(titulo[0]), "puntos": [(t(que[0]), t(como[0])) for que, como in puntos]} for titulo, puntos in TEMAS]


def ejemplos() -> list[dict]:
    return [{"clave": clave, "titulo": t(titulo[0]), "texto": t(texto[0])} for clave, (titulo, texto) in EJEMPLOS.items()]


def camino(vista: str) -> str:
    """Para qué necesita alguien esa pantalla, en sus palabras."""
    return t(CAMINOS[vista][0]) if vista in CAMINOS else ""


def senales() -> list[dict]:
    """Los pasos de «Enséñame dónde está cada cosa»."""
    return [{"sel": sel, "titulo": t(titulo[0]), "texto": t(texto[0])} for sel, titulo, texto in SENALES]
