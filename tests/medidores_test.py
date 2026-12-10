"""Los medidores contestan dónde estamos frente a una vara; las gráficas explican tiempo, grupo o composición.
Un medidor solo aparece cuando hay meta y mide cada elemento contra su propia referencia.

PYTHONPATH=. python tests/medidores_test.py
"""
import pandas as pd

from core import como_vamos as CV
from core.inicio import CIERRE, lo_que_tienes_que_saber
from core.resumen_dia import _por_dim
from ui.components import graficos_svg as G


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print("OK  ", label)


def _cv(grupos, con_meta=True):
    if con_meta:
        real = [45.0, 40.0, 30.0] + [25.0] * max(0, grupos - 3)
        meta = [50.0] * grupos
        frame = pd.DataFrame({"nombre": [f"Zona {i + 1}" for i in range(grupos)], "real": real, "meta": meta,
                              "cumplimiento": [a / b for a, b in zip(real, meta)],
                              "estado": ([CV.AL_DIA, CV.CERCA, CV.ATRASADO] + [CV.ATRASADO] * max(0, grupos - 3)),
                              "var_anterior": [0.1] * grupos, "anterior": [1.0] * grupos})
    else:
        frame = pd.DataFrame({"nombre": [f"Zona {i + 1}" for i in range(grupos)], "real": [10.0] * grupos,
                              "meta": [None] * grupos, "cumplimiento": [None] * grupos,
                              "estado": [""] * grupos, "var_anterior": [0.1] * grupos,
                              "anterior": [1.0] * grupos})
    return {"por_dim": frame, "corte": {"parcial": True}, "ritmo": {"parte": 0.5},
            "meta_por_dim": con_meta, "dim": "Región", "mes_anterior": pd.Period("2026-10", "M")}


def main():
    verde = G.medidor_mini(1.0, 1.0, "Región norte", "50M de 50M")
    ambar = G.medidor_mini(.95, 1.0, "Región centro", "47.5M de 50M")
    rojo = G.medidor_mini(.89, 1.0, "Región sur", "44.5M de 50M")
    check("mini verde contra su referencia", 'stroke="var(--green)"' in verde)
    check("mini ámbar desde 90 % de la referencia", 'stroke="var(--amber)"' in ambar)
    check("mini rojo debajo de 90 % de la referencia", 'stroke="var(--red)"' in rojo)
    check("mini con raya en la referencia", 'class="rd-med-meta"' in verde)
    escapado = G.medidor_mini(.9, 1, 'Región <Zona>', '45M & 50M')
    check("mini escapa texto y conserva tildes", '&lt;Zona&gt;' in escapado and '45M &amp; 50M' in escapado
          and "Región" in escapado and "?" not in escapado)
    una = [{"nombre": "A", "valor": 1, "ref": 1, "cifra": "1 de 1"}]
    check("fila vacía con un elemento", G.fila_medidores(una) == ""
          and G.fila_medidores([{"nombre": str(i), "valor": 1, "ref": 1, "cifra": "1 de 1"} for i in range(7)]) == "")
    fila = G.fila_medidores([{"nombre": str(i), "valor": .9, "ref": 1, "cifra": "9 de 10"} for i in range(3)])
    check("tres filas producen tres SVG", fila.count("<svg") == 3)

    tres = _por_dim(_cv(3))
    check("el tablero entrega los tres elementos con meta", len(tres["medidores"]) == 3)
    check("las cifras del grupo usan real y meta", [x["cifra"] for x in tres["medidores"]] ==
          ["45 de 50", "40 de 50", "30 de 50"])
    check("grupo de ocho sin fila de medidores", "medidores" not in _por_dim(_cv(8)))
    check("sin metas no hay fila de medidores", "medidores" not in _por_dim(_cv(3, False)))

    curva = {"dias_mes": 30, "actual": [(1, 10), (2, 20)], "anterior": [], "meta_curva": [],
             "meta": 100, "proyeccion": 90}
    datos = {"total": {"real": 50, "meta": 100, "cumplimiento": .5, "cumplimiento_proyectado": .9,
                        "proyeccion": 90, "falta": 50, "por_dia": 5},
             "corte": {"parcial": True, "restantes": 10, "mes": "noviembre"},
             "bloques": {"por_dim": None, "movimientos": None, "curva": curva}, "frases": [],
             "titular": "Mes en curso", "estado": "mal", "anillo": None, "jugadas": []}
    cierre = next(p for p in lo_que_tienes_que_saber(datos) if p["clave"] == CIERRE)
    check("Inicio representa el cierre contra meta con la proyección", cierre["grafico"]["tipo"] == "cierre"
          and cierre["grafico"]["valor"] == .9)

    # Con datos de verdad (no un diccionario armado a mano): el resumen del día SÍ trae lo que Inicio
    # necesita para el medidor del cierre, y el tablero busca un nivel chico (región) para la fila de
    # medidores cuando el desglose principal tiene más de 6 (asesores).
    import sys
    sys.path.insert(0, "tests")
    from consola_test import _unidos
    from core.dashboard_engine import build_dashboard
    from core.resumen_dia import metas_disponibles, resumen_del_dia
    wb, _ = _unidos()
    item = wb["sheets"]["Consolidado"]
    df, sch = item["processed"], item["profile"]["schema"]
    metas, _, _ = metas_disponibles(df, sch, "Valor venta", "Fecha", wb, "Consolidado", {})
    r = resumen_del_dia(df, sch, build_dashboard(df, item["profile"]), metas, "Valor venta")
    real = next(p for p in lo_que_tienes_que_saber(r) if p["clave"] == CIERRE)
    check("con datos reales, el punto 4 de Inicio lleva el medidor del cierre",
          real["grafico"] and real["grafico"]["tipo"] == "cierre"
          and abs(real["grafico"]["valor"] - r["total"]["proyeccion"] / r["total"]["meta"]) < 1e-9)
    pdim = r["bloques"]["por_dim"]
    check("el tablero pone medidores a un nivel de 2 a 6 con meta aunque las barras sean de más de 6",
          pdim["n"] > 6 and 2 <= len(pdim.get("medidores") or []) <= 6 and pdim.get("medidores_dim"))
    cv_reg = CV.como_vamos(df, "Fecha", "Valor venta", metas, pdim["medidores_dim"])
    a_mano = cv_reg["por_dim"].dropna(subset=["meta"])
    check("cada medidor de la fila = real ÷ meta de su grupo",
          all(abs(m["valor"] - float((a_mano["real"] / a_mano["meta"])[a_mano["nombre"].astype(str) == m["nombre"]]
                                     .iloc[0])) < 1e-9 for m in pdim["medidores"]))

    from ui.person_profile import _datos_caso
    filas_caso = pd.DataFrame({"Fecha": pd.to_datetime(["2026-11-05", "2026-11-10", "2026-11-05", "2026-11-10"]),
                               "Persona": ["A", "A", "B", "B"], "Venta": [20, 25, 50, 10],
                               "Meta": [100, 100, 200, 200]})
    schema = {"dates": ["Fecha"], "categorical": ["Persona"], "ids": [], "meta_declarada": "Meta"}
    caso = _datos_caso(filas_caso, schema, "Persona", "A", filas_caso[filas_caso["Persona"] == "A"],
                       "Venta", "persona", "", ["Venta"], {"Venta": "revenue"})
    check("el caso compara 45 de meta 100 sin multiplicar la meta repetida", caso["cumplimiento"]["valor"] == .45
          and caso["cumplimiento"]["ref"] == 1.0)


if __name__ == "__main__":
    main()
