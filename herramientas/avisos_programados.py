"""Revisa los datos automáticos y avisa lo nuevo, sin abrir la app.

Usa lo que se configuró en «⏰ Automático»: la carpeta, los canales (correo, Teams, WhatsApp) y las reglas de
«🔔 Mis alertas». Lo corre el Programador de tareas de Windows (el botón «Programar» de esa pantalla crea la tarea) o
`cron`. De paso deja el archivo ya leído, así que el panel abre al instante en la mañana.

    python herramientas/avisos_programados.py                 # lee, evalúa y avisa
    python herramientas/avisos_programados.py --sin-enviar    # muestra lo que avisaría, sin mandar nada
    python herramientas/avisos_programados.py --idioma en

Las claves se leen de las variables de entorno (core/envios.py). Lo que pasó queda en la pantalla «⏰ Automático».
"""
from __future__ import annotations

import argparse
import io
import logging
import os
import sys
import warnings
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Revisa los datos automáticos y avisa lo nuevo.")  # idioma: no
    ap.add_argument("--sin-enviar", action="store_true", help="Muestra los mensajes sin mandarlos.")  # idioma: no
    ap.add_argument("--idioma", choices=("es", "en"), help="Idioma del aviso (el configurado, por defecto).")  # idioma: no
    ap.add_argument("--carpeta", help="Carpeta de la configuración (solo si no es la de siempre).")  # idioma: no
    args = ap.parse_args(argv)
    if args.carpeta:
        os.environ["ANALISTA_AUTOMATICO"] = args.carpeta
    os.chdir(RAIZ)                     # los Secrets de la app se buscan desde aquí
    if sys.stdout is None:             # con pythonw no hay pantalla
        sys.stdout = sys.stderr = io.StringIO()
    elif hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    warnings.filterwarnings("ignore")
    logging.disable(logging.WARNING)
    from core import automatico as A, avisos
    if not A.activo():
        print("No hay una carpeta automática configurada: elígela en «⏰ Automático».")  # idioma: no
        return 2
    try:
        r = avisos.correr(not args.sin_enviar, args.idioma)
    except Exception as e:             # sin nadie mirando, lo que falle tiene que quedar escrito
        A.anotar("mal", "La revisión falló: {error}", error=e)
        print(f"La revisión falló: {e}")  # idioma: no
        return 1
    print(r["resumen"])
    if args.sin_enviar:
        for canal, msj in r["mensajes"].items():
            print(f"\n── {avisos.CANALES[canal]} ──\n{msj['texto']}")
    return 1 if r["estado"] == "mal" else 0


if __name__ == "__main__":
    sys.exit(main())
