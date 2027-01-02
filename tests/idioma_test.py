"""Motor de idioma y recorrido del marco de la app con un archivo bilingüe."""
from __future__ import annotations

import ast
from datetime import date
from html import escape
from io import BytesIO
import os
from pathlib import Path
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from core.gramatica import cantidad_de, etiqueta_columna, plural, singular
from ui.components.iconos import nombre
from core.idioma import en_idioma, faltantes, fecha_larga, fijar_idioma, idioma
from core.idioma import mes_corto, mes_largo, mes_y_anio, pct, puntos, t, tn
from core.textos import CATALOGO, unir_catalogos
from ui.components import graficos_svg


def check(rotulo, condicion):
    if not condicion:
        raise AssertionError(rotulo)
    print(f"OK  {rotulo}")


def motor():
    fijar_idioma("es")
    corte = date(2026, 12, 22)
    check("Español por defecto y sin formatear llaves literales", idioma() == "es" and t("A {B}") == "A {B}")
    check("Plantillas con nombre", t("{anio} cierra en {cifra}", anio=2026, cifra="1.6 mil M")
          == "2026 cierra en 1.6 mil M")
    check("Singular y plural en español", tn(1, "{n} registro", "{n} registros") == "1 registro"
          and tn(3, "{n} registro", "{n} registros") == "3 registros")
    check("Formatos españoles", (pct(5.7), pct(-5.7, 0, True), puntos(2.05, 2)) == ("5,7 %", "-6 %", "2,05 pp"))
    check("Meses y fecha en español", (mes_corto(1), mes_largo(1), fecha_larga(corte), mes_y_anio(date(2026, 10, 1)))
          == ("ene", "enero", "22 de diciembre de 2026", "oct 2026"))
    check("Gramática española", plural("Cliente", articulo=True) == "los clientes"
          and singular("Unidades") == "unidad" and cantidad_de(3, "Región") == "3 regiones")
    with en_idioma("en"):
        check("Plantillas y plural en inglés", t("Paso {paso} de {total}", paso=2, total=8) == "Step 2 of 8"
              and tn(1, "{n} registro", "{n} registros") == "1 record"
              and tn(3, "{n} registro", "{n} registros") == "3 records")
        check("Fallback con valores y registro del faltante",
              t("Clave inédita {n}", n=42) == "Clave inédita 42" and "Clave inédita {n}" in faltantes())
        check("Formatos ingleses", pct(5.7) == "5.7%" and pct(5.7, 1, True) == "+5.7%"
              and puntos(2.05, 2, unidad="pp") == "2.05 pts")
        check("Meses y fecha en inglés", (mes_corto(1), mes_largo(1), fecha_larga(corte),
                                        mes_y_anio(date(2026, 10, 1)))
              == ("Jan", "January", "December 22, 2026", "Oct 2026"))
        check("Gramática inglesa y encabezado intacto", plural("Cliente", articulo=True) == "the clients"
              and singular("Units") == "unit" and cantidad_de(3, "Región") == "3 regions"
              and etiqueta_columna("Nombre_Real") == "Nombre_Real")
        try:
            with en_idioma("es"):
                raise RuntimeError
        except RuntimeError:
            pass
        check("Restaura tras una excepción", idioma() == "en")
        with ThreadPoolExecutor(max_workers=1) as hilos:
            check("Cada hilo tiene su idioma", hilos.submit(idioma).result() == "es")
    check("Al salir vuelve el español", idioma() == "es")
    # La guía y el buscador guardan sus textos en pares (español, inglés), no en un diccionario: se unen uno a uno igual que los demás.
    from core.textos import buscador, guia
    unir_catalogos(*({es: en} for es, en in guia._pares()))
    unir_catalogos(*({es: en} for asuntos in buscador.ASUNTOS.values() for es, en, _ in asuntos))
    for ruta in sorted((RAIZ / "core" / "textos").glob("*.py")):
        if ruta.name in ("guia.py", "buscador.py"):
            continue
        for nodo in ast.walk(ast.parse(ruta.read_text(encoding="utf-8"))):
            if not isinstance(nodo, ast.Dict) or not nodo.keys or not all(isinstance(k, ast.Constant) for k in nodo.keys):
                continue
            entradas = [{ast.literal_eval(k): ast.literal_eval(v)} for k, v in zip(nodo.keys, nodo.values)]
            unir_catalogos(*entradas)
    try:
        unir_catalogos({"Clave": "Key"}, {"Clave": "Different key"})
    except ValueError:
        check("El catálogo rechaza traducciones distintas", True)
    else:
        check("El catálogo rechaza traducciones distintas", False)


def graficos():
    curva = {
        "dias_mes": 30, "actual": [(1, 10), (9, 23)], "anterior": [(1, 9), (30, 240)],
        "meta_curva": [(1, 10), (9, 65)], "proyeccion": 224, "meta": 260,
    }

    def cifra(v):
        return f"{v:.0f}"

    es = graficos_svg.linea_acumulada(curva, cifra)
    check("SVG español conserva rótulos y cifras", all(s in es for s in (
        "Acumulado del mes", "Meta 260", "lo normal", "día 1", "faltan 36",
    )))
    with en_idioma("en"):
        en = graficos_svg.linea_acumulada(curva, cifra)
        check("SVG inglés muestra la misma meta y brecha", all(s in en for s in (
            "Month to date", "Goal 260", "expected by today", "day 1", "36 short",
        )))


def formatos_y_cache():
    import pandas as pd
    from core.diagnostics import _fmt, miles
    from ui.cache_datos import firma

    df = pd.DataFrame({"Revenue": [1, 2]})
    schema = {"metrics": ["Revenue"]}
    es = firma(df, schema, "Revenue")
    valores = (1_600_000_000, 243_800_000, 6_400)
    check("Cifras españolas", tuple(map(_fmt, valores)) == ("1.6 mil M", "243.8M", "6.4K") and miles(1088) == "1.088")
    with en_idioma("en"):
        en = firma(df, schema, "Revenue")
        check("Cifras inglesas", tuple(map(_fmt, valores)) == ("1.6B", "243.8M", "6.4K") and miles(1088) == "1,088")
    check("Mismo archivo, distinta firma", es != en and es == firma(df, schema, "Revenue"))
    check("La huella de las filas es independiente del idioma", es[4] == en[4])


def archivo():
    """Datos de dos años, varios niveles y clientes, con nombres de archivo en inglés."""
    import pandas as pd

    filas = [
        {
            "Date": date(year, month, day),
            "Region": ("North", "South", "West")[rep // 3],
            "Employee": f"Taylor Person {rep:02}",
            "Customer": f"Customer {customer:02}",
            "Product": ("Alpha", "Beta", "Gamma")[customer % 3],
            "Revenue": 100 + (year - 2025) * 10 + month * rep + day + customer,
            "Units": 2 + customer % 5,
            "Goal": 2600 + rep * 120,
        }
        for year in (2025, 2026)
        for month in range(1, 8)
        for day in (1, 8, 15, 22, 28)
        for rep in range(9)
        for customer in range(3 * rep, 3 * rep + 3)
    ]
    bytes_excel = BytesIO()
    with pd.ExcelWriter(bytes_excel, engine="openpyxl") as escritor:
        pd.DataFrame(filas).to_excel(escritor, sheet_name="Sales", index=False)
        pd.DataFrame(filas[:120]).to_excel(escritor, sheet_name="Sample", index=False)
    bytes_excel.seek(0)
    bytes_excel.name = "Trading.xlsx"
    return bytes_excel


def _textos(app, con_detalle=False):
    vistos = set()
    for tipo in ("markdown", "caption", "title", "subheader", "header", "info", "warning",
                 "success", "button", "expander", "status", "radio", "selectbox", "multiselect", "text_input",
                 "number_input", "file_uploader", "download_button", "popover", "error", "checkbox", "toggle",
                 "date_input", "slider", "metric", "tab", "code", "text_area"):
        for elemento in app.get(tipo):
            for campo in ("label", "body", "value", "options", "placeholder", "help", "code", "delta"):
                valor = getattr(elemento.proto, campo, None)
                if isinstance(valor, str) and valor:
                    vistos.add(valor)
                elif campo == "options" and valor:
                    vistos.update(x for x in valor if isinstance(x, str))
    if con_detalle:
        import json
        import pyarrow as pa

        for elemento in app.get("arrow_data_frame"):
            proto = elemento.proto
            tabla = pa.ipc.open_stream(proto.data).read_all().to_pandas()
            configuracion = json.loads(proto.columns or "{}")
            for columna in tabla:
                config = configuracion.get(str(columna)) or {}
                vistos.add(config.get("label") or str(columna))
                if config.get("help"):
                    vistos.add(config["help"])
                vistos.update(v for v in tabla[columna] if isinstance(v, str))
        for elemento in app.get("plotly_chart"):
            figura = json.loads(elemento.proto.spec)
            layout = figura.get("layout", {})
            for clave in ("title", "xaxis", "yaxis", "legend", "coloraxis"):
                elemento = layout.get(clave, {})
                titulo = elemento if clave == "title" else elemento.get("title", {})
                if isinstance(titulo, dict) and titulo.get("text"):
                    vistos.add(titulo["text"])
            for anotacion in layout.get("annotations", []):
                if anotacion.get("text"):
                    vistos.add(anotacion["text"])
            for serie in figura.get("data", []):
                for k in ("name", "hovertemplate", "text"):
                    valor = serie.get(k)
                    if isinstance(valor, str):
                        vistos.add(valor)
                    elif isinstance(valor, list):
                        vistos.update(v for v in valor if isinstance(v, str))
    return vistos


_SECCIONES = {
    "hoy": ("📍  ¿Cómo vamos?", "📍  How are we doing?"),
    "equipo": ("👥  ¿Quién va bien?", "👥  Who is doing well?"),
    "porque": ("🔍  ¿Por qué pasó?", "🔍  Why did it happen?"),
    "hacer": ("🎯  ¿Qué hacemos?", "🎯  What do we do?"),
    "seguir": ("📋  ¿Se está haciendo?", "📋  Is it getting done?"),
    "datos": ("🗂️  Tus datos", "🗂️  Your data"),
}


def _sin_excepcion(app, paso):
    if app.exception:
        raise AssertionError(f"{paso}: {app.exception[0].message}")


def recorrer(lengua, comprobar=True, solo_lecturas=False, *, secciones=None, nivel="Analista", libro=None,
             con_detalle=False):
    """Recorre el panel completo o las secciones indicadas usando la misma ruta de carga."""
    from streamlit.testing.v1 import AppTest
    from core import db_engine, version

    # AppTest ejecuta las pantallas clásicas. Se lee el Excel por el mismo
    # cargador de la app y se inyecta el libro cuando el flujo ya llegó al panel.
    codigo = (
        f"exec(open({str(RAIZ / 'app.py')!r}, encoding='utf-8').read())\n"
    )
    from ui.components import escena
    from core.loader import load_workbook

    original = escena.disponible
    base_configurada = db_engine.is_configured
    # El archivo principal descarta módulos si cambia el commit desplegado.
    # El recorrido local prueba el mismo commit durante todas sus corridas.
    sys._analista_commit = version.commit_actual() or ""
    anterior = os.environ.get("ANALISTA_INFORMES")
    with tempfile.TemporaryDirectory(prefix="analista-r19-") as carpeta:
        os.environ["ANALISTA_INFORMES"] = carpeta
        escena.disponible = lambda: False
        db_engine.is_configured = lambda: False
        try:
            app = AppTest.from_string(codigo, default_timeout=240)
            # AppTest llama los `format_func` de los widgets desde ESTE hilo (no el de la app): el idioma de
            # la prueba tiene que ser el mismo que el de la app o ve «☀️ Claro» entre opciones en inglés.
            from core.idioma import fijar_idioma
            fijar_idioma(lengua)
            if lengua == "en":
                app.query_params["lang"] = "en"
            app.run()
            _sin_excepcion(app, "Portada")
            ingles = lengua == "en"
            if comprobar:
                check(f"{lengua}: URL y portada", app.session_state["idioma"] == lengua
                      and app.button(key="landing_start_btn").label == ("Get started →" if ingles else "Comenzar →")
                      and list(app.radio(key="idioma_portada").options) == ["ES", "EN"])
            yield "Portada", _textos(app)
            app.button(key="landing_start_btn").click().run()
            _sin_excepcion(app, "Modos")
            if comprobar:
                check(f"{lengua}: elección de modo", app.button(key="choose_completo").label
                      == ("🧭 Open Full analysis" if ingles else "🧭 Ir a Análisis Completo"))
            yield "Modos", _textos(app)
            app.button(key="choose_completo").click().run()
            _sin_excepcion(app, "Panel sin archivo")
            yield "Panel sin archivo", _textos(app)
            app.session_state["workbook"] = libro if libro is not None else load_workbook(archivo())
            app.session_state["view_mode"] = nivel
            if solo_lecturas:
                from core.historial import memoria_vacia
                from core.mis_alertas import nueva_regla

                memoria = memoria_vacia()
                memoria["alertas"].append(nueva_regla("Region", "cumplimiento_mes", "<", 1.0))
                app.session_state["analista_memoria"] = memoria
            app.run()
            _sin_excepcion(app, "Panel con archivo")
            if comprobar:
                check(f"{lengua}: barra lateral, Settings y encabezados", any(
                    ("Dataset ready" if ingles else "Base lista") in m.value for m in app.markdown
                ) and ("Settings" if ingles else "Ajustes") in _textos(app)
                      and app.selectbox(key="selector_hoja").value == "Sales"
                      and list(app.radio(key="view_mode_radio").options)
                      == (["Executive", "Analyst"] if ingles else ["Ejecutivo", "Analista"]))
                check(f"{lengua}: menú superior", app.button(key="top_asistente").label
                      == ("Assistant" if ingles else "Asistente")
                      and app.button(key="top_exportar").label == ("Export" if ingles else "Exportar"))
            yield "Inicio" if solo_lecturas else "Panel con archivo", _textos(app, con_detalle=solo_lecturas)

            vistas = 0
            for sid, etiquetas in _SECCIONES.items():
                if secciones is not None and sid not in secciones:
                    continue
                if solo_lecturas and sid not in {"hoy", "equipo", "hacer"}:
                    continue
                boton = app.button(key="nav_sec_" + sid)
                if comprobar:
                    check(f"{lengua}: sección {sid}", boton.label == nombre(etiquetas[ingles]))
                boton.click().run()
                _sin_excepcion(app, sid)
                pestanas = [b.key for b in app.button if str(b.key).startswith("nav_btn_")]
                for clave in pestanas:
                    if solo_lecturas and app.button(key=clave).label not in {
                            "Monthly board", "Month progress", "My alerts", "Forecast", "How each one is doing"}:
                        continue
                    app.button(key=clave).click().run()
                    vista = app.session_state["nav_vista"]
                    _sin_excepcion(app, vista)
                    if comprobar:
                        etiqueta = nombre(CATALOGO[vista] if ingles else vista)
                        textos = _textos(app)
                        check(f"{lengua}: {vista}", app.button(key=clave).label == etiqueta
                              and app.button(key="nav_ruta_inicio").label == ("Home" if ingles else "Inicio")
                              and any(f'>{escape(etiqueta)}</b>' in x and 'ruta-vista' in x for x in textos)
                              and any(('>Step ' if ingles else '>Paso ') in x and 'pie-paso' in x for x in textos))
                    yield vista, _textos(app, con_detalle=solo_lecturas or con_detalle)
                    vistas += 1
            if solo_lecturas or secciones is not None:
                return
            if comprobar:
                check(f"{lengua}: recorrido por las seis secciones", vistas >= 18)
            for clave in ("top_asistente", "top_exportar"):
                app.button(key=clave).click().run()
                _sin_excepcion(app, clave)
                if comprobar:
                    check(f"{lengua}: volver desde {clave}", app.button(key="nav_volver").label
                          == ("← Back" if ingles else "← Volver"))
                yield clave, _textos(app)
                app.button(key="nav_volver").click().run()
            if comprobar and ingles:
                from core.compromisos import nuevo
                from core.historial import memoria_vacia

                memoria = memoria_vacia()
                hoja = app.session_state["workbook"]["sheets"]["Sales"]
                memoria["compromisos"].append(nuevo(
                    "libre", "", "Review coverage", "Taylor Person 00", "2027-01-31",
                    hoja["processed"], hoja["profile"]["schema"], "Revenue",
                ))
                app.session_state["analista_memoria"] = memoria
                app.text_input(key="guardar_nombre").set_value("My report")
                app.button(key="guardar_btn").click().run()
                _sin_excepcion(app, "Guardar informe")
                vista_previa = app.session_state["nav_vista"]
                app.radio(key="idioma_ajustes").set_value("es").run()
                fijar_idioma("es")
                _sin_excepcion(app, "Cambiar idioma")
                check("Cambiar idioma guarda URL, vista y memoria", app.query_params["lang"] in ("es", ["es"])
                      and app.session_state["idioma"] == "es" and app.session_state["analista_memoria"] == memoria
                      and app.session_state["nav_vista"] == vista_previa)
                informes = [b.key for b in app.button if str(b.key).startswith("guardado_abrir_")]
                app.button(key=informes[0]).click().run()
                _sin_excepcion(app, "Reabrir informe")
                check("El mismo informe abre en el otro idioma", app.session_state["workbook"]["guardado"]["nombre"]
                      == "My report" and app.selectbox(key="selector_hoja").value == "Sales")
        finally:
            fijar_idioma("es")
            escena.disponible = original
            db_engine.is_configured = base_configurada
            if anterior is None:
                os.environ.pop("ANALISTA_INFORMES", None)
            else:
                os.environ["ANALISTA_INFORMES"] = anterior


def main():
    motor()
    graficos()
    if "--solo-motor" not in sys.argv:
        formatos_y_cache()
        for lengua in ("es", "en"):
            for _ in recorrer(lengua):
                pass


if __name__ == "__main__":
    main()
