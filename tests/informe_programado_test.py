"""PowerPoint del comité e informe automático por correo.

Lo que se protege:
- La presentación se arma con las láminas que el archivo permite, con las cifras del análisis
  (las ventas del mes = suma a mano) y gráficos NATIVOS (editables), no imágenes.
- Las barras negativas no salen huecas: cada barra con color propio lleva invertIfNegative=0.
- Sin fechas no se inventa nada: solo la portada y un aviso.
- `herramientas/informe_programado.py`: de una CARPETA toma el archivo más reciente (lo que pasa
  con SharePoint/OneDrive sincronizado), ignora los «~$…» que deja Excel abierto, arma Excel y
  PowerPoint, guarda la foto del mes en la memoria y, con --sin-enviar, deja el correo como .eml.
- El envío de verdad por SMTP (contra un servidor falso local) llega con sus tres adjuntos: el Excel,
  el PowerPoint y el Excel «Cómo vamos» (el mes contra la meta y lo esperado a hoy).
- La clave del correo nunca se lee del archivo de configuración: sin la variable de entorno, falla
  con un mensaje que dice cuál falta.
- `origen = sql` lee de una base de datos (SQLite aquí; Postgres/SQL Server igual por SQLAlchemy).

PYTHONPATH=. python tests/informe_programado_test.py
"""
import email
import importlib.util
import io
import json
import logging
import os
import socket
import sqlite3
import tempfile
import threading
import time
import warnings
from email import policy
from pathlib import Path

import pandas as pd
from pptx import Presentation

from core.dashboard_engine import build_dashboard
from core.profile import profile_sheet
from ui.report_pptx import build_pptx_report

warnings.filterwarnings("ignore")
logging.disable(logging.WARNING)
RAIZ = Path(__file__).resolve().parent.parent


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print("OK  ", label)


def _historias() -> pd.DataFrame:
    spec = importlib.util.spec_from_file_location("profundo_test", Path(__file__).with_name("profundo_test.py"))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo._base_con_historias()


def _herramienta():
    spec = importlib.util.spec_from_file_location("informe_programado", RAIZ / "herramientas" / "informe_programado.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _textos(prs) -> list[str]:
    return [" ".join(sh.text_frame.text for sh in s.shapes if sh.has_text_frame) for s in prs.slides]


def presentacion(base: pd.DataFrame):
    item = profile_sheet(base, {"sheet_name": "Ventas", "workbook_name": "historias.xlsx"})
    df, profile = item["processed"], item["profile"]
    prs = Presentation(io.BytesIO(build_pptx_report(df, profile["schema"], build_dashboard(df, profile),
                                                    "historias.xlsx", "Ventas")))
    textos = _textos(prs)
    print("    ", [t[:40] for t in textos])
    check("la presentación trae portada, cifras, tendencia, hallazgos, cada uno, movimientos, mezcla y proyección",
          len(prs.slides) >= 8 and "Informe de ventas" in textos[0])
    oct26 = df["Fecha"].dt.to_period("M") == pd.Period("2026-10", "M")
    total = float(df.loc[oct26, "Ventas"].sum())
    esperado = f"{total / 1e6:.1f} M".replace(".", ",") if total < 1e9 else f"{total / 1e9:.1f} mil M".replace(".", ",")
    cifras_clave = next(t for t in textos if "CIFRAS CLAVE" in t)
    check(f"las ventas del mes en la lámina de cifras clave = suma a mano ({esperado})", esperado in cifras_clave)
    check("abre con el resumen ejecutivo (los puntos del Inicio de la app)", "RESUMEN EJECUTIVO" in textos[1])
    check("«Pedro Pérez dejó de registrar» está en la lámina de movimientos",
          any("Dejaron de registrar" in t and "Pedro Pérez" in t for t in textos))
    graficos = [sh for s in prs.slides for sh in s.shapes if sh.has_chart]
    check("los gráficos son nativos de PowerPoint (editables)", len(graficos) >= 4)
    from pptx.oxml.ns import qn
    dpts = [d for g in graficos for b in g.chart._chartSpace.iter(qn("c:barChart")) for d in b.iter(qn("c:dPt"))]
    check("cada barra con color propio lleva invertIfNegative=0 (si no, las negativas salen huecas)",
          dpts and all(d.find(qn("c:invertIfNegative")) is not None
                       and d.find(qn("c:invertIfNegative")).get("val") == "0" for d in dpts))

    sin_fecha = profile_sheet(pd.DataFrame({"Ciudad": ["Cali", "Pasto"] * 20, "Ventas": range(40)}),
                              {"sheet_name": "S", "workbook_name": "s.xlsx"})
    prs2 = Presentation(io.BytesIO(build_pptx_report(sin_fecha["processed"], sin_fecha["profile"]["schema"],
                                                     build_dashboard(sin_fecha["processed"], sin_fecha["profile"]), "s.xlsx", "S")))
    check("sin fechas: solo portada y un aviso, nada inventado", len(prs2.slides) <= 3)


class _SMTPFalso:
    """Servidor de correo mínimo en 127.0.0.1: guarda lo que le llega."""

    def __init__(self):
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(1)
        self.puerto = self.sock.getsockname()[1]
        self.datos, self.para = b"", []
        threading.Thread(target=self._atender, daemon=True).start()

    def _atender(self):
        c, _ = self.sock.accept()
        f = c.makefile("rb")
        c.sendall(b"220 falso\r\n")
        while True:
            linea = f.readline()
            if not linea:
                break
            cmd = linea.strip().upper()
            if cmd.startswith(b"RCPT"):
                self.para.append(linea.decode().strip())
                c.sendall(b"250 ok\r\n")
            elif cmd == b"DATA":
                c.sendall(b"354 termine con .\r\n")
                partes = []
                while True:
                    l = f.readline()
                    if l in (b".\r\n", b".\n", b""):
                        break
                    partes.append(l[1:] if l.startswith(b"..") else l)
                self.datos = b"".join(partes)
                c.sendall(b"250 ok\r\n")
            elif cmd.startswith(b"QUIT"):
                c.sendall(b"221 chao\r\n")
                break
            else:
                c.sendall(b"250 falso\r\n")
        c.close()


def _ini(carpeta: Path, **valores) -> Path:
    lineas = ["[informe]"] + [f"{k} = {v}" for k, v in valores.items()]
    ruta = carpeta / f"config_{len(list(carpeta.glob('config_*')))}.ini"
    ruta.write_text("\n".join(lineas), encoding="utf-8")
    return ruta


def herramienta(base: pd.DataFrame):
    prog = _herramienta()
    logging.disable(logging.NOTSET)       # el registro de la herramienta es parte de lo que se prueba
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        origen = t / "SharePoint Ventas"
        origen.mkdir()
        viejo = origen / "ventas_septiembre.xlsx"
        base[base["Fecha"] < "2026-10-01"].to_excel(viejo, index=False, sheet_name="Ventas")
        nuevo = origen / "ventas_octubre.xlsx"
        base.to_excel(nuevo, index=False, sheet_name="Ventas")
        os.utime(viejo, (time.time() - 3600, time.time() - 3600))
        (origen / "~$ventas_octubre.xlsx").write_bytes(b"bloqueo de Excel")
        check("de una carpeta toma el más reciente e ignora «~$…»", prog.archivo_mas_reciente(origen) == nuevo)

        memoria = t / "memoria_analista.json"
        memoria.write_text(json.dumps({"tipo": "memoria", "fotos": [], "alertas": [
            {"id": "a1", "dimension": "Asesor", "indicador": "dejo", "operador": "<", "umbral": None, "activa": True}]}),
            encoding="utf-8")
        salida = t / "enviados"
        cfg = _ini(t, origen=origen, memoria=memoria, salida=salida, para="gerencia@ejemplo.com",
                   remitente="analitica@ejemplo.com", smtp_servidor="127.0.0.1")
        check("--sin-enviar termina bien", prog.main(["--config", str(cfg), "--sin-enviar"]) == 0)
        emls = list(salida.glob("*.eml"))
        check("deja el correo como .eml", len(emls) == 1)
        msg = email.message_from_bytes(emls[0].read_bytes(), policy=policy.default)
        adjuntos = [p.get_filename() for p in msg.walk() if p.get_content_disposition() == "attachment"]
        check("con el Excel y el PowerPoint adjuntos", any(a.endswith(".xlsx") for a in adjuntos)
              and any(a.endswith(".pptx") for a in adjuntos))
        cuerpo = msg.get_body(("html",)).get_content()
        check("el asunto avisa la alerta y el cuerpo dice quién", msg["Subject"].startswith("🔔 1 alerta")
              and "Pedro Pérez" in cuerpo)
        check("dice qué cambió frente al mes pasado", "Frente al informe de septiembre de 2026" in cuerpo)
        guardada = json.loads(memoria.read_text(encoding="utf-8"))
        check("guarda la foto de octubre en la memoria (y conserva la alerta)",
              [f["mes"] for f in guardada["fotos"]] == ["2026-10"] and len(guardada["alertas"]) == 1)
        check("deja un registro de lo que hizo", "Sin enviar" in (salida / "informe_programado.log").read_text(encoding="utf-8"))

        # Envío de verdad, contra un servidor falso.
        servidor = _SMTPFalso()
        cfg2 = _ini(t, origen=nuevo, salida=salida, para="a@ejemplo.com; b@ejemplo.com", remitente="analitica@ejemplo.com",
                    smtp_servidor="127.0.0.1", smtp_puerto=servidor.puerto, seguridad="ninguna", guardar_archivos="false")
        check("el envío por SMTP termina bien", prog.main(["--config", str(cfg2)]) == 0)
        llegado = email.message_from_bytes(servidor.datos, policy=policy.default)
        check("llega a los dos destinatarios", len(servidor.para) == 2)
        nombres = [p.get_filename() for p in llegado.walk() if p.get_content_disposition() == "attachment"]
        check("con sus tres adjuntos (Excel, PowerPoint y «Cómo vamos»)",
              len(nombres) == 3 and any(n.startswith("Como_vamos_") for n in nombres))

        os.environ.pop("ANALISTA_SMTP_CLAVE", None)
        cfg3 = _ini(t, origen=nuevo, salida=salida, para="a@ejemplo.com", smtp_servidor="127.0.0.1",
                    smtp_puerto=_SMTPFalso().puerto, seguridad="ninguna", smtp_usuario="analitica@ejemplo.com",
                    guardar_archivos="false")
        check("sin la clave en la variable de entorno, no envía", prog.main(["--config", str(cfg3)]) == 1)
        check("y el registro dice cuál variable falta",
              "ANALISTA_SMTP_CLAVE" in (salida / "informe_programado.log").read_text(encoding="utf-8"))

        # Desde una base de datos.
        bd = t / "ventas.db"
        con = sqlite3.connect(bd)
        base.to_sql("ventas", con, index=False)
        con.close()
        cfg4 = _ini(t, origen="sql", url_base=f"sqlite:///{bd.as_posix()}", consulta="SELECT * FROM ventas",
                    nombre="Ventas (base)", salida=salida, para="a@ejemplo.com", smtp_servidor="127.0.0.1")
        antes = set(salida.glob("*.eml"))
        check("desde una base de datos (origen = sql) también", prog.main(["--config", str(cfg4), "--sin-enviar"]) == 0)
        nuevo_eml = (set(salida.glob("*.eml")) - antes) or set(salida.glob("*.eml"))
        cuerpo = email.message_from_bytes(max(nuevo_eml, key=lambda p: p.stat().st_mtime).read_bytes(),
                                          policy=policy.default).get_body(("html",)).get_content()
        check("y lee las fechas de la base (informe de octubre de 2026)", "octubre de 2026" in cuerpo)


def main():
    base = _historias()
    presentacion(base)
    herramienta(base)
    print("\nPowerPoint e informe automático: todo OK.")


if __name__ == "__main__":
    main()
