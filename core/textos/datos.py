"""Textos de las vistas bilingües del panel."""

TEXTOS = {
    'Tus datos · la tabla': 'Your data · table',
    'Con los filtros activos. Se muestran hasta 10.000 filas; la descarga trae todas.': (
        'With filters applied. Up to 10,000 rows are displayed. The download includes them all.'
    ),
    'con los filtros activos': 'with filters applied',
    'todas con datos': 'all have data',
    'sin columna de fecha': 'no date column',
    '⬇️ Descargar estos datos (CSV)': '⬇️ Download data (CSV)',
    ' de {desde} a {hasta}': ' from {desde} to {hasta}',
    '**{n}** registros y {columnas} columnas{rango}.': '**{n}** records and {columnas} columns{rango}.',
    '{n} vacías': '{n} empty',
    'Dice de qué archivo u hoja salió cada fila; no es un dato del negocio.': (
        "It tracks each row's source file or sheet and carries no business data."
    ),
    'La cifra principal': 'Main metric',
    'La fecha del análisis': 'Analysis date',
    'Otra fecha': 'Another date',
    'Una cifra': 'A metric',
    'Un lugar (mapa)': 'A location (map)',
    'Un desglose': 'A breakdown',
    'Un identificador': 'An identifier',
    'Texto (no se analiza)': 'Text (excluded from analysis)',
    'Es la única cifra del archivo: sin ella el panel solo cuenta registros.': (
        "This is the file's only metric. Without it the panel only counts records."
    ),
    'Es la única fecha: sin ella no hay mes en curso, tendencia, proyección ni simulador.': (
        'This is the only date. Excluding it removes month progress, trends, forecasts and the simulator.'
    ),
    'Es la meta: sin ella nadie se mide contra su meta (se compara contra su propia historia).': (
        'This is the goal. Excluding it measures performance against past results.'
    ),
    'Lo que sugerí ya está fuera.': 'All suggested exclusions are already applied.',
    'No veo columnas que sobren ni registros sospechosos.': 'No redundant columns or suspicious records found.',
    'Lo que dejas fuera vale para todo el panel, los filtros y los informes; «Limpiar filtros» no lo '
    'toca y se puede deshacer aquí.': (
        'Exclusions apply to the whole panel, filters and reports. Clear filters keeps them in effect. You'
        ' can undo them here.'
    ),
    'Columnas en uso': 'Columns in use',
    'Registros que cuentan': 'Records included',
    'Por revisar': 'To review',
    'sugerencias del panel': 'panel suggestions',
    'lo que aportaban los excluidos': 'contribution of excluded records',
    'todas': 'all',
    'Casi vacía: solo {n} de {total} filas traen dato.': 'Nearly empty: only {n} of {total} rows have data.',
    'Tiene el mismo valor en todas las filas («{valor}»): no distingue nada.': (
        'Every row has the same value (“{valor}”), so this column adds no distinction.'
    ),
    'Es el código de «{columna}»: dicen lo mismo, y el panel lee mejor el nombre.': (
        'This is the code for “{columna}”. The name gives the panel the same information.'
    ),
    'Es la suma de {columnas}: usarla junto a ellas contaría lo mismo dos veces.': (
        'This is the sum of {columnas}. Using them together would double count.'
    ),
    'Es la cifra principal del panel: si la quitas, pasa a ser «{columna}».': (
        'This is the main metric. Excluding it switches the panel to “{columna}”.'
    ),
    'El análisis usa **{en_uso} de {total}** columnas y **{registros} de {filas}** registros.': (
        'The analysis uses **{en_uso} of {total}** columns and **{registros} of {filas}** records.'
    ),
    '{n} de {total}': '{n} of {total}',
    '{n} fuera': '{n} excluded',
    'de {n}': 'of {n}',
    '{metrica} fuera': 'Excluded {metrica}',
    '{n} registros fuera': '{n} records excluded',
    'Los registros con {valores} en «{columna}» parecen filas de total o subtotal: sumarlas duplicaría'
    ' las cifras.': (
        'Records with {valores} in “{columna}” look like totals or subtotals. Including them would double '
        'count.'
    ),
    'Los registros con {valores} en «{columna}» no parecen operaciones que deban sumar (anuladas, '
    'devoluciones, pruebas…).': (
        'Records with {valores} in “{columna}” may need to be excluded (voids, returns or tests).'
    ),
    '{n} columna que sobran': '{n} redundant column',
    '{n} columnas que sobran': '{n} redundant columns',
    '{n} grupo de registros que no deberían sumar': '{n} group of records to exclude',
    '{n} grupos de registros que no deberían sumar': '{n} groups of records to exclude',
    'Hay **{n}** cosa que conviene revisar: {lista}.': '**{n}** item to review: {lista}.',
    'Hay **{n}** cosas que conviene revisar: {lista}.': '**{n}** items to review: {lista}.',
    '{n} columna fuera': '{n} column excluded',
    '{n} columnas fuera': '{n} columns excluded',
    'Tus datos · qué usar del archivo': 'Your data · what to use from the file',
    'Lo que te sugiero dejar fuera': 'Suggested exclusions',
    'revísalo: solo tú sabes si de verdad no sirve': 'review these suggestions before applying them',
    'Desmarcada: el análisis no usa esta columna.': 'Unchecked columns are excluded from the analysis.',
    'Aplicar': 'Apply',
    'Volver a usar todas': 'Include all columns again',
    'Volver a contar': 'Include again',
    'Ahora cuentan todos los registros.': 'All records are included.',
    'Que no cuenten los registros con…': 'Exclude records with…',
    'Elige uno o varios valores': 'Choose one or more values',
    '🚫 No contar': '🚫 Exclude',
    'Vale mientras este archivo siga abierto. Los datos no se borran: lo que dejas fuera se puede '
    'volver a usar aquí.': (
        'Exclusions apply while this file is open. You can restore excluded data here.'
    ),
    '{n} en «{columna}»': '{n} in “{columna}”',
    ' Aportan {valor} de {metrica}.': ' They contribute {valor} of {metrica}.',
    '✂️ Dejar fuera lo sugerido ({n})': '✂️ Apply suggested exclusions ({n})',
    'Aplicar ({n} fuera)': 'Apply ({n} excluded)',
    '**{columna}** = {valores}{mas} · {n} registros': '**{columna}** = {valores}{mas} · {n} records',
    ' · {valor} de {metrica}': ' · {valor} of {metrica}',
    '🧱 Columnas': '🧱 Columns',
    'Desmarca «Usar» en las que no quieres en el análisis. Siguen en «🧮 Datos» y en el archivo; el '
    'panel simplemente no las mira.': (
        'Uncheck Use for columns you want to exclude. They remain in the Data view and in the file.'
    ),
    '🚫 Registros que no cuentan': '🚫 Excluded records',
    'Anuladas, devoluciones, pruebas, un canal interno… No suman en ninguna cifra del panel ni de los '
    'informes. A diferencia de un filtro, «Limpiar filtros» no los devuelve.': (
        'Exclude voids, returns, tests or internal channels from panel and report totals. Clear filters '
        'keeps these exclusions in effect.'
    ),
    'Usar': 'Use',
    'Para qué la usa el panel': 'How the panel uses it',
    'Ejemplos': 'Examples',
    'Con dato': 'With data',
    'Distintos': 'Unique values',
    'Sugerencia': 'Suggestion',
    'Lo indicaste tú.': 'You set this role.',
    'Por el nombre de la columna.': 'Based on the column name.',
    'Es un número, pero el nombre no dice de qué: ¿dinero, cantidad, meta?': (
        "The values are numeric. The name doesn't indicate money, quantity or a goal."
    ),
    'Por el tipo de dato: el nombre no dice qué es.': (
        "Based on the data type. The name doesn't identify its role."
    ),
    'esta columna venía escrita como fecha en el archivo, así que no hay un número original al que '
    'volver': (
        'the file stored this column as dates, so there is no original number to recover'
    ),
    '«{columna}» no parece una fecha: menos de la mitad de sus valores se pueden leer como fecha.': (
        '“{columna}” does not look like a date. Fewer than half the values can be read as dates.'
    ),
    '«{columna}» no se puede usar como {papel}: {error}.': '“{columna}” cannot be used as {papel}: {error}.',
    '«{columna}» no trae números: no se puede usar como {papel}.': (
        '“{columna}” has no numbers, so it cannot be used as {papel}.'
    ),
    'Fecha': 'Date',
    'Dinero': 'Money',
    'Porcentaje': 'Percentage',
    'Número': 'Number',
    'Identificador': 'Identifier',
    'Lugar': 'Location',
    'Texto': 'Text',
    'No usar': 'Do not use',
    'Moneda': 'Currency',
    'Geografía': 'Geography',
    'Correo': 'Email',
    'Tus datos · cómo se leyó cada columna': 'Your data · how each column was read',
    'Qué es cada columna para el panel. Si algo no cuadra, corrígelo abajo y todo se recalcula.': (
        'Review the role of each column. Corrections below recalculate the panel.'
    ),
    'en la hoja': 'in the sheet',
    'Para revisar': 'To review',
    'su nombre no dice qué son': "the name doesn't identify the role",
    'Corregidas por ti': 'Edited by you',
    'el panel ya las usa así': 'used as assigned',
    'Sí': 'Yes',
    'No': 'No',
    'sin tendencia ni proyección': 'no trend or forecast',
    'No encontré ninguna columna de fecha, por eso el panel no muestra tendencias ni proyección. Si '
    'alguna columna sí es una fecha, márcala como «Fecha».': (
        'The panel found no date column, so trends and forecasts are unavailable. If a column contains '
        'dates, set its role to Date.'
    ),
    'Qué representa la columna para el análisis.': 'What this column represents in the analysis.',
    'Aplicar cambios': 'Apply changes',
    'Volver a como lo leí al principio': 'Restore detected roles',
    'Las correcciones valen mientras este archivo siga abierto.': 'Corrections apply while this file is open.',
    'Leí las {n} columnas y cada una tiene su papel.': 'All {n} columns have an assigned role.',
    '{n} columna(s) tienen un nombre que no dice qué son: van primero. Una cifra sin nombre puede ser '
    'la venta, la meta o el costo; solo tú sabes cuál.': (
        '{n} columns have unclear names and are listed first. Only you can tell if a figure represents '
        'sales, a goal or cost.'
    ),
    'Aplicar {n} cambio(s)': 'Apply {n} change(s)',
    'Leí {total} columnas; **{n}** necesita que me digas qué es.': (
        'Of {total} columns, **{n}** needs a role from you.'
    ),
    'Leí {total} columnas; **{n}** necesitan que me digas qué son.': (
        'Of {total} columns, **{n}** need roles from you.'
    ),
    'Es': 'Role',
    'Base sólida': 'Solid data',
    'Utilizable con cuidado': 'Usable with care',
    'Calidad baja': 'Low quality',
    'Los datos presentan una base sólida para el análisis automático.': (
        'The data provides a solid basis for automated analysis.'
    ),
    'Los datos son utilizables, pero conviene revisar las columnas con faltantes o duplicados.': (
        'The data is usable. Review columns with missing values or duplicates.'
    ),
    'La calidad es baja: revisa los datos antes de tomar decisiones con estos resultados.': (
        'Data quality is low. Review the data before acting on these results.'
    ),
    'La calidad mide estructura, valores faltantes y duplicados. Los faltantes numéricos cuentan como '
    '0 en los cálculos; los de texto se conservan como faltantes.': (
        'Quality measures structure, missing values and duplicates. Missing numeric values count as zero '
        'in calculations. Missing text stays blank.'
    ),
    'Completitud': 'Completeness',
    'Consistencia': 'Consistency',
    'Validez': 'Validity',
    'Tus datos · calidad del dato': 'Your data · data quality',
    'Filas repetidas': 'Duplicate rows',
    'idénticas a otra': 'identical to another row',
    'Columnas con vacíos': 'Columns with gaps',
    'Todas las columnas están completas.': 'All columns are complete.',
    'Columna por columna': 'By column',
    'Completa': 'Complete',
    'qué parte de cada columna tiene dato · las más incompletas primero': (
        'how much data each column has · least complete first'
    ),
    'Lo que se limpió solo': 'Automatic cleanup',
    'al leer el archivo, sin tocar el original': 'during upload, with the original file intact',
    '📋 La tabla de calidad por columna y las relaciones detectadas': (
        '📋 Column quality and detected relationships'
    ),
    '**Relaciones detectadas**': '**Detected relationships**',
    'calidad': 'quality',
    '{tipo} · {n} valores distintos': '{tipo} · {n} unique values',
    ' · faltan {n}': ' · {n} missing',
    'El archivo está **{puntaje}** listo para analizar: {estado}.': (
        'The file is **{puntaje}** ready for analysis: {estado}.'
    ),
    ' {n} columna con vacíos.': ' {n} column has missing values.',
    ' {n} columnas con vacíos.': ' {n} columns have missing values.',
    'La más incompleta: **{columna}** ({parte} completa).': 'Least complete: **{columna}** ({parte} complete).',
    'Tipo': 'Type',
    'Faltantes': 'Missing',
    'Faltantes %': 'Missing %',
    'Únicos': 'Unique values',
    'Este archivo se ha identificado como un catálogo o tabla de referencia.': (
        'This file was identified as a catalog or reference table.'
    ),
    'No hay registros que mostrar con los filtros actuales.': 'No records match the current filters.',
    '🎛️ Buscar y filtrar catálogo': '🎛️ Search and filter catalog',
    'Buscar': 'Search',
    'Ej.: Amazon, Residencial, 99.900, Ultra Wifi...': 'E.g. Amazon, Residential, 99,900, Ultra Wifi…',
    'Elementos disponibles': 'Items available',
    'Precio mínimo': 'Minimum price',
    'Precio máximo': 'Maximum price',
    'Resultados de búsqueda': 'Search results',
    '### Opciones disponibles': '### Available options',
    'Mostrando los primeros 20 elementos. Usa la búsqueda y los filtros para localizar un registro '
    'concreto.': (
        'Showing the first 20 items. Search or filter to find a specific record.'
    ),
    '### Visualización rápida': '### Quick chart',
    '📋 Ver tabla completa': '📋 View full table',
    'El sistema detectó una métrica y una dimensión que pueden compararse visualmente: {metrica} por '
    '{dimension}.': (
        'A metric and a dimension can be compared in a chart: {metrica} by {dimension}.'
    ),
    'El sistema detectó una métrica cuantitativa: {metrica}.': 'A numeric metric was detected: {metrica}.',
    'Tus datos · varias hojas': 'Your data · multiple sheets',
    'Busca, combina o compara información repartida en distintas hojas del mismo archivo.': (
        'Search, combine or compare data across sheets in the same file.'
    ),
    'Necesitas al menos 2 hojas con datos utilizables para usar estas herramientas.': (
        'These tools need at least two sheets with usable data.'
    ),
    'Buscar en todas las hojas': 'Search all sheets',
    'Ej.: nombre de cliente, producto, ID...': 'E.g. customer name, product or ID…',
    'Combinar hojas en una sola vista': 'Combine sheets in one view',
    'Hojas a combinar': 'Sheets to combine',
    'Elige al menos 2 hojas para combinar.': 'Choose at least two sheets to combine.',
    '🔗 Combinar estas hojas': '🔗 Combine these sheets',
    'Comparar 2 hojas': 'Compare two sheets',
    'Hoja A': 'Sheet A',
    'Hoja B': 'Sheet B',
    '⚖️ Comparar estas 2 hojas': '⚖️ Compare these sheets',
    'No se pudo preparar la comparación con esas 2 hojas.': "Couldn't prepare a comparison for these sheets.",
    'Herramienta': 'Tool',
    'El archivo trae **{n}** hojas con datos.': 'The file contains **{n}** sheets with data.',
    '<b>Recomendado: {herramienta}.</b> {razon}': '<b>Recommended: {herramienta}.</b> {razon}',
    'Escribe algo para buscarlo en las {n} hojas a la vez.': 'Enter something to search all {n} sheets at once.',
    '«{consulta}» no aparece en ninguna de las {n} hojas con datos.': (
        "“{consulta}” wasn't found in any of the {n} sheets with data."
    ),
    '{n} fila(s) coinciden, repartidas en {hojas} de {total} hoja(s).': (
        '{n} matching row(s) across {hojas} of {total} sheet(s).'
    ),
    '📄 {hoja} · {n} coincidencia(s)': '📄 {hoja} · {n} match(es)',
    'Listo — se creó la hoja **\'{hoja}\'**. Selecciónala en "Hoja activa" (barra lateral) para verla '
    'con KPIs, gráficos y filtros, igual que cualquier otra hoja.': (
        "Created the sheet **'{hoja}'**. Select it in “Active sheet” in the sidebar to see its KPIs, "
        'charts and filters.'
    ),
    '🔎 Buscar en todas': '🔎 Search all sheets',
    '🔗 Combinar hojas': '🔗 Combine sheets',
    '⚖️ Comparar 2 hojas': '⚖️ Compare two sheets',
    'Apila las hojas elegidas en una hoja nueva y la analiza desde cero — queda disponible en "Hoja '
    'activa" (barra lateral), con sus propios KPIs, gráficos y filtros, igual que cualquier otra hoja.'
    ' Las columnas que se reconocen como equivalentes entre hojas (misma fecha, categoría o métrica, '
    'aunque el nombre varíe) quedan unificadas; el resto conserva su nombre original.': (
        'Stack the selected sheets into a new sheet with its own KPIs, charts and filters. Find it under '
        'Active sheet in the sidebar. Equivalent date, category or metric columns are combined. Other '
        'columns keep their original names.'
    ),
    'Solo hay una hoja con datos utilizables; todavía no hay nada que combinar o comparar.': (
        'Only one sheet has usable data, so there is nothing to combine or compare yet.'
    ),
    'Tus {n} hojas comparten al menos {compartidos} campo(s) con el mismo significado (misma fecha, '
    'categoría o métrica, aunque el nombre de columna varíe) — se pueden combinar en una sola vista '
    'con todas las herramientas del panel.': (
        'Your {n} sheets share at least {compartidos} equivalent fields (dates, categories or metrics), so'
        ' you can combine them in one view with all the panel tools.'
    ),
    'Tus {n} hojas no comparten suficientes columnas parecidas como para combinarlas con confianza — '
    'puede que traigan información distinta entre sí. Mejor empieza por el buscador para encontrar '
    'algo específico en cualquiera de ellas.': (
        "Your {n} sheets don't share enough similar columns to combine confidently. Start with Search to "
        'find a specific item across the sheets.'
    ),
    'Nombres de columnas normalizados.': 'Column names standardized.',
    '{n} columna(s) con números escritos como texto ($, puntos de miles, decimales con coma, %, '
    'negativos entre paréntesis) leídas como número: {columnas}.': (
        '{n} column(s) with numbers stored as text (currency symbols, thousands separators, decimal '
        'commas, percentages or parentheses for negatives) read as numeric: {columnas}.'
    ),
    '{n} valores unificados por escribirse distinto (mayúsculas/espacios/tildes) siendo el mismo dato,'
    ' en: {columnas}.': (
        '{n} spelling variants (case, spaces or accents) consolidated in: {columnas}.'
    ),
    '{n} valores numéricos faltantes convertidos a 0 para los cálculos.': (
        '{n} missing numeric values replaced with zero for calculations.'
    ),
    '{n} celda(s) sin dato en el informe se dejaron vacías: un mes sin reportar no se cuenta como '
    'cero.': (
        '{n} blank report cell(s) kept empty. An unreported month does not count as zero.'
    ),
    '{n} columna(s) sin decimales tipadas como número entero: {columnas}.': (
        '{n} column(s) with whole numbers converted to integers: {columnas}.'
    ),
    '{n} filas duplicadas detectadas; no se eliminaron automáticamente.': (
        '{n} duplicate rows detected and kept for review.'
    ),
    '{columnas} y {n} más': '{columnas} and {n} more',
    '{columnas} no trae dato en {mes}: se deja sin reportar (no en cero), así que el panel compara '
    'contra el último mes que sí lo tiene.': (
        '{columnas} has no data for {mes}. It remains unreported, so comparisons use the last month with '
        'data.'
    ),
    '{columnas} no traen dato en {mes}: se deja sin reportar (no en cero), así que el panel compara '
    'contra el último mes que sí lo tiene.': (
        '{columnas} have no data for {mes}. They remain unreported, so comparisons use the last month with'
        ' data.'
    ),
    '{n} columna(s) de fecha con zona horaria convertidas a hora de Colombia (UTC-5): {columnas}.': (
        '{n} date column(s) with time zones converted to Colombia time (UTC−5): {columnas}.'
    ),
    '{n} columnas de mes ({columnas}{mas}) convertidas en filas: la tabla queda con una columna '
    '«{eje}» y una columna «{medida}», como una tabla normal.': (
        '{n} month columns ({columnas}{mas}) converted to rows, with one column for “{eje}” and one for '
        '“{medida}”.'
    ),
    'encabezado de {n} filas': '{n}-row header',
    '{n} fila(s) de subtotal/total': '{n} subtotal or total row(s)',
    '{n} columnas con nombre de periodo ({muestra}…)': '{n} period columns ({muestra}…)',
    '{n} fila(s) de título (texto repetido en toda la fila, sin relación con los datos) descartada(s) '
    'del encabezado.': (
        '{n} title row(s) removed from the header (the same text repeated across the row).'
    ),
    'Encabezado de {n} filas combinadas en una sola (filas {desde} a {hasta} del Excel).': (
        '{n} header rows combined into one (Excel rows {desde} to {hasta}).'
    ),
    '{n} fila(s) de subtotal/total general excluida(s) automáticamente (no son un registro, son un '
    'agregado).': (
        '{n} subtotal or grand total row(s) excluded automatically because they aggregate records.'
    ),
    '{n} celda(s) de categoría heredadas de la fila de arriba (típico de tablas dinámicas), rellenadas'
    ' en: {columnas}.': (
        '{n} category cell(s) filled from the preceding row (a common pivot-table layout) in: {columnas}.'
    ),
    '{n} columna(s) de total ({columnas}) excluida(s): repiten la suma de su propia fila.': (
        '{n} total column(s) ({columnas}) excluded because they repeat their row totals.'
    ),
    'etiquetas heredadas de la fila de arriba en: {columnas}': (
        'labels inherited from the row above in: {columnas}'
    ),
    'Se leyó como tabla dinámica por: {lista}.': 'Read as a pivot table because it has: {lista}.',
    'Revisa el archivo: el panel espera una tabla con UNA fila de encabezados (el nombre de cada '
    'columna) y los datos debajo, una fila por registro. Una tabla dinámica de Excel también sirve, '
    'con sus meses en columnas y sus subtotales. Lo que no se puede leer es una hoja sin tabla (solo '
    'texto, solo imágenes o un PDF renombrado).': (
        'Check that the file has a table with one header row and one row per record. Excel pivot tables '
        'with month columns and subtotals also work. Sheets with only text or images and renamed PDFs '
        'cannot be read as tables.'
    ),
    'Este archivo no trae ninguna tabla con celdas: lo que tiene son imágenes pegadas. Sus cifras se '
    'pueden leer en «🖼️ Imágenes del archivo», más abajo en esta pestaña.': (
        'This file has pasted images and no tables. Read the figures in “🖼️ File images” further down this'
        ' view.'
    ),
    '{n} celda(s) combinada(s) del Excel rellenadas con su valor real.': (
        '{n} merged Excel cell(s) filled with their original values.'
    ),
    'No se pudo leer el CSV. {ayuda} (detalle: {error})': "Couldn't read the CSV. {ayuda} (details: {error})",
    'No se pudo abrir el archivo como Excel: puede estar dañado o tener una extensión que no '
    'corresponde a su contenido. {ayuda} (detalle: {error})': (
        "Couldn't open the file as Excel. It might be damaged or have a mismatched extension. {ayuda} "
        '(details: {error})'
    ),
    '«{tabla}» de la hoja «{hoja}» es idéntica a «{otra}»: se muestra una sola vez.': (
        '“{tabla}” in sheet “{hoja}” is identical to “{otra}”. It is shown once.'
    ),
    'Datos leídos del gráfico «{titulo}» de la hoja «{hoja}»: Excel guarda una copia de los números de'
    ' cada gráfico.': (
        "Data read from chart “{titulo}” in sheet “{hoja}”. Excel stores a copy of each chart's figures."
    ),
    'Formato no soportado: «{archivo}». Se pueden analizar archivos .xlsx, .xlsm, .xls, .xlsb y .csv.': (
        'Unsupported format: “{archivo}”. Supported formats are .xlsx, .xlsm, .xls, .xlsb and .csv.'
    ),
    'Se abrió el archivo, pero no se reconoció ninguna tabla en {hojas}{mas}: hay contenido, pero no '
    'con forma de tabla. {ayuda}': (
        'The file opened, but no table could be recognized in {hojas}{mas}. The content is not in table '
        'form. {ayuda}'
    ),
    'El archivo no tiene datos que leer. {ayuda}': 'The file has no readable data. {ayuda}',
    'Sin tabla reconocible: {hojas}{mas}. Tienen contenido, pero no con forma de tabla (texto suelto o'
    ' muy pocas celdas), así que quedaron fuera del análisis. El resto del archivo sí se leyó.': (
        'No recognizable table in {hojas}{mas}. These sheets contain loose text or too few cells and were '
        'excluded. The rest of the file was read.'
    ),
    '{n} hoja(s) de este archivo están ocultas en Excel ({hojas}{mas}): suelen ser hojas de trabajo, '
    'así que no se muestran. Actívalas en «Ver también las hojas ocultas», en el menú lateral.': (
        '{n} sheet(s) are hidden in Excel ({hojas}{mas}) and are usually working sheets. Use “Also show '
        'hidden sheets” in the sidebar to show them.'
    ),
    'y otras': "and others",
    'De la hoja «{hoja}» se dejó fuera lo que Excel tiene oculto ({partes}): es el andamiaje del '
    'tablero (rótulos de la tabla dinámica, grupos que ya no se reportan), no datos.': (
        'Hidden Excel items in “{hoja}” ({partes}) were excluded. They support the pivot layout or refer '
        'to groups no longer reported.'
    ),
    '{filas} y {columnas}': '{filas} and {columnas}',
    '{n} fila(s)': '{n} row(s)',
    '{n} columna(s)': '{n} column(s)',
    'El archivo no dice de qué año son los meses: se tomó {anio}, el más reciente en que ya pasaron '
    'todos. Si es otro, agrega una columna «Año» o ponlo en el nombre del archivo o de la hoja.': (
        'The file does not identify the year of its month columns. The most recent year in which all of '
        'them had passed was {anio}. For a different year, add a year column or use the year in the file '
        'or sheet name.'
    ),
    '«{porcentaje}» equivale a «{medida}» ÷ «{meta}»: se toma «{medida_2}» como la métrica principal y'
    ' «{meta_2}» como su meta.': (
        '“{porcentaje}” equals “{medida}” divided by “{meta}”. “{medida_2}” is the main metric and '
        '“{meta_2}” its goal.'
    ),
    '«{medida}» trae su propia meta («{meta}»): se toma como métrica principal, para que el panel '
    'compare contra la meta y no por volumen.': (
        '“{medida}” has its own goal (“{meta}”), so it is the main metric and can be assessed against that'
        ' goal.'
    ),
    'trae meses escritos («enero», «feb»…): con el nombre «Mes» se lee como periodo': (
        'it contains month names (such as “enero” or “feb”). Naming it “Mes” lets the panel read it as a '
        'period'
    ),
    'el {parte} de sus valores son fechas (p. ej. «{ejemplo}»); el resto (celdas como «N/A» o '
    '«pendiente») quedaría vacío': (
        '{parte} of its values are dates (e.g. “{ejemplo}”). Any other values, such as “N/A” or '
        '“pendiente”, would be blank'
    ),
    'el encabezado «{columna}» no dice nada; por sus valores es {papel}': (
        'the “{columna}” header has no meaning. Its values suggest {papel}'
    ),
    'el encabezado «{columna}» no dice qué es: ponle un nombre': (
        'the “{columna}” header does not identify its contents. Give it a name'
    ),
    '{n} palabra(s) mal escrita(s) corregida(s) en {celdas} celdas.': (
        '{n} misspelling(s) fixed in {celdas} cells.'
    ),
    '«{columna}» no se pudo leer como fecha.': 'Could not read “{columna}” as dates.',
    '{n} fila(s) repetida(s) quitada(s).': '{n} duplicate row(s) removed.',
    'trae años (p. ej. «{anio}»); con el nombre «Año» se juntan con los meses': (
        'it contains years (e.g. “{anio}”). Naming it “Año” lets the panel pair them with months'
    ),
    'parece mal escrito: {cambios}': 'looks misspelled: {cambios}',
    '«{columna}» leída como fecha ({n} celda(s) que no eran fecha quedaron vacías).': (
        '“{columna}” read as dates ({n} non-date cell(s) left blank).'
    ),
    '«{columna}» leída como fecha.': '“{columna}” read as dates.',
    'Columnas ordenadas (fechas, datos, cifras) y filas por «{columna}».': (
        'Columns sorted (dates, data, metrics) and rows sorted by “{columna}”.'
    ),
    'Columnas ordenadas (fechas, datos, cifras).': 'Columns sorted (dates, data, metrics).',
    'Dos columnas quedarían con el mismo nombre: {columnas}.': (
        'Two columns would have the same name: {columnas}.'
    ),
    'Columnas renombradas: {columnas}.': 'Columns renamed: {columnas}.',
    'Ordenado y corregido: {hecho}': 'Tidied and fixed: {hecho}',
    'No encontré nada que corregir: nombres, fechas y valores se leen bien.': (
        'No corrections found. Names, dates and values read correctly.'
    ),
    'Tus datos · ordenar y corregir': 'Your data · tidy & fix',
    'Reviso nombres de columnas, fechas que no se leían, palabras mal escritas, filas repetidas y el '
    'orden. Nada cambia hasta que lo apruebes.': (
        'Review column names, unrecognized dates, spelling, duplicate rows and sort order. Changes require'
        ' your approval.'
    ),
    'Nombres de columna': 'Column names',
    'con un nombre mejor sugerido': 'with suggested names',
    'columnas que no se leían como fecha': 'columns not read as dates',
    'Palabras mal escritas': 'Misspelled values',
    'Listo. {cambios} Todo el panel ya usa el archivo corregido.': (
        'Done. {cambios} The corrected file is now in use across the panel.'
    ),
    'Nombres de columnas': 'Column names',
    'El nombre es lo primero que mira el panel: «Fceha» o «Unnamed: 3» no se reconocen. Puedes cambiar'
    ' cualquier nombre, no solo los sugeridos.': (
        "The panel looks at column names first. Names like “Fceha” or “Unnamed: 3” aren't recognized. You "
        'can edit any name.'
    ),
    'Fechas que no estaba leyendo': 'Unrecognized dates',
    'Sin una fecha el panel no muestra tendencias, comparaciones ni proyección.': (
        'The panel needs a date to show trends, comparisons or forecasts.'
    ),
    'No encontré ninguna columna con fechas. Si alguna lo es, cámbiale el nombre arriba a «Fecha» (o '
    'márcala como «Fecha» en «🔎 Columnas»).': (
        'No date column was found. If one contains dates, rename it to “Fecha” above or set its role to '
        'Date in Columns.'
    ),
    'Cada variante rara se cuenta como otro municipio, cliente o vendedor y parte las cifras. Las '
    'marcadas son casos claros; revisa las demás. Puedes cambiar a qué se corrige.': (
        'A spelling variant can split figures across separate locations, customers or sales reps. Clear '
        'matches are selected. Review the rest and edit any correction.'
    ),
    'Exactamente iguales en todas las columnas. A veces son reales (dos ventas iguales el mismo día); '
    'si el archivo no tiene una columna que las distinga, revisa antes de quitarlas.': (
        'Every column matches. Some rows may be valid, such as two identical sales on the same day. Review'
        ' them before removing them.'
    ),
    '🧹 Aplicar cambios': '🧹 Apply changes',
    'Corrigiendo y volviendo a leer el archivo…': 'Applying corrections and rereading the file…',
    'Las correcciones valen mientras este archivo siga abierto. Para conservarlas, descarga el archivo'
    ' corregido.': (
        'Corrections apply while the file is open. Download the corrected file to keep them.'
    ),
    '#### ⬇️ El archivo ordenado': '#### ⬇️ Tidied file',
    '📦 Preparar Excel': '📦 Prepare Excel',
    '⬇️ Descargar Excel ordenado': '⬇️ Download tidied Excel',
    'La hoja tal como la está usando el panel: con las correcciones aplicadas y sin filtros.': (
        'The sheet used by the panel, with corrections applied and filters cleared.'
    ),
    'Quitar las {n} filas que son copia exacta de otra': 'Remove the {n} exact duplicate rows',
    '🧹 Aplicar {n} cambio(s)': '🧹 Apply {n} change(s)',
    '{filas} filas · {columnas} columnas': '{filas} rows · {columnas} columns',
    'Encontré **{n}** cosa para corregir antes de concluir.': '**{n}** item to fix before drawing conclusions.',
    'Encontré **{n}** cosas para corregir antes de concluir.': '**{n}** items to fix before drawing conclusions.',
    'Nombre nuevo': 'New name',
    'Leer como fecha': 'Read as date',
    'Corregir': 'Correct',
    'Escrito así': 'Original spelling',
    'Filas': 'Rows',
    'Pasa a ser': 'Change to',
    'Ordenar columnas (fechas, luego datos, al final cifras) y filas por «{primera}» y «{segunda}»': (
        'Sort columns (dates, data, metrics) and rows by “{primera}” and “{segunda}”'
    ),
    'Ordenar columnas (fechas, luego datos, al final cifras) y filas por «{columna}»': (
        'Sort columns (dates, data, metrics) and rows by “{columna}”'
    ),
    'Ordenar columnas (fechas, luego datos, al final cifras)': 'Sort columns (dates, data, metrics)',
    'son los números de un gráfico del archivo: repiten datos de otra hoja': (
        'chart figures that repeat data from another sheet'
    ),
    'es una hoja oculta en Excel (suelen ser hojas de trabajo)': 'a hidden Excel sheet, usually a working sheet',
    'no trae datos': 'contains no data',
    'el archivo o la hoja se llama de metas o presupuesto': 'the file or sheet name indicates goals or a budget',
    ' (y su meta)': ' (with its goal)',
    'el periodo está en el nombre': 'the name identifies the period',
    'los meses vienen en columnas': 'months are in columns',
    'trae datos descriptivos (sin cifras que sumar)': 'contains descriptive data with no figures to add',
    'no trae cifras ni una columna que sirva para cruzar': 'contains no figures or usable join key',
    'es la única cifra': 'it is the only metric',
    'no se pudo saber por el nombre ni por la escala: se tomó la cifra principal (cámbialo si no es)': (
        'the name and scale were inconclusive, so the main metric was selected. Change it if needed'
    ),
    'la meta está a la escala de la cantidad de registros (altas, visitas…): se cuentan filas': (
        'the goal is on the scale of a record count (sign-ups, visits, etc.), so rows are counted'
    ),
    'total (sin desglose)': 'total (no breakdown)',
    'Ninguno de los archivos trae cifras que analizar (ventas, cantidades, valores…): solo hay '
    'listados. Sube también el archivo con los resultados.': (
        'The files contain lists and no figures such as sales or quantities. Upload the file with actual '
        'results as well.'
    ),
    'la tabla más grande con cifras (no había otra de resultados)': (
        'the largest table with figures, as there was no other results table'
    ),
    'Lo real sumado al grano de la meta (cada fila: quién y mes), con su meta al lado.': (
        "Actuals aggregated at the goal's level (one row per owner and month), alongside the goal."
    ),
    'trae {columnas} y ningún resultado': 'contains {columnas} and no actuals',
    'fecha en «{columna}»': 'date in “{columna}”',
    'trae cifras{meta} ({cifras}) y {tiempo}': 'contains figures{meta} ({cifras}) and {tiempo}',
    'cada fila es un registro con fecha («{columna}»): se cuentan (altas, visitas, pedidos…)': (
        'one dated record per row (“{columna}”), so rows are counted (sign-ups, visits, orders, etc.)'
    ),
    'una fila por «{columna}» con sus datos': 'one row per “{columna}” with its details',
    'trae cifras ({columnas}), sin fecha ni periodo': 'contains figures ({columnas}) without a date or period',
    'es un resumen de «{tabla}»: suma lo mismo con {filas} filas contra {total}; sumarla otra vez '
    'duplicaría': (
        'a summary of “{tabla}” with the same total in {filas} rows versus {total}. Adding it would double'
        ' count'
    ),
    '{n} tablas de «{nombre}» se pusieron una debajo de la otra ({tablas}): son la misma tabla en '
    'pedazos.': (
        '{n} tables from “{nombre}” were stacked ({tablas}). They are parts of the same table.'
    ),
    '{periodo} venía repetido en «{primera}» y en «{segunda}» (los mismos datos): se tomó una sola '
    'vez, de «{elegida}» ({filas} filas), para no contarlo doble.': (
        '{periodo} had identical data in “{primera}” and “{segunda}”. Using only “{elegida}” ({filas} '
        'rows) avoids double counting.'
    ),
    '{periodo} viene en {n} archivos con datos distintos ({archivos}): se suman.': (
        '{periodo} appears in {n} files with different data ({archivos}). Those values are added.'
    ),
    '«{tabla}» no trae cifras: cada fila es un registro, así que se agregó «{columna}» = 1 por fila '
    'para contarlas.': (
        '“{tabla}” has no figures. Each row is a record, so “{columna}” was set to 1 for each row.'
    ),
    '«{maestro}» se cruzó por «{columna}» = «{llave}»: el {parte} % de las filas encontró su dato': (
        '“{maestro}” was joined on “{columna}” = “{llave}”. {parte}% of rows matched'
    ),
    ' y se agregaron {columnas}': ' and added {columnas}',
    '{n} valor(es) de «{columna}» no están en «{maestro}» ({filas} filas, el {parte} %): {ejemplos}. '
    'Quedan como «{marca}».': (
        '{n} value(s) in “{columna}” are missing from “{maestro}” ({filas} rows, {parte}%): {ejemplos}. '
        'Marked as “{marca}”.'
    ),
    'En «{maestro}», {n} «{llave}» aparecen más de una vez con datos distintos: se tomó el valor más '
    'frecuente de cada uno.': (
        'In “{maestro}”, {n} values of “{llave}” occur with differing data. The most frequent value was '
        'used for each.'
    ),
    '«{tabla}» no se pudo cruzar: ninguna de sus columnas comparte valores con la base (se revisó por '
    'código, cédula y nombre). Queda como hoja aparte.': (
        '“{tabla}” could not be joined. No columns share codes, IDs or names with the base, so it stays in'
        ' a separate sheet.'
    ),
    'por el nombre («{meta}» ↔ «{metrica}»)': 'by name (“{meta}” ↔ “{metrica}”)',
    'por la escala: la meta y «{metrica}» tienen el mismo tamaño': (
        'by scale: the goal and “{metrica}” are of similar size'
    ),
    '«{tabla}» no dice de qué mes es la meta: se tomó como la del último mes con datos ({mes}). Si es '
    'de otro mes, ponlo en el nombre del archivo.': (
        '“{tabla}” does not identify the goal month. The last month with data ({mes}) was used. For '
        'another month, put it in the filename.'
    ),
    'En «{tabla}», {n} metas se repiten para el mismo {columna} y mes: se sumaron.': (
        'In “{tabla}”, {n} goals share the same {columna} and month. They were added.'
    ),
    'por {columnas}': 'by {columnas}',
    'Meta «{meta}» de «{tabla}»: {grano} y por mes; mide «{metrica}» ({razon}).': (
        'Goal “{meta}” from “{tabla}”: {grano} and by month, measuring “{metrica}” ({razon}).'
    ),
    'En «{tabla}», {columna} no se encontró en la base: la meta se usa sin ese desglose.': (
        'In “{tabla}”, {columna} was missing from the base. The goal is used without that breakdown.'
    ),
    '{n} «{columna}» tienen resultado pero no meta ({parte} % de lo real): {ejemplos}.': (
        '{n} “{columna}” values have actuals with no goal ({parte}% of actuals): {ejemplos}.'
    ),
    '{n} «{columna}» tienen meta y ningún resultado (quedan en cero): {ejemplos}.': (
        '{n} “{columna}” values have goals and no actuals (shown as zero): {ejemplos}.'
    ),
    '«{tabla}» trae {columnas} con el mismo nombre que otra tabla de la base: se deja aparte '
    '(«{origen} · {otra}») para no sumarlas como si fueran lo mismo.': (
        '“{tabla}” contains {columnas} with the same name as another base table. It stays separate '
        '(“{origen} · {otra}”) to avoid adding unlike figures.'
    ),
    '«{tabla}» se juntó con «{base}» en la misma base (comparten la fecha y {columnas}); la columna '
    '«{origen}» dice de cuál viene cada fila.': (
        '“{tabla}” was merged into “{base}” because they share the date and {columnas}. “{origen}” records'
        ' the source of each row.'
    ),
    '«{tabla}» no comparte fecha ni columnas con «{base}»: queda en una hoja aparte.': (
        '“{tabla}” shares no date or columns with “{base}” and remains in a separate sheet.'
    ),
    'Base armada con {n} archivo(s): {archivos}.': 'Base built from {n} file(s): {archivos}.',
    'Tabla que no se juntó con la base: {tabla}.': 'Table kept separate from the base: {tabla}.',
    'Maestro «{tabla}», tal como vino.': 'Master “{tabla}” as uploaded.',
    'Esta vista aparece cuando se suben varios archivos a la vez en «📤 Cargar Excel / CSV».': (
        'This view appears after uploading several files at once under “📤 Upload Excel / CSV”.'
    ),
    'Tus datos · de dónde salen': 'Your data · sources',
    'Leídos, ordenados, limpiados y cruzados en una sola base. Revisa abajo lo que se entendió y '
    'corrígelo si hace falta.': (
        'Files were cleaned and joined into one base. Review what was detected and correct it below if '
        'needed.'
    ),
    'Archivos': 'Files',
    'Filas en la base': 'Rows in base',
    'la tabla que analiza el panel': 'the table used for analysis',
    'Cruces': 'Joins',
    'maestros unidos por sus valores': 'master tables matched by values',
    'cruzadas a su grano': 'matched at their own level',
    'Detalle técnico': 'Technical details',
    'Qué es cada archivo': 'File roles',
    'Cambia «Qué es» si algo se entendió mal y vuelve a armar la base.': (
        'Change the role if needed, then rebuild the base.'
    ),
    'Las metas': 'Goals',
    'Qué cifra mide cada meta y por quién se fijó.': 'The metric and owner for each goal.',
    '🔄 Volver a armar la base con estos cambios': '🔄 Rebuild the base with these changes',
    'Cómo se cruzó': 'How tables were joined',
    'Por los valores, no por el nombre de la columna: un código como número y como texto con ceros es '
    'el mismo.': (
        'Joins use values regardless of the column name. A numeric code matches the same text code with '
        'leading zeros.'
    ),
    'Lo que se hizo y lo que hay que revisar': 'Changes and items to review',
    '⬇️ La base unida': '⬇️ Merged base',
    'Preparar la base unida (Excel)': 'Prepare merged base (Excel)',
    '⬇️ Descargar la base unida': '⬇️ Download merged base',
    'La base consolidada, las metas contra lo real, los maestros y cómo se armó.': (
        'The merged base, goals vs actuals, master tables and how they were joined.'
    ),
    '«{archivo}» no se pudo leer y quedó fuera: {error}': (
        '“{archivo}” could not be read and was skipped: {error}'
    ),
    ' {n} aviso(s) para revisar.': ' {n} notice(s) to review.',
    '{n} hojas usadas': '{n} sheets used',
    'No se pudo volver a armar la base: {error}': "Couldn't rebuild the base: {error}",
    'Ver los {n} valores de «{columna}» que no están en el maestro': (
        'See the {n} values in “{columna}” missing from the master table'
    ),
    'Limpieza de cada archivo ({n} arreglos)': 'File cleanup ({n} changes)',
    'Se usaron {n} de {total} tablas. La base unida es la hoja «{base}» del selector de la barra '
    'lateral; «Metas vs real» trae cada meta con lo real al lado.': (
        'Used {n} of {total} tables. The merged base is “{base}” in the sidebar. “Metas vs real” pairs '
        'each goal with its actual.'
    ),
    'No se pudo leer ninguno de los archivos: {errores}': 'None of the files could be read: {errores}',
    '**{archivos}** archivos unidos en una base de **{filas}** filas.': (
        '**{archivos}** files merged into **{filas}** rows.'
    ),
    '**{archivos}** archivos unidos en una base de **{filas}** filas, con {n} meta cruzada.': (
        '**{archivos}** files merged into **{filas}** rows, with {n} goal matched.'
    ),
    '**{archivos}** archivos unidos en una base de **{filas}** filas, con {n} metas cruzadas.': (
        '**{archivos}** files merged into **{filas}** rows, with {n} goals matched.'
    ),
    'Qué es': 'Role',
    'Archivo / hoja': 'File / sheet',
    'Periodo (del nombre)': 'Period (from name)',
    '**{serie}** de «{tabla}» · por {quien} y mes': '**{serie}** from “{tabla}” · by {quien} and month',
    '<b>{maestro}</b> · por «{columna}» = «{llave}»': '<b>{maestro}</b> · on “{columna}” = “{llave}”',
    '{parte} de las filas encontró su dato': '{parte} of rows matched',
    'trae {columnas}': 'adds {columnas}',
    '{n} filas sin cruce': '{n} unmatched rows',
    '📊 Resultados (movimientos)': '📊 Results (transactions)',
    '🎯 Metas / presupuesto': '🎯 Goals / budget',
    '📇 Maestro (estructura, catálogo)': '📇 Master (structure, catalog)',
    '📄 Hoja aparte': '📄 Separate sheet',
    '🚫 No usar': '🚫 Do not use',
    'Porcentaje: los valores venían escritos con «%».': 'Percentage: the values were written with “%”.',
    'Dinero: los valores venían escritos con signo de moneda.': (
        'Money: the values were written with a currency symbol.'
    ),
    '{n} de {total} valores son nombres de persona (p. ej. «{ejemplo}»)': (
        '{n} of {total} values are personal names (e.g. “{ejemplo}”)'
    ),
    '{n} de {total} valores son {tipo} de Colombia (p. ej. «{ejemplo}»)': (
        '{n} of {total} values are Colombian {tipo} (e.g. “{ejemplo}”)'
    ),
    'los valores son fechas de Excel guardadas como número (p. ej. «{ejemplo}»)': (
        'the values are Excel serial dates (e.g. “{ejemplo}”)'
    ),
    'Fecha: {motivo}.': 'Date: {motivo}.',
    'Código: cada valor corresponde siempre al mismo «{columna}» y al revés, así que no se suma.': (
        'Code: each value maps to the same “{columna}” and vice versa, so it is not added.'
    ),
    'Persona: {motivo}.': 'Person: {motivo}.',
    'Lugar: {motivo}.': 'Location: {motivo}.',
    'municipios': 'municipalities',
    'departamentos': 'departments',
    'los valores son periodos AAAAMM (p. ej. «{ejemplo}»)': 'the values are YYYYMM periods (e.g. “{ejemplo}”)',
    ' y {n} título(s) de bloque («{titulos}»)': ' and {n} block title row(s) (“{titulos}”)',
    '{n} fila(s) que repetían el encabezado a mitad de la tabla{bloques} quitada(s): no son registros.': (
        '{n} repeated header row(s) removed from inside the table{bloques}. These are not records.'
    ),
    '{n} nota(s) al pie quitada(s) («{notas}»): no son registros.': (
        '{n} footnote row(s) removed (“{notas}”). These are not records.'
    ),
    '«{columna}» separaba en filas lo que se compara entre sí ({tipos}): la tabla se giró a una fila '
    'por combinación y una columna por cada cruce, que es como la lee la tabla dinámica del archivo. '
    '{antes} filas → {despues}.': (
        '“{columna}” held comparable figures in separate rows ({tipos}). The table was pivoted to one row '
        "per combination with a column for each intersection, like the file's pivot table. {antes} rows → "
        '{despues}.'
    ),
    '{n} columna(s) del cruce quedaron sin ninguna cifra y se omitieron ({columnas}{mas}).': (
        '{n} columns with no data were omitted ({columnas}{mas}).'
    ),
    '{nombre} · {columna}: se leyó {valor} con poca seguridad': (
        '{nombre} · {columna}: low confidence in value {valor}'
    ),
    '{nombre} · {columna}: no se pudo leer con seguridad (el lector vio «{texto}»); la celda quedó '
    'vacía, escríbela mirando la imagen': (
        '{nombre} · {columna}: uncertain reading (“{texto}”). The cell was left blank. Enter its value '
        'from the image.'
    ),
    'Se leyeron {filas} filas × {meses} meses.': 'Read {filas} rows × {meses} months.',
    '{n} celda(s) quedaron vacías: compáralas con la imagen (pueden estar vacías en el original).': (
        '{n} cell(s) are blank. Check them against the image.'
    ),
    '{n} nombre(s) sin espacios: no coinciden con ningún nombre del libro; corrígelos a mano si hace '
    'falta.': (
        "{n} name(s) have no spaces and don't match names in the workbook. Correct them if needed."
    ),
    '{n} valor(es) fuera de rango para un porcentaje: revisa {fila} · {columna}.': (
        '{n} percentage value(s) out of range. Review {fila} · {columna}.'
    ),
    '{fila} · {mes}: {valor} es muy distinto a sus otros meses (mediana {mediana}); compáralo con la '
    'imagen': (
        '{fila} · {mes}: {valor} differs sharply from other months (median {mediana}). Check the image.'
    ),
    '{fila}: el promedio de sus meses ({promedio}) no cuadra con su Total escrito ({total}); revisa '
    'sus celdas': (
        '{fila}: the mean across months ({promedio}) differs from the written total ({total}). Review the '
        'cells.'
    ),
    '{texto} en {mes}: no se pudo saber de qué serie es': '{texto} in {mes}: the series could not be identified',
    'Se leyeron {series} serie(s) × {meses} meses.': 'Read {series} series × {meses} months.',
    '{serie}: faltan {n} de {total} valores; puede que no se haya reconocido bien el color de su '
    'línea. Complétalos mirando la imagen o vuelve a leerla.': (
        '{serie}: {n} of {total} values are missing. The line color may have been misread. Fill the gaps '
        'from the image or read it again.'
    ),
    '{n} punto(s) sin valor: suelen ser etiquetas encimadas donde las líneas se cruzan; compáralos con'
    ' la imagen.': (
        '{n} point(s) have no value, often because labels overlap where lines cross. Check the image.'
    ),
    '{n} mes(es) del eje no se leyeron y se dedujeron por el espaciado.': (
        '{n} month(s) on the axis were inferred from the spacing.'
    ),
    'Se leyeron {n} textos, pero no tienen forma de tabla con meses ni de gráfico con valores '
    'escritos. Una imagen sin cifras visibles no se puede convertir en datos.': (
        "Read {n} text items, but they don't form a month table or a chart with written values. The image "
        'needs visible figures to produce data.'
    ),
    'El lector de imágenes no está instalado en este equipo. Instálalo con `pip install '
    'rapidocr_onnxruntime` y vuelve a abrir el panel.': (
        'The image reader is missing on this computer. Run `pip install rapidocr_onnxruntime` and reopen '
        'the panel.'
    ),
    'Las imágenes se leen **en este equipo** con RapidOCR: no se envían a ningún servicio externo. '
    'Cada tabla leída se revisa antes de sumarse al panel.': (
        'RapidOCR reads images **on this computer**. Review each extracted table before adding it to the '
        'panel.'
    ),
    ' · todas en el panel': ' · all in the panel',
    '🔍 Leer esta imagen': '🔍 Read this image',
    'una tabla': 'a table',
    'un gráfico de líneas': 'a line chart',
    'Revisa la tabla contra la imagen de arriba. Puedes corregir cualquier celda antes de usarla.': (
        'Check the table against the image above. You can correct any cell before using it.'
    ),
    'Nombre de la tabla en el panel': 'Table name in the panel',
    '¿Qué miden las cifras?': 'What do the figures measure?',
    'Por ejemplo «Cumplimiento %». Es el nombre de la columna de valores.': (
        'For example, “Attainment %”. This will be the name of the values column.'
    ),
    'Revisé los valores marcados y corregí lo que hacía falta': (
        'I reviewed the flagged values and corrected them as needed'
    ),
    '✅ Usar esta tabla en el panel': '✅ Use this table in the panel',
    'Primero revisa los valores marcados arriba.': 'Review the flagged values above first.',
    '↺ Volver a leer': '↺ Read again',
    'Leyendo «{seccion}» en este equipo…': 'Reading “{seccion}” on this computer…',
    'No se pudo leer la imagen: {tipo}: {error}': "Couldn't read the image: {tipo}: {error}",
    'Leída de la imagen «{imagen}» (hoja «{hoja}») con OCR local (RapidOCR), sin enviarla a ningún '
    'servicio, y revisada antes de usarse. No viene de celdas del Excel: si una cifra no cuadra, '
    'compárala con la imagen original.': (
        'Read from image “{imagen}” (sheet “{hoja}”) with local OCR (RapidOCR) and reviewed before use. '
        'Compare any unexpected figures with the original image.'
    ),
    '{seccion} · leída de imagen': '{seccion} · read from image',
    '🖼️ Imágenes del archivo · {n}': '🖼️ File images · {n}',
    ' · {n} sin usar': ' · {n} unused',
    '🔍 Leer las {n} imágenes': '🔍 Read all {n} images',
    '**{seccion}** · hoja «{hoja}»{otras}': '**{seccion}** · sheet “{hoja}”{otras}',
    'Ya está en el panel como «{hoja}»: elígela en «Hoja activa».': (
        'Available in the panel as “{hoja}”. Select it under Active sheet.'
    ),
    'Se reconoció **{tipo}**. ': 'Detected **{tipo}**. ',
    '**{n} valor(es) para revisar contra la imagen antes de usar la tabla:**\n\n': (
        "**{n} value(s) to check against the image before using the table:**\n\n"
    ),
    '\n- … y {n} más': "\n- … and {n} more",
    '· también en {hojas}': "· also in {hojas}",
    '- … y {n} más': '- … and {n} more',
    '⬇️ Descargar historial consolidado': '⬇️ Download consolidated history',
    'Guarda este archivo. La próxima vez que subas un Excel nuevo, súbelo junto con este consolidado '
    'para seguir acumulando el historial — sin él, la herramienta no recuerda lo que ya se procesó.': (
        'Save this file. Upload it alongside the next Excel file to retain the records already processed.'
    ),
    '↑ creciente': '↑ Rising',
    '↓ decreciente': '↓ Falling',
    '→ estable': '→ Stable',
    'baja — pocos puntos o comportamiento irregular': 'low · few points or irregular pattern',
    'No se detectaron personas identificables en los archivos procesados.': (
        'No identifiable people were found in the processed files.'
    ),
    'Busca y selecciona un funcionario': 'Find and select an employee',
    'No se encontró información para esta persona.': 'No information was found for this person.',
    'Proyectar desempeño hasta': 'Forecast performance through',
    '🗂️ Ver todos los registros originales de esta persona': '🗂️ View all original records for this person',
    'No se detectó ninguna columna de supervisor en los archivos procesados.': (
        'No supervisor column was found in the processed files.'
    ),
    'Busca y selecciona un supervisor': 'Find and select a supervisor',
    'No se encontraron funcionarios a cargo de este supervisor.': 'No employees were found for this supervisor.',
    'Selecciona a quién revisar': 'Select a person to review',
    'Proyectar hasta': 'Forecast through',
    'Sube uno o más Excel en la sección "📍 Análisis de seguimiento" de la barra lateral para empezar.': (
        'Upload one or more Excel files under “📍 Tracking analysis” in the sidebar to get started.'
    ),
    '👤 Empleado': '👤 Employee',
    '🧑\u200d💼 Supervisor': '🧑\u200d💼 Supervisor',
    '{n} persona(s) se identificaron solo por nombre (sin ID en ningún archivo) — el cruce entre '
    'archivos para ellas es menos confiable. Revísalas si algo se ve raro.': (
        '{n} person(s) were matched by name only because no ID was available. Review any unexpected '
        'matches.'
    ),
    'Cruce por ID · alta confianza': 'ID match · high confidence',
    'Cruce por nombre · revisar': 'Name match · review',
    '{metrica} · último valor': '{metrica} · latest value',
    '{metrica} · promedio': '{metrica} · average',
    'Proyección a {fecha}': 'Forecast for {fecha}',
    '{tendencia} · confianza {confianza}': '{tendencia} · {confianza} confidence',
    'Insuficientes datos ({n} punto, se necesitan al menos 3)': 'Too little data ({n} point, at least 3 needed)',
    'Insuficientes datos ({n} puntos, se necesitan al menos 3)': (
        'Too little data ({n} points, at least 3 needed)'
    ),
    'Se necesita historial en más de un periodo': 'History from more than one period is needed',
    'ID: {id} · Supervisor: {supervisor} · Fuentes: {fuentes}': (
        'ID: {id} · Supervisor: {supervisor} · Sources: {fuentes}'
    ),
    'No detectado': 'Not detected',
    'COBERTURA': 'COVERAGE',
    'Puestos, puntos de venta y ubicaciones': 'Roles, outlets and locations',
    'Indicadores y proyección': 'Metrics and forecast',
    'CONTEXTO': 'CONTEXT',
    'Otros datos encontrados': 'Other information found',
    'EQUIPO': 'TEAM',
    'Perfil de un funcionario del equipo': 'Team member profile',
    '{supervisor} · {n} funcionario a cargo': '{supervisor} · {n} direct report',
    '{supervisor} · {n} funcionarios a cargo': '{supervisor} · {n} direct reports',
    'Valores encontrados': 'Values found',
    'Aparece en': 'Appears in',
    'Confianza del cruce': 'Match confidence',
    'Funcionarios detectados': 'Employees identified',
    'Archivos combinados': 'Files combined',
    '{tabla}: {nota}': '{tabla}: {nota}',
    '{frase}{extra}.': '{frase}{extra}.',
    '📈 Movimientos / resultados': '📈 Transactions / actuals',
    '📄 Movimientos, en hoja aparte': '📄 Transactions, separate sheet',
    'En la hoja «{hoja}», {nombres} es una imagen pegada: una imagen no trae celdas con números. Si '
    'muestra cifras escritas (una tabla o un gráfico con sus valores), se puede leer en «🖼️ Imágenes '
    'del archivo», más abajo en esta pestaña.': (
        'In sheet “{hoja}”, {nombres} is a pasted image without numeric cells. Read any visible figures '
        'under “🖼️ File images” further down this view.'
    ),
    'En la hoja «{hoja}», {nombres} son imágenes pegadas: una imagen no trae celdas con números. Si '
    'muestra cifras escritas (una tabla o un gráfico con sus valores), se puede leer en «🖼️ Imágenes '
    'del archivo», más abajo en esta pestaña.': (
        'In sheet “{hoja}”, {nombres} are pasted images without numeric cells. Read any visible figures '
        'under “🖼️ File images” further down this view.'
    ),
    'La hoja «{hoja}» tiene {n} imagen pegada. Una imagen no trae números, así que no se puede '
    'analizar: si es un gráfico, incluye también su tabla de datos o pégalo como gráfico de Excel.': (
        'Sheet “{hoja}” contains {n} pasted image without numeric cells. For a chart, include its data '
        'table or paste it as an Excel chart.'
    ),
    'La hoja «{hoja}» tiene {n} imágenes pegadas. Una imagen no trae números, así que no se puede '
    'analizar: si es un gráfico, incluye también su tabla de datos o pégalo como gráfico de Excel.': (
        'Sheet “{hoja}” contains {n} pasted images without numeric cells. For charts, include their data '
        'tables or paste them as Excel charts.'
    ),
    'Municipio': 'Municipality',
    'Documento': 'ID document',
    'Código': 'Code',
    'elegida a mano': 'selected manually',
    'elegido a mano': 'selected manually',
    '🖼️ Imágenes del archivo · {n} · {pendientes} sin usar': '🖼️ File images · {n} · {pendientes} unused',
    '🖼️ Imágenes del archivo · {n} · todas en el panel': '🖼️ File images · {n} · all in the panel',
    'Consolidado · {fuentes}': 'Merged base · {fuentes}',
    'Metas contra lo real': 'Goals vs actuals',
    'Hoja «{hoja}» leída como informe: «{tabla}» sale de {n} tabla(s) de la hoja, convertidas a una fila por {dimension} y mes.': 'Sheet “{hoja}” was read as a report. “{tabla}” uses {n} table(s) converted to one row per {dimension} and month.',
    '{n} fila(s) de Total excluida(s): son un agregado, no un registro.': '{n} total row(s) excluded because they aggregate records.',
    'Tabla resumen de «{tabla}» ({columnas}): una fila por {dimension}.': 'Summary table for “{tabla}” ({columnas}): one row per {dimension}.',
    'Hoja «{hoja}»: «{tabla}» es una tabla normal dentro del informe ({n} registros); se lee tal cual.': 'Sheet “{hoja}”: “{tabla}” is a regular table inside the report ({n} records). It was read as-is.',
    ', agrupadas en {grupos}': ', grouped into {grupos}',
    'Hoja «{hoja}» leída como tablero: «{tabla}» es el bloque de la fila {fila} ({filas} filas por {dimension}, {columnas} columnas{grupo}).': 'Sheet “{hoja}” was read as a dashboard. “{tabla}” starts at row {fila} ({filas} rows by {dimension}, {columnas} columns{grupo}).',
    'El gráfico no muestra el año: los meses quedan sin año.': 'The chart does not show the year. Its month labels were kept without a year.',
    'Se necesitan al menos dos archivos para comparar.': 'Select at least two files to compare.',
    "Archivo": "File",
    "Hoja activa": "Active sheet",
    "Nivel": "Level",
    "Caso": "Case",
    "Brecha": "Gap",
    "Por semana": "Per week",
    " · también en {hojas}": " · also in {hojas}",
    "En sentido contrario, **{nombre}** ({valor}) amortiguó la caída.":
    "**{nombre}** ({valor}) offset part of the decline.",
    "En sentido contrario, **{nombre}** ({valor}) frenó la subida.":
    "**{nombre}** ({valor}) slowed the increase.",
    " y crece {parte}":
    " and is up {parte}",
    " y cae {parte}":
    " and is down {parte}",
    "todos sus valores son fechas (p. ej. «{ejemplo}»)":
    "all its values are dates (e.g. “{ejemplo}”)",
    "La imagen no tiene texto legible.":
    "The image has no readable text.",
    "Evolución de {metrica} por {periodo}":
    "{metrica} over time, by {periodo}",
    "Comparación de {metrica} por periodo":
    "{metrica} compared by period",
    "Volumen de {metrica} a través del tiempo":
    "{metrica} volume over time",
    "Comparación por {dimension}":
    "Comparison by {dimension}",
    "Dos periodos en una misma barra · {metrica}":
    "Two periods in one bar · {metrica}",
    "Participación por {dimension}":
    "Share by {dimension}",
    "Cómo se reparten los valores de {metrica}":
    "How {metrica} values are distributed",
    "Distribución de {metrica}":
    "{metrica} distribution",
    "Relación entre dos indicadores":
    "Relationship between two metrics",
    "Lectura visual de los datos":
    "Visual view of the data",
    "categoría":
    "category",
    # El último mes sin cerrar (core/mes_sin_cerrar.py)
    '{mes} no está sumado: parece una proyección y no un cierre.':
    '{mes} is not added up: it looks like a projection, not a close.',
    '{mes} no está sumado: se marcó como un mes sin cerrar.':
    '{mes} is not added up: it was marked as a month that has not closed.',
    'Trae {real} de una meta de {meta} ({parte}).':
    'It shows {real} against a goal of {meta} ({parte}).',
    'Trae {real} de {metrica}.':
    'It shows {real} of {metrica}.',
    'Suma {desde}':
    'Adds up {desde}',
    'Suma de {desde} a {hasta}':
    'Adds up {desde} to {hasta}',
    'Estás contando {mes}, que parece una proyección':
    'You are counting {mes}, which looks like a projection',
    'Sus cifras traen decimales y las de los demás meses son enteras. Si no ha cerrado, los acumulados y el cumplimiento no van a cuadrar con un informe que llegue hasta el mes anterior.':
    'Its figures have decimals and every other month has whole numbers. If it has not closed, the year-to-date figures and goal attainment will not match a report that stops at the previous month.',
    'Sus cifras traen decimales y las de los demás meses son enteras.':
    'Its figures have decimals and every other month has whole numbers.',
    '{mes} parece una proyección, no un cierre':
    '{mes} looks like a projection, not a close',
    '{mes} está marcado como un mes sin cerrar':
    '{mes} is marked as a month that has not closed',
    'Por eso el panel y los informes suman hasta {hasta}.':
    'So the dashboard and the reports add up to {hasta}.',
    'Ya cerró: contarlo':
    'It closed: count it',
    'Dejarlo por fuera':
    'Leave it out',
    '📆 ¿Ya cerró {mes}?':
    '📆 Has {mes} closed?',
    'Es el último mes del archivo. Si es una proyección o va a medias, déjalo por fuera: los acumulados, el cumplimiento y los informes llegan hasta el mes anterior.':
    'It is the last month in the file. If it is a projection or still in progress, leave it out: year-to-date figures, goal attainment and reports stop at the previous month.',
    'Sí, ya cerró: contarlo':
    'Yes, it closed: count it',
    'No, dejarlo por fuera':
    'No, leave it out',
    'sin {mes}: no ha cerrado':
    'without {mes}: not closed yet',
    'Mes sin sumar':
    'Month not added up',
}
