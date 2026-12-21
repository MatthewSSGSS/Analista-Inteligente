"""Concordancia de entidades y unidades en las lecturas financieras."""
import pandas as pd

from core.finanzas import lectura_financiera
from core.gramatica import cantidad_de, plural, singular
from core.lectura_comun import dimension_entidad
from core.dashboard_engine import build_dashboard
from rendimiento_datos import libro
from consola_test import _unidos


def check(etiqueta, condicion):
    if not condicion:
        raise AssertionError(etiqueta)
    print("OK", etiqueta)


def main():
    for columna, esperado in (("Cliente", "los clientes"), ("Cod Asesor", "los asesores"),
                              ("REGIÓN", "las regiones"), ("Zona", "las zonas"),
                              ("Producto", "los productos"),
                              ("CAMPO_X", "los registros de «campo x»")):
        check(f"plural de {columna}", plural(columna, articulo=True) == esperado)
    for columna, esperado in (("Unidades", "unidad"), ("CAJAS", "caja"),
                              ("Operaciones", "operación"), ("UND", "unidad")):
        check(f"singular de {columna}", singular(columna) == esperado)
    check("concordancia de mes", cantidad_de(1, "mes") == "1 mes"
          and cantidad_de(2, "mes") == "2 meses")
    df = pd.DataFrame({"Cod Asesor": range(10), "Nombre asesor": [f"Asesor {n}" for n in range(10)]})
    schema = {"categorical": [], "ids": ["Cod Asesor"]}
    check("el código se reemplaza por el nombre uno a uno",
          dimension_entidad(df, schema) == "Nombre asesor")
    check("sin nombre se conserva la columna de código para agrupar",
          dimension_entidad(df[["Cod Asesor"]], schema) == "Cod Asesor")

    for wb, hoja, entidad in ((libro(8000), "Ventas", "clientes"),
                              (_unidos()[0], "Consolidado", "asesores")):
        item = wb["sheets"][hoja]
        df, schema = item["processed"], item["profile"]["schema"]
        db = build_dashboard(df, item["profile"])
        lectura = lectura_financiera(df, schema, db)
        check(f"{hoja}: concentración en plural", f"de los {entidad}" in lectura["concentracion"]["lectura"][0])
        check(f"{hoja}: precio en singular",
              any(c["etiqueta"] == "Precio por unidad" for c in lectura["cifras"]))
        from core.descripcion import lectura_descriptiva
        from core.profundo import analisis_profundo, lectura_a_fondo
        descripcion = lectura_descriptiva(df, schema, db)
        check(f"{hoja}: descripción en plural", f"de los {entidad}" in descripcion["concentracion"]["lectura"][0])
        profunda = lectura_a_fondo(analisis_profundo(df, schema, db["primary_metric"], db))
        check(f"{hoja}: valor por unidad",
              any("por unidad" in c["titulo"] for c in profunda["indicadores"]))


if __name__ == "__main__":
    main()
