"""La tarea de Windows que revisa los datos y avisa sin que nadie abra la app.

Es una tarea normal del Programador de tareas, del propio usuario y sin permisos de administrador. Se crea desde un XML
y no con los parámetros de `schtasks` porque solo así se puede pedir que, si el computador estaba apagado a esa hora,
corra apenas se encienda. No depende de Streamlit.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Optional
from xml.sax.saxutils import escape

from .idioma import t
from .marca import NOMBRE_APP

NOMBRE = f"{NOMBRE_APP} - avisos"
PROGRAMA = Path(__file__).resolve().parent.parent / "herramientas" / "avisos_programados.py"
_DIAS = {"habiles": ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday"),
         "todos": ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")}


def disponible() -> bool:
    return sys.platform == "win32"


def _python() -> str:
    """`pythonw` no abre la ventana negra cada mañana."""
    sin_ventana = Path(sys.executable).with_name("pythonw.exe")
    return str(sin_ventana if sin_ventana.exists() else sys.executable)


def xml(hora: str, dias: str = "habiles", cada_hora: bool = False) -> str:
    momento = datetime.strptime(hora, "%H:%M")
    inicio = datetime.now().replace(hour=momento.hour, minute=momento.minute, second=0, microsecond=0)
    semana = "".join(f"<{d} />" for d in _DIAS[dias])
    # Cada hora hasta las 7 de la noche: solo se avisa lo nuevo, así que revisar más seguido no repite mensajes.
    horas = max(1, 19 - momento.hour)
    repetir = (f"<Repetition><Interval>PT1H</Interval><Duration>PT{horas}H</Duration>"
               "<StopAtDurationEnd>false</StopAtDurationEnd></Repetition>") if cada_hora else ""
    entorno = os.environ.get("ANALISTA_AUTOMATICO")
    argumentos = f'"{PROGRAMA}"' + (f' --carpeta "{entorno}"' if entorno else "")
    return f"""<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo><Description>{escape(t("Lee los datos automáticos y avisa si saltó una alerta."))}</Description></RegistrationInfo>
  <Triggers><CalendarTrigger>{repetir}<StartBoundary>{inicio:%Y-%m-%dT%H:%M:%S}</StartBoundary><Enabled>true</Enabled>
    <ScheduleByWeek><DaysOfWeek>{semana}</DaysOfWeek><WeeksInterval>1</WeeksInterval></ScheduleByWeek></CalendarTrigger></Triggers>
  <Principals><Principal id="Author"><LogonType>InteractiveToken</LogonType><RunLevel>LeastPrivilege</RunLevel></Principal></Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries><StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <StartWhenAvailable>true</StartWhenAvailable><RunOnlyIfNetworkAvailable>false</RunOnlyIfNetworkAvailable>
    <Enabled>true</Enabled><ExecutionTimeLimit>PT1H</ExecutionTimeLimit>
  </Settings>
  <Actions Context="Author"><Exec><Command>{escape(_python())}</Command><Arguments>{escape(argumentos)}</Arguments>
    <WorkingDirectory>{escape(str(PROGRAMA.parent.parent))}</WorkingDirectory></Exec></Actions>
</Task>"""


def _schtasks(*argumentos: str) -> subprocess.CompletedProcess:
    return subprocess.run(["schtasks", *argumentos], capture_output=True, text=True, errors="replace", timeout=30,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def existe(nombre: str = NOMBRE) -> Optional[bool]:
    """None si no se pudo saber (no es Windows o no dejó consultar)."""
    if not disponible():
        return None
    try:
        return _schtasks("/Query", "/TN", nombre).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return None


def crear(hora: str, dias: str = "habiles", cada_hora: bool = False, nombre: str = NOMBRE) -> None:
    """Crea la tarea o la reemplaza. Lanza ValueError con el motivo si Windows no dejó."""
    with tempfile.TemporaryDirectory() as tmp:
        ruta = Path(tmp) / "tarea.xml"
        ruta.write_text(xml(hora, dias, cada_hora), encoding="utf-16")
        try:
            r = _schtasks("/Create", "/F", "/TN", nombre, "/XML", str(ruta))
        except (OSError, subprocess.SubprocessError) as e:
            raise ValueError(t("Windows no dejó crear la tarea: {error}", error=e)) from e
    if r.returncode:
        raise ValueError(t("Windows no dejó crear la tarea: {error}", error=(r.stderr or r.stdout).strip()))


def borrar(nombre: str = NOMBRE) -> None:
    try:
        r = _schtasks("/Delete", "/F", "/TN", nombre)
    except (OSError, subprocess.SubprocessError) as e:
        raise ValueError(t("Windows no dejó quitar la tarea: {error}", error=e)) from e
    if r.returncode and existe(nombre):
        raise ValueError(t("Windows no dejó quitar la tarea: {error}", error=(r.stderr or r.stdout).strip()))
