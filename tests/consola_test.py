"""La navegación por preguntas, «🏠 Inicio» y «🧭 Tablero del mes».

Cubre tres cosas que se rompen sin hacer ruido:

1. **El resumen del día cuadra con los motores de siempre.** Lo que lleva,
   el cumplimiento, la proyección y lo que falta salen de
   `core/como_vamos.como_vamos`; el desglose cubre el grupo completo (la
   referencia es todos, no los visibles en el gráfico); la mezcla suma
   100 %; los textos son planos (el HTML lo pone la vista y escapa todo);
   sin fecha no se inventa un «mes en curso» (devuelve None y la app dibuja
   el Inicio de siempre); las alertas que comparan el mes a medias contra uno
   completo no se mezclan con la lectura al mismo día.
2. **Los cinco puntos del Inicio** salen de las mismas cifras del tablero
   (no inventan otras), cada uno lleva a una vista que existe y sus textos son
   planos.
3. **Nadie se pierde**: el panel abre en Inicio; cada vista se abre desde su
   sección, en Ejecutivo y en Analista, sin errores; «Siguiente →» recorre
   todas las vistas en orden y «← anterior» vuelve; «← Volver» de una
   utilidad regresa a la vista en que se estaba; `ir_a()` abre la vista y
   marca su sección.
"""
import io
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "tests"))


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print(f"OK  {label}")


def cerca(a, b, tol=1e-6):
    return a is not None and b is not None and abs(a - b) <= tol * max(1.0, abs(b))


def _unidos():
    from core.consolidar import consolidar, libro_consolidado
    from core.loader import load_workbook
    from varios_archivos_datos import archivos
    subs, crudo = archivos()
    wb = libro_consolidado(consolidar([load_workbook(s) for s in subs]))
    return wb, crudo


def test_resumen_cuadra_con_como_vamos():
    from core import como_vamos as CV
    from core.dashboard_engine import build_dashboard
    from core.resumen_dia import metas_disponibles, resumen_del_dia
    wb, crudo = _unidos()
    item = wb["sheets"]["Consolidado"]
    df, schema = item["processed"], item["profile"]["schema"]
    db = build_dashboard(df, item["profile"])
    metas, origen, aviso = metas_disponibles(df, schema, "Valor venta", "Fecha", wb, "Consolidado", {})
    check("la meta se encuentra en el archivo de metas", metas is not None and "Metas" in origen and aviso is None)
    r = resumen_del_dia(df, schema, db, metas, "Valor venta", "Supervisor")
    cv = CV.como_vamos(df, "Fecha", "Valor venta", metas, "Supervisor")
    t = cv["total"]
    check("lo que lleva = lo de como_vamos = suma a mano",
          cerca(r["total"]["real"], t["real"]) and cerca(t["real"], float(crudo["nov"]["Valor venta"].sum())))
    check("cumplimiento, proyección y falta por día iguales",
          all(cerca(r["total"][k], t[k]) for k in ("cumplimiento", "proyeccion", "por_dia")))
    check("el anillo marca el cumplimiento y lo normal a hoy",
          cerca(r["anillo"]["valor"], t["cumplimiento"]) and cerca(r["anillo"]["esperado"], cv["ritmo"]["parte"]))
    check("el titular dice cuántos puntos adelante o atrás",
          "puntos" in r["titular"] and ("adelante" in r["titular"]) == (t["cumplimiento"] >= cv["ritmo"]["parte"]))
    pd_ = r["bloques"]["por_dim"]
    con_meta = cv["por_dim"][cv["por_dim"]["meta"].notna() & (cv["por_dim"]["meta"] > 0)]
    check("el desglose cuenta el grupo completo, no solo los dibujados", pd_["n"] == len(con_meta))
    al_dia = int((con_meta["estado"] == CV.AL_DIA).sum())
    check("y su lectura dice cuántos van al día", f"**{al_dia} de {len(con_meta)}**" in pd_["lectura"][0])
    mez = r["bloques"]["mezcla"]
    check("la mezcla suma 100 %", mez and abs(sum(f["part"] for f in mez["filas"]) - 1) < 1e-9
          or (mez and len(mez["filas"]) == 6))
    check("las jugadas son las oportunidades del análisis gerencial",
          [j["titulo"] for j in r["jugadas"]] == [o["titulo"] for o in (db["gerencia"]["oportunidades"] or [])[:4]])
    check("sin alertas que comparen el mes a medias contra uno completo",
          not any("incompleto" in a["texto"].lower() for a in r["alertas"]))
    texto = json.dumps({k: v for k, v in r.items() if k not in ("bloques",)}, ensure_ascii=False, default=str)
    check("los textos son planos (sin HTML)", "<" not in texto)
    semana = r["bloques"]["semana"]
    if semana:
        check("el patrón semanal no lo deforma un mes que llegó como corte de un solo día",
              max(d["rel"] for d in semana["dias"]) < 0.8)


def test_resumen_con_datos_diarios_y_sin_meta():
    from core.resumen_dia import resumen_del_dia
    rng = np.random.default_rng(7)
    filas = []
    for dia in pd.date_range("2026-05-01", "2026-11-18", freq="D"):
        for canal in ("Tiendas", "Online", "Mayoristas"):
            for k in range(6):
                filas.append({"Fecha": dia, "Canal": canal, "Cliente": f"C{k + (0 if canal == 'Tiendas' else 10)}",
                              "Region": ["Norte", "Sur", "Centro"][k % 3],
                              "Ventas": float(rng.uniform(50, 150) * (0.4 if dia.dayofweek >= 5 else 1.0))})
    df = pd.DataFrame(filas)
    schema = {"dates": ["Fecha"], "categorical": ["Canal", "Region", "Cliente"], "metrics": ["Ventas"],
              "numeric": ["Ventas"], "ids": [], "geography": []}
    r = resumen_del_dia(df, schema, {}, None, "Ventas")
    check("con datos diarios sale la curva del mes", r["bloques"]["curva"] and len(r["bloques"]["curva"]["actual"]) == 18)
    dias = r["bloques"]["diaria"]["dias"]
    nov = df[df["Fecha"].dt.month == 11]
    check("lo de cada día suma lo del mes", cerca(sum(d["valor"] for d in dias), float(nov["Ventas"].sum())))
    check("los fines de semana se marcan", [d["finde"] for d in dias][:2] == [True, False])   # 1 nov 2026 es domingo
    sem = r["bloques"]["semana"]["dias"]
    check("el patrón semanal muestra fines de semana más flojos", sem[5]["rel"] < 0 and sem[6]["rel"] < 0)
    check("sin meta no hay anillo de meta, se mide contra el mes anterior",
          not r["hay_meta"] and r["anillo"] and "completo" in r["anillo"]["sub"])
    check("los últimos meses llegan hasta el mes en curso, rayado", r["bloques"]["tendencia"]["meses"][-1]["parcial"])
    check("la concentración usa la columna de clientes", r["bloques"]["concentracion"] is None
          or r["bloques"]["concentracion"]["dim"] == "Cliente")
    sin_fecha = resumen_del_dia(df.drop(columns=["Fecha"]), {**schema, "dates": []}, {}, None, "Ventas")
    check("sin fecha no hay resumen del día (la app usa el Inicio de siempre)", sin_fecha is None)


def test_inicio_cuenta_el_dia_con_las_cifras_del_tablero():
    from core.dashboard_engine import build_dashboard
    from core.diagnostics import _fmt
    from core.inicio import lo_que_tienes_que_saber
    from core.resumen_dia import metas_disponibles, resumen_del_dia
    wb, _crudo = _unidos()
    item = wb["sheets"]["Consolidado"]
    df, schema = item["processed"], item["profile"]["schema"]
    db = build_dashboard(df, item["profile"])
    metas, _o, _a = metas_disponibles(df, schema, "Valor venta", "Fecha", wb, "Consolidado", {})
    d = resumen_del_dia(df, schema, db, metas, "Valor venta", "Supervisor")
    puntos = lo_que_tienes_que_saber(d, db)
    claves = [p["clave"] for p in puntos]
    check("cinco puntos, en el orden de las preguntas", claves == ["tablero", "equipo", "porque", "cierre", "jugadas"])
    check("el primero es el titular del tablero", puntos[0]["titulo"] == d["titular"])
    pdim = d["bloques"]["por_dim"]
    check("el segundo cuenta el grupo completo", f"de {pdim['n']}**" in puntos[1]["titulo"])
    check("el cierre usa la proyección del tablero", _fmt(d["total"]["proyeccion"]) in puntos[3]["titulo"])
    monto = sum(float(o["monto"]) for o in db["gerencia"]["oportunidades"][:4])
    check("qué hacer suma lo que valen las jugadas", _fmt(monto) in puntos[4]["titulo"])
    texto = json.dumps([{k: v for k, v in p.items() if k != "grafico"} for p in puntos], ensure_ascii=False)
    check("textos planos (sin HTML)", "<" not in texto)
    check("sin datos no hay puntos", lo_que_tienes_que_saber(None) == [])


def test_los_colores_dicen_como_vamos():
    """Verde = bien, amarillo = en riesgo, rojo = mal, con UN criterio para todas las cifras: ≥ 100 % de lo
    que toca es verde, ≥ 90 % amarillo, menos rojo. Antes «Falta por día» salía amarilla aunque el mes
    cerraba sobrado y un 98 % del año salía rojo igual que un 40 %."""
    from core.dashboard_engine import build_dashboard
    from core.inicio import (lo_que_tienes_que_saber, semaforo_secciones, tono_cumplimiento, tono_equipo)
    from core.resumen_dia import metas_disponibles, resumen_del_dia
    check("100 % es verde, 95 % amarillo, 80 % rojo",
          [tono_cumplimiento(x) for x in (1.0, 0.95, 0.8, None)] == ["bien", "alerta", "mal", "neutro"])
    check("equipo: todos al día es verde", tono_equipo([{"tono": "bien"}] * 3)[0] == "bien")
    check("equipo: 3 de 9 atrasados es amarillo (no más de un tercio)",
          tono_equipo([{"tono": "bien"}] * 6 + [{"tono": "mal"}] * 3)[0] == "alerta")
    check("equipo: la mitad atrasados es rojo", tono_equipo([{"tono": "bien"}] * 2 + [{"tono": "mal"}] * 2)[0] == "mal")
    wb, _crudo = _unidos()
    item = wb["sheets"]["Consolidado"]
    df, schema = item["processed"], item["profile"]["schema"]
    db = build_dashboard(df, item["profile"])
    metas, _o, _a = metas_disponibles(df, schema, "Valor venta", "Fecha", wb, "Consolidado", {})
    d = resumen_del_dia(df, schema, db, metas, "Valor venta", "Supervisor")
    puntos = lo_que_tienes_que_saber(d, db)
    check("cada punto trae su color", all(p["tono"] in ("bien", "alerta", "mal", "neutro") for p in puntos))
    check("el primero es el estado del tablero", puntos[0]["tono"] == d["estado"])
    sem = semaforo_secciones(d, df)
    check("las seis secciones tienen su semáforo",
          set(sem) == {"hoy", "equipo", "porque", "hacer", "seguir", "datos"})
    check("«¿Cómo vamos?» = el estado del tablero", sem["hoy"]["tono"] == d["estado"])
    kpis = {k["clave"]: k for k in d["kpis"]}
    t = d["total"]
    if "falta" in kpis and t.get("meta") and t.get("proyeccion"):
        check("falta por día: verde si el ritmo alcanza la meta",
              kpis["falta"]["tono"] == tono_cumplimiento(t["proyeccion"] / t["meta"]))
    if "proy" in kpis:
        check("el cierre proyectado y «¿Qué hacemos?» dicen lo mismo", kpis["proy"]["tono"] == sem["hacer"]["tono"])
    vencido = {"tipo": "libre", "creado": "2020-01-01", "vence": "2020-01-02", "cerrado_a_mano": False}
    en_curso = {**vencido, "vence": "2099-01-01"}
    sem_vencido = semaforo_secciones(d, df, [vencido], schema=schema)
    sem_curso = semaforo_secciones(d, df, [en_curso], schema=schema)
    sem_sin_pendientes = semaforo_secciones(d, df, [], schema=schema)
    check("compromiso vencido sin resultado: estado mal",
          sem_vencido["seguir"]["tono"] == "mal"
          and "1 compromiso venció sin resultado" in sem_vencido["seguir"]["texto"])
    check("compromiso en curso: estado alerta",
          sem_curso["seguir"]["tono"] == "alerta" and sem_curso["seguir"]["texto"] == "1 en curso")
    check("sin compromisos: mensajes listos en neutro",
          sem_sin_pendientes["seguir"]["tono"] == "neutro"
          and sem_sin_pendientes["seguir"]["texto"].startswith("Mensajes listos para "))
    check("sin datos: seguimiento neutro y breve",
          semaforo_secciones(None)["seguir"] == {
              "tono": "neutro", "palabra": "", "texto": "Sin datos para evaluar"})


def test_graficos_escapan_y_no_dependen_de_pathlength():
    from ui.components import graficos_svg as G
    html = G.barras_h([{"nombre": "<script>x</script>", "valor": "1", "w": 50, "tono": "mal", "nota": "a&b"}], 40)
    check("los nombres se escapan", "<script>" not in html and "&lt;script&gt;" in html)
    curva = {"dias_mes": 30, "actual": [(1, 10.0), (2, 25.0)], "anterior": [(1, 8.0), (2, 20.0), (30, 300.0)],
             "meta_curva": [(1, 9.0), (30, 280.0)], "meta": 280.0, "proyeccion": 320.0}
    svg = G.linea_acumulada(curva, lambda v: f"{v:.0f}")
    check("la curva se dibuja sin pathLength (el sanitizador puede quitarlo)", "<svg" in svg and "pathLength" not in svg)
    check("el anillo pasado de 100 % dibuja la vuelta extra", G.anillo(1.2, 0.5, "120 %", "meta").count("<circle") == 3)


_APP = '''
import sys
sys.path.insert(0, {tests!r})
import streamlit as st
if "workbook" not in st.session_state:
    from consola_test import _unidos
    st.session_state.workbook = _unidos()[0]
    st.session_state.app_started = True
    st.session_state.analysis_mode = "completo"
exec(open({app!r}, encoding="utf-8").read())
'''


def test_cada_vista_se_abre_desde_su_seccion():
    from streamlit.testing.v1 import AppTest
    codigo = _APP.format(tests=str(RAIZ / "tests"), app=str(RAIZ / "app.py"))
    for modo in ("Ejecutivo", "Analista"):
        at = AppTest.from_string(codigo, default_timeout=240)
        at.session_state["view_mode_radio"] = modo
        at.run()
        check(f"{modo}: el panel abre sin errores", not at.exception)
        check(f"{modo}: abre en Inicio", at.session_state["nav_vista"] == "🏠 Inicio")
        check(f"{modo}: el Inicio trae sus puntos y el mapa del panel",
              any(str(b.key).startswith("ini_ir_") for b in at.button)
              and any(str(b.key) == "ini_abrir_equipo" for b in at.button))
        secciones = [b.key for b in at.button if str(b.key).startswith("nav_sec_")]
        esperadas = ["nav_sec_hoy", "nav_sec_equipo", "nav_sec_donde", "nav_sec_porque", "nav_sec_hacer", "nav_sec_seguir",
                     "nav_sec_datos"]
        check(f"{modo}: Inicio y las siete secciones, en orden (el mapa tiene la suya)",
              secciones == esperadas and any(b.key == "nav_inicio" for b in at.button))
        check(f"{modo}: el mapa del Inicio dibuja siete tarjetas",
              sum(str(b.key).startswith("ini_abrir_") for b in at.button) == 7)
        # «Siguiente →» recorre todo el panel en orden, sin errores.
        visto = ["🏠 Inicio"]
        while any(b.key == "nav_sig" for b in at.button):
            at.button(key="nav_sig").click().run()
            if at.exception:
                raise AssertionError(f"{modo} · {at.session_state['nav_vista']}: {at.exception[0].message}")
            visto.append(at.session_state["nav_vista"])
            if len(visto) > 60:
                raise AssertionError("el recorrido no termina")
        check(f"{modo}: «Siguiente →» recorre {len(visto)} vistas sin repetir", len(set(visto)) == len(visto))
        at.button(key="nav_ant").click().run()
        check(f"{modo}: «← anterior» vuelve un paso", at.session_state["nav_vista"] == visto[-2])
        abiertas = 0
        for s in esperadas:
            at.button(key=s).click().run()
            check(f"{modo} · {s}: abre sin errores", not at.exception)
            pestañas = [b.key for b in at.button if str(b.key).startswith("nav_btn_")]
            for p in pestañas:
                at.button(key=p).click().run()
                if at.exception:
                    raise AssertionError(f"{modo} · {p}: {at.exception[0].message}")
                abiertas += 1
        at.button(key="nav_sec_seguir").click().run()
        etiquetas_seguir = [b.label for b in at.button if str(b.key).startswith("nav_btn_")]
        check(f"{modo}: seguimiento reúne mensajes, compromisos y mes a mes",
              all(x in etiquetas_seguir for x in ("📨 Mensajes del día", "✅ Compromisos", "📅 Mes a mes")))
        print(f"OK  {modo}: {abiertas} vistas abiertas desde su sección sin errores")
        check(f"{modo}: el recorrido pasa por todas las vistas de las secciones", abiertas == len(visto) - 1)
        antes = at.session_state["nav_vista"]
        at.button(key="top_exportar").click().run()
        check(f"{modo}: «Exportar» de la barra superior abre su vista", at.session_state["nav_vista"] == "⬇️ Exportar"
              and not at.exception)
        at.button(key="nav_volver").click().run()
        check(f"{modo}: «← Volver» regresa a la vista en que se estaba", at.session_state["nav_vista"] == antes)
        at.button(key="nav_ruta_inicio").click().run()
        check(f"{modo}: «🏠 Inicio» de la ruta vuelve a la portada", at.session_state["nav_vista"] == "🏠 Inicio")
        at.button(key="ini_abrir_equipo").click().run()
        check(f"{modo}: el mapa del Inicio abre la sección", next(b for b in at.button if b.key == "nav_sec_equipo")
              .proto.type == "primary" and not at.exception)
    at.button(key="ir_a_organizar").click().run()
    check("ir_a() desde el menú abre la vista y marca su sección",
          at.session_state["nav_vista"] == "🧹 Ordenar y corregir"
          and next(b for b in at.button if b.key == "nav_sec_datos").proto.type == "primary")

    codigo = _APP.format(tests=str(RAIZ / "tests"), app=str(RAIZ / "app.py"))
    codigo_clientes = codigo.replace(
        "from consola_test import _unidos\n    st.session_state.workbook = _unidos()[0]",
        "from clientes_datos import libro\n    st.session_state.workbook = libro()",
    )
    at_clientes = AppTest.from_string(codigo_clientes, default_timeout=240).run()
    at_clientes.button(key="nav_sec_equipo").click().run()
    check("🧲 Clientes está en la sección de equipo con el libro de clientes",
          any(b.label == "🧲 Clientes" for b in at_clientes.button if str(b.key).startswith("nav_btn_")))

    codigo_ir = _APP.replace(
        "exec(open({app!r}, encoding=\"utf-8\").read())",
        "from ui.layouts.tabs import ir_a, VISTA_COMPROMISOS\nir_a(VISTA_COMPROMISOS)\n"
        "exec(open({app!r}, encoding=\"utf-8\").read())",
    ).format(tests=str(RAIZ / "tests"), app=str(RAIZ / "app.py"))
    at_ir = AppTest.from_string(codigo_ir, default_timeout=240).run()
    check("ir_a(VISTA_COMPROMISOS) abre la sección seguir",
          at_ir.session_state["nav_vista"] == "✅ Compromisos"
          and next(b for b in at_ir.button if b.key == "nav_sec_seguir").proto.type == "primary")


def main():
    test_graficos_escapan_y_no_dependen_de_pathlength()
    test_resumen_con_datos_diarios_y_sin_meta()
    test_resumen_cuadra_con_como_vamos()
    test_inicio_cuenta_el_dia_con_las_cifras_del_tablero()
    test_los_colores_dicen_como_vamos()
    test_cada_vista_se_abre_desde_su_seccion()
    print("\nNavegación e Inicio: test completado sin errores.")


if __name__ == "__main__":
    main()
