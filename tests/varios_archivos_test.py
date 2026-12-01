"""Varios archivos → una base (core/consolidar.py), lleguen como lleguen.

El área de analítica arma su informe con varios archivos: las ventas de cada
mes por separado, la estructura, el catálogo y las metas. Antes se subía uno
y lo demás se hacía a mano (copiar y pegar meses, BUSCARV, otra dinámica para
las metas). Aquí se exige, con archivos que traen los problemas de verdad
(tests/varios_archivos_datos.py):

- que cada archivo se reconozca: movimientos, metas, maestro; y que la hoja
  «Resumen» (dinámica de la base) NO se sume otra vez;
- que los meses se apilen aunque un archivo traiga otros encabezados
  («FECHA_VENTA», «VLR_VENTA») y el código como texto con ceros; que agosto,
  que venía en dos archivos, se cuente una vez; que el corte sin fecha tome
  el día de su nombre («Ventas corte 18-11-2026»);
- que el total de la base sea el cálculo a mano mes por mes;
- que la estructura cruce por los valores (Cod Asesor 1001 = Cédula «0001001»),
  que los que no están queden «(sin cruce)» y se avise con nombre;
- que la meta se reconozca como meta de «Valor venta», al grano por asesor y
  mes, y que lo real al lado sea la suma a mano; que quien tiene meta y no
  vendió aparezca con cero y con su supervisor;
- que funcione con OTRAS empresas sin cambiar nada: una aerolínea (archivos
  mensuales sin fecha, maestro de rutas, presupuesto por región con el mes
  escrito) y un registro de altas sin cifras (la meta es de cantidad de filas);
- que lo que no se puede cruzar quede aparte y se diga, y que un mismo
  nombre de cifra en dos tablas distintas no se sume como si fuera lo mismo.

PYTHONPATH=. python tests/varios_archivos_test.py
"""
import io
import logging
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from varios_archivos_datos import ASESORES, CORTE, META_POR_ASESOR, SIN_ESTRUCTURA, SIN_VENTAS, Subida, _excel, archivos  # noqa: E402

from core.consolidar import (HECHOS, HOJA_BASE, HOJA_METAS, IGNORAR, MAESTRO, METAS, SIN_CRUCE, consolidar,  # noqa: E402
                             libro_consolidado, metas_para, periodo_de_nombre)
from core.loader import load_workbook  # noqa: E402

warnings.filterwarnings("ignore")
logging.disable(logging.WARNING)


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print("OK  ", label)


def _rol(res, parte):
    return next(t["rol"] for t in res["tablas"] if parte in t["id"])


def caso_ventas():
    subs, crudo = archivos()
    libros = [load_workbook(s) for s in subs]
    res = consolidar(libros)
    check("las ventas de cada mes son movimientos", all(_rol(res, n) == HECHOS for n in
                                                       ("agosto 2026.xlsx › Base", "ventas_2026_09", "octubre", "corte")))
    check("la hoja «Resumen» (dinámica de la base) no se suma otra vez", _rol(res, "› Resumen") == IGNORAR)
    check("la estructura y los productos son maestros", _rol(res, "Estructura") == MAESTRO and _rol(res, "productos") == MAESTRO)
    check("el archivo de metas son metas", _rol(res, "Metas") == METAS)

    base = res["base"]
    f = pd.to_datetime(base[res["fecha"]])
    a_mano = {m: float(crudo[m]["Valor venta"].sum()) for m in crudo}
    por_mes = base.groupby(f.dt.month)["Valor venta"].sum()
    check("agosto se cuenta una vez (venía en dos archivos)", abs(por_mes[8] - a_mano["ago"]) < 1e-6
          and (f.dt.month == 8).sum() == len(crudo["ago"]))
    check("septiembre, con otros encabezados, quedó bajo los mismos nombres", abs(por_mes[9] - a_mano["sep"]) < 1e-6
          and "VLR_VENTA" not in base.columns and "FECHA_VENTA" not in base.columns)
    check("el corte sin fecha toma el día de su nombre (18-11-2026)",
          (f[f.dt.month == 11] == CORTE).all() and abs(por_mes[11] - a_mano["nov"]) < 1e-6)
    check("total de la base = cálculo a mano", abs(base["Valor venta"].sum() - sum(a_mano.values())) < 1e-6)
    check("se avisa que agosto venía dos veces", any("08/2026 venía repetido" in a for a in res["avisos"]))

    sup = base.loc[base["Cod Asesor"].astype(str) == "1001", "Supervisor"].unique().tolist()
    check("la estructura cruza por valores (1001 = «0001001»): 1001 → Sara Ruiz", sup == ["Sara Ruiz"])
    sin = base.loc[base["Cod Asesor"].astype(int).isin(SIN_ESTRUCTURA), "Supervisor"].unique().tolist()
    check("los que no están en la estructura quedan «(sin cruce)»", sin == [SIN_CRUCE])
    check("y se avisa con sus códigos", any("2001" in a and "no están en" in a for a in res["avisos"]))
    check("el catálogo trae la categoría", set(base["Categoría"]) == {"Hogar", "Móvil", "Equipos"})

    metas, serie = metas_para(res, "Valor venta")
    check("la meta se reconoce como meta de «Valor venta»", serie is not None and serie["metrica"] == "Valor venta")
    check("al grano de la cédula (la columna de la base que cruza)", serie["claves"] == ["Cod Asesor"])
    rvm = serie["real_vs_meta"]
    oct_1001 = rvm[(rvm["Cod Asesor"].astype(str) == "1001") & (rvm["_mes"] == pd.Period("2026-10", "M"))]
    a_mano_1001 = float(crudo["oct"].loc[crudo["oct"]["Cod Asesor"] == 1001, "Valor venta"].sum())
    check("lo real al lado de la meta = suma a mano (1001, octubre)",
          len(oct_1001) == 1 and abs(float(oct_1001["_real"].iloc[0]) - a_mano_1001) < 1e-6
          and float(oct_1001["Meta"].iloc[0]) == META_POR_ASESOR)
    nueve = rvm[rvm["Cod Asesor"].astype(str) == str(SIN_VENTAS)]
    check("quien tiene meta y no vendió aparece con cero y con su supervisor",
          len(nueve) == 4 and (nueve["_real"] == 0).all() and set(nueve["Supervisor"]) == {"Rita Mar"})
    nov = metas[metas["_mes"] == pd.Period("2026-11", "M")]
    check("la meta de noviembre es la del archivo (9.9M por asesor)",
          abs(float(nov["Meta"].sum()) - META_POR_ASESOR * 1.1 * (len(ASESORES) + 1)) < 1e-3)

    wb = libro_consolidado(res)
    check("el libro trae la base, las metas y los maestros",
          {HOJA_BASE, HOJA_METAS} <= set(wb["sheets"]) and any(h.startswith("Maestro") for h in wb["sheets"]))
    esquema = wb["sheets"][HOJA_BASE]["profile"]["schema"]
    check("«Archivo de origen» se puede ver pero no es una dimensión del negocio",
          "Archivo de origen" not in esquema.get("categorical", []) and "Archivo de origen" in wb["sheets"][HOJA_BASE]["processed"].columns)
    hm = wb["sheets"][HOJA_METAS]["processed"]
    check("«Metas vs real» trae la cifra y su meta lado a lado", {"Valor venta", "Meta Valor venta"} <= set(hm.columns))

    # Corregir lo que se entendió: la estructura como «no usar» → no hay supervisor.
    id_est = next(t["id"] for t in res["tablas"] if "Estructura" in t["id"])
    res2 = consolidar(libros, {"roles": {id_est: IGNORAR}})
    check("cambiar el papel de un archivo rehace la base", "Supervisor" not in res2["base"].columns)


def caso_aerolinea():
    """Otra empresa, otra forma: un CSV por mes sin fecha, rutas y presupuesto por región con el mes escrito."""
    rng = np.random.default_rng(7)
    rutas = {"BOG-MDE": "Andina", "BOG-CLO": "Andina", "BOG-CTG": "Caribe", "MDE-SMR": "Caribe", "BOG-PEI": "Andina"}
    subs, total = [], {}
    for mes in (7, 8, 9, 10):
        filas = [{"Ruta": r, "Vuelo": f"AV{rng.integers(100, 999)}", "Pasajeros": int(rng.integers(80, 180)),
                  "Ingresos": float(rng.integers(20, 60)) * 1e6} for r in rutas for _ in range(int(rng.integers(20, 30)))]
        d = pd.DataFrame(filas)
        total[mes] = d
        subs.append(Subida(f"vuelos_2026-{mes:02d}.csv", d.to_csv(index=False).encode("utf-8")))
    subs.append(Subida("Rutas.xlsx", _excel({"Rutas": pd.DataFrame([{"Código ruta": r, "Región": g}
                                                                    for r, g in rutas.items()])})))
    meses = {7: "Julio", 8: "Agosto", 9: "Septiembre", 10: "Octubre"}
    ppto = pd.DataFrame([{"Región": g, "Mes": meses[m], "Presupuesto pasajeros": 9000 if g == "Andina" else 6000}
                         for g in ("Andina", "Caribe") for m in meses])
    subs.append(Subida("Presupuesto 2026.xlsx", _excel({"Ppto": ppto})))
    res = consolidar([load_workbook(s) for s in subs])
    base = res["base"]
    check("aerolínea: los 4 CSV mensuales sin fecha se apilan con el mes del nombre",
          sorted(pd.to_datetime(base[res["fecha"]]).dt.month.unique().tolist()) == [7, 8, 9, 10])
    check("aerolínea: las rutas traen la región (llave con otro nombre: «Ruta» = «Código ruta»)",
          set(base["Región"]) == {"Andina", "Caribe"})
    metas, serie = metas_para(res, "Pasajeros")
    check("aerolínea: «Presupuesto pasajeros» mide «Pasajeros» (por el nombre)", serie is not None)
    check("aerolínea: la meta es por región (un dato que vino del maestro)", serie["claves"] == ["Región"])
    rvm = serie["real_vs_meta"]
    fila = rvm[(rvm["Región"] == "Caribe") & (rvm["_mes"] == pd.Period("2026-09", "M"))]
    d = total[9]
    a_mano = float(d.loc[d["Ruta"].map(rutas) == "Caribe", "Pasajeros"].sum())
    check("aerolínea: pasajeros del Caribe en septiembre = suma a mano, meta 6.000",
          abs(float(fila["_real"].iloc[0]) - a_mano) < 1e-6 and float(fila["Meta"].iloc[0]) == 6000)


def caso_altas_y_aparte():
    """Un registro de altas sin cifras (la meta es de cantidad) y una tabla que no cruza con nada."""
    rng = np.random.default_rng(3)
    altas = pd.DataFrame({"Fecha alta": pd.to_datetime("2026-10-01") + pd.to_timedelta(rng.integers(0, 31, 400), "D"),
                          "Vendedor": rng.choice(["Rosa", "Tomás", "Iris"], 400),
                          "Plan": rng.choice(["Básico", "Plus"], 400)})
    metas = pd.DataFrame({"Vendedor": ["Rosa", "Tomás", "Iris"], "Meta altas": [150, 130, 140]})
    clima = pd.DataFrame({"Estación": ["A", "B", "C"] * 10, "Lluvia mm": rng.integers(0, 50, 30),
                          "Día": pd.date_range("2020-01-01", periods=30)})
    devol = pd.DataFrame({"Fecha": pd.to_datetime("2026-10-05") + pd.to_timedelta(rng.integers(0, 20, 40), "D"),
                          "Vendedor": rng.choice(["Rosa", "Tomás", "Iris"], 40), "Valor": rng.integers(1, 9, 40) * 1000.0})
    ventas_valor = altas.assign(Valor=1000.0 * rng.integers(10, 50, 400)).rename(columns={"Fecha alta": "Fecha"})
    subs = [Subida("altas octubre 2026.xlsx", _excel({"Altas": altas})),
            Subida("Metas octubre 2026.xlsx", _excel({"Metas": metas})),
            Subida("clima.csv", clima.to_csv(index=False).encode()),
            Subida("ventas y devoluciones.xlsx", _excel({"Ventas": ventas_valor, "Devoluciones": devol}))]
    res = consolidar([load_workbook(s) for s in subs])
    check("altas sin cifras: cada fila es un registro (movimientos)", _rol(res, "altas") == HECHOS)
    check("devoluciones (chica, su propio «Valor») no se toma por resumen de ventas",
          _rol(res, "Devoluciones") == HECHOS)
    _, serie = metas_para(res, "Altas")
    check("las altas se cuentan con su propia columna («Altas» = 1 por fila) y la meta la reconoce por el nombre",
          serie is not None and serie["metrica"] == "Altas")
    rvm = serie["real_vs_meta"]
    rosa = rvm[rvm["Vendedor"] == "Rosa"]
    check("altas de Rosa en octubre = cuenta a mano",
          len(rosa) == 1 and int(rosa["_real"].iloc[0]) == int((altas["Vendedor"] == "Rosa").sum()))
    check("una tabla que no comparte nada queda aparte y se dice",
          any(a["grupo"].lower().startswith("clima") for a in res["aparte"])
          and any("clima" in a.lower() and "aparte" in a for a in res["avisos"]))
    cols = res["base"].columns
    check("«Valor» de devoluciones no se suma con «Valor» de ventas", "Valor" in cols and any(
        c.startswith("Valor · ") for c in cols))


def caso_nombres():
    p = periodo_de_nombre
    check("periodo: «Corte 18-11-2026» → 18 nov, día", p("Ventas corte 18-11-2026.xlsx") == (pd.Timestamp("2026-11-18"), "dia"))
    check("periodo: «ventas_2026_09» → sep 2026", p("ventas_2026_09.xlsx") == (pd.Timestamp("2026-09-01"), "mes"))
    check("periodo: «NOV-26» → nov 2026", p("Altas NOV-26.xlsx") == (pd.Timestamp("2026-11-01"), "mes"))
    check("periodo: «202610» → oct 2026", p("base_202610.csv") == (pd.Timestamp("2026-10-01"), "mes"))
    check("periodo: «Metas octubre 2026»", p("Metas octubre 2026.xlsx") == (pd.Timestamp("2026-10-01"), "mes"))
    check("periodo: sin periodo → None", p("Estructura comercial.xlsx") is None and p("productos.csv") is None)
    check("periodo: «mar» suelto no es marzo", p("Ventas mar caribe.xlsx") is None)


def main():
    caso_nombres()
    caso_ventas()
    caso_aerolinea()
    caso_altas_y_aparte()
    print("\nVarios archivos: todo OK.")


if __name__ == "__main__":
    main()
