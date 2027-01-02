"""Los informes para llevar (HTML, PowerPoint, PDF y el correo programado) salen enteros en el idioma activo.

Cada archivo se arma en español y en inglés con los mismos datos. En inglés no puede quedar ningún texto en
español: ni de los que faltan en el catálogo ni de los que están y se dibujaron sin `t()`. Las cifras son las
mismas en los dos idiomas (cambia el formato, no el número), el PDF conserva sus páginas y en la presentación
todo cabe en su caja (el inglés tiene otros largos).
"""
import email
from email import policy
from html import unescape
import importlib.util
import json
import logging
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import warnings

from pptx import Presentation

from core import ficha_persona, informe_semanal
from core import comparison_engine as CE
from core.dashboard_engine import build_dashboard
from core.idioma import en_idioma
from core.loader import load_workbook
from core.resumen_dia import metas_disponibles
from core.textos import CATALOGO
from idioma_lecturas_test import _datos, _espanol
from idioma_test import RAIZ, archivo, check
from pptx_diseno_test import generar, revisar_caja
from ui import report_html, report_pdf
from ui.interactive_report import build_interactive_html_report

# Palabras iguales en los datos o en los dos idiomas: «Mar» es marzo y March; «Total», «Error»…
_IGUALES = {"Mar"}
_TRADUCIDOS = {k for k, v in CATALOGO.items() if k != v} - set(CATALOGO.values()) - _IGUALES

# Recorre el tablero interactivo sin navegador: cada hoja, métrica, elemento, año y corte.
_RECORRIDO = r"""
const html=require("fs").readFileSync(0,"utf8"), nodos={}, eventos={}, vistos=new Set();
const document={getElementById(id){return nodos[id]??={};},addEventListener(t,f){eventos[t]=f;}}, window={};
for(const [,c] of html.matchAll(/<script>([\s\S]*?)<\/script>/g)) eval(c);
const clic=(accion,n)=>eventos.click({target:{closest:()=>({dataset:{accion,n,j:""}})}});
const lee=()=>{for(const id in nodos) for(const x of [nodos[id].innerHTML,nodos[id].textContent]) if(x) vistos.add(x);};
lee();
const total=1+(window.__CFG.hojas||[]).length;
for(let h=0;h<total;h++){
  if(h) clic("hoja",h);
  const C=h?window.__CFG.hojas[h-1].config:window.__CFG, D=h?window.__CFG.hojas[h-1].data:window.__DATA;
  C.metricas.forEach((_,i)=>{clic("metrica",i);lee();
    if(C.dims.length){clic("elemento",0);lee();clic("elemento",-1);}});
  const c=Object.values(D.cortes||{})[0];
  if(c){const a=+c[0].slice(0,4);clic("corte",a*12+ +c[0].slice(5,7)-1);lee();clic("anio",a-1);lee();clic("anio",a);}
}
clic("pagina",1);lee();
process.stdout.write(JSON.stringify([...vistos]));
"""


def _de_html(codigo):
    atributos = re.findall(r'(?:aria-label|title|alt|data-tip)="([^"]+)"', codigo)
    visible = re.sub(r"<(script|style)\b.*?</\1>", " ", codigo, flags=re.S)
    return [unescape(x).strip() for x in re.split(r"<[^>]*>", visible) + atributos if x.strip()]


def _de_pdf(datos):
    textos = []
    for linea in datos.decode("latin-1").split("\n"):
        trozo = "".join(re.findall(r"\(((?:[^()\\]|\\.)*)\) Tj", linea))
        trozo = re.sub(r"\\(\d{3})", lambda m: bytes([int(m[1], 8)]).decode("cp1252", "replace"), trozo)
        if trozo.strip():
            textos.append(trozo.replace(r"\(", "(").replace(r"\)", ")"))
    return textos


def _de_pptx(prs):
    textos = []
    for lamina in prs.slides:
        for forma in lamina.shapes:
            if forma.has_text_frame:
                textos += [p.text for p in forma.text_frame.paragraphs]
            if forma.has_table:
                textos += [c.text for fila in forma.table.rows for c in fila.cells]
            if forma.has_chart:
                grafico = forma.chart
                for plano in grafico.plots:
                    textos += [*map(str, plano.categories), *(s.name for s in plano.series)]
                if grafico.has_title:
                    textos.append(grafico.chart_title.text_frame.text)
            textos += forma._element.xpath(".//p:cNvPr/@descr")
        textos.append(lamina.notes_slide.notes_text_frame.text)
    return [x for x in textos if x.strip()]


def _sin_espanol(nombre, textos, datos):
    check(f"{nombre}: trae texto que leer", len(textos) > 20)
    textos = set(textos)
    pendientes = _espanol(textos, datos)
    crudos = sorted((textos & _TRADUCIDOS) - set(datos))
    check(f"{nombre}: cero español en inglés {pendientes[:8]} {crudos[:8]}", not pendientes and not crudos)


def _cifras(textos):
    """Cada número sin su separador: «5,7 %» y «5.7%» son la misma cifra; el orden de la frase puede cambiar.
    El mes de una fecha va en número o en letras según el idioma, y «1 a 1» es «one-on-one»: no son cifras. El día 1 es «01» en español y «1» en inglés."""
    limpios = (re.sub(r"\b0?(\d+)/\d+/(\d{4})\b", r"\1 \2", x).replace("1 a 1", "") for x in textos)
    # La hora de generación: los dos informes se arman uno tras otro y el minuto puede cambiar en medio.
    limpios = (re.sub(r"\b\d{1,2}:\d{2}\b", "", x) for x in limpios)
    return sorted(re.sub(r"[.,]", "", n) for x in limpios for n in re.findall(r"\d[\d.,]*", x))


def _paginas(pdf):
    return len(re.findall(rb"/Type\s*/Page\b", pdf))


def _informes(lengua):
    with en_idioma(lengua):
        libro = load_workbook(archivo())
        (hoja, item), (otra, item2) = list(libro["sheets"].items())[:2]
        df, perfil, nombre = item["processed"], item["profile"], libro["filename"]
        esquema = perfil["schema"]
        panel = build_dashboard(df, perfil)
        metrica = "Revenue"
        metas, _, _ = metas_disponibles(df, esquema, metrica, "Date", libro, hoja, {})
        fichas = ficha_persona.datos_fichas(df, esquema, panel, metas, "Employee", metrica)
        semana = informe_semanal.datos_informe(df, esquema, panel, metas, metrica, libro, hoja, {})
        comparacion = CE.build_comparison(CE.prepare_sheet_comparison(libro, [hoja, otra]))
        return _datos(df) + _datos(item2["processed"]) + [nombre, hoja, otra], len(fichas), {
            "filtrado": report_html.build_html_report(df, esquema, panel, nombre, hoja),
            "libro": report_html.build_workbook_html_report(libro),
            "comparativo": report_html.build_comparison_html_report(comparacion),
            "interactivo": build_interactive_html_report(
                df, esquema, nombre, hoja, hojas=[(otra, item2["processed"], item2["profile"]["schema"])]),
            "semana": report_pdf.build_pdf_semanal(semana, comprimir=False),
            "fichas": report_pdf.build_pdf_fichas(fichas, comprimir=False),
            "presentación": generar((df, esquema, panel, nombre, hoja), libro),
        }


def html_y_pdf(es, en, datos, personas):
    for nombre in ("filtrado", "libro", "comparativo"):
        _sin_espanol(f"HTML {nombre}", _de_html(en[nombre]), datos)
        check(f"HTML {nombre}: declara su idioma", '<html lang="en"' in en[nombre] and '<html lang="es"' in es[nombre])
    for nombre in ("semana", "fichas"):
        textos = _de_pdf(en[nombre])
        _sin_espanol(f"PDF {nombre}", textos, datos)
        check(f"PDF {nombre}: mismas cifras", _cifras(textos) == _cifras(_de_pdf(es[nombre])))
    check("Informe de la semana en dos páginas como mucho", max(_paginas(es["semana"]), _paginas(en["semana"])) <= 2)
    check("Una página por persona", _paginas(es["fichas"]) == _paginas(en["fichas"]) == personas)


def _cargado(codigo, nombre):
    marca = f"window.__{nombre}="
    return json.JSONDecoder().raw_decode(codigo[codigo.index(marca) + len(marca):])[0]


def _sin_frases(dato):
    """Los datos llevan también frases ya escritas por Python: esas sí cambian de idioma."""
    if isinstance(dato, dict):
        return {k: _sin_frases(v) for k, v in dato.items()}
    if isinstance(dato, list):
        return [_sin_frases(v) for v in dato]
    return "" if isinstance(dato, str) else dato


def interactivo(es, en, datos):
    check("Interactivo: los mismos datos en los dos idiomas",
          all(_sin_frases(_cargado(es, x)) == _sin_frases(_cargado(en, x)) for x in ("DATA", "CFG")))
    check("Interactivo en español: no carga traducciones", "__TXT=" not in es and "__TXT=" in en)
    _sin_espanol("Interactivo, lo fijo", _de_html(en), datos)
    node = shutil.which("node")
    if not node:
        return print("AVISO: sin node; no se recorrió el tablero interactivo.")
    vistas = {}
    for lengua, codigo in (("es", es), ("en", en)):
        salida = subprocess.run([node, "-e", _RECORRIDO], input=codigo.encode("utf-8"), check=True, capture_output=True)
        vistas[lengua] = [x for trozo in json.loads(salida.stdout) for x in _de_html(trozo)]
    _sin_espanol("Interactivo, todos sus estados", vistas["en"], datos)
    # Un número con separador distinto («1.234» y «1,234») es el mismo.
    check("Interactivo: mismas cifras en todos sus estados", set(_cifras(vistas["es"])) == set(_cifras(vistas["en"])))


def presentacion(es, en, datos):
    _sin_espanol("PowerPoint", _de_pptx(en), datos)
    check("PowerPoint: las mismas láminas", len(es.slides) == len(en.slides) >= 10)
    series = lambda prs: [tuple(s.values) for lam in prs.slides for f in lam.shapes if f.has_chart  # noqa: E731
                          for p in f.chart.plots for s in p.series]
    check("PowerPoint: los gráficos tienen los mismos valores", series(es) == series(en))
    for lamina in en.slides:
        for forma in lamina.shapes:
            assert 0 <= forma.left and forma.left + forma.width <= en.slide_width + 2, forma.name
            assert 0 <= forma.top and forma.top + forma.height <= en.slide_height + 2, forma.name
            if forma.has_text_frame and forma.text:
                revisar_caja(forma.text_frame, forma.width, forma.height)
            if forma.has_table:
                for fila in forma.table.rows:
                    for celda, columna in zip(fila.cells, forma.table.columns):
                        revisar_caja(celda.text_frame, columna.width, fila.height)
    check("PowerPoint en inglés: todo cabe en su caja", True)


def correo_programado(datos):
    ruta = RAIZ / "herramientas" / "informe_programado.py"
    spec = importlib.util.spec_from_file_location("informe_programado", ruta)
    herramienta = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = herramienta
    spec.loader.exec_module(herramienta)
    with tempfile.TemporaryDirectory() as carpeta:
        t = Path(carpeta)
        fuente = archivo()
        (t / "Trading.xlsx").write_bytes(fuente.getvalue())
        (t / "c.ini").write_text(f"[informe]\norigen = {t / 'Trading.xlsx'}\nsalida = {t / 'salida'}\nidioma = en\n"
                                 "para = a@ejemplo.com\nremitente = b@ejemplo.com\n", encoding="utf-8")
        check("Informe programado en inglés: termina bien",
              herramienta.main(["--config", str(t / "c.ini"), "--sin-enviar"]) == 0)
        mensaje = email.message_from_bytes(next((t / "salida").glob("*.eml")).read_bytes(), policy=policy.default)
        cuerpo = mensaje.get_body(("html",)).get_content()
        textos = [mensaje["subject"], *_de_html(cuerpo)]
        adjuntos = [a.get_filename() for a in mensaje.iter_attachments()]
        pendientes = _espanol(textos, datos)
        check(f"Correo en inglés: cero español {pendientes}", not pendientes and not set(textos) & _TRADUCIDOS)
        check(f"Adjuntos con nombre en inglés {adjuntos}", any(a.startswith("presentation_") for a in adjuntos)
              and any(a.startswith("report_") for a in adjuntos))
        prs = Presentation(next((t / "salida").glob("presentation_*.pptx")))
        check("La presentación adjunta también", not _espanol(set(_de_pptx(prs)), datos))
        logging.shutdown()


def nada_pendiente():
    """El inventario del código: ninguna exportación tiene textos fuera del catálogo."""
    sys.path.insert(0, str(RAIZ / "herramientas"))
    from textos_sin_traducir import fase, inventario
    pendientes = {r: x[:3] for r, x in inventario().items() if fase(r) == "exportaciones"}
    check(f"Exportaciones sin textos pendientes {pendientes}", not pendientes)


def main():
    warnings.filterwarnings("ignore")
    logging.disable(logging.WARNING)
    os.environ["PPT_DEPURAR"] = "1"
    datos, personas, es = _informes("es")
    _, _, en = _informes("en")
    html_y_pdf(es, en, datos, personas)
    interactivo(es["interactivo"], en["interactivo"], datos)
    presentacion(es["presentación"], en["presentación"], datos)
    correo_programado(datos)
    nada_pendiente()
    print("\nInformes en los dos idiomas: todo OK.")


if __name__ == "__main__":
    main()
