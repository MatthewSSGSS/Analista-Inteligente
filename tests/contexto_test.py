"""Que la herramienta juzgue a cada uno por su contexto, no por su tamaño.

El caso de siempre: X vende 100 mil con una meta de 200 mil; Y vende 15 mil con
una meta de 10 mil. ¿Quién va mejor? Y (150 % contra 50 %). Lo que se prueba:

- el ranking de desempeño, «Cómo va cada uno» y «Qué atacar» ponen a Y arriba y
  toman a Y como referente, no a X por vender más;
- una meta repetida en cada fila del asesor (lo normal en una base exportada)
  se toma UNA vez por asesor y mes (aunque haya una columna de cliente): sumarla fila a fila le daba a X una meta de
  4 millones (200 mil × 20 ventas) y lo hundía por su número de filas;
- las metas de un archivo aparte (`schema["metas_externas"]`) dan el mismo
  resultado que la columna;
- con meta, «Subir a los rezagados» ya no compara contra la mediana de volumen
  (ahí un territorio chico que cumple aparecía como rezagado);
- cuando el que más vende no es el que mejor va, la lectura lo dice; sin meta,
  la vara es su propia historia.

PYTHONPATH=. python tests/contexto_test.py
"""
import warnings

import pandas as pd

from core.contexto import contraste_historia, contraste_meta, metas_de, real_y_meta
from core.cuadro_comparativo import cuadro_comparativo
from core.performance import analyze
from core.profile import profile_sheet

warnings.filterwarnings("ignore")

# asesor → (ventas del mes, meta del mes, cuántas ventas en el mes)
_CASO = {"X": (100_000, 200_000, 20), "Y": (15_000, 10_000, 5), "Z": (40_000, 50_000, 10), "W": (30_000, 30_000, 6)}
_MESES = ("2026-08", "2026-09", "2026-10")


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print("OK  ", label)


def _filas(con_meta=True):
    filas = []
    for mes in _MESES:
        for asesor, (ventas, meta, n) in _CASO.items():
            for i in range(n):
                fila = {"Fecha": f"{mes}-{(i % 28) + 1:02d}", "Asesor": asesor, "Ventas": ventas / n}
                if con_meta:
                    fila["Meta"] = meta          # la meta del mes, repetida en cada venta
                filas.append(fila)
    return pd.DataFrame(filas)


def _perfil(df):
    item = profile_sheet(df, {"sheet_name": "V", "workbook_name": "v.xlsx"})
    return item["processed"], item["profile"]


def test_contraste_del_ejemplo():
    real = pd.Series({"X": 100_000.0, "Y": 15_000.0})
    meta = pd.Series({"X": 200_000.0, "Y": 10_000.0})
    c = contraste_meta(real, meta)
    check("con meta, quien mejor va es Y (150 %), no X por vender más", c and c["mejor"] == "Y" and c["mayor"] == "X")
    check("la frase dice las dos cosas", "**Y**" in c["texto"] and "150 %" in c["texto"] and "50 %" in c["texto"])
    check("si el que más vende es también el que mejor va, no hay contraste",
          contraste_meta(pd.Series({"X": 300.0, "Y": 15.0}), pd.Series({"X": 200.0, "Y": 10.0})) is None)
    h = contraste_historia(pd.Series({"A": 100.0, "B": 30.0, "C": 50.0}), pd.Series({"A": 110.0, "B": 20.0, "C": 50.0}))
    check("sin meta, la vara es su propia historia", h and h["mejor"] == "B" and "propia historia" in h["texto"])
    check("crecer desde casi nada no cuenta como desempeño",
          contraste_historia(pd.Series({"A": 100.0, "B": 5.0, "C": 50.0, "D": 60.0}),
                             pd.Series({"A": 100.0, "B": 0.5, "C": 50.0, "D": 60.0})) is None)


def test_meta_repetida_se_toma_una_vez():
    df, perfil = _perfil(_filas())
    schema = perfil["schema"]
    rm = real_y_meta(df, schema, "Ventas", "Asesor")
    check("hay meta por asesor", rm is not None)
    check("la meta de X es 200 mil por mes (no 200 mil × 20 ventas)", abs(rm["meta"]["X"] - 600_000) < 1)
    check("X va en 50 % y Y en 150 %", round(rm["cumpl"]["X"], 2) == 0.5 and round(rm["cumpl"]["Y"], 2) == 1.5)


def test_meta_con_clientes_no_se_multiplica():
    """Con una columna de cliente (cada cliente es de un solo asesor), la meta del asesor también es
    constante por cliente: tomarla una vez por CLIENTE la multiplicaba por sus clientes. Decide la escala."""
    from core.resumen_dia import metas_disponibles
    base = _filas()
    base["Cliente"] = base["Asesor"] + "-" + (base.groupby("Asesor").cumcount() % 4).astype(str)
    df, perfil = _perfil(base)
    schema = perfil["schema"]
    rm = real_y_meta(df, schema, "Ventas", "Asesor")
    check("con clientes, la meta de X sigue siendo 200 mil por mes", abs(rm["meta"]["X"] - 600_000) < 1)
    metas, _como, _aviso = metas_disponibles(df, schema, "Ventas", "Fecha")
    oct_ = metas[metas["_mes"] == pd.Period("2026-10", "M")]
    check("y el tablero usa la misma meta (290 mil en octubre, no × clientes)", abs(float(oct_["Meta"].sum()) - 290_000) < 1)


def test_ranking_y_cuadro_por_contexto():
    df, perfil = _perfil(_filas())
    schema = perfil["schema"]
    base = analyze(df, schema, "Ventas", "Asesor")["base"]
    orden = [r["nombre"] for r in base["ranking"]]
    check("el ranking de desempeño es por cumplimiento", base["clave"] == "meta")
    check("Y primero, X último (aunque X vende 6 veces más)", orden[0] == "Y" and orden[-1] == "X")
    c = cuadro_comparativo(df, schema, "Asesor", "Ventas", seleccion=["X", "Y", "Z", "W"])
    filas = {f["nombre"]: f for f in c["filas"]}
    check("«Cómo va cada uno» mide contra la meta", c["base"] == "meta")
    check("Y va en 150 % y X en 50 %", round(filas["Y"]["cumplimiento"]) == 150 and round(filas["X"]["cumplimiento"]) == 50)
    check("Y es el primero del grupo", filas["Y"]["posicion_general"] == 1)


def test_metas_de_archivo_aparte():
    df, perfil = _perfil(_filas(con_meta=False))
    schema = perfil["schema"]
    check("sin meta, el ranking no dice «mejor» por tamaño",
          analyze(df, schema, "Ventas", "Asesor")["base"]["clave"] != "meta")
    metas = pd.DataFrame([{"Asesor": a, "_mes": pd.Period(m, "M"), "Meta": float(meta)}
                          for m in _MESES for a, (_v, meta, _n) in _CASO.items()])
    schema_ext = {**schema, "metas_externas": {"Ventas": metas}}
    check("metas_de encuentra la meta aparte", metas_de(df, schema_ext, "Ventas")[1] == "archivo de metas")
    base = analyze(df, schema_ext, "Ventas", "Asesor")["base"]
    check("con la meta aparte, el ranking es por cumplimiento", base["clave"] == "meta"
          and base["ranking"][0]["nombre"] == "Y" and base["ranking"][-1]["nombre"] == "X")
    c = cuadro_comparativo(df, schema_ext, "Asesor", "Ventas", seleccion=["X", "Y"])
    check("«Cómo va cada uno» también", c["base"] == "meta" and c["filas"][0]["nombre"] == "Y")
    # La meta solo de octubre: lo real se compara en octubre, no en los tres meses.
    solo_oct = metas[metas["_mes"] == pd.Period("2026-10", "M")]
    rm = real_y_meta(df, {**schema, "metas_externas": {"Ventas": solo_oct}}, "Ventas", "Asesor")
    check("real y meta en los mismos meses", rm["meses"] == [pd.Period("2026-10", "M")]
          and round(rm["cumpl"]["Y"], 2) == 1.5)


def test_que_atacar_toma_de_referente_al_que_mejor_cumple():
    from core.dashboard_engine import build_dashboard
    df, perfil = _perfil(_filas())
    db = build_dashboard(df, perfil)
    ops = {o["clave"]: o for o in (db.get("gerencia") or {}).get("oportunidades") or []}
    check("hay brecha de meta", "meta" in ops)
    check("el referente es Y (quien mejor cumple), no X", ops["meta"].get("lider") == "Y")
    check("la brecha usa la meta una vez por mes (falta 100 mil de X y 10 mil de Z)",
          abs(ops["meta"]["monto"] - 110_000) < 1)
    check("con meta no se nivela contra la mediana de volumen", "nivelar" not in ops)


def test_el_tablero_lo_dice():
    from core.dashboard_engine import build_dashboard
    from core.resumen_dia import metas_disponibles, resumen_del_dia
    df, perfil = _perfil(_filas())
    schema = perfil["schema"]
    db = build_dashboard(df, perfil)
    metas, _o, _a = metas_disponibles(df, schema, "Ventas", "Fecha")
    d = resumen_del_dia(df, schema, db, metas, "Ventas", "Asesor")
    lectura = " ".join(d["bloques"]["por_dim"]["lectura"])
    check("el tablero dice que Y va mejor aunque X venda más", "Quien mejor va es **Y**" in lectura
          and "**X** vende más" in lectura)
    from core.inicio import lo_que_tienes_que_saber
    p = next(p for p in lo_que_tienes_que_saber(d, db) if p["clave"] == "equipo")
    check("y el Inicio también (punto «quién»)", "**Y**" in p["texto"])


def test_a_fondo_por_contexto():
    """«🔍 A fondo»: el puesto por cumplimiento, la meta una vez por mes y las metas aparte."""
    from core.profundo import analisis_profundo
    df, perfil = _perfil(_filas())
    r = analisis_profundo(df, perfil["schema"], metrica="Ventas")
    info = next(i for i in r["dimensiones"] if i["dimension"] == "Asesor")
    t = info["tabla"]
    check("A fondo: el puesto es por cumplimiento", info["posicion_por"] == "cumplimiento"
          and t["segmento"].tolist() == ["Y", "W", "Z", "X"])
    check("A fondo: la meta del mes de X es 200 mil (no × sus 20 ventas)",
          float(t.loc[t["segmento"] == "X", "meta_mes"].iloc[0]) == 200_000)
    check("A fondo: el cumplimiento total usa la meta una vez", round(r["tablero"][0]["cumplimiento_mes"], 3) == 0.638)
    check("A fondo: X está bajo la meta de forma sostenida",
          any("X bajo la meta" in (h.get("titulo") or "") for h in r["hallazgos"]))
    df2, perfil2 = _perfil(_filas(con_meta=False))
    metas = pd.DataFrame([{"Asesor": a, "_mes": pd.Period(m, "M"), "Meta": float(meta)}
                          for m in _MESES for a, (_v, meta, _n) in _CASO.items()])
    r2 = analisis_profundo(df2, {**perfil2["schema"], "metas_externas": {"Ventas": metas}}, metrica="Ventas")
    info2 = next(i for i in r2["dimensiones"] if i["dimension"] == "Asesor")
    check("A fondo: con las metas de un archivo aparte, igual", info2["posicion_por"] == "cumplimiento"
          and info2["tabla"]["segmento"].iloc[0] == "Y")


def _territorio():
    """X vende 100 mil en Barranquilla con meta de 200 mil; Y, 15 mil en Malambo con meta de 10 mil;
    V vende en Soledad y Baranoa por partes iguales con una sola meta de 40 mil."""
    filas = []
    casos = {"X": [("Barranquilla", 100_000)], "Y": [("Malambo", 15_000)], "Z": [("Sabanalarga", 40_000)],
             "V": [("Soledad", 20_000), ("Baranoa", 20_000)]}
    metas = {"X": 200_000, "Y": 10_000, "Z": 50_000, "V": 40_000}
    for mes in _MESES:
        for asesor, ventas in casos.items():
            for ciudad, total in ventas:
                for i in range(10):
                    filas.append({"Fecha": f"{mes}-{i + 1:02d}", "Asesor": asesor, "Ciudad": ciudad,
                                  "Cliente": f"{asesor}-{ciudad}-{i % 5}", "Ventas": total / 10, "Meta": metas[asesor]})
    return _perfil(pd.DataFrame(filas))


def test_territorial_por_contexto():
    from core import territorio as T
    from core import territorio_plan as TP
    df, perfil = _perfil_t = _territorio()
    schema = perfil["schema"]
    ub, _info = T.ubicar(df, schema)
    z = T.zonas(ub, "Ventas", "Suma", "municipio", "Fecha", "2026-10", "Meta")
    t = z["tabla"].set_index("nombre")
    check("Territorial: la meta de Barranquilla es 200 mil (una vez, no × 10 ventas)",
          round(float(t.loc["Barranquilla", "meta"])) == 200_000)
    check("Territorial: la meta de V se reparte entre Soledad y Baranoa (20 mil cada una)",
          round(float(t.loc["Soledad", "meta"])) == 20_000 and round(float(t.loc["Baranoa", "meta"])) == 20_000)
    check("Territorial: el puesto es por cumplimiento (Malambo 1.º, Barranquilla último)",
          z["posicion_por"] == "cumplimiento" and int(t.loc["Malambo", "posicion"]) == 1
          and int(t.loc["Barranquilla", "posicion"]) == len(t))
    L = T.lectura_mapa(z, None, None, "Ventas")
    check("Territorial: la conclusión dice quién va mejor contra su meta",
          "Quien mejor va es **Malambo**" in L["texto"] and "cumplen su meta" in L["texto"])
    pl = TP.plan(ub, "Ventas", "Suma", "Fecha", T.zonas(ub, "Ventas", "Suma", "municipio", "Fecha", None, "Meta"),
                 [], {}, agente="Asesor", cuenta="Cliente", meta_col="Meta")
    ag = {a["nombre"]: a for a in pl.get("agentes") or []}
    check("Territorial: los agentes se miden contra su meta", ag and all(a["posicion_por"] == "meta" for a in ag.values()))
    check("Territorial: Y es referente y primero; X, a acompañar",
          ag["Y"]["perfil"] == "referente" and ag["Y"]["posicion"] == 1 and ag["X"]["perfil"] == "desarrollo")
    check("Territorial: el plan de X habla de su meta, no de vender menos que la mediana",
          any("de su meta" in p for p in ag["X"]["estrategia"]))


def test_el_lider_es_el_mismo_en_todo_el_plan():
    """«Replicar lo que hace el líder» medía todo el archivo con el mes a medias adentro y nombraba a Región 1 (70 %)
    mientras «Cumplimiento de meta» y el informe decían Región 2 (74 %, el último mes completo)."""
    import re
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from rendimiento_datos import libro
    from core.dashboard_engine import build_dashboard
    from core.planes import generar
    item = libro(8000)["sheets"]["Ventas"]
    df, perfil = item["processed"], item["profile"]
    planes = {p["titulo"]: p["situacion"] for p in generar(df, perfil["schema"], build_dashboard(df, perfil))["planes"]}
    meta = re.search(r"El mejor cumplimiento es (.+?), con (\d+)%", planes.get("Cumplimiento de meta", ""))
    lider = re.search(r"^(.+?) es el mejor en cumplimiento de meta: (\d+)%", planes.get("Replicar lo que hace el líder", ""))
    check("el plan nombra un líder y un mejor cumplimiento", meta is not None and lider is not None)
    check(f"el líder ({lider.group(1)} {lider.group(2)} %) es el mismo del cumplimiento "
          f"({meta.group(1)} {meta.group(2)} %)", lider.groups() == meta.groups())
    check("y se mide en el último mes completo (enero), no con febrero a medias",
          planes["Cumplimiento de meta"].startswith("En enero de 2026"))


def main():
    test_contraste_del_ejemplo()
    test_meta_repetida_se_toma_una_vez()
    test_meta_con_clientes_no_se_multiplica()
    test_ranking_y_cuadro_por_contexto()
    test_metas_de_archivo_aparte()
    test_que_atacar_toma_de_referente_al_que_mejor_cumple()
    test_el_tablero_lo_dice()
    test_a_fondo_por_contexto()
    test_territorial_por_contexto()
    test_el_lider_es_el_mismo_en_todo_el_plan()
    print("\nContexto: todo en orden.")


if __name__ == "__main__":
    main()
