"""Comprueba la lectura determinista de entidades en preguntas del panel."""
import pandas as pd

from core.agente_entidades import entender
from core.profile import profile_sheet


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print("OK   ", label)


def _datos():
    filas = []
    asesores = ["Ana Gómez", "Ana Ríos", "Luis Mora", "Marta León", "(sin cruce)"]
    for mes in range(8, 12):
        for dia in (3, 12, 24):
            for indice, asesor in enumerate(asesores):
                filas.append({
                    "Fecha": pd.Timestamp(2026, mes, dia),
                    "Región": ("Norte", "Sur", "Centro")[indice % 3],
                    "Nombre asesor": asesor,
                    "Supervisor": ("Jorge Díaz", "Sonia Ruiz")[indice % 2],
                    "Producto": ("Plan Hogar", "Plan Móvil", "Recarga")[indice % 3],
                    "Ventas": 100 + indice + dia,
                })
    perfil = profile_sheet(pd.DataFrame(filas), {"sheet_name": "V", "workbook_name": "v.xlsx"})
    return perfil["processed"], perfil["profile"]["schema"]


def test_valores_y_meses():
    df, schema = _datos()
    e = entender("¿Cómo va Luis en el Norte en septiembre?", df, schema)
    check("Luis se resuelve a su nombre completo", ("Nombre asesor", "Luis Mora") in e.valores)
    check("Norte se reconoce como región", ("Región", "Norte") in e.valores)
    check("septiembre es el periodo 2026-09", e.meses == [pd.Period("2026-09", "M")])
    e = entender("¿Por qué cayó plan hogar?", df, schema)
    check("Plan Hogar gana a coincidencias contenidas", ("Producto", "Plan Hogar") in e.valores)
    e = entender("¿Cómo va Ana?", df, schema)
    check("Ana es ambiguo", not any(columna == "Nombre asesor" for columna, _ in e.valores))
    e = entender("¿Cómo va Marta?", df, schema)
    check("Marta se completa como Marta León", ("Nombre asesor", "Marta León") in e.valores)
    check("Marta no se confunde con marzo", not e.meses)


def test_porcentajes_y_columnas():
    df, schema = _datos()
    e = entender("¿Qué pasa si Luis Mora sube 15 %?", df, schema)
    check("el porcentaje de subida es 0.15", e.porcentaje == 0.15)
    e = entender("¿y si baja 10%?", df, schema)
    check("el porcentaje de bajada es -0.10", e.porcentaje == -0.10)
    e = entender("Ventas por región", df, schema)
    check("región se detecta como dimensión", "Región" in e.dimensiones)
    check("Ventas se detecta como métrica", e.metrica == "Ventas")
    check("una cifra no es una dimensión (Ventas no va en dimensiones)", "Ventas" not in e.dimensiones)
    e = entender("¿Cómo van los supervisores?", df, schema)
    check("supervisores se detecta como dimensión", "Supervisor" in e.dimensiones)


def test_meses_y_marcadores():
    df, schema = _datos()
    e = entender("¿Cómo nos fue el mes pasado?", df, schema)
    check("mes pasado es octubre de 2026", e.meses == [pd.Period("2026-10", "M")])
    e = entender("octubre de 2026", df, schema)
    check("mes con año completo", e.meses == [pd.Period("2026-10", "M")])
    e = entender("sep 2026", df, schema)
    check("abreviatura con año", e.meses == [pd.Period("2026-09", "M")])
    e = entender("sept. 2026", df, schema)
    check("abreviatura sept con punto y año", e.meses == [pd.Period("2026-09", "M")])
    e = entender("(sin cruce)", df, schema)
    check("marcador sin cruce se ignora", not e.valores)
    from core.agente_entidades import _ignorado, normalizar
    check("«(sin cruce)» y «(vacío)» están en la lista de ignorados",
          _ignorado(normalizar("(sin cruce)")) and _ignorado(normalizar("(vacío)")))


def main():
    test_valores_y_meses()
    test_porcentajes_y_columnas()
    test_meses_y_marcadores()
    print("\nAgente entidades: todo en orden.")


if __name__ == "__main__":
    main()
