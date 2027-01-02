"""Las correcciones de una hoja, anotadas paso a paso para poder repetirlas sobre el archivo del día siguiente.

«🧹 Ordenar y corregir» y «🔎 Columnas» cambian la hoja abierta. Cuando los datos llegan solos (core/automatico.py) el
archivo nuevo viene otra vez sin corregir: sin esta receta habría que repetir el trabajo cada mañana. Cada paso queda
en `item["receta"]`:

    {"tipo": "ordenar", "nombres": {}, "fechas": [], "valores": {}, "repetidas": bool, "ordenar": bool}
    {"tipo": "papeles", "papeles": {columna: papel}}

No depende de Streamlit.
"""
from __future__ import annotations


def dar_paso(item: dict, paso: dict, hoja: str, archivo: str) -> list:
    """Aplica un paso a la hoja, lo anota y devuelve lo que se hizo. Lanza ValueError (con un mensaje para la
    persona) si no se puede; en ese caso la hoja queda como estaba."""
    df, schema = item["processed"], item["profile"]["schema"]
    antes = (df, schema, item["profile"].get("quality"))
    if paso["tipo"] == "papeles":
        from .columnas import aplicar_papeles
        from .quality import assess
        nuevo_df, nuevo_schema = aplicar_papeles(df, schema, paso["papeles"])
        perfil = {**item["profile"], "schema": nuevo_schema, "quality": assess(nuevo_df, nuevo_schema)}
        hecho = []
    else:
        from .organizar import aplicar, volver_a_leer
        tabla, hecho = aplicar(df, schema, nombres=paso.get("nombres") or {}, fechas=paso.get("fechas") or [],
                               valores=paso.get("valores") or {}, quitar_repetidas=bool(paso.get("repetidas")),
                               ordenar=bool(paso.get("ordenar")))
        nuevo = volver_a_leer(tabla, item, {"sheet_name": hoja, "workbook_name": archivo}, paso.get("nombres"), hecho)
        nuevo_df = nuevo["processed"]
        log = list(item["profile"].get("cleaning_log") or [])
        perfil = {**item["profile"], **nuevo["profile"],
                  "cleaning_log": log + [x for x in nuevo["profile"].get("cleaning_log", []) if x not in log]}
    # Se guarda una sola vez cómo estaba al cargar, para poder volver.
    item.setdefault("antes_de_corregir", antes)
    item["processed"], item["profile"] = nuevo_df, perfil
    item["version_columnas"] = item.get("version_columnas", 0) + 1
    item["receta"] = [*(item.get("receta") or []), paso]
    return hecho


def deshacer(item: dict) -> None:
    """«Volver a como lo leí al principio»."""
    df, schema, calidad = item.pop("antes_de_corregir")
    item["processed"] = df
    item["profile"] = {**item["profile"], "schema": schema, "quality": calidad}
    item["version_columnas"] = item.get("version_columnas", 0) + 1
    item.pop("receta", None)


def repetir(item: dict, receta: list, hoja: str, archivo: str) -> int:
    """La receta sobre una lectura nueva. Un paso que ya no aplica (la columna no vino) no detiene a los demás y se
    conserva por si vuelve. Devuelve cuántos no se pudieron aplicar."""
    fallidos = 0
    for paso in receta or []:
        try:
            dar_paso(item, paso, hoja, archivo)
        except Exception:
            fallidos += 1
    if receta:
        item["receta"] = list(receta)
    return fallidos
