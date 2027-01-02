"""«1 registros están» → «1 registro está»: la concordancia de una plantilla cuando la cantidad es 1.

Las plantillas se escriben en plural y `idioma.t` pasa por aquí solo si algún campo vale exactamente «1»,
así que con cualquier otra cantidad el texto sale igual que siempre. Se ajustan las palabras pegadas a la
cantidad (artículo o verbo delante; sustantivo, adjetivos y verbo detrás) y nada más: lo que no está en
estas listas no se toca. Una frase cuyo segundo verbo queda lejos se escribe con `idioma.tn`.
"""
from __future__ import annotations

import re
from functools import lru_cache

_CAMPO = re.compile(r"(?<!\{)\{(\w+)(?:![rsa])?(?::[^{}]*)?\}(?!\})")
_MARCA = r"(?:\*\*|</?(?:b|strong|small|span)\b[^<>]*>)*"
_PALABRA = re.compile(r"(\s+)([^\W\d_]+)")

# --- Español ---------------------------------------------------------------------------------------------
_NOMBRES_ES = set("""
registros filas meses valores columnas días archivos zonas hojas habitantes agentes jugadas periodos alertas
hallazgos pasos puntos tablas municipios elementos compromisos casos clientes departamentos frentes grupos cosas
funcionarios mensajes fechas personas problemas metas minutos avisos notas semanas montos cadenas brechas celdas
arreglos textos métricas campos señales vistas variables cuentas productos equipos años jefes unidades categorías
gráficos láminas ciudades países lugares tiendas tareas cambios filtros reglas informes movimientos niveles
sucursales ubicaciones códigos formatos nombres encabezados ventas pedidos visitas asesores supervisores vendedores errores
indicadores identificadores responsables segmentos ejes factores canales bloques libros palancas tramos empates
gerentes señales caídas subidas noticias regiones observaciones desviaciones dimensiones operaciones combinaciones variaciones imágenes veces
""".split())
_IRREGULARES_ES = {
    "asesores": "asesor", "supervisores": "supervisor", "vendedores": "vendedor", "errores": "error",
    "indicadores": "indicador", "identificadores": "identificador", "factores": "factor", "canales": "canal",
    "valores": "valor", "meses": "mes", "países": "país", "imágenes": "imagen", "veces": "vez", "unidades": "unidad",
    "ciudades": "ciudad", "niveles": "nivel", "sucursales": "sucursal",
    "mayores": "mayor", "mejores": "mejor", "peores": "peor", "menores": "menor", "anteriores": "anterior",
    "originales": "original", "adicionales": "adicional", "comerciales": "comercial", "iguales": "igual",
    "señales": "señal", "comunes": "común", "naturales": "natural",
}
_ADJETIVOS_ES = set("""
completos completas distintos distintas seguidos seguidas visibles unidos unidas listos listas atípicos atípicas
negativos negativas rezagados rezagadas repetidos repetidas cerrados cerradas hábiles ilegibles relacionados
relacionadas cruzados cruzadas atrasados atrasadas fuertes importantes completados mostrados grandes nuevos nuevas
unificados unificadas numéricos numéricas duplicados duplicadas combinados combinadas usados usadas proyectados
analizados analizadas incluidos incluidas críticos críticas urbanos vacíos vacías comparados comparadas comparables
primeros primeras últimos últimas mayores mejores peores menores anteriores originales adicionales comerciales
iguales comunes naturales disponibles estables activos activas pegados pegadas creados creadas anotados resueltos
ubicados pendientes vencidos vencidas faltantes elegidos elegidas guardados guardadas recientes parecidos
sospechosos sospechosas recuperados perdidos dormidos otros otras leídos leídas parciales buenas conectados
tuyos tuyas detectados detectadas convertidos convertidas anómalos anómalas elegibles
""".split())
_IRREGULARES_ES["parciales"] = "parcial"
_VERBOS_ES = dict(par.split(":") for par in """
están:está son:es tienen:tiene van:va cayeron:cayó subieron:subió bajaron:bajó siguen:sigue llegan:llega
necesitan:necesita explican:explica aportan:aporta concentran:concentra vuelven:vuelve entraron:entró quedan:queda
quedaron:quedó tenían:tenía aparecen:aparece llevan:lleva vencieron:venció vienen:viene traen:trae reparten:reparte
movieron:movió llegaron:llegó mantuvieron:mantuvo cumplen:cumple cumplieron:cumplió perdieron:perdió dieron:dio
mejoraron:mejoró salieron:salió crecen:crece caen:cae retroceden:retrocede compran:compra compraban:compraba
cambiaron:cambió empatan:empata pesan:pesa requieren:requiere dejaron:dejó superan:supera compraron:compró
volvieron:volvió registraron:registró faltan:falta terminan:termina coinciden:coincide necesitaban:necesitaba valen:vale
dispararon:disparó sobran:sobra repiten:repite cruzaron:cruzó mueven:mueve frenan:frena empujan:empuja
""".split())
# Verbos y artículos que van delante de la cantidad: «quedan 1 días», «en los últimos 1 meses».
_ANTES_ES = dict(par.split(":") for par in """
quedan:queda faltan:falta faltaron:faltó saltaron:saltó vencieron:venció sobran:sobra caben:cabe
""".split())
_TRAS_SE_ES = dict(par.split(":") for par in """
analizaron:analizó leyeron:leyó detectaron:detectó muestran:muestra listan:lista usan:usa dibujan:dibuja
comparan:compara unieron:unió activaron:activó encontraron:encontró incluyen:incluye proyectan:proyecta
movieron:movió corrigieron:corrigió quitaron:quitó
""".split())
_ARTICULOS_ES = {"los": "el", "las": "la", "tus": "tu", "sus": "su", "esos": "ese", "esas": "esa",
                 "estos": "este", "estas": "esta"}

# --- Inglés ----------------------------------------------------------------------------------------------
_NOMBRES_EN = set("""
records rows columns values months days files groups times sheets residents zones deviations findings metrics steps
points actions alerts outliers dimensions items commitments tables periods cases members municipalities messages
images levels customers departments priorities issues goals employees weeks buys amounts dates totals locations names
lines regions plays combinations cells changes series indicators inhabitants fronts variables results transactions
anomalies fields notes filters gaps signals views reports products cities countries stores tasks rules agents reps
managers supervisors stages people years minutes errors segments factors channels accounts units pieces sources
opportunities salespeople identifiers teams places branches texts headers notices anchors elements leads visits
orders slides charts categories causes headings owners codes formats
""".split()) - {"series", "buys", "leads"}
_IRREGULARES_EN = {"people": "person", "salespeople": "salesperson", "priorities": "priority", "cities": "city",
                   "municipalities": "municipality", "anomalies": "anomaly", "countries": "country",
                   "opportunities": "opportunity", "categories": "category", "branches": "branch"}
_VERBOS_EN = dict(par.split(":") for par in """
are:is have:has were:was do:does need:needs account:accounts contribute:contributes come:comes show:shows
fall:falls remain:remains contain:contains appear:appears explain:explains weigh:weighs don:doesn match:matches meet:meets use:uses share:shares report:reports occur:occurs sell:sells grow:grows reach:reaches
""".split())
_ANTES_EN = {"are": "is", "were": "was", "remain": "remains", "these": "this", "those": "that"}
_SIN_NUMERO_EN = {"last", "past", "latest", "previous", "other", "first", "remaining", "preceding"}
# «día 1», «en 1», «of 1»: ahí el 1 es una etiqueta o el total, y el verbo que sigue es de otro.
_NO_ES_CANTIDAD = set("""día dia fila hoja nivel paso página puesto semana day row sheet level step page rank week""".split())
_PREPOSICION = set("""de del con desde en para a por entre sobre ante contra of with since in on at for to by from
across between among over""".split())
_CANTIDAD_ES = {"de", "a", "entre", "sobre", "por", "con", "contra"}
_CORTAN_EN = set("""of in with and or vs than to from for at on by is was has does the a an per that which who as not
under over across between without more less out""".split())


def _como(original: str, nueva: str) -> str:
    return nueva[:1].upper() + nueva[1:] if original[:1].isupper() else nueva


def _es(palabra: str) -> str | None:
    p = palabra.lower()
    if p in _VERBOS_ES:
        return _como(palabra, _VERBOS_ES[p])
    if p not in _NOMBRES_ES and p not in _ADJETIVOS_ES:
        return None
    if p in _IRREGULARES_ES:
        return _como(palabra, _IRREGULARES_ES[p])
    return _como(palabra, p[:-4] + "ón" if p.endswith("iones") else p[:-1])


def _en(palabra: str) -> str | None:
    p = palabra.lower()
    if p in _VERBOS_EN:
        return _como(palabra, _VERBOS_EN[p])
    if p in _NOMBRES_EN:
        return _como(palabra, _IRREGULARES_EN.get(p, p[:-1]))
    return None


def _detras_es(texto: str, solo_verbo: bool = False) -> tuple[str, str | None]:
    """El trozo que sigue a la cantidad en singular, y el sustantivo o adjetivo que la acompaña."""
    pos = re.match(_MARCA, texto).end()
    cambios, nombre, primera, con_verbo = [], None, True, False
    while m := _PALABRA.match(texto, pos):
        palabra = m.group(2)
        p = palabra.lower()
        verbo = p in _VERBOS_ES
        if p == "pdv":
            nombre = nombre or p
        elif p in ("no", "que", "ya", "se", "le", "les", "lo", "apenas", "también", "todavía"):
            if primera and p == "que":
                break
        elif (nueva := _es(palabra)) is None:
            break
        else:
            if verbo:
                con_verbo = True
            elif con_verbo and p in _NOMBRES_ES:
                break   # «1 cumple metas»: el complemento no concuerda
            else:
                nombre = nombre or p
            if verbo or not solo_verbo:
                cambios.append((m.start(2), m.end(2), nueva))
        pos, primera = m.end(), False
        if verbo and solo_verbo:
            break
    for ini, fin, nueva in reversed(cambios):
        texto = texto[:ini] + nueva + texto[fin:]
    return texto, nombre if (cambios or nombre) else None


def _detras_en(texto: str, solo_verbo: bool = False) -> tuple[str, str | None]:
    pos = re.match(_MARCA, texto).end()
    cambios, nombre, vistas = [], None, 0
    while m := _PALABRA.match(texto, pos):
        palabra, siguiente = m.group(2), _PALABRA.match(texto, m.end())
        p = palabra.lower()
        verbo = p in _VERBOS_EN
        if p == "accounts" and siguiente and siguiente.group(2) == "for":
            break
        if verbo:
            cambios.append((m.start(2), m.end(2), _en(palabra)))
            break
        if nombre is None and p in _NOMBRES_EN:
            nombre = p
            if not solo_verbo:
                cambios.append((m.start(2), m.end(2), _en(palabra)))
        elif nombre is None:
            vistas += 1
            if p in _CORTAN_EN or vistas > 3:
                return texto, None
        elif p not in ("that", "still", "not", "already", "also"):
            break
        pos = m.end()
    if nombre is None and not (cambios and vistas == 0):
        return texto, None
    for ini, fin, nueva in reversed(cambios):
        texto = texto[:ini] + nueva + texto[fin:]
    return texto, nombre


_ULTIMAS = re.compile(rf"(?:([^\W\d_]+)(\s+))?(?:([^\W\d_]+)(\s+))?([^\W\d_]+)(\s+)({_MARCA})$")


def _delante(texto: str, ingles: bool, nombre: str | None) -> tuple[str, bool]:
    """Ajusta lo que va antes de la cantidad; dice además si el número sobra («en el último mes»)."""
    m = _ULTIMAS.search(texto)
    if not m:
        return texto, False
    p1, e1, p2, e2, p3, e3, marca = m.groups()
    cabeza = texto[:m.start()]
    palabras = [[p1 or "", e1 or ""], [p2 or "", e2 or ""], [p3, e3]]
    if p2 is None and p1 is not None:   # solo dos palabras
        palabras = [["", ""], [p1, e1], [p3, e3]]
    baja = [p.lower() for p, _ in palabras]
    sin_numero = False
    if ingles:
        if baja[2] in _ANTES_EN and nombre:
            palabras[2][0] = _como(palabras[2][0], _ANTES_EN[baja[2]])
        if nombre and baja[2] == "all":
            if palabras[2][0] == "All":
                return cabeza + "".join(p + e for p, e in palabras[:2]) + "The only " + marca, True
            return cabeza + "".join(p + e for p, e in palabras[:2]) + marca, False
        sin_numero = bool(nombre) and baja[2] in _SIN_NUMERO_EN
        if sin_numero and baja[1] in _ANTES_EN:
            palabras[1][0] = _como(palabras[1][0], _ANTES_EN[baja[1]])
    else:
        i = 2
        while i >= 0 and nombre and baja[i] in _ADJETIVOS_ES:
            palabras[i][0] = _es(palabras[i][0])
            i -= 1
        if i >= 0 and nombre and baja[i] in _ARTICULOS_ES:
            cosa = nombre in _NOMBRES_ES or nombre == "pdv"
            if i == 2 and cosa and baja[1] in _CANTIDAD_ES:
                palabras[2] = ["", ""]      # «promedio de los 1 meses» queda «promedio de 1 mes»
                return cabeza + "".join(p + e for p, e in palabras) + marca, False
            palabras[i][0] = _como(palabras[i][0], _ARTICULOS_ES[baja[i]])
            sin_numero = True
            i -= 1
            # «de los 1» queda «del», «a los 1» queda «al».
            if i >= 0 and palabras[i + 1][0] == "el" and baja[i] in ("de", "a"):
                palabras[i][0] += "l"
                palabras[i][1], palabras[i + 1] = "", ["", palabras[i + 1][1]]
        elif i == 2 and baja[2] in _ANTES_ES:
            palabras[2][0] = _como(palabras[2][0], _ANTES_ES[baja[2]])
        elif i == 2 and baja[1] == "se" and baja[2] in _TRAS_SE_ES:
            palabras[2][0] = _TRAS_SE_ES[baja[2]]
        elif i < 2 and baja[2] in ("últimos", "últimas"):
            sin_numero = True
    return cabeza + "".join(p + e for p, e in palabras) + marca, sin_numero


# Frases con un segundo verbo o pronombre lejos de la cantidad: van escritas enteras.
# plantilla en español: (campo que vale 1, español en singular, inglés en singular)
FRASES = {
    ("{registros} registros ({monto}) no cruzaron con el maestro de {columna}: no se atribuyen a nadie. "
     "Revísalo en «🧩 Archivos unidos»."): (
     "registros",
     ("{registros} registro ({monto}) no cruzó con el maestro de {columna}: no se atribuye a nadie. "
     "Revísalo en «🧩 Archivos unidos»."),
     ("{registros} record ({monto}) did not match the {columna} master data and is unassigned. Review it "
     "under «🧩 Merged files».")),
    "Se volvieron a sumar los {n} registros, uno por uno, y da la misma cifra que muestra el panel.": (
     "n",
     "Se volvió a leer el registro y da la misma cifra que muestra el panel.",
     "The record was read again and gives the figure shown on the dashboard."),
    "Se sumaron los {n} registros, uno por uno.": ("n", "Es un solo registro.", "It is a single record."),
    "{n} metas sumadas": ("n", "{n} meta", "{n} goal"),
    "{n} meses de ese periodo no tienen meta.": (
     "n", "{n} mes de ese periodo no tiene meta.", "{n} month of that period has no goal."),
    "{n} filas. La hoja «La cuenta» las suma con una fórmula.": (
     "n", "{n} fila. La hoja «La cuenta» la toma con una fórmula.", "{n} row. The sheet “The math” takes it with a formula."),
    "Los {total} están dentro de su meta.": (
     "total",
     "El único que hay está dentro de su meta.",
     "The only one is within its goal."),
    "Ninguno de los {total} está dentro de su meta.": (
     "total",
     "El único que hay no está dentro de su meta.",
     "The only one is not within its goal."),
    "Todos los {n} llegan a su meta": (
     "n",
     "El único que hay llega a su meta",
     "The only one reaches its goal"),
    "Ninguno de los {n} llega a su meta": (
     "n",
     "El único que hay no llega a su meta",
     "The only one falls short of its goal"),
    "Ninguna de tus {cantidad} alertas saltó: todo dentro de lo que pediste.": (
     "cantidad",
     "Tu alerta no saltó: todo dentro de lo que pediste.",
     "Your alert did not trigger. All values are within your settings."),
    "{cantidad} fechas fuera de lo posible o vacías: en «🧹 Ordenar y corregir» se pueden arreglar.": (
     "cantidad",
     "{cantidad} fecha fuera de lo posible o vacía: en «🧹 Ordenar y corregir» se puede arreglar.",
     "{cantidad} date is impossible or blank. Fix it in “🧹 Tidy & fix”."),
    ("Se leyeron {n} textos, pero no tienen forma de tabla con meses ni de gráfico con valores escritos. "
     "Una imagen sin cifras visibles no se puede convertir en datos."): (
     "n",
     ("Se leyó {n} texto, pero no tiene forma de tabla con meses ni de gráfico con valores escritos. Una "
     "imagen sin cifras visibles no se puede convertir en datos."),
     ("Read {n} text item, but it doesn't form a month table or a chart with written values. The image "
     "needs visible figures to produce data.")),
    ("{valor1} {valor2} están en la estructura pero no tienen ningún resultado en los archivos: quedan en "
     "cero."): (
     "valor1",
     ("{valor1} {valor2} está en la estructura pero no tiene ningún resultado en los archivos: queda en "
     "cero."),
     "{valor1} {valor2} appears in the structure and has no results in the files. Its actuals are zero."),
    ("{valor1} nombre(s) de {valor2} aparecen con más de un código: se tratan como personas o puntos "
     "distintos."): (
     "valor1",
     ("{valor1} nombre de {valor2} aparece con más de un código: cada código se trata como una persona o "
     "un punto distinto."),
     ("{valor1} name among {valor2} appears with multiple codes. Each code is treated as a separate person "
     "or store.")),
    ("{cantidad} ubicación(es) no pudieron confirmarse con suficiente confianza. No se colocaron en el "
     "mapa para evitar errores geográficos."): (
     "cantidad",
     ("{cantidad} ubicación no pudo confirmarse con suficiente confianza. No se colocó en el mapa para "
     "evitar errores geográficos."),
     "{cantidad} location could not be confirmed and was left off the map."),
    ("{n} columna(s) tienen un nombre que no dice qué son: van primero. Una cifra sin nombre puede ser la "
     "venta, la meta o el costo; solo tú sabes cuál."): (
     "n",
     ("{n} columna tiene un nombre que no dice qué es: va primero. Una cifra sin nombre puede ser la "
     "venta, la meta o el costo; solo tú sabes cuál."),
     ("{n} column has an unclear name and is listed first. Only you can tell if a figure represents sales, "
     "a goal or cost.")),
    "{n} columna(s) del cruce quedaron sin ninguna cifra y se omitieron ({columnas}{mas}).": (
     "n",
     "{n} columna del cruce quedó sin ninguna cifra y se omitió ({columnas}{mas}).",
     "{n} column with no data was omitted ({columnas}{mas})."),
    "{cantidad} filas son copia exacta de otra. Si es un pegado doble, inflan las sumas.": (
     "cantidad",
     "{cantidad} fila es copia exacta de otra. Si es un pegado doble, infla las sumas.",
     "{cantidad} row is an exact duplicate. If it was pasted twice, it inflates the totals."),
    "**{mejoraron} de {total}** problemas de {mes} mejoraron este mes.": (
     "mejoraron",
     "**{mejoraron} de {total}** problemas de {mes} mejoró este mes.",
     "**{mejoraron} of {total}** issues from {mes} improved this month."),
    "{n} fila(s) coinciden, repartidas en {hojas} de {total} hoja(s).": (
     "n",
     "{n} fila coincide, en {hojas} de {total} hoja(s).",
     "{n} matching row across {hojas} of {total} sheet(s)."),
    "{n} celda(s) sin dato en el informe se dejaron vacías: un mes sin reportar no se cuenta como cero.": (
     "n",
     "{n} celda sin dato en el informe se dejó vacía: un mes sin reportar no se cuenta como cero.",
     "{n} blank report cell kept empty. An unreported month does not count as zero."),
    "{n} columna(s) de fecha con zona horaria convertidas a hora de Colombia (UTC-5): {columnas}.": (
     "n",
     "{n} columna de fecha con zona horaria convertida a hora de Colombia (UTC-5): {columnas}.",
     "{n} date column with a time zone converted to Colombia time (UTC−5): {columnas}."),
    "{n} columna(s) de total ({columnas}) excluida(s): repiten la suma de su propia fila.": (
     "n",
     "{n} columna de total ({columnas}) excluida: repite la suma de su propia fila.",
     "{n} total column ({columnas}) excluded because it repeats its row totals."),
    "{n} celda(s) combinada(s) del Excel rellenadas con su valor real.": (
     "n",
     "{n} celda combinada del Excel rellenada con su valor real.",
     "{n} merged Excel cell filled with its original value."),
    ("{n} hoja(s) de este archivo están ocultas en Excel ({hojas}{mas}): suelen ser hojas de trabajo, así "
     "que no se muestran. Actívalas en «Ver también las hojas ocultas», en el menú lateral."): (
     "n",
     ("{n} hoja de este archivo está oculta en Excel ({hojas}{mas}): suele ser una hoja de trabajo, así "
     "que no se muestra. Actívala en «Ver también las hojas ocultas», en el menú lateral."),
     ("{n} sheet is hidden in Excel ({hojas}{mas}) and is usually a working sheet. Use “Also show hidden "
     "sheets” in the sidebar to show it.")),
    "«{columna}» leída como fecha ({n} celda(s) que no eran fecha quedaron vacías).": (
     "n",
     "«{columna}» leída como fecha ({n} celda que no era fecha quedó vacía).",
     "“{columna}” read as dates ({n} non-date cell left blank)."),
    ("{n} valor(es) de «{columna}» no están en «{maestro}» ({filas} filas, el {parte} %): {ejemplos}. "
     "Quedan como «{marca}»."): (
     "n",
     ("{n} valor de «{columna}» no está en «{maestro}» ({filas} filas, el {parte} %): {ejemplos}. Queda "
     "como «{marca}»."),
     ("{n} value in “{columna}” is missing from “{maestro}” ({filas} rows, {parte}%): {ejemplos}. Marked "
     "as “{marca}”.")),
    "{n} fila(s) que repetían el encabezado a mitad de la tabla{bloques} quitada(s): no son registros.": (
     "n",
     "{n} fila que repetía el encabezado a mitad de la tabla{bloques} quitada: no es un registro.",
     "{n} repeated header row removed from inside the table{bloques}. It is not a record."),
    ("{n} nombre(s) sin espacios: no coinciden con ningún nombre del libro; corrígelos a mano si hace "
     "falta."): (
     "n",
     "{n} nombre sin espacios: no coincide con ningún nombre del libro; corrígelo a mano si hace falta.",
     "{n} name has no spaces and doesn't match names in the workbook. Correct it if needed."),
    "{n} mes(es) del eje no se leyeron y se dedujeron por el espaciado.": (
     "n",
     "{n} mes del eje no se leyó y se dedujo por el espaciado.",
     "{n} month on the axis was inferred from the spacing."),
    ("{n} persona(s) se identificaron solo por nombre (sin ID en ningún archivo) — el cruce entre "
     "archivos para ellas es menos confiable. Revísalas si algo se ve raro."): (
     "n",
     ("{n} persona se identificó solo por nombre (sin ID en ningún archivo) — el cruce entre archivos para "
     "ella es menos confiable. Revísala si algo se ve raro."),
     "{n} person was matched by name only because no ID was available. Review any unexpected matches."),
    ("{n} celda(s) de categoría heredadas de la fila de arriba (típico de tablas dinámicas), rellenadas "
     "en: {columnas}."): (
     "n",
     ("{n} celda de categoría heredada de la fila de arriba (típico de tablas dinámicas), rellenada en: "
     "{columnas}."),
     "{n} category cell filled from the preceding row (a common pivot-table layout) in: {columnas}."),
    "{cantidad} nombre(s) se reconocieron pese a estar mal escritos": (
     "cantidad",
     "{cantidad} nombre se reconoció pese a estar mal escrito",
     "{cantidad} misspelled name matched"),
    "{n} tema(s) que no estaban en {mes}": (
     "n",
     "{n} tema que no estaba en {mes}",
     "{n} finding that was absent in {mes}"),
    "{n} tema(s) que no estaban en {mes} · los 10 primeros (el resto, en «🔍 A fondo»)": (
     "n",
     "{n} tema que no estaba en {mes}",
     "{n} finding that was absent in {mes}"),
    ("{n} punto(s) sin valor: suelen ser etiquetas encimadas donde las líneas se cruzan; compáralos con "
     "la imagen."): (
     "n",
     ("{n} punto sin valor: suele ser una etiqueta encimada donde las líneas se cruzan; compáralo con la "
     "imagen."),
     "{n} point has no value, often because labels overlap where lines cross. Check the image."),
    "{n} celda(s) quedaron vacías: compáralas con la imagen (pueden estar vacías en el original).": (
     "n",
     "{n} celda quedó vacía: compárala con la imagen (puede estar vacía en el original).",
     "{n} cell is blank. Check it against the image."),
    "{n} fila(s) de Total excluida(s): son un agregado, no un registro.": (
     "n",
     "{n} fila de Total excluida: es un agregado, no un registro.",
     "{n} total row excluded because it aggregates records."),
    "{n} columna(s) sin decimales tipadas como número entero: {columnas}.": (
     "n",
     "{n} columna sin decimales tipada como número entero: {columnas}.",
     "{n} column with whole numbers converted to integers: {columnas}."),
    ("{n} columna(s) con números escritos como texto ($, puntos de miles, decimales con coma, %, "
     "negativos entre paréntesis) leídas como número: {columnas}."): (
     "n",
     ("{n} columna con números escritos como texto ($, puntos de miles, decimales con coma, %, negativos "
     "entre paréntesis) leída como número: {columnas}."),
     ("{n} column with numbers stored as text (currency symbols, thousands separators, decimal commas, "
     "percentages or parentheses for negatives) read as numeric: {columnas}.")),
    ("{cantidad} montos negativos donde se esperan positivos: si son devoluciones, conviene separarlas; "
     "si no, son errores de digitación."): (
     "cantidad",
     ("{cantidad} monto negativo donde se esperan positivos: si es una devolución, conviene separarla; "
      "si no, es un error de digitación."),
     ("{cantidad} amount is negative where positives are expected. Separate it if it is a return or "
      "correct the data entry error.")),
    ("{n} fila(s) de subtotal/total general excluida(s) automáticamente (no son un registro, son un "
     "agregado)."): (
     "n",
     "{n} fila de subtotal/total general excluida automáticamente (no es un registro, es un agregado).",
     "{n} subtotal or grand total row excluded automatically because it aggregates records."),
    "{n} nota(s) al pie quitada(s) («{notas}»): no son registros.": (
     "n",
     "{n} nota al pie quitada («{notas}»): no es un registro.",
     "{n} footnote row removed (“{notas}”). It is not a record."),
    "Ver los {n} valores de «{columna}» que no están en el maestro": (
     "n",
     "Ver el valor de «{columna}» que no está en el maestro",
     "See the value in “{columna}” missing from the master table"),
    "Se leyeron {series} serie(s) × {meses} meses.": (
     "series",
     "Se leyó {series} serie × {meses} meses.",
     "Read {series} series × {meses} months."),
}


# «1 mes(es)», «1 hoja(s)»: con 1 ya se sabe que es singular.
_OPCIONAL = re.compile(rf"({_MARCA}\s+[^\W\d_]+)\((e?s)\)")


_OTRA_OPCIONAL = re.compile(rf"{_CAMPO.pattern}{_MARCA}(?:\s+[^\W\d_]+)?\s+[^\W\d_]+\(e?s\)")


def incrustar_nombres(plantilla: str, valores: dict, ingles: bool) -> str:
    """«{n} {nivel}» con nivel = «agentes»: el sustantivo llega en un campo y también debe concordar."""
    for m in reversed(list(_SEGUIDOS.finditer(plantilla))):
        valor = valores.get(m.group(2))
        if not isinstance(valor, str) or "{" in valor or "}" in valor or not valor.strip():
            continue
        ultima = str(valor).split()[-1].lower()
        if ultima == "pdv" or ultima in (_NOMBRES_EN if ingles else _NOMBRES_ES):
            plantilla = plantilla[:m.start(1)] + str(valor) + plantilla[m.end(1):]
    return plantilla


_SEGUIDOS = re.compile(r"(?:(?<=\} )|(?<=\}\*\* ))(\{(\w+)\})")


@lru_cache(maxsize=4096)
def en_singular(plantilla: str, unos: frozenset, ingles: bool = False) -> str:
    """La plantilla con concordancia singular para los campos que valen «1»."""
    detras = _detras_en if ingles else _detras_es
    campos = [m for m in _CAMPO.finditer(plantilla) if m.group(1) in unos]
    for m in reversed(campos):           # de atrás hacia adelante: las posiciones anteriores no se mueven
        antes, campo, despues = plantilla[:m.start()], m.group(0), plantilla[m.end():]
        # «1 de 60 registros tienen»: el sustantivo es de los 60, el verbo es del 1.
        de_total = re.match(_MARCA + (r"\s+of(?:\s+the)?\s+" if ingles else r"\s+de(?:\s+(?:los|las))?\s+") + _MARCA
                            + _CAMPO.pattern, despues)
        if de_total:
            resto, _ = detras(despues[de_total.end():], solo_verbo=True)
            plantilla = antes + campo + despues[:de_total.end()] + resto
            continue
        previa = re.search(rf"([^\W\d_]+)\s+{_MARCA}$", antes)
        previa = previa.group(1).lower() if previa else ""
        if previa in _NO_ES_CANTIDAD:
            continue
        # «1 fila repetida(s) quitada(s)»: las marcas de plural que siguen, hasta la próxima cantidad.
        corte = _OTRA_OPCIONAL.search(despues)
        corte = corte.start() if corte else len(despues)
        primera = _OPCIONAL.match(despues)
        inicio = primera.end() if primera else 0
        if inicio < corte:
            despues = (despues[:inicio] + re.sub(r"(?<=[^\W\d_])\(e?s\)", "", despues[inicio:corte])
                       + despues[corte:])
        opcional = _OPCIONAL.match(despues)
        if opcional:
            # Se pasa a plural llano y sigue el camino de siempre, para que el verbo también concuerde.
            palabra = opcional.group(1)
            plural = palabra[:-2] + "ones" if palabra.endswith("ón") else palabra + opcional.group(2)
            if detras(plural)[0] == plural:
                plantilla = antes + campo + palabra + despues[opcional.end():]
                continue
            despues = plural + despues[opcional.end():]
        nuevo, nombre = detras(despues)
        if nombre is None and previa in _PREPOSICION:
            continue
        antes, sin_numero = _delante(antes, ingles, nombre)
        if sin_numero and nuevo.startswith(" "):
            campo, nuevo = "", nuevo.lstrip(" ")
        plantilla = antes + campo + nuevo
    return plantilla
