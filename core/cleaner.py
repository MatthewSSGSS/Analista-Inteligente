from .idioma import aviso

from .diagnostics import miles
import re
import unicodedata
import pandas as pd
from .numeric import normalize_missing_series, numeros_con_formato

# Zona horaria única de todo el análisis. Colombia no usa horario de verano,
# así que es siempre UTC-5: no hay saltos ni ambigüedades a lo largo del año.
COLOMBIA_TZ = "America/Bogota"

# Un valor de fecha que TRAE zona horaria pegada: "...10:30:00+00:00",
# "...14:45-0500", "...09:00Z". Se exige que haya una hora (\d{2}:\d{2})
# antes del desfase para no confundirlo con cualquier texto que termine en
# algo parecido a un número con signo.
_TZ_VALUE_RE = re.compile(r"\d{1,2}:\d{2}.*?(?:Z|[+-]\d{2}:?\d{2})\s*$", re.I)


# Prefiltro barato: un valor solo puede llevar zona horaria si además de
# dígitos tiene una hora (":dd"), o termina en algo con forma de zona (Z,
# UTC, GMT, "+05:00", "-0500"). Es una sola pasada vectorizada sobre la
# columna, y descarta de golpe columnas de texto, códigos o descripciones
# —donde la comprobación cara no tendría nada que encontrar.
_CANDIDATO_ZONA_RE = re.compile(r"\d.*(?::\d\d|Z\s*$|UTC|GMT|[+-]\d{2}:?\d{2}\s*$)", re.I)

# Tope de valores distintos a los que se les hace la comprobación cara. Una
# columna con más variedad que esto es, con certeza práctica, texto libre o
# identificadores: revisarla entera costaría segundos por columna sin
# aportar nada.
MAX_VALORES_ZONA = 20000

# Lo que `pd.api.types.infer_dtype` dice de una columna de tipo genérico que
# trae solo números (o nada): se resuelve en C, sin mirar valor por valor.
_SOLO_NUMEROS = {"integer", "floating", "mixed-integer-float", "decimal", "empty"}


def _valor_tiene_zona(valor) -> bool:
    """¿Este valor concreto lleva zona horaria? Lo decide pandas, no un
    patrón de texto.

    Es la comprobación que importa: el error "Mixed timezones detected" lo
    lanza pandas cuando, al interpretar una columna, encuentra valores con
    zonas distintas. Entonces la pregunta correcta no es "¿esto se parece a
    una fecha con zona?" sino "¿pandas ve aquí una zona?" — que es
    exactamente lo que responde `Timestamp(...).tzinfo`, sin huecos por
    formatos no contemplados (-05, UTC, GMT-5, ...).
    """
    try:
        return pd.Timestamp(valor).tzinfo is not None
    except Exception:
        return False


def _candidatos_con_zona(serie: pd.Series):
    """Valores DISTINTOS de la columna que vale la pena examinar de cerca.

    Existe por rendimiento: la comprobación buena (`_valor_tiene_zona`)
    intenta interpretar cada valor como fecha, y eso cuesta ~0,1 ms. Sobre
    una columna de 100.000 descripciones distintas son 10 segundos — por
    columna. Medido: 10,6 s en texto libre y 9,3 s en códigos, que es
    justamente donde no hay ninguna zona horaria que encontrar.

    El prefiltro es una sola pasada vectorizada (milisegundos) que deja
    fuera todo lo que ni siquiera tiene forma de fecha con hora, así que la
    parte cara solo corre sobre lo que de verdad podría llevar zona.
    """
    sin_nulos = serie.dropna()
    if sin_nulos.empty:
        return []
    # El prefiltro también corre sobre los valores distintos (en el orden en
    # que aparecen), no sobre cada fila: mismo resultado, una fracción del costo.
    texto = pd.Series(pd.unique(sin_nulos.to_numpy(dtype=object)), dtype=object).astype(str)
    posibles = texto[texto.str.contains(_CANDIDATO_ZONA_RE, na=False)]
    if posibles.empty:
        return []
    distintos = pd.unique(posibles)
    return distintos[:MAX_VALORES_ZONA]


def normalize_timezones(df: pd.DataFrame) -> list[str]:
    """Pasa TODA columna con zona horaria a hora de Colombia y le quita la
    zona. Devuelve los nombres de las columnas convertidas.

    Por qué aquí y no en el detector de fechas: este es el primer punto que
    toca los datos (`clean()` corre antes que `detect_schema`, que a su vez
    corre antes que la conversión de core/dates.py). Los dos intentos
    anteriores parchearon puntos más abajo del flujo y el archivo ya había
    reventado antes de llegar: el error "Mixed timezones detected" aparecía
    en la CLASIFICACIÓN semántica, no en la conversión. Normalizando una
    sola vez en la entrada, ninguna parte del sistema vuelve a ver una
    columna con zonas mezcladas — sin importar por dónde la lea.

    El mecanismo es el que recomienda el propio mensaje de error de pandas:
    `utc=True` al interpretar (eso nunca falla, aunque cada fila traiga un
    desfase distinto) y después convertir a Colombia. Así "10:00+00:00" y
    "14:30-05:00" quedan comparables entre sí, referidas al mismo reloj.
    """
    convertidas = []
    # Se recorre por POSICIÓN, no por nombre. Con dos columnas que se llaman
    # igual —dos "Fecha", o varias sin encabezado, que es de lo más común en
    # estos informes— `df[nombre]` no devuelve una serie sino un DataFrame:
    # `serie.dtype` lanza AttributeError, el `except` de abajo se lo traga y
    # la columna se saltaba ENTERA, sin convertir y sin avisar. Después
    # `clean()` renombra los duplicados y sus zonas horarias llegaban
    # intactas a la clasificación semántica, que es donde reventaba
    # ("Mixed timezones detected" en semantic_engine._date_rate).
    for pos in range(df.shape[1]):
        col = df.columns[pos]
        serie = df.iloc[:, pos]
        try:
            # Caso 1: la columna YA es de tipo fecha con zona. Se pregunta por
            # el atributo `tz` en vez de comprobar un tipo concreto, para que
            # también valgan los tipos respaldados por Arrow
            # (timestamp[us, tz=UTC]) y no solo el datetime64 clásico.
            if getattr(serie.dtype, "tz", None) is not None:
                df.isetitem(pos, serie.dt.tz_convert(COLOMBIA_TZ).dt.tz_localize(None))
                convertidas.append(str(col))
                continue

            if not (serie.dtype == object or pd.api.types.is_string_dtype(serie)):
                continue
            # Una columna de tipo genérico que solo trae números (así llegan
            # las cifras de la cuadrícula, antes de convertirlas) no puede
            # llevar una zona horaria escrita. Mirarla costaba segundos por
            # columna en una base de 120.000 filas.
            if pd.api.types.infer_dtype(serie, skipna=True) in _SOLO_NUMEROS:
                continue

            # Caso 2: el desfase viene pegado al valor — que es como Excel lo
            # guarda, porque su formato NO admite zona horaria en una celda
            # de fecha y termina llegando como texto.
            #
            # Aquí NO se usa una expresión regular para decidir: se le
            # pregunta a pandas. Ese fue el fallo de la versión anterior —
            # el patrón reconocía "+00:00" o "Z", pero no "-05" (desfase de
            # dos dígitos), ni " UTC", ni " GMT", ni "GMT-5", y con
            # cualquiera de esos la columna se saltaba entera y el error
            # volvía. pandas sabe exactamente qué sabe interpretar, que es
            # justo el conjunto que puede provocar el fallo de zonas
            # mezcladas; preguntarle a él no deja huecos.
            #
            # Se evalúa sobre los valores DISTINTOS (una columna de 200.000
            # filas suele tener unas pocas decenas), así que revisar la
            # columna completa sale barato.
            # Atajo para columnas de solo texto: se mira primero sobre los
            # valores DISTINTOS. Si ninguno trae zona —lo normal: nombres,
            # ciudades, códigos—, la columna se salta sin recorrer sus 120.000
            # filas. Si alguno la trae, sigue el camino completo de abajo.
            if pd.api.types.infer_dtype(serie, skipna=True) == "string":
                unicos = pd.Series(pd.unique(serie.dropna().to_numpy(dtype=object)), dtype=object)
                if not (unicos.str.contains(_TZ_VALUE_RE, na=False).any()
                        or any(_valor_tiene_zona(v) for v in _candidatos_con_zona(unicos))):
                    continue
            texto = serie.astype(str)

            # Detección en dos niveles, por rendimiento y por cobertura:
            #
            #  (1) Patrón, vectorizado sobre la columna COMPLETA. Cubre los
            #      formatos habituales ("+00:00", "Z", "-0500") y no se salta
            #      ninguna fila, por lejos que esté.
            #  (2) Comprobación cara (preguntarle a pandas), solo para los
            #      valores distintos que el patrón NO reconoció. Ahí caen los
            #      raros —"-05", "UTC", "GMT-5"— y suelen ser un puñado.
            #
            # Así el caso pesado sale gratis: en una columna donde cada fila
            # es una marca de tiempo distinta con desfase, el patrón las
            # reconoce todas de una pasada y el nivel (2) no tiene nada que
            # revisar. Antes ese caso tardaba 116 segundos con 100.000 filas.
            marca = texto.str.contains(_TZ_VALUE_RE, na=False)
            pendientes = [v for v in _candidatos_con_zona(serie[~marca])
                          if _valor_tiene_zona(v)]
            if pendientes:
                marca = marca | texto.isin([str(v) for v in pendientes])
            if not bool(marca.any()):
                continue

            # Conversión vectorizada: una sola llamada para todas las filas
            # marcadas, en vez de valor por valor. Se convierten SOLO esas; el
            # resto de la columna no se toca, a propósito: un valor sin zona
            # ya está en hora local, y reinterpretarlo arriesgaría además
            # invertir día y mes (esa lógica vive en core/dates.py, con sus
            # propias reglas).
            interpretadas = pd.to_datetime(texto[marca], errors="coerce", utc=True, format="mixed")
            if not bool(interpretadas.notna().any()):
                continue
            # Se reescribe en texto ISO, sin desfase: la columna sigue siendo
            # lo que era y el detector de fechas de siempre la interpreta con
            # sus reglas, sin ambigüedad de día/mes.
            locales = (interpretadas.dt.tz_convert(COLOMBIA_TZ).dt.tz_localize(None)
                       .dt.strftime("%Y-%m-%d %H:%M:%S"))
            validos = locales.notna()
            nueva = serie.astype(object).copy()
            nueva.loc[locales.index[validos]] = locales[validos]
            df.isetitem(pos, nueva)
            convertidas.append(str(col))
        except Exception:
            # Nunca tumbar la carga por esto: si una columna rara no se deja
            # normalizar, se queda como está y el resto del archivo carga.
            continue

    # ===== Red de seguridad =====
    # Segunda pasada: si después de todo lo anterior QUEDA algún valor con
    # zona horaria, se le arranca el desfase por texto plano. Es un recurso
    # bruto —no convierte a hora de Colombia, solo deja el valor tal como
    # está escrito, sin zona— y por eso va al final: solo actúa sobre lo que
    # la conversión ordenada no supo interpretar.
    #
    # Existe porque este error tumbó la carga tres veces seguidas, cada vez
    # por un camino distinto que no se había previsto. Perder la precisión
    # de la zona en un puñado de valores raros es mucho mejor que dejar al
    # usuario sin poder abrir su archivo.
    # También por posición, por el mismo motivo que la pasada de arriba: con
    # nombres repetidos, `df[nombre]` no da una serie y la columna se salta.
    for pos in range(df.shape[1]):
        col = df.columns[pos]
        try:
            serie = df.iloc[:, pos]
            if not (serie.dtype == object or pd.api.types.is_string_dtype(serie)):
                continue
            # Una columna de tipo genérico que solo trae números (así llegan
            # las cifras de la cuadrícula, antes de convertirlas) no puede
            # llevar una zona horaria escrita. Mirarla costaba segundos por
            # columna en una base de 120.000 filas.
            if pd.api.types.infer_dtype(serie, skipna=True) in _SOLO_NUMEROS:
                continue
            distintos = _candidatos_con_zona(serie)
            if not len(distintos):
                continue
            # Aquí se usan LOS DOS criterios, unidos a propósito:
            #  - lo que pandas reconoce como zona (cubre "-05", "UTC", "GMT-5")
            #  - lo que SOLO lo parece por su forma (cubre valores que pandas
            #    ni siquiera puede leer, como "15/13/2026 10:00:00+00:00", con
            #    un mes 13 imposible pero un desfase pegado igual).
            # El primer criterio solo no basta: esta es la última barrera y
            # debe dejar la columna sin rastro de zona, se pueda interpretar
            # el valor o no.
            pendientes = [v for v in distintos
                          if _valor_tiene_zona(v) or _TZ_VALUE_RE.search(str(v))]
            if not pendientes:
                continue
            # Se le arranca el desfase al texto, sin intentar interpretarlo:
            # llega aquí solo lo que la conversión ordenada no supo leer.
            limpieza = {}
            for v in pendientes:
                limpio = re.sub(r"\s*(?:Z|[+-]\d{2}:?\d{2}|[+-]\d{2}|\s[A-Z]{2,4}(?:[+-]\d{1,2})?)\s*$", "", str(v)).strip()
                if limpio and limpio != str(v):
                    limpieza[v] = limpio
            if not limpieza:
                continue
            df.isetitem(pos, serie.replace(limpieza))
            if str(col) not in convertidas:
                convertidas.append(str(col))
        except Exception:
            continue
    return convertidas


def _normalize_key(value) -> str:
    s = str(value)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r"\s+", " ", s).strip().lower()
    return s


# Palabras que van en minúscula dentro de un nombre bien escrito ("Valle del Cauca").
_CONECTORES_NOMBRE = {"de", "del", "la", "las", "los", "y", "e", "el", "da", "do"}  # idioma: no


def _bien_escrito(valor: str) -> bool:
    """¿Mayúsculas razonables? "Juan Pérez" y "CAV" sí; "juan PEREZ" y "medellín" no."""
    letras = [ch for ch in valor if ch.isalpha()]
    if not letras:
        return True
    if valor.isupper():
        return True  # siglas, o un archivo escrito todo en mayúsculas
    palabras = [p for p in re.split(r"[\s\-/]+", valor) if any(ch.isalpha() for ch in p)]
    for i, p in enumerate(palabras):
        if i and p.lower() in _CONECTORES_NOMBRE and p.islower():
            continue
        primera = next(ch for ch in p if ch.isalpha())
        resto = p[p.index(primera) + 1:]
        if not primera.isupper() or (resto != resto.lower() and not p.isupper()):
            return False
    return True


def _tildes(valor: str) -> int:
    return sum(1 for ch in unicodedata.normalize("NFKD", valor) if unicodedata.combining(ch))


def _con_tildes_de(base: str, con_tildes: str) -> str:
    """`base` con las tildes de `con_tildes` (mismo texto salvo tildes y
    mayúsculas): "Medellin" + "medellín" → "Medellín"."""
    sin = [unicodedata.normalize("NFKD", ch)[0] for ch in con_tildes]
    if len(con_tildes) != len(base) or any(s.lower() != b.lower() for s, b in zip(sin, base)):
        return base
    return "".join(t.upper() if b.isupper() else t.lower() for t, b in zip(con_tildes, base))


def _la_mejor_escrita(values: list, counts: pd.Series):
    """Cuál de las variantes se conserva: la bien escrita en mayúsculas y, entre
    esas, la más frecuente; con las tildes de la que las tenga. Antes ganaba
    solo la más frecuente, y quedaban «juan PEREZ» o «Medellin» en los
    filtros, gráficos e informes."""
    # A igual frecuencia, "Bogotá" antes que "BOGOTÁ": las mayúsculas sostenidas
    # solo ganan cuando son la forma habitual del archivo (siglas como CAV).
    base = max(values, key=lambda v: (_bien_escrito(str(v)), int(counts[v]), not str(v).isupper()))
    if not isinstance(base, str):
        return base
    mas_tildes = max(values, key=lambda v: (_tildes(str(v)), int(counts[v])))
    if isinstance(mas_tildes, str) and _tildes(mas_tildes) > _tildes(base):
        return _con_tildes_de(base, mas_tildes)
    return base


def _consolidate_spelling_variants(series: pd.Series):
    """Une valores que son el mismo dato escrito distinto -p. ej. "CAV",
    "Cav" y "cav " en una columna de puestos- para que no se cuenten ni se
    grafiquen como categorías separadas. Se conserva la mejor escrita (ver
    `_la_mejor_escrita`). Solo toca columnas donde de verdad existe esa duplicación;
    si todo ya está escrito de forma consistente, no cambia nada.

    Se trabaja sobre los valores DISTINTOS, no sobre las filas: normalizar
    (quitar tildes, mayúsculas, espacios) es caro y una columna de 200.000
    filas suele tener unas pocas decenas de valores distintos. La versión
    anterior normalizaba fila por fila —dos veces, además: una para agrupar
    y otra al reemplazar— y encima recorría la columna entera por cada clave
    candidata (`non_null[keys == k]` dentro del bucle), lo que la volvía
    cuadrática. El resultado es el mismo, solo que proporcional a los
    valores distintos en vez de al tamaño del archivo.
    """
    non_null = series.dropna()
    if non_null.empty:
        return series, 0

    counts = non_null.value_counts()
    key_by_value = {v: _normalize_key(v) for v in counts.index}
    by_key: dict[str, list] = {}
    for value, key in key_by_value.items():
        by_key.setdefault(key, []).append(value)

    # Solo hay variante cuando una misma clave normalizada llega escrita de
    # más de una forma (con una sola forma no hay nada que unificar).
    canonical = {
        key: _la_mejor_escrita(values, counts)
        for key, values in by_key.items()
        if len(values) > 1
    }
    if not canonical:
        return series, 0

    replacements = {
        value: canonical[key_by_value[value]]
        for value in counts.index
        if key_by_value[value] in canonical and canonical[key_by_value[value]] != value
    }
    if not replacements:
        return series, 0
    changed = int(non_null.isin(list(replacements)).sum())
    return series.replace(replacements), changed




def meses_sin_reportar(df: pd.DataFrame, schema: dict) -> list[str]:
    """Deja vacío (no en cero) el último mes de una métrica que no lo trae.

    Un archivo que se llena mes a mes tiene el mes en curso a medio cargar:
    septiembre con terminales pero sin TOTAL_INGRESOS. La limpieza vuelve cero
    cada celda vacía, y el panel decía «TOTAL_INGRESOS bajó 100 % en
    septiembre». Es el mismo error que core/informe.py evita en los informes;
    aquí se aplica solo cuando es inequívoco: TODAS las filas del último mes
    venían vacías en esa métrica y los meses anteriores sí tienen dato. Un
    mes en blanco en medio de la serie, o unas celdas sueltas, siguen en cero.

    Usa lo que `clean` anotó en `df.attrs["faltantes_numericos"]` y lo borra.
    Modifica `df`; devuelve el registro para la pestaña de calidad.
    """
    faltantes = df.attrs.pop("faltantes_numericos", None) or {}
    fechas = [c for c in schema.get("dates", []) if c in df.columns]
    if not faltantes or not fechas:
        return []
    mes = pd.to_datetime(df[fechas[0]], errors="coerce").dt.to_period("M")
    if mes.nunique() < 3:
        return []
    ultimo = mes.max()
    en_ultimo = (mes == ultimo).to_numpy()
    antes = (mes < ultimo).to_numpy()
    quedaron = []
    for c, vacias in faltantes.items():
        if c not in df.columns or c not in schema.get("metrics", []) or len(vacias) != len(df):
            continue
        if vacias[en_ultimo].all() and (~vacias[antes]).mean() >= 0.5:
            df[c] = df[c].astype("float64").where(~en_ultimo)
            quedaron.append(str(c))
    if not quedaron:
        return []
    cuales = ", ".join(f"«{c}»" for c in quedaron[:4])
    lista = aviso("{columnas} y {n} más", columnas=cuales, n=len(quedaron) - 4) if len(quedaron) > 4 else cuales
    plantilla = ("{columnas} no trae dato en {mes}: se deja sin reportar (no en cero), así que el panel compara "
                 "contra el último mes que sí lo tiene." if len(quedaron) == 1 else
                 "{columnas} no traen dato en {mes}: se deja sin reportar (no en cero), así que el panel compara "
                 "contra el último mes que sí lo tiene.")
    return [aviso(plantilla, columnas=lista, mes=aviso("{mes}", mes=ultimo, codigo="mes_largo"))]  # idioma: no


def clean(df, faltantes_son_cero=True):
    out=df.copy(deep=True); log=[]
    # PRIMER paso, antes que cualquier otra cosa: unificar zonas horarias.
    # Todo lo que venga con desfase horario pasa a hora de Colombia y pierde
    # la zona, para que ninguna etapa posterior (limpieza, clasificación
    # semántica, detección de fechas, gráficos) se encuentre nunca con una
    # columna de zonas mezcladas.
    zonas = normalize_timezones(out)
    if zonas:
        columnas = ", ".join(zonas[:5]) + ("…" if len(zonas) > 5 else "")
        log.append(aviso("{n} columna(s) de fecha con zona horaria convertidas a hora de Colombia (UTC-5): "
                         "{columnas}.", n=len(zonas), columnas=columnas))
    seen={}
    cols=[]
    for c in out.columns:
        base=re.sub(r"\s+"," ",str(c).replace("\n"," ").replace("\r"," ").strip()) or "Columna"
        seen[base]=seen.get(base,0)+1
        cols.append(base if seen[base]==1 else f"{base}_{seen[base]}")
    if list(out.columns)!=cols: out.columns=cols; log.append(aviso("Nombres de columnas normalizados."))
    missing_replaced = 0
    variants_merged_total = 0
    variant_columns = []
    con_formato_cols, formatos = [], {}
    for c in out.select_dtypes(include=["object","string"]).columns:
        before = out[c].isna().sum()
        original = out[c]
        # Atajo: una columna que solo trae números (las cifras llegan así de la
        # cuadrícula) se convierte directo. El camino de abajo la pasaba entera
        # a texto, la recortaba, buscaba vacíos y formatos y la volvía a
        # convertir: segundos por columna en una base grande, para el mismo
        # resultado.
        if pd.api.types.infer_dtype(original, skipna=True) in _SOLO_NUMEROS and original.notna().any():
            out[c] = pd.to_numeric(original.astype("string"), errors="coerce")
            missing_replaced += int(out[c].isna().sum() - before)
            continue
        # Una columna de SOLO texto (lo confirma infer_dtype, en C) se limpia
        # sobre sus valores distintos y se reparte a cada fila: «Ciudad» trae
        # 10 valores en 120.000 filas. Todo lo de abajo depende solo del valor
        # de cada celda, así que el resultado es el mismo. Con números
        # mezclados no se hace: 1 y 1.0 son el mismo valor para factorize y
        # distinto texto.
        if pd.api.types.infer_dtype(original, skipna=True) == "string":
            codigos, unicos = pd.factorize(original)
            originales = pd.Series(unicos, dtype=object)
        else:
            codigos, originales = None, original

        def _a_filas(serie):
            if codigos is None:
                return serie
            return pd.Series(pd.api.extensions.take(serie.array, codigos, allow_fill=True), index=out.index)

        limpios = normalize_missing_series(
            originales.astype("string").str.replace(r"[\r\n\t]"," ",regex=True).str.strip())
        out[c] = _a_filas(limpios)
        # Números escritos con formato ("$ 1.234.567", "(500.000)", "45%"):
        # se leen sobre la columna ORIGINAL, no la ya pasada a texto, para que
        # una celda que en Excel sí era número no se confunda con el formato
        # de las demás. Ver core/numeric.numeros_con_formato.
        leidos = numeros_con_formato(originales.where(limpios.notna()))
        if leidos is not None:
            leidos = (_a_filas(leidos[0]), leidos[1])
        # Excel often stores numeric columns as text when the sheet contains a
        # title/header row. Recover numeric columns when most non-empty values
        # are numeric, without touching true categorical columns such as Mes.
        probe = _a_filas(pd.to_numeric(limpios, errors="coerce"))
        nonempty = out[c].notna().sum()
        if leidos is not None:
            out[c], formato = leidos
            con_formato_cols.append(str(c))
            if formato:
                formatos[c] = formato
        elif nonempty and probe.notna().sum() / nonempty >= 0.85:
            out[c] = probe
        else:
            out[c], merged = _consolidate_spelling_variants(out[c])
            if merged:
                variants_merged_total += merged
                variant_columns.append(str(c))
        missing_replaced += int(out[c].isna().sum() - before)
    if con_formato_cols:
        cols_txt = ", ".join(con_formato_cols[:5]) + ("…" if len(con_formato_cols) > 5 else "")
        log.append(aviso('{n} columna(s) con números escritos como texto ($, puntos de miles, decimales con coma, %, negativos'
                       ' entre paréntesis) leídas como número: {columnas}.',
                       n=len(con_formato_cols),
                       columnas=cols_txt))
    # Cómo venían escritos (con % o con $) lo usa core/por_valores cuando el
    # nombre de la columna no dice si es un porcentaje o dinero.
    out.attrs["formato_numeros"] = formatos
    if variants_merged_total:
        cols_txt = ", ".join(variant_columns[:5]) + ("…" if len(variant_columns) > 5 else "")
        log.append(aviso('{n} valores unificados por escribirse distinto (mayúsculas/espacios/tildes) siendo el mismo dato, '
                       'en: {columnas}.',
                       n=aviso("{n}", n=variants_merged_total, codigo="miles"),
                       columnas=cols_txt))
    # En columnas que ya son numéricas, los faltantes pasan a cero para que
    # cualquier cálculo posterior sea estable. Las columnas de texto/categoría
    # conservan sus faltantes para no convertir una categoría ausente en "0".
    #
    # Excepción: las tablas que salen de un informe (core/informe.py). Ahí una
    # celda vacía es "ese mes no se reportó", no "fue cero": en el informe
    # real, agosto no traía los ingresos por comisión y el panel decía que
    # habían caído 100%.
    numeric_cols = out.select_dtypes(include=["number"]).columns
    numeric_missing = int(out[numeric_cols].isna().sum().sum()) if len(numeric_cols) else 0
    if len(numeric_cols):
        out[numeric_cols] = out[numeric_cols].replace([float("inf"), float("-inf")], pd.NA)
        if faltantes_son_cero:
            # Qué celdas venían vacías, antes de volverlas cero: si resulta que
            # es el último mes entero de una métrica, es «aún sin reportar» y
            # no un cero (ver `meses_sin_reportar`, que se aplica ya con la fecha).
            out.attrs["faltantes_numericos"] = {
                c: out[c].isna().to_numpy() for c in numeric_cols if out[c].isna().any()}
            out[numeric_cols] = out[numeric_cols].fillna(0)
    if numeric_missing and faltantes_son_cero:
        log.append(aviso('{n} valores numéricos faltantes convertidos a 0 para los cálculos.',
                       n=aviso("{n}", n=numeric_missing, codigo="miles")))
    elif numeric_missing:
        log.append(aviso('{n} celda(s) sin dato en el informe se dejaron vacías: un mes sin reportar no se cuenta como cero.',
                       n=aviso("{n}", n=numeric_missing, codigo="miles")))
    # ── Un entero es un entero, venga por donde venga ──
    # Este es el punto por el que pasan TODAS las rutas de carga, así que es
    # donde tiene que quedar un solo tipo por columna. Sin esto, la misma
    # tabla terminaba con dos tipos distintos según cómo hubiera llegado:
    # por la ruta normal los números vienen como texto y `to_numeric` (arriba)
    # los deja en Int64; por la ruta de informe/dinámica ya vienen calculados
    # como float64 y nadie los volvía a mirar, así que el mismo archivo daba
    # Int64 como .csv y float64 como .xlsx.
    #
    # Solo se convierte lo que es entero de verdad: si alguna fila tiene
    # decimales, la columna se queda en float (un porcentaje 93.5 no es un
    # entero). Int64 es el tipo "nulificable", así que los vacíos que el
    # informe conserva a propósito (un mes sin reportar) siguen vacíos.
    # También los enteros "de numpy" (int64): una tabla suelta llega como
    # texto y termina en Int64, pero la misma tabla leída dentro de una hoja
    # tipo informe llega ya tipada como int64 y se quedaba así. Son dos
    # nombres para lo mismo, y con dos nombres el esquema no converge; Int64
    # es además el que ya usa la mayoría del panel y admite vacíos.
    convertidas = []
    candidatas = out.select_dtypes(include=["float64", "float32", "int64", "int32"]).columns
    for c in candidatas:
        serie = out[c]
        validos = serie.dropna()
        if validos.empty or not bool((validos % 1 == 0).all()):
            continue
        try:
            out[c] = serie.astype("Int64")
            convertidas.append(str(c))
        except (TypeError, ValueError):
            pass  # fuera del rango de Int64: se queda como estaba
    if convertidas:
        cols_txt = ", ".join(convertidas[:5]) + ("…" if len(convertidas) > 5 else "")
        log.append(aviso('{n} columna(s) sin decimales tipadas como número entero: {columnas}.',
                       n=len(convertidas),
                       columnas=cols_txt))
    dup=int(out.duplicated().sum())
    if dup: log.append(aviso('{n} filas duplicadas detectadas; no se eliminaron automáticamente.', n=aviso("{n}", n=dup, codigo="miles")))
    return out,log
