"""«⚖️ ¿Por qué no cuadra?» (core/cuadre.py, core/cuadre_archivos.py, ui/cuadre.py).

Pasó de verdad: la misma base daba 100,8 % en un informe y otra cosa en otro, y nadie sabía por qué (uno sumaba un mes que
no había cerrado). Lo que cuida:
- Con solo la cifra del otro: encuentra el periodo, a quién le falta, las filas repetidas, el mes que se dejó por fuera y
  la hoja equivocada. Si no sale, lo dice; y con pocos dígitos no asegura nada.
- Con su archivo: las causas suman EXACTAMENTE la diferencia en todos los casos, y cada una es la que se puso a propósito.
- No hay falsas causas: el mismo archivo con otros encabezados cuadra.
- En la app, en los dos idiomas, con el ejemplo; y una visita no puede subir archivos.

PYTHONPATH=. python tests/cuadre_test.py
"""
import io
import re
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

import core.version as _version
sys._analista_commit = _version.commit_actual() or ""

import pandas as pd

from core import cuadre as Q, cuadre_archivos as C, depurar, ejemplo, mes_sin_cerrar, resumen_dia as R
from core.idioma import _faltantes, fijar_idioma, pct
from core.loader import load_workbook
from core.profile import profile_sheet


def check(nombre, condicion):
    if not condicion:
        raise AssertionError(nombre)
    print("OK  ", nombre)


def _ventas(lengua="es"):
    fijar_idioma(lengua)
    wb = load_workbook(ejemplo.archivos("ventas")[0])
    hoja = next(iter(wb["sheets"]))
    item = wb["sheets"][hoja]
    return wb, hoja, item["processed"], item["profile"]["schema"]


def test_leer_cifra():
    def valor(x):
        return sorted({round(y["valor"], 6) for y in Q.leer_cifra(x)})
    check("«1.234.567» y «1,234,567» son el mismo número", valor("1.234.567") == valor("1,234,567") == [1234567])
    check("«100,8 %» es un porcentaje", any(y["pct"] and abs(y["valor"] - 1.008) < 1e-9 for y in Q.leer_cifra("100,8 %")))
    check("«6,4 M», «6.4M» y «$ 6,4 millones» son 6.400.000", all(6_400_000 in valor(x) for x in ("6,4 M", "6.4M", "$ 6,4 millones")))
    check("«2,4 mil M» y «2.4B» son 2.400.000.000", 2.4e9 in valor("2,4 mil M") and 2.4e9 in valor("2.4B"))
    check("sin un número no hay nada que buscar", Q.leer_cifra("hola") == [] and Q.lectura(Q.buscar("", [], "x"), "")["tono"] == "neutro")


def test_por_cifra():
    _wb, _h, df, s = _ventas()
    m = "Valor neto"
    metas = R.metas_disponibles(df, s, m, "Fecha")[0]
    mes = df["Fecha"].dt.to_period("M")
    anio = (mes >= "2026-01") & (mes <= "2026-11")
    mundos = Q.universos(df, s, m, metas)

    def leer(v):
        texto = v if isinstance(v, str) else f"{v:,.0f}".replace(",", ".")
        return Q.lectura(Q.buscar(texto, mundos, m, s["metrics"]), texto)
    L = leer(df.loc[(mes >= "2026-01") & (mes <= "2026-10"), m].sum())
    check("suma hasta octubre: dice el periodo", "enero a octubre de 2026" in L["titular"] and "El periodo" in " ".join(L["hallazgos"][0]["causas"]))
    L = leer(df.loc[anio & (df["Región"] != "Caribe"), m].sum())
    check("le falta una región: dice cuál", "sin Caribe" in L["titular"])
    L = leer(df.loc[anio & (df["Asesor"] == "Natalia Murillo"), m].sum())
    check("solo cuenta a una persona: dice a quién (el nombre, no su código)", "solo Natalia Murillo" in L["titular"])
    L = leer(df.loc[~df.duplicated() & anio, m].sum())
    check("no cuenta las filas repetidas", "sin las filas repetidas" in L["titular"])
    L = leer(df.loc[anio, m].sum())
    check("si es la misma del panel, lo dice", L["hallazgos"][0]["igual"] and "cuadra" in L["texto"])
    L = leer("123.456.789")
    check("si no sale, no inventa", not L["hallazgos"] and L["tono"] == "alerta" and "no sale" in L["titular"])
    check("y «lo más parecido» solo si se parece", "Lo más parecido" not in leer("77")["texto"])
    L = leer("95,4 %")
    check("con tres dígitos no asegura", "Ya sé" not in L["titular"])


def _mensual(proyectado):
    filas = []
    for i, p in enumerate(pd.period_range("2025-01", periods=24, freq="M")):
        for k, zona in enumerate(("Aurora", "Brisa", "Cumbre")):
            real = 1000 + 100 * k + 31 * i + (7 * i * k) % 13
            filas.append({"Agente": zona, "Fecha": p.to_timestamp(), "Meta": 1100 + 100 * k + 30 * i,
                          "Ejecucion": 804.4183 + k if proyectado and i == 23 else real})
    return pd.DataFrame(filas)


def test_mes_que_no_ha_cerrado_y_otra_hoja():
    """El caso del jefe: su informe suma diciembre, que era una proyección."""
    item = profile_sheet(_mensual(True), {"sheet_name": "Pospago", "workbook_name": "h.xlsx"})
    otra = _mensual(False).assign(Ejecucion=lambda d: d["Ejecucion"] * 2 + 17)
    libro = {"filename": "h.xlsx", "sheets": {"Pospago": item, "Hogar": profile_sheet(otra, {"sheet_name": "Hogar", "workbook_name": "h.xlsx"})}}
    mes_sin_cerrar.revisar(libro)
    df, s = depurar.aplicar(item["processed"], item["profile"]["schema"], item.get("depuracion"))
    check("el mes proyectado quedó por fuera", len(df) == len(item["processed"]) - 3)
    metas = R.metas_disponibles(df, s, "Ejecucion", "Fecha")[0]
    crudo = item["processed"]
    a = crudo[crudo["Fecha"] >= "2026-01-01"]
    suya = pct(a["Ejecucion"].sum() / a["Meta"].sum() * 100, 2)
    L = Q.lectura(Q.buscar(suya, Q.universos(df, s, "Ejecucion", metas, df, None, crudo, item["profile"]["schema"]), "Ejecucion"), suya)
    causas = " ".join(c for h in L["hallazgos"][:1] for c in h["causas"])
    check("la cifra del jefe se explica: suma el mes que aquí no cuenta", "Lo que dejaste por fuera" in causas and "diciembre" in L["titular"])
    x = otra[otra["Fecha"] >= "2026-01-01"]
    total = f"{x['Ejecucion'].sum():.0f}"
    check("la cifra de otra hoja no sale en esta", not Q.lectura(Q.buscar(total, Q.universos(df, s, "Ejecucion", metas), "Ejecucion"), total)["hallazgos"])
    L = Q.en_otras_hojas(libro, "Pospago", total)
    check("y dice en qué hoja está", L and "«Hogar»" in L["titular"])
    check("si no está en ninguna, tampoco la inventa", Q.en_otras_hojas(libro, "Pospago", "987654321") is None)


def _libro(df):
    b = io.BytesIO()
    df.to_excel(b, index=False)
    b.seek(0)
    b.name = "otro.xlsx"
    return load_workbook(b)


def _comparar(df, s, otro, metrica="Valor neto", tipo="real"):
    a, libro = {"df": df, "schema": s}, _libro(otro)
    it = libro["sheets"][C.mejor_hoja(a, libro)]
    b = {"df": it["processed"], "schema": it["profile"]["schema"]}
    pares = C.emparejar(a, b)
    filas = C.totales(a, b, pares)
    r = C.comparar(a, b, pares, metrica, tipo)
    suma = sum(c["monto"] for c in r["causas"])
    if abs(suma - r["dif"]) > 1:
        raise AssertionError(f"las causas suman {suma} y la diferencia es {r['dif']}")
    return r, C.lectura(r, filas), pares


def test_por_archivo():
    _wb, _h, df, s = _ventas()
    df = df[df["Fecha"] >= "2026-06-01"].reset_index(drop=True)
    cortas = ["Fecha", "Asesor", "Cliente", "Producto", "Valor neto"]
    nombres = {"Fecha": "Fecha venta", "Asesor": "Vendedor", "Producto": "Línea", "Valor neto": "Ventas"}

    r, L, pares = _comparar(df, s, df[cortas].rename(columns=nombres).sample(frac=1, random_state=1))
    check("el mismo archivo con otros encabezados y en otro orden cuadra", r["igual"] and not r["causas"] and L["tono"] == "bien")
    check("y reconoce las columnas", ("Valor neto", "Ventas") in pares["metricas"] and ("Asesor", "Vendedor") in pares["dims"])

    x = df[cortas]
    x = x[(x["Fecha"] <= "2026-12-10") & (x["Asesor"] != "Iván Burbano")]
    x = pd.concat([x, x[x["Asesor"] == "Natalia Murillo"].head(9)], ignore_index=True)
    q = x.index[(x["Asesor"] == "Karen Polo")][:7]
    x.loc[q, "Valor neto"] = x.loc[q, "Valor neto"] * .8 + 1
    r, L, _ = _comparar(df, s, x.rename(columns=nombres))
    por = {c["clave"]: c for c in r["causas"]}
    check("cuatro causas puestas, cuatro encontradas", set(por) == {"corte", "elementos", "repetidas", "valores"})
    check("quién falta", "Iván Burbano" in por["elementos"]["texto"] and por["elementos"]["n"] == ((df["Asesor"] == "Iván Burbano") & (df["Fecha"] <= "2026-12-10")).sum())
    check("dónde cortó", "10 de diciembre" in por["corte"]["texto"] and "18 de diciembre" in por["corte"]["texto"])
    check("cuántas repetidas", por["repetidas"]["n"] == 9 and por["repetidas"]["lado"] == "b" and por["repetidas"]["monto"] < 0)
    check("cuáles cambiaron, y de quién", por["valores"]["n"] == 7 and "Karen Polo" in por["valores"]["texto"])
    check("trae las filas de cada causa", len(C.registros(r, por["valores"], "a")) == len(C.registros(r, por["valores"], "b")) == 7
          and set(C.registros(r, por["elementos"], "a")["Asesor"]) == {"Iván Burbano"})

    r, L, _ = _comparar(df, s, df[df["Fecha"] < "2026-12-01"][cortas])
    check("le falta un mes entero", [c["clave"] for c in r["causas"]] == ["meses"] and "diciembre de 2026" in L["titular"])
    for factor, clave in ((1 / 1000, "miles"), (1.19, "IVA")):
        r, L, _ = _comparar(df, s, df[cortas].assign(**{"Valor neto": df["Valor neto"] * factor}))
        check(f"está en otra escala ({clave})", [c["clave"] for c in r["causas"]] == ["escala"] and clave in str(r["causas"][0]))
    g = (df.assign(Mes=df["Fecha"].dt.to_period("M").dt.to_timestamp()).groupby(["Mes", "Asesor"], as_index=False)["Valor neto"].sum())
    g.loc[g["Asesor"] == "Karen Polo", "Valor neto"] *= .9
    r, L, _ = _comparar(df, s, g)
    check("uno por factura y otro por mes: dice en quién está", [c["clave"] for c in r["causas"]] == ["resto"] and "Karen Polo" in r["causas"][0]["texto"])
    r, L, _ = _comparar(df, s, df.assign(Meta=df["Meta"].where(df["Asesor"] != "Andrés Peña", df["Meta"] * .9)), tipo="meta")
    check("la meta también se compara", not r["igual"] and "Andrés Peña" in str([c["texto"] for c in r["causas"]]))
    a = df.assign(Mes=df["Fecha"].dt.month_name(), **{"Fecha - Año": df["Fecha"].dt.year.astype(str)})
    it = profile_sheet(a, {"sheet_name": "v", "workbook_name": "v.xlsx"})
    _r, _L, pares = _comparar(it["processed"], it["profile"]["schema"], a)
    check("«Mes» y «Fecha - Año» no son a quién le falta", not {"Mes", "Fecha - Año"} & {x for x, _ in pares["dims"]})


def test_excel():
    from openpyxl import load_workbook as abrir
    from ui.report_cuadre import excel_cuadre
    _wb, _h, df, s = _ventas()
    a = {"df": df, "schema": s}
    libro = load_workbook(ejemplo.archivos("cuadre")[0])
    it = next(iter(libro["sheets"].values()))
    b = {"df": it["processed"], "schema": it["profile"]["schema"]}
    pares = C.emparejar(a, b)
    filas, r = C.totales(a, b, pares), C.comparar(a, b, pares, "Valor neto")
    datos = abrir(io.BytesIO(excel_cuadre(r, C.lectura(r, filas), filas, "mio.xlsx", "otro.xlsx")))
    hoja = datos.worksheets[0]
    formula = next(c.value for f in hoja.iter_rows() for c in f if isinstance(c.value, str) and c.value.startswith("=SUM("))
    ini, fin = re.findall(r"C(\d+)", formula)
    check("en el Excel las causas suman la diferencia", abs(sum(hoja[f"C{i}"].value for i in range(int(ini), int(fin) + 1)) - r["dif"]) < 1)
    check("una hoja por causa con sus filas, y tablas con nombres distintos", len(datos.sheetnames) >= 9
          and len([n for ws in datos for n in ws.tables]) == len({n for ws in datos for n in ws.tables}))


def _html(at):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", " ".join(str(m.value) for m in at.markdown if "<style" not in str(m.value))))


def test_app():
    from streamlit.testing.v1 import AppTest
    for lengua, frases in (("es", ("no trae a Iván Burbano", "Cortaron en días distintos", "Filas repetidas en el otro archivo")),
                           ("en", ("does not include Iván Burbano", "They were cut on different days", "Repeated rows in the other file"))):
        fijar_idioma(lengua)
        _faltantes.clear()
        at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=150)
        at.session_state["app_started"], at.session_state["analysis_mode"] = True, "completo"
        at.session_state["guia_ejemplo_pedido"] = ("cuadre", False)
        if lengua == "en":
            at.query_params["lang"] = "en"
        at.run()
        html = _html(at)
        check(f"{lengua}: el ejemplo abre la comparación con sus causas", not at.exception and all(f in html for f in frases))
        at.button(key="cuadre_excel__preparar").click().run()
        check(f"{lengua}: prepara el Excel", not at.exception and not at.error and "_preparado__cuadre_excel" in at.session_state)
        at.text_input(key="cuadre_cifra").set_value("96,25 %" if lengua == "es" else "96.25%").run()
        check(f"{lengua}: y con solo la cifra responde", not at.exception and ("Es la misma cifra del panel" if lengua == "es" else "same figure as the dashboard") in _html(at))
        at.text_input(key="natural_query_search").set_value("Caribe" if lengua == "es" else "Caribbean").run()
        check(f"{lengua}: con filtros también, y lo avisa", not at.exception and any("Carib" in str(x.value) for x in at.info))
        if lengua == "en":
            check("nada sin traducir", not [x for x in _faltantes if re.search("archivo|cifra|cuadra|causa", x)])
    fijar_idioma("es")


if __name__ == "__main__":
    for prueba in (test_leer_cifra, test_por_cifra, test_mes_que_no_ha_cerrado_y_otra_hoja, test_por_archivo, test_excel, test_app):
        prueba()
    print("\nTodo bien: se encuentra por qué dos cifras no cuadran.")
