"""Informes guardados: un análisis que se vuelve a abrir sin el archivo original.

Se guarda en una carpeta del computador donde corre la app (lo eligió el usuario: nada sale a un servidor). Cada
informe son dos archivos con el mismo nombre:

- `<id>.informe`: el libro ya leído (hojas, columnas corregidas, «Qué usar del archivo», correcciones de «Ordenar y
  corregir», archivos unidos), comprimido. Lleva los DATOS: por eso se abre sin el Excel.
- `<id>.json`: lo que se muestra en la lista (nombre, cuándo, de qué archivo, cuántos registros) sin abrir el anterior.

No se guardan los filtros: el informe se abre con los filtros libres.

El contenido va en `pickle` porque es la única forma de conservar el libro tal cual (DataFrames con sus tipos,
esquemas, correcciones). Un pickle ajeno puede ejecutar código al abrirse, así que solo se abren los informes de la
propia carpeta, escritos por la app; nunca se ofrece abrir uno subido.

Carpeta: la variable de entorno `ANALISTA_INFORMES`, o `<carpeta del usuario>/Analista Inteligente/informes`.
No depende de Streamlit.
"""
from __future__ import annotations

import gzip
import json
import os
import pickle
import re
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Optional

from .idioma import t

VERSION = 1
EXTENSION = ".informe"
MAGIA = b"ANALISTA-INFORME\n"   # cabecera: un archivo que no la trae no se abre


def carpeta() -> Path:
    # La carpeta conserva el nombre anterior de la app: cambiarla dejaría perdidos los informes ya guardados.
    base = os.environ.get("ANALISTA_INFORMES")
    ruta = Path(base) if base else Path.home() / "Analista Inteligente" / "informes"
    ruta.mkdir(parents=True, exist_ok=True)
    return ruta


def en_la_nube() -> bool:
    """En Streamlit Cloud la carpeta se borra con cada reinicio o actualización: hay que decirlo."""
    return Path.cwd().as_posix().startswith("/mount/src") or bool(os.environ.get("STREAMLIT_SHARING_MODE"))


def _slug(nombre: str) -> str:
    t = unicodedata.normalize("NFKD", str(nombre)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:60] or "informe"


def nombre_sugerido(libro: dict, hoja: Optional[str] = None) -> str:
    archivo = re.sub(r"\.(xlsx|xlsm|xlsb|xls|csv)$", "", str((libro or {}).get("filename") or "Informe"), flags=re.I)
    return f"{archivo} · {datetime.now():%d/%m/%Y}"


def _resumen(libro: dict, hoja: Optional[str]) -> dict:
    """Lo que la lista muestra: de qué archivo, qué hoja, cuántos registros y qué periodo."""
    import pandas as pd
    hojas = (libro or {}).get("sheets") or {}
    item = hojas.get(hoja) or (next(iter(hojas.values())) if hojas else {})
    df = item.get("processed")
    registros = int(len(df)) if df is not None else 0
    desde = hasta = None
    fechas = ((item.get("profile") or {}).get("schema") or {}).get("dates") or []
    if df is not None:
        for col in fechas:
            if col in df.columns:
                f = pd.to_datetime(df[col], errors="coerce").dropna()
                if len(f):
                    desde, hasta = f.min().strftime("%d/%m/%Y"), f.max().strftime("%d/%m/%Y")
                    break
    return {"archivo": str((libro or {}).get("filename") or ""), "hoja": hoja, "hojas": len(hojas),
            "registros": registros, "desde": desde, "hasta": hasta}


def guardar(nombre: str, libro: dict, hoja: Optional[str] = None, extra: Optional[dict] = None) -> dict:
    """Guarda el libro con ese nombre. Un nombre que ya existe se REEMPLAZA (es el mismo informe, actualizado).
    `extra`: otras piezas de la sesión que el informe necesita (los libros de «Archivos unidos»).
    → la ficha del informe (lo que devuelve `listar`)."""
    nombre = str(nombre or "").strip()
    if not nombre:
        raise ValueError(t("El informe necesita un nombre."))
    if not libro or not libro.get("sheets"):
        raise ValueError(t("No hay ningún análisis abierto para guardar."))
    destino = carpeta()
    ident = _slug(nombre)
    contenido = {"version": VERSION, "libro": libro, "hoja": hoja, "extra": extra or {}}
    datos = MAGIA + gzip.compress(pickle.dumps(contenido, protocol=pickle.HIGHEST_PROTOCOL), compresslevel=3)
    temporal = destino / f"{ident}{EXTENSION}.tmp"
    temporal.write_bytes(datos)
    os.replace(temporal, destino / f"{ident}{EXTENSION}")      # nunca queda un informe a medio escribir
    ficha = {"id": ident, "nombre": nombre, "guardado": datetime.now().isoformat(timespec="microseconds"),
             "tamano": len(datos), "version": VERSION, **_resumen(libro, hoja)}
    (destino / f"{ident}.json").write_text(json.dumps(ficha, ensure_ascii=False, indent=1), encoding="utf-8")
    return ficha


def existe(nombre: str) -> bool:
    return (carpeta() / f"{_slug(nombre)}{EXTENSION}").exists()


def listar() -> list[dict]:
    """Los informes guardados, el más reciente primero."""
    fichas = []
    for ruta in carpeta().glob("*.json"):
        if not (ruta.with_suffix(EXTENSION)).exists():
            continue
        try:
            fichas.append(json.loads(ruta.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    return sorted(fichas, key=lambda f: f.get("guardado") or "", reverse=True)


def abrir(ident: str) -> dict:
    """{"libro", "hoja", "extra", "ficha"} del informe guardado."""
    ident = _slug(ident)
    ruta = carpeta() / f"{ident}{EXTENSION}"
    datos = ruta.read_bytes()
    if not datos.startswith(MAGIA):
        raise ValueError(t("Ese archivo no es un informe guardado por la app."))
    contenido = pickle.loads(gzip.decompress(datos[len(MAGIA):]))
    if contenido.get("version", 0) > VERSION:
        raise ValueError(t("Ese informe se guardó con una versión más nueva de la app."))
    ficha_ruta = ruta.with_suffix(".json")
    contenido["ficha"] = json.loads(ficha_ruta.read_text(encoding="utf-8")) if ficha_ruta.exists() else {}
    return contenido


def borrar(ident: str) -> None:
    ident = _slug(ident)
    for sufijo in (EXTENSION, ".json"):
        (carpeta() / f"{ident}{sufijo}").unlink(missing_ok=True)
