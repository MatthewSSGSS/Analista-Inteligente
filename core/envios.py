"""Enviar un mensaje por correo, Teams o WhatsApp. Solo lo que el usuario configuró, y nunca los registros del archivo.

Las claves no se guardan en ningún archivo de la app: salen de las variables de entorno del usuario (en Windows se leen
del registro, así que una clave recién puesta sirve sin reiniciar). Ningún mensaje de error repite la clave ni la
dirección de Teams, que también es secreta: quien la tenga puede publicar en el canal.

Cada envío lanza `ErrorDeEnvio` con un mensaje para la persona. No depende de Streamlit.
"""
from __future__ import annotations

import json
import os
import smtplib
import ssl
import sys
import urllib.error
import urllib.request
from email.message import EmailMessage

from .idioma import t

CLAVE_CORREO = "ANALISTA_SMTP_CLAVE"
CLAVE_TEAMS = "ANALISTA_TEAMS_URL"
CLAVE_WHATSAPP = "ANALISTA_WHATSAPP_TOKEN"
_GRAPH = "https://graph.facebook.com/v23.0"


class ErrorDeEnvio(Exception):
    pass


# ── Claves ────────────────────────────────────────────────────────────────
def secreto(nombre: str) -> str:
    valor = os.environ.get(nombre, "")
    if not valor and sys.platform == "win32":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as llave:
                valor = str(winreg.QueryValueEx(llave, nombre)[0])
        except OSError:
            valor = ""
    return valor.strip()


def se_puede_guardar_secreto() -> bool:
    return sys.platform == "win32"


def guardar_secreto(nombre: str, valor: str) -> None:
    """Lo mismo que «Editar las variables de entorno de esta cuenta» en Windows. Vacío = quitarla."""
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_SET_VALUE) as llave:
        if valor:
            winreg.SetValueEx(llave, nombre, 0, winreg.REG_SZ, valor)
        else:
            try:
                winreg.DeleteValue(llave, nombre)
            except OSError:
                pass
    if valor:
        os.environ[nombre] = valor
    else:
        os.environ.pop(nombre, None)


def lista(texto: str) -> list[str]:
    return [x.strip() for x in str(texto or "").replace(";", ",").replace("\n", ",").split(",") if x.strip()]


# ── Correo ────────────────────────────────────────────────────────────────
def correo(msg: EmailMessage, servidor: str, puerto: int = 587, seguridad: str = "starttls", usuario: str = "",
           variable: str = CLAVE_CORREO) -> None:
    """Envía un correo ya armado. `seguridad`: starttls | ssl | ninguna."""
    if not servidor:
        raise ErrorDeEnvio(t("Falta el servidor de correo (por ejemplo smtp.office365.com o smtp.gmail.com)."))
    clave = secreto(variable)
    if usuario and not clave:
        raise ErrorDeEnvio(t("Falta la clave del correo: ponla en la variable de entorno {variable}.", variable=variable))
    contexto = ssl.create_default_context()
    try:
        if seguridad == "ssl":
            conexion = smtplib.SMTP_SSL(servidor, int(puerto), context=contexto, timeout=60)
        else:
            conexion = smtplib.SMTP(servidor, int(puerto), timeout=60)
        with conexion:
            conexion.ehlo()
            if seguridad == "starttls":
                conexion.starttls(context=contexto)
                conexion.ehlo()
            if usuario:
                conexion.login(usuario, clave)
            conexion.send_message(msg)
    except smtplib.SMTPAuthenticationError as e:
        raise ErrorDeEnvio(t("El servidor de correo no aceptó el usuario o la clave. Con verificación en dos pasos hace "
                             "falta una «contraseña de aplicación», y en Microsoft 365 IT debe permitir «SMTP AUTH» "
                             "para esa cuenta.")) from e
    except (OSError, smtplib.SMTPException) as e:
        raise ErrorDeEnvio(t("No se pudo enviar el correo: {error}", error=e)) from e


def armar_correo(para: list[str], remitente: str, asunto: str, texto: str, html: str) -> EmailMessage:
    if not para:
        raise ErrorDeEnvio(t("Falta a quién enviarle el correo."))
    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = asunto, remitente, ", ".join(para)
    msg.set_content(texto)
    msg.add_alternative(html, subtype="html")
    return msg


# ── Teams y WhatsApp ──────────────────────────────────────────────────────
def _publicar(direccion: str, cuerpo: dict, cabeceras: dict, servicio: str) -> None:
    pedido = urllib.request.Request(direccion, json.dumps(cuerpo, ensure_ascii=False).encode("utf-8"),
                                    {"Content-Type": "application/json; charset=utf-8", **cabeceras}, method="POST")
    try:
        with urllib.request.urlopen(pedido, timeout=40) as r:
            r.read()
    except urllib.error.HTTPError as e:
        detalle = ""
        try:
            respuesta = json.loads(e.read().decode("utf-8", "replace"))
            error = respuesta.get("error") if isinstance(respuesta, dict) else None
            detalle = str(error.get("message") if isinstance(error, dict) else error or "")[:200]
        except (ValueError, OSError):
            pass
        for clave in (direccion, *map(secreto, (CLAVE_CORREO, CLAVE_TEAMS, CLAVE_WHATSAPP))):   # por si el servicio la repite
            detalle = detalle.replace(clave, "***") if clave else detalle
        raise ErrorDeEnvio(t("{servicio} no aceptó el mensaje (código {codigo}). {detalle}", servicio=servicio,
                             codigo=str(e.code), detalle=detalle).strip()) from None
    except (OSError, ValueError) as e:
        razon = getattr(e, "reason", None) or type(e).__name__
        raise ErrorDeEnvio(t("No se pudo conectar con {servicio}: {error}", servicio=servicio, error=razon)) from None


def teams(tarjeta: dict) -> None:
    """Publica la tarjeta en el canal del flujo «Cuando se recibe una solicitud de webhook de Teams» (Workflows)."""
    direccion = secreto(CLAVE_TEAMS)
    if not direccion:
        raise ErrorDeEnvio(t("Falta la dirección del canal de Teams: ponla en la variable de entorno {variable}.",
                             variable=CLAVE_TEAMS))
    if not direccion.startswith(("https://", "http://127.0.0.1", "http://localhost")):
        raise ErrorDeEnvio(t("La dirección de Teams debe empezar por https://"))
    _publicar(direccion, {"type": "message", "attachments": [
        {"contentType": "application/vnd.microsoft.card.adaptive", "contentUrl": None, "content": tarjeta}]}, {}, "Teams")


def whatsapp(texto: str, para: list[str], telefono_id: str, plantilla: str, lengua: str) -> None:
    """Por la API oficial de Meta. Un mensaje que la empresa empieza tiene que usar una plantilla aprobada: el aviso va
    como su único campo, que no admite saltos de línea ni más de cuatro espacios seguidos."""
    token = secreto(CLAVE_WHATSAPP)
    if not token:
        raise ErrorDeEnvio(t("Falta la clave de WhatsApp: ponla en la variable de entorno {variable}.",
                             variable=CLAVE_WHATSAPP))
    if not telefono_id or not plantilla:
        raise ErrorDeEnvio(t("Faltan el identificador del teléfono o el nombre de la plantilla de WhatsApp."))
    numeros = ["".join(c for c in n if c.isdigit()) for n in para]
    if not numeros or not all(len(n) >= 10 for n in numeros):
        raise ErrorDeEnvio(t("Escribe los números de WhatsApp con el indicativo del país, por ejemplo 573001234567."))
    una_linea = " ".join(str(texto).split())[:900]
    base = os.environ.get("ANALISTA_WHATSAPP_API", _GRAPH).rstrip("/")
    for numero in numeros:
        _publicar(f"{base}/{telefono_id}/messages", {
            "messaging_product": "whatsapp", "to": numero, "type": "template",
            "template": {"name": plantilla, "language": {"code": lengua},
                         "components": [{"type": "body", "parameters": [{"type": "text", "text": una_linea}]}]},
        }, {"Authorization": f"Bearer {token}"}, "WhatsApp")
