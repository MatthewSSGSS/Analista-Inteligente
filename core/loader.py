from .idioma import aviso, t as traducir
import io
from datetime import datetime
import re
import numpy as np
import pandas as pd
from .profile import profile_sheet
from .relationships import detect_relationships
from .pivot_flatten import merged_ranges_by_sheet, fill_merged_cells, flatten_pivot_grid
from .filas_basura import quitar_filas_basura
from .informe import leer_informe, graficos_e_imagenes, titulo_principal, titulos as titulos_de
from .informe_bloques import leer_bloques
from .hojas_ocultas import hojas_ocultas
from .celdas_ocultas import filas_y_columnas_ocultas, sin_lo_oculto
from .dates import extract_year_hint
from .imagen_ocr import imagenes_del_libro


def _norm_header(v):
    if pd.isna(v):
        return ""
    return re.sub(r"\s+", " ", str(v).replace("\n", " ").replace("\r", " ").strip())


def _header_score(row):
    vals = [_norm_header(v) for v in row.tolist()]
    nonempty = [v for v in vals if v]
    if len(nonempty) < 2:
        return -1.0
    unique_ratio = len(set(nonempty)) / len(nonempty)
    string_ratio = sum(not re.fullmatch(r"[-+]?\d+(?:[.,]\d+)?", v) for v in nonempty) / len(nonempty)
    semantic_words = re.compile(
        r"fecha|date|mes|month|año|year|region|región|ciudad|city|producto|product|cliente|customer|"
        r"cantidad|ventas|venta|ingreso|revenue|precio|price|costo|cost|meta|objetivo|progreso|resultado|"
        r"total|id|codigo|código|nombre|name|estado|status|categoria|categoría|plan|periodo|período",
        re.I,
    )
    semantic_hits = sum(bool(semantic_words.search(v)) for v in nonempty)
    score = min(len(nonempty) / 8.0, 1.0) * 0.25 + unique_ratio * 0.20 + string_ratio * 0.25 + min(semantic_hits / max(len(nonempty), 1), 1.0) * 0.30
    return score


def _make_unique_columns(columns):
    seen = {}
    out = []
    for i, c in enumerate(columns, 1):
        base = _norm_header(c) or f"Columna {i}"
        seen[base] = seen.get(base, 0) + 1
        out.append(base if seen[base] == 1 else f"{base}_{seen[base]}")
    return out


def _hay_calamine() -> bool:
    try:
        import python_calamine  # noqa: F401
        return True
    except Exception:
        return False


_CALAMINE = _hay_calamine()


def _excel_engine(filename: str):
    """Elige el motor de lectura correcto según la extensión. .xlsb es un
    formato binario (no XML como .xlsx), así que necesita su propia
    librería (pyxlsb); openpyxl no sabe leerlo.

    Para .xlsx/.xlsm se usa calamine (Rust) si está instalado: lee lo mismo
    que openpyxl —verificado celda por celda, incluidos errores de fórmula,
    horas, booleanos, códigos con ceros a la izquierda y cédulas— unas 8
    veces más rápido (un libro de 6 MB: 10,7 s → 1,3 s). La única diferencia
    es que entrega las fechas como `pd.Timestamp`, que es una subclase de
    `datetime`. Sin calamine se usa openpyxl, como antes."""
    name = filename.lower()
    if name.endswith(".xlsb"):
        return "pyxlsb"
    if name.endswith(".xls"):
        return "xlrd"
    return "calamine" if _CALAMINE else None  # None: pandas elige openpyxl.


def _grid(data, sheet_name, merge_ranges=None, engine=None, book=None):
    """La hoja tal cual está en el Excel, con las celdas combinadas ya rellenadas.

    `book` es el libro ya abierto: con él cada hoja se lee sin volver a
    descomprimir y abrir el archivo entero, como hacía `pd.read_excel` por
    cada hoja. Si calamine no puede con una hoja, se reintenta con openpyxl."""
    try:
        raw = (book.parse(sheet_name=sheet_name, header=None) if book is not None
               else pd.read_excel(io.BytesIO(data), sheet_name=sheet_name, header=None, engine=engine))
    except Exception:
        if engine != "calamine":
            raise
        raw = pd.read_excel(io.BytesIO(data), sheet_name=sheet_name, header=None, engine="openpyxl")
    # merge_ranges ya viene calculado UNA vez para todo el archivo (ver
    # load_workbook) — recalcularlo por hoja era carísimo (ver el
    # comentario largo en pivot_flatten.merged_ranges_by_sheet).
    n_merged = fill_merged_cells(raw, merge_ranges) if merge_ranges and not raw.empty else 0
    return raw, n_merged


_FILAS_BASE_PLANA = 2000


def _es_base_plana(grid: pd.DataFrame) -> bool:
    """¿Es inequívocamente una base de datos plana (y no un informe)?

    core/informe y core/informe_bloques recorren la hoja celda por celda
    buscando títulos, ejes de meses y bloques. En un informe (cientos de
    filas) eso es instantáneo; en una base de 120.000 filas eran ~12 s para
    concluir que no había ningún informe. Una base se reconoce barato: muchas
    filas, UNA fila de encabezado con nombres distintos y sin meses (un
    informe con los meses en columnas sí debe pasar por core/informe), y casi
    todas las filas llenas. Ante la duda, devuelve False y todo sigue igual.
    """
    if len(grid) <= _FILAS_BASE_PLANA:
        return False
    llenas = grid.notna().to_numpy()
    columnas = llenas.any(axis=0)
    if columnas.sum() < 2:
        return False
    llenas = llenas[:, columnas]
    primera = int(np.argmax(llenas.any(axis=1)))
    encabezado = grid.iloc[primera, np.flatnonzero(columnas)]
    valores = [v for v in encabezado.tolist() if v is not None and not (isinstance(v, float) and np.isnan(v))]
    if (len(valores) < 0.8 * columnas.sum() or not all(isinstance(v, str) and v.strip() for v in valores)
            or len({v.strip().lower() for v in valores}) != len(valores)):
        return False
    from .dates import month_number_series
    if month_number_series(pd.Series(valores, dtype=object)).notna().any():
        return False
    cuerpo = llenas[primera + 1:]
    return bool((cuerpo.mean(axis=1) >= 0.5).mean() >= 0.95)


def _misma_tabla(a, b) -> bool:
    """¿Dos tablas con exactamente las mismas columnas y valores?"""
    try:
        return (a is not None and b is not None and a.shape == b.shape
                and list(map(str, a.columns)) == list(map(str, b.columns))
                and a.reset_index(drop=True).equals(b.reset_index(drop=True)))
    except Exception:
        return False


def _nombre_unico(nombre, usados):
    base = str(nombre).strip()[:90] or "Tabla"
    candidato, i = base, 2
    while candidato in usados:
        candidato, i = f"{base} ({i})", i + 1
    return candidato


def _read_excel_sheet(data, sheet_name, merge_ranges=None, engine=None, filename=""):
    # Read without assuming the first row is the header. Excel files often have
    # a title/merged row above the real table header — y, si el Excel trae una
    # tabla dinámica (encabezado de varias filas, celdas combinadas, filas de
    # subtotal/total general), esa forma se aplana aquí mismo antes de que le
    # llegue a cleaner/schema, que sí esperan una tabla plana normal. Ver
    # core/pivot_flatten.py para el detalle de cada paso.
    raw, n_merged = _grid(data, sheet_name, merge_ranges, engine)
    if raw.empty:
        return raw, []
    data_df, pivot_log = flatten_pivot_grid(raw, _header_score, _norm_header, _make_unique_columns,
                                            year_hint=extract_year_hint(sheet_name, filename))
    if n_merged:
        pivot_log.insert(0, aviso('{n} celda(s) combinada(s) del Excel rellenadas con su valor real.', n=n_merged))
    return data_df, pivot_log


def _detect_csv_sep(data: bytes) -> str:
    """Detecta el separador real del CSV en vez de asumir siempre coma. Los
    CSV exportados desde Excel en configuración regional de Colombia y buena
    parte de Latinoamérica suelen usar punto y coma (;), porque la coma ya
    se usa como separador decimal ahí. Sin esto, pandas intenta leer todo
    como una sola columna y truena apenas encuentra una coma real dentro de
    un valor de texto (p. ej. 'Bogotá, Colombia').
    """
    sample = data[:16384].decode("utf-8", errors="ignore")
    candidates = [",", ";", "\t", "|"]
    try:
        import csv as _csv
        dialect = _csv.Sniffer().sniff(sample, delimiters="".join(candidates))
        if dialect.delimiter in candidates:
            return dialect.delimiter
    except Exception:
        pass
    # Respaldo: cuenta cuál separador aparece más seguido en la primera línea.
    first_line = sample.split("\n", 1)[0]
    counts = {d: first_line.count(d) for d in candidates}
    best = max(counts, key=counts.get)
    return best if counts[best] > 0 else ","


def _read_csv(data, filename=""):
    sep = _detect_csv_sep(data)
    try:
        raw = pd.read_csv(io.BytesIO(data), header=None, sep=sep, engine="python", on_bad_lines="skip")
    except UnicodeDecodeError:
        # Algunos CSV exportados desde Excel en Windows quedan en latin-1/cp1252
        # en vez de UTF-8 (tildes, ñ). Se reintenta con esa codificación antes
        # de rendirse.
        raw = pd.read_csv(io.BytesIO(data), header=None, sep=sep, engine="python", on_bad_lines="skip", encoding="latin-1")
    if raw.empty:
        return raw, []
    # Un CSV no puede traer celdas combinadas, pero un CSV exportado desde una
    # tabla dinámica sí hereda su forma (encabezado de varias filas, etiquetas
    # de fila que solo aparecen una vez, filas de subtotal/total general) —
    # mismo aplanador que usan los Excel, sin el paso de celdas combinadas.
    tabla, log = flatten_pivot_grid(raw, _header_score, _norm_header, _make_unique_columns,
                                    year_hint=extract_year_hint(filename))
    tabla, log_basura = quitar_filas_basura(tabla)  # ver core/filas_basura.py
    return tabla, list(log) + log_basura


REVISA_EL_FORMATO = (
    aviso("Revisa el archivo: el panel espera una tabla con UNA fila de encabezados "
    "(el nombre de cada columna) y los datos debajo, una fila por registro. "
    "Una tabla dinámica de Excel también sirve, con sus meses en columnas y "
    "sus subtotales. Lo que no se puede leer es una hoja sin tabla (solo texto, "
    "solo imágenes o un PDF renombrado).")
)


def _parece_tabla(df) -> bool:
    """¿Esto que quedó después de aplanar es una tabla, o no había tabla?

    Una hoja con tres líneas de texto suelto ("Estimado equipo:", "Adjunto el
    informe.") pasaba entera: la primera línea quedaba como nombre de columna
    y las otras dos como "datos". No tronaba —era peor— porque el panel se
    abría y mostraba KPIs de una tabla que no existe, sin decir nunca que no
    había entendido el archivo.

    El criterio es deliberadamente mínimo, para no descartar datos de verdad:
    una sola columna Y menos de 5 filas no da para ninguna tabla (ni para
    ningún análisis). Con 2+ columnas, o con una columna y varias filas
    —una lista de nombres, por ejemplo—, se acepta y sigue el camino normal.
    """
    if df is None or df.empty or len(df.columns) == 0:
        return False
    return len(df.columns) >= 2 or len(df) >= 5


def load_workbook(uploaded):
    data = uploaded.getvalue()
    filename = uploaded.name
    name = filename.lower()
    titulos: dict = {}
    avisos: list = []
    sin_ceros: set = set()  # tablas de informe: una celda vacía es "sin reportar", no cero
    # De qué hoja de Excel salió cada tabla del panel: una hoja tipo informe
    # produce varias ("Dash · por Canal"), así que el nombre ya no basta para
    # saber si lo que se muestra venía de una hoja oculta.
    origen: dict = {}
    ocultas_excel: set = set()
    if name.endswith(".csv"):
        # Un CSV ilegible (vacío, binario, con otra codificación) sale de
        # pandas con un error en inglés y en su jerga —"No columns to parse
        # from file"—, que además llegaba tal cual a la pantalla del usuario.
        try:
            raw = {"CSV": _read_csv(data, filename)}
        except Exception as e:
            raise ValueError(traducir('No se pudo leer el CSV. {ayuda} (detalle: {error})', ayuda=str(REVISA_EL_FORMATO), error=e)) from e
    elif name.endswith((".xlsx", ".xls", ".xlsb", ".xlsm")):
        # Discover sheet names first, then read each sheet with header inference.
        engine = _excel_engine(name)
        # Igual que arriba: un archivo corrupto o con la extensión cambiada
        # devolvía "Excel file format cannot be determined, you must specify
        # an engine manually" — un mensaje que le pide al usuario final que
        # elija un motor de lectura.
        try:
            try:
                book = pd.ExcelFile(io.BytesIO(data), engine=engine)
            except Exception:
                if engine != "calamine":
                    raise
                engine = None  # calamine no pudo abrirlo: se intenta con openpyxl
                book = pd.ExcelFile(io.BytesIO(data), engine=engine)
        except Exception as e:
            raise ValueError(
                traducir('No se pudo abrir el archivo como Excel: puede estar dañado o tener una extensión que no corresponde '
                    'a su contenido. {ayuda} (detalle: {error})',
                    ayuda=str(REVISA_EL_FORMATO),
                    error=e)
            ) from e
        # Celdas combinadas de TODO el archivo, en una sola pasada (no una
        # por hoja — ver el porqué en pivot_flatten.merged_ranges_by_sheet).
        merges_by_sheet = merged_ranges_by_sheet(data, filename)
        # Qué hojas escondió quien armó el archivo: las de trabajo (bases sin
        # depurar, copias, tablas de apoyo) no son lo que se quiere analizar.
        ocultas_excel = hojas_ocultas(data, filename)
        # Filas y columnas que Excel esconde DENTRO de cada hoja: el andamiaje
        # de un tablero (ver core/celdas_ocultas.py). Solo se usa en la ruta de
        # informe/tablero; una hoja de datos se sigue leyendo entera, porque
        # ahí un filtro activo esconde filas y perderlas sería perder registros.
        celdas_ocultas = filas_y_columnas_ocultas(data, filename)
        raw, grids = {}, {}
        for sheet in book.sheet_names:
            grid, n_merged = _grid(data, sheet, merges_by_sheet.get(sheet), engine, book)
            # `grids` guarda la hoja COMPLETA a propósito: los gráficos del
            # libro apuntan a sus celdas por dirección real ('Datos'!$B$2), y
            # las imágenes traen el número de fila donde están pegadas.
            grids[sheet] = grid
            filas_ocultas, columnas_ocultas = celdas_ocultas.get(sheet, (set(), set()))
            visible = sin_lo_oculto(grid, filas_ocultas, columnas_ocultas)
            # Una hoja tipo informe (varias tablas, meses en columnas, bloques
            # por región) se reconoce por su forma y se convierte en una tabla
            # por sección, con su título. Una hoja normal devuelve lista vacía
            # y sigue exactamente el camino de antes. Ver core/informe.py.
            try:
                # Primero sobre lo que se ve. Si así no se reconoce nada, se
                # reintenta con la hoja completa: hay informes sin nada oculto
                # y otros donde lo escondido sí era parte de la tabla.
                tablas = []
                for cuadricula in ([visible, grid] if visible is not grid else [grid]):
                    if cuadricula.empty or _es_base_plana(cuadricula):
                        continue
                    tablas = leer_informe(cuadricula, sheet, extract_year_hint(sheet, filename))
                    # Sin meses pero con bloques apilados de cabecera doble
                    # (Prepago/Pospago sobre Ppto/Act/Pry): ver core/informe_bloques.py.
                    if not tablas:
                        tablas = leer_bloques(cuadricula, sheet)
                    if tablas:
                        if cuadricula is visible:
                            n_f, n_c = len(filas_ocultas), len(columnas_ocultas)
                            partes = [p for p in (aviso("{n} fila(s)", n=n_f) if n_f else "",
                                                  aviso("{n} columna(s)", n=n_c) if n_c else "") if p]
                            tablas[0]["log"] = list(tablas[0].get("log") or []) + [
                                aviso("De la hoja «{hoja}» se dejó fuera lo que Excel tiene oculto ({partes}): es el "
                                      "andamiaje del tablero (rótulos de la tabla dinámica, grupos que ya no se "
                                      "reportan), no datos.", hoja=sheet,
                                      partes=aviso("{filas} y {columnas}", filas=partes[0], columnas=partes[1])
                                      if len(partes) == 2 else next(iter(partes), ""))]
                        break
            except Exception:
                tablas = []  # un informe raro nunca debe impedir leer la hoja como siempre
            if tablas:
                for t in tablas:
                    # Los informes suelen copiar la misma tabla en otra hoja
                    # (INDICADORES CLAVE repite tres de BUENAS NOTICIAS). Se
                    # muestra una vez y se avisa, en vez de llenar el selector
                    # de hojas con "(2)" que dicen exactamente lo mismo.
                    igual = next((n for n, (d, _) in raw.items() if _misma_tabla(d, t["datos"])), None)
                    if igual is not None:
                        avisos.append(aviso('«{tabla}» de la hoja «{hoja}» es idéntica a «{otra}»: se muestra una sola vez.',
                                          tabla=t['nombre'], codigo="tabla_repetida",
                                          hoja=sheet,
                                          otra=igual))
                        continue
                    nombre = _nombre_unico(t["nombre"], raw)
                    raw[nombre] = (t["datos"], t["log"])
                    origen[nombre] = sheet
                    if not t.get("faltantes_son_cero", True):
                        sin_ceros.add(nombre)
                    titulos[nombre] = t["titulo"]
                continue
            origen[sheet] = sheet
            if grid.empty:
                raw[sheet] = (grid, [])
                continue
            data_df, pivot_log = flatten_pivot_grid(grid, _header_score, _norm_header, _make_unique_columns,
                                                    year_hint=extract_year_hint(sheet, filename))
            if n_merged:
                pivot_log.insert(0, aviso('{n} celda(s) combinada(s) del Excel rellenadas con su valor real.',
                                        n=n_merged))
            # Encabezados repetidos a mitad de la tabla y notas al pie (ver
            # core/filas_basura.py). Solo en hojas planas: un informe no pasa por aquí.
            data_df, log_basura = quitar_filas_basura(data_df)
            raw[sheet] = (data_df, list(pivot_log) + log_basura)
            titulos[sheet] = titulo_principal(grid)
        if name.endswith((".xlsx", ".xlsm")):
            try:
                elementos = graficos_e_imagenes(data, grids.get)
            except Exception:
                elementos = {}
            for hoja, contenido in elementos.items():
                for grafico in contenido["graficos"]:
                    titulo = grafico["titulo"] or f"Gráfico de {hoja}"  # idioma: no
                    nombre = _nombre_unico(f"Gráfico · {titulo}", raw)  # idioma: no
                    origen[nombre] = hoja
                    raw[nombre] = (grafico["datos"], [aviso('Datos leídos del gráfico «{titulo}» de la hoja «{hoja}»: '
                                                           'Excel guarda una copia de los números de '
                                                          'cada gráfico.',
                                                          titulo=titulo,
                                                          hoja=hoja)])
                    titulos[nombre] = titulo
                if contenido["imagenes"]:
                    n = contenido["imagenes"]
                    # Qué sección es cada imagen: "tiene 2 imágenes" no dice
                    # qué se perdió; "RANKING DE LOS JEFES es una imagen" sí.
                    grid = grids.get(hoja)
                    secciones = []
                    if grid is not None and not grid.empty:
                        lista = titulos_de(grid.to_numpy(dtype=object))
                        for fila in contenido.get("filas_imagen", []):
                            previos = [t for r, t in lista if r <= fila]
                            if previos and previos[-1] not in secciones:
                                secciones.append(previos[-1])
                    if secciones:
                        nombres = [f"«{s}»" for s in secciones]
                        clave = ("En la hoja «{hoja}», {nombres} es una imagen pegada: una imagen no trae celdas "
                                 "con números. Si muestra cifras escritas (una tabla o un gráfico con sus valores), "
                                 "se puede leer en «🖼️ Imágenes del archivo», más abajo en esta pestaña."
                                 if len(secciones) == 1 else
                                 "En la hoja «{hoja}», {nombres} son imágenes pegadas: una imagen no trae celdas "
                                 "con números. Si muestra cifras escritas (una tabla o un gráfico con sus valores), "
                                 "se puede leer en «🖼️ Imágenes del archivo», más abajo en esta pestaña.")
                        avisos.append(aviso(clave, hoja=hoja, nombres=nombres, codigo="imagen_secciones"))
                    else:
                        clave = ("La hoja «{hoja}» tiene {n} imagen pegada. Una imagen no trae números, así que no "
                                 "se puede analizar: si es un gráfico, incluye también su tabla de datos o pégalo "
                                 "como gráfico de Excel." if n == 1 else
                                 "La hoja «{hoja}» tiene {n} imágenes pegadas. Una imagen no trae números, así que no "
                                 "se puede analizar: si es un gráfico, incluye también su tabla de datos o pégalo "
                                 "como gráfico de Excel.")
                        avisos.append(aviso(clave, hoja=hoja, n=n, codigo="imagen_hoja"))
    else:
        raise ValueError(
            traducir('Formato no soportado: «{archivo}». Se pueden analizar archivos .xlsx, .xlsm, .xls, .xlsb y .csv.',
                archivo=filename)
        )

    # Las imágenes se guardan con su sección para poder leerlas después con el
    # OCR local (core/imagen_ocr.py), a pedido y con revisión. No se leen aquí:
    # tarda varios segundos por imagen y el resultado hay que revisarlo antes
    # de analizarlo.
    imagenes = []
    if name.endswith((".xlsx", ".xlsm")):
        try:
            imagenes = imagenes_del_libro(data)
        except Exception:
            imagenes = []
        for img in imagenes:
            grid = grids.get(img["hoja"])
            lista = titulos_de(grid.to_numpy(dtype=object)) if grid is not None and not grid.empty else []
            previos = [t for r, t in lista if r <= img["fila"]]
            img["seccion"] = previos[-1] if previos else img["hoja"]
            img["anio"] = extract_year_hint(img["hoja"], filename)

    def _perfilar(sheet_name, raw_df, structural_log):
        return profile_sheet(
            raw_df, context={"sheet_name": sheet_name, "workbook_name": filename,
                             "faltantes_son_cero": sheet_name not in sin_ceros},
            structural_log=structural_log,
        )

    sheets = {}
    descartadas = []
    for sheet_name, (raw_df, structural_log) in raw.items():
        if not _parece_tabla(raw_df):
            # Se distingue "no había nada" de "había algo que no es una tabla":
            # son dos problemas distintos y se arreglan distinto.
            if raw_df is not None and not raw_df.empty and len(raw_df.columns):
                descartadas.append((sheet_name, raw_df, structural_log))
            continue
        sheets[sheet_name] = _perfilar(sheet_name, raw_df, structural_log)

    # Una hoja que es casi toda una imagen pegada (un ranking pegado como
    # captura, por ejemplo) no tiene tabla y aun así el archivo SÍ es
    # utilizable: sus cifras se pueden leer con el OCR de «🖼️ Imágenes del
    # archivo». Ahí el archivo tiene que cargar igual —si no, la herramienta
    # que existe justo para eso nunca se abre—, así que se conserva lo que
    # haya y se avisa de dónde están los datos.
    if not sheets and descartadas and imagenes:
        for sheet_name, raw_df, structural_log in descartadas:
            sheets[sheet_name] = _perfilar(sheet_name, raw_df, structural_log)
        descartadas = []
        avisos.append(
            aviso("Este archivo no trae ninguna tabla con celdas: lo que tiene son imágenes "
            "pegadas. Sus cifras se pueden leer en «🖼️ Imágenes del archivo», más abajo "
            "en esta pestaña.")
        )

    if not sheets:
        # El único punto donde se sabe que NINGUNA forma sirvió: ni tabla
        # plana ni dinámica. Antes decía solo "No se encontraron hojas con
        # datos", que no dice qué revisar ni distingue un archivo vacío de
        # uno con contenido que no es una tabla.
        if descartadas:
            cuales = ", ".join(f"«{n}»" for n, *_ in descartadas[:3])
            raise ValueError(
                traducir('Se abrió el archivo, pero no se reconoció ninguna tabla en {hojas}{mas}: hay contenido, pero no con '
                    'forma de tabla. {ayuda}',
                    hojas=cuales,
                    mas=aviso(" y otras") if len(descartadas) > 3 else '',
                    ayuda=str(REVISA_EL_FORMATO))
            )
        raise ValueError(traducir('El archivo no tiene datos que leer. {ayuda}', ayuda=str(REVISA_EL_FORMATO)))
    if descartadas:
        cuales = ", ".join(f"«{n}»" for n, *_ in descartadas[:3])
        avisos.append(
            aviso('Sin tabla reconocible: {hojas}{mas}. Tienen contenido, pero no con forma de tabla (texto suelto o '
                'muy pocas celdas), así que quedaron fuera del análisis. El resto del archivo sí se leyó.',
                hojas=cuales,
                mas=aviso(" y otras") if len(descartadas) > 3 else '')
        )
    # Las hojas que Excel esconde se cargan igual, pero no se muestran hasta
    # que se piden: son las de trabajo de quien armó el archivo. Sin esto, un
    # archivo de dos pestañas visibles salía con ocho en el selector y el panel
    # abría en una hoja de apoyo en vez de en la base. Ver core/hojas_ocultas.py.
    _ocultas = {n for n in sheets if origen.get(n, n) in ocultas_excel}
    # Si esconderlas dejara el panel sin nada que analizar, no se esconden: la
    # única hoja visible pudo ser una portada de texto que se descartó antes.
    if len(_ocultas) == len(sheets):
        _ocultas = set()
    if _ocultas:
        cuales = ", ".join(f"«{n}»" for n in sorted(_ocultas)[:4])
        avisos.append(
            aviso('{n} hoja(s) de este archivo están ocultas en Excel ({hojas}{mas}): suelen ser hojas de trabajo, así '
                'que no se muestran. Actívalas en «Ver también las hojas ocultas», en el menú lateral.',
                n=len(_ocultas),
                hojas=cuales,
                mas=aviso(" y otras") if len(_ocultas) > 4 else '')
        )
    relationships = detect_relationships(sheets)
    for sheet in sheets:
        sheets[sheet]["profile"]["relationships"] = relationships.get(sheet, [])
        # El título dice qué información es ("RANKING DE LOS JEFES"): el nombre
        # de la hoja casi nunca lo dice, y sin él no se sabe qué se está viendo.
        sheets[sheet]["profile"]["titulo"] = titulos.get(sheet)
    return {
        "filename": filename,
        "size_mb": len(data) / 1024 / 1024,
        "processed_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "sheets": sheets,
        "ocultas": _ocultas,
        "relationships": relationships,
        "avisos": avisos,
        "imagenes": imagenes,
    }
