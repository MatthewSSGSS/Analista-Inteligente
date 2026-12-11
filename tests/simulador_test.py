"""«🧪 Simulador» (core/simulador.py): ¿cómo cerraría el mes si…?

Lo que se protege:

- sin palancas, el cierre es EXACTAMENTE la proyección del tablero (core/como_vamos): el simulador
  no inventa una segunda proyección;
- las palancas solo mueven lo que falta del mes (lo vendido no cambia) y hacen la cuenta que dicen:
  ± % del resto, terminar como un mes anterior, rezagados al cumplimiento mediano CONTRA SU META,
  reactivar clientes con su compra promedio en la parte del mes que queda, operaciones × ticket;
- «para llegar a la meta hay que vender X % más»: aplicar ese X % lleva justo a la meta;
- ¿es realista? se mide contra lo mejor que se le conoce a cada uno (su mejor cierre real o el
  ritmo que ya lleva); sin ventas ni historia, se dice que no hay con qué medir;
- el margen de error sale de repetir la proyección al mismo día en los meses anteriores;
- con el mes ya cerrado no hay nada que simular, y se dice.

PYTHONPATH=. python tests/simulador_test.py
"""
import warnings

import numpy as np
import pandas as pd

from core import como_vamos as CV
from core import simulador as S

warnings.filterwarnings("ignore")

# asesor → ventas por día (un poco más a fin de mes, como pasa en la realidad), meta mensual
_ASESORES = {"Ana": (1_000, 30_000), "Beto": (600, 30_000), "Carla": (300, 9_000), "Dani": (800, 20_000)}


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print("OK  ", label)


def _datos(hasta="2026-11-15"):
    filas = []
    rng = np.random.default_rng(7)
    for dia in pd.date_range("2026-06-01", hasta, freq="D"):
        for asesor, (diario, _meta) in _ASESORES.items():
            if asesor == "Dani" and dia >= pd.Timestamp("2026-11-01"):
                continue                       # Dani no ha vendido nada en noviembre
            peso = 1.3 if dia.day > 20 else 1.0
            for k in range(2):
                cliente = f"{asesor}-C{k}"
                if cliente == "Ana-C1" and dia >= pd.Timestamp("2026-11-01"):
                    continue                   # un cliente de Ana dejó de comprar este mes
                filas.append({"Fecha": dia, "Asesor": asesor, "Cliente": cliente,
                              "Ventas": float(diario / 2 * peso * rng.uniform(0.9, 1.1))})
    return pd.DataFrame(filas)


def _metas(df):
    meses = sorted(df["Fecha"].dt.to_period("M").unique())
    return pd.DataFrame([{"Asesor": a, "_mes": m, "Meta": float(meta)} for m in meses for a, (_d, meta) in _ASESORES.items()])


def _base(df=None, cuenta="Cliente"):
    df = _datos() if df is None else df
    return df, S.base_simulacion(df, "Fecha", "Ventas", _metas(df), "Asesor", cuenta)


def test_sin_palancas_es_la_proyeccion_del_tablero():
    df, base = _base()
    cv = CV.como_vamos(df, "Fecha", "Ventas", _metas(df), "Asesor")
    sim = S.simular(base, {})
    check("sin palancas, el cierre es la proyección del tablero", abs(sim["cierre"] - cv["total"]["proyeccion"]) < 1)
    check("y la diferencia es cero", abs(sim["delta"]) < 1e-6 and not sim["pasos"])
    check("quedan 15 días", base["restantes"] == 15)
    L = S.lectura(base, sim)
    check("la lectura dice «si todo sigue igual»", L["titular"].startswith("Si todo sigue igual"))


def test_palancas_hacen_la_cuenta():
    df, base = _base()
    f = base["filas"].set_index("nombre")
    sim = S.simular(base, {"global": 0.10})
    check("+10 % para todos = lo vendido + el resto × 1,1",
          abs(sim["cierre"] - (f["real"].sum() + f["resto"].sum() * 1.1)) < 1)
    sim = S.simular(base, {"por_elemento": {"Beto": 0.5}})
    t = sim["tabla"].set_index("nombre")
    check("+50 % solo a Beto mueve solo a Beto", abs(t.loc["Beto", "delta"] - f.loc["Beto", "resto"] * 0.5) < 1
          and abs(t.drop("Beto")["delta"]).max() < 1e-6)
    mes = base["meses"][0]
    sim = S.simular(base, {"como_mes": {"Ana": mes}})
    t = sim["tabla"].set_index("nombre")
    check("Ana termina como terminó el mes anterior", abs(t.loc["Ana", "resto_sim"] - base["cierres"][mes]["Ana"]) < 1)
    sim = S.simular(base, {"operaciones": 0.10, "ticket": 0.05})
    check("operaciones × ticket: el resto × 1,10 × 1,05",
          abs(sim["cierre"] - (f["real"].sum() + f["resto"].sum() * 1.10 * 1.05)) < 1)
    check("lo vendido no cambia con ninguna palanca", abs(sim["tabla"]["real"].sum() - f["real"].sum()) < 1e-6)


def test_rezagados_a_la_mediana_contra_su_meta():
    df, base = _base()
    m = base["mediana_cumpl"]
    sim = S.simular(base, {"a_la_mediana": True})
    t = sim["tabla"].set_index("nombre")
    debajo = [n for n in t.index if pd.notna(t.loc[n, "cumpl_base"]) and t.loc[n, "cumpl_base"] < m]
    check("hay rezagados que mover", len(debajo) >= 1)
    check("cada rezagado llega al cumplimiento mediano de SU meta",
          all(abs(t.loc[n, "cumpl"] - m) < 1e-6 for n in debajo))
    check("a los que ya estaban arriba no se les toca",
          all(abs(t.loc[n, "delta"]) < 1e-6 for n in t.index if n not in debajo))


def test_reactivar_clientes():
    df, base = _base()
    inac = base["inactivos"]
    check("encuentra al cliente de Ana que dejó de comprar (y a los de Dani)",
          inac is not None and "Ana-C1" in set(inac["cliente"]) and {"Dani-C0", "Dani-C1"} <= set(inac["cliente"]))
    sim = S.simular(base, {"reactivar": 1.0})
    esperado = float(inac["promedio"].sum()) * (1 - base["ritmo"]["parte"])
    check("reactivarlos todos suma su compra promedio en la parte del mes que queda",
          abs(sim["reactivados"] - esperado) < 1 and abs(sim["delta"] - esperado) < 1)
    check("y se le atribuye a su asesor", sim["tabla"].set_index("nombre").loc["Ana", "reactivados"] > 0)


def test_lo_necesario_para_la_meta():
    df, base = _base()
    sim = S.simular(base, {})
    check("la base no llega a la meta (hay un «necesario»)", sim.get("necesario") is not None and sim["necesario"] > 0)
    con = S.simular(base, {"global": sim["necesario"]})
    check("aplicar ese % lleva justo a la meta", abs(con["cierre"] - con["meta"]) < 1)


def test_realismo_y_confianza():
    df, base = _base()
    sim = S.simular(base, {"por_elemento": {"Carla": 1.0}, "a_la_mediana": True})
    t = sim["tabla"].set_index("nombre")
    check("pedirle el doble a Carla es improbable (contra su mejor cierre real)", t.loc["Carla", "realismo"] == "improbable")
    check("Dani no vendió este mes: si se le pide algo, «sin historia» no aplica (sí tiene meses anteriores)",
          t.loc["Dani", "realismo"] in ("improbable", "exigente", "alcanzable"))
    L = S.lectura(base, sim)
    check("la lectura avisa lo improbable", any(r["titulo"] == "Carla" for r in L["realismo"]))
    bt = base["backtest"]
    check("el margen de error sale de los meses anteriores", bt and bt["meses"] >= 3 and 0 <= bt["tipico"] < 0.5)
    check("y da una banda alrededor del cierre", sim["banda"][0] < sim["cierre"] < sim["banda"][1])
    check("con el año: la meta acumulada del año", sim.get("anio") and sim["anio"]["meta"] > 0)


def test_sin_historia_y_mes_cerrado():
    df = _datos()
    nuevo = pd.DataFrame([{"Fecha": pd.Timestamp("2026-11-03"), "Asesor": "Eva", "Cliente": "Eva-C0", "Ventas": 0.0}])
    df = pd.concat([df, nuevo], ignore_index=True)
    metas = pd.concat([_metas(df), pd.DataFrame([{"Asesor": "Eva", "_mes": pd.Period("2026-11", "M"), "Meta": 10_000.0}])])
    base = S.base_simulacion(df, "Fecha", "Ventas", metas, "Asesor", "Cliente")
    sim = S.simular(base, {"a_la_mediana": True})
    check("a quien no ha vendido nunca, lo que se le pida es «sin historia»",
          sim["tabla"].set_index("nombre").loc["Eva", "realismo"] == "sin_historia")
    cerrado = _datos(hasta="2026-10-31")
    b = S.base_simulacion(cerrado, "Fecha", "Ventas", _metas(cerrado), "Asesor")
    check("con el mes cerrado no hay nada que simular", b and b.get("cerrado") is True)


def test_metricas_nullable():
    for dtype in ("Int64", "Float64"):
        df = _datos().copy()
        df["Ventas"] = df["Ventas"].round().astype(dtype)
        base = S.base_simulacion(df, "Fecha", "Ventas", _metas(df), "Asesor", "Cliente")
        check(f"la métrica nullable {dtype} funciona en el simulador",
              base is not None and not base.get("cerrado", False) and base["inactivos"] is not None)


def test_la_vista_abre():
    from pathlib import Path
    from streamlit.testing.v1 import AppTest
    raiz = Path(__file__).resolve().parents[1]
    codigo = "\n".join([
        "import sys", f"sys.path.insert(0, {str(raiz)!r})", f"sys.path.insert(0, {str(raiz / 'tests')!r})",
        "from simulador_test import _datos, _metas",
        "from core.profile import profile_sheet",
        "from ui.simulador import render_simulador",
        "item = profile_sheet(_datos(), {'sheet_name': 'V', 'workbook_name': 'v.xlsx'})",
        "render_simulador(item['processed'], item['profile']['schema'], {'primary_metric': 'Ventas'})",
    ])
    at = AppTest.from_string(codigo, default_timeout=240)
    at.run()
    if at.exception:
        raise AssertionError(at.exception[0].message)
    html = " ".join(str(m.value) for m in at.markdown)
    check("la vista abre con su conclusión y sus cifras", "pl-conc" in html and "rd-kpis" in html)
    check("con el tablero de palancas", "Arma tu escenario" in html and len(at.slider) >= 3)


def main():
    test_sin_palancas_es_la_proyeccion_del_tablero()
    test_palancas_hacen_la_cuenta()
    test_rezagados_a_la_mediana_contra_su_meta()
    test_reactivar_clientes()
    test_lo_necesario_para_la_meta()
    test_realismo_y_confianza()
    test_sin_historia_y_mes_cerrado()
    test_metricas_nullable()
    test_la_vista_abre()
    print("\nSimulador: todo en orden.")


if __name__ == "__main__":
    main()
