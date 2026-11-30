"""Regresión del análisis a fondo (core/profundo.py): que no se escape nada y que no invente.

Se arma una base comercial con historias conocidas y se exige encontrarlas todas:
- un asesor que dejó de registrar hace 2 meses (el detector viejo de diagnostics solo miraba
  el mes anterior, que ya estaba en cero, y no lo veía);
- un equipo que cumple la meta solo gracias a una persona;
- una ciudad que cae mucho más que el resto frente al año pasado (no la temporada);
- un canal que vende más unidades pero más baratas (volumen sube, precio baja);
- una asesora que crece muy por encima del grupo;
- un valor mal escrito, que se avisa ANTES y no cuenta como otra ciudad.

Y lo contrario, que pesa igual: con datos al azar no debe salir ningún «dejó de registrar»,
«cae», «crece» ni «cumple gracias a uno» (con 1.500 productos, algo que a uno le pasa 1 vez en
100 le pasa a 15). Un directorio (una fila por punto con su fecha de apertura) no es una tabla
de actividad. Las cifras se comparan con el cálculo hecho a mano y volumen + mezcla + precio
debe sumar exactamente el cambio.

Se corre igual que tests/smoke_test.py: PYTHONPATH=. python tests/profundo_test.py
"""
import warnings

import numpy as np
import pandas as pd

from core.profile import profile_sheet
from core.profundo import analisis_profundo, _plural

warnings.filterwarnings("ignore")


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print("OK  ", label)


def _leer(df):
    item = profile_sheet(df, context={"sheet_name": "H", "workbook_name": "prueba.xlsx"})
    return item["processed"], item["profile"]["schema"]


def _base_con_historias(seed=7):
    rng = np.random.default_rng(seed)
    meses = pd.date_range("2024-07-01", "2026-10-01", freq="MS")
    ciudades = {"Norte": ["Cúcuta", "Ocaña"], "Centro": ["Tunja", "Duitama"], "Sur": ["Neiva", "Pitalito"]}
    supervisores = {"Norte": ["Sofía Ruiz", "Iván Mora"], "Centro": ["Rosa Gil", "Hugo León"], "Sur": ["Eva Paz", "Saúl Ríos"]}
    nombres = iter(["Pedro Pérez", "Estrella Díaz", "Luis Vega", "Nora Cano", "Juan Soto", "Ana Lara", "Raúl Peña",
                    "Lina Mejía", "Tomás Gil", "Luz Arias", "Omar Paz", "Celia Ruiz", "Dario Vélez", "Elsa Rojas",
                    "Felipe Ortiz", "Gloria Díaz", "Hernán Cruz", "Inés Pardo", "Jorge Leal", "Karla Mena",
                    "Mario Sosa", "Nidia Toro", "Óscar Ruiz", "Paula Vera"])
    filas = []
    for region, sups in supervisores.items():
        for sup in sups:
            for _ in range(4):
                asesor = next(nombres)
                canal = "Calle" if asesor in {"Hernán Cruz", "Inés Pardo", "Jorge Leal", "Karla Mena", "Mario Sosa"} else "Tienda"
                hab = 0.78 if sup == "Sofía Ruiz" else 1.0
                for p in range(3):
                    ciudad = ciudades[region][p % 2]
                    for i, f in enumerate(meses):
                        if asesor == "Pedro Pérez" and f >= pd.Timestamp("2026-09-01"):
                            continue                                           # dejó de registrar
                        temporada = 1.3 if f.month == 12 else 0.85 if f.month == 1 else 1.0
                        factor = hab * temporada * (1 + 0.004 * i)
                        if asesor == "Estrella Díaz":
                            factor *= 3.0                                      # la que sostiene al equipo
                        if ciudad == "Ocaña" and f >= pd.Timestamp("2026-06-01"):
                            factor *= 0.55                                     # cae mucho más que el resto
                        if asesor == "Luz Arias" and f.year == 2026:
                            factor *= 1 + 0.09 * f.month                       # crece por encima del grupo
                        for linea, precio, base in (("Básico", 20000, 14), ("Plus", 80000, 4)):
                            unidades = int(rng.poisson(base * factor))
                            p_real = precio * (1 - (0.03 * f.month if canal == "Calle" and f.year == 2026 else 0))
                            filas.append({"Fecha": f, "Región": region, "Ciudad": ciudad, "Canal": canal, "Supervisor": sup,
                                          "Asesor": asesor, "Punto": f"PDV {asesor.split()[0]} {p + 1}", "Línea": linea,
                                          "Unidades": unidades, "Ventas": round(unidades * p_real * rng.normal(1, 0.02), -2),
                                          "Meta": round(base * hab_meta(sup) * temporada * (1 + 0.004 * i) * precio, -3)})
    df = pd.DataFrame(filas)
    df.loc[df.sample(6, random_state=1).index, "Ciudad"] = "Cucuta"   # sin tilde: lo unifica la limpieza
    df.loc[df[df["Ciudad"] == "Tunja"].sample(5, random_state=2).index, "Ciudad"] = "Tunjaa"   # mal escrita
    return df


def hab_meta(sup):
    return 1.0


def _con_titulo(r, tipo):
    return [h for h in r["hallazgos"] if h["tipo"] == tipo]


def historias():
    df, sc = _leer(_base_con_historias())
    r = analisis_profundo(df, sc)
    titulos = " | ".join(h["titulo"] for h in r["hallazgos"])
    print("    ", titulos[:600])
    check("el mes analizado es octubre 2026 con año pasado y acumulado",
          str(r["contexto"]["mes_b"]) == "2026-10" and r["contexto"]["anual"] and r["contexto"]["acumulado"])
    check("primero avisa el valor mal escrito", r["hallazgos"][0]["tipo"] == "calidad" and "Tunjaa" in r["hallazgos"][0]["texto"])
    check("y «Tunjaa» no se cuenta como otra ciudad en los hallazgos", "Tunjaa" not in titulos)
    dejo = _con_titulo(r, "dejo")
    check("Pedro Pérez dejó de registrar (hace 2 meses)", any("Pedro Pérez" in h["titulo"] and "2 meses" in h["texto"] for h in dejo))
    check("sus puntos no salen uno por uno", not any(h["titulo"].startswith("Punto") for h in dejo)
          and "punto" in next(h["texto"] for h in dejo if "Pedro Pérez" in h["titulo"]))
    dep = _con_titulo(r, "depende")
    check("Sofía Ruiz cumple gracias a Estrella Díaz", any("Sofía Ruiz" in h["titulo"] and "Estrella Díaz" in h["titulo"] for h in dep))
    cae = _con_titulo(r, "cae")
    check("Ocaña cae más que el resto", any("Ocaña" in h["titulo"] for h in cae))
    check("y se compara contra el año pasado", any("Ocaña" in h["titulo"] and "año pasado" in h["texto"] for h in cae))
    pal = _con_titulo(r, "palanca")
    check("Calle vende más pero a menor valor", any("Calle" in h["titulo"] and "menor valor" in h["titulo"] for h in pal))
    sube = _con_titulo(r, "sube")
    check("Luz Arias crece más que el resto", any("Luz Arias" in h["titulo"] for h in sube))
    check("Estrella no tapa a Luz: se cuentan aparte", any("Luz Arias" in h["titulo"] for h in sube))

    # Las cifras, contra el cálculo a mano
    m = df["Fecha"].dt.to_period("M")
    oct26, sep26, oct25 = pd.Period("2026-10", "M"), pd.Period("2026-09", "M"), pd.Period("2025-10", "M")
    v = lambda mask: float(df.loc[mask, "Ventas"].sum())
    fila = next(f for f in r["tablero"] if f["columna"] == "Ventas")
    check("ventas del mes = suma a mano", abs(fila["mes"] - v(m == oct26)) < 1e-6)
    check("vs mes anterior = a mano", abs(fila["vs_mes_anterior"] - (v(m == oct26) / v(m == sep26) - 1)) < 1e-9)
    check("vs año pasado = a mano", abs(fila["vs_anio_pasado"] - (v(m == oct26) / v(m == oct25) - 1)) < 1e-9)
    mx = r["mezcla"]
    t = mx["total"]
    check("volumen + mezcla + precio = cambio (total)", abs(t["volumen"] + t["mezcla"] + t["precio"] - t["cambio"]) < 1e-6)
    check("volumen + mezcla + precio = cambio (cada segmento)",
          all(abs(s["volumen"] + s["mezcla"] + s["precio"] - s["cambio"]) < 1e-6 for s in mx["segmentos"]))
    check("el cambio es el de oct-25 → oct-26", abs(t["cambio"] - (v(m == oct26) - v(m == oct25))) < 1e-6)
    for info in r["dimensiones"]:
        if "participacion" in info["tabla"].columns:
            check(f"participaciones de {info['etiqueta']} suman 100%", abs(info["tabla"]["participacion"].sum() - 1) < 1e-9)
            break


def sin_historias():
    """Datos al azar: nada que decir sobre nadie."""
    rng = np.random.default_rng(11)
    n = 60_000
    df = pd.DataFrame({"Fecha": rng.choice(pd.date_range("2024-01-01", "2026-10-31", freq="D"), n),
                       "Región": rng.choice(["A", "B", "C", "D"], n),
                       "Vendedor": rng.choice([f"Vendedor {i}" for i in range(80)], n),
                       "Producto": rng.choice([f"Ref {i}" for i in range(1500)], n),
                       "Unidades": rng.integers(1, 20, n), "Ventas": rng.integers(1, 1000, n) * 1000})
    df, sc = _leer(df)
    r = analisis_profundo(df, sc)
    tipos = {h["tipo"] for h in r["hallazgos"]}
    check("al azar: nadie «dejó de registrar», «cae», «crece» ni «depende de uno»",
          not tipos & {"dejo", "cae", "sube", "depende"})


def formas_raras():
    rng = np.random.default_rng(3)
    df, sc = _leer(pd.DataFrame({"Ciudad": rng.choice(["Cali", "Pasto"], 200), "Ventas": rng.integers(1, 99, 200)}))
    r = analisis_profundo(df, sc)
    check("sin fecha: avisa y no falla", r["aviso"] and not r["dimensiones"])
    check("y en una tabla de 2 columnas no llama «repetidas» a las coincidencias", r["calidad"]["repetidas"] == 0)
    df, sc = _leer(pd.DataFrame({"Fecha": pd.date_range("2024-01-01", periods=400, freq="D"),
                                 "Responsable": rng.choice(["Ana Gómez", "Luis Díaz", "Marta Ruiz"], 400),
                                 "Estado": rng.choice(["Abierto", "Cerrado"], 400)}))
    r = analisis_profundo(df, sc)
    check("sin números: cuenta registros", r["metrica"] == "_registros" and r["tablero"])
    directorio = pd.DataFrame({"Código PDV": range(1000, 1300),
                               "Asesor": rng.choice(["Ana Gómez", "Luis Díaz", "Marta Ruiz", "Pedro Ríos"], 300),
                               "Ciudad": rng.choice(["Cali", "Pasto", "Neiva"], 300),
                               "Fecha de apertura": rng.choice(pd.date_range("2019-01-01", "2023-06-30", freq="D"), 300),
                               "Latitud": rng.uniform(2, 11, 300), "Longitud": rng.uniform(-77, -72, 300)})
    df, sc = _leer(directorio)
    r = analisis_profundo(df, sc)
    check("directorio: la métrica no es una coordenada", r["metrica"] not in {"Latitud", "Longitud"})
    check("directorio: no dice que alguien «dejó de registrar» porque no abrió puntos",
          not [h for h in r["hallazgos"] if h["tipo"] == "dejo"])
    check("plurales en español", _plural(7, "Punto de venta") == "7 puntos de venta" and _plural(2, "Asesor") == "2 asesores"
          and _plural(3, "Región") == "3 regiones" and _plural(1, "Jefe de zona") == "1 jefe de zona")


def main():
    historias()
    sin_historias()
    formas_raras()
    print("\nAnálisis a fondo: todo OK.")


if __name__ == "__main__":
    main()
