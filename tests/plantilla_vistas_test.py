"""La plantilla de lectura en Avance del mes, Mes a mes, A fondo y Mis alertas.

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

Todo texto es plano (con **negrita**): el HTML lo pone la vista y escapa todo. Y cada vista,
abierta en la app, dibuja su conclusión sin errores.
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "tests"))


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


def test_vistas_en_la_app():
    from streamlit.testing.v1 import AppTest
    from consola_test import _APP
    at = AppTest.from_string(_APP.format(tests=str(RAIZ / "tests"), app=str(RAIZ / "app.py")), default_timeout=240)
    at.session_state["view_mode_radio"] = "Analista"
    at.run()
    for vista in ("📆 Avance del mes", "📅 Mes a mes", "🔍 A fondo", "🔔 Mis alertas"):
        at.session_state["nav_vista"] = vista
        at.run()
        if at.exception:
            raise AssertionError(f"{vista}: {at.exception[0].message}")
        html = " ".join(str(m.value) for m in at.markdown)
        check(f"{vista}: abre con su conclusión y sus cifras", "pl-conc" in html and "rd-kpis" in html)


def main():
    wb, df, schema, db = _base()
    test_avance(wb, df, schema, db)
    test_mes_a_mes(df, schema)
    r = test_a_fondo(df, schema)
    test_alertas(r)
    test_vistas_en_la_app()
    print("\nPlantilla de lectura: test completado sin errores.")


if __name__ == "__main__":
    main()
