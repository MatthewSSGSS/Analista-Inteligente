"""Datos automáticos: el panel abre solo la carpeta que alguien eligió y se pone al día cuando el archivo cambia.

Todo queda en una carpeta del computador donde corre la app (`ANALISTA_AUTOMATICO`, o
`<carpeta del usuario>/Analista Inteligente/automatico`):

- `automatico.json`: de dónde salen los datos, a dónde llegan los avisos y a qué hora. Nunca lleva claves.
- `lectura.informe`: la última lectura buena. Con ella el panel abre al instante y, si el archivo no se puede leer
  (lo tienen abierto, OneDrive sin conexión), sigue mostrando la anterior y lo dice.
- `decisiones.informe`: lo que la persona corrigió o dejó fuera, para repetirlo sobre el archivo nuevo.
- `memoria_analista.json`: las reglas de «🔔 Mis alertas» (sin base del equipo), para que los avisos las lean.
- `registro.json`: qué se leyó y qué se avisó.

`lectura` y `decisiones` van en pickle, como los informes guardados (core/guardados.py) y por lo mismo: solo se abren
los de la propia carpeta. No depende de Streamlit.
"""
from __future__ import annotations

import copy
import gzip
import json
import os
import pickle
from datetime import datetime
from pathlib import Path
from typing import Optional

from . import fuentes as F
from .guardados import en_la_nube
from .idioma import aviso, t

MAGIA = b"ANALISTA-AUTOMATICO\n"
_LECTURA, _DECISIONES, _MEMORIA = "lectura.informe", "decisiones.informe", "memoria_analista.json"

POR_DEFECTO = {
    "fuente": {"activa": False, "ruta": "", "modo": F.RECIENTE},
    "avisos": {
        "idioma": "", "detalle": True, "enlace": "",
        "correo": {"activo": False, "para": "", "remitente": "", "servidor": "smtp.office365.com", "puerto": 587,
                   "seguridad": "starttls"},
        "teams": {"activo": False},
        "whatsapp": {"activo": False, "telefono_id": "", "para": "", "plantilla": "", "lengua": "es"},
    },
    "tarea": {"hora": "07:00", "dias": "habiles", "cada_hora": False},
}


def carpeta() -> Path:
    base = os.environ.get("ANALISTA_AUTOMATICO")
    ruta = Path(base) if base else Path.home() / "Analista Inteligente" / "automatico"
    ruta.mkdir(parents=True, exist_ok=True)
    return ruta


def _escribir(nombre: str, datos: bytes) -> None:
    """Nunca deja un archivo a medio escribir, aunque el panel y la tarea programada escriban a la vez."""
    destino = carpeta() / nombre
    temporal = destino.with_name(f"{nombre}.{os.getpid()}.{datetime.now():%H%M%S%f}.tmp")
    temporal.write_bytes(datos)
    try:
        os.replace(temporal, destino)
    except OSError:
        temporal.unlink(missing_ok=True)
        raise


# ── Configuración ─────────────────────────────────────────────────────────
def _mezclar(base: dict, encima: dict) -> dict:
    salida = copy.deepcopy(base)
    for k, v in (encima or {}).items():
        if k in salida and isinstance(salida[k], dict) and isinstance(v, dict):
            salida[k] = _mezclar(salida[k], v)
        elif k in salida:
            salida[k] = v
    return salida


def config() -> dict:
    try:
        guardada = json.loads((carpeta() / "automatico.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        guardada = {}
    return _mezclar(POR_DEFECTO, guardada if isinstance(guardada, dict) else {})


def guardar_config(cfg: dict) -> None:
    _escribir("automatico.json", json.dumps(_mezclar(POR_DEFECTO, cfg), ensure_ascii=False, indent=1).encode("utf-8"))


def activo() -> bool:
    """¿Hay una fuente automática en este computador? En la nube no hay carpetas de nadie."""
    if en_la_nube():
        return False
    fuente = config()["fuente"]
    return bool(fuente["activa"] and fuente["ruta"])


def _clave(fuente: dict) -> tuple:
    return str(fuente.get("ruta") or "").strip().casefold(), fuente.get("modo")


# ── La memoria del análisis (las reglas de «🔔 Mis alertas») en el computador ──
def leer_memoria() -> Optional[bytes]:
    try:
        return (carpeta() / _MEMORIA).read_bytes()
    except OSError:
        return None


def guardar_memoria(contenido: bytes) -> None:
    _escribir(_MEMORIA, contenido)


# ── Registro: lo que pasó sin nadie mirando ───────────────────────────────
def registro() -> list[dict]:
    """[{"cuando", "tipo": "bien"|"alerta"|"mal", "texto", "campos"}], lo más reciente primero. El texto se guarda
    como plantilla en español: se muestra en el idioma en que se lea."""
    try:
        filas = json.loads((carpeta() / "registro.json").read_text(encoding="utf-8"))
        return [f for f in filas if isinstance(f, dict) and f.get("texto")]
    except (OSError, ValueError, TypeError):
        return []


def anotar(tipo: str, plantilla: str, **campos) -> None:
    fila = {"cuando": datetime.now().isoformat(timespec="seconds"), "tipo": tipo, "texto": plantilla,
            "campos": {k: v if isinstance(v, (int, float)) else str(v) for k, v in campos.items()}}
    try:
        _escribir("registro.json", json.dumps([fila, *registro()][:80], ensure_ascii=False).encode("utf-8"))
    except OSError:
        pass             # el registro informa; nunca detiene una lectura ni un aviso


# ── Lo que la persona decidió sobre los datos ─────────────────────────────
def _guardar_pickle(nombre: str, contenido) -> None:
    _escribir(nombre, MAGIA + gzip.compress(pickle.dumps(contenido, protocol=pickle.HIGHEST_PROTOCOL), compresslevel=1))


def _leer_pickle(nombre: str):
    try:
        datos = (carpeta() / nombre).read_bytes()
        return pickle.loads(gzip.decompress(datos[len(MAGIA):])) if datos.startswith(MAGIA) else None
    except Exception:          # de otra versión o dañado: se vuelve a leer el archivo original
        return None


def decisiones_de(libro: dict, ajustes: Optional[dict] = None, hoja: Optional[str] = None) -> dict:
    """Las correcciones, lo que no cuenta y la hoja elegida en el libro abierto."""
    hojas = {}
    for nombre, item in (libro.get("sheets") or {}).items():
        if not isinstance(item, dict):
            continue
        d, dep = {}, item.get("depuracion") or {}
        if item.get("receta"):
            d["receta"] = item["receta"]
        if dep.get("columnas") or dep.get("filas"):
            d["depuracion"] = {"columnas": list(dep.get("columnas") or []), "filas": list(dep.get("filas") or [])}
        detectado = (item.get("mes_detectado") or {}).get("mes")
        if dep.get("mes") != detectado:          # lo decidió la persona, no la señal del archivo
            d["mes"], d["mes_de"] = dep.get("mes"), dep.get("mes") or detectado
        if d:
            hojas[nombre] = d
    salida = {"hojas": hojas, "hoja": hoja}
    if ajustes:
        salida["ajustes"] = ajustes
    return salida


def decisiones(fuente: Optional[dict] = None) -> dict:
    guardadas = _leer_pickle(_DECISIONES) or {}
    return (guardadas.get("decisiones") or {}) if guardadas.get("fuente") == _clave(fuente or config()["fuente"]) else {}


def guardar_decisiones(dec: dict, fuente: Optional[dict] = None) -> None:
    _guardar_pickle(_DECISIONES, {"fuente": _clave(fuente or config()["fuente"]), "decisiones": dec})


def aplicar_decisiones(libro: dict, dec: dict) -> int:
    """Repite lo decidido sobre una lectura nueva. Devuelve cuántas correcciones ya no se pudieron aplicar."""
    from . import mes_sin_cerrar as M
    from .receta import repetir
    fallidos, hojas = 0, dec.get("hojas") or {}
    for nombre, d in hojas.items():
        item = (libro.get("sheets") or {}).get(nombre)
        if not isinstance(item, dict):
            continue
        fallidos += repetir(item, d.get("receta"), nombre, str(libro.get("filename") or ""))
        if d.get("depuracion"):
            item["depuracion"] = copy.deepcopy(d["depuracion"])
    M.revisar(libro)
    for nombre, d in hojas.items():
        item = (libro.get("sheets") or {}).get(nombre)
        if not isinstance(item, dict) or "mes" not in d:
            continue
        # Lo que se dijo del último mes vale mientras siga siendo el último: si ya llegó el siguiente, ese mes cerró.
        meses = M.meses_del_archivo(item["processed"], item["profile"]["schema"])
        if meses is not None and str(meses.max()) == d["mes_de"]:
            M.contar(item, d["mes"] is None)
    return fallidos


# ── Leer ──────────────────────────────────────────────────────────────────
def _version() -> str:
    from .version import commit_actual
    return commit_actual() or ""


def _leer_archivos(rutas: list[Path], ajustes: Optional[dict]) -> dict:
    """{"libro", "libros", "errores", "ajustes"} recién leídos del disco."""
    if len(rutas) == 1:
        from .loader import load_workbook
        return {"libro": load_workbook(F.Archivo(rutas[0])), "libros": None, "errores": [], "ajustes": {}}
    from .consolidar import consolidar, libro_consolidado
    libros, errores = F.leer_varios(rutas)
    if not libros:
        raise ValueError(t("No se pudo leer ninguno de los archivos: {errores}",
                           errores="; ".join(f"«{n}»: {e}" for n, e in errores)))
    res = consolidar(libros, ajustes or {})
    for nombre, error in errores:
        res["avisos"].insert(0, aviso("«{archivo}» no se pudo leer y quedó fuera: {error}", archivo=nombre, error=error))
    return {"libro": libro_consolidado(res), "libros": libros, "errores": errores, "ajustes": ajustes or {}}


def huella_actual(fuente: Optional[dict] = None) -> Optional[tuple]:
    """La huella de lo que hay ahora en la carpeta, sin leerlo. None si no se puede ver."""
    fuente = fuente or config()["fuente"]
    try:
        return F.huella(F.archivos_usados(fuente["ruta"], fuente["modo"]))
    except (OSError, ValueError):
        return None


def leer(fuente: Optional[dict] = None, forzar: bool = False) -> dict:
    """{"libro", "hoja", "libros", "errores", "ajustes", "info"} con las decisiones ya aplicadas.

    Si el archivo no cambió, sale de la última lectura (al instante). Si cambió y no se puede leer completo, sigue la
    última buena y `info["aviso"]` dice por qué: una carpeta a la que le falta un mes daría totales bajos y avisos
    falsos. Lanza el error solo cuando no hay nada anterior que mostrar."""
    fuente = fuente or config()["fuente"]
    dec, clave, version = decisiones(fuente), _clave(fuente), _version()
    guardada = _leer_pickle(_LECTURA)
    if not guardada or guardada.get("fuente") != clave:
        guardada = None
    problema = None
    try:
        rutas = F.archivos_usados(fuente["ruta"], fuente["modo"])
        huella = F.huella(rutas)
        igual = (guardada and guardada["huella"] == huella and guardada["version"] == version
                 and guardada["ajustes"] == (dec.get("ajustes") or {}))
        if igual and not forzar:
            nueva = guardada
        else:
            contenido = _leer_archivos(rutas, dec.get("ajustes"))
            if contenido["errores"] and guardada:
                nombre, error = contenido["errores"][0]
                raise ValueError(f"«{nombre}»: {error}")
            modificado = max(r.stat().st_mtime for r in rutas)
            nueva = {**contenido, "fuente": clave, "version": version, "huella": huella,
                     "archivos": [r.name for r in rutas],
                     "modificado": datetime.fromtimestamp(modificado).isoformat(timespec="seconds"),
                     "leido": datetime.now().isoformat(timespec="seconds")}
            if not contenido["errores"]:         # una lectura incompleta no reemplaza a una buena
                try:
                    _guardar_pickle(_LECTURA, nueva)
                except OSError:
                    pass         # sin sitio o en uso: la próxima vez se lee del archivo
            anotar("bien" if not contenido["errores"] else "alerta", "Se leyó {archivos}.",
                   archivos=", ".join(nueva["archivos"][:4]) + ("…" if len(nueva["archivos"]) > 4 else ""))
    except Exception as e:
        if guardada is None:
            raise
        nueva, problema = guardada, str(e)
        anotar("mal", "No se pudo leer la versión nueva: {error}", error=problema)
    libro = nueva["libro"]
    fallidos = aplicar_decisiones(libro, dec)
    hojas = libro["sheets"]
    hoja = dec.get("hoja") if dec.get("hoja") in hojas else F.hoja_principal(libro)[0]
    info = {k: nueva[k] for k in ("huella", "archivos", "modificado", "leido")}
    info |= {"fuente": clave, "problema": problema, "correcciones_fallidas": fallidos}
    return {"libro": libro, "hoja": hoja, "libros": nueva["libros"], "errores": nueva["errores"],
            "ajustes": nueva["ajustes"], "info": info}


# ── Ayuda para encontrar la carpeta ───────────────────────────────────────
def carpetas_sugeridas(maximo: int = 12) -> list[str]:
    """Carpetas de OneDrive y SharePoint sincronizadas en este computador que tienen Excel o CSV. Solo mira dos
    niveles y no abre ningún archivo."""
    raices = [os.environ.get(v) for v in ("OneDriveCommercial", "OneDriveConsumer", "OneDrive")]
    casa = Path.home()
    try:
        propias = [p for p in casa.iterdir() if p.is_dir() and not p.name.startswith(".")]
    except OSError:
        propias = []
    for p in propias:
        # SharePoint sincronizado queda como «<Empresa>\\<Sitio> - Documentos» en la carpeta del usuario.
        try:
            if any(" - " in h.name for h in os.scandir(p) if h.is_dir()):
                raices.append(str(p))
        except OSError:
            continue          # carpetas del sistema que no se dejan mirar
    encontradas: dict[str, float] = {}

    def mirar(lugar: Path, niveles: int) -> None:
        try:
            hijos = list(os.scandir(lugar))
            fechas = [h.stat().st_mtime for h in hijos if h.is_file() and Path(h.name).suffix.lower() in F.EXTENSIONES
                      and not h.name.startswith("~$")]
            if fechas:
                encontradas[str(lugar)] = max(fechas)
            if niveles:
                for h in hijos[:200]:
                    if h.is_dir() and not h.name.startswith((".", "$")):
                        mirar(Path(h.path), niveles - 1)
        except OSError:
            return

    for raiz in dict.fromkeys(r for r in raices if r):
        mirar(Path(raiz), 2)
    return sorted(encontradas, key=encontradas.get, reverse=True)[:maximo]
