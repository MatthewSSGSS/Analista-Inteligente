"""Vistas e informes bilingües de la fase 5 sobre archivos sintéticos."""
import io
from numbers import Real
import sys

from openpyxl import load_workbook
from streamlit.testing.v1 import AppTest

from core import estructura as E
from core.idioma import en_idioma, fijar_idioma
from estructura_test import _archivos
from idioma_lecturas_test import _datos, _espanol
from idioma_test import _textos
from ui.report_estructura import build_estructura_excel


def _numeros(libro):
    return [{c.coordinate: c.value for fila in h.iter_rows() for c in fila if isinstance(c.value, Real)}
            for h in libro.worksheets]


def estructura():
    archivos, _ = _archivos()
    res = E.cruzar(archivos)
    tabla = res["tabla"]
    medida = E.medida_principal(res)
    datos = _datos(tabla) + [m["archivo"] for m in res["mapeo"]] + [m["hoja"] for m in res["mapeo"]]
    datos += [c["columna"] for m in res["mapeo"] for c in m["columnas"]]
    libros = {}
    for idioma in ("es", "en"):
        with en_idioma(idioma):
            libros[idioma] = load_workbook(io.BytesIO(build_estructura_excel(tabla, res, medida)))
    es, en = libros["es"], libros["en"]
    assert _numeros(es) == _numeros(en)
    assert en.sheetnames[0] == "Summary" and "Unmatched records" in en.sheetnames
    destinos = [c.hyperlink.location.split("!")[0].strip("'")
                for fila in en.active.iter_rows() for c in fila if c.hyperlink]
    assert destinos and all(h in en.sheetnames for h in destinos)
    visibles = [c.value for h in en.worksheets for fila in h.iter_rows() for c in fila
                if isinstance(c.value, str)]
    assert not (mezcla := _espanol(visibles, datos)), mezcla
    assert "declarada" not in visibles and "set in the file" in visibles
    print("OK Estructura Excel: cifras, hojas, textos y enlaces")

    fuente = """
import streamlit as st
from core.idioma import fijar_idioma
from ui.estructura import render_cargador_estructura, render_estructura
fijar_idioma("en")
render_cargador_estructura()
render_estructura(st.session_state["tabla"], st.session_state["resultado"])
"""
    app = AppTest.from_string(fuente, default_timeout=120)
    app.session_state["tabla"] = tabla
    app.session_state["resultado"] = res
    fijar_idioma("en")
    app.run()
    assert not app.exception, app.exception
    assert not (mezcla := _espanol(_textos(app), datos)), mezcla
    nodos = app.selectbox(key="estructura_w_nodo_jefe")
    nodos.set_value(E.nodos_de(tabla, "jefe")[0]).run()
    assert not app.exception, app.exception
    assert not (mezcla := _espanol(_textos(app), datos)), mezcla
    fijar_idioma("es")
    print("OK Estructura AppTest: cargador, panorama y ficha")


def territorial():
    from core import territorio as T
    from core.profile import profile_sheet
    from idioma_lecturas_test import _cifras
    from territorio_plan_test import _plan, _red
    from territorio_mapa_test import _datos as objetos, _mapa
    from ui.report_territorial import build_territorial_excel, build_territorial_html
    from visualization import mapa_territorial as V

    cifras = {}
    libros = {}
    for lenguaje in ("es", "en"):
        with en_idioma(lenguaje):
            df, ub, z, _agente, _cuenta, pl = _plan()
            zd = T.zonas(ub, "Ventas", "Suma", "departamento", "Fecha", None)
            crecer, cob = T.donde_crecer(z), T.cobertura(z)
            inf = T.informe(ub, "Ventas", "Suma", "Fecha", z, zd, ["Cliente"],
                            crecer=crecer, cob=cob, metrica_label="Ventas")
            serie = T.serie_total(ub, "Ventas", "Suma", "Fecha")
            mensual = T.mes_a_mes(ub, "Ventas", "Suma", "Fecha")
            ctx = {"archivo": "Data.xlsx", "hoja": "Sales", "registros": len(df)}
            libros[lenguaje] = load_workbook(io.BytesIO(build_territorial_excel(inf, ctx, serie, mensual, pl)))
            html = build_territorial_html(inf, ctx, serie, plan=pl).decode()
            cifras[lenguaje] = _cifras([inf, pl])
            if lenguaje == "en":
                datos = _datos(df) + _datos(z["tabla"])
                for k in ("blancos", "rezagados"):
                    if k in crecer and crecer[k] is not None:
                        datos += _datos(crecer[k])
                datos += _datos(pl["aperturas"].drop(columns="pasos", errors="ignore"))
                libro = libros[lenguaje]
                celdas = [c.value for h in libro.worksheets for f in h.iter_rows()
                          for c in f if isinstance(c.value, str)]
                assert not (mezcla := _espanol(celdas, datos)), mezcla
                estrategias = ("Rescatar", "Recuperar", "Abrir", "Desarrollar", "Replicar", "Sostener")
                assert not any(e in c for e in estrategias for c in celdas)
                assert '<html lang="en">' in html
                from herramientas.textos_sin_traducir import limpio
                detectado = _espanol([html], datos)
                if detectado:
                    import re
                    fragmentos = re.findall(r">([^<]+)<", re.sub(r"<(style|script)\b.*?</\1>", "", html, flags=re.S))
                    raise AssertionError(_espanol(fragmentos, datos) or limpio(detectado[0])[:300])
                for h in libro.worksheets:
                    for tabla_excel in h.tables.values():
                        titulos = [c.name for c in tabla_excel.tableColumns]
                        assert len(titulos) == len(set(titulos)), (h.title, titulos)
                    for f in h.iter_rows():
                        for c in f:
                            if c.hyperlink and c.hyperlink.target and c.hyperlink.target.startswith("#"):
                                destino = c.hyperlink.target.split("!")[0].strip("#'")
                                assert destino in libro.sheetnames, destino
                deck, _, _ = _mapa({"mpios": True, "columnas": True, "blancos": True,
                                    "jugadas": True, "rutas": True, "etiquetas": True})
                campos = [f[k] for capa in deck.layers if getattr(capa, "pickable", False)
                          for f in objetos(capa) for k in V.CAMPOS_TT if isinstance(f.get(k), str)]
                assert not (mezcla := _espanol(campos, datos)), mezcla
    assert cifras["es"] == cifras["en"]
    assert _numeros(libros["es"]) == _numeros(libros["en"])
    print("OK Territorial: mismos resultados, Excel y HTML bilingües, tooltips y enlaces")
    app = AppTest.from_string("""
import streamlit as st
from core.idioma import fijar_idioma
from ui.territorial import render_territorial_page
fijar_idioma("en")
render_territorial_page()
""", default_timeout=120)
    item = profile_sheet(_red())
    app.session_state["territorial_workbook"] = {"filename": "Data.xlsx", "sheets": {"Sales": item}}
    fijar_idioma("en")
    app.run()
    assert not app.exception, app.exception
    assert not (mezcla := _espanol(_textos(app), datos)), mezcla
    app.button(key="terr_jug_1").click().run()
    assert not app.exception, app.exception
    assert not (mezcla := _espanol(_textos(app), datos)), mezcla
    app.toggle(key="territorial_tour").set_value(True).run()
    assert not app.exception, app.exception
    assert not (mezcla := _espanol(_textos(app), datos)), mezcla
    fijar_idioma("es")
    print("OK Territorial AppTest: consola, ficha y presentación")


def piezas_sueltas():
    """Restos que el detector no ve: una palabra suelta («2 zonas») o la «y» de una lista."""
    from core import estructura as E
    from core.territorio_plan import _lista
    from ui.territorial import _bolsa_html

    bolsa = {"rescatar": {"valor": 5e6, "n": 1}, "abrir": {"valor": 9e6, "n": 3}}
    for lenguaje, una, varias, union, puntos in (("es", "1 zona<", "3 zonas<", "**A**, **B** y **C**", "PDV"),
                                                 ("en", "1 zone<", "3 zones<", "**A**, **B** and **C**", "stores")):
        with en_idioma(lenguaje):
            html = _bolsa_html(bolsa)
            assert una in html and varias in html, html
            assert _lista(["A", "B", "C"]) == union and _lista(["A"]) == "**A**" and _lista([]) == ""
            assert E.plural("pdv") == puntos
    print("OK piezas sueltas: zonas, listas y plural de PDV")


def logistica():
    from core.profile import profile_sheet
    from encabezados_ingles_test import NOMBRES, movimientos

    crudo = movimientos().rename(columns=NOMBRES)
    item = profile_sheet(crudo)
    libro = {"filename": "Shipments.xlsx", "sheets": {"Tracking": item, "History": item}}
    fuente = """
import streamlit as st
from core.idioma import fijar_idioma
from ui.logistica import render_logistica_page
fijar_idioma(st.session_state["lengua"])
render_logistica_page()
"""
    tablas = {}
    for idioma in ("es", "en"):
        app = AppTest.from_string(fuente, default_timeout=120)
        app.session_state["workbook"] = libro
        app.session_state["lengua"] = idioma
        fijar_idioma(idioma)
        app.run()
        assert not app.exception
        app.button(key="logistica_reusar").click().run()
        assert not app.exception, app.exception
        app.selectbox(key="logistica_selector_hoja").set_value("History").run()
        assert not app.exception and app.session_state["logistica_sheet"] == "History"
        tablas[idioma] = app.dataframe[0].value
        if idioma == "en":
            assert not (mezcla := _espanol(_textos(app), _datos(crudo))), mezcla
    fijar_idioma("es")
    assert tablas["es"].equals(tablas["en"])
    print("OK Logística AppTest: carga reutilizada, selector y datos")


def rotulo_geografico():
    import pandas as pd
    from core.geo_engine import geographic_summary
    from core.profile import profile_sheet

    item = profile_sheet(pd.DataFrame({"Lat": [4.7, 10.9], "Lon": [-74.1, -74.8], "Revenue": [150, 210]}))
    df, schema = item["processed"], item["profile"]["schema"]
    for lengua, rotulo in (("es", "Ubicación"), ("en", "Location"), ("es", "Ubicación")):
        with en_idioma(lengua):
            resumen = geographic_summary(df, schema, "Revenue")
            assert resumen["kpis"]["leader"] == rotulo and resumen["kpis"]["total"] == 360
    print("OK rótulo geográfico sin mezclar cachés")


def inventario():
    from herramientas.textos_sin_traducir import fase, inventario as reunir, sin_envolver

    pendientes = {ruta: lista for ruta, lista in reunir().items() if fase(ruta) == "fase 5"}
    assert not pendientes, pendientes
    assert not (crudos := sin_envolver()), crudos
    print("OK fase 5 sin candidatos ni rótulos crudos")


if __name__ == "__main__":
    estructura()
    territorial()
    piezas_sueltas()
    logistica()
    rotulo_geografico()
    inventario()
