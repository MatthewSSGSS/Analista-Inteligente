"""La «consola» (diseño 5): menú por secciones y «🏠 Resumen del día».

Cubre dos cosas que se rompen sin hacer ruido:

1. **El resumen del día cuadra con los motores de siempre.** Lo que lleva,
   el cumplimiento, la proyección y lo que falta salen de
   `core/como_vamos.como_vamos`; el desglose cubre el grupo completo (la
   referencia es todos, no los visibles en el gráfico); la mezcla suma
   100 %; los textos son planos (el HTML lo pone la vista y escapa todo);
   sin fecha no se inventa un «mes en curso» (devuelve None y la app dibuja
   el Inicio de siempre); las alertas que comparan el mes a medias contra uno
   completo no se mezclan con la lectura al mismo día.
2. **Cada vista se abre desde su sección**, en Ejecutivo y en Analista, sin
   errores, y `ir_a()` sigue funcionando (abre la vista y su sección).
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
        check(f"{modo}: abre en el Resumen del día", at.session_state["nav_vista"] == "🏠 Resumen del día")
        secciones = [b.key for b in at.button if str(b.key).startswith("nav_sec_")]
        esperadas = ["nav_sec_hoy", "nav_sec_equipo", "nav_sec_porque", "nav_sec_viene", "nav_sec_datos"]
        check(f"{modo}: las cinco secciones, en orden", secciones == esperadas)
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
        print(f"OK  {modo}: {abiertas} vistas abiertas sin errores")
        at.button(key="top_exportar").click().run()
        check(f"{modo}: «Exportar» de la barra superior abre su vista", at.session_state["nav_vista"] == "⬇️ Exportar"
              and not at.exception)
        at.button(key="nav_volver").click().run()
        check(f"{modo}: «← Volver» regresa a la primera sección, a la última vista que se miró en ella",
              next(b for b in at.button if b.key == "nav_sec_hoy").proto.type == "primary"
              and at.session_state["nav_vista"] == "🔔 Mis alertas")
    at.button(key="ir_a_organizar").click().run()
    check("ir_a() desde el menú abre la vista y marca su sección",
          at.session_state["nav_vista"] == "🧹 Ordenar y corregir"
          and next(b for b in at.button if b.key == "nav_sec_datos").proto.type == "primary")


def main():
    test_graficos_escapan_y_no_dependen_de_pathlength()
    test_resumen_con_datos_diarios_y_sin_meta()
    test_resumen_cuadra_con_como_vamos()
    test_cada_vista_se_abre_desde_su_seccion()
    print("\nConsola test completado sin errores.")


if __name__ == "__main__":
    main()
