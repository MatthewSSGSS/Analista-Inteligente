"""«Meta ventas» es la meta de «Valor neto»: la venta con otro nombre.

En un archivo en español, «Meta ventas» no se reconocía como la meta de «Valor neto» o «Facturación» (en inglés,
«Sales Target» con «Net Amount» sí). Y una meta del mes repetida en cada venta se descartaba cuando su suma pasaba
de 50 veces lo vendido, algo normal con muchas ventas por asesor. Lo que no debe pasar: que la meta de otra cosa
(unidades, clientes) se tome como la de la venta.

PYTHONPATH=. python tests/meta_ventas_test.py
"""
import io
import warnings

import pandas as pd

from core.consolidar import consolidar, metas_para
from core.contexto import real_y_meta
from core.loader import load_workbook
from core.performance import columna_meta
from core.profile import profile_sheet

warnings.filterwarnings("ignore")
CASO = {"Ana Ruiz": (100_000, 200_000), "Luis Mora": (15_000, 10_000), "Eva Paz": (40_000, 50_000)}
METAS = {"Ana Ruiz": 600_000, "Eva Paz": 150_000, "Luis Mora": 30_000}


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print("OK  ", label)


def _perfil(venta, meta, n=10, ingles=False, **extra):
    filas = [{"Order Date" if ingles else "Fecha": f"2026-{mes:02d}-{i % 28 + 1:02d}",
              "Sales Rep" if ingles else "Asesor": a, venta: v / n, meta: m, **{k: f(v / n, i) for k, f in extra.items()}}
             for mes in (8, 9, 10) for a, (v, m) in CASO.items() for i in range(n)]
    item = profile_sheet(pd.DataFrame(filas))
    return item["processed"], item["profile"]["schema"]


def test_se_reconoce():
    for venta, meta, ingles in (("Valor neto", "Meta ventas", False), ("Facturación", "Meta de venta", False),
                                ("Valor", "Presupuesto facturación", False), ("Valor neto", "Meta", False),
                                ("Net Amount", "Sales Target", True), ("Revenue", "Sales Goal", True)):
        for n in (10, 120):     # con 120 ventas al mes, la suma por fila pasa de 50 veces lo vendido
            df, schema = _perfil(venta, meta, n, ingles)
            check(f"«{meta}» es la meta de «{venta}» ({n} ventas al mes)", columna_meta(df, schema, venta) == meta)
            r = real_y_meta(df, schema, venta, "Sales Rep" if ingles else "Asesor")
            check("  y se cuenta una vez por persona y mes", r["meta"].round().to_dict() == METAS)


def test_no_se_confunde():
    df, schema = _perfil("Valor neto", "Meta unidades", Unidades=lambda v, i: i % 5 + 1)
    check("«Meta unidades» no es la meta del valor", columna_meta(df, schema, "Valor neto") is None)
    df, schema = _perfil("Valor neto", "Meta ventas", Ventas=lambda v, i: v * 1.1)
    check("si hay una columna «Ventas», la meta es de ella", columna_meta(df, schema, "Valor neto") is None
          and columna_meta(df, schema, "Ventas") == "Meta ventas")
    df, schema = _perfil("Costo", "Meta ventas")
    check("«Meta ventas» no es la meta del costo", columna_meta(df, schema, "Costo") is None)
    df, schema = _perfil("Valor neto", "Meta clientes")
    check("«Meta clientes» no es la meta de la venta", columna_meta(df, schema, "Valor neto") is None)


def _libro(nombre, df):
    b = io.BytesIO()
    df.to_excel(b, index=False)
    b.seek(0)
    b.name = nombre
    return load_workbook(b)


def test_en_archivo_aparte():
    ventas = pd.DataFrame([{"Fecha": f"2026-{mes:02d}-{i + 1:02d}", "Asesor": a, "Valor neto": v / 20, "Costo": v / 20 * .7}
                           for mes in (8, 9) for a, (v, _) in CASO.items() for i in range(20)])
    # A propósito, del tamaño del costo: por la escala se habría tomado como la meta del costo.
    metas = pd.DataFrame([{"Asesor": a, "Mes": f"2026-{mes:02d}-01", "Meta ventas": v * .7}
                          for mes in (8, 9) for a, (v, _) in CASO.items()])
    union = consolidar([_libro("ventas.xlsx", ventas), _libro("metas.xlsx", metas)])
    tabla, _ = metas_para(union, "Valor neto")
    check("en un archivo aparte, «Meta ventas» mide «Valor neto»",
          tabla is not None and round(tabla["Meta"].sum()) == round(metas["Meta ventas"].sum()))
    otra, _ = metas_para(union, "Costo")
    check("y no el costo, aunque se le parezca en tamaño", otra is None or not len(otra))


if __name__ == "__main__":
    test_se_reconoce()
    test_no_se_confunde()
    test_en_archivo_aparte()
    print("\nMeta ventas test completado sin errores.")
