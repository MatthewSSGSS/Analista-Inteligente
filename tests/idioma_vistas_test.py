"""Las vistas de la fase 3 traducen sus lecturas y conservan las cifras."""
from __future__ import annotations

from copy import deepcopy

from clientes_datos import ventas, ventas_cohortes
from idioma_lecturas_test import _cifras, _datos, _espanol, _recorrer, _ESTADOS
from idioma_test import archivo, check, recorrer
from profundo_test import _base_con_historias

from core import anomalies, clientes, comercial, descripcion, finanzas, performance, periodos, profundo, seguimiento
from core.dashboard_engine import build_dashboard
from core.idioma import en_idioma
from core.loader import load_workbook
from core.profile import profile_sheet

_SEGMENTOS = {"activo", "dormido", "en_riesgo", "fiel", "nuevo", "perdido", "recuperado"}


def _texto(lectura, datos):
    estados = _ESTADOS | _SEGMENTOS | {"anomalías", "unidad", "registro", "total", "total_parejo", "promedio", "estado", "cumplimiento"}
    textos = (str(v) for ruta, v in _recorrer(lectura) if isinstance(v, str) and v not in estados
              and ruta[-1] not in {"codigo_foto", "clave", "origen"}
              and not (ruta[-1] in {"tipo", "estado"} and v in {"meta", "sin_datos", "en_curso", "vencido"})
              and not (ruta[-1] == "base" and v in {"año pasado", "3 meses anteriores"})
              and not (ruta[-1] == "grano" and v in {"Mes", "Trimestre", "Año", "Semana", "Día"}))
    return _espanol(textos, datos)


def _motores(motor, df, perfil, nombre):
    with en_idioma("es"):
        es = motor(df, perfil["schema"])
    with en_idioma("en"):
        en = motor(df, perfil["schema"])
    check(f"{nombre}: mismas cifras y fechas", _cifras(es) == _cifras(en))
    pendientes = _texto(en, _datos(df))
    check(f"{nombre}: cero español {pendientes}", not pendientes)
    return en


def equipo():
    df, _ = ventas()

    def cartera(datos, schema):
        resultado = clientes.analisis_clientes(datos, schema, "Valor")
        return {"clientes": resultado, "lectura": clientes.lectura_clientes(resultado)}

    en = _motores(cartera, df, profile_sheet(df)["profile"], "Clientes")
    check("El titular identifica a seis clientes dormidos",
          en["lectura"]["titular"].startswith("6 regular customers went dormant"))

    def cohortes(datos, schema):
        resultado = clientes.retencion(datos, schema, "Valor")
        return {"retencion": resultado, "lectura": clientes.lectura_retencion(resultado)}

    df, _ = ventas_cohortes()
    en = _motores(cohortes, df, profile_sheet(df)["profile"], "Retención")
    check("La retención expresa la recompra a un mes",
          "return the following month" in en["lectura"]["titular"])

    hoja = load_workbook(archivo())["sheets"]["Sales"]
    df = hoja["processed"]
    _motores(lambda d, s: seguimiento.observaciones(d, s, "Employee", "Taylor Person 00", "Revenue"),
             df, hoja["profile"], "Seguimiento")
    _motores(lambda d, s: performance.analyze(d, s, "Revenue", "Employee"),
             df, hoja["profile"], "Desempeño")


def _libro_vistas():
    libro = load_workbook(archivo())
    df = libro["sheets"]["Sales"]["processed"].copy()
    df["Nombre"] = df["Employee"].map(dict(zip(
        sorted(df["Employee"].unique()),
        ("Adriana", "Bruno", "Carolina", "Diego", "Elena", "Felipe", "Gloria", "Hugo", "Isabel"),
    )))
    df["Primer apellido"] = "Rivera"
    df["Cost"] = df["Revenue"] * .6
    libro["sheets"]["Sales"] = profile_sheet(df, {"sheet_name": "Sales", "workbook_name": "Trading.xlsx"})
    return libro


def pantallas_equipo():
    libro = _libro_vistas()
    datos = _datos(libro["sheets"]["Sales"]["processed"]) + ["Trading.xlsx", "Sales", "Sample"]
    esperadas = {"🧲 Clientes", "🔎 Seguimiento de un caso", "⚔️ Comparar personas"}
    for nivel in ("Analista", "Ejecutivo"):
        vistas = set()
        for vista, textos in recorrer("en", comprobar=False, secciones={"equipo"}, nivel=nivel,
                                      libro=deepcopy(libro), con_detalle=True):
            if vista in {"Portada", "Modos", "Panel sin archivo", "Panel con archivo"}:
                continue
            vistas.add(vista)
            pendientes = _espanol(textos, datos)
            check(f"{nivel}, {vista}: cero español {pendientes}", not pendientes)
        check(f"{nivel}: vistas del equipo", bool(vistas) and (nivel == "Ejecutivo" or esperadas <= vistas))


def causas():
    hoja = _libro_vistas()["sheets"]["Sales"]
    df, perfil = hoja["processed"], hoja["profile"]

    def a_fondo(datos, schema):
        resultado = profundo.analisis_profundo(datos, schema, "Ventas")
        return {"analisis": resultado, "lectura": profundo.lectura_a_fondo(resultado)}

    def comparar(datos, schema):
        preset = periodos.presets(datos, schema)[0]
        resultado = periodos.comparar(datos, schema, "Revenue", preset["a"], preset["b"])
        lectura = periodos.lectura_periodos(dict(resultado, preset=preset["id"]))
        return {"comparacion": resultado, "lectura": lectura}

    def canales(datos, schema):
        matriz = comercial.matriz_comercial(datos, schema, metrica="Revenue")
        return {"canales": matriz, "lectura": comercial.lectura_canales(matriz)}

    def describir(datos, schema):
        return descripcion.lectura_descriptiva(datos, schema, build_dashboard(datos, perfil))

    def anomalias(datos, schema):
        return anomalies.lectura_anomalias(anomalies.detect(datos, schema), datos, schema)

    historias = profile_sheet(_base_con_historias())
    en = _motores(a_fondo, historias["processed"], historias["profile"], "A fondo")
    check("A fondo identifica al asesor que dejó de registrar",
          any(h["titulo"].endswith("Pedro Pérez stopped reporting") for h in en["analisis"]["hallazgos"]))
    for nombre, motor in (("Comparar periodos", comparar), ("Canales", canales), ("Descripción", describir),
                          ("Anomalías", anomalias), ("Finanzas", finanzas.lectura_financiera)):
        _motores(motor, df, perfil, nombre)


def pantallas_causas():
    libro = _libro_vistas()
    datos = _datos(libro["sheets"]["Sales"]["processed"]) + ["Trading.xlsx", "Sales", "Sample"]
    comunes = {"🔍 A fondo", "🗓️ Comparar periodos", "📈 Canales"}
    esperadas = {
        "Analista": comunes | {"🧾 Descripción", "🚨 Anomalías", "💵 Finanzas"},
        "Ejecutivo": comunes | {"📋 Resumen"},
    }
    for nivel, pantallas in esperadas.items():
        vistas = set()
        for vista, textos in recorrer("en", comprobar=False, secciones={"porque"}, nivel=nivel,
                                      libro=deepcopy(libro), con_detalle=True):
            if vista in {"Portada", "Modos", "Panel sin archivo", "Panel con archivo"}:
                continue
            vistas.add(vista)
            pendientes = _espanol(textos, datos)
            check(f"{nivel}, {vista}: cero español {pendientes}", not pendientes)
        check(f"{nivel}: vistas de causas {vistas}", vistas == pantallas)


def acciones():
    from brechas_datos import datos_sembrados
    from explorador_test import _cortes_mensuales
    from planes_test import _archivo as datos_planes
    from simulador_test import _base as base_simulacion
    from core import brechas, explorador, metas_sugeridas, planes, simulador

    df, _, _ = datos_planes()
    perfil = profile_sheet(df)["profile"]
    en = _motores(lambda d, s: planes.generar(d, s, build_dashboard(d, perfil)), df, perfil, "Qué atacar")
    check("Qué atacar encuentra una jugada para RIOHACHA",
          any(p["situacion"].startswith("RIOHACHA accounts for 100% of the fall")
              for p in en["planes"]))

    df, _ = datos_sembrados()
    perfil = profile_sheet(df)["profile"]

    def mezcla(d, s):
        b = brechas.brechas(d, s, "Ventas", "Nombre asesor", "Producto", 3)
        return {"brechas": b, "lectura": brechas.lectura_brechas(b)}

    _motores(mezcla, df, perfil, "Brechas de mezcla")

    def simular(d, s):
        _, b = base_simulacion()
        sim = simulador.simular(b)
        return {"simulacion": sim, "lectura": simulador.lectura(b, sim)}

    _motores(simular, df, perfil, "Simulador")

    def metas(d, s):
        propuesta = metas_sugeridas.sugerir(d, s, "Revenue", "Employee")
        return {"metas": propuesta, "lectura": metas_sugeridas.lectura(propuesta)}

    hoja = _libro_vistas()["sheets"]["Sales"]
    _motores(metas, hoja["processed"], hoja["profile"], "Metas del próximo mes")
    df, _ = _cortes_mensuales()
    perfil = profile_sheet(df)["profile"]

    def lentes(d, s):
        from pandas import Timestamp
        a, b = Timestamp("2026-02-01"), Timestamp("2026-03-01")
        return {
            "ranking": explorador.ranking(d, s, "REGION", "ALTAS"),
            "evolucion": explorador.evolucion(d, s, "REGION", "ALTAS"),
            "periodos": explorador.periodo_vs_periodo(d, s, "REGION", "ALTAS", a, b),
            "cruzada": explorador.tabla_cruzada(d, s, "REGION", "NOMBREPUNTO", "ALTAS"),
            "cumplimiento": explorador.cumplimiento(d, s, "REGION", "EJEC RECMES0", "PPTO RECMES0"),
            "relacion": explorador.relacion(d, s, "REGION", "Inducidas", "ALTAS"),
            "distribucion": explorador.distribucion(d, s, "REGION", "ALTAS"),
        }

    with en_idioma("es"):
        es = lentes(df, perfil["schema"])
    with en_idioma("en"):
        en = lentes(df, perfil["schema"])
    # Las columnas de una comparación se rotulan con el nombre localizado del mes.
    # Su orden y las cifras de cada lente son iguales.
    for lente in es:
        check(f"Analítica, {lente}: mismas cifras", list(_cifras(es[lente]).values())
              == list(_cifras(en[lente]).values()))
    pendientes = _texto(en, _datos(df))
    check(f"Analítica: cero español {pendientes}", not pendientes)


def analitica_y_comparar_archivos():
    from streamlit.testing.v1 import AppTest
    from explorador_test import _cortes_mensuales
    from idioma_test import _textos, _sin_excepcion
    from core.idioma import fijar_idioma

    fijar_idioma("en")
    codigo = """
from core.idioma import fijar_idioma
from explorador_test import _cortes_mensuales
import ui.explorer
ui.explorer.disponible = lambda: False
fijar_idioma("en")
df, schema = _cortes_mensuales()
ui.explorer.render_explorer(df, schema)
"""
    app = AppTest.from_string(codigo, default_timeout=30).run()
    datos = _datos(_cortes_mensuales()[0])
    for lente in ("ranking", "evolucion", "periodos", "cruzada", "cumplimiento", "relacion", "distribucion"):
        app.radio(key="an__lente").set_value(lente).run()
        _sin_excepcion(app, lente)
        pendientes = _espanol(_textos(app, con_detalle=True), datos)
        check(f"Analítica, {lente}: cero español {pendientes}", not pendientes)

    codigo = """
from core.idioma import fijar_idioma
from core.comparison_engine import prepare_comparison, build_comparison
from idioma_vistas_test import _libro_vistas
from ui.comparison import render_comparison
fijar_idioma("en")
a, b = _libro_vistas(), _libro_vistas()
b["filename"] = "Trading Later.xlsx"
render_comparison(build_comparison(prepare_comparison([a, b])), show_filter_panel=False)
"""
    app = AppTest.from_string(codigo, default_timeout=30).run()
    _sin_excepcion(app, "Comparar archivos")
    datos = _datos(_libro_vistas()["sheets"]["Sales"]["processed"]) + ["Trading.xlsx", "Trading Later.xlsx"]
    pendientes = _espanol(_textos(app, con_detalle=True), datos)
    check(f"Comparar archivos: cero español {pendientes}", not pendientes)


def mapa_con_ubicaciones():
    from streamlit.testing.v1 import AppTest
    from territorio_test import _diario, _perfil
    from idioma_test import _textos, _sin_excepcion
    from core import territorio

    codigo = """
from core.idioma import fijar_idioma
from territorio_test import _diario, _perfil
from ui.georeferencing import render_georeferencing
fijar_idioma("en")
df, schema = _perfil(_diario())
render_georeferencing(df, schema)
"""
    app = AppTest.from_string(codigo, default_timeout=45).run()
    _sin_excepcion(app, "Georreferenciación con ubicaciones")
    datos = _datos(_perfil(_diario())[0])
    datos += list(territorio.municipios()["municipio"]) + list(territorio.departamentos()["departamento"])
    datos.sort(key=len, reverse=True)
    pendientes = _espanol(_textos(app, con_detalle=True), datos)
    check(f"Georreferenciación con ubicaciones: cero español {pendientes}", not pendientes)


def pantallas_acciones():
    libro = _libro_vistas()
    datos = _datos(libro["sheets"]["Sales"]["processed"]) + ["Trading.xlsx", "Sales", "Sample"]
    for nivel in ("Analista", "Ejecutivo"):
        vistas = set()
        for vista, textos in recorrer("en", comprobar=False, secciones={"hacer"}, nivel=nivel,
                                      libro=deepcopy(libro), con_detalle=True):
            if vista in {"Portada", "Modos", "Panel sin archivo", "Panel con archivo"}:
                continue
            vistas.add(vista)
            pendientes = _espanol(textos, datos)
            check(f"{nivel}, {vista}: cero español {pendientes}", not pendientes)
        check(f"{nivel}: vistas de acciones {vistas}", len(vistas) >= 3)


def actividad():
    from core import compromisos, historial, mensajes
    from core.resumen_dia import metas_disponibles

    hoja = _libro_vistas()["sheets"]["Sales"]
    df, perfil = hoja["processed"], hoja["profile"]

    def mensajes_y_lectura(d, s):
        metas = metas_disponibles(d, s, "Revenue", "Date")[0]
        m = mensajes.mensajes_del_dia(d, s, metas, "Revenue", "Employee", build_dashboard(d, perfil))
        return {"mensajes": m, "lectura": mensajes.lectura_mensajes(m)}

    en = _motores(mensajes_y_lectura, df, perfil, "Mensajes del día")
    check("El mensaje grupal muestra el estado de su equipo",
          "On track:" in en["mensajes"]["grupo"]["texto"])

    ventas_df, _ = ventas()
    hoja = profile_sheet(ventas_df)
    df, perfil = hoja["processed"], hoja["profile"]

    def acuerdos(d, s):
        propuestas = compromisos.sugeridos(d, s, "Valor")
        fecha = str(d["Fecha"].min().date())
        c = {"tipo": "cliente", "objetivo": "Cliente 001", "columna": "Cliente",
             "creado": fecha, "vence": fecha, "metrica": "Valor"}
        resultado = compromisos.evaluar(c, d, s)
        return {"propuestas": propuestas, "resultado": resultado, "lectura": compromisos.lectura([resultado])}

    en = _motores(acuerdos, df, perfil, "Compromisos")
    check("El compromiso indica cuánto volvió a comprar el cliente", en["resultado"]["resultado"].startswith("Bought again:"))
    s = perfil["schema"]
    with en_idioma("es"):
        p = compromisos.sugeridos(df, s, "Valor")[0]
        c = compromisos.nuevo(p["tipo"], p["objetivo"], p["que"], p["responsable"],
                              "2026-12-31", df, s, "Valor", p["columna"], propuesta=p["propuesta"])
    with en_idioma("en"):
        check("La propuesta se conserva como datos y se redacta en el idioma activo",
              not c["que"] and compromisos.texto_acuerdo(c).startswith("Call "))
        check("El compromiso antiguo conserva su texto",
              compromisos.texto_acuerdo({"que": "Llamar a la tienda."}) == "Llamar a la tienda.")

    hoja = profile_sheet(_base_con_historias())

    def meses(d, s):
        r = profundo.analisis_profundo(d, s)
        fotos = historial.fotos_desde_datos(d, s, r)
        c = historial.comparar(fotos)
        return {"fotos": fotos, "comparacion": c, "lectura": historial.lectura_mes_a_mes(c)}

    en = _motores(meses, hoja["processed"], hoja["profile"], "Mes a mes")
    check("La comparación mensual muestra desde qué informe cambió",
          en["lectura"]["titular"].startswith("Compared with the September 2026 report:"))
    check("Las fotos nuevas conservan los códigos y los datos de los hallazgos",
          all("titulo" not in h and "accion" not in h for f in en["fotos"] for h in f["hallazgos"]))


def pantallas_actividad():
    libro = _libro_vistas()
    datos = _datos(libro["sheets"]["Sales"]["processed"]) + ["Trading.xlsx", "Sales", "Sample"]
    esperadas = {"📨 Mensajes del día", "✅ Compromisos", "📅 Mes a mes"}
    for nivel in ("Analista", "Ejecutivo"):
        vistas = set()
        for vista, textos in recorrer("en", comprobar=False, secciones={"seguir"}, nivel=nivel,
                                      libro=deepcopy(libro), con_detalle=True):
            if vista in {"Portada", "Modos", "Panel sin archivo", "Panel con archivo"}:
                continue
            vistas.add(vista)
            pendientes = _espanol(textos, datos)
            check(f"{nivel}, {vista}: cero español {pendientes}", not pendientes)
        check(f"{nivel}: vistas de actividad {vistas}", bool(vistas) and (nivel == "Ejecutivo" or esperadas <= vistas))


def preparar_datos():
    from core import depurar, organizar
    from core.cleaner import clean
    from pickle import dumps, loads

    hoja = _libro_vistas()["sheets"]["Sales"]
    df = hoja["processed"].copy()
    df["Currency"] = "COP"
    perfil = profile_sheet(df)["profile"]
    en = _motores(lambda d, s: depurar.lectura(d, s, None, "Revenue"), df, perfil, "Qué usar")
    sugerencia = next(f["sugerencia"] for f in en["sugeridas"] if f["columna"] == "Currency")
    check("Qué usar señala una columna constante", "Every row has the same value" in sugerencia)

    _motores(organizar.revisar, df, perfil, "Ordenar y corregir")
    with en_idioma("es"):
        _, avisos = clean(df.iloc[:3].loc[:, ["Revenue", "Cost"]].astype(float))
        guardados = dumps(avisos)
    with en_idioma("en"):
        recuperados = loads(guardados)
        check("Las notas de limpieza se muestran en el idioma elegido al reabrir",
              any("converted to integers" in str(nota) for nota in recuperados))


def _libro_datos():
    from core.consolidar import consolidar, libro_consolidado

    a, b = _libro_vistas(), _libro_vistas()
    b["filename"] = "Trading Later.xlsx"
    libro = libro_consolidado(consolidar([a, b]))
    libro["sheets"]["Archive"] = deepcopy(a["sheets"]["Sales"])
    return libro


def pantallas_datos():
    libro = _libro_datos()
    datos = ["Trading.xlsx", "Trading Later.xlsx", "Sales", "Sample", "Archive", "Consolidado", "Metas vs real"]
    for hoja in libro["sheets"].values():
        datos.extend(_datos(hoja["processed"]))
    datos.sort(key=len, reverse=True)
    esperadas = {"⏰ Automático", "🧩 Archivos unidos", "🔗 ¿De dónde sale?", "⚖️ ¿Por qué no cuadra?", "✂️ Qué usar del archivo", "🧮 Datos", "🧹 Ordenar y corregir",
                 "✅ Calidad del dato", "🔎 Columnas", "🗂️ Varias hojas"}
    for nivel in ("Analista", "Ejecutivo"):
        vistas = set()
        for vista, textos in recorrer("en", comprobar=False, secciones={"datos"}, nivel=nivel,
                                      libro=deepcopy(libro), con_detalle=True):
            if vista in {"Portada", "Modos", "Panel sin archivo", "Panel con archivo"}:
                continue
            vistas.add(vista)
            pendientes = _espanol(textos, datos)
            check(f"{nivel}, {vista}: cero español {pendientes}", not pendientes)
        check(f"{nivel}: vistas de datos {vistas}", esperadas <= vistas)


def catalogo_imagenes_y_seguimiento():
    from streamlit.testing.v1 import AppTest
    from idioma_test import _sin_excepcion, _textos
    from core.idioma import fijar_idioma

    fijar_idioma("en")
    codigo = """
import pandas as pd
import streamlit as st
from core.dataset_mode import detect_dataset_mode
from core.idioma import aviso, fijar_idioma
from core.profile import profile_sheet
from ui.catalog import render_catalog
from ui.imagenes import render_imagenes
from ui.tracking import render_tracking

fijar_idioma("en")
catalogo = pd.DataFrame({"Product": ["Paper", "Binder", "Ink"], "Price": [8, 10, 12]})
hoja = profile_sheet(catalogo)
schema = hoja["profile"]["schema"]
render_catalog(hoja["processed"], schema, detect_dataset_mode(hoja["processed"], schema))
from base64 import b64decode
img = {"id": "test", "bytes": b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwC"
       "AAAAC0lEQVR42mP8/x8AAwMCAO+aCZkAAAAASUVORK5CYII="), "seccion": "Results", "hoja": "Sales"}
st.session_state.ocr_resultados = {"test": {
    "tipo": "tabla", "ancha": pd.DataFrame({"Product": ["Paper"], "January": [10]}),
    "periodos": {"January": "2026-01"}, "avisos": [aviso("Se leyeron {filas} filas × {meses} meses.",
                                                       filas=1, meses=1)]}}
render_imagenes({"imagenes": [img], "sheets": {"Sales": hoja}})
long = pd.DataFrame([{
    "person_key": "alex", "person_id": "101", "person_name": "Alex Green", "supervisor": "Sam Gray",
    "source_file": "Sales.xlsx", "source_sheet": "Sales", "period": pd.Timestamp(2026, mes, 1),
    "column": "Revenue", "value": str(mes * 100), "concept": "revenue",
    "upload_batch": "test", "match_confidence": "alta"} for mes in range(1, 5)])
render_tracking(long)
"""
    app = AppTest.from_string(codigo, default_timeout=30).run()
    _sin_excepcion(app, "Catálogo, imágenes y seguimiento consolidado")
    datos = ["Paper", "Binder", "Ink", "Product", "Price", "Revenue", "Results", "Sales", "Sales.xlsx",
             "Alex Green", "Sam Gray", "January"]
    pendientes = _espanol(_textos(app, con_detalle=True), datos)
    check(f"Catálogo, imágenes y seguimiento consolidado: cero español {pendientes}", not pendientes)


def espacios_del_catalogo():
    """«excluded.November»: a la traducción le faltaba el espacio final de su clave y las frases salían pegadas."""
    from core.textos import CATALOGO
    unidades = {" M", " mil", " mil M"}  # En inglés van pegadas a la cifra: «1.6B».
    malos = [k for k, v in CATALOGO.items() if k not in unidades and (k[:1].isspace() != v[:1].isspace() or k[-1:].isspace() != v[-1:].isspace())]
    check(f"las traducciones conservan los espacios de los bordes {malos}", not malos)


def sin_envolver():
    """«Qué hacer» estaba en el catálogo, pero Mes a mes lo dibujaba sin `t()` y salía en español."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "herramientas"))
    from textos_sin_traducir import sin_envolver as buscar

    hallados = buscar()
    check(f"ningún texto del catálogo se dibuja sin t() {hallados}", not hallados)


if __name__ == "__main__":
    espacios_del_catalogo()
    sin_envolver()
    equipo()
    pantallas_equipo()
    causas()
    pantallas_causas()
    acciones()
    pantallas_acciones()
    analitica_y_comparar_archivos()
    mapa_con_ubicaciones()
    actividad()
    pantallas_actividad()
    preparar_datos()
    pantallas_datos()
    catalogo_imagenes_y_seguimiento()

