"""Este año contra el anterior (core/anio_vs_anio.py y el Tablero del mes).

El panel no mostraba la ejecución ni el cumplimiento de 2026 contra 2025: solo una variación suelta del
mismo mes y el acumulado sin meta. Esta prueba protege lo que ahora sí se muestra:

- el acumulado compara los MISMOS meses completos de los dos años (cálculo a mano);
- el cumplimiento de cada año es contra la meta de ese año, y la diferencia va en puntos;
- el mes a medias no entra en el acumulado ni se juzga;
- un mes del año anterior sin registros es «sin dato», no cero;
- por elemento, cada uno contra SU meta de cada año, el grupo completo, el que más retrocede primero;
- sin año anterior no se inventa nada (None), y el Tablero lo trae en `bloques["anio"]`.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.anio_vs_anio import comparar_anios  # noqa: E402


def check(label: str, condition: bool) -> None:
    if not condition:
        raise AssertionError(label)
    print(f"OK  {label}")


def cerca(a, b, tol=1e-9):
    return a is not None and b is not None and abs(a - b) <= tol * max(1.0, abs(b))


def _datos():
    """Dos regiones, ene 2025 → abr 2026 (abril a medias: 10 de 30 días). Marzo 2025 sin registros."""
    filas, metas = [], []
    for p in pd.period_range("2025-01", "2026-04", freq="M"):
        if p == pd.Period("2025-03", "M"):
            continue
        for region, base, meta in (("Norte", 100.0, 100.0), ("Sur", 50.0, 60.0)):
            subir = 1.10 if p.year == 2026 else 1.0
            # Sur mejora en 2026; Norte se queda igual en ventas pero su meta sube un 20 %.
            valor = base * (subir if region == "Sur" else 1.0)
            m = meta * (1.2 if (region == "Norte" and p.year == 2026) else 1.0)
            dias = [1, 5, 10] if p == pd.Period("2026-04", "M") else [1, 10, 20]
            for d in dias:
                filas.append({"Fecha": pd.Timestamp(year=p.year, month=p.month, day=d), "Región": region,
                              "Ventas": valor / 3})
            metas.append({"Región": region, "_mes": p, "Meta": m})
    return pd.DataFrame(filas), pd.DataFrame(metas)


def test_acumulado_a_mano():
    df, metas = _datos()
    f, v = pd.to_datetime(df["Fecha"]), df["Ventas"].astype(float)
    d = comparar_anios(f, v, pd.Period("2026-04", "M"), True, metas, df, "Región")
    acum = d["acumulado"]
    # Meses completos de 2026: ene, feb, mar. Marzo 2025 no tiene datos → solo ene y feb son comparables.
    check("el acumulado son los meses completos con dato el año anterior (ene–feb)", acum["meses"] == [1, 2])
    real = 2 * (100 + 55.0)
    real_ant = 2 * (100 + 50.0)
    check("ejecución 2026 = suma a mano", cerca(acum["real"], real))
    check("ejecución 2025 = suma a mano de los mismos meses", cerca(acum["real_ant"], real_ant))
    check("variación de la ejecución", cerca(acum["var"], real / real_ant - 1))
    meta, meta_ant = 2 * (120 + 60.0), 2 * (100 + 60.0)
    check("cumplimiento 2026 contra la meta de 2026", cerca(acum["cumpl"], real / meta))
    check("cumplimiento 2025 contra la meta de 2025", cerca(acum["cumpl_ant"], real_ant / meta_ant))
    check("la diferencia va en puntos de cumplimiento", cerca(acum["dif"], real / meta - real_ant / meta_ant))
    check("rango legible", acum["rango"] == "ene–feb")


def test_mes_a_medias_y_sin_dato():
    df, metas = _datos()
    f, v = pd.to_datetime(df["Fecha"]), df["Ventas"].astype(float)
    d = comparar_anios(f, v, pd.Period("2026-04", "M"), True, metas, df, "Región")
    abril = d["meses"][3]
    check("abril va a medias", abril["parcial"])
    check("el mes a medias no se juzga (sin cumplimiento ni variación)", abril["cumpl"] is None and abril["var"] is None)
    check("abril no entra en el acumulado", 4 not in d["acumulado"]["meses"])
    marzo = d["meses"][2]
    check("marzo 2025 sin registros es «sin dato», no cero", marzo["real_ant"] is None and marzo["var"] is None)
    check("los meses que no han llegado de 2026 quedan vacíos", d["meses"][6]["real"] is None)
    check("pero el año anterior se ve completo", d["meses"][6]["real_ant"] is not None)
    check("lo dice en la lectura", any("va a medias" in x for x in d["lectura"]))


def test_por_elemento_contra_su_meta():
    df, metas = _datos()
    f, v = pd.to_datetime(df["Fecha"]), df["Ventas"].astype(float)
    p = comparar_anios(f, v, pd.Period("2026-04", "M"), True, metas, df, "Región")["por_dim"]
    check("compara cumplimiento por elemento", p["con_meta"] and p["n"] == 2)
    norte = next(x for x in p["filas"] if x["nombre"] == "Norte")
    sur = next(x for x in p["filas"] if x["nombre"] == "Sur")
    check("Norte vende igual pero su meta subió: retrocede en cumplimiento", cerca(norte["dif"], 100 / 120 - 1.0))
    check("Norte no cambia en ejecución", cerca(norte["var"], 0.0))
    check("Sur mejora contra su propia meta", cerca(sur["dif"], 55 / 60 - 50 / 60))
    check("el que más retrocede va primero", p["filas"][0]["nombre"] == "Norte")
    check("la lectura nombra al que retrocede", any("Norte" in x and "retrocede" in x for x in p["lectura"]))


def test_sin_anio_anterior():
    df, metas = _datos()
    df = df[pd.to_datetime(df["Fecha"]).dt.year == 2026]
    f, v = pd.to_datetime(df["Fecha"]), df["Ventas"].astype(float)
    check("sin año anterior no hay comparación", comparar_anios(f, v, pd.Period("2026-04", "M"), True, metas, df) is None)


def test_sin_meta_compara_ejecucion():
    df, _ = _datos()
    f, v = pd.to_datetime(df["Fecha"]), df["Ventas"].astype(float)
    d = comparar_anios(f, v, pd.Period("2026-04", "M"), True, None, df, "Región")
    check("sin meta no hay cumplimiento", not d["hay_meta"] and d["acumulado"]["cumpl"] is None)
    check("pero sí la ejecución", d["acumulado"]["var"] is not None and "frente a 2025" in d["titular"])
    check("por elemento compara lo que hace cada uno", d["por_dim"] and not d["por_dim"]["con_meta"])


def test_tablero_con_datos_de_demostracion():
    from core.resumen_dia import metas_disponibles, resumen_del_dia
    from rendimiento_datos import libro
    from ui.components import graficos_svg as G
    from core.diagnostics import _fmt
    wb = libro(8000)
    hoja = next(iter(wb["sheets"]))
    item = wb["sheets"][hoja]
    df, schema = item["processed"], item["profile"]["schema"]
    from core.resumen_dia import metrica_principal
    metrica = metrica_principal(df, schema)
    fecha = schema["dates"][0]
    metas, _, _ = metas_disponibles(df, schema, metrica, fecha, wb, hoja, {})
    r = resumen_del_dia(df, schema, None, metas, metrica, None)
    a = r["bloques"]["anio"]
    check("el Tablero trae la comparación con el año anterior", a is not None and a["acumulado"] is not None)
    f = pd.to_datetime(df[fecha])
    meses = a["acumulado"]["meses"]
    mano = float(df.loc[(f.dt.year == a["anio"]) & f.dt.month.isin(meses), metrica].sum())
    mano_ant = float(df.loc[(f.dt.year == a["anio_ant"]) & f.dt.month.isin(meses), metrica].sum())
    check("ejecución del año = suma a mano", cerca(a["acumulado"]["real"], mano, 1e-6))
    check("ejecución del año anterior = suma a mano", cerca(a["acumulado"]["real_ant"], mano_ant, 1e-6))
    check("los gráficos se dibujan", "<svg" in G.anios_columnas(a["meses"], _fmt, a["anio"], a["anio_ant"]))
    if a["hay_meta"]:
        check("el de cumplimiento también", "<svg" in G.cumplimiento_anios(a["meses"], a["anio"], a["anio_ant"]))


def test_fechas_y_proyeccion():
    from core.anio_vs_anio import años_disponibles
    from core.forecast import proyeccion_cierre
    from core.como_vamos import como_vamos
    df, metas = _datos()
    viejo = df[df["Fecha"].dt.year == 2025].copy()
    viejo["Fecha"] -= pd.DateOffset(years=2)
    df = pd.concat([viejo, df], ignore_index=True)
    f, v = df["Fecha"], df["Ventas"]
    p = pd.Period("2026-04", "M")
    d = comparar_anios(f, v, p, True, metas, df, "Región", anio=2026, contra=2023, hasta=1)
    check("años con datos", años_disponibles(f) == [2023, 2025, 2026])
    check("corte y años elegidos", d["anio_ant"] == 2023 and d["acumulado"]["meses"] == [1])
    check("curva de cumplimiento", cerca(d["meses"][0]["acum"], 155 / 180))
    pc = proyeccion_cierre(df, {"dates": ["Fecha"]}, "Ventas", "Fecha", p - 1, True, True)
    anual = next(x for x in pc["filas"] if x["tipo"] == "anio")
    curso = next(x for x in pc["filas"] if x["tipo"] == "en_curso")
    cv = como_vamos(df, "Fecha", "Ventas", metas)
    check("proyección anual con cierre del mes del panel",
          cerca(d["proyeccion"]["estimado"], anual["estimado"] - curso["estimado"] + cv["total"]["proyeccion"]))
    cerrado = comparar_anios(f, v, p, True, metas, anio=2025, contra=2023)
    check("año cerrado sin proyección", cerrado["hasta"] == 12 and cerrado["proyeccion"] is None)


def test_controles_de_la_vista():
    from streamlit.testing.v1 import AppTest
    codigo = """
from rendimiento_datos import libro
from ui.anio_contra_anio import render_anios
wb = libro(8000)
item = wb["sheets"]["Ventas"]
render_anios(item["processed"], item["profile"]["schema"], {}, wb, "Ventas", {})
"""
    at = AppTest.from_string(codigo, default_timeout=60).run()
    check("Año contra año con controles", not at.exception and at.selectbox(key="rd_aa_anio").value == 2026)
    at.selectbox(key="rd_aa_anio").set_value(2025).run()
    check("cambiar foco actualiza comparación", not at.exception and at.selectbox(key="rd_aa_contra").value == 2026)
    at.selectbox(key="rd_aa_hasta").set_value(1).run()
    check("cambiar corte conserva selección", not at.exception and
          at.session_state["rd_aa_preferencias"]["hasta"] == 1)


def test_proyeccion_por_ritmo():
    """Por elemento el HTML no corre modelos (cientos de llamadas a 1,5 s): mes que falta = el mismo mes
    del año anterior × el crecimiento de este año en los meses completos."""
    df, metas = _datos()
    sur = df[df["Región"] == "Sur"]
    f, v = pd.to_datetime(sur["Fecha"]), sur["Ventas"].astype(float)
    d = comparar_anios(f, v, pd.Period("2026-04", "M"), True, None, proyeccion="ritmo")
    p = d["proyeccion"]
    # Sur vende 55 en 2026 contra 50 en 2025 (×1,1). Abril a medias lleva 55; mayo–dic = 50 × 1,1.
    check("abril a medias se estima con su mes del año anterior × 1,1", cerca(d["meses"][3]["proyeccion"], 55.0))
    check("los meses que faltan = año anterior × crecimiento", cerca(d["meses"][11]["proyeccion"], 55.0))
    check("cierre por ritmo = lo cerrado + lo estimado", cerca(p["estimado"], 55.0 * 12))
    check("sin rango inventado", p["minimo"] is None and p["maximo"] is None)
    check("2025 sin marzo no es un año completo: no se compara el cierre", p["var"] is None)
    check("la lectura dice que es al ritmo de este año", p["lectura"].startswith("Al ritmo de este año"))


def test_cierre_con_meta_y_año_incompletos():
    df, metas = _datos()
    d = comparar_anios(pd.to_datetime(df["Fecha"]), df["Ventas"].astype(float), pd.Period("2026-04", "M"), True, metas)
    p = d["proyeccion"]
    check("hay cierre estimado", p.get("estimado") is not None)
    check("sin meta de may–dic no se inventa el cumplimiento del año", p["cumpl"] is None and p["meta"] is None)
    check("y dice qué meses faltan", p["nota_meta"] == "Falta la meta de may a dic: el cierre no se puede medir "
                                                       "contra la meta del año.")
    check("2025 sin marzo: el cierre de 12 meses no se compara con 11", p["var"] is None and "+" not in p["lectura"])
    check("y lo dice", "no tiene los 12 meses" in p["lectura"])


def main():
    test_proyeccion_por_ritmo()
    test_cierre_con_meta_y_año_incompletos()
    test_fechas_y_proyeccion()
    test_acumulado_a_mano()
    test_mes_a_medias_y_sin_dato()
    test_por_elemento_contra_su_meta()
    test_sin_anio_anterior()
    test_sin_meta_compara_ejecucion()
    test_tablero_con_datos_de_demostracion()
    test_controles_de_la_vista()
    print("\nTodo bien: este año contra el anterior.")


if __name__ == "__main__":
    main()
