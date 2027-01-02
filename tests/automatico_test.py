"""«⏰ Automático»: la carpeta que se abre sola y los avisos que llegan (core/automatico.py, core/avisos.py, ui/automatico.py).

Lo que cuida:
- El panel abre la carpeta sin que nadie suba nada y, cuando el archivo cambia, entra TODO lo nuevo: un filtro de periodo
  que cubría el archivo anterior no puede dejar por fuera justo los días que llegaron.
- Lo corregido y lo dejado fuera se repite sobre el archivo nuevo.
- Un archivo dañado o a medio sincronizar no reemplaza a la última lectura buena, y una carpeta a la que le falta un
  archivo no produce avisos falsos: se dice una sola vez que no se pudo leer.
- Un caso se avisa una vez al mes y por cada canal: si Teams falla, se reintenta Teams y no se repite el correo.
- Con «Incluir nombres y cifras» apagado no sale ningún nombre. Las claves no quedan en la configuración ni en los errores.
- Solo se configura desde el computador de la app; una visita no lee la carpeta.

Nada sale del computador: el correo, Teams y WhatsApp son servidores falsos en 127.0.0.1. Datos inventados.

PYTHONPATH=. python tests/automatico_test.py
"""
import json
import os
import sys
import tempfile
import threading
import time
import warnings
import xml.etree.ElementTree as ET
from contextlib import contextmanager
from email import message_from_bytes, policy
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

warnings.filterwarnings("ignore")
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
TMP = Path(tempfile.mkdtemp(prefix="automatico-"))
os.environ["ANALISTA_AUTOMATICO"] = str(TMP / "config")       # nunca las carpetas reales
os.environ["ANALISTA_INFORMES"] = str(TMP / "informes")

import core.version as _version
sys._analista_commit = _version.commit_actual() or ""

import pandas as pd
from streamlit.testing.v1 import AppTest

from core import automatico as A, avisos as AV, envios as E, fuentes as F, historial as H, tarea_windows as T
from core.idioma import en_idioma, fijar_idioma
from core.mis_alertas import nueva_regla

CARPETA = TMP / "SharePoint - Ventas"
CARPETA.mkdir()
META = 1000
_RELOJ = [time.time() - 86400]


def check(nombre, condicion):
    if not condicion:
        raise AssertionError(nombre)
    print("OK  ", nombre)


def _ventas(meses, bajos=("Ana Toro",), dias=(3, 10, 17, 24)):
    """Cada asesor vende el 110 % de su meta; los `bajos` del último mes, el 60 %."""
    filas = []
    for m in meses:
        for i, asesor in enumerate(["Ana Toro", "Luis Vega", "Sara Ruiz", "Iván Mora", "Nora Paz", "Joel Cano"]):
            parte = 0.6 if m == meses[-1] and asesor in bajos else 1.1
            for d in dias:
                filas.append({"Fecha": pd.Timestamp(f"{m}-{d:02d}"), "Región": "Norte" if i < 3 else "Sur", "Asesor": asesor,
                              "Ventas": round(META * parte / len(dias)), "Meta ventas": META, "Estado": "Anulada" if d == 99 else "Facturada"})
    return pd.DataFrame(filas)


def _guardar(nombre, df):
    """Cada versión queda con una hora distinta y «vieja»: recién guardado, el panel espera a que termine de copiarse."""
    ruta = CARPETA / nombre
    df.to_excel(ruta, index=False, sheet_name="Ventas")
    _hora(ruta)
    return ruta


def _hora(ruta):
    _RELOJ[0] += 600
    os.utime(ruta, (_RELOJ[0], _RELOJ[0]))


def _limpiar():
    for p in [*CARPETA.iterdir(), *A.carpeta().iterdir()]:
        p.unlink()


def _configurar(modo=F.RECIENTE, **avisos):
    cfg = A.config()
    cfg["fuente"] = {"activa": True, "ruta": str(CARPETA), "modo": modo}
    for k, v in avisos.items():
        cfg["avisos"][k] = {**cfg["avisos"][k], **v} if isinstance(v, dict) else v
    A.guardar_config(cfg)


def _reglas(*reglas):
    A.guardar_memoria(H.exportar_memoria({**H.memoria_vacia(), "alertas": list(reglas)}))


MESES = ["2026-08", "2026-09", "2026-10", "2026-11"]


# ── Leer ──────────────────────────────────────────────────────────────────
def lectura():
    _limpiar()
    check("sin configurar no hay fuente", not A.activo())
    _guardar("ventas_octubre.xlsx", _ventas(MESES[:3]))
    nuevo = _guardar("ventas_noviembre.xlsx", _ventas(MESES))
    (CARPETA / "~$ventas_noviembre.xlsx").write_bytes(b"bloqueo")
    check("acepta la ruta como la copia Windows, con comillas", F.archivos_usados(f'"{CARPETA}"') == [nuevo])
    check("«todos» toma los dos", len(F.archivos_usados(str(CARPETA), F.TODOS)) == 2)
    _configurar()
    veces, original = [], A._leer_archivos
    A._leer_archivos = lambda *a: veces.append(1) or original(*a)
    try:
        d = A.leer()
        check("lee el más nuevo", d["info"]["archivos"] == ["ventas_noviembre.xlsx"] and len(d["libro"]["sheets"][d["hoja"]]["processed"]) == 96)
        A.leer()
        check("si no cambió, sale de la última lectura sin volver al archivo", len(veces) == 1)
        _guardar("ventas_noviembre.xlsx", _ventas(MESES, dias=(3, 10, 17, 24, 27)))
        d = A.leer()
        check("si cambió, lo vuelve a leer", len(veces) == 2 and len(d["libro"]["sheets"]["Ventas"]["processed"]) == 120)
        buena = d["info"]["huella"]
        nuevo.write_bytes(b"a medio sincronizar")
        _hora(nuevo)
        d = A.leer()
        check("dañado: sigue la última buena y dice por qué",
              len(d["libro"]["sheets"]["Ventas"]["processed"]) == 120 and d["info"]["problema"] and d["info"]["huella"] == buena)
        for p in CARPETA.iterdir():
            p.unlink()
        check("carpeta vacía: también sigue la última buena", A.leer()["info"]["problema"])
    finally:
        A._leer_archivos = original
    cfg = A.config()
    cfg["fuente"]["ruta"] = str(TMP / "otra")
    A.guardar_config(cfg)
    try:
        A.leer()
        raise AssertionError("otra carpeta no puede mostrar los datos de la anterior")
    except FileNotFoundError:
        check("al cambiar de carpeta no se muestran los datos de la anterior", True)


def correcciones():
    _limpiar()
    df = _ventas(MESES)
    df.loc[0, "Asesor"] = "Ana Torro"
    df.loc[1, "Estado"] = "Anulada"
    _guardar("ventas.xlsx", df.rename(columns={"Región": "Rgion"}))
    _configurar()
    from core.receta import dar_paso, deshacer
    libro = A.leer()["libro"]
    item = libro["sheets"]["Ventas"]
    dar_paso(item, {"tipo": "ordenar", "nombres": {"Rgion": "Región"}, "valores": {"Asesor": {"Ana Torro": "Ana Toro"}}}, "Ventas", "ventas.xlsx")
    dar_paso(item, {"tipo": "papeles", "papeles": {"Estado": "Texto"}}, "Ventas", "")
    item["depuracion"] = {"columnas": [], "filas": [{"columna": "Estado", "valores": ["Anulada"]}]}
    A.guardar_decisiones(A.decisiones_de(libro, None, "Ventas"))
    df2 = pd.concat([df, _ventas(["2026-12"], bajos=())], ignore_index=True)
    _guardar("ventas.xlsx", df2.rename(columns={"Región": "Rgion"}))
    nuevo = A.leer()
    item = nuevo["libro"]["sheets"]["Ventas"]
    check("el archivo nuevo llega con el encabezado y el nombre corregidos",
          "Región" in item["processed"] and "Ana Torro" not in set(item["processed"]["Asesor"]) and len(item["processed"]) == len(df2))
    check("con el papel que se le dio a la columna", item["profile"]["schema"]["papeles_usuario"] == {"Estado": "Texto"})
    from core.depurar import aplicar
    usado, _ = aplicar(item["processed"], item["profile"]["schema"], item["depuracion"])
    check("y sin lo que se dejó fuera", len(usado) == len(df2) - 1)
    deshacer(item)
    check("«Volver a como lo leí» también olvida la receta", "receta" not in item and "Rgion" in item["processed"])
    _guardar("ventas.xlsx", df2.drop(columns="Región"))
    d = A.leer()
    check("si ya no viene esa columna, lo demás se aplica", "Ana Torro" not in set(d["libro"]["sheets"]["Ventas"]["processed"]["Asesor"]))


# ── Qué es nuevo ──────────────────────────────────────────────────────────
def _resultado(rid, *segmentos, aplica=True):
    return {"regla": {"id": rid}, "texto": f"regla {rid}", "aplica": aplica, "motivo": "",
            "disparos": [{"segmento": s, "valor": 0.5, "cifra": "50%"} for s in segmentos]}


def novedades():
    n = AV.novedades([_resultado("a", "Ana", "Luis")], None, "2026-11")
    check("la primera vez, todo es nuevo", n["casos"] == 2)
    n2 = AV.novedades([_resultado("a", "Ana", "Luis", "Sara")], n["estado"], "2026-11")
    check("después, solo lo que no se había avisado", [c["segmento"] for r in n2["reglas"] for c in r["casos"]] == ["Sara"])
    n3 = AV.novedades([_resultado("a", "Ana")], n2["estado"], "2026-11")
    check("lo que dejó de saltar no manda un aviso aparte, pero queda para el próximo",
          n3["casos"] == 0 and {v["segmento"] for v in n3["resueltos"]} == {"Luis", "Sara"})
    n4 = AV.novedades([_resultado("a", "Ana", "Luis")], n3["estado"], "2026-11")
    check("si vuelve a saltar, es nuevo otra vez", [c["segmento"] for r in n4["reglas"] for c in r["casos"]] == ["Luis"])
    n5 = AV.novedades([_resultado("a", "Ana")], n["estado"], "2026-12")
    check("al mes siguiente se vuelve a avisar y dice que ya venía", n5["reglas"][0]["casos"] == [{"segmento": "Ana", "cifra": "50%", "sigue": True}])
    n6 = AV.novedades([_resultado("a", aplica=False)], n["estado"], "2026-11")
    check("si hoy no se pudo medir, no se da por resuelto", not n6["resueltos"] and len(n6["estado"]) == 2)
    check("una regla quitada no cuenta como resuelta", not AV.novedades([], n["estado"], "2026-11")["resueltos"])


# ── Enviar ────────────────────────────────────────────────────────────────
class _Servidor:
    """Teams y Meta de mentira: guarda lo que llega y responde el código que se le diga."""

    def __init__(self):
        self.llego, self.codigo = [], 202
        fuera = self

        class H_(BaseHTTPRequestHandler):
            def do_POST(self):
                cuerpo = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                fuera.llego.append((self.path, dict(self.headers), cuerpo))
                respuesta = json.dumps({"error": {"message": f"rechazado http://127.0.0.1:{fuera.puerto}/canal?sig=SECRETO"}}).encode()
                self.send_response(fuera.codigo)
                self.send_header("Content-Length", str(len(respuesta)))
                self.end_headers()
                self.wfile.write(respuesta)

            def log_message(self, *a):
                pass

        self.http = HTTPServer(("127.0.0.1", 0), H_)
        self.puerto = self.http.server_port
        threading.Thread(target=self.http.serve_forever, daemon=True).start()


@contextmanager
def _claves(**valores):
    antes = {k: os.environ.get(k) for k in valores}
    os.environ.update(valores)
    try:
        yield
    finally:
        for k, v in antes.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)


def envio():
    from informe_programado_test import _SMTPFalso
    _limpiar()
    _guardar("ventas.xlsx", _ventas(MESES))
    web, correo = _Servidor(), _SMTPFalso()
    secreto = f"http://127.0.0.1:{web.puerto}/canal?sig=SECRETO"
    _configurar(correo={"activo": True, "para": "a@ejemplo.com; b@ejemplo.com", "remitente": "r@ejemplo.com", "servidor": "127.0.0.1",
                        "puerto": correo.puerto, "seguridad": "ninguna"},
                teams={"activo": True}, whatsapp={"activo": True, "telefono_id": "55", "para": "+57 300 123 4567", "plantilla": "aviso"})
    with _claves(ANALISTA_TEAMS_URL=secreto, ANALISTA_WHATSAPP_TOKEN="TOKEN-X", ANALISTA_WHATSAPP_API=f"http://127.0.0.1:{web.puerto}"):
        r = AV.correr()
        check("sin alertas no manda nada y lo dice", not web.llego and "no hay alertas" in r["resumen"])
        _reglas(nueva_regla("Asesor", "cumplimiento_mes", "<", 0.9))
        r = AV.correr(mandar=False)
        check("«sin enviar» arma el aviso y no manda nada", not web.llego and "Ana Toro (60,0%)" in r["mensajes"]["teams"]["texto"])
        web.codigo = 500
        r = AV.correr()
        check("el correo llega a los dos aunque los otros fallen", r["enviados"] == ["correo"] and len(correo.para) == 2)
        msj = message_from_bytes(correo.datos, policy=policy.default)
        check("con el caso, sin los que van bien y sin adjuntos", "Ana Toro" in msj.get_body(("html",)).get_content()
              and "Luis Vega" not in msj.as_string() and not list(msj.iter_attachments()))
        check("el error no repite la dirección secreta ni el token",
              "SECRETO" not in json.dumps([r["fallos"], A.registro()]) and "TOKEN-X" not in json.dumps([r["fallos"], A.registro()]))
        web.codigo, web.llego[:] = 202, []
        r = AV.correr()
        check("lo que falló se reintenta y el correo no se repite", r["enviados"] == ["teams", "whatsapp"])
        (ruta, _, teams), (ruta_wa, cabeceras, wa) = web.llego
        tarjeta = teams["attachments"][0]
        check("Teams recibe una tarjeta adaptable", ruta == "/canal?sig=SECRETO" and teams["type"] == "message"
              and tarjeta["contentType"] == "application/vnd.microsoft.card.adaptive" and "Ana Toro" in json.dumps(tarjeta, ensure_ascii=False))
        campo = wa["template"]["components"][0]["parameters"][0]["text"]
        check("WhatsApp recibe la plantilla con una sola línea", ruta_wa == "/55/messages" and wa["to"] == "573001234567"
              and cabeceras["Authorization"] == "Bearer TOKEN-X" and "\n" not in campo and "Ana Toro" in campo)
        web.llego[:] = []
        check("mañana, sin novedad, no llega nada", AV.correr()["enviados"] == [] and not web.llego)
        cfg = A.config()
        cfg["avisos"]["correo"]["activo"] = False          # el correo falso atiende una sola conexión
        A.guardar_config(cfg)
        _guardar("ventas.xlsx", _ventas(MESES, bajos=("Ana Toro", "Nora Paz")))
        AV.correr()
        texto = json.dumps(web.llego[0][2], ensure_ascii=False)
        check("cuando cae otra persona, llega solo ella", "Nora Paz" in texto and "Ana Toro" not in texto)

        cfg["avisos"]["detalle"] = False
        A.guardar_config(cfg)
        (A.carpeta() / "avisados.json").unlink()
        m = AV.correr(mandar=False)["mensajes"]["teams"]
        todo = json.dumps(m, ensure_ascii=False)
        check("sin nombres ni cifras: solo cuántos casos", "2 casos" in todo and not any(x in todo for x in ("Ana", "Nora", "60,0", "ventas.xlsx")))

        # Un archivo que no se pudo leer
        web.llego[:] = []
        (CARPETA / "ventas.xlsx").write_bytes(b"roto")
        _hora(CARPETA / "ventas.xlsx")
        r = AV.correr()
        check("si no se pudo leer, se dice y no se evalúa", r["estado"] == "mal" and "no se pudieron actualizar" in json.dumps(web.llego, ensure_ascii=False))
        web.llego[:] = []
        AV.correr()
        check("y no se repite cada vez", not web.llego)
    guardado = "".join(p.read_text(encoding="utf-8") for p in A.carpeta().glob("*.json"))
    check("ninguna clave queda en los archivos de la app", "SECRETO" not in guardado and "TOKEN-X" not in guardado)
    check("lo desconocido de la configuración no se guarda", "clave" not in A._mezclar(A.POR_DEFECTO, {"clave": 1}))


def carpeta_incompleta():
    """Ventas de cada mes en su archivo: si el de noviembre no se deja leer, el total sería bajo y todos saltarían."""
    _limpiar()
    for m in MESES:
        _guardar(f"ventas {m}.xlsx", _ventas([m], bajos=()))
    _configurar(F.TODOS)
    _reglas(nueva_regla("Asesor", "cumplimiento_mes", "<", 0.9), nueva_regla("Asesor", "dejo"))
    d = A.leer()
    check("une los cuatro meses", len(d["libro"]["sheets"][d["hoja"]]["processed"]) == 96 and len(d["libros"]) == 4)
    (CARPETA / "ventas 2026-11.xlsx").write_bytes(b"roto")
    _hora(CARPETA / "ventas 2026-11.xlsx")
    d = A.leer()
    check("si falta uno, sigue la base completa", len(d["libro"]["sheets"][d["hoja"]]["processed"]) == 96 and d["info"]["problema"])
    r = AV.correr(mandar=False)
    check("y no salta ninguna alerta falsa", r["estado"] == "mal" and not r["mensajes"])


def otra_hoja():
    """Alguien dejó el panel en la hoja de parámetros: las alertas se siguen midiendo en la de ventas."""
    _limpiar()
    ruta = CARPETA / "ventas.xlsx"
    with pd.ExcelWriter(ruta) as w:
        _ventas(MESES).to_excel(w, index=False, sheet_name="Ventas")
        pd.DataFrame({"Producto": [f"P{i}" for i in range(12)], "Precio": range(10, 22)}).to_excel(w, index=False, sheet_name="Precios")
    _hora(ruta)
    _configurar(teams={"activo": True})
    _reglas(nueva_regla("Asesor", "cumplimiento_mes", "<", 0.9))
    A.guardar_decisiones({"hojas": {}, "hoja": "Precios"})
    check("el panel vuelve a la hoja en que estaba", A.leer()["hoja"] == "Precios")
    r = AV.correr(mandar=False)
    check("y el aviso sale igual", "Ana Toro" in r["mensajes"]["teams"]["texto"] and "noviembre de 2026" in r["mensajes"]["teams"]["asunto"])
    _reglas(nueva_regla("Vendedor", "cumplimiento_mes", "<", 0.9))
    check("si ninguna alerta aplica, se dice: el silencio parecería «todo bien»", "ninguna de tus alertas aplica" in AV.correr(mandar=False)["resumen"])


def ingles():
    _limpiar()
    _guardar("sales.xlsx", _ventas(MESES).rename(columns={"Fecha": "Date", "Región": "Region", "Asesor": "Sales rep", "Ventas": "Sales",
                                                         "Meta ventas": "Sales goal", "Estado": "Status"}))
    _configurar(teams={"activo": True}, idioma="en")
    _reglas(nueva_regla("Sales rep", "cumplimiento_mes", "<", 0.9))
    m = AV.correr(mandar=False)["mensajes"]["teams"]
    check("el aviso sale en el idioma elegido", m["asunto"].startswith("🔔 1 new alert · November 2026") and "Ana Toro (60.0%)" in m["texto"]
          and "Sent automatically" in m["texto"] and "aviso" not in m["texto"] and "Datos" not in m["html"])


# ── La tarea de Windows y el comando ──────────────────────────────────────
def tarea():
    raiz = ET.fromstring(T.xml("07:30", "habiles", True).replace('<?xml version="1.0" encoding="UTF-16"?>', ""))
    ns = {"t": "http://schemas.microsoft.com/windows/2004/02/mit/task"}
    uno = lambda ruta: raiz.find(ruta, ns)
    check("de lunes a viernes, a la hora pedida y cada hora hasta las 7 p. m.", len(uno(".//t:DaysOfWeek")) == 5
          and uno(".//t:StartBoundary").text.endswith("T07:30:00") and uno(".//t:Duration").text == "PT12H")
    check("sin permisos de administrador y, si estaba apagado, al encender", uno(".//t:RunLevel").text == "LeastPrivilege"
          and uno(".//t:StartWhenAvailable").text == "true")
    check("corre la revisión con esta carpeta", "avisos_programados.py" in uno(".//t:Arguments").text and str(A.carpeta()) in uno(".//t:Arguments").text)
    pedidos, real = [], T._schtasks
    T._schtasks = lambda *a: pedidos.append(a) or type("R", (), {"returncode": 1, "stderr": "Acceso denegado", "stdout": ""})()
    try:
        T.crear("08:00")
        raise AssertionError("si Windows no deja, se dice")
    except ValueError as e:
        check("si Windows no deja, se dice por qué", "Acceso denegado" in str(e) and pedidos[0][:3] == ("/Create", "/F", "/TN"))
    finally:
        T._schtasks = real
    import importlib.util
    spec = importlib.util.spec_from_file_location("avisos_programados", T.PROGRAMA)
    prog = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prog)
    donde = os.getcwd()
    import logging
    try:
        check("el comando revisa sin enviar", prog.main(["--sin-enviar", "--carpeta", str(A.carpeta())]) == 0)
        cfg = A.config()
        cfg["fuente"]["activa"] = False
        A.guardar_config(cfg)
        check("sin carpeta configurada lo dice y no hace nada", prog.main([]) == 2)
    finally:
        os.chdir(donde)
        logging.disable(logging.NOTSET)


# ── El panel ──────────────────────────────────────────────────────────────
def _app(**estado):
    at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=150)
    for k, v in {"app_started": True, "analysis_mode": "completo", **estado}.items():
        at.session_state[k] = v
    return at


def _sano(at, donde):
    if at.exception:
        raise AssertionError(f"{donde}: {at.exception[0].value}\n{getattr(at.exception[0], 'stack_trace', '')}")


def _texto(at):
    return " ".join(str(x.value) for x in [*at.markdown, *at.caption, *at.success, *at.warning, *at.info, *at.error])


def _filas(at):
    return len(at.session_state["workbook"]["sheets"]["Ventas"]["processed"])


def quien_configura():
    """Con un servidor web delante, todos llegan como si fueran el propio computador: ahí la respuesta es no."""
    import streamlit as st
    import ui.automatico as UA
    from types import SimpleNamespace
    real = st.context
    try:
        for cabeceras, ip, puede in (({"Host": "localhost:8501"}, None, True), ({"Host": "192.168.1.20:8501"}, "192.168.1.35", False),
                                     ({"Host": "localhost:8501", "X-Forwarded-For": "10.0.0.8"}, None, False),
                                     ({"Host": "localhost:8501"}, "10.0.0.8", False)):
            st.context = SimpleNamespace(headers=cabeceras, ip_address=ip)
            check(f"configura desde {cabeceras['Host']} ({ip}): {puede}", UA.es_el_computador() is puede)
    finally:
        st.context = real


def panel():
    import ui.automatico as UA
    UA.es_el_computador = lambda: True          # AppTest no tiene una dirección de verdad
    fijar_idioma("es")
    _limpiar()
    _guardar("ventas.xlsx", _ventas(MESES))
    at = _app().run()
    _sano(at, "sin configurar")
    check("sin configurar, la pantalla vacía ofrece que se abra solo", any(x.key == "auto_ruta_ini" for x in at.text_input))
    at.text_input(key="auto_ruta_ini").set_value(f'"{CARPETA}"').run()
    check("dice qué encontró antes de aceptarlo", any("ventas.xlsx" in str(x.value) for x in at.success))
    at.session_state["analista_memoria"] = {**H.memoria_vacia(), "alertas": [nueva_regla("Asesor", "cumplimiento_mes", "<", 0.9)]}
    at.button(key="auto_activar_ini").click().run()
    _sano(at, "al activar")
    check("al aceptar, el panel se abre", _filas(at) == 96 and at.session_state["workbook"]["automatico"])
    check("la alerta que había en la sesión pasa al computador", len(AV.reglas_guardadas()) == 1)

    at = _app().run()
    _sano(at, "al volver")
    check("al día siguiente se abre sin tocar nada", _filas(at) == 96 and any(b.key == "auto_ahora" for b in at.button))
    regla = at.session_state["filters"]["__date__"]
    at.session_state["nav_vista"] = "🧮 Datos"
    at.multiselect(key=next(m.key for m in at.multiselect if "Asesor" in m.key)).set_value(["Ana Toro"]).run()
    _guardar("ventas.xlsx", _ventas([*MESES, "2026-12"]))
    at.run()
    _sano(at, "al cambiar el archivo")
    check("cuando el archivo cambia, el panel se pone al día solo", _filas(at) == 120)
    check("entra el mes nuevo: el periodo que cubría todo lo sigue cubriendo todo",
          regla["end"].month == 11 and at.session_state["filters"]["__date__"]["end"].month == 12)
    check("el filtro por persona se conserva", at.session_state["filters"]["Asesor"]["value"] == ["Ana Toro"])

    from core.receta import dar_paso
    libro = at.session_state["workbook"]
    dar_paso(libro["sheets"]["Ventas"], {"tipo": "papeles", "papeles": {"Estado": "No usar"}}, "Ventas", "")
    at.run()
    check("lo que se corrige en el panel queda guardado", A.decisiones()["hojas"]["Ventas"]["receta"][0]["papeles"] == {"Estado": "No usar"})
    check("y se repite en una sesión nueva",
          _app().run().session_state["workbook"]["sheets"]["Ventas"]["profile"]["schema"]["papeles_usuario"] == {"Estado": "No usar"})

    at.session_state["nav_vista"] = "⏰ Automático"
    at.run()
    _sano(at, "la pantalla")
    texto = _texto(at)
    check("la pantalla muestra cómo llegaría, con las alertas propias", "Ana Toro (60,0%)" in texto and "con tus alertas" in texto)
    at.text_input(key="auto_co_para").set_value("a@ejemplo.com")
    at.text_input(key="auto_co_remitente").set_value("r@ejemplo.com")
    at.button(key="auto_guardar_correo").click().run()
    check("guarda el canal", A.config()["avisos"]["correo"]["para"] == "a@ejemplo.com")
    guardados, E_guardar = [], E.guardar_secreto
    if E.se_puede_guardar_secreto():
        E.guardar_secreto = lambda n, v: guardados.append((n, v))
        try:
            at.text_input(key="auto_clave_correo").set_value("mi-clave")
            at.button(key="auto_guardar_clave_correo").click().run()
        finally:
            E.guardar_secreto = E_guardar
        _sano(at, "al guardar la clave")
        check("la clave va a las variables del usuario y no queda escrita", guardados == [(E.CLAVE_CORREO, "mi-clave")]
              and not at.text_input(key="auto_clave_correo").value and "mi-clave" not in (A.carpeta() / "automatico.json").read_text(encoding="utf-8"))

    # Desde otro computador de la red: ve los datos, no configura.
    real = UA.es_el_computador
    UA.es_el_computador = lambda: False
    try:
        otro = _app(nav_vista="⏰ Automático").run()
        _sano(otro, "desde la red")
        check("desde otro computador se ven los datos pero no se configura", _filas(otro) == 120
              and not any(str(x.key).startswith("auto_") for x in otro.text_input))
    finally:
        UA.es_el_computador = real

    # Una visita no lee la carpeta.
    from core import db_engine
    import ui.visita as V
    configurada = db_engine.is_configured
    db_engine.is_configured = lambda: True
    leidas, leer = [], A.leer
    A.leer = lambda *a, **k: leidas.append(1) or leer(*a, **k)
    try:
        v = _app(visita=True).run()
        _sano(v, "visita")
        check("una visita no abre la carpeta", not leidas and not v.session_state["workbook"])
    finally:
        db_engine.is_configured, A.leer = configurada, leer

    at = _app()
    (CARPETA / "ventas.xlsx").unlink()
    (A.carpeta() / "lectura.informe").unlink()
    at.run()
    _sano(at, "sin archivo")
    check("si no hay nada que mostrar, lo dice y deja reintentar", any(b.key == "auto_reintentar" for b in at.button))


def pantalla_en_ingles():
    from idioma_lecturas_test import _espanol
    import ui.automatico as UA
    UA.es_el_computador = lambda: True
    _limpiar()
    _guardar("sales.xlsx", _ventas(MESES).rename(columns={"Fecha": "Date", "Región": "Region", "Asesor": "Sales rep", "Ventas": "Sales",
                                                         "Meta ventas": "Sales goal", "Estado": "Status"}))
    _configurar(idioma="en")
    _reglas(nueva_regla("Sales rep", "cumplimiento_mes", "<", 0.9))
    fijar_idioma("en")
    try:
        at = _app(nav_vista="⏰ Automático")
        at.query_params["lang"] = "en"
        at.run()
        _sano(at, "en inglés")
        textos = [str(x.value) for x in [*at.markdown, *at.caption, *at.info]] + [x.label for x in [*at.button, *at.text_input, *at.toggle, *at.selectbox]]
        pendientes = _espanol(textos, ["Ana Toro", "Luis Vega", "Sara Ruiz", "Iván Mora", "Nora Paz", "Joel Cano", "Norte", "Sur", "Facturada",
                                       str(CARPETA), "ANALISTA_SMTP_CLAVE", "ANALISTA_TEAMS_URL", "ANALISTA_WHATSAPP_TOKEN", "Ventas", "Español", "gerencia@empresa.com",
                                       "Meta"])          # la empresa dueña de WhatsApp
        check(f"la pantalla en inglés no deja español {pendientes}", not pendientes)
        check("y dice lo mismo", any("This is how it would arrive" in x for x in textos))
    finally:
        fijar_idioma("es")


PARTES = (lectura, correcciones, novedades, envio, carpeta_incompleta, otra_hoja, ingles, tarea, quien_configura, panel, pantalla_en_ingles)


def main():
    """Sin argumentos, todo; con nombres de partes (`python tests/automatico_test.py panel`), solo esas."""
    for parte in PARTES:
        if not sys.argv[1:] or parte.__name__ in sys.argv[1:]:
            parte()
    print("\nAutomático: todo OK.")


if __name__ == "__main__":
    main()
