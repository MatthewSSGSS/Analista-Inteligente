"""«🔗 ¿De dónde sale este número?» (core/procedencia.py, ui/procedencia.py, ui/report_cuadre.excel_cuenta).

Lo que cuida:
- La cuenta se hace desde los registros, aparte de los motores, y da EXACTAMENTE lo que muestra cada tarjeta del Tablero,
  cada barra, cada mes y cada tarjeta de «Año contra año». Si un motor cambia y la cuenta no, falla aquí.
- Los registros que se muestran son los que suman la cifra: ni uno más, ni uno menos.
- Con un filtro, con un mes que no ha cerrado y sin metas, también.
- El Excel trae fórmulas que, calculadas, dan la misma cifra.
- En la app: tocar abre la ventana, preparar el Excel no la cierra, y la pantalla cambia con lo que se elige. Dos idiomas.

PYTHONPATH=. python tests/procedencia_test.py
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
from openpyxl import load_workbook as abrir_excel

from core import ejemplo, procedencia as O, resumen_dia as R
from core.anio_vs_anio import comparar_tabla
from core.dashboard_engine import build_dashboard
from core.filter_engine import apply_filters
from core.idioma import _faltantes, fijar_idioma
from core.loader import load_workbook
from ui.components.origen import atributo, en_resumen


def check(nombre, condicion):
    if not condicion:
        raise AssertionError(nombre)
    print("OK  ", nombre)


def _base(lengua="es"):
    fijar_idioma(lengua)
    wb = load_workbook(ejemplo.archivos("ventas")[0])
    item = next(iter(wb["sheets"].values()))
    return wb, item, item["processed"], item["profile"]["schema"]


def _tablero(df, schema, item, con_metas=True):
    db = build_dashboard(df, {**item["profile"], "schema": schema})
    m = R.metrica_principal(df, schema, db)
    fecha = next(c for c in df.columns if str(df[c].dtype).startswith("datetime"))
    metas = R.metas_disponibles(df, schema, m, fecha)[0] if con_metas else None
    return m, metas, en_resumen(R.resumen_del_dia(df, schema, db, metas, m))


def test_tablero():
    for lengua in ("es", "en"):
        _wb, item, df, s = _base(lengua)
        m, metas, d = _tablero(df, s, item)
        pedidos = [k["origen"] for k in d["kpis"] if k.get("origen")] + [d["anillo"]["origen"]]
        pedidos += [f["origen"] for f in d["bloques"]["por_dim"]["filas"]] + [x["origen"] for x in d["bloques"]["tendencia"]["meses"]]
        check(f"{lengua}: las tarjetas, el medidor, las barras y los meses se pueden tocar ({len(pedidos)})", len(pedidos) >= 20)
        for p in pedidos:
            campos = O.leer_pedido(p)
            e = O.explicar(df, s, m, campos, metas, dim_base=d["dim"], visto=campos.get("visto"))
            if not e or e["cuadra"] is not True:
                raise AssertionError(f"{lengua}: {campos} da {e and e['cifra']}")
        check(f"{lengua}: las {len(pedidos)} cifras dan lo mismo sumadas aparte", True)


def test_con_filtro_y_sin_metas():
    _wb, item, df, s = _base()
    solo = apply_filters(df, {"Región": {"op": "in", "value": ["Andina", "Caribe"]}})
    m, metas, d = _tablero(solo, s, item)
    e = O.explicar(solo, s, m, {"que": "cumpl"}, metas, dim_base=d["dim"], visto=next(k["valor"] for k in d["kpis"] if k["clave"] == "cumpl"))
    check("con un filtro, la cuenta usa solo lo filtrado", e["cuadra"] and {f["nombre"] for f in e["por_dim"]["filas"]} <= set(solo["Asesor"]))
    pasos = O.recorrido(item, solo, ["Región: Andina, Caribe"], e)
    check("el recorrido va del archivo a la cifra, cada paso con menos", [p["n"] for p in pasos] == sorted((p["n"] for p in pasos), reverse=True)
          and pasos[0]["n"] == len(df) and pasos[1]["n"] == len(solo) and pasos[-1]["n"] == e["partes"][0]["n"])
    m, _metas, d = _tablero(df.drop(columns="Meta"), {**s, "metrics": [x for x in s["metrics"] if x != "Meta"]}, item, con_metas=False)
    e = O.explicar(df, s, m, {"que": "lleva"}, None, visto=next(k["valor"] for k in d["kpis"] if k["clave"] == "lleva"))
    check("sin metas, «Llevamos» se explica igual", e["cuadra"])
    check("y el cumplimiento, sin meta, no se inventa", O.explicar(df.drop(columns="Meta"), s, m, {"que": "cumpl"}, None) is None)


def test_registros_y_recortes():
    _wb, _item, df, s = _base()
    e = O.explicar(df, s, "Valor neto", {"que": "libre", "desde": "2026-03", "hasta": "2026-05", "dim": "Asesor", "valor": "Karen Polo"}, None)
    mano = df[(df["Asesor"] == "Karen Polo") & df["Fecha"].between("2026-03-01", "2026-05-31")]
    filas = O.registros(e, 0)
    check("los registros son exactamente los de esa persona y esos meses", len(filas) == len(mano) == e["partes"][0]["n"]
          and abs(filas["Valor neto"].sum() - mano["Valor neto"].sum()) < .01 and abs(e["resultado"] - mano["Valor neto"].sum()) < .01)
    check("mes por mes suma el total", abs(sum(x["valor"] for x in e["por_mes"]) - e["resultado"]) < .01 and len(e["por_mes"]) == 3)
    e = O.explicar(df, s, "Valor neto", {"que": "libre", "desde": "2026-01", "hasta": "2026-11"}, None, dim_base="Región")
    check("quiénes la forman suman el total", abs(sum(x["valor"] for x in e["por_dim"]["filas"]) - e["resultado"]) < .01)
    check("una combinación sin registros no inventa una cuenta",
          O.explicar(df, s, "Valor neto", {"que": "libre", "desde": "2026-12", "hasta": "2026-12", "dim": "Asesor", "valor": "Kevin Ospina"}, None) is None)
    for raro in ("que=aa_cumpl&anio=x&contra=&hasta_mes=zz", "que=libre&desde=ayer", "que=nada", "", "que=cumpl&dim=NoExiste&valor=1"):
        try:
            O.explicar(df, s, "Valor neto", O.leer_pedido(raro), None)
        except Exception as error:
            raise AssertionError(f"el pedido {raro!r} rompe: {error!r}")
    check("un pedido raro no rompe", True)
    marca = atributo(O.texto_pedido(que="cumpl", dim="Asesor", valor='O"Neil <b>', visto="5 %"))
    check("un nombre con comillas o etiquetas no rompe el HTML", "<b>" not in marca and marca.count('"') == 6)


def test_anios():
    _wb, _item, df, s = _base()
    metas = R.metas_disponibles(df, s, "Valor neto", "Fecha")[0]
    b = comparar_tabla(df, s, "Valor neto", metas, "Región")
    for k in b["kpis"]:
        e = O.explicar(df, s, "Valor neto", {"que": k["clave"], "anio": "2026", "contra": "2025", "hasta_mes": str(b["hasta"])}, metas)
        check(f"Año contra año: {k['etiqueta']} = {k['valor']}", e["cifra"].split(" ")[0].lstrip("+") == k["valor"].split(" ")[0].lstrip("+"))
    for f in b["por_dim"]["filas"]:
        e = O.explicar(df, s, "Valor neto", {"que": "aa_cumpl", "dim": "Región", "valor": f["nombre"], "anio": "2026", "contra": "2025",
                                             "hasta_mes": str(b["hasta"])}, metas, visto=f["cumpl_txt"])
        check(f"y {f['nombre']}: {f['cumpl_txt']}", e["cuadra"])


def _calcular(libro):
    """Las fórmulas de «La cuenta», calculadas aquí: SUM y ROWS sobre otra hoja y las cuatro operaciones."""
    ws = libro.worksheets[0]
    valores = {}
    for fila in range(7, 20):
        v = ws.cell(fila, 3).value
        if v is None:
            break
        if isinstance(v, str) and (m := re.match(r"=(SUM|ROWS)\('(.+)'!([A-Z]+)(\d+):[A-Z]+(\d+)\)", v)):
            celdas = [libro[m[2]][f"{m[3]}{i}"].value for i in range(int(m[4]), int(m[5]) + 1)]
            v = len(celdas) if m[1] == "ROWS" else sum(x for x in celdas if x is not None)
        elif isinstance(v, str):
            v = eval(re.sub(r"C(\d+)", lambda x: repr(valores[int(x[1])]), v[1:]), {"__builtins__": {}})
        valores[fila] = float(v)
        final = float(v)
    return final


def test_excel():
    from ui.report_cuadre import excel_cuenta
    for lengua in ("es", "en"):
        _wb, item, df, s = _base(lengua)
        m, metas, d = _tablero(df, s, item)
        for que in ("cumpl", "lleva", "aa", "falta", "proy"):
            e = O.explicar(df, s, m, {"que": que}, metas, dim_base=d["dim"])
            libro = abrir_excel(io.BytesIO(excel_cuenta(e, O.recorrido(item, df, [], e))))
            check(f"{lengua}: la fórmula de «{e['titulo']}» da {e['cifra']}", abs(_calcular(libro) - e["resultado"]) < 1e-6 * max(1, abs(e["resultado"])))
        nombres = [n for ws in libro for n in ws.tables]
        check(f"{lengua}: las tablas tienen nombres distintos", len(nombres) == len(set(nombres)))
    fijar_idioma("es")
    from core.como_vamos import CONTEO
    _wb, _item, df, s = _base()
    e = O.explicar(df, s, CONTEO, {"que": "libre", "desde": "2026-11", "hasta": "2026-11"}, None)
    check("contando registros, la fórmula cuenta filas", _calcular(abrir_excel(io.BytesIO(excel_cuenta(e, [])))) == (df["Fecha"].dt.to_period("M") == "2026-11").sum())


def _app(lengua):
    from streamlit.testing.v1 import AppTest
    wb = _base(lengua)[0]
    at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=150)
    at.session_state["app_started"], at.session_state["analysis_mode"], at.session_state["workbook"] = True, "completo", wb
    at.session_state["view_mode"] = "Analista"
    if lengua == "en":
        at.query_params["lang"] = "en"
    return at.run()


def _html(at):
    return " ".join(str(m.value) for m in at.markdown)


def test_app():
    for lengua, cifra in (("es", "55,02 %"), ("en", "55.02%")):
        _faltantes.clear()
        at = _app(lengua)
        for vista in ("🏠 Inicio", "🧭 Tablero del mes", "📆 Avance del mes", "🆚 Año contra año"):
            at.session_state["nav_vista"] = vista
            at.run()
            check(f"{lengua} · {vista}: hay cifras para tocar", not at.exception and len(re.findall(' data-origen="', _html(at))) >= 4)
        at.session_state["nav_vista"] = "🏠 Inicio"
        at.session_state["origen_pedido"] = "que=cumpl"
        at.run()
        check(f"{lengua}: tocar el cumplimiento abre su cuenta", not at.exception and 'class="or-cifra"' in _html(at) and cifra in _html(at))
        at.run()
        check(f"{lengua}: la ventana no se vuelve a abrir sola", 'class="or-cifra"' not in _html(at))
        at.session_state["nav_vista"] = "🔗 ¿De dónde sale?"
        at.run()
        check(f"{lengua}: la pantalla abre con una cuenta", not at.exception and 'class="or-cuenta"' in _html(at))
        col, quien = ("Asesor", "Karen Polo") if lengua == "es" else ("Sales rep", "Karen Polo")
        at.selectbox(key="or_dim").set_value(col).run()
        at.selectbox(key="or_valor").set_value(quien).run()
        check(f"{lengua}: y cambia al elegir a una persona", not at.exception and quien in _html(at).split("pl-conc")[-1])
        at.button(key="or_preparar_pan").click().run()
        check(f"{lengua}: prepara el Excel", not at.exception and at.session_state["or_excel"][1][:2] == b"PK")
        if lengua == "en":
            from core.textos.cuadre import TEXTOS
            check("nada de esta pantalla quedó sin traducir", not [x for x in _faltantes if x in TEXTOS or "cifra" in x.lower()])
    fijar_idioma("es")


if __name__ == "__main__":
    for prueba in (test_tablero, test_con_filtro_y_sin_metas, test_registros_y_recortes, test_anios, test_excel, test_app):
        prueba()
    print("\nTodo bien: cada cifra se puede abrir y da lo mismo.")
