"""Informe automático: arma el análisis del mes y lo manda por correo, sin abrir la app.

Pensado para correr solo cada lunes (o cuando se quiera) con el Programador de tareas de Windows
o con cron, en el PC de la persona del área o en un servidor. No necesita el alojamiento propio
de la app: lee los datos de donde estén y envía el correo con el servidor de correo de la empresa.

De dónde lee (lo que se ponga en `origen`):
  - un archivo .xlsx/.xls/.xlsb/.csv;
  - una CARPETA: toma el archivo más reciente. Sirve para SharePoint o OneDrive sincronizado en el
    PC (la carpeta «Documentos compartidos» que el Explorador de Windows ya muestra);
  - una CARPETA con `todos_los_archivos = true`: lee TODOS los archivos (las ventas de cada mes, la
    estructura, las metas…), los reconoce y los une en una base (core/consolidar.py), y adjunta
    además el Excel «Cómo vamos» (core/como_vamos.py: el mes contra la meta y lo esperado a hoy);
  - una base de datos: `origen = sql` con `url_base` (SQLAlchemy: postgresql://, mssql+pyodbc://,
    mysql+pymysql://, sqlite:///…) y `consulta` (el SELECT que trae la tabla).

Qué hace: el mismo análisis de la app (core/profundo), compara con el mes anterior (core/historial,
con la memoria si se indica `memoria`), evalúa las alertas del área guardadas en esa memoria
(core/mis_alertas), arma el Excel y el PowerPoint, guarda la foto del mes en la memoria y envía un
correo con el resumen y los dos archivos adjuntos. Con `--sin-enviar` deja el correo como .eml en
la carpeta de salida (para probar sin mandar nada).

Uso:
    python herramientas/informe_programado.py --config herramientas/informe_programado.ini
    python herramientas/informe_programado.py --config mi.ini --sin-enviar
    python herramientas/informe_programado.py --config mi.ini --idioma en

El idioma del Excel, la presentación y el correo se elige con `idioma = es | en` en la configuración
o con `--idioma` (manda lo que se escriba en la línea de comandos). Sin nada, español.

La clave del correo NO va en el archivo de configuración: se lee de la variable de entorno que
diga `variable_clave` (por defecto ANALISTA_SMTP_CLAVE).
"""
from __future__ import annotations

import argparse
import configparser
import html
import io
import logging
import os
import smtplib
import ssl
import sys
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from core.marca import NOMBRE_APP  # noqa: E402
from core.idioma import en_idioma, fecha_larga, idioma as idioma_activo, t as traducir, tn  # noqa: E402

EXTENSIONES = {".xlsx", ".xlsm", ".xls", ".xlsb", ".csv"}
log = logging.getLogger("informe_programado")


class _Archivo(io.BytesIO):
    """Lo que core/loader espera de un archivo subido: bytes con nombre y tamaño."""

    def __init__(self, ruta: Path):
        super().__init__(ruta.read_bytes())
        self.name = ruta.name
        self.size = ruta.stat().st_size


# ── Origen de los datos ───────────────────────────────────────────────────
def archivo_mas_reciente(carpeta: Path) -> Path:
    candidatos = [p for p in carpeta.iterdir() if p.is_file() and p.suffix.lower() in EXTENSIONES
                  and not p.name.startswith("~$")]          # «~$Ventas.xlsx» = Excel lo tiene abierto
    if not candidatos:
        raise FileNotFoundError(f"La carpeta {carpeta} no tiene archivos de Excel o CSV.")  # idioma: no
    return max(candidatos, key=lambda p: p.stat().st_mtime)


def _hoja_principal(libro: dict, hoja: str | None) -> tuple[str, dict]:
    hojas = {n: it for n, it in (libro.get("sheets") or {}).items()
             if isinstance(it, dict) and it.get("processed") is not None and len(it["processed"])}
    if not hojas:
        raise ValueError("El archivo no tiene hojas con datos.")  # idioma: no
    if hoja:
        if hoja not in hojas:
            raise ValueError(f"No existe la hoja «{hoja}». Hojas: {', '.join(hojas)}")
        return hoja, hojas[hoja]
    # La hoja con fechas y más filas: la base de movimientos, no una tabla de parámetros.
    con_fecha = {n: it for n, it in hojas.items() if (it["profile"]["schema"].get("dates"))}
    elegibles = con_fecha or hojas
    nombre = max(elegibles, key=lambda n: len(elegibles[n]["processed"]))
    return nombre, elegibles[nombre]


def todos_los_archivos(carpeta: Path) -> list[Path]:
    rutas = sorted(p for p in carpeta.iterdir() if p.is_file() and p.suffix.lower() in EXTENSIONES
                   and not p.name.startswith("~$"))
    if not rutas:
        raise FileNotFoundError(f"La carpeta {carpeta} no tiene archivos de Excel o CSV.")  # idioma: no
    return rutas


def leer_carpeta_unida(carpeta: Path) -> tuple[str, str, dict, dict]:
    """Todos los archivos de la carpeta, unidos: (nombre, hoja, item de la base, resultado de la unión)."""
    from core.consolidar import HOJA_BASE, consolidar, libro_consolidado
    from core.loader import load_workbook
    libros = []
    for ruta in todos_los_archivos(carpeta):
        try:
            libros.append(load_workbook(_Archivo(ruta)))
        except Exception as e:                    # un archivo dañado no detiene a los demás
            log.warning("No se pudo leer «%s»: %s", ruta.name, e)
    if not libros:
        raise ValueError(f"No se pudo leer ningún archivo de {carpeta}.")  # idioma: no
    res = consolidar(libros)
    libro = libro_consolidado(res)
    return libro["filename"], HOJA_BASE, libro["sheets"][HOJA_BASE], res


def leer_origen(cfg: configparser.SectionProxy) -> tuple[str, str, dict]:
    """(nombre del archivo, hoja, item con processed/profile)."""
    from core.loader import load_workbook
    from core.profile import profile_sheet
    origen = cfg.get("origen", "").strip()
    if not origen:
        raise ValueError("Falta `origen` en la configuración.")  # idioma: no
    if origen.lower() == "sql":
        import pandas as pd
        from sqlalchemy import create_engine
        url, consulta = cfg.get("url_base", "").strip(), cfg.get("consulta", "").strip()
        if not url or not consulta:
            raise ValueError("Con `origen = sql` hacen falta `url_base` y `consulta`.")
        motor = create_engine(url)
        try:
            df = pd.read_sql(consulta, motor)
        finally:
            motor.dispose()           # sin esto la conexión queda abierta (y en Windows bloquea el archivo)
        nombre = cfg.get("nombre", "Base de datos")
        item = profile_sheet(df, context={"sheet_name": nombre, "workbook_name": nombre})
        return nombre, nombre, item
    ruta = Path(os.path.expandvars(os.path.expanduser(origen)))
    if ruta.is_dir():
        ruta = archivo_mas_reciente(ruta)
    if not ruta.exists():
        raise FileNotFoundError(f"No existe {ruta}")
    libro = load_workbook(_Archivo(ruta))
    hoja, item = _hoja_principal(libro, cfg.get("hoja", "").strip() or None)
    return ruta.name, hoja, item


# ── El informe ────────────────────────────────────────────────────────────
def armar(nombre: str, hoja: str, item: dict, ruta_memoria: Path | None, res: dict | None = None) -> dict:
    from core import historial as H
    from core.dashboard_engine import build_dashboard
    from core.mis_alertas import evaluar
    from core.profundo import analisis_profundo
    from ui.report_excel import build_excel_report, nombre_archivo as nombre_excel
    from ui.report_pptx import build_pptx_report, nombre_archivo as nombre_pptx

    from core.contexto import metas_externas
    from core.consolidar import HOJA_BASE
    df, profile = item["processed"], item["profile"]
    # Un último mes proyectado no se suma como cerrado, igual que en la app.
    from core.depurar import aplicar
    from core.mes_sin_cerrar import revisar
    revisar({"sheets": {hoja: item}})
    df, schema = aplicar(df, profile["schema"], item.get("depuracion"))
    profile = {**profile, "schema": schema}
    # Las metas de un archivo aparte, igual que en la app (core/contexto): cada uno contra su meta.
    externas = metas_externas({"consolidado": res} if res else None, HOJA_BASE if res else hoja)
    if externas:
        schema = {**schema, "metas_externas": externas}
        profile = {**profile, "schema": schema}
    dashboard = build_dashboard(df, profile)
    r = analisis_profundo(df, schema, metrica=dashboard.get("primary_metric"), dashboard=dashboard)
    mem = H.memoria_vacia()
    if ruta_memoria and ruta_memoria.exists():
        mem = H.leer_memoria(ruta_memoria.read_bytes())
    fotos = H.juntar(H.fotos_desde_datos(df, schema, r, 2, nombre, hoja), mem)
    comparacion = H.comparar(fotos)
    alertas = evaluar([a for a in mem.get("alertas") or [] if a.get("activa", True)], r)
    alcance = traducir("Hoja completa")
    # Con varios archivos unidos, las metas del archivo de metas se cruzan en «Por grupos».
    excel = build_excel_report(df, schema, dashboard, nombre, hoja, alcance,
                               workbook={"consolidado": res} if res else None)
    pptx = build_pptx_report(df, schema, dashboard, nombre, hoja, alcance, alertas, comparacion,
                             workbook={"consolidado": res} if res else None)
    if ruta_memoria and fotos:
        ruta_memoria.parent.mkdir(parents=True, exist_ok=True)
        ruta_memoria.write_bytes(H.exportar_memoria(H.guardar_foto(mem, fotos[0])))
    salida = {"r": r, "comparacion": comparacion, "alertas": alertas, "excel": excel, "pptx": pptx,
              "nombre_excel": nombre_excel(hoja), "nombre_pptx": nombre_pptx(hoja), "archivo": nombre, "hoja": hoja}
    salida.update(_como_vamos(df, schema, dashboard, nombre, res))
    return salida


def _como_vamos(df, schema, dashboard, nombre: str, res: dict | None) -> dict:
    """El informe del día (mes contra meta y lo esperado a hoy), si hay fechas."""
    from core import como_vamos as CV
    from core.consolidar import metas_para
    from core.explorador import columna_fecha
    from core.performance import columna_meta
    from ui.report_como_vamos import build_como_vamos_excel
    fecha = columna_fecha(df, schema)
    metrica = dashboard.get("primary_metric")
    if not fecha or not metrica or metrica not in df.columns:
        return {}
    metas = None
    if res:
        metas, _ = metas_para(res, metrica)
    if metas is None:
        meta_col = columna_meta(df, schema, metrica)
        if meta_col:
            dims = [c for c in df.columns if c in set(schema.get("categorical", [])) | set(schema.get("ids", []))]
            metas, _ = CV.metas_de_tabla(df, fecha, meta_col, dims)
    dim = CV.dimension_sugerida(df, schema, metas)
    if res and dim:
        declaradas = metas_para(res, metrica, dim)[0]
        if declaradas is not None:
            metas = declaradas
    cv = CV.como_vamos(df, fecha, metrica, metas, dim)
    if cv is None:
        return {}
    tm = CV.tablero_metas(df, fecha, metrica, metas, dim) if metas is not None else None
    excel = build_como_vamos_excel(cv, tm, str(metrica), nombre, res)
    return {"como_vamos": cv, "excel_como_vamos": excel,
            "nombre_como_vamos": traducir("Como_vamos_{fecha}.xlsx", fecha=f"{cv['corte']['fecha']:%Y-%m-%d}")}


def cuerpo_html(inf: dict) -> tuple[str, str]:
    """(asunto sugerido, HTML del correo). Corto: lo importante arriba, el detalle va adjunto."""
    from core import historial as H
    from ui.report_pptx import cifra
    r = inf["r"]
    ctx = r.get("contexto") or {}
    mes = H.mes_txt(str(ctx["mes_b"])) if ctx.get("mes_b") is not None else ""
    principal = next((t for t in r.get("tablero") or [] if t.get("columna") == r.get("metrica")), None)
    e = html.escape
    ahora = datetime.now()
    generado = f"{ahora:%d/%m/%Y %H:%M}" if idioma_activo() == "es" else f"{fecha_larga(ahora)}, {ahora:%H:%M}"
    tema = principal["metrica"].lower() if principal and idioma_activo() == "es" else (
        principal["metrica"] if principal else inf["hoja"])
    titulo = traducir("Informe de {tema}", tema=tema) + (f" · {mes}" if mes else "")
    partes = ['<div style="font-family:Segoe UI,Arial,sans-serif;color:#131826;max-width:720px">',
              f'<h2 style="margin:0 0 4px">{e(titulo)}</h2>',
              '<p style="color:#5B6473;margin:0 0 14px">'
              + e(traducir("{archivo} · hoja «{hoja}» · generado el {fecha}", archivo=inf["archivo"], hoja=inf["hoja"],
                           fecha=generado)) + "</p>"]
    asunto = traducir("Informe {tema} · {mes}", tema=tema, mes=mes).strip(" ·")
    cv = inf.get("como_vamos")
    if cv and cv["corte"]["parcial"]:
        partes.append('<h3 style="margin:14px 0 6px">📍 ' + traducir("Cómo vamos") + "</h3><ul>")
        for f in cv["frases"][:4]:
            trozos = e(f).split("**")
            partes.append("<li>" + "".join(f"<b>{t}</b>" if i % 2 else t for i, t in enumerate(trozos)) + "</li>")
        partes.append("</ul>")
    if principal:
        cifras = [traducir("<b>{valor}</b> en el mes", valor=e(cifra(principal.get("mes"))))]
        for k, txt in (("vs_mes_anterior", traducir("vs mes anterior")), ("vs_anio_pasado", traducir("vs año pasado"))):
            if principal.get(k) is not None:
                cifras.append(f"<b>{e(cifra(principal[k], pct=True, signo=True))}</b> {txt}")
        if principal.get("cumplimiento_mes") is not None:
            cifras.append(traducir("<b>{pct}</b> de la meta", pct=e(cifra(principal["cumplimiento_mes"], pct=True))))
        partes.append(f'<p style="font-size:15px">{" · ".join(cifras)}</p>')
    disparadas = [x for x in inf["alertas"] if x["disparos"]]
    if disparadas:
        partes.append('<h3 style="margin:18px 0 6px">🔔 ' + traducir("Alertas del área") + "</h3><ul>")
        for x in disparadas:
            casos = ", ".join(e(d["segmento"]) + (f" ({e(d['cifra'])})" if d["cifra"] else "") for d in x["disparos"][:8])
            partes.append(f"<li><b>{e(x['texto'])}</b>: {casos}</li>")
        partes.append("</ul>")
        asunto = "🔔 " + tn(len(disparadas), "1 alerta(s)", "{n} alerta(s)") + " · " + asunto
    comp = inf["comparacion"]
    if comp:
        partes.append(f'<h3 style="margin:18px 0 6px">{traducir("Frente al mes pasado")}</h3><p>{e(comp["resumen"])}</p>')
    hall = [h for h in r.get("hallazgos") or [] if h["severidad"] in {"alta", "media"}][:6]
    if hall:
        partes.append('<h3 style="margin:18px 0 6px">' + traducir("Lo más importante") + "</h3><ol>")
        for h in hall:
            partes.append(f"<li><b>{e(h['titulo'])}</b><br><span style='color:#5B6473'>"
                          + traducir("Qué hacer: {accion}", accion=e(h.get("accion") or "")) + "</span></li>")
        partes.append("</ol>")
    if r.get("aviso"):
        partes.append(f"<p style='color:#A15C04'>{e(r['aviso'])}</p>")
    adjuntos = (traducir("Adjuntos: el Excel con el análisis completo, el Excel «Cómo vamos» y la presentación para el comité.")
                if inf.get("excel_como_vamos") else
                traducir("Adjuntos: el Excel con el análisis completo y la presentación para el comité."))
    partes.append(f'<p style="color:#5B6473;font-size:12px;margin-top:18px">{adjuntos} '
                  + traducir("Enviado automáticamente por {app}.", app=NOMBRE_APP) + "</p></div>")
    return asunto, "".join(partes)


def mensaje(cfg: configparser.SectionProxy, inf: dict) -> EmailMessage:
    asunto, cuerpo = cuerpo_html(inf)
    msg = EmailMessage()
    msg["Subject"] = cfg.get("asunto", "").strip() or asunto
    msg["From"] = cfg.get("remitente", "").strip() or cfg.get("smtp_usuario", "").strip()
    para = [x.strip() for x in cfg.get("para", "").replace(";", ",").split(",") if x.strip()]
    if not para:
        raise ValueError("Falta `para` (los correos que reciben el informe).")  # idioma: no
    msg["To"] = ", ".join(para)
    msg.set_content(traducir("Este correo tiene formato HTML. Los archivos del informe van adjuntos."))
    msg.add_alternative(cuerpo, subtype="html")
    msg.add_attachment(inf["excel"], maintype="application",
                       subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet", filename=inf["nombre_excel"])
    msg.add_attachment(inf["pptx"], maintype="application",
                       subtype="vnd.openxmlformats-officedocument.presentationml.presentation", filename=inf["nombre_pptx"])
    if inf.get("excel_como_vamos"):
        msg.add_attachment(inf["excel_como_vamos"], maintype="application",
                           subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                           filename=inf["nombre_como_vamos"])
    return msg


def enviar(cfg: configparser.SectionProxy, msg: EmailMessage) -> None:
    host = cfg.get("smtp_servidor", "").strip()
    if not host:
        raise ValueError("Falta `smtp_servidor` (p. ej. smtp.office365.com o smtp.gmail.com).")
    puerto = cfg.getint("smtp_puerto", 587)
    usuario = cfg.get("smtp_usuario", "").strip()
    variable = cfg.get("variable_clave", "ANALISTA_SMTP_CLAVE").strip()
    clave = os.environ.get(variable, "")
    seguridad = cfg.get("seguridad", "starttls").strip().lower()      # starttls | ssl | ninguna
    contexto = ssl.create_default_context()
    if seguridad == "ssl":
        servidor = smtplib.SMTP_SSL(host, puerto, context=contexto, timeout=60)
    else:
        servidor = smtplib.SMTP(host, puerto, timeout=60)
    with servidor:
        servidor.ehlo()
        if seguridad == "starttls":
            servidor.starttls(context=contexto)
            servidor.ehlo()
        if usuario:
            if not clave:
                raise ValueError(f"Falta la clave del correo: ponla en la variable de entorno {variable}.")  # idioma: no
            servidor.login(usuario, clave)
        servidor.send_message(msg)


# ── Punto de entrada ──────────────────────────────────────────────────────
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Arma el informe del mes y lo envía por correo.")  # idioma: no
    ap.add_argument("--config", required=True, help="Archivo .ini con la sección [informe].")  # idioma: no
    ap.add_argument("--sin-enviar", action="store_true", help="No envía: deja el correo como .eml en la salida.")  # idioma: no
    ap.add_argument("--idioma", choices=("es", "en"), help="Idioma del informe y del correo (es por defecto).")  # idioma: no
    args = ap.parse_args(argv)

    cp = configparser.ConfigParser(interpolation=None)
    leidos = cp.read(args.config, encoding="utf-8")
    if not leidos or "informe" not in cp:
        print(f"No se pudo leer la sección [informe] de {args.config}", file=sys.stderr)  # idioma: no
        return 2
    cfg = cp["informe"]
    lengua = args.idioma or cfg.get("idioma", "").strip().lower() or "es"
    if lengua not in ("es", "en"):
        print(f"`idioma` debe ser es o en, no «{lengua}».", file=sys.stderr)
        return 2
    with en_idioma(lengua):
        return _correr(args, cfg)


def _correr(args, cfg) -> int:
    salida = Path(os.path.expandvars(cfg.get("salida", "").strip() or str(Path(args.config).resolve().parent / "salida")))
    salida.mkdir(parents=True, exist_ok=True)
    # Un registro por corrida, que se cierra al terminar (basicConfig solo se configura una vez por
    # proceso y deja el archivo abierto: la segunda corrida escribía en el registro de la primera).
    log.setLevel(logging.INFO)
    log.propagate = False
    archivo = logging.FileHandler(salida / "informe_programado.log", encoding="utf-8")
    archivo.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    pantalla = logging.StreamHandler(sys.stdout)
    log.addHandler(archivo)
    log.addHandler(pantalla)
    import warnings
    warnings.filterwarnings("ignore")
    import streamlit  # noqa: F401  (se importa antes para poder callar sus avisos de «No runtime found»)
    for nombre in [n for n in logging.root.manager.loggerDict if n.startswith(("streamlit", "matplotlib", "PIL"))]:
        logging.getLogger(nombre).setLevel(logging.ERROR)
    try:
        res = None
        carpeta = Path(os.path.expandvars(os.path.expanduser(cfg.get("origen", "").strip() or ".")))
        if cfg.getboolean("todos_los_archivos", False) and carpeta.is_dir():
            nombre, hoja, item, res = leer_carpeta_unida(carpeta)
            for aviso in res["avisos"]:
                log.info("Unión: %s", aviso)  # idioma: no
        else:
            nombre, hoja, item = leer_origen(cfg)
        log.info("Datos: %s · hoja «%s» · %s filas", nombre, hoja, f"{len(item['processed']):,}")  # idioma: no
        memoria = cfg.get("memoria", "").strip()
        inf = armar(nombre, hoja, item, Path(os.path.expandvars(memoria)) if memoria else None, res)
        sello = datetime.now().strftime("%Y-%m-%d_%H%M")
        if cfg.getboolean("guardar_archivos", True):
            (salida / inf["nombre_excel"]).write_bytes(inf["excel"])
            (salida / inf["nombre_pptx"]).write_bytes(inf["pptx"])
            if inf.get("excel_como_vamos"):
                (salida / inf["nombre_como_vamos"]).write_bytes(inf["excel_como_vamos"])
            log.info("Guardados en %s: %s y %s", salida, inf["nombre_excel"], inf["nombre_pptx"])
        msg = mensaje(cfg, inf)
        if args.sin_enviar:
            ruta = salida / f"correo_{sello}.eml"
            ruta.write_bytes(bytes(msg))
            log.info("Sin enviar: correo guardado en %s («%s»)", ruta, msg["Subject"])
        else:
            enviar(cfg, msg)
            log.info("Correo enviado a %s («%s»)", msg["To"], msg["Subject"])
        return 0
    except (ValueError, FileNotFoundError) as e:          # configuración: se dice qué falta, sin volcado técnico
        log.error("El informe no se pudo armar o enviar: %s", e)
        return 1
    except Exception as e:
        log.exception("El informe no se pudo armar o enviar: %s", e)
        return 1
    finally:
        for h in (archivo, pantalla):
            log.removeHandler(h)
        archivo.close()


if __name__ == "__main__":
    sys.exit(main())
