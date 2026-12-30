import re
import pandas as pd
from .dates import (MES_ENCABEZADO, anio_probable, detect_date, extract_year_hint,
                    is_month_name_series, month_year_series)
from .semantic_engine import interpret_dataframe
from .abreviaturas import nombre_para_buscar
from .por_valores import completar_por_valores
from .encabezados import AMBIGUOS_INGLES, palabras_ingles

ID_RE = re.compile(r"(^id$|(^|[_\s-])id([_\s-]|$)|codigo|código|sku|factura|documento|numero|número)|"
                   + palabras_ingles("invoice|order id|order number"), re.I)
# NIT, cédula, NUIP, RUT/RUC: siempre identificadores, se repitan o no. ID_RE
# exige que la mayoría de valores sean distintos, y en un listado de zonas un
# mismo agente (y su NIT, 9000236859) aparece en varias filas: entraba como
# métrica y el panel lo sumaba.
DOC_ID_RE = re.compile(r"(\bnit\b|c[eé]dula|\bnuip\b|\bdni\b|\brut\b|\bruc\b)", re.I)
MONEY_RE = re.compile(r"money|currency|moneda|monto|importe|precio|price|cost|costo|ingreso|revenue|salary|salario|valor|"
                      r"profit|utilidad|" + palabras_ingles("total(?:es)?|amount"), re.I)
PCT_RE = re.compile(r"(%|porcentaje|percent|ratio|margen)", re.I)
GEO_RE = re.compile(r"pais|país|country|ciudad|city|estado|region|región|zona|municipio|"
                    r"address|direccion|dirección|lat|lon|longitude|latitude", re.I)
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _find_name_parts(columns):
    """Detect common name/surname column combinations without assuming a fixed schema."""
    norm = {str(c).strip().casefold().replace("_", " "): c for c in columns}
    def pick(cands):
        for x in cands:
            if x in norm:
                return norm[x]
        return None
    full = pick(["nombre completo", "nombre y apellido", "nombre_apellido", "full name", "fullname"])
    if full:
        return {"full": full, "parts": []}
    first = pick(["nombre", "nombres", "name", "primer nombre", "first name", "firstname"])
    s1 = pick(["apellido 1", "apellido1", "primer apellido", "apellido paterno", "apellidos", "apellido", "surname", "last name", "lastname", "last_name"])
    s2 = pick(["apellido 2", "apellido2", "segundo apellido", "apellido materno", "middle surname"])
    if first and (s1 or s2):
        return {"full": "__nombre_completo__", "parts": [c for c in [first, s1, s2] if c]}
    return None


def detect_schema(df, context=None):
    context = context or {}
    # Preserve month/year source columns before date detection can transform them.
    month_source_col = next((c for c in df.columns if is_month_name_series(df[c]) and (
        "mes" in str(c).lower() or "periodo" in str(c).lower() or MES_ENCABEZADO.search(str(c))
    )), None)
    year_source_col = next((c for c in df.columns if re.search(r"(^|[^a-z])(año|ano|year)([^a-z]|$)", str(c), re.I) and c != month_source_col), None)
    month_source = df[month_source_col].copy() if month_source_col else None
    year_source = df[year_source_col].copy() if year_source_col else None
    schema = {"metrics": [], "dates": [], "categorical": [], "ids": [], "text": [], "emails": [], "geography": [], "types": {}, "date_metadata": {}}
    # Build a universal, optional full-name field for sheets that split a person
    # across Nombre/Apellido columns. It is an internal analytical field and
    # later becomes the single user-facing filter "Nombre completo".
    name_parts = _find_name_parts(df.columns)
    if name_parts and name_parts.get("full") == "__nombre_completo__":
        parts = name_parts["parts"]
        values = []
        for _, row in df[parts].iterrows():
            bits = [str(row[c]).strip() for c in parts if pd.notna(row[c]) and str(row[c]).strip()]
            values.append(" ".join(bits))
        df["__nombre_completo__"] = pd.Series(values, index=df.index, dtype="string")
        schema["categorical"].append("__nombre_completo__")
        schema["types"]["__nombre_completo__"] = "Nombre completo"
        schema["full_name"] = {"column": "__nombre_completo__", "parts": parts}
    elif name_parts and name_parts.get("full") in df.columns:
        schema["full_name"] = {"column": name_parts["full"], "parts": [name_parts["full"]]}
    semantic = interpret_dataframe(df)
    elementos = {x["column"]: x for x in semantic["columns"]}
    schema["semantic"] = semantic

    # Keep the original deterministic detection for compatibility, then enrich
    # it with semantic concepts. Strong semantic classifications are promoted.
    month_header_aliases = {
        "enero","ene","january","jan","febrero","feb","february","marzo","mar","march",
        "abril","abr","april","mayo","may","junio","jun","june","julio","jul","july",
        "agosto","ago","august","aug","septiembre","setiembre","sep","sept","september",
        "octubre","oct","october","noviembre","nov","november","diciembre","dic","december","dec"
    }
    for c in df.columns:
        s = df[c]
        # Month/year component columns are kept in their original form; the
        # synthesized __periodo_analisis__ field is the only temporal axis used
        # by filters and charts. This prevents "Enero" from becoming 2000-01-01
        # in the visible table.
        header_key = re.sub(r"\s+", " ", str(c).strip().lower()).rstrip(".")
        if c in {month_source_col, year_source_col} or header_key in month_header_aliases:
            if c == year_source_col:
                schema["categorical"].append(c)
                schema["types"][c] = "Año"
            else:
                schema["categorical"].append(c)
                schema["types"][c] = "Mes"
            continue
        # Con abreviaturas traducidas («Mpio» → municipio, «Doc» → documento):
        # ver core/abreviaturas.py.
        nombre = nombre_para_buscar(c)
        dt, rate, method = detect_date(s, c)
        if dt is not None and rate >= .90:
            df[c] = dt
            schema["dates"].append(c); schema["types"][c] = "Fecha"; schema["date_metadata"][c] = method
            continue
        if pd.api.types.is_bool_dtype(s):
            schema["categorical"].append(c); schema["types"][c] = "Booleano"; continue
        if elementos[c]["normalized_name"] in AMBIGUOS_INGLES and elementos[c]["semantic_type"] == "unknown":
            schema["categorical"].append(c); schema["types"][c] = "Categoría"
            continue
        if pd.api.types.is_numeric_dtype(s):
            ratio = s.dropna().nunique() / max(s.notna().sum(), 1)
            sem_item = elementos[c]
            sem_type = sem_item.get("semantic_type")
            # Never treat numeric identifiers as measures. This is semantic,
            # so cédulas, seriales, teléfonos, códigos, etc. stay out of
            # sums/averages even when Excel stores them as numbers.
            if (c in semantic.get("ids", []) or sem_type in {"id", "phone", "postal_code"}
                    or (ID_RE.search(nombre) and ratio > .5) or DOC_ID_RE.search(nombre)):
                if c not in schema["ids"]:
                    schema["ids"].append(c)
                schema["types"][c] = "Identificador"
            elif PCT_RE.search(nombre) or sem_type == "percentage":
                schema["metrics"].append(c); schema["types"][c] = "Porcentaje"
            elif MONEY_RE.search(nombre) or sem_type in {"revenue", "profit", "cost", "price", "discount", "tax"}:
                schema["metrics"].append(c); schema["types"][c] = "Moneda"
            elif sem_type in {"quantity", "rating", "age"} or sem_type in {"unknown", None}:
                schema["metrics"].append(c); schema["types"][c] = {"quantity": "Cantidad", "rating": "Puntuación", "age": "Edad"}.get(sem_type, "Número")
            elif sem_type in {"latitude", "longitude"}:
                schema["geography"].append(c); schema["types"][c] = "Geografía"
            else:
                # Conservative fallback: if semantic detection does not call it
                # a measure, do not invent a KPI from it.
                schema["categorical"].append(c); schema["types"][c] = "Dato numérico no medible"
            continue
        # Sobre los valores distintos y repartido por fila: ¿es correo? y
        # ¿cuántos distintos hay? dependen solo del valor. Fila por fila eran
        # ~800.000 llamadas en una base de 120.000 registros.
        codigos, unicos = pd.factorize(s.dropna().astype(str))
        limpios = pd.Series(unicos, dtype=object).str.strip()
        n_filas = len(codigos)
        es_correo = limpios.map(lambda v: bool(EMAIL_RE.match(v))).to_numpy(dtype=bool)
        if n_filas and es_correo[codigos].mean() > .95:
            schema["emails"].append(c); schema["types"][c] = "Correo"; continue
        distintos = limpios.nunique()
        ratio = distintos / max(n_filas, 1)
        if (ID_RE.search(nombre) and ratio > .5) or DOC_ID_RE.search(nombre):
            schema["ids"].append(c); schema["types"][c] = "Identificador"
        elif GEO_RE.search(nombre):
            schema["geography"].append(c); schema["categorical"].append(c); schema["types"][c] = "Geografía"
        elif distintos <= min(100, max(10, int(n_filas * .05))):
            schema["categorical"].append(c); schema["types"][c] = "Categoría"
        else:
            schema["text"].append(c); schema["types"][c] = "Texto"

    # Semantic layer can recover poorly named columns and provides better roles.
    for c in semantic["date"]:
        if c in {month_source_col, year_source_col}:
            continue
        if c in df.columns and c not in schema["dates"]:
            dt, rate, method = detect_date(df[c], c)
            if dt is not None and rate >= .80:
                df[c] = dt
                schema["dates"].append(c); schema["types"][c] = "Fecha"; schema["date_metadata"][c] = method or "semantic"
    for c in semantic["metrics"]:
        # c not in schema["dates"]: sin este chequeo, una columna que el
        # detector determinista de arriba YA clasificó como fecha (p. ej.
        # un "Periodo" 202608) podía terminar TAMBIÉN en metrics si la capa
        # semántica la ve como número — y de ahí, en el peor caso, ser
        # elegida como métrica principal y "sumada" como si fuera dinero.
        if c in df.columns and c not in schema["metrics"] and c not in schema["ids"] and c not in schema["dates"]:
            schema["metrics"].append(c)
            item = next((x for x in semantic["columns"] if x["column"] == c), None)
            schema["types"][c] = {
                "revenue": "Moneda", "profit": "Moneda", "cost": "Moneda", "price": "Moneda",
                "quantity": "Cantidad", "percentage": "Porcentaje", "rating": "Puntuación", "age": "Edad"
            }.get(item["semantic_type"] if item else "", "Número")
    for c in semantic["dimensions"]:
        if c in df.columns and c not in schema["categorical"] and c not in schema["ids"]:
            schema["categorical"].append(c)
            schema["types"].setdefault(c, "Dimensión")
    for c in semantic["ids"]:
        if c in df.columns and c not in schema["ids"]:
            schema["ids"].append(c); schema["types"][c] = "Identificador"
    for c in semantic["geography"]:
        if c in df.columns and c not in schema["geography"]:
            schema["geography"].append(c)

    # Lo que el nombre dejó sin papel claro se reconoce por sus valores:
    # lugares, personas, códigos y fechas en número (ver core/por_valores.py).
    completar_por_valores(df, schema, hay_periodo=bool(month_source_col))

    # Periodos escritos como "Enero", "Febrero" o como Mes + Año son fechas
    # válidas para el análisis. Creamos una fecha interna universal y retiramos
    # las columnas componentes del eje temporal para evitar fechas falsas como
    # "2000-01-01" en la interfaz.
    if month_source_col:
        year_hint = extract_year_hint(context.get("sheet_name"), context.get("workbook_name"))
        # Sin año en ninguna parte: el más reciente que cuadra con los meses,
        # no 2000 (ver dates.anio_probable). Se anota para avisarlo.
        anio_supuesto = None
        if not year_hint and year_source_col is None:
            year_hint = anio_supuesto = anio_probable(month_source)
        period = month_year_series(month_source, year_source, year_hint=year_hint)
        internal = "__periodo_analisis__"
        suffix = 2
        while internal in df.columns:
            internal = f"__periodo_analisis_{suffix}__"
            suffix += 1
        df[internal] = period
        schema["dates"] = [c for c in schema["dates"] if c not in {month_source_col, year_source_col}]
        schema["types"].pop(month_source_col, None)
        schema["types"].pop(year_source_col, None)
        schema["date_metadata"].pop(month_source_col, None)
        schema["date_metadata"].pop(year_source_col, None)
        schema["dates"].append(internal)
        schema["types"][internal] = "Fecha de periodo"
        schema["date_metadata"][internal] = "mes_nombre" if year_source_col is None else "mes_año"
        schema.setdefault("period_sources", {})[internal] = {"month": month_source_col, "year": year_source_col,
                                                             "year_hint": year_hint, "anio_supuesto": anio_supuesto}

    # ===== Una columna NUNCA puede ser fecha y métrica al mismo tiempo =====
    # `schema["semantic"]["metrics"]` es la salida cruda del motor semántico,
    # que clasifica por su cuenta y no sabe qué terminó siendo fecha aquí. El
    # problema es que MEDIA app lee esa lista con preferencia sobre
    # schema["metrics"] (`schema["semantic"]["metrics"] or schema["metrics"]`
    # aparece en dashboard_engine, executive, insights, performance,
    # universal_analysis, charts y chart_selector), así que filtrar solo
    # schema["metrics"] no alcanzaba: una columna de fecha numérica (p. ej.
    # un "Periodo" 202608, ahora que sí se detecta como fecha) seguía
    # colándose como métrica principal por esa otra vía.
    #
    # Cuando eso pasaba, la métrica principal y la fecha eran LA MISMA
    # columna, y core/executive.py::_monthly hacía `df[[date_col, metric]]`
    # → un DataFrame con la misma columna repetida dos veces → pandas, al
    # recibir un DataFrame en to_datetime(), intenta ensamblar una fecha a
    # partir de los nombres de columna y truena con
    # "cannot assemble with duplicate keys".
    #
    # Se limpia una sola vez acá, en el origen, para que las 8 lecturas de
    # esa lista vean lo mismo, en vez de parchear cada una por separado.
    _excluded = set(schema["dates"]) | set(schema["ids"])
    if _excluded and isinstance(schema.get("semantic"), dict):
        schema["semantic"]["metrics"] = [
            c for c in schema["semantic"].get("metrics", []) if c not in _excluded
        ]
    schema["metrics"] = [c for c in schema["metrics"] if c not in _excluded]

    return schema
