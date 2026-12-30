"""Los archivos de ejemplo que trae la app (`assets/ejemplo`, datos inventados).

Los genera `herramientas/generar_ejemplo.py`. Hay un juego por idioma: mismas cifras, otros encabezados.
"""
from __future__ import annotations

import io
import zipfile
from pathlib import Path

from .idioma import idioma, t
from .textos.guia import EJEMPLOS

CARPETA = Path(__file__).resolve().parents[1] / "assets" / "ejemplo"
_LOGISTICA = "logistica"


def _rutas(clave: str) -> list[Path]:
    base = CARPETA / idioma()
    return sorted(base.glob("*.xlsx")) if clave == "ventas" else sorted((base / clave).glob("*.*"))


def archivos(clave: str) -> list[io.BytesIO]:
    """Los archivos de un ejemplo, listos para `load_workbook` (como si se hubieran subido)."""
    salida = []
    for ruta in _rutas(clave):
        f = io.BytesIO(ruta.read_bytes())
        f.name = ruta.name
        salida.append(f)
    return salida


def zip_todo() -> bytes:
    """Todos los ejemplos en un .zip, una carpeta por ejemplo, para subirlos a mano y practicar."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for n, (clave, (titulo, _que)) in enumerate(EJEMPLOS.items(), 1):
            for ruta in _rutas(clave):
                z.writestr(f"{n}. {t(titulo[0])}/{ruta.name}", ruta.read_bytes())
        for ruta in _rutas(_LOGISTICA):
            z.writestr(f"{len(EJEMPLOS) + 1}. {t('Logística')}/{ruta.name}", ruta.read_bytes())
    return buf.getvalue()
