"""Las descargas y la pantalla Exportar siguen el idioma activo."""
from datetime import date
from io import BytesIO
import re
import sys
import warnings
from zipfile import ZipFile
from xml.etree import ElementTree as XML

import pandas as pd

from openpyxl import load_workbook as leer_excel
from streamlit.testing.v1 import AppTest

from core import clientes, consolidar, db_engine, mensajes, metas_sugeridas, planes, version
from core.dashboard_engine import build_dashboard
from core.idioma import en_idioma, fijar_idioma, t
from core.loader import load_workbook
from core.resumen_dia import metas_disponibles
from idioma_lecturas_test import _datos, _espanol
from idioma_test import RAIZ, _sin_excepcion, _textos, archivo, check
from ui import clientes as vista_clientes
from ui import mensajes as vista_mensajes
from ui import metas_sugeridas as vista_metas
from ui import planes as vista_planes
from ui.components import escena
from ui.report_excel import build_excel_report


def _contenido(archivo):
    libro = leer_excel(BytesIO(archivo))
    celdas = [v for hoja in libro for fila in hoja.values for v in fila]
    return libro.sheetnames + [v for v in celdas if isinstance(v, str)], [
        v for v in celdas if isinstance(v, (int, float))
    ]


def descargas_pequenas():
    libro = load_workbook(archivo())
    item = libro["sheets"]["Sales"]
    df, perfil = item["processed"], item["profile"]
    esquema = perfil["schema"]
    metrica, dim = "Revenue", "Employee"
    datos = _datos(df)
    cifras = {}
    for lengua in ("es", "en"):
        with en_idioma(lengua):
            panel = build_dashboard(df, perfil)
            metas, _, _ = metas_disponibles(df, esquema, metrica, "Date", libro, "Sales")
            cartera = clientes.analisis_clientes(df, esquema, metrica)["tabla"]
            agenda = mensajes.mensajes_del_dia(df, esquema, metas, metrica, dim, panel)
            acciones = planes.generar(df, esquema, panel)["planes"]
            fecha = date(2026, 8, 3)
            archivos = {
                "clientes": vista_clientes._excel(cartera),
                "mensajes": vista_mensajes._excel(agenda["personas"]),
                "planes": vista_planes.excel_plan_de_accion(acciones, {}, {}, fecha),
            }
            for nombre, bytes_excel in archivos.items():
                texto, numeros = _contenido(bytes_excel)
                if lengua == "es":
                    cifras[nombre] = numeros
                else:
                    pendientes = _espanol(texto, datos)
                    check(f"{nombre}: cero español {pendientes}", not pendientes)
                    check(f"{nombre}: mismas cifras", cifras[nombre] == numeros)
            if lengua == "en":
                texto = [agenda["grupo"]["texto"], *(p["texto"] for p in agenda["personas"])]
                texto += [vista_planes.resumen_para_compartir(acciones, {}, {}, fecha)]
                pendientes = _espanol(texto, datos)
                check(f"Descargas TXT, cero español {pendientes}", not pendientes)


def metas_para_cargar():
    hechos = load_workbook(archivo())
    item = hechos["sheets"]["Sales"]
    df, esquema = item["processed"], item["profile"]["schema"]
    with en_idioma("en"):
        sugerencia = metas_sugeridas.sugerir(df, esquema, "Revenue", dim="Employee", total=123456)
        tabla = metas_sugeridas.tabla_para_cargar(sugerencia)
        salida = BytesIO(vista_metas._excel(tabla))
        salida.name = t("Metas {metrica} {mes}.xlsx", metrica="Revenue", mes=sugerencia["mes_objetivo"])
        recargado = load_workbook(salida)
        check("El libro de metas tiene nombre y hoja en inglés", salida.name.startswith("Goals ")
              and list(recargado["sheets"]) == ["Goals"])
        resultado = consolidar.consolidar([hechos, recargado])
        serie = next((x for x in resultado["metas"] if x["id"].startswith("Goals Revenue")), None)
        check("El consolidado reconoce el libro como metas de Revenue", serie is not None
              and serie["metrica"] == "Revenue")
        cargadas = serie["metas"]
        check("El ciclo conserva los nombres, el mes y el total",
              set(cargadas["Employee"]) == set(tabla["Employee"])
              and cargadas["_mes"].astype(str).eq(sugerencia["mes_objetivo"]).all()
              and abs(cargadas["Meta"].sum() - tabla["Meta"].sum()) < 0.01)


def pantalla():
    sys._analista_commit = version.commit_actual() or ""
    disponible, configurada = escena.disponible, db_engine.is_configured
    escena.disponible = lambda: False
    db_engine.is_configured = lambda: False
    libro = load_workbook(archivo())
    try:
        fijar_idioma("en")
        codigo = f"exec(open({str(RAIZ / 'app.py')!r}, encoding='utf-8').read())"
        app = AppTest.from_string(codigo, default_timeout=60)
        app.query_params["lang"] = "en"
        app.run()
        app.button(key="landing_start_btn").click().run()
        app.button(key="choose_completo").click().run()
        app.session_state["workbook"] = libro
        app.run()
        app.button(key="top_exportar").click().run()
        _sin_excepcion(app, "Export")
        datos = _datos(libro["sheets"]["Sales"]["processed"]) + ["Sales", "Sample", "Trading.xlsx"]
        pendientes = _espanol(_textos(app), datos)
        check(f"Pantalla Exportar en inglés, cero español {pendientes}", not pendientes)

        clave = "exp_btn_interactivo"
        app.button(key=clave + "__preparar").click().run()
        _sin_excepcion(app, "Prepare")
        preparado = app.session_state["_preparado__" + clave]
        check("El archivo preparado guarda el idioma", preparado["firma"][-1] == "en")
        app.radio(key="idioma_ajustes").set_value("es").run()
        fijar_idioma("es")
        _sin_excepcion(app, "Exportar tras cambiar de idioma")
        check("Un cambio de idioma vuelve a pedir Preparar",
              app.button(key=clave + "__preparar").label == "⚙️ Preparar")
    finally:
        fijar_idioma("es")
        escena.disponible = disponible
        db_engine.is_configured = configurada


def _integridad(libro, paquete):
    hojas = set(libro.sheetnames)
    check("Títulos de hoja distintos y válidos", len({h.casefold() for h in hojas}) == len(hojas)
          and all(0 < len(h) <= 31 for h in hojas))
    tablas = set()
    for hoja in libro:
        for fila in hoja.iter_rows():
            for celda in fila:
                if celda.hyperlink and celda.hyperlink.target.startswith("#"):
                    objetivo = celda.hyperlink.target[1:].split("!", 1)[0].strip("'")
                    assert objetivo in hojas, (hoja.title, celda.coordinate, objetivo)
        for tabla in hoja.tables.values():
            assert tabla.displayName.casefold() not in tablas, tabla.displayName
            tablas.add(tabla.displayName.casefold())
            cabecera = [celda.value for celda in hoja[tabla.ref][0]]
            assert cabecera == [col.name for col in tabla.tableColumns], tabla.name
            assert all(isinstance(x, str) for x in cabecera) and len(cabecera) == len(set(cabecera))
        for pivote in hoja._pivots:
            assert pivote.cache.cacheSource.worksheetSource.sheet in hojas
    with ZipFile(BytesIO(paquete)) as zip_excel:
        formulas = 0
        for parte in zip_excel.namelist():
            if not parte.startswith(("xl/charts/", "xl/worksheets/")) or not parte.endswith(".xml"):
                continue
            xml = XML.fromstring(zip_excel.read(parte))
            for etiqueta in xml.findall(".//{*}f"):
                origen = re.match(r"^'((?:''|[^'])+)'!", etiqueta.text or "")
                if origen:
                    formulas += 1
                    assert origen[1].replace("''", "'") in hojas, (parte, etiqueta.text)
        check("Referencias a hojas válidas en vínculos, gráficos, tablas y dinámicas", formulas > 0 and tablas)


def informe_excel():
    libro = load_workbook(archivo())
    item = libro["sheets"]["Sales"]
    tabla, perfil = item["processed"], item["profile"]
    esquema = perfil["schema"]
    libros = []
    for lengua in ("es", "en"):
        with en_idioma(lengua):
            panel = build_dashboard(tabla, perfil)
            datos = build_excel_report(tabla, esquema, panel, libro["filename"], "Sales", workbook=libro)
            with warnings.catch_warnings():
                warnings.filterwarnings("ignore", message="Conditional Formatting extension is not supported")
                excel = leer_excel(BytesIO(datos))
            libros.append((excel, datos))
    es, _ = libros[0]
    en, datos_en = libros[1]
    _integridad(en, datos_en)
    textos = en.sheetnames + [c.value for hoja in en for fila in hoja.iter_rows()
                             for c in fila if isinstance(c.value, str)]
    pendientes = _espanol(set(textos), _datos(tabla) + ["Trading.xlsx", "Sales"])
    check(f"Excel ejecutivo en inglés, cero español en hojas y celdas {pendientes}", not pendientes)
    numeros = lambda wb: [
        [c.value for fila in hoja.iter_rows() for c in fila if isinstance(c.value, (int, float))]
        for hoja in wb
    ]
    check("Los valores numéricos del Excel coinciden", numeros(es) == numeros(en))
    # La hoja de datos tiene más de 50.000 celdas en este libro.
    grande = pd.concat([tabla] * 4, ignore_index=True)
    with en_idioma("en"):
        datos = build_excel_report(grande, esquema, build_dashboard(grande, perfil), libro["filename"], "Sales")
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Conditional Formatting extension is not supported")
        en_grande = leer_excel(BytesIO(datos))
    hoja = en_grande["Data"]
    check("La ruta rápida de Excel conserva todas las filas y fechas",
          hoja.max_row == len(grande) + 1 and hoja["A2"].number_format == "mm/dd/yyyy")
    _integridad(en_grande, datos)


if __name__ == "__main__":
    informe_excel()
    descargas_pequenas()
    metas_para_cargar()
    pantalla()
