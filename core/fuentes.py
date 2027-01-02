"""De dónde salen los datos cuando nadie los sube: un archivo o una carpeta del computador.

Sirve igual para OneDrive y SharePoint: con la carpeta sincronizada, el Explorador de Windows ya la muestra como una
carpeta más. Lo usan el panel (core/automatico.py), los avisos (core/avisos.py) y el informe programado
(herramientas/informe_programado.py), para que los tres lean exactamente lo mismo.

No depende de Streamlit.
"""
from __future__ import annotations

import io
import os
from pathlib import Path
from typing import Optional

from .idioma import t

EXTENSIONES = {".xlsx", ".xlsm", ".xls", ".xlsb", ".csv"}
RECIENTE, TODOS = "reciente", "todos"      # de una carpeta: solo el archivo más nuevo, o todos unidos


class Archivo(io.BytesIO):
    """Lo que core/loader espera de un archivo subido: bytes con nombre y tamaño."""

    def __init__(self, ruta: Path):
        super().__init__(ruta.read_bytes())
        self.name = ruta.name
        self.size = len(self.getbuffer())


def ruta_de(texto: str) -> Path:
    """La ruta como la pega una persona: con comillas (Windows las pone al «Copiar como ruta») o con %USERPROFILE%."""
    return Path(os.path.expandvars(os.path.expanduser(str(texto or "").strip().strip('"').strip("'").strip())))


def archivos_de(carpeta: Path) -> list[Path]:
    """Los Excel y CSV de la carpeta. «~$Ventas.xlsx» es la marca que deja Excel cuando alguien lo tiene abierto."""
    rutas = sorted(p for p in carpeta.iterdir() if p.is_file() and p.suffix.lower() in EXTENSIONES
                   and not p.name.startswith(("~$", ".")))
    if not rutas:
        raise FileNotFoundError(t("La carpeta {carpeta} no tiene archivos de Excel o CSV.", carpeta=carpeta))
    return rutas


def archivo_mas_reciente(carpeta: Path) -> Path:
    return max(archivos_de(carpeta), key=lambda p: p.stat().st_mtime)


def archivos_usados(ruta: str, modo: str = RECIENTE) -> list[Path]:
    """Los archivos que de verdad se van a leer con esta configuración."""
    if not str(ruta or "").strip():
        raise ValueError(t("Falta decir en qué carpeta o archivo están los datos."))
    lugar = ruta_de(ruta)
    if lugar.is_dir():
        return archivos_de(lugar) if modo == TODOS else [archivo_mas_reciente(lugar)]
    if not lugar.exists():
        raise FileNotFoundError(t("No encuentro {ruta} en este computador.", ruta=lugar))
    if lugar.suffix.lower() not in EXTENSIONES:
        raise ValueError(t("«{archivo}» no es un Excel ni un CSV.", archivo=lugar.name))
    return [lugar]


def huella(rutas: list[Path]) -> tuple:
    """Cambia cuando cambia algo de lo que se lee: otro archivo, otro tamaño u otra hora de guardado."""
    return tuple((p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in rutas)


def hoja_principal(libro: dict, hoja: Optional[str] = None) -> tuple[str, dict]:
    hojas = {n: it for n, it in (libro.get("sheets") or {}).items()
             if isinstance(it, dict) and it.get("processed") is not None and len(it["processed"])}
    if not hojas:
        raise ValueError(t("El archivo no tiene hojas con datos."))
    if hoja:
        if hoja not in hojas:
            raise ValueError(t("No existe la hoja «{hoja}». Hojas: {hojas}", hoja=hoja, hojas=", ".join(hojas)))
        return hoja, hojas[hoja]
    # La hoja con fechas y más filas: la base de movimientos, no una tabla de parámetros.
    con_fecha = {n: it for n, it in hojas.items() if (it["profile"]["schema"].get("dates"))}
    elegibles = con_fecha or hojas
    nombre = max(elegibles, key=lambda n: len(elegibles[n]["processed"]))
    return nombre, elegibles[nombre]


def leer_varios(rutas: list[Path]) -> tuple[list[dict], list[tuple[str, str]]]:
    """(libros, errores). Un archivo dañado no detiene a los demás: se informa."""
    from .loader import load_workbook
    libros, errores = [], []
    for ruta in rutas:
        try:
            libros.append(load_workbook(Archivo(ruta)))
        except Exception as e:
            errores.append((ruta.name, str(e)))
    return libros, errores


def analizar(item: dict, hoja: str, res: Optional[dict] = None) -> dict:
    """La hoja con el mismo análisis del panel, sin filtros: {"df", "schema", "profile", "dashboard", "r"}.
    `res`: el resultado de unir varios archivos (sus metas se miden contra cada uno)."""
    from .consolidar import HOJA_BASE
    from .contexto import metas_externas
    from .dashboard_engine import build_dashboard
    from .depurar import aplicar
    from .mes_sin_cerrar import revisar
    from .profundo import analisis_profundo
    # Un último mes proyectado no se suma como cerrado, igual que en la app.
    revisar({"sheets": {hoja: item}})
    df, schema = aplicar(item["processed"], item["profile"]["schema"], item.get("depuracion"))
    # Las metas de un archivo aparte, igual que en la app (core/contexto): cada uno contra su meta.
    externas = metas_externas({"consolidado": res} if res else None, HOJA_BASE if res else hoja)
    if externas:
        schema = {**schema, "metas_externas": externas}
    profile = {**item["profile"], "schema": schema}
    dashboard = build_dashboard(df, profile)
    r = analisis_profundo(df, schema, metrica=dashboard.get("primary_metric"), dashboard=dashboard)
    return {"df": df, "schema": schema, "profile": profile, "dashboard": dashboard, "r": r}
