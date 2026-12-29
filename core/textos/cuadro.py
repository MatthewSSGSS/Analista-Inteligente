"""Textos de cuadro."""

TEXTOS = {
    " registros": " records",
    " (lo normal hoy: {esperado})": " (expected by today: {esperado})",
    "Dentro de la meta":
    "Within goal",
    "Cerca de la meta":
    "Near goal",
    "Por encima de la meta":
    "Above goal",
    "Cumple la meta":
    "Meets goal",
    "Por debajo de la meta":
    "Below goal",
    "En el promedio":
    "At the average",
    "Por encima del promedio":
    "Above average",
    "Por debajo del promedio":
    "Below average",
    "Ojo: no todos tienen el mismo volumen de registros (de {minimo} a {maximo}). El total también "
    "refleja cuánto atiende cada uno; mira el promedio por registro del cuadro antes de concluir quién "
    "lo hace mejor. Con una columna de meta la comparación sería directa.":
    "Record counts range from {minimo} to {maximo}. Totals reflect differences in volume, so check the "
    "average per record before ranking performance. A goal column would allow a direct comparison.",
    "de menor a mayor":
    "ascending",
    "de mayor a menor":
    "descending",
    "{elegidos} valores de «{dimension}» elegidos por ti, de {total} que hay en los datos.":
    "You selected {elegidos} of the {total} values in «{dimension}».",
    "Los {total} valores de «{dimension}» que hay en los datos.":
    "All {total} values in «{dimension}».",
    "cumplimiento de meta":
    "goal attainment",
    "Los {cantidad} con mejor {medida} de los {total} valores de «{dimension}». Cambia la lista de "
    "arriba para comparar a otros.":
    "The top {cantidad} by {medida} of {total} values in «{dimension}». Change the list above to compare"
    " others.",
    "Cuántos registros (filas) tiene cada uno. El archivo no tiene una columna numérica que sumar, así "
    "que se compara la cantidad.":
    "Number of records (rows) for each. The file has no numeric column to sum, so the comparison uses "
    "counts.",
    "{metrica} sumada: el total de todos los registros de cada uno.":
    "Sum of {metrica} across each group's records.",
    "{metrica} promediada: el valor medio de los registros de cada uno. Se promedia y no se suma porque "
    "sumar un porcentaje, un precio o una calificación no da una cifra real.":
    "Average {metrica} across each group's records. Adding percentages, prices or ratings would give a "
    "misleading total.",
    "Contra la meta de cada uno ({origen}). Cumplimiento = resultado ÷ meta, en los meses que tienen "
    "meta. El orden va por cumplimiento {orden}, y la línea punteada del gráfico marca el 100%.":
    "Against each group's goal ({origen}). Attainment is actual divided by goal over months with goals. "
    "Results are sorted by attainment, {orden}. The dotted line marks 100%.",
    " Como referencia, los {total} valores de «{dimension}» juntos van al {cumplimiento} de su meta.":
    " Across all {total} values in «{dimension}», the group is at {cumplimiento} of its goal.",
    "Contra el promedio de los {total} valores de «{dimension}» —todos, no solo los elegidos—: "
    "{promedio}. El orden va por resultado {orden}, y la línea punteada del gráfico es ese promedio. El "
    "archivo no trae una columna de meta.":
    "Compared with the average of all {total} values in «{dimension}»: {promedio}. Results are sorted by"
    " actual, {orden}. The dotted line marks the average. The file has no goal column.",
    " En {metrica} menos es mejor, por eso el orden va al revés.":
    " Lower {metrica} is better, so results are sorted in reverse order.",
    "Del {desde} al {hasta} (columna «{columna}»), todo junto.":
    "From {desde} to {hasta} (column «{columna}»), combined.",
    " La variación compara {actual} contra {anterior}.":
    " Change compares {actual} with {anterior}.",
    "El archivo no tiene fechas: se compara todo lo que hay en la hoja, sin separar por periodo.":
    "The file has no dates. The comparison covers the full sheet.",
    "🟢 hasta el 100% de la meta · 🟡 entre 100% y 110% · 🔴 más de 110%.":
    "🟢 up to 100% of goal · 🟡 100% to 110% · 🔴 above 110%.",
    "🟢 cumple (100% o más) · 🟡 cerca ({cerca} a 99%) · 🔴 por debajo (menos de {limite}).":
    "🟢 meets goal (100% or more) · 🟡 near goal ({cerca} to 99%) · 🔴 below goal (under {limite}).",
    "🟢 más de {margen} por {bueno} del promedio · 🟡 a menos de {margen2} del promedio · 🔴 más de "
    "{margen3} por {malo} del promedio.":
    "🟢 more than {margen} {bueno} average · 🟡 within {margen2} of average · 🔴 more than {margen3} {malo}"
    " average.",
    "{usados} registros de los elegidos, de {visibles} visibles en la hoja.":
    "{usados} records for the selection out of {visibles} visible in the sheet.",
    " Filtros activos: ":
    " Active filters: ",
    " Sin filtros activos en el menú lateral.":
    " No active sidebar filters.",
    "A quiénes se compara":
    "Who is compared",
    "Qué se mide":
    "What is measured",
    "Contra qué":
    "Benchmark",
    "Cómo se lee el color":
    "What the colors mean",
    "Datos usados":
    "Data used",
    "{posicion}.º de {total}":
    "#{posicion} of {total}",
    "{cumplimiento}% de su meta ({real} de {meta}{extra})":
    "{cumplimiento}% of goal ({real} of {meta}{extra})",
    " entre los elegidos":
    " among those selected",
    "**{nombre}** va primero{entre} con {cifra}.":
    "**{nombre}** ranks first{entre} at {cifra}.",
    "**{nombre}** va último{entre} con {cifra}.":
    "**{nombre}** ranks last{entre} at {cifra}.",
    "Ninguno de los {total} está dentro de su meta.":
    "None of the {total} are within their goal.",
    "Los {total} están dentro de su meta.":
    "All {total} are within their goal.",
    "{cumplen} de {total} están dentro de su meta: {nombres}":
    "{cumplen} of {total} are within their goal: {nombres}",
    " y otros.":
    " and others.",
    "El grupo completo ({total}) va al {cumplimiento} de su meta.":
    "The full group ({total}) is at {cumplimiento} of goal.",
    "Entre el primero y el último hay {brecha} de diferencia; el promedio de los {total} (todos, no solo"
    " los elegidos) es {promedio}.":
    "The gap between first and last is {brecha}. The average across all {total} is {promedio}.",
    "por encima":
    "above",
    "por debajo":
    "below",
    "{cantidad} de {total} están {lado} del promedio del grupo en más de {margen}: {nombres}":
    "{cantidad} of {total} are {lado} the group average by more than {margen}: {nombres}",
    "el que más subió fue **{nombre}** ({cambio})":
    "**{nombre}** rose the most ({cambio})",
    "el que más bajó fue **{nombre}** ({cambio})":
    "**{nombre}** fell the most ({cambio})",
    "En {actual} frente a {anterior}, ":
    "In {actual} vs {anterior}, ",
    "Nadie se movió más de {margen} entre {anterior} y {actual}.":
    "Nobody moved more than {margen} between {anterior} and {actual}.",
    "**{nombre}** concentra el {parte} del total de los {total}.":
    "**{nombre}** accounts for {parte} of the total across all {total}.",
    "del archivo de metas":
    "from the goals file",
    "columna «{columna}»":
    "column «{columna}»",
    "resultado":
    "actuals",
    "encima":
    "above",
    "debajo":
    "below",
    "meta del archivo aparte":
    "goal from the separate file",
    "su meta («{meta}»)":
    "their own goal («{meta}»)",
    "el promedio de los {total} ({promedio}), no solo de los elegidos":
    "the average across all {total} ({promedio})",
    "<div class=\"chart-reading\"><b>Cómo se compara:</b> {metrica} de cada {dimension} contra "
    "{referencia}. Verde = por encima · amarillo = cerca (±{margen}) · rojo = por debajo.</div>":
    "How it compares: {metrica} for each {dimension} against {referencia}. Green = above · amber = close"
    " (±{margen}) · red = below.",
    "Ver la base completa de la comparación (periodo, datos usados, a quiénes)":
    "See the full comparison basis (period, data and selection)",
    "Comparar por":
    "Compare by",
    "La columna que nombra a quienes se comparan: vendedores, asesores, regiones, puntos…":
    "Column naming the groups to compare, such as sales reps, regions or outlets.",
    "Métrica":
    "Metric",
    "Seleccionar los {total}":
    "Select all {total}",
    "Solo los {cantidad} primeros":
    "First {cantidad} only",
    "Elementos a comparar · {total} disponibles":
    "Items to compare · {total} available",
    "Elige al menos dos…":
    "Choose at least two…",
    "Sin tope: puedes elegir a todos. La lista va ordenada de mejor a peor resultado. Elegir solo decide"
    " a quiénes se muestra: el promedio, la participación y la posición se calculan siempre con todos.":
    "Choose any number of items. They are sorted by performance. Averages, shares and ranks always use "
    "the full group.",
    " · {posicion}.º de {total}":
    " · #{posicion} of {total}",
    "{cumplimiento} de su meta · {real} de {meta}":
    "{cumplimiento} of goal · {real} of {meta}",
    "{real} · sin meta en el archivo":
    "{real} · no goal in the file",
    "de cumplimiento: {primero} contra {ultimo}":
    "attainment: {primero} vs {ultimo}",
    " · el grupo completo ({total}) va al {cumplimiento}":
    " · the full group ({total}) is at {cumplimiento}",
    "Dentro de su meta":
    "Within goal",
    "con 100% o más{grupo}":
    "at 100% or more{grupo}",
    "{real} · {cambio} {lado} el promedio":
    "{real} · {cambio} {lado} average",
    " · último = {parte} del 1.º":
    " · last is {parte} of first",
    "En o sobre el promedio":
    "At or above average",
    "En o bajo el promedio":
    "At or below average",
    "promedio de los {total} (todos): {promedio} (margen ±{margen})":
    "average across all {total}: {promedio} (±{margen})",
    "Va primero":
    "Ranks first",
    "Va último":
    "Ranks last",
    "{cambio} · el que más subió: {nombre} {mejor}":
    "{cambio} · biggest rise: {nombre} {mejor}",
    "Distancia primero–último":
    "Gap from first to last",
    "Posición":
    "Rank",
    "Por registro":
    "Per record",
    "Vs. promedio de los {total}":
    "Vs average across all {total}",
    "Variación {mes}":
    "Change {mes}",
    "100% de la meta":
    "100% of goal",
    "promedio de los {total}":
    "average across all {total}",
    "de menor a mayor (aquí menos es mejor)":
    "ascending (lower is better)",
    "Cumplimiento de meta ({metrica} ÷ {meta})":
    "Goal attainment ({metrica} ÷ {meta})",
    "Cómo va cada uno · {dimension}":
    "How each one is doing · {dimension}",
    "{medida}, {orden} · {cantidad} de {total}{periodo}":
    "{medida}, {orden} · {cantidad} of {total}{periodo}",
    " de los {total}":
    " across all {total}",
    "**{cumplen} de {total}** van dentro de su meta; **{primero}** lidera con {mayor} y **{ultimo}** va "
    "en {menor}.":
    "**{cumplen} of {total}** are within goal. **{primero}** leads at {mayor}, and **{ultimo}** is at "
    "{menor}.",
    "el grupo":
    "the group",
    "El grupo completo ({total}) va al **{cumplimiento}** de su meta.":
    "The full group ({total}) is at **{cumplimiento}** of goal.",
    ", {cambio} sobre el promedio{grupo}":
    ", {cambio} above average{grupo}",
    "**{primero}** va primero con {mayor}{lado}; **{ultimo}** va último con {menor}.":
    "**{primero}** ranks first at {mayor}{lado}. **{ultimo}** ranks last at {menor}.",
    "El promedio de los {total} (todos, no solo los elegidos) es **{promedio}**.":
    "The average across all {total} is **{promedio}**.",
    "Acompañar a {nombre}":
    "Support {nombre}",
    "Va en {cumplimiento} de su meta; le faltan {falta}.":
    "At {cumplimiento} of goal with {falta} to go.",
    "Va {cambio} bajo el promedio{grupo}.":
    "At {cambio} below average{grupo}.",
    "Copiar lo que hace {nombre}":
    "Learn from {nombre}",
    "Es la referencia del grupo: llevar su práctica a los de abajo.":
    "Share this group's approach with those behind.",
    "sin meta":
    "no goal",
    " · {cambio} vs. prom.":
    " · {cambio} vs avg.",
    "meta 100%":
    "100% goal",
    "promedio de los {total} (todos): {promedio}":
    "average across all {total}: {promedio}",
    "Promedio de los {total}":
    "Average across all {total}",
    "Resultado":
    "Actual",
    "⚙️ Elegir a quiénes y cómo comparar":
    "⚙️ Choose who and how to compare",
    "Este archivo no tiene una columna con nombres o categorías para comparar entre sí.":
    "This file has no names or categories to compare.",
    "Elige al menos dos elementos para armar el cuadro.":
    "Select at least two items to compare.",
    "Con la selección y los filtros actuales no quedan al menos dos elementos con datos para comparar.":
    "The selection and filters leave fewer than two items with data to compare.",
    "Cómo va cada uno · por {dimension}":
    "How each one is doing · by {dimension}",
    " · la raya es el {marca}":
    " · line: {marca}",
    "a quién mirar primero":
    "who to look at first",
    "cantidad de registros":
    "record count",
    "{metrica} total (suma)":
    "total {metrica} (sum)",
    "{metrica} promedio":
    "average {metrica}",
    "Cumplimiento = {metrica} ÷ {meta}, {orden} · línea punteada = 100% de la meta{periodo}":
    "Attainment = {metrica} ÷ {meta}, {orden} · dotted line = 100% of goal{periodo}",
    "{medida} por {dimension}, {orden} · línea punteada = promedio de los {total}, no solo de los "
    "elegidos ({promedio}){periodo}":
    "{medida} by {dimension}, {orden} · dotted line = average across all {total} ({promedio}){periodo}",
    "COMPARACIÓN":
    "COMPARISON",
    "{cantidad} de {total}":
    "{cantidad} of {total}",
    " · en verde el primero, en rojo el último y en gris el resto (pasa el cursor o toca una línea para "
    "verlos)":
    " · green is first, red is last, gray is the rest (hover or tap a line for details)",
    " · una línea por cada {dimension} elegido":
    " · one line per selected {dimension}",
    "Evolución mes a mes":
    "Month-by-month trend",
    "{metrica} {medida} por mes{resaltado} · discontinua = promedio de los {total}":
    "{medida} {metrica} by month{resaltado} · dashed line: average across all {total}",
    "TENDENCIA":
    "TREND",
    "{cantidad} meses":
    "{cantidad} months",
    "Resultado frente a meta":
    "Actual vs goal",
    "Barra de color = {metrica} logrado · barra gris = {meta} (lo que se esperaba)":
    "Colored bar = actual {metrica} · gray bar = {meta} (expected)",
    "META":
    "GOAL",
    "Resultado vs. meta":
    "Actual vs goal",
    "📋 El cuadro completo, en tabla":
    "📋 Full comparison table",
    "Puesto entre los {total} valores de la columna, no solo entre los elegidos":
    "Rank among all {total} values in the column",
    ", por cumplimiento de meta.":
    ", by goal attainment.",
    "Cuántos registros tiene cada uno.":
    "How many records each has.",
    "Cuántas filas del archivo tiene cada uno.":
    "Number of rows in the file for each.",
    "{metrica} dividido entre sus registros: descuenta el tamaño de la cartera.":
    "{metrica} divided by record count to account for differences in volume.",
    "Diferencia contra el promedio de los {total} —todos, no solo los elegidos— ({promedio}).":
    "Difference from the average across all {total} ({promedio}).",
    "Veredicto según la meta o el promedio; ver «Cómo se lee el color» arriba.":
    "Assessment against the goal or average. See “What the colors mean” above.",
    "Cambio de {actual} contra {anterior}.":
    "Change from {anterior} to {actual}.",
    "{metrica} ÷ meta × 100. 100% = cumplió exactamente lo esperado.":
    "{metrica} ÷ goal × 100. 100% means the goal was met exactly.",
    "Qué parte del total de los {total} aporta cada uno.":
    "Share of the total across all {total}.",
    "⬇️ Descargar cuadro (CSV)":
    "⬇️ Download comparison (CSV)",
    "Lectura":
    "Notes",
    "El último mes parece incompleto, así que la variación compara los dos meses anteriores.":
    "The last month appears incomplete. Change compares the two prior months.",
    "Base de la comparación":
    "Comparison basis",
    "Más cayó":
    "Largest decline",
    "Menos creció":
    "Slowest growth",
    "{cambio} sobre el promedio":
    "{cambio} above average",
    "{cambio} bajo el promedio":
    "{cambio} below average",
    "{etiqueta} total":
    "total {etiqueta}",
    "{etiqueta} promedio":
    "average {etiqueta}",
    "{etiqueta} sumada de todos sus registros.":
    "Sum of {etiqueta} across all their records.",
    "{etiqueta} promedio de todos sus registros.":
    "Average {etiqueta} across all their records.",
    "Suma de la columna «{meta}» de cada uno.":
    "Sum of the «{meta}» column for each.",
    "Promedio de la columna «{meta}» de cada uno.":
    "Average of the «{meta}» column for each.",
    "{cantidad} · {estado}":
    "{cantidad} · {estado}",
    "archivo de metas":
    "goals file",
    "Quien mejor va es **{mejor}**: {cumple} de su meta ({real} de {meta}). **{mayor}** vende más "
    "({volumen}), pero va en el **{logro}** de la suya ({objetivo}){referencia}.":
    "**{mejor}** leads at {cumple} of goal ({real} of {meta}). **{mayor}** sells more ({volumen}), but "
    "is at **{logro}** of goal ({objetivo}){referencia}.",
    "su mes anterior":
    "their prior month",
    "Sin meta, la vara es su propia historia: quien mejor va es **{mejor}** ({cambio} frente a "
    "{periodo}). **{mayor}** vende más ({real}), pero va {variacion}.":
    "Without a goal, each is measured against its history: **{mejor}** leads ({cambio} vs {periodo}). "
    "**{mayor}** sells more ({real}), but is at {variacion}.",
    "«{columna}» se sumó fila a fila":
    "«{columna}» was summed row by row",
    "Posición (de {total})":
    "Rank (of {total})",
    "Vs. promedio":
    "Vs average",
    "{miles} registros":
    "{miles} records",
    "sumada":
    "total",
    "promediada":
    "average",
    "{cumplimiento} · {real} de {meta}":
    "{cumplimiento} · {real} of {meta}",
}
