"""Los avisos que llegan solos: «Región 2 bajó del 90 % de la meta» al correo, a Teams o a WhatsApp.

Evalúa las reglas de «🔔 Mis alertas» sobre la última versión de los datos automáticos, con los mismos motores del
panel, y manda SOLO lo nuevo:

- un caso se avisa una vez al mes; si sigue igual mañana, no se repite;
- cada canal lleva su propia cuenta (`avisados.json`): si Teams falló y el correo no, mañana se reintenta Teams;
- si los datos no se pudieron leer completos no se evalúa nada: una base a la que le falta un mes daría avisos falsos.
  Se avisa una sola vez que el archivo no se pudo leer.

Lo que sale del computador es el texto del aviso. Con «Incluir nombres y cifras» apagado, solo cuántos casos hay.
No depende de Streamlit.
"""
from __future__ import annotations

import html
import json
from datetime import datetime
from typing import Optional
from urllib.parse import quote

from . import automatico as A, envios as E
from .idioma import en_idioma, fecha_corta, t, tn
from .marca import NOMBRE_APP

CANALES = {"correo": "Correo", "teams": "Teams", "whatsapp": "WhatsApp"}
_ESTADO = "avisados.json"
_MAX_CASOS = 8


def canales_activos(cfg: dict) -> list[str]:
    return [c for c in CANALES if cfg["avisos"][c]["activo"]]


def falta(canal: str, cfg: dict) -> Optional[str]:
    """Qué le falta a un canal para poder enviar; None si está completo."""
    c = cfg["avisos"][canal]
    if canal == "correo":
        if not E.lista(c["para"]):
            return t("Falta a quién enviarle el correo.")
        if not c["servidor"] or not c["remitente"]:
            return t("Faltan el servidor o la cuenta que envía el correo.")
        return None if c["seguridad"] == "ninguna" or E.secreto(E.CLAVE_CORREO) else t("Falta guardar la clave del correo.")
    if canal == "teams":
        return None if E.secreto(E.CLAVE_TEAMS) else t("Falta guardar la dirección del canal de Teams.")
    if not (c["telefono_id"] and c["plantilla"] and E.lista(c["para"])):
        return t("Faltan datos de WhatsApp: el identificador del teléfono, la plantilla o los números.")
    return None if E.secreto(E.CLAVE_WHATSAPP) else t("Falta guardar la clave de WhatsApp.")


# ── Qué es nuevo ──────────────────────────────────────────────────────────
def _estado() -> dict:
    try:
        leido = json.loads((A.carpeta() / _ESTADO).read_text(encoding="utf-8"))
        return leido if isinstance(leido, dict) else {}
    except (OSError, ValueError):
        return {}


def _guardar_estado(estado: dict) -> None:
    A._escribir(_ESTADO, json.dumps(estado, ensure_ascii=False, indent=1).encode("utf-8"))


def novedades(resultados: list[dict], previos: Optional[dict], mes: str) -> dict:
    """{"reglas": [{"texto", "casos": [{"segmento", "cifra", "sigue"}]}], "resueltos": [...], "casos": n, "estado"}.

    `previos`: lo que este canal ya avisó. `sigue`: también saltó el mes pasado."""
    previos = previos or {}
    reglas, estado, no_evaluadas = [], {}, set()
    for x in resultados:
        rid = str(x["regla"].get("id"))
        if not x["aplica"]:
            no_evaluadas.add(rid)
            continue
        casos = []
        for d in x["disparos"]:
            clave, antes = f"{rid}|{d['segmento']}", previos.get(f"{rid}|{d['segmento']}")
            if not antes or antes.get("resuelto") or antes.get("mes") != mes:
                casos.append({"segmento": d["segmento"], "cifra": d.get("cifra") or "",
                              "sigue": bool(antes and not antes.get("resuelto"))})
            estado[clave] = {"mes": mes, "segmento": d["segmento"], "texto": x["texto"]}
        if casos:
            reglas.append({"texto": x["texto"], "casos": casos})
    vigentes = {str(x["regla"].get("id")) for x in resultados}
    resueltos = []
    for clave, v in previos.items():
        rid = clave.split("|", 1)[0]
        if clave in estado or rid not in vigentes or v.get("mes") != mes:
            continue
        if rid in no_evaluadas:
            estado[clave] = v                     # hoy no se pudo medir: no se da por resuelto
        else:
            resueltos.append(v)
            estado[clave] = {**v, "resuelto": True}      # se cuenta con el próximo aviso, sin mandar uno aparte
    return {"reglas": reglas, "resueltos": resueltos, "casos": sum(len(r["casos"]) for r in reglas), "estado": estado}


# ── El mensaje ────────────────────────────────────────────────────────────
def _casos(casos: list[dict]) -> str:
    partes = []
    for c in casos[:_MAX_CASOS]:
        notas = [x for x in (c["cifra"], t("también el mes pasado") if c["sigue"] else "") if x]
        partes.append(c["segmento"] + (f" ({', '.join(notas)})" if notas else ""))
    sobran = len(casos) - _MAX_CASOS
    return ", ".join(partes) + (t(" y {cantidad} más", cantidad=sobran) if sobran > 0 else "")


def mensaje(nov: dict, mes_txt: str, archivo: str, modificado: str = "", detalle: bool = True, enlace: str = "") -> dict:
    """{"asunto", "texto", "html", "tarjeta", "linea"}: el mismo aviso para cada canal, en el idioma activo."""
    n = nov["casos"]
    asunto = (tn(n, "🔔 {n} aviso nuevo", "🔔 {n} avisos nuevos") if n else "🔔 " + t("Sin avisos nuevos")) + (
        f" · {mes_txt}" if mes_txt else "")
    filas = []
    for r in nov["reglas"]:
        casos = _casos(r["casos"]) if detalle else tn(len(r["casos"]), "{n} caso", "{n} casos")
        filas.append((r["texto"], casos))
    resueltos = ""
    if nov["resueltos"]:
        nombres = list(dict.fromkeys(v["segmento"] for v in nov["resueltos"]))
        resueltos = "✅ " + t("Ya no salta: {nombres}", nombres=", ".join(nombres[:_MAX_CASOS]) if detalle
                             else tn(len(nombres), "{n} caso", "{n} casos"))
    fecha = ""
    if modificado:
        fecha = fecha_corta(datetime.fromisoformat(modificado), hora=True)
    pie = t("Datos: {archivo}, guardado el {fecha}.", archivo=archivo, fecha=fecha) if fecha else t(
        "Datos: {archivo}.", archivo=archivo)
    firma = t("Enviado automáticamente por {app}.", app=NOMBRE_APP)
    if not detalle:
        pie = t("Ábrelo en el panel para ver quiénes son.")
    enlace = enlace.strip() if enlace.strip().startswith(("http://", "https://")) else ""
    return _vestir(asunto, filas, resueltos, pie, firma, enlace)


def _vestir(asunto: str, filas: list[tuple[str, str]], resueltos: str, pie: str, firma: str, enlace: str) -> dict:
    texto = "\n".join([asunto, "", *(f"• {a}: {b}" if b else a for a, b in filas), *([resueltos] if resueltos else []),
                       "", pie, *([enlace] if enlace else []), firma])
    linea = " | ".join([*(f"{a}: {b}" if b else a for a, b in filas), *([resueltos] if resueltos else []), pie])
    e = html.escape
    cuerpo = ['<div style="font-family:Segoe UI,Arial,sans-serif;color:#131826;max-width:640px">',
              f'<h2 style="margin:0 0 10px;font-size:20px">{e(asunto)}</h2>']
    for a, b in filas:
        cuerpo.append('<div style="border:1px solid #E3E7EF;border-left:4px solid #4F46E5;border-radius:10px;padding:10px 14px;'
                      f'margin:0 0 8px"><div style="color:#5B6473;font-size:13px">{e(a)}</div>'
                      + (f'<div style="font-size:15px;font-weight:600;margin-top:3px">{e(b)}</div>' if b else "") + "</div>")
    if resueltos:
        cuerpo.append(f'<p style="margin:10px 0">{e(resueltos)}</p>')
    if enlace:
        cuerpo.append(f'<p style="margin:14px 0"><a href="{e(enlace, quote=True)}" style="background:#4F46E5;color:#fff;'
                      f'text-decoration:none;padding:9px 16px;border-radius:8px">{e(t("Abrir el panel"))}</a></p>')
    cuerpo.append(f'<p style="color:#5B6473;font-size:12px;margin-top:14px">{e(pie)} {e(firma)}</p></div>')

    def plano(x: str) -> str:          # la tarjeta lee Markdown: un nombre con corchetes no puede volverse enlace
        return x.replace("[", "(").replace("]", ")").replace("*", "·")

    bloques = [{"type": "TextBlock", "text": plano(asunto), "weight": "Bolder", "size": "Medium", "wrap": True}]
    for a, b in filas:
        bloques.append({"type": "TextBlock", "text": plano(a), "wrap": True, "isSubtle": True, "spacing": "Medium"})
        if b:
            bloques.append({"type": "TextBlock", "text": plano(b), "wrap": True, "weight": "Bolder", "spacing": "None"})
    if resueltos:
        bloques.append({"type": "TextBlock", "text": plano(resueltos), "wrap": True, "spacing": "Medium"})
    bloques.append({"type": "TextBlock", "text": plano(f"{pie} {firma}"), "wrap": True, "size": "Small", "isSubtle": True})
    tarjeta = {"$schema": "http://adaptivecards.io/schemas/adaptive-card.json", "type": "AdaptiveCard", "version": "1.4",
               "body": bloques}
    if enlace:
        tarjeta["actions"] = [{"type": "Action.OpenUrl", "title": t("Abrir el panel"), "url": enlace}]
    return {"asunto": asunto, "texto": texto, "html": "".join(cuerpo), "tarjeta": tarjeta, "linea": linea}


def enlace_whatsapp(msj: dict) -> str:
    """Abre WhatsApp con el aviso escrito; la persona elige a quién y lo manda. No necesita permisos de nadie."""
    return "https://wa.me/?text=" + quote(msj["texto"])


def mensaje_de_prueba() -> dict:
    return _vestir("🔔 " + t("Mensaje de prueba"),
                   [(t("Si lees esto, los avisos ya llegan aquí."), "")], "",
                   t("No trae ningún dato de tus archivos."), t("Enviado automáticamente por {app}.", app=NOMBRE_APP), "")


# ── Enviar ────────────────────────────────────────────────────────────────
def enviar(canal: str, msj: dict, cfg: dict) -> None:
    """Lanza `envios.ErrorDeEnvio` con el motivo si no se pudo."""
    c = cfg["avisos"][canal]
    if canal == "correo":
        remitente = c["remitente"].strip()
        E.correo(E.armar_correo(E.lista(c["para"]), remitente, f"{NOMBRE_APP} · {msj['asunto']}", msj["texto"], msj["html"]),
                 c["servidor"].strip(), int(c["puerto"]), c["seguridad"],
                 "" if c["seguridad"] == "ninguna" else remitente)
    elif canal == "teams":
        E.teams(msj["tarjeta"])
    else:
        E.whatsapp(msj["linea"], E.lista(c["para"]), c["telefono_id"].strip(), c["plantilla"].strip(),
                   c["lengua"].strip() or "es")


# ── La revisión completa (la tarea programada y «Revisar ahora») ──────────
def reglas_guardadas() -> list[dict]:
    """Las reglas activas: de la base del equipo si hay, si no de la memoria del computador."""
    from . import historial as H
    contenido = None
    try:
        from . import db_engine
        if db_engine.is_configured():
            contenido = db_engine.cargar_memoria()
    except Exception:
        contenido = None
    contenido = contenido or A.leer_memoria()
    if not contenido:
        return []
    try:
        return [a for a in H.leer_memoria(contenido).get("alertas") or [] if a.get("activa", True)]
    except ValueError:
        return []


def correr(mandar: bool = True, lengua: Optional[str] = None) -> dict:
    """Lee, evalúa y avisa. {"estado": "bien"|"alerta"|"mal", "resumen", "mensajes": {canal: mensaje}, "enviados", "fallos"}.

    Con `mandar=False` arma los mensajes y no toca la cuenta de lo ya avisado."""
    cfg = A.config()
    with en_idioma(lengua or cfg["avisos"]["idioma"] or "es"):
        return _correr(cfg, mandar)


def _correr(cfg: dict, mandar: bool) -> dict:
    from . import fuentes as F
    from .consolidar import HOJA_BASE
    from .historial import mes_txt
    from .mis_alertas import evaluar
    salida = {"estado": "bien", "resumen": "", "mensajes": {}, "enviados": [], "fallos": {}}
    activos, estado = canales_activos(cfg), _estado()
    problema = None
    try:
        leido = A.leer()
        problema = leido["info"]["problema"]
        if not problema and leido["errores"]:
            problema = f"«{leido['errores'][0][0]}»: {leido['errores'][0][1]}"
    except Exception as e:
        problema = str(e)
    if problema:
        return _avisar_problema(problema, cfg, activos, estado, mandar, salida)

    libro, hoja = leido["libro"], leido["hoja"]
    reglas = reglas_guardadas()
    if not reglas:
        salida.update(estado="alerta", resumen=t("Los datos se leyeron, pero no hay alertas que revisar: crea la primera en «🔔 Mis alertas»."))
        return salida
    # La hoja en que quedó el panel; y si alguien estaba mirando otra, las alertas que ahí no aplican se miden en la
    # principal: abrir una hoja no puede apagar los avisos.
    resultados, mes = [], ""
    for nombre in dict.fromkeys((hoja, F.hoja_principal(libro)[0])):
        pendientes = [x["regla"] for x in resultados if not x["aplica"]] if resultados else reglas
        if not pendientes:
            break
        r = F.analizar(libro["sheets"][nombre], nombre, libro.get("consolidado") if nombre == HOJA_BASE else None)["r"]
        medidas = evaluar(pendientes, r)
        resultados = [x for x in resultados if x["aplica"]] + medidas
        if any(x["aplica"] for x in medidas):
            mes = mes or str((r.get("contexto") or {}).get("mes_b") or "")
    if not any(x["aplica"] for x in resultados):
        salida.update(estado="alerta", resumen=t("Los datos se leyeron, pero ninguna de tus alertas aplica a este archivo: {motivo}",
                                                 motivo=resultados[0]["motivo"]))
        if mandar:
            A.anotar("alerta", "Los datos se leyeron, pero ninguna de tus alertas aplica a este archivo: {motivo}",
                     motivo=resultados[0]["motivo"])
        return salida
    casos = 0
    for canal in activos or ["correo"]:          # sin canales, se arma igual para poder verlo
        nov = novedades(resultados, (estado.get(canal) or {}).get("casos"), mes)
        casos = max(casos, nov["casos"])
        cuenta = nov["estado"]
        if nov["casos"]:
            info = leido["info"]
            msj = mensaje(nov, mes_txt(mes) if mes else "", str(libro.get("filename") or ""), info["modificado"],
                          cfg["avisos"]["detalle"], cfg["avisos"]["enlace"])
            salida["mensajes"][canal] = msj
            if not mandar or canal not in activos:
                continue
            try:
                enviar(canal, msj, cfg)
            except E.ErrorDeEnvio as e:
                salida["fallos"][canal] = str(e)
                A.anotar("mal", "No llegó el aviso por {canal}: {error}", canal=CANALES[canal], error=e)
                continue                         # no se da por avisado: se reintenta la próxima vez
            salida["enviados"].append(canal)
            A.anotar("alerta", "Se avisó por {canal}: {n} casos nuevos.", canal=CANALES[canal], n=nov["casos"])
            cuenta = {k: v for k, v in cuenta.items() if not v.get("resuelto")}
        if mandar and canal in activos:
            estado[canal] = {"casos": cuenta}
    if mandar:
        estado.pop("fallo", None)
        _guardar_estado(estado)
    salida["resumen"] = _resumen(casos, activos, salida, mandar)
    salida["estado"] = "mal" if salida["fallos"] else ("alerta" if casos else "bien")
    if mandar and not casos:
        A.anotar("bien", "Se revisaron las alertas: nada nuevo que avisar.")
    return salida


def _resumen(casos: int, activos: list, salida: dict, mandar: bool) -> str:
    if not casos:
        return t("Nada nuevo que avisar.")
    hay = tn(casos, "Hay {n} caso nuevo.", "Hay {n} casos nuevos.")
    if not activos:
        return hay + " " + t("Todavía no hay a dónde enviarlo: activa el correo, Teams o WhatsApp.")
    if not mandar:
        return hay + " " + t("No se envió nada: era una prueba.")
    partes = [hay]
    if salida["enviados"]:
        partes.append(t("Avisado por {canales}.", canales=", ".join(t(CANALES[c]) for c in salida["enviados"])))
    partes += [f"{t(CANALES[c])}: {e}" for c, e in salida["fallos"].items()]
    return " ".join(partes)


def _avisar_problema(problema: str, cfg: dict, activos: list, estado: dict, mandar: bool, salida: dict) -> dict:
    """Los datos no llegaron: se dice una vez. Callarlo se leería como «todo bien»."""
    salida.update(estado="mal", resumen=t("No se pudieron leer los datos: {error}", error=problema))
    msj = _vestir("⚠️ " + t("Los datos no se pudieron actualizar"),
                  [(t("No se revisaron las alertas de hoy. Revisa que el archivo esté en su carpeta y que no esté dañado o abierto."),
                    problema if cfg["avisos"]["detalle"] else "")], "",
                  t("Este aviso no se repite hasta que los datos vuelvan a leerse bien."),
                  t("Enviado automáticamente por {app}.", app=NOMBRE_APP), "")
    avisados = set(estado.get("fallo") or [])
    for canal in activos:
        if canal in avisados:
            continue
        salida["mensajes"][canal] = msj
        if not mandar:
            continue
        try:
            enviar(canal, msj, cfg)
        except E.ErrorDeEnvio as e:
            salida["fallos"][canal] = str(e)
            A.anotar("mal", "No llegó el aviso por {canal}: {error}", canal=CANALES[canal], error=e)
        else:
            avisados.add(canal)
            salida["enviados"].append(canal)
    if mandar:
        estado["fallo"] = sorted(avisados)
        _guardar_estado(estado)
    return salida
