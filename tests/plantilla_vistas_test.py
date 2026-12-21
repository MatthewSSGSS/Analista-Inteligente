"""La plantilla de lectura en Avance del mes, Mes a mes, A fondo, Mis alertas, Descripción,
Anomalías, Finanzas, Proyección y Canales.

Las cuatro vistas cuentan lo suyo igual (conclusión, cifras, gráficos con su «qué dice», qué
hacer y el detalle plegado; ui/components/plantilla.py). Lo que arriba se resume tiene que
salir de los mismos motores de siempre, no de otra cuenta:

- Avance del mes (`core/resumen_dia.lectura_del_avance`): el titular es el del tablero con
  los mismos ajustes; el desglose cuenta el grupo completo; «Qué hacer» pide a cada atrasado
  exactamente el «falta por día» de `como_vamos`, primero a quien más le falta.
- Mes a mes (`core/historial.lectura_mes_a_mes`): las cifras = los conteos de `comparar`.
- A fondo (`core/profundo.lectura_a_fondo`): las cifras = los hallazgos; volumen + mezcla +
  precio = el cambio.
- Mis alertas (`core/mis_alertas.lectura_alertas`): saltaron / casos = lo que da `evaluar`.
- Descripción (`core/descripcion.lectura_descriptiva`): el total y el promedio de los meses
  completos son la suma a mano; el mes a medias no entra al promedio ni a las alertas.
- Anomalías (`core/anomalies.lectura_anomalias`): cuenta las DETECTADAS y los registros
  afectados, y «de quién son» compara contra la parte de los registros de cada uno.
- Finanzas (`core/finanzas.lectura_financiera`): el margen es utilidad / ingreso del último mes
  completo (o ingreso − costo); marca dónde se gana menos contra el margen del grupo COMPLETO;
  sin costos lo dice en vez de inventar un margen.
- Proyección (`core/forecast.lectura_proyeccion`): la historia son los meses COMPLETOS (el mes
  a medias no entra como dato); el cierre del mes en curso es el de «Avance del mes»; sin
  historia suficiente lo dice en vez de dibujar meses inventados.
- Canales (`core/comercial.lectura_canales`): compara los dos últimos meses COMPLETOS (antes,
  18 días de noviembre contra octubre decían «Norte y Sur caen −46 %, es la prioridad») y mide
  la cifra principal del panel; las partes suman 100 %.

Todo texto es plano (con **negrita**): el HTML lo pone la vista y escapa todo. Y cada vista,
abierta en la app, dibuja su conclusión sin errores.
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "tests"))

from core.diagnostics import miles


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print(f"OK  {label}")


def _plano(x) -> bool:
    return "<" not in json.dumps(x, ensure_ascii=False, default=str)


def _base():
    from consola_test import _unidos
    from core.dashboard_engine import build_dashboard
    wb, _ = _unidos()
    item = wb["sheets"]["Consolidado"]
    df, schema = item["processed"], item["profile"]["schema"]
    return wb, df, schema, build_dashboard(df, item["profile"])


def test_avance(wb, df, schema, db):
    from core import como_vamos as CV
    from core.diagnostics import _fmt
    from core.resumen_dia import lectura_del_avance, metas_disponibles, resumen_del_dia
    metas, _o, _a = metas_disponibles(df, schema, "Valor venta", "Fecha", wb, "Consolidado", {})
    cv = CV.como_vamos(df, "Fecha", "Valor venta", metas, "Supervisor")
    L = lectura_del_avance(cv, "Valor venta")
    d = resumen_del_dia(df, schema, db, metas, "Valor venta", "Supervisor")
    check("avance: el titular es el del tablero con los mismos ajustes", L["titular"] == d["titular"])
    con_meta = cv["por_dim"][cv["por_dim"]["meta"].notna() & (cv["por_dim"]["meta"] > 0)]
    check("avance: el desglose cuenta y dibuja el grupo completo",
          L["por_dim"]["n"] == len(con_meta) and len(L["por_dim"]["filas"]) == min(len(con_meta), 40))
    atrasados = con_meta[con_meta["estado"].isin([CV.ATRASADO, CV.CERCA])].sort_values("falta", ascending=False)
    pedidos = [a for a in L["acciones"] if a["tono"] in ("mal", "alerta")]
    check("avance: «Qué hacer» empieza por quien más le falta",
          [a["titulo"] for a in pedidos] == [str(x) for x in atrasados["nombre"].head(len(pedidos))])
    if pedidos:
        x = atrasados.iloc[0]
        check("avance: y le pide exactamente su falta por día", f"{_fmt(x['por_dia'])} por día" in pedidos[0]["texto"])
    mejor = con_meta.sort_values("cumplimiento", ascending=False).iloc[0]
    check("avance: a quién copiarle es el más adelantado del grupo", str(mejor["nombre"]) in L["acciones"][-1]["titulo"])
    check("avance: textos planos", _plano({k: v for k, v in L.items() if k not in ("curva",)}))


def test_mes_a_mes(df, schema):
    from core import historial as H
    from core.profundo import analisis_profundo
    r = analisis_profundo(df, schema, "Valor venta")
    fotos = H.fotos_desde_datos(df, schema, r, 2)
    c = H.comparar(fotos)
    check("mes a mes: el archivo trae meses para comparar", c is not None)
    L = H.lectura_mes_a_mes(c, {H.clave_hallazgo(h): h["texto"] for h in r["hallazgos"]})
    cifras = {x["etiqueta"]: x["valor"] for x in L["cifras"]}
    check("mes a mes: problemas nuevos = los de comparar",
          cifras["Problemas nuevos"] == str(len([h for h in c["nuevos"] if h["tipo"] in H.PROBLEMAS])))
    check("mes a mes: resueltos = los de comparar",
          cifras["Resueltos"] == str(len([h for h in c["resueltos"] if h["estado"] == "resuelto"])))
    check("mes a mes: siguen abiertos = los de comparar",
          cifras["Siguen abiertos"] == str(len([h for h in c["siguen"] if h["tipo"] in H.PROBLEMAS])))
    check("mes a mes: el titular es el resumen de comparar", L["titular"] == c["resumen"])
    check("mes a mes: textos planos", _plano(L))


def test_a_fondo(df, schema):
    from core.profundo import analisis_profundo, lectura_a_fondo
    r = analisis_profundo(df, schema, "Valor venta")
    L = lectura_a_fondo(r)
    cifras = {x["etiqueta"]: x["valor"] for x in L["cifras"]}
    check("a fondo: hallazgos = los del análisis", cifras["Hallazgos"] == str(len(r["hallazgos"])))
    alta = [h for h in r["hallazgos"] if h["severidad"] == "alta" and h["tipo"] != "calidad"]
    check("a fondo: «atender ya» = los de prioridad alta", cifras["Atender ya"] == str(len(alta)) == str(L["n_alta"]))
    check("a fondo: un indicador por fila del tablero", len(L["indicadores"]) == len(r["tablero"]))
    if r.get("mezcla"):
        t = r["mezcla"]["total"]
        check("a fondo: volumen + mezcla + precio = el cambio", abs(t["volumen"] + t["mezcla"] + t["precio"] - t["cambio"])
              <= 1e-6 * max(1.0, abs(t["cambio"])))
    check("a fondo: textos planos", _plano(L))
    return r


def test_alertas(r):
    from core.mis_alertas import evaluar, lectura_alertas, sugerencias
    reglas = [dict(s, id=f"r{k}", activa=True) for k, s in enumerate(sugerencias(r))]
    res = evaluar(reglas, r)
    L = lectura_alertas(res, reglas, 0)
    disparadas = [x for x in res if x["disparos"]]
    cifras = {x["etiqueta"]: x["valor"] for x in L["cifras"]}
    check("alertas: saltaron = las que evaluar disparó", cifras["Saltaron"] == str(len(disparadas)) == str(L["n_saltaron"]))
    check("alertas: casos = la suma de disparos", cifras["Casos"] == str(sum(len(x["disparos"]) for x in disparadas)))
    check("alertas: sin reglas lo dice y no inventa", lectura_alertas([], [], 3)["estado"] == "neutro")
    check("alertas: textos planos", _plano(L))


def test_descripcion(df, schema, db):
    import pandas as pd
    from core.descripcion import lectura_descriptiva
    L = lectura_descriptiva(df, schema, db)
    cifras = {x["etiqueta"]: x for x in L["cifras"]}
    total = next(x for k, x in cifras.items() if "todo el periodo" in k)
    from core.diagnostics import _fmt
    check("descripción: el total del periodo = la suma a mano", total["valor"] == _fmt(float(df["Valor venta"].sum())))
    meses = pd.to_datetime(df["Fecha"]).dt.to_period("M")
    completos = df.groupby(meses)["Valor venta"].sum().drop(pd.Period("2026-11", "M"))
    check("descripción: el promedio por mes es el de los meses COMPLETOS (sin el de a medias)",
          cifras["Promedio por mes"]["valor"] == _fmt(float(completos.mean())))
    check("descripción: el mes a medias va rayado", L["meses"][-1]["parcial"] and not L["meses"][-2]["parcial"])
    check("descripción: el reparto es sobre el total completo", "% del total" in L["por_dim"]["filas"][0]["nota"])
    check("descripción: sin alertas que comparen el mes a medias",
          not any("incompleto" in r["texto"].lower() or r["titulo"].lower().startswith("evolución reciente")
                  for r in L["revisar"]))
    check("descripción: textos planos", _plano(L))


def test_anomalias(df, schema, db):
    from core.anomalies import lectura_anomalias
    a = db["anomalies"]
    L = lectura_anomalias(a, df, schema)
    check("anomalías: cuenta las DETECTADAS", L["n"] == len(a))
    afectados = next(x for x in L["cifras"] if x["etiqueta"] == "Registros afectados")
    check("anomalías: y los registros afectados (una fila con dos anomalías cuenta una vez)",
          afectados["valor"] == miles(a['fila'].nunique()))
    check("anomalías: «de quién son» compara con la parte de los registros",
          L["donde"] and all("% de los registros" in f["nota"] for f in L["donde"]["filas"]))
    check("anomalías: con fechas de corte (una por mes) no inventa una «carga de un día»",
          not any("cargado el" in x["titulo"] for x in L["acciones"]))
    import numpy as np
    import pandas as pd
    from core.anomalies import detect
    from core.profile import profile_sheet
    rng = np.random.default_rng(4)
    dias = pd.date_range("2026-09-01", "2026-10-31", freq="D")
    filas = [{"Fecha": d, "Tienda": t, "Ventas": float(rng.uniform(80, 120))} for d in dias for t in "ABCDE"]
    filas += [{"Fecha": pd.Timestamp("2026-10-15"), "Tienda": t, "Ventas": 5000.0} for t in "ABCDE" for _ in range(2)]
    p = profile_sheet(pd.DataFrame(filas), {"sheet_name": "V", "workbook_name": "v.xlsx"})
    dd, sc = p["processed"], p["profile"]["schema"]
    Lc = lectura_anomalias(detect(dd, sc), dd, sc)
    check("anomalías: si muchas caen el mismo día, propone revisar esa carga",
          Lc["acciones"] and Lc["acciones"][0]["titulo"] == "Revisar lo cargado el 15/10/2026")
    vacio = lectura_anomalias(a.iloc[0:0], df, schema)
    check("anomalías: sin anomalías lo dice", vacio["n"] == 0 and vacio["estado"] == "bien")
    check("anomalías: textos planos", _plano(L))


def _con_costos():
    import numpy as np
    import pandas as pd
    from core.dashboard_engine import build_dashboard
    from core.profile import profile_sheet
    rng = np.random.default_rng(1)
    n = 1500
    d = pd.DataFrame({"Fecha": pd.to_datetime("2026-01-01") + pd.to_timedelta(rng.integers(0, 320, n), unit="D"),
                      "Tienda": rng.choice(list("ABCDEFG"), n), "Cliente": [f"C{k}" for k in rng.integers(0, 60, n)],
                      "Ventas": rng.uniform(100, 1000, n)})
    d["Costo"] = d["Ventas"] * np.where(d["Tienda"] == "C", 0.92, 0.65) * rng.uniform(0.95, 1.05, n)
    p = profile_sheet(d, {"sheet_name": "V", "workbook_name": "v.xlsx"})
    return p["processed"], p["profile"]["schema"], build_dashboard(p["processed"], p["profile"])


def test_finanzas(df, schema, db):
    import pandas as pd
    from core.finanzas import lectura_financiera
    sin = lectura_financiera(df, schema, db)
    check("finanzas: sin costos lo dice, no inventa un margen",
          sin["margen"] is None and "no trae costos" in sin["texto"])
    d, sc, dbc = _con_costos()
    L = lectura_financiera(d, sc, dbc)
    meses = pd.to_datetime(d["Fecha"]).dt.to_period("M")
    octubre = d[meses == pd.Period("2026-10", "M")]
    margen = float((octubre["Ventas"] - octubre["Costo"]).sum() / octubre["Ventas"].sum())
    check("finanzas: el margen es (ingreso − costo) / ingreso del último mes COMPLETO",
          abs(L["margen"] - margen) < 1e-9 and L["mes"] == "octubre de 2026")
    check("finanzas: marca dónde se gana menos contra el margen del grupo completo",
          any(f["nombre"] == "C" and f["tono"] == "mal" for f in L["por_dim"]["filas"])
          and L["acciones"] and "C" in L["acciones"][0]["titulo"])
    check("finanzas: el mes en curso va aparte", "va a medias" in L["texto"])
    check("finanzas: textos planos", _plano({k: v for k, v in L.items() if k not in ("ingresos", "margen_meses")}))


def test_proyeccion(wb, df, schema):
    from core import como_vamos as CV
    from core.forecast import lectura_proyeccion
    from core.resumen_dia import metas_disponibles
    from presentacion_test import _ventas
    metas, _o, _a = metas_disponibles(df, schema, "Valor venta", "Fecha", wb, "Consolidado", {})
    L = lectura_proyeccion(df, schema, "Valor venta", metas)
    cv = CV.como_vamos(df, "Fecha", "Valor venta", metas[metas["_mes"].astype(str) == "2026-11"], None)
    check("proyección: el cierre del mes en curso es el de «Avance del mes»",
          abs(L["curso"]["estimado"] - cv["total"]["proyeccion"]) < 1e-6)
    check("proyección: el mes a medias no entra como historia (3 meses completos no alcanzan: lo dice)",
          not L["viable"] and "3 periodo" in L["motivo"] and not any(p["tipo"] == "futuro" for p in L["puntos"]))
    check("proyección: dibuja lo real y el mes en curso (lo que lleva y su cierre)",
          [p["tipo"] for p in L["puntos"]] == ["real", "real", "real", "en_curso"]
          and L["puntos"][-1]["lleva"] < L["puntos"][-1]["valor"])
    dv, perfil = _ventas()
    sv = perfil["schema"]
    Lv = lectura_proyeccion(dv, sv, "Ingresos")
    futuros = [p for p in Lv["puntos"] if p["tipo"] == "futuro"]
    check("proyección: con historia, los meses por venir traen su rango", Lv["viable"] and futuros
          and all(p["lo"] <= p["valor"] <= p["hi"] for p in futuros))
    check("proyección: y la historia del pronóstico son meses completos",
          Lv["res"]["periodos"] == sum(1 for p in Lv["puntos"] if p["tipo"] == "real") or Lv["res"]["periodos"] >= 12)
    check("proyección: textos planos", _plano({k: v for k, v in L.items() if k not in ("res", "atribucion", "curso")}))


def test_canales(df, schema):
    from core.comercial import lectura_canales, matriz_comercial
    m = matriz_comercial(df, schema, metrica="Valor venta")
    check("canales: compara los dos últimos meses COMPLETOS, el de a medias va aparte",
          m["periodo_label"] == "octubre de 2026" and m["periodo_anterior_label"] == "septiembre de 2026"
          and m["en_curso_label"] == "noviembre de 2026")
    norte = next(f for f in m["filas"] if f["canal"] == "Norte")
    check("canales: Norte crece (antes, con medio noviembre, «caía −50 %»)", norte["crecimiento"] > 0)
    L = lectura_canales(m)
    check("canales: las partes suman 100 % (todos los canales, no solo los dibujados)",
          abs(sum(f["participacion"] for f in m["filas"]) - 100) < 1e-6)
    check("canales: dice que el mes en curso no se compara", "va a medias" in L["texto"])
    check("canales: textos planos", _plano(L))


def test_mapa():
    """«🗺️ Georreferenciación» con municipios de Colombia: conclusión con el semáforo de TODAS las zonas,
    y la vista abre en la app con el mapa y su lectura."""
    from streamlit.testing.v1 import AppTest
    from core import territorio as T
    from territorio_test import _diario, _perfil
    df, schema = _perfil(_diario())
    ub, _meta = T.ubicar(df, schema)
    z = T.zonas(ub, "Ventas", "Suma", "municipio", "Fecha")
    L = T.lectura_mapa(z, None, T.donde_crecer(z), "Ventas")
    sem = T.semaforo(z)
    check("mapa: la conclusión cuenta el semáforo de todas las zonas",
          f"{sem['bajo']['n']} de {z['n']} zonas bajaron" in L["titular"])
    check("mapa: el mes a medias se compara al mismo corte", "al día 7" in L["cuando"])
    check("mapa: textos planos", _plano(L))
    codigo = "\n".join([
        "import sys",
        f"sys.path.insert(0, {str(RAIZ)!r})",
        f"sys.path.insert(0, {str(RAIZ / 'tests')!r})",
        "from territorio_test import _diario, _perfil",
        "from ui.georeferencing import render_georeferencing",
        "df, schema = _perfil(_diario())",
        "render_georeferencing(df, schema, None, None)",
    ])
    at = AppTest.from_string(codigo, default_timeout=240)
    at.run()
    if at.exception:
        raise AssertionError(at.exception[0].message)
    html = " ".join(str(m.value) for m in at.markdown)
    check("mapa: la vista abre con su conclusión y la lectura debajo del mapa",
          "pl-conc" in html and "Las zonas que más pesan" in html)


def _personas():
    import numpy as np
    import pandas as pd
    from core.profile import profile_sheet
    rng = np.random.default_rng(2)
    filas = []
    for nom, ape, base in (("Ana", "Gómez", 900), ("Luis", "Mora", 600), ("Juan", "Díaz", 400), ("Marta", "León", 700)):
        for d in pd.date_range("2026-06-01", "2026-09-30", freq="3D"):
            filas.append({"Nombre": nom, "Primer apellido": ape, "Fecha": d,
                          "Producto": rng.choice(["Equipo", "Plan", "Recarga"]), "Ventas": float(base * rng.uniform(.8, 1.2))})
    it = profile_sheet(pd.DataFrame(filas), {"sheet_name": "V", "workbook_name": "v.xlsx"})
    return it["processed"], it["profile"]["schema"]


def test_personas():
    """«⚔️ Comparar personas» y «🔎 Seguimiento de un caso» con nombre y apellido: abren con su conclusión,
    y el puesto se mide sobre TODO el grupo (4), no solo entre los dos."""
    from streamlit.testing.v1 import AppTest
    codigo = chr(10).join([
        "import sys", f"sys.path.insert(0, {str(RAIZ)!r})", f"sys.path.insert(0, {str(RAIZ / 'tests')!r})",
        "from plantilla_vistas_test import _personas",
        "from ui.person_compare import render_person_compare",
        "from ui.person_profile import render_person_profile",
        "import streamlit as st",
        "df, schema = _personas()",
        "render_person_compare(df, schema) if st.session_state.get('vista', 'duelo') == 'duelo' else render_person_profile(df, schema)",
    ])
    for vista in ("duelo", "caso"):
        at = AppTest.from_string(codigo, default_timeout=240)
        at.session_state["vista"] = vista
        at.run()
        if at.exception:
            raise AssertionError(f"{vista}: {at.exception[0].message}")
        html = " ".join(str(m.value) for m in at.markdown)
        check(f"personas · {vista}: abre con su conclusión y sus cifras", "pl-conc" in html and "rd-kpis" in html)
        check(f"personas · {vista}: el puesto es sobre los 4, no solo entre los dos", "de 4" in html)


def test_seguimiento_sin_mes_a_medias(df, schema):
    """«🔎 Seguimiento de un caso» no abre en alguien por «caer» con medio noviembre, ni en «(sin cruce)»."""
    from core.universal_analysis import semantic_map
    from ui.person_profile import _caso_que_pide_atencion, _datos_caso
    nombre, frase = _caso_que_pide_atencion(df, schema, "Nombre asesor", "Valor venta")
    check("seguimiento: abre en quien más cayó entre meses COMPLETOS (octubre, no noviembre a medias)",
          "octubre" in frase and "noviembre" not in frase and nombre != "(sin cruce)")
    filas = df[df["Nombre asesor"].astype(str) == nombre]
    d = _datos_caso(df, schema, "Nombre asesor", nombre, filas, "Valor venta", "persona", frase, ["Valor venta"],
                    semantic_map(schema))
    peor = next(k for k in d["kpis"] if k["clave"] == "peor")
    check("seguimiento: su peor mes no es el que va a medias", peor["detalle"] != d.get("a_medias"))


def test_estructura():
    """«🏢 Estructura» abre con su conclusión: el total contra la meta y cuántos del primer nivel van atrasados."""
    from streamlit.testing.v1 import AppTest
    codigo = chr(10).join([
        "import sys", f"sys.path.insert(0, {str(RAIZ)!r})", f"sys.path.insert(0, {str(RAIZ / 'tests')!r})",
        "from estructura_test import _archivos",
        "from core import estructura as E",
        "from ui.estructura import render_estructura",
        "libros, _ = _archivos()",
        "res = E.cruzar(libros)",
        "render_estructura(res['tabla'], res)",
    ])
    at = AppTest.from_string(codigo, default_timeout=240)
    at.run()
    if at.exception:
        raise AssertionError(at.exception[0].message)
    html = " ".join(str(m.value) for m in at.markdown)
    check("estructura: abre con su conclusión y sus cifras", "pl-conc" in html and "rd-kpis" in html)
    check("estructura: dice cuántos van atrasados", "atrasados" in html)
    check("estructura: propone metas según el potencial", "potencial" in html)
    check("estructura: ofrece el informe Excel", any("informe de la estructura" in str(x.label) for x in at.button))


def test_vistas_en_la_app():
    from streamlit.testing.v1 import AppTest
    from consola_test import _APP
    at = AppTest.from_string(_APP.format(tests=str(RAIZ / "tests"), app=str(RAIZ / "app.py")), default_timeout=240)
    at.session_state["view_mode_radio"] = "Analista"
    at.run()
    for vista in ("📆 Avance del mes", "📅 Mes a mes", "🔍 A fondo", "🔔 Mis alertas", "🧾 Descripción",
                  "🚨 Anomalías", "💵 Finanzas", "🔮 Proyección", "📈 Canales", "🎯 Qué atacar", "🔬 Analítica",
                  "🧩 Archivos unidos", "🧮 Datos", "🧹 Ordenar y corregir", "✅ Calidad del dato", "🔎 Columnas",
                  "📊 Cómo va cada uno", "🔎 Seguimiento de un caso", "🤖 Asistente IA", "⬇️ Exportar"):
        at.session_state["nav_vista"] = vista
        at.run()
        if at.exception:
            raise AssertionError(f"{vista}: {at.exception[0].message}")
        html = " ".join(str(m.value) for m in at.markdown)
        cifras = "rd-kpis" in html or vista in ("🔬 Analítica", "🤖 Asistente IA", "⬇️ Exportar")
        check(f"{vista}: abre con su conclusión y sus cifras", "pl-conc" in html and cifras)


def main():
    wb, df, schema, db = _base()
    test_avance(wb, df, schema, db)
    test_mes_a_mes(df, schema)
    r = test_a_fondo(df, schema)
    test_alertas(r)
    test_descripcion(df, schema, db)
    test_anomalias(df, schema, db)
    test_finanzas(df, schema, db)
    test_proyeccion(wb, df, schema)
    test_canales(df, schema)
    test_mapa()
    test_personas()
    test_seguimiento_sin_mes_a_medias(df, schema)
    test_estructura()
    test_vistas_en_la_app()
    print("\nPlantilla de lectura: test completado sin errores.")


if __name__ == "__main__":
    main()
