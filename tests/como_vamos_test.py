"""«📍 Cómo vamos» y «Cómo van las metas» (core/como_vamos.py) = cálculo a mano.

El informe del día se armaba con calculadora: cuánto se lleva, qué parte de
la meta es, cuánto se debería llevar hoy, dónde cierra el mes, cuánto falta
por día y cómo va cada supervisor. Aquí se exige, con los archivos de
tests/varios_archivos_datos.py unidos (core/consolidar.py):

- que el corte sea el 18 de noviembre y lo real del mes la suma a mano;
- que lo esperado a hoy sea la MEDIANA de lo que se llevaba al día 18 en los
  meses anteriores (se vende más a fin de mes: parejo sería el 60 %, y no lo
  es), y que con «días calendario» sea 18/30;
- que el cierre proyectado sea real ÷ lo esperado, y el «falta por día» la
  falta ÷ los días que quedan;
- que la comparación con el mes anterior sea AL MISMO DÍA (1-18 de octubre),
  no contra el mes entero;
- que por supervisor estén todos los del grupo (también los «(sin cruce)»
  que vendieron sin meta) con sus cifras a mano y su semáforo;
- que un filtro que la meta no tiene (producto, si la meta es por asesor) no
  compare contra la meta completa;
- que una meta repetida en cada fila (base exportada de una fábrica) se tome
  una vez por planta y mes, no sumada fila por fila;
- que «Cómo van las metas» dé el cumplimiento de octubre por supervisor, los
  meses cumplidos y el acumulado del año contra la meta a la fecha, a mano;
- que el Excel del informe abra, con Tablas válidas y sin fórmulas por accidente.

PYTHONPATH=. python tests/como_vamos_test.py
"""
import io
import logging
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import load_workbook as abrir_excel

sys.path.insert(0, str(Path(__file__).parent))
from varios_archivos_datos import archivos  # noqa: E402

from core import como_vamos as CV  # noqa: E402
from core.consolidar import consolidar, libro_consolidado, metas_para  # noqa: E402
from core.loader import load_workbook  # noqa: E402
from ui.report_como_vamos import build_como_vamos_excel  # noqa: E402

warnings.filterwarnings("ignore")
logging.disable(logging.WARNING)


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print("OK  ", label)


def cerca(a, b, tol=1e-6):
    return a is not None and b is not None and abs(float(a) - float(b)) <= tol * max(1.0, abs(float(b)))


def main():
    subs, crudo = archivos()
    res = consolidar([load_workbook(s) for s in subs])
    wb = libro_consolidado(res)
    df = wb["sheets"]["Consolidado"]["processed"]
    metas, _ = metas_para(res, "Valor venta")

    cv = CV.como_vamos(df, "Fecha", "Valor venta", metas, "Supervisor", "historico")
    c, r, t = cv["corte"], cv["ritmo"], cv["total"]
    check("corte: 18 de noviembre, mes a medias", c["fecha"] == pd.Timestamp("2026-11-18") and c["parcial"])
    real_nov = float(crudo["nov"]["Valor venta"].sum())
    check("lo real de noviembre = suma a mano", cerca(t["real"], real_nov))

    # Lo esperado: la mediana de lo que se llevaba al día equivalente en ago, sep y oct.
    partes = []
    for m in ("ago", "sep", "oct"):
        d = crudo[m]
        dias = d["Fecha"].dt.days_in_month.iloc[0]
        eq = max(1, round(18 / 30 * dias))
        partes.append(d.loc[d["Fecha"].dt.day <= eq, "Valor venta"].sum() / d["Valor venta"].sum())
    check(f"lo esperado a hoy = mediana de los meses anteriores ({np.median(partes) * 100:.1f} %, no el 60 % parejo)",
          cerca(r["parte"], np.median(partes)) and r["parte"] < 0.6)
    meta_nov = float(metas.loc[metas["_mes"] == pd.Period("2026-11", "M"), "Meta"].sum())
    check("meta del mes = la del archivo", cerca(t["meta"], meta_nov))
    check("cumplimiento = real ÷ meta", cerca(t["cumplimiento"], real_nov / meta_nov))
    check("cierre proyectado = real ÷ lo esperado", cerca(t["proyeccion"], real_nov / np.median(partes)))
    check("falta por día = (meta − real) ÷ 12 días", cerca(t["por_dia"], (meta_nov - real_nov) / 12))
    o = crudo["oct"]
    oct_18 = float(o.loc[o["Fecha"].dt.day <= 18, "Valor venta"].sum())
    check("vs mes anterior AL MISMO DÍA (1-18 de octubre)", cerca(t["anterior"], oct_18)
          and cerca(t["var_anterior"], real_nov / oct_18 - 1))

    pdim = cv["por_dim"].set_index("nombre")
    check("por supervisor: no incluye al actor sin cruce",
          set(pdim.index) == {"Sara Ruiz", "Pedro Gil", "Rita Mar"})
    check("el total del grupo sigue contando toda la venta", cerca(cv["total"]["real"], real_nov))
    n = crudo["nov"]
    from varios_archivos_datos import ASESORES
    sup = {c_: v[1] for c_, v in ASESORES.items()}
    real_sara = float(n.loc[n["Cod Asesor"].map(sup) == "Sara Ruiz", "Valor venta"].sum())
    check("Sara Ruiz: real a mano", cerca(pdim.loc["Sara Ruiz", "real"], real_sara))
    meta_rita = 3 * 9_900_000   # Diego Sol, Nora Vega e Iván Paz (tiene meta y no vendió)
    check("Rita Mar: su meta incluye a quien tiene meta y no vendió", cerca(pdim.loc["Rita Mar", "meta"], meta_rita))
    for nombre, fila in pdim.iterrows():
        if fila["meta"] is None or pd.isna(fila["meta"]):
            check(f"{nombre}: sin meta", fila["estado"] == CV.SIN_META)
            continue
        esperado = CV.AL_DIA if fila["cumplimiento"] >= r["parte"] else (
            CV.CERCA if fila["cumplimiento"] >= r["parte"] * 0.9 else CV.ATRASADO)
        check(f"{nombre}: semáforo coherente ({fila['estado']})", fila["estado"] == esperado)

    cal = CV.como_vamos(df, "Fecha", "Valor venta", metas, None, "calendario")
    check("con días calendario lo esperado es 18/30", cerca(cal["ritmo"]["parte"], 18 / 30))
    hab = CV.como_vamos(df, "Fecha", "Valor venta", metas, None, "habiles_lv")
    dias = pd.date_range("2026-11-01", "2026-11-30")
    check("con días hábiles (lun-vie) es hábiles transcurridos ÷ hábiles del mes",
          cerca(hab["ritmo"]["parte"], (dias[dias.day <= 18].dayofweek < 5).sum() / (dias.dayofweek < 5).sum()))

    recortadas, sin = CV.recortar_metas(metas, {"Producto": {"op": "in", "value": ["Equipo"]}})
    check("un filtro que la meta no tiene (producto) no compara contra la meta completa",
          recortadas is None and sin == ["Producto"])
    recortadas, sin = CV.recortar_metas(metas, {"Supervisor": {"op": "in", "value": ["Sara Ruiz"]}})
    check("un filtro que sí tiene (supervisor) recorta la meta", not sin and set(recortadas["Supervisor"]) == {"Sara Ruiz"})

    tm = CV.tablero_metas(df, "Fecha", "Valor venta", metas, "Supervisor")
    tab = tm["tabla"].set_index("nombre")
    real_oct_sara = float(o.loc[o["Cod Asesor"].map(sup) == "Sara Ruiz", "Valor venta"].sum())
    check("metas: cumplimiento de octubre de Sara Ruiz a mano",
          cerca(tab.loc["Sara Ruiz", "cumplimiento_cerrado"], real_oct_sara / (3 * 9_000_000)))
    cumplidos = 0
    for m in ("ago", "sep", "oct"):
        d = crudo[m]
        cumplidos += int(d.loc[d["Cod Asesor"].map(sup) == "Rita Mar", "Valor venta"].sum() >= 3 * 9_000_000)
    check("metas: meses cumplidos de Rita Mar a mano", tab.loc["Rita Mar", "meses_cumplidos"] == cumplidos
          and tab.loc["Rita Mar", "meses_con_meta"] == 3)
    meta_fecha = 3 * 3 * 9_000_000 + 3 * 9_900_000 * r["parte"]
    real_anio = sum(float(crudo[m].loc[crudo[m]["Cod Asesor"].map(sup) == "Sara Ruiz", "Valor venta"].sum())
                    for m in ("ago", "sep", "oct", "nov"))
    check("metas: acumulado del año contra la meta A LA FECHA (noviembre solo lo esperado hoy)",
          cerca(tab.loc["Sara Ruiz", "meta_anio_a_la_fecha"], meta_fecha)
          and cerca(tab.loc["Sara Ruiz", "cumplimiento_anio"], real_anio / meta_fecha))

    # Una fábrica: la meta de m² viene repetida en cada fila de la planta.
    rng = np.random.default_rng(2)
    filas = []
    for dia in pd.date_range("2026-09-01", "2026-10-31"):
        for planta, meta in (("Planta 1", 30_000), ("Planta 2", 18_000)):
            for _ in range(3):
                filas.append({"Fecha": dia, "Planta": planta, "Línea": f"L{rng.integers(1, 4)}",
                              "m2 producidos": float(rng.integers(200, 400)), "Meta m2": meta})
    fab = pd.DataFrame(filas)
    m_fab, como = CV.metas_de_tabla(fab, "Fecha", "Meta m2", ["Planta", "Línea"])
    sep = m_fab[m_fab["_mes"] == pd.Period("2026-09", "M")].set_index("Planta")["Meta"]
    check("fábrica: la meta repetida en cada fila se toma una vez por planta y mes (no sumada)",
          sep["Planta 1"] == 30_000 and sep["Planta 2"] == 18_000 and "se repite" in como)
    cv_f = CV.como_vamos(fab, "Fecha", "m2 producidos", m_fab, "Planta")
    check("fábrica: octubre cerrado (no está a medias) contra 48.000 m²",
          not cv_f["corte"]["parcial"] and cerca(cv_f["total"]["meta"], 48_000)
          and cerca(cv_f["total"]["real"], fab.loc[fab["Fecha"].dt.month == 10, "m2 producidos"].sum()))

    # Solo meses (sin días): no hay «ritmo», se mide el mes.
    mensual = pd.DataFrame({"Fecha": pd.to_datetime(["2026-08-01", "2026-09-01", "2026-10-01"] * 2),
                            "Zona": ["A"] * 3 + ["B"] * 3, "Ventas": [10.0, 12, 14, 5, 6, 7]})
    cv_m = CV.como_vamos(mensual, "Fecha", "Ventas")
    check("datos mensuales: el último mes se mide entero", not cv_m["corte"]["parcial"] and cv_m["total"]["real"] == 21)

    datos = build_como_vamos_excel(cv, tm, "Valor venta", "prueba", res)
    libro = abrir_excel(io.BytesIO(datos))
    check("el Excel trae sus hojas", libro.sheetnames == ["Cómo vamos", "Cómo van las metas", "Cómo se armó",
                                                         "Base consolidada"])
    tablas = [n for ws in libro.worksheets for n in ws.tables]
    check("Tablas de Excel con nombre único", len(tablas) == len({n.lower() for n in tablas}))
    formulas = [(ws.title, c.coordinate) for ws in libro.worksheets for fila in ws.iter_rows() for c in fila
                if c.data_type == "f"]
    check("ningún texto quedó como fórmula", not formulas)
    for ws in libro.worksheets:
        for n in ws.tables:
            cab = [c.value for c in ws[ws.tables[n].ref][0]]
            if not (all(isinstance(x, str) and x for x in cab) and len(set(cab)) == len(cab)):
                raise AssertionError(f"{ws.title}·{n}: encabezados {cab}")
    check("encabezados de texto únicos", True)
    print("\nCómo vamos: todo OK.")


if __name__ == "__main__":
    main()
