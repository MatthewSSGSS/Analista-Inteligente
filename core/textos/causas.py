"""Textos de causas."""

TEXTOS = {
    "Ningún valor se sale de lo normal con los filtros actuales.":
    "No unusual values were found with the current filters.",
    "Se revisan los valores muy lejos del resto de su columna, los negativos donde no caben y las fechas"
    " imposibles.":
    "The check looks for values far outside the usual range, unexpected negatives, and impossible dates.",
    "Una anomalía no es un error por sí sola: puede ser una venta grande de verdad o un dato mal "
    "digitado.":
    "Unusual values can reflect a genuine large sale or a data entry error.",
    "Valores fuera de lo normal": "Unusual values",
    "en {columnas}": "in {columnas}",
    "Registros afectados": "Affected records",
    "casos": "cases",
    "Revisar los registros de {grupo}": "Review records for {grupo}",
    "Concentra {veces} veces más anomalías de lo que le toca por su tamaño: puede ser un problema de "
    "captura en ese punto.":
    "It has {veces} times the anomalies expected for its size, which may indicate a data entry issue.",
    "{cantidad} casos": "{cantidad} cases",
    "Las anomalías se reparten parecido a los registros: no apuntan a un lugar en particular.":
    "Anomalies are distributed about the same way as records, with no particular group standing out.",
    "Confirmar los valores negativos": "Check negative values",
    "{cantidad} montos negativos donde se esperan positivos: si son devoluciones, conviene separarlas; "
    "si no, son errores de digitación.":
    "{cantidad} amounts are negative where positives are expected. Separate any returns and correct data"
    " entry errors.",
    "Corregir las fechas imposibles": "Fix impossible dates",
    "{cantidad} fechas fuera de lo posible o vacías: en «🧹 Ordenar y corregir» se pueden arreglar.":
    "{cantidad} dates are impossible or blank. Fix them in “🧹 Tidy & fix”.",
    "Mirar los montos más extremos de {columna}": "Review the most extreme values in {columna}",
    "Si son reales (una venta grande), están bien, pero inflan los promedios: compara con la mediana. Si"
    " son errores, corrígelos antes de concluir.":
    "Genuine large sales can skew the mean, so compare with the median. Correct any errors before "
    "drawing conclusions.",
    "Fila {fila} del archivo": "File row {fila}",
    "Vacía": "Blank",
    " · lo normal: {rango}": " · usual range: {rango}",
    "**{valor}** en {columna}": "**{valor}** in {columna}",
    "Anomalías · valores fuera de lo normal": "Anomalies · unusual values",
    "fuera de lo normal": "unusual values",
    "Los casos más extremos": "Most extreme cases",
    "los más lejos de lo normal de su columna · con de quién son":
    "furthest outside their column's usual range · with owners",
    "En qué columnas": "Affected columns",
    "cuántos valores fuera de lo normal tiene cada una": "number of unusual values in each",
    "Tipos: {tipos}.": "Types: {tipos}.",
    "De quién son · por {dimension}": "Where they occur · by {dimension}",
    "en rojo, quien tiene más anomalías de las que le tocan por su tamaño":
    "red marks groups with more anomalies than their size would suggest",
    "📋 Todas las anomalías, en tabla": "📋 All anomalies",
    "⬇️ Descargar (CSV)": "⬇️ Download (CSV)",
    "Finanzas": "Finance",
    "Este archivo no trae cifras de plata (ingresos, costos o utilidad).":
    "This file has no financial metrics for revenue, cost, or profit.",
    "Abajo, cómo se reparte cada cifra numérica.": "See how each numeric metric is distributed below.",
    "de margen": "margin",
    "Finanzas · {mes}": "Finance · {mes}",
    "{metrica} mes a mes": "{metrica} by month",
    "el mes a medias va en punto hueco": "the month in progress is a hollow dot",
    "El margen mes a mes": "Margin by month",
    "utilidad sobre ingreso, cada mes": "profit as a share of revenue each month",
    "De cuántos depende el ingreso · {dimension}": "Revenue concentration · {dimension}",
    "los {cantidad} que movieron algo": "the {cantidad} with activity",
    "Cómo se reparten los montos": "How amounts are distributed",
    "📋 La estadística de cada cifra (media, mediana, cuartiles)":
    "📋 Statistics for each metric (mean, median, quartiles)",
    "Las cifras se reconocen por su papel (ingreso, costo, utilidad, cantidad): no se presupone que el "
    "archivo sea de ventas.":
    "Metrics are identified by their role: revenue, cost, profit, or quantity.",
    "No hay métricas numéricas para resumir.": "There are no numeric metrics to summarize.",
    "la columna «{columna}»": "the “{columna}” column",
    "todo el periodo": "full period",
    "sin mes anterior": "no previous month",
    "Utilidad · {mes}": "Profit · {mes}",
    "de {origen}": "from {origen}",
    "Margen": "Margin",
    "del mes": "for the month",
    "de todo el periodo": "for the full period",
    "Ticket por registro": "Revenue per record",
    "Precio por {unidad}": "Price per {unidad}",
    "Descuentos": "Discounts",
    "{valor} del ingreso": "{valor} of revenue",
    "El ingreso de {mes} es **{valor}**": "Revenue for {mes} is **{valor}**",
    ", con un margen de **{margen}**": ", with a margin of **{margen}**",
    " (igual que el mes anterior)": " (unchanged from the previous month)",
    "El archivo no trae costos ni utilidad: se lee lo que entra, pero no cuánto queda. Con una columna "
    "de costo, aquí aparece el margen de cada uno.":
    "The file has no cost or profit metric. Add a cost column to see margins alongside revenue.",
    "{mes} va a medias ({valor} hasta ahora): no entra en las comparaciones.":
    "{mes} is in progress ({valor} so far) and is excluded from the comparison.",
    "Los costos crecieron **{costo}** y los ingresos **{ingreso}**: el margen se está comiendo.":
    "Costs grew **{costo}** and revenue grew **{ingreso}**, putting pressure on margins.",
    "Revisar por qué {costo} crece más que {ingreso}": "Check why {costo} is growing faster than {ingreso}",
    "Costos {costo} contra ingresos {ingreso} en {mes}.": "Costs {costo} vs revenue {ingreso} in {mes}.",
    "El ticket bajó": "Revenue per record fell",
    "El mejor mes fue **{mes}** ({valor}); el promedio de los meses completos, {promedio}.":
    "The best month was **{mes}** ({valor}). The average for complete months was {promedio}.",
    "{ingreso} de ingreso · {utilidad} de utilidad": "{ingreso} revenue · {utilidad} profit",
    "El grupo completo ({cantidad}) deja un margen de **{margen}**.":
    "The full group ({cantidad}) earned a margin of **{margen}**.",
    "Revisar precios y costos en {grupo}": "Review prices and costs in {grupo}",
    "Dónde se gana y dónde se pierde · margen por {dimension}":
    "Where margins are strongest and weakest · by {dimension}",
    "Margen del grupo": "Group margin",
    "margen de {mes} · la raya es el del grupo completo · {grupo}":
    "{mes} margin · line marks the full group · {grupo}",
    "De dónde viene el ingreso · por {dimension}": "Where revenue comes from · by {dimension}",
    "{mes} · y cambio frente a {anterior}": "{mes} · change vs {anterior}",
    "Cuidar a los que sostienen el ingreso ({grupo})": "Protect the biggest sources of revenue ({grupo})",
    "**{metrica}**: la mitad de los registros está entre {minimo} y {maximo}; el típico, {mediana}.":
    "**{metrica}**: half the records fall between {minimo} and {maximo}, with a median of {mediana}.",
    "{metrica} · todo el periodo": "{metrica} · full period",
    "Promedio por mes": "Monthly average",
    "Mejor mes": "Best month",
    "El mejor mes fue **{mejor}** ({maximo}) y el más bajo **{peor}** ({minimo}).":
    "The best month was **{mejor}** ({maximo}) and the lowest was **{peor}** ({minimo}).",
    "Los últimos 3 meses promedian {promedio}, {cambio} frente a los 3 anteriores.":
    "The latest 3 months averaged {promedio}, {cambio} vs the previous 3.",
    "{mes} va a medias (punto hueco): no se compara contra un mes completo.":
    "{mes} is in progress (hollow dot) and compared separately from complete months.",
    "**{lider}** tiene el promedio más alto ({promedio}), entre {grupo}.":
    "**{lider}** has the highest average ({promedio}) across {grupo}.",
    "En {mes} el que más cayó fue **{lider}** ({cambio}).": "In {mes}, **{lider}** fell the most ({cambio}).",
    "El que más subió, **{lider}** ({cambio}).": "**{lider}** rose the most ({cambio}).",
    "todo el periodo · {grupo}": "full period · {grupo}",
    " · el cambio es de {mes}": " · change in {mes}",
    "**{lider}** pesa el {parte} del periodo.": "**{lider}** accounts for {parte} of the period's total.",
    "El 80 % sale de **{grupo}** de {total}.": "**{grupo}** out of {total} account for 80%.",
    "{cantidad} registros de {inicio} a {fin}; {metrica}: {valor}.":
    "{cantidad} records from {inicio} to {fin} · {metrica}: {valor}.",
    "{cantidad} registros; {metrica}: {valor}.": "{cantidad} records · {metrica}: {valor}.",
    "El archivo va de {inicio} a {fin} con {cantidad} registros. ":
    "The file spans {inicio} to {fin} and contains {cantidad} records. ",
    "{cantidad} registros sin fecha. ": "{cantidad} records have no date. ",
    "No hay una cifra que sumar: se cuentan registros.":
    "There is no numeric metric to sum, so the analysis counts records.",
    "Esta semana vs la anterior": "This week vs last week",
    "Últimos 7 días vs los 7 anteriores": "Last 7 days vs the previous 7",
    "Últimos 30 días vs los 30 anteriores": "Last 30 days vs the previous 30",
    "Este mes a la fecha vs el mismo tramo del mes anterior": "Month to date vs the same days last month",
    "Este trimestre a la fecha vs el mismo tramo del anterior":
    "Quarter to date vs the same days last quarter",
    "Año a la fecha vs el mismo tramo del año pasado": "Year to date vs the same days last year",
    "del {inicio} al {fin} de {mes} de {anio}": "{mes} {inicio}–{fin}, {anio}",
    "del {inicio} al {fin}": "{inicio} to {fin}",
    "Esta semana": "This week",
    "la anterior": "last week",
    "Los últimos 7 días": "The last 7 days",
    "los 7 anteriores": "the previous 7 days",
    "Los últimos 30 días": "The last 30 days",
    "los 30 anteriores": "the previous 30 days",
    "Este mes a la fecha": "This month to date",
    "el mismo tramo del mes anterior": "the same days last month",
    "Este trimestre a la fecha": "This quarter to date",
    "el mismo tramo del anterior": "the same days last quarter",
    "El año a la fecha": "Year to date",
    "el mismo tramo del año pasado": "the same days last year",
    "{periodo} van {valor}; no hay base para calcular la variación.":
    "{periodo}: {valor}. There is no baseline to calculate a change.",
    " (por {dimension})": " (by {dimension})",
    "Periodo actual: {actual}; referencia: {referencia}.":
    "Current period: {actual}. Baseline: {referencia}.",
    " Los periodos tienen distinta duración ({actual} frente a {referencia} días); compara también el "
    "promedio por día.":
    " The periods cover different numbers of days ({actual} vs {referencia}). Compare their daily "
    "averages too.",
    "Revisar {nombre}": "Review {nombre}",
    "Periodo actual": "Current period",
    "Referencia": "Baseline",
    "Actual por día": "Current per day",
    "Referencia por día": "Baseline per day",
    "Cambio por día": "Daily change",
    "Periodo elegido": "Selected period",
    "Elegir fechas": "Choose dates",
    "Referencia: desde y hasta": "Baseline: start and end",
    "Periodo actual: desde y hasta": "Current period: start and end",
    "referencia": "baseline",
    "No hay elementos con movimiento para mostrar.": "There are no changes to show.",
    "No hay fechas suficientes para comparar periodos.": "There are not enough dates to compare periods.",
    "No encontré una métrica para comparar.": "No metric is available for comparison.",
    "Los rangos elegidos no tienen datos en ambos periodos.":
    "Both selected periods need data for comparison.",
    "Comparación de periodos": "Period comparison",
    "Lo acumulado de cada periodo, día por día del periodo (día 1, 2, 3…).":
    "Running totals aligned by day of each period (day 1, 2, 3, etc.).",
    "El periodo actual tiene pocos días con datos (p. ej. un corte acumulado con una sola fecha): mira "
    "el total más que la forma de la curva.":
    "The current period has data for few days and may be a single cumulative upload. Focus on the total.",
    "Día a día": "Day by day",
    "cambio": "change",
    "Dentro de {dimension}: {partes}.": "Within {dimension}: {partes}.",
    "Dónde empezó el cambio": "Where the change started",
    "Nuevos y que no aparecieron": "New and missing",
    "Volumen: <b>{volumen}</b> · ticket: <b>{ticket}</b>. La suma es {total}.":
    "Volume: {volumen} · ticket: {ticket}. The two add up to {total}.",
    "Volumen o ticket": "Volume or ticket",
    "Detalle por dimensión": "Detail by dimension",
    "Tabla completa · {dimension}": "Full table · {dimension}",
    "Valor negativo": "Negative value",
    "Fecha sospechosa": "Suspicious date",
    "Outlier IQR": "IQR outlier",
    "**{n}** valores fuera de lo normal en {columnas}; la que más tiene es **{principal}** ({cantidad}).":
    "**{n}** unusual values across {columnas}. **{principal}** has the most ({cantidad}).",
    "Están en {cantidad} de los {total} registros ({parte}). ":
    "They affect {cantidad} out of {total} records ({parte}). ",
    "{parte} % de los {total}": "{parte}% of {total}",
    "{anomalias} de las anomalías · {registros} de los registros":
    "{anomalias} of anomalies · {registros} of records",
    "**{nombre}** tiene más anomalías: {cantidad} ({parte} del total).":
    "**{nombre}** has the most anomalies: {cantidad} ({parte} of the total).",
    "Pero lo que pesa es la proporción: **{nombre}** tiene el {anomalias} de las anomalías con solo el "
    "{registros} de los registros.":
    "**{nombre}** accounts for {anomalias} of anomalies with only {registros} of records.",
    "Revisar lo cargado el {fecha}": "Check the upload on {fecha}",
    "Ese día concentra **{cantidad}** de los {total} registros con anomalías ({parte}): suele ser una "
    "carga acumulada o duplicada, no ventas de un solo día.":
    "That day accounts for **{cantidad}** of the {total} records with anomalies ({parte}), which often "
    "points to a cumulative or duplicate upload.",
    "**{parte}** de los registros con anomalías son del {fecha}. ":
    "**{parte}** of records with anomalies are from {fecha}. ",
    "{cantidad} valores fuera de lo normal en {columnas}; la que más tiene es {principal} ({casos}).":
    "{cantidad} unusual values across {columnas}. {principal} has the most ({casos}).",
    "Por encima de lo normal": "Above the usual range",
    "Por debajo de lo normal": "Below the usual range",
    "fila": "Row",
    "columna": "Column",
    "tipo": "Type",
    "valor": "Value",
    "El periodo elegido": "The selected period",
    "el de referencia": "the baseline",
    "; lo que más empujó fue {nombre}{dimension} ({cambio})":
    "; {nombre}{dimension} was the biggest driver ({cambio})",
    "; lo que más hizo caer fue {nombre}{dimension} ({cambio})":
    "; {nombre}{dimension} drove the largest decline ({cambio})",
    "{periodo} van {valor}: {cambio} más que {referencia}{causa}.":
    "{periodo}: {valor}, up {cambio} from {referencia}{causa}.",
    "{periodo} van {valor}: {cambio} menos que {referencia}{causa}.":
    "{periodo}: {valor}, down {cambio} from {referencia}{causa}.",
    "Bajó {valor} frente a {referencia}: explica el {parte} de la caída.":
    "Down {valor} from {referencia}, accounting for {parte} of the decline.",
    "Bajó {valor} frente a {referencia}.": "Down {valor} from {referencia}.",
    "{numero} %": "{numero}%",
    "Elemento": "Item",
    "% del cambio": "% of change",
    "Nuevos:": "New:",
    "No aparecieron:": "Missing:",
    "ninguno": "none",
    "{puntos} pts vs {mes}": "{puntos} pts vs {mes}",
    "En {mes} entraron **{valor}**, {cambio} más que en {anterior}":
    "{mes} brought in **{valor}**, up {cambio} from {anterior}",
    "En {mes} entraron **{valor}**, {cambio} menos que en {anterior}":
    "{mes} brought in **{valor}**, down {cambio} from {anterior}",
    " ({puntos} pts más que el mes anterior)": " ({puntos} pts above the previous month)",
    " ({puntos} pts menos que el mes anterior)": " ({puntos} pts below the previous month)",
    "Cada registro dejó un {cambio} menos que el mes anterior: revisar descuentos, mezcla y precios.":
    "Revenue per record fell {cambio} from the previous month. Review discounts, mix and pricing.",
    "Se gana menos en {grupos}.": "Margins are lower in {grupos}.",
    "Su margen es {margen}, contra {grupo} del grupo; lo que deja bajo el promedio pesa el {parte} del "
    "ingreso.":
    "Their margin is {margen} vs {grupo} for the group. Below-average margins account for {parte} of "
    "revenue.",
    "**{lider}** aporta el {parte} de {mes}, entre {grupo}.":
    "**{lider}** accounts for {parte} in {mes} across {grupo}.",
    "El {quintil} de {grupo} ({top} de {total}) hace el **{parte}** del ingreso.":
    "The top {quintil} of {grupo} ({top} of {total}) account for **{parte}** of revenue.",
    "El {umbral} del ingreso sale de **{grupo}**; la mayor contribución es de {lider}, con el {parte}.":
    "{umbral} of revenue comes from **{grupo}**, led by {lider} at {parte}.",
    "Hacen el {parte} del total: perder uno pesa mucho.":
    "They account for {parte} of the total, so losing one would hurt.",
    " El promedio ({valor}) queda por encima: unos pocos montos muy altos lo arrastran.":
    " A few very large amounts pull the mean higher ({valor}).",
    " El promedio ({valor}) queda por debajo: unos pocos montos muy bajos lo arrastran.":
    " A few very small amounts pull the mean lower ({valor}).",
    "suma de {cantidad} registros": "sum of {cantidad} records",
    "promedio de {cantidad} registros": "average of {cantidad} records",
    "de {meses}": "across {meses}",
    "{n} mes completo": "{n} complete month",
    "{n} meses completos": "{n} complete months",
    "**{lider}** lleva el {parte} del periodo, entre {grupo}.":
    "**{lider}** accounts for {parte} of the total across {grupo}.",
    "El {quintil} de {grupo} ({top} de {total}) hace el **{parte}**.":
    "The top {quintil} of {grupo} ({top} of {total}) account for **{parte}**.",
    "{metrica} por cada 100 {grupo}": "{metrica} per 100 {grupo}",
    " (incluye {partes})": " (includes {partes})",
    "{cantidad} valor(es) mal escrito(s) en {columnas} ({ejemplos})":
    "{cantidad} misspelled values in {columnas} ({ejemplos})",
    "{cantidad} fila(s) repetida(s)": "{cantidad} duplicate rows",
    "Antes de leer: el archivo tiene errores que mueven las cifras": "Data errors are affecting the figures",
    "Corregirlos en «🧹 Ordenar y corregir» y volver a mirar el análisis.":
    "Fix them in “🧹 Tidy & fix”, then review the analysis again.",
    "no tiene registros": "has no records",
    "no registra {metrica}": "hasn't reported {metrica}",
    "{dimension}: {segmento} dejó de registrar": "{dimension}: {segmento} stopped reporting",
    "{dimension}: {segmento} cumple la meta gracias a {estrella}":
    "{dimension}: {segmento} meets the goal thanks to {estrella}",
    "{segmento} va al {cumplimiento} de su meta en los últimos 3 meses, pero {estrella} aporta el "
    "{parte}: sin esa persona estaría al {sin_estrella}, y {debajo} de sus {miembros} {grupo} están bajo"
    " la meta.":
    "{segmento} is at {cumplimiento} of goal over the last 3 months. {estrella} contributes {parte}, "
    "without whom it would reach {sin_estrella}. {debajo} of {miembros} {grupo} are below goal.",
    "Confirmar si es retiro, pausa o que dejó de reportar: las tres se atienden distinto.":
    "Confirm whether they left, paused, or stopped reporting. The response depends on the cause.",
    "Acompañar a los demás miembros del equipo y tener un plan si {estrella} falta.":
    "Support the rest of the team and plan for a potential absence by {estrella}.",
    "{segmento} va {cambio} frente al mismo mes del año pasado, cuando el total va {grupo}: lleva 3 "
    "meses por debajo del grupo":
    "{segmento} is {cambio} vs the same month last year, while the total is {grupo}: 3 months lagging "
    "the group",
    "{segmento} cambió {cambio} en los últimos 3 meses, frente a {grupo} del total":
    "{segmento} changed {cambio} over the past 3 months vs {grupo} overall",
    "{dimension}: {segmento} cae más que el resto": "{dimension}: {segmento} is falling faster than the rest",
    ". En esos 3 meses quedó {brecha} por debajo de lo que habría hecho al ritmo del grupo{detalle}.":
    ". Over those 3 months it fell {brecha} short of what it would have achieved at the group's "
    "pace{detalle}.",
    "Revisar qué cambió ahí (competencia, personal, cobertura) antes de que siga cayendo.":
    "Check what changed in competition, staffing, or coverage before the slide continues.",
    "{dimension}: {segmento} bajo la meta de forma sostenida": "{dimension}: {segmento} remains below goal",
    "{segmento} va al {cumplimiento} de su meta en los últimos 3 meses, frente al {grupo} del grupo. Le "
    "faltaron {faltante}{detalle}.":
    "{segmento} is at {cumplimiento} of goal over the last 3 months vs {grupo} for the group. It fell "
    "short by {faltante}{detalle}.",
    "Revisar con su responsable si la meta es alcanzable y qué necesita para cerrarla.":
    "Ask the owner whether the goal is achievable and what they need to close the gap.",
    "{dimension}: {segmento} con exceso de {metrica}": "{dimension}: {segmento} has too many {metrica}",
    "En {segmento} hay {tasa} {metrica} por cada 100, {veces} veces el {grupo} del grupo en los últimos "
    "3 meses ({exceso} de más){detalle}.":
    "{segmento} has {tasa} {metrica} per 100, {veces} times the group's rate of {grupo} over the last 3 "
    "months ({exceso} above expected){detalle}.",
    "Revisar la causa: suele anticipar pérdida de clientes o problemas de servicio.":
    "Investigate the cause. This can signal customer loss or service problems.",
    "En {segmento} ({base}) las {unidad} cambiaron {cambio} y el valor por unidad {precio}, frente a "
    "{grupo} del total: el volumen aportó {volumen} y el precio y la mezcla {mezcla}{detalle}.":
    "In {segmento} ({base}), {unidad} changed {cambio} and value per unit changed {precio}, vs {grupo} "
    "overall. Volume contributed {volumen}, while price and mix contributed {mezcla}{detalle}.",
    "Revisar precios, descuentos y qué producto se está vendiendo en ese segmento.":
    "Review prices, discounts, and the products sold in that segment.",
    "{segmento} va {cambio} frente al mismo mes del año pasado, cuando el total va {grupo}":
    "{segmento} is {cambio} vs the same month last year, while the total is {grupo}",
    "{segmento} creció {cambio} en los últimos 3 meses, frente a {grupo} del total":
    "{segmento} grew {cambio} over the last 3 months vs {grupo} overall",
    "{dimension}: {segmento} crece más que el resto":
    "{dimension}: {segmento} is growing faster than the rest",
    ": 3 meses seguidos por encima del grupo (+{brecha} sobre su ritmo){detalle}.":
    ": 3 months ahead of the group (+{brecha} above its pace){detalle}.",
    "Entender qué hace distinto y replicarlo en los demás.":
    "Find what they do differently and replicate it across the group.",
    "{dimension}: el negocio depende de pocos": "{dimension}: the business depends on a few",
    "{cantidad} de {total} ({parte}) hacen el 80% de {metrica} de los últimos 12 meses; el primero, "
    "{lider}, aporta el {parte_lider}.":
    "{cantidad} of {total} ({parte}) account for 80% of {metrica} over the last 12 months. {lider} "
    "contributes the most at {parte_lider}.",
    "Cuidar a los que sostienen el negocio y tener un plan si alguno falla.":
    "Look after those who support the business and plan for any setbacks.",
    "El archivo no tiene filas.": "The file has no rows.",
    "El archivo no tiene una fecha con al menos dos meses: no se pueden comparar periodos. Si alguna "
    "columna es una fecha, márcala en «🔎 Columnas» o «🧹 Ordenar y corregir».":
    "The file has no date column covering at least two months. To compare periods, mark the date column "
    "in “🔎 Columns” or “🧹 Tidy & fix”.",
    "Registros sin atribución": "Unattributed records",
    "Revisar los cruces en «🧩 Archivos unidos».": "Review joins in “🧩 Merged files”.",
    "Primero": "First",
    "Nada fuera de lo normal en {dimensiones} dimensiones y {indicadores} indicadores: ningún segmento "
    "se aparta del grupo de forma sostenida.":
    "No unusual patterns across {dimensiones} dimensions and {indicadores} metrics. No segment "
    "consistently moves differently from the group.",
    "Lo más urgente: {titulo}.": "Most urgent: {titulo}.",
    "Para revisar: {titulo}.": "To review: {titulo}.",
    "Hallazgos": "Findings",
    "Atender ya": "Act now",
    "prioridad alta": "high priority",
    "Revisar": "Review",
    "prioridad media": "medium priority",
    "Van bien": "Doing well",
    "crecen más que el grupo": "growing faster than the group",
    "Revisado": "Reviewed",
    "dimensiones × indicadores": "dimensions × metrics",
    "vs año pasado {cambio}": "vs last year {cambio}",
    "año corrido {cambio}": "YTD {cambio}",
    "últimos 3 meses {cambio}": "last 3 months {cambio}",
    "{cambio} vs mes ant.": "{cambio} vs previous month",
    " · aquí bajar es bueno": " · lower is better",
    "**{dimension}:** {cantidad} de {total} ({parte}) hacen el 80 % de los últimos 12 meses; el primero,"
    " **{lider}**, aporta el {parte_lider}.":
    "**{dimension}:** {cantidad} of {total} ({parte}) account for 80% of the last 12 months. **{lider}**"
    " leads at {parte_lider}.",
    " ↓ mejor": " ↓ better",
    "Revisando cada dimensión y cada métrica…": "Reviewing every dimension and metric…",
    "No se pudo hacer el análisis a fondo: {error}": "Deep dive failed: {error}",
    "A fondo · todas las dimensiones y todos los indicadores": "Deep dive · all dimensions and metrics",
    " Se analiza lo que deja el filtro de la barra lateral.":
    " The analysis uses the records selected by the sidebar filters.",
    "para atender ya": "to act on now",
    "Lo que no se te debe escapar": "What to watch",
    "mes contra mes anterior, mismo mes del año pasado, año corrido y últimos 3 meses · solo lo que se "
    "sale del ruido":
    "month over month, same month last year, YTD, and last 3 months · material changes only",
    "Ver": "View",
    "🧹 Corregir el archivo": "🧹 Fix the file",
    "Hallazgos · {cantidad}": "Findings · {cantidad}",
    "Nada en este grupo: ningún segmento se aparta del grupo de forma sostenida.":
    "No findings in this group. All segments move broadly in line with the group.",
    "los {cantidad} más importantes · el resto, abajo": "top {cantidad} findings · see more below",
    "ordenados por importancia": "ranked by importance",
    "lo urgente primero": "urgent actions first",
    "Movimientos": "Movements",
    "cuántos y quiénes, por tipo": "how many and who, by type",
    "Ver los otros {cantidad} hallazgos": "See {cantidad} more findings",
    "Cómo va cada indicador": "How each metric is doing",
    "el mes contra el anterior; debajo, contra el año pasado, el año corrido, los últimos 3 meses y la "
    "meta":
    "month over month, then last year, YTD, last 3 months, and goal",
    "Por qué cambió · {base}": "Why it changed · {base}",
    "volumen, mezcla y precio: las tres partes del cambio": "volume, mix, and price explain the change",
    "De cuántos depende el negocio": "Concentration",
    "📋 Detalle para revisar las cifras: indicadores, dimensiones, movimientos y mezcla":
    "📋 Details: metrics, dimensions, movements, and mix",
    "**Cómo va cada indicador**": "**How each metric is doing**",
    "«↓ mejor» marca los indicadores donde bajar es bueno (quejas, devoluciones…). El cumplimiento solo "
    "aparece cuando el archivo trae la meta de ese indicador.":
    "“↓ better” marks metrics where a lower value is better, such as complaints or returns. Attainment "
    "appears only for metrics with a goal.",
    "**Cada dimensión, segmento por segmento**": "**Each dimension by segment**",
    "Dimensión": "Dimension",
    "Los {cantidad} valores de «{dimension}», del mayor al menor en el mes. La posición y la "
    "participación se miden sobre los {total}.":
    "All {cantidad} values in “{dimension}”, from highest to lowest this month. Ranks and shares use all"
    " {total}.",
    "**Movimientos**": "**Movements**",
    "Caen más que el resto": "Falling faster than the rest",
    "Crecen más que el resto": "Growing faster than the rest",
    "Bajo la meta": "Below goal",
    "Recuperados": "Won back",
    "Meses sin registrar": "Months without reporting",
    "Aportaba al mes": "Prior monthly contribution",
    "vs año pasado": "vs last year",
    "Diferencia con el grupo": "Gap to group",
    "Brecha 3 meses": "3-month gap",
    "Por encima de su ritmo": "Above group pace",
    "Cumplimiento 3 meses": "3-month attainment",
    "Faltante": "Gap to goal",
    "Último mes": "Latest month",
    "Nada en este grupo.": "Nothing to show in this group.",
    "**Volumen, precio y mezcla por segmento**": "**Volume, price and mix by segment**",
    "Volumen": "Volume",
    "Mezcla": "Mix",
    "Cambio total": "Total change",
    "El cambio de **{cambio}** se explica sobre todo por **{factor}** ({valor}).":
    "**{factor}** ({valor}) explains most of the **{cambio}** change.",
    "Volumen = vender más o menos {unidades}; mezcla = otra combinación de {mezcla}; precio = el valor "
    "de cada unidad. Las tres suman exactamente el cambio.":
    "Volume is a change in {unidades} sold. Mix is a different combination of {mezcla}. Price is the "
    "value per unit. Together they add up to the total change.",
    "Volumen = vender más o menos {unidades}; mezcla = otra combinación; precio = el valor de cada "
    "unidad. Las tres suman exactamente el cambio.":
    "Volume is a change in {unidades} sold. Mix is a different combination. Price is the value per unit."
    " Together they add up to the total change.",
    "meta **{parte}**": "**{parte}** of goal",
    "Para tener en cuenta": "Keep in mind",
    "Bajo la meta, sostenido": "Consistently below goal",
    "**{cantidad} hallazgos** al revisar {dimensiones} dimensiones y {indicadores} indicadores; "
    "**{urgentes}** para atender ya.":
    "**{cantidad} findings** across {dimensiones} dimensions and {indicadores} metrics, including "
    "**{urgentes}** urgent.",
    "**{cantidad} hallazgos** al revisar {dimensiones} dimensiones y {indicadores} indicadores; ninguno "
    "urgente.":
    "**{cantidad} findings** across {dimensiones} dimensions and {indicadores} metrics, with none "
    "urgent.",
    "Hay {errores}. Cada variante mal escrita aparece en el archivo como otro segmento y parte los "
    "totales y los rankings; mientras se corrige, este análisis ya las cuenta con su nombre correcto (y "
    "deja fuera las dudosas).":
    "Found {errores}. Misspellings split totals and rankings across segments. This analysis uses "
    "corrected names where the match is clear and excludes uncertain entries.",
    "{segmento} {situacion} desde {mes} ({duracion}). Aportaba unos {valor} al mes{detalle}.":
    "{segmento} {situacion} since {mes} ({duracion}). It used to contribute about {valor} per "
    "month{detalle}.",
    "{n} mes": "{n} month",
    "{n} meses": "{n} months",
    "{dimension}: {segmento} vende más {unidad} pero a menor valor":
    "{dimension}: {segmento} sells more {unidad} at a lower value per unit",
    "{dimension}: {segmento} vende menos {unidad} pero a mayor valor":
    "{dimension}: {segmento} sells fewer {unidad} at a higher value per unit",
    "Todo": "All",
    "Alertas": "Alerts",
    "Precio y mezcla": "Price and mix",
    "Lo que va bien": "What's going well",
    "Acumulado año": "YTD",
    "Puesto por cumplimiento": "Attainment rank",
    "Dónde": "Where",
    "Quién": "Who",
    "Valor por unidad %": "Change in value per unit %",
    "Acum. vs año pasado": "YTD vs last year",
    "Últimos 3 meses vs 3 previos": "Last 3 months vs previous 3",
    "Cumplimiento meta": "Goal attainment",
    "Cumplimiento mes": "Monthly attainment",
    "Cumplimiento acumulado": "YTD attainment",
    "Crítico": "Critical",
    "sin cambio relevante en operaciones ni en valor por operación":
    "no material change in transactions or transaction value",
    " Pesa poco: revisar la continuidad.": " It has a small share. Review whether to keep it.",
    " Pesan poco en conjunto: revisar la continuidad.":
    " Together, they have a small share. Review whether to keep them.",
    " Prioridad: {canal}.": " Priority: {canal}.",
    " Revisar la continuidad.": " Review whether to continue.",
    " Revisar esta semana.": " Review this week.",
    "Todos los canales sostienen o crecen y el total sube {cambio}%. La pregunta pasa a ser dónde poner "
    "capacidad antes de que el crecimiento tope.":
    "Every channel is steady or growing and the total is up {cambio}%. Plan where to build capacity to "
    "sustain growth.",
    "Ningún canal se movió más de {umbral}% frente al periodo anterior. La lectura es de peso, no de "
    "tendencia: {canales} concentran el {parte}% del negocio.":
    "No channel moved more than {umbral}% vs the previous period. {canales} account for {parte}% of the "
    "business.",
    "{mes} contra {anterior}, por {dimension}.": "{mes} vs {anterior}, by {dimension}.",
    " {mes} va a medias ({valor} hasta ahora): no se compara contra un mes completo.":
    " {mes} is in progress ({valor} so far) and excluded from comparisons with complete months.",
    "Crecen": "Growing",
    "suben {umbral} % o más": "up {umbral}% or more",
    "Caen": "Declining",
    "bajan {umbral} % o más": "down {umbral}% or more",
    "Negocio en riesgo": "Business at risk",
    "participación de los canales prioritarios en caída": "share of priority channels in decline",
    "Cumplen la meta": "Meeting goal",
    "meta de «{columna}»": "goal from “{columna}”",
    "Otros ({cantidad})": "Others ({cantidad})",
    "El total cambió **{cambio}**; cada barra es lo que puso o quitó cada uno.":
    "The total changed **{cambio}**. Each bar shows what that channel added or took away.",
    "Canales en crecimiento": "Growing channels",
    "Canales en caída": "Declining channels",
    "Participación de los canales que pesan y además están cayendo.":
    "Combined share of the large channels in decline.",
    "Semáforo de canales": "Channel health",
    "A SIMPLE VISTA": "AT A GLANCE",
    "Cada canal agrupado por lo que hay que hacer con él. Arriba lo urgente; abajo lo que está estable.":
    "Channels grouped by recommended action, from urgent to steady.",
    "80% de la meta o menos": "80% of goal or lower",
    "100% de la meta o más": "100% of goal or higher",
    "cae 5% o más": "down 5% or more",
    "crece 5% o más": "up 5% or more",
    "<div class=\"canal-escala\"><span>Color de cada tarjeta:</span><span>{desde}</span><span "
    "class=\"canal-escala-barra\"></span><span>{hasta}</span></div>":
    "Card colors: {desde} {hasta}",
    "Peso y rumbo de cada canal": "Channel share and direction",
    "La barra es cuánto pesa cada canal en el total, y su color, qué tan bien va. A la derecha, hacia "
    "dónde se movió frente a {anterior} y cómo va contra su meta.":
    "Bar length shows share of the total and color shows performance. The right side shows change vs "
    "{anterior} and attainment.",
    "No hay operaciones suficientes en los dos periodos para separar volumen de valor.":
    "There are not enough transactions in both periods to separate volume from value.",
    "sin cambio relevante": "no material change",
    "Una variación menor a 5% se marca como sin cambio (▬). Más operaciones se sostiene ampliando "
    "cobertura; más valor por operación, con mezcla o precio.":
    "Changes below 5% are marked steady (▬). To sustain higher transaction counts, expand coverage. To "
    "sustain higher transaction values, work on mix or price.",
    "Las jugadas, por impacto": "Plays by impact",
    "DÓNDE PONER EL ESFUERZO": "WHERE TO FOCUS",
    "Cada una con su cifra, para poder compararlas y elegir en vez de discutirlas.":
    "Compare the value of each play before choosing.",
    "<div class=\"canal-escala\"><span>Cómo leer los números:</span><b style=\"color:#E4002B\">rojo, va "
    "mal</b><span>·</span><b style=\"color:#22A06B\">verde, va bien</b><span>·</span><b "
    "style=\"color:var(--text)\">negro, dato informativo</b></div>":
    "Red flags weak results, green marks strong results, and black is informational.",
    "Canales": "Channels",
    "Para esta lectura hace falta una columna de canal, una cifra y dos meses.":
    "This analysis needs a channel column, a metric, and two months of data.",
    "Una columna de canal (o una unidad de negocio con entre 2 y 25 valores), una métrica numérica y al "
    "menos dos meses completos con fecha. Este archivo no reúne las tres cosas.":
    "Use a channel or business unit column with 2 to 25 values, a numeric metric, and at least two "
    "complete months of dated records.",
    "«{metrica}» es un porcentaje o un promedio.": "“{metrica}” is a percentage or average.",
    "No se suma entre grupos, así que no tiene sentido hablar de cuánto pesa cada uno en el total. Su "
    "evolución y quién va mejor están en «Cómo va cada uno».":
    "This metric cannot be summed across groups. See its trend and relative performance in “How each one"
    " is doing”.",
    "Leer por": "Analyze by",
    "Canales · por {dimension}": "Channels · by {dimension}",
    "del negocio en riesgo": "of the business at risk",
    "Cuánto pesa cada {dimension}": "Share by {dimension}",
    "parte de {mes} · cambio vs {anterior}": "share in {mes} · change vs {anterior}",
    "Hacia dónde va cada {dimension}": "Direction by {dimension}",
    "las jugadas, con lo que valen": "recommended plays and their value",
    "Quién sumó y quién restó": "Who added or lost value",
    "lo que puso o quitó cada uno al cambio del total": "how each channel contributed to the total change",
    "El semáforo": "Health by channel",
    "cada uno con su jugada: intervenir, revisar, proteger, apostar o sostener":
    "recommended action: intervene, review, protect, invest, or maintain",
    "Qué mueve a cada {dimension}": "What drives each {dimension}",
    "más operaciones (cobertura) o cada operación vale más (mezcla, precio)":
    "more transactions (coverage) or higher value (mix and price)",
    "📋 El detalle por {dimension}, en tabla": "📋 Detailed table by {dimension}",
    "Comparación entre {anterior} y {actual}, sobre los filtros activos. Un canal que se mueve menos de "
    "{umbral}% se considera estable. ":
    "Comparison of {anterior} and {actual} under the current filters. A channel is steady if it "
    "moves by less than {umbral}%. ",
    "La meta sale de la columna «{columna}».": "The goal comes from the “{columna}” column.",
    "Sin columna de meta en el archivo: el cumplimiento no se puede calcular.":
    "There is no goal column, so attainment is unavailable.",
    "Proteger y escalar": "Protect and scale",
    "Pesa y crece. Es donde el negocio ya está funcionando.": "A substantial channel that is still growing.",
    "Asegurar capacidad y stock antes de que el crecimiento tope con el límite operativo.":
    "Secure capacity and stock before operations limit growth.",
    "Intervenir ya": "Intervene now",
    "Está perdiendo valor y requiere atención prioritaria.": "Losing value and needs immediate attention.",
    "Diagnóstico esta semana: centrarse en recuperar el valor perdido frente al periodo anterior.":
    "Investigate this week and focus on recovering the value lost since the previous period.",
    "Apostar": "Invest",
    "Todavía pesa poco, pero crece. Es la apuesta del próximo año.":
    "A small but growing channel with potential for next year.",
    "Probar un aumento de cobertura acotado y medir si el crecimiento aguanta más volumen.":
    "Test a modest expansion of coverage and measure whether growth holds at higher volumes.",
    "Revisar continuidad": "Review viability",
    "Pesa poco y cae. Consume atención sin devolverla.":
    "A small channel in decline that takes up resources.",
    "Decidir explícitamente si se reactiva con un plan corto o se libera el recurso a otro canal.":
    "Decide whether to run a short recovery plan or move resources to another channel.",
    "Se movió menos de 1% frente al periodo anterior: no hay tendencia que atender.":
    "It changed by less than 1% vs the previous period. No trend needs attention.",
    "Sostener y vigilar. El esfuerzo del periodo va donde sí hay movimiento.":
    "Maintain and monitor it. Focus effort where the numbers are moving.",
    "más operaciones ({cambio})": "more transactions ({cambio})",
    "menos operaciones ({cambio})": "fewer transactions ({cambio})",
    "cada operación vale más ({cambio})": "higher value per transaction ({cambio})",
    "cada operación vale menos ({cambio})": "lower value per transaction ({cambio})",
    "{canales} cae: pierde {valor} y pesa el {parte}.":
    "{canales} lost {valor} and accounts for {parte} of the total.",
    "{canales} caen: pierden {valor} y pesan el {parte}.":
    "{canales} lost {valor} and account for {parte} of the total.",
    "{canales} retrocede y pesa el {parte} del negocio.":
    "{canales} is declining and accounts for {parte} of the business.",
    "{canales} retroceden y pesan el {parte} del negocio.":
    "{canales} are declining and account for {parte} of the business.",
    "Recuperar": "Recover",
    "Cerrar brecha": "Close the gap",
    "Escalar": "Scale",
    "Sostener": "Maintain",
    "Recuperar lo que {canal} perdió frente a {mes}: {valor}.":
    "Recover the {valor} change for {canal} vs {mes}.",
    "Recuperar lo que {canal} perdió frente a {mes}: {valor}, una caída de {cambio}.":
    "Recover lost sales in {canal}: {valor} vs {mes}, a {cambio} change.",
    "{canal} va en {cumplimiento} de su meta: faltan {brecha} para cerrarla.":
    "{canal} is at {cumplimiento} of goal and needs {brecha} to close the gap.",
    "{canal} crece {cambio} con solo {parte} del negocio: hay espacio para ampliarlo.":
    "{canal} grew {cambio} and makes up only {parte} of the business. There is room to expand.",
    "{canal} aporta el {parte} del negocio y está estable: la prioridad es que no empiece a caer.":
    "{canal} is steady and contributes {parte} of the business. Focus on sustaining its performance.",
    "pesa el {parte} · {valor}": "{parte} of the total · {valor}",
    "El que más crece: **{canal}** ({cambio}).": "Fastest growing: **{canal}** ({cambio}).",
    "El que más cae en valor: **{canal}** ({valor}, {cambio}), pesa el {parte} del total de {grupo}.":
    "Largest loss in value: **{canal}** ({valor}, {cambio}), with {parte} of the total across {grupo}.",
    "Operaciones": "Transactions",
    "Valor por operación": "Value per transaction",
    "{detalle} · operaciones {volumen}, valor por operación {precio}":
    "{detalle} · transactions {volumen}, value per transaction {precio}",
    "{cambio} · pesa el {parte}. {accion}": "{cambio} · {parte} of total. {accion}",
    "{cambio} · pesa el {parte} · meta {meta}. {accion}":
    "{cambio} · {parte} of total · {meta} of goal. {accion}",
    "cambio frente a {mes} · en verde y rojo, lo que se movió {umbral} o más":
    "change vs {mes} · moves of {umbral} or more are green or red",
    "{cambio} frente a {mes} · antes {base}": "{cambio} vs {mes} · previously {base}",
    "La caída no viene de unos pocos casos, está repartida. Perseguir nombres uno por uno no la va a "
    "corregir.":
    "The decline is spread across the group. Following up case by case will have limited impact.",
    "Buscar la causa común —periodo, precio, disponibilidad, un cambio de proceso— antes de fijar metas "
    "individuales.":
    "Find a shared cause such as timing, price, availability, or a process change before setting "
    "individual goals.",
    "La caída no está repartida: {cantidad} de {total} {verbo}, y la mayor parte del daño viene de unos "
    "pocos. Una medida general no ataca el problema.":
    "The decline is concentrated: {cantidad} of {total} {verbo}, with a few driving most of the loss. "
    "Focus on those cases.",
    "El crecimiento global está tapando retrocesos concretos. Sin abrir por segmento, estos casos no "
    "aparecen en ningún indicador.":
    "Overall growth is masking declines in some segments. Look at the breakdown to find them.",
    "Un total estable puede esconder segmentos que retroceden compensados por otros que suben. Sin abrir"
    " por segmento, estos casos no aparecen en ningún indicador.":
    "A steady total can hide declines offset by gains elsewhere. Look at the breakdown to find them.",
    "Empezar por {nombre}: es el mayor retroceso en cifras absolutas. Abrir su detalle y confirmar si es"
    " operación, precio o registro.":
    "Start with {nombre}, the biggest decline in absolute terms. Check whether it came from "
    "transactions, price, or how it was recorded.",
    "{cambio}% en 3 periodos": "{cambio}% over 3 periods",
    "Tres periodos consecutivos ya no es ruido: es una tendencia. Cuanto más tarde la revisión, más caro"
    " sale corregirla.":
    "Three periods in a row point to a trend. Delaying the review makes it more costly to fix.",
    "Revisar {nombre} primero y decidir si se interviene o se acepta la salida. Una caída sostenida rara"
    " vez se corrige sola.":
    "Start with {nombre} and decide whether to intervene or accept the loss. A sustained decline rarely "
    "corrects itself.",
    "su aporte en {mes}": "their contribution in {mes}",
    "Una ausencia total no es una caída: o dejaron de operar, o dejaron de reportar. Las dos cosas "
    "requieren acción, pero distinta.":
    "A complete absence can mean that operations stopped or reporting stopped. Each calls for a "
    "different response.",
    "Confirmar con {nombres} si es cierre, pausa o un problema de captura de datos.":
    "Ask {nombres} whether they closed, paused, or have a data entry issue.",
    "Medido contra la meta de cada uno y no contra el total, que solo diría quién es más grande.":
    "Each is measured against their own goal, so group size does not determine rank.",
    "Revisar con {nombres} si la meta era alcanzable o si el desempeño se quedó corto. Las dos cosas se "
    "corrigen, pero distinto.":
    "Check with {nombres} whether the goal was realistic or performance fell short. The response depends"
    " on the cause.",
    "{parte}% de la mediana": "{parte}% of the median",
    "La distancia se mide contra la mediana y no contra el promedio a propósito: el promedio lo mueve el"
    " líder y hace parecer rezagado a medio archivo.":
    "The median gives a steadier benchmark. A dominant leader can pull the average up and make much of "
    "the group appear behind.",
    "Mirar qué tienen en común {nombres} antes de fijarles meta: puede ser tamaño, zona o surtido, y no "
    "desempeño.":
    "Before setting goals, check what {nombres} have in common, such as size, coverage, or product "
    "range.",
    "{parte}% del total": "{parte}% of the total",
    "Es una fortaleza y una exposición al mismo tiempo: perder uno de esos pocos mueve el resultado "
    "completo.":
    "A few contributors account for much of the result. Losing one would affect the whole group.",
    "Verificar qué tan estable es la relación con {nombres} y qué pasaría si uno se cae.":
    "Check how stable the relationships with {nombres} are and what happens if one is lost.",
    "El promedio del archivo esconde a quién le pasa: la tasa por responsable dice si es un problema "
    "general o de unos pocos.":
    "Rates by owner show whether the issue is widespread or concentrated in a few cases.",
    "Revisar {nombre} primero: tiene la tasa más alta, no solo más casos.":
    "Review {nombre} first, as they have the highest rate.",
    "Revisar los registros en estado {estados} y confirmar si es un problema de proceso o de registro.":
    "Review records marked {estados} and check whether the problem is in the process or the records.",
    "{veces}× lo normal · {cantidad} registros": "{veces}× the usual rate · {cantidad} records",
    "En esta métrica el problema es tener más, no menos. La comparación es contra la mediana del resto, "
    "no contra una meta inventada.":
    "Higher values are a concern here. The benchmark is the median for the rest of the group.",
    "Empezar por {nombre}: es donde una corrección tiene más recorrido.":
    "Start with {nombre}, where a correction would have the most impact.",
    "{parte}% en cero": "{parte}% at zero",
    "Un cero no es un valor bajo, es una ausencia: agotado, sin operación o sin registrar. Mezclado con "
    "el resto, arrastra hacia abajo cualquier promedio.":
    "Zero can mean no stock, no transaction, or a missing entry. Including zeros in the average can pull"
    " it down.",
    "Separar los ceros del análisis y confirmar en {nombre} si son reales o falta el dato.":
    "Separate the zeros and check with {nombre} whether they are real or represent missing data.",
    "Separar los ceros del análisis y confirmar si son reales o falta el dato.":
    "Separate the zeros and check whether they are real or represent missing data.",
    "{parte}% vacío": "{parte}% missing",
    "{cantidad} de {total} registros": "{cantidad} of {total} records",
    "Todo corte o ranking que use esa columna deja fuera esas filas sin avisar, así que el total por "
    "segmento no cuadra con el total del archivo.":
    "Any breakdown or ranking by that column skips these rows, so segment totals do not match the file "
    "total.",
    "Decidir qué hacer con las filas sin {columna}: completarlas, excluirlas o reportarlas aparte. Lo "
    "que no funciona es ignorarlas.":
    "Decide whether to fill, exclude, or separately report records missing {columna}.",
    "{veces} veces": "{veces} times",
    "debería aparecer una vez": "should appear once",
    "Un identificador repetido cuenta dos veces lo mismo: infla totales, rankings y participaciones sin "
    "que se note en ningún indicador.":
    "A repeated identifier counts the same item twice and can inflate totals, rankings, and shares.",
    "Confirmar si es un cruce repetido o si el identificador no es único de verdad. Si es lo primero, "
    "todos los totales están sobreestimados.":
    "Check whether a join duplicated the rows or the identifier itself is not unique. A duplicate join "
    "overstates all totals.",
    "{parte}% de los atípicos": "{parte}% of outliers",
    "{veces}× la mediana": "{veces}× the median",
    "{veces}× por debajo": "{veces}× below the median",
    "Valor más extremo": "Most extreme value",
    "Si son errores de captura, están inflando promedios y rankings. Si son reales, son los casos que "
    "más enseñan. Lo que no se puede es dejarlos sin clasificar.":
    "Entry errors inflate means and rankings. Real outliers reveal exceptional cases. Classify them "
    "before drawing conclusions.",
    "Revisar primero los pocos registros que concentran los atípicos: es donde una corrección cambia más"
    " el resultado.":
    "Start with the few records that concentrate outliers, where correcting errors would have the most "
    "impact.",
    "Revisar los registros de mayor valor y confirmar si son eventos reales o errores de captura.":
    "Review the highest-value records and verify whether they are real events or entry errors.",
    "{cantidad} negativos": "{cantidad} negative values",
    "revisar signo o devoluciones": "check the sign or returns",
    "{cantidad} sin fecha": "{cantidad} without dates",
    "esas filas no entran en ninguna tendencia": "those rows are excluded from trends",
    "No son casos límite, son datos que no deberían existir: mientras estén ahí, cualquier total que los"
    " incluya está mal.":
    "These are invalid values. Including them makes the totals inaccurate.",
    "Corregirlos en el origen. Son pocos y de arreglo mecánico, y arreglarlos mejora todos los "
    "indicadores a la vez.":
    "Fix the records at the source. Correcting these few rows improves every metric.",
    "Vigilar la dependencia de {nombre}: si baja, arrastra el total. Para saber quién rinde mejor hace "
    "falta una columna de meta.":
    "Watch the dependence on {nombre}. A decline there would pull down the total. Add a goal column to "
    "compare performance.",
    "Documentar qué hace {nombre} y replicarlo en los que quedan abajo en {metrica}: pesa más y además "
    "rinde más.":
    "Document what {nombre} does and share it with those lagging in {metrica}. This segment leads on "
    "both contribution and performance.",
    "No tomar a {nombre} como referente por su tamaño: el referente en {metrica} es {referente}. Revisar"
    " por qué {nombre} no convierte su volumen en {metrica}.":
    "Use {referente} as the benchmark for {metrica}. Check why the larger {nombre} is underperforming on"
    " {metrica}.",
    "El valor acumulado de {metrica} es {total}, con un promedio de {promedio} por registro.":
    "Total {metrica} is {total}, averaging {promedio} per record.",
    "El valor promedio de {metrica} es {promedio}, con una mediana de {mediana}.":
    "Average {metrica} is {promedio}, with a median of {mediana}.",
    "Nivel de actividad": "Activity level",
    "Este indicador establece la línea base del periodo analizado y permite comparar segmentos y "
    "periodos con una referencia común.":
    "This metric provides a baseline for comparing segments and periods.",
    "Usar esta línea base y contrastarla con las principales dimensiones antes de definir prioridades.":
    "Compare the baseline across the main dimensions before setting priorities.",
    "El promedio puede ocultar diferencias importantes entre registros; el comportamiento no es "
    "homogéneo.":
    "The average can hide important differences across records.",
    "Segmentar por región, producto o periodo para localizar dónde se concentra la variabilidad y "
    "priorizar los segmentos más alejados del comportamiento normal.":
    "Break down by region, product, or period to see where variability is concentrated and prioritize "
    "the segments furthest from the norm.",
    "Una parte relevante del resultado depende de un único segmento. Pesar más no es rendir más: el "
    "volumen se contrasta con la meta o con una base que no dependa del tamaño.":
    "One segment contributes significantly to the result. To compare performance, use goals or another "
    "measure adjusted for size.",
    "El resultado reciente es favorable, pero conviene distinguir entre un crecimiento estructural y un "
    "efecto puntual.":
    "The recent result is favorable. Check whether the growth will hold or reflects a one-off.",
    "Identificar qué segmentos explican el avance y comprobar si el crecimiento se mantiene antes de "
    "ampliar recursos.":
    "Identify the segments driving growth and check whether it continues before adding resources.",
    "La caída reciente puede estar concentrada en pocos segmentos; localizar el origen evita aplicar "
    "medidas generales que no ataquen el problema.":
    "A few segments may explain the recent decline. Find the source before deciding on changes across "
    "the board.",
    "Priorizar un diagnóstico por dimensión y periodo para localizar el origen de la caída y concentrar "
    "acciones correctivas donde el impacto sea mayor.":
    "Compare dimensions and periods to locate the cause and focus corrective work where it matters most.",
    "El resultado reciente es relativamente estable; la prioridad pasa de reaccionar a vigilar cambios "
    "tempranos.":
    "The recent result is fairly steady, so watch for early shifts.",
    "Mantener el seguimiento y revisar los segmentos que más se alejen del comportamiento estable antes "
    "de realizar cambios de estrategia.":
    "Keep monitoring and review unusual segment changes before adjusting strategy.",
    "Los valores atípicos pueden distorsionar promedios, rankings y tendencias si corresponden a errores"
    " de captura o casos excepcionales.":
    "Entry errors and exceptional values can distort averages, rankings, and trends.",
    "Validar primero las observaciones de mayor impacto y confirmar si representan eventos reales o "
    "problemas de calidad antes de tomar decisiones.":
    "Verify the most material findings before making decisions. Check for both real events and data "
    "quality issues.",
    "la métrica": "the metric",
    "No hay valores suficientes para explicar este gráfico.":
    "There are not enough values to explain this chart.",
    "No se detectó una fecha utilizable para explicar la evolución de {metrica}.":
    "No usable date was found for explaining the trend in {metrica}.",
    "No hay periodos válidos suficientes.": "There are not enough valid periods.",
    "Hay un solo periodo disponible; no es posible explicar una variación temporal.":
    "Only one period is available. Comparing over time requires at least two.",
    "El periodo más reciente registra {valor} en {metrica}. El máximo aparece en {maximo} y el mínimo en"
    " {minimo}.":
    "The latest period recorded {valor} in {metrica}. The high was in {maximo} and the low was in "
    "{minimo}.",
    "aumentó": "increased",
    "disminuyó": "decreased",
    "{metrica} {direccion} {parte}% entre el primer y el último periodo visible. El máximo se observa en"
    " {maximo} y el mínimo en {minimo}.":
    "{metrica} {direccion} by {parte}% between the first and last periods shown. The high was in "
    "{maximo} and the low in {minimo}.",
    " Está {diferencia}% por encima de {segundo}.": " It is {diferencia}% ahead of {segundo}.",
    "{lider} lidera {metrica} con {valor}, equivalente al {parte}% del total.{diferencia}":
    "{lider} leads in {metrica} at {valor}, or {parte}% of the total.{diferencia}",
    "{cantidad} de cada 100 registros llegan al 100% de {metrica}.":
    "{cantidad} out of 100 records reach 100% of {metrica}.",
    " {cantidad}% se queda por debajo del 80%, que es donde está el problema.":
    " {cantidad}% fall short of 80%.",
    "La mitad de los registros está por debajo de {mediana} de {metrica} y la otra mitad por encima. El "
    "rango completo va de {minimo} a {maximo}.":
    "Half the records are below {mediana} in {metrica} and half are above. Values range from {minimo} to"
    " {maximo}.",
    "La mediana de {metrica} es {mediana} y el promedio es {promedio}. El rango observado va de {minimo}"
    " a {maximo}.":
    "{metrica} has a median of {mediana} and a mean of {promedio}. Values range from {minimo} to "
    "{maximo}.",
    "La nube de puntos permite ver si dos métricas se mueven juntas; una relación cercana a una línea "
    "indica mayor asociación, no causalidad.":
    "The scatter plot shows whether two metrics move together. Points closer to a line show a stronger "
    "association.",
    "No hay suficientes métricas numéricas para explicar relaciones.":
    "There are not enough numeric metrics to explain relationships.",
    "No se encontraron relaciones numéricas suficientes.": "No clear numeric relationships were found.",
    "fuerte": "strong",
    "moderada": "moderate",
    "inversa": "negative",
    "La relación más marcada es entre {a} y {b}: asociación {direccion} {fuerza} (r={r}). Esto describe "
    "asociación, no causalidad.":
    "The strongest relationship is between {a} and {b}: a {fuerza} {direccion} association (r={r}).",
    "bajó": "fell",
    "bajaron": "fell",
    "El último periodo alcanzó {actual}, frente a {anterior} en el periodo anterior.":
    "The latest period reached {actual}, compared with {anterior} in the previous period.",
    "Mejora": "Improving",
    "Declive": "Declining",
    "{metrica} se mantuvo sin variación frente al periodo anterior.":
    "{metrica} was unchanged from the previous period.",
    "{cantidad} valores atípicos requieren revisión": "{cantidad} outliers need review",
    "Validar primero las observaciones de mayor impacto antes de tomar decisiones.":
    "Verify the most material observations before making decisions.",
    "🎯 Ver qué atacar y el plan": "🎯 See what to tackle and the plan",
    "{mes} frente a {anterior}": "{mes} vs {anterior}",
    "Gráficos que importan": "Key charts",
    "ANÁLISIS": "ANALYSIS",
    "{cantidad} registros visibles · los indicadores se recalculan con la selección actual.":
    "{cantidad} visible records · metrics use the current selection.",
    "Vista ejecutiva · lectura compacta para decidir rápido. El contenido se adapta al tipo de Excel "
    "detectado.":
    "A brief view for decisions, adapted to the type of workbook.",
    "A este ritmo...": "At this pace…",
    "Sin detalle disponible.": "No details available.",
    "de {inicio} a {fin}": "from {inicio} to {fin}",
    "{valor} frente a una mediana de {mediana}": "{valor} vs a median of {mediana}",
    "su promedio de los últimos {cantidad} meses": "their average over the last {cantidad} months",
    "su nivel de {mes}": "their level in {mes}",
    "su meta": "their goal",
    "la mitad del camino a la mediana ({mediana})": "halfway to the median ({mediana})",
    "{metrica}: {valor} en {mes}.": "{metrica}: {valor} in {mes}.",
    "{metrica} se mantuvo estable en {mes} ({cambio}% frente a {anterior}).":
    "{metrica} was steady in {mes} ({cambio}% vs {anterior}).",
    "El último mes con datos está incompleto, por eso se compara {mes} contra {anterior}.":
    "The latest month is incomplete, so the comparison uses {mes} and {anterior}.",
    "{accion}. Vale {valor} al mes.": "{accion}. Worth {valor} per month.",
    "Vale {valor} al mes.": "Worth {valor} per month.",
    "{parte}% del cambio": "{parte}% of the change",
    "sobre todo {dimension} {nombre}": "mainly {dimension} {nombre}",
    "{mes} alcanzó {actual}, frente a {anterior} en {previo}.":
    "{mes} reached {actual}, compared with {anterior} in {previo}.",
    "en {mes} frente a {previo}": "in {mes} vs {previo}",
    "frente al periodo anterior": "vs the previous period",
    "{metrica} mejoró: bajó {parte} {lapso}.": "{metrica} improved: down {parte} {lapso}.",
    "{metrica} empeoró: subió {parte} {lapso}.": "{metrica} worsened: up {parte} {lapso}.",
    "{metrica} mejoró {parte} {lapso}.": "{metrica} improved {parte} {lapso}.",
    "{metrica} retrocedió {parte} {lapso}.": "{metrica} fell {parte} {lapso}.",
    "{metrica} se mantuvo sin variación {lapso}.": "{metrica} was unchanged {lapso}.",
    "Estable con tendencia al alza": "Steady, trending up",
    "Estable con tendencia a la baja": "Steady, trending down",
    "{metrica} se mantuvo estable, con tendencia al alza.": "{metrica} was steady, with an upward trend.",
    "{metrica} se mantuvo estable, con tendencia a la baja.": "{metrica} was steady, with a downward trend.",
    "La variación {lapso} fue de {parte}, por debajo del {umbral} que se considera un cambio real. "
    "{base}":
    "The change {lapso} was {parte}, within the {umbral} threshold. {base}",
    "Revisión": "Review",
    "Le siguen {nombres}.": "Followed by {nombres}.",
    "En sentido contrario, {nombre} ({valor}) amortiguó la caída.":
    "{nombre} ({valor}) offset part of the decline.",
    "En sentido contrario, {nombre} ({valor}) frenó la subida.": "{nombre} ({valor}) slowed the increase.",
    "Lo que más vale atacar: {jugada} ({valor}, {parte}% de {mes}).":
    "Most valuable play: {jugada} ({valor}, {parte}% of {mes}).",
    "Lo que más vale atacar: {jugada} ({valor}).": "Most valuable play: {jugada} ({valor}).",
    "{parte}% de su meta": "{parte}% of goal",
    "A este ritmo, {metrica} estaría en ≈ {valor} en {mes}{rumbo}. Sale de la tendencia de {cantidad} "
    "meses. El detalle, en «🔮 Proyección».":
    "At this pace, {metrica} would reach about {valor} in {mes}{rumbo}, based on a {cantidad}-month "
    "trend. See “🔮 Forecast”.",
    ", por encima de {mes} ({cambio})": ", above {mes} ({cambio})",
    ", por debajo de {mes} ({cambio})": ", below {mes} ({cambio})",
    ", cerca de {mes} ({cambio})": ", close to {mes} ({cambio})",
    "A este ritmo, <b>{metrica}</b> estaría en <b>≈ {valor}</b> en {mes}{rumbo}. Confianza {confianza}: "
    "sale de la tendencia de {cantidad} meses. El detalle, en «🔮 Proyección».":
    "At this pace, <b>{metrica}</b> would reach <b>about {valor}</b> in {mes}{rumbo}. Confidence is "
    "{confianza}, based on a {cantidad}-month trend. See “🔮 Forecast”.",
    "{flecha} {cambio}% vs. periodo anterior": "{flecha} {cambio}% vs. previous period",
    "Bajar a": "Drill down to",
    "No hay suficiente información para profundizar en esta dimensión.":
    "There is not enough information to drill down by this dimension.",
    "Selecciona un elemento": "Select an item",
    "{metrica} acumula {valor} en los datos visibles.": "{metrica} totals {valor} in the visible data.",
    " {nombre} es el que más aporta: {parte}% del total. Mide volumen, no qué tan bien le va contra su "
    "meta.":
    " {nombre} contributes the most: {parte}% of the total. This reflects volume, while attainment "
    "compares performance with goals.",
    "Línea": "Line",
    "Barras": "Bars",
    "Área": "Area",
    "Barras por categoría": "Bars by category",
    "Barras: anterior vs actual": "Bars: previous vs current",
    "Dona": "Donut",
    "Cómo se reparten": "Distribution",
    "Histograma": "Histogram",
    "Dispersión": "Scatter",
    "🎛️ Segmentadores y controles": "🎛️ Filters and controls",
    "Cálculo": "Calculation",
    "Elementos a mostrar": "Items to show",
    "Mostrar variación": "Show change",
    "Ver % del total": "Show % of total",
    "🔎 Abrir el análisis de {valor}": "🔎 Open the analysis for {valor}",
    "🔎 Abrir el análisis por {dimension}": "🔎 Open the analysis by {dimension}",
    "🔎 Abrir este análisis": "🔎 Open this analysis",
    "No hay hallazgos que revisar con los datos visibles.":
    "There are no findings to review in the visible data.",
    "{metrica} cambió entre los periodos comparados": "{metrica} changed between periods",
    "subió": "rose",
    "{metrica} {direccion} <strong>{cambio}%</strong>": "{metrica} {direccion} {cambio}%",
    "De dónde salió el cambio": "What drove the change",
    "Del valor anterior al actual, paso a paso, por {dimension}":
    "From the previous value to the current one, step by step, by {dimension}",
    "Las barras verdes empujan hacia arriba y las rojas hacia abajo; «Resto» agrupa todo lo que no está "
    "entre los mayores movimientos.":
    "Green bars add value and red bars subtract it. “Other” groups the smaller movements.",
    "La explicación identifica los segmentos con mayor cambio absoluto; no implica causalidad por sí "
    "sola.":
    "The comparison identifies segments with the largest absolute changes. Further investigation is "
    "needed to establish causes.",
    "Columnas": "Columns",
    "Métricas": "Metrics",
    "Dimensiones": "Dimensions",
    "Fechas": "Dates",
    "Revisar primero los segmentos que más contribuyen a la caída antes de tomar decisiones generales.":
    "Review the segments driving the decline before making broad changes.",
    "Identificar qué segmentos impulsan la mejora y comprobar si el comportamiento se repite en los "
    "últimos periodos.":
    "Identify the segments driving growth and check whether the pattern repeats in recent periods.",
    "cae": "reduces",
    "crece": "increases",
    "Investigar {nombre}: es el segmento con mayor cambio absoluto y actualmente {direccion} el "
    "indicador analizado.":
    "Investigate {nombre}: it has the largest absolute change and currently {direccion} the metric.",
    "Priorizar las alertas de mayor impacto y abrir el análisis correspondiente desde 'Ver análisis'.":
    "Start with the highest-impact alerts and open their analyses.",
    "No hay suficiente evidencia para una recomendación específica; conviene explorar los rankings y "
    "distribuciones disponibles.":
    "Explore the available rankings and distributions to find where to focus.",
    "Tendencia favorable": "Favorable trend",
    "Tendencia a la baja": "Downward trend",
    "Tendencia estable": "Steady trend",
    "Mejor vs. menor desempeño · {medida}": "Highest and lowest performance · {medida}",
    "No hay datos suficientes.": "There is not enough data.",
    "Mejor desempeño": "Highest performance",
    "Menor desempeño": "Lowest performance",
    "Valor más alto": "Highest value",
    "Valor más bajo": "Lowest value",
    "Esta comparación mide tamaño. Agrega una columna de meta al archivo para que el ranking mida "
    "desempeño.":
    "This ranking reflects group size. Add a goal column to compare performance.",
    "Por volumen el primero es **{nombre}** ({valor}), pero en {medida} queda {puesto}.º de {total}.":
    "**{nombre}** leads by volume ({valor}) but ranks #{puesto} of {total} in {medida}.",
    "No hay suficientes datos para comparar grupos.": "There is not enough data to compare groups.",
    "Comparado por **{medida}** · {dimension}": "Compared by **{medida}** · {dimension}",
    "{metrica} por {dimension} · {calculo}": "{metrica} by {dimension} · {calculo}",
    "Este archivo no permite comparar desempeño entre valores de {dimension}: cada uno aparece una sola "
    "vez, así que no hay nada que agregar. Con una columna de meta, o con varias filas por grupo, sí se "
    "puede.":
    "Each {dimension} value occurs once, so there is nothing to aggregate. Add a goal column or more "
    "rows per group to compare performance.",
    "Mejor vs. menor desempeño": "Highest and lowest performance",
    "{dimension} · azul = mayor resultado · rojo = menor resultado":
    "{dimension} · blue shows the higher result and red shows the lower result",
    "Tipo de gráfico": "Chart type",
    "Visualización principal": "Main chart",
    "No hay datos suficientes para este gráfico.": "There is not enough data for this chart.",
    "Este archivo no contiene una variable cuantitativa suficiente para generar gráficos de desempeño.":
    "The file has no quantitative metric suitable for performance charts.",
    "Comparación temporal": "Comparison over time",
    "Últimos periodos disponibles · detecta subidas y caídas entre periodos":
    "latest available periods · see what rose or fell",
    "No hay suficientes periodos comparables.": "There are not enough comparable periods.",
    "Ranking de contribución": "Contribution ranking",
    "Quién aporta más a {metrica}": "Who contributes most to {metrica}?",
    "No hay categorías suficientes.": "There are not enough categories.",
    "Anterior vs. actual": "Previous vs. current",
    "Qué grupos mejoraron o empeoraron en {metrica}": "Which groups improved or declined in {metrica}?",
    "Se necesitan dos periodos comparables.": "Two comparable periods are required.",
    "{lugares} ubicados": "Mapped {lugares}",
    "Ciudad líder": "Leading city",
    "Valor líder": "Leading value",
    "Participación líder": "Leading share",
    "{cantidad} ubicación(es) no pudieron confirmarse con suficiente confianza. No se colocaron en el "
    "mapa para evitar errores geográficos.":
    "{cantidad} locations could not be confirmed and were left off the map.",
    "Mapa geográfico": "Geographic map",
    "El tamaño del punto representa el valor de la métrica seleccionada. Nivel: {nivel}.":
    "Point size shows the selected metric. Level: {nivel}.",
    "No se pudieron construir ubicaciones suficientes.": "There are not enough resolved locations.",
    "{lugar} concentra {parte}% del valor analizado.":
    "{lugar} accounts for {parte}% of the total analyzed value.",
    "**Ranking geográfico**": "**Geographic ranking**",
    "Las ubicaciones con mayor contribución a la métrica seleccionada.":
    "Locations contributing most to the selected metric.",
    "No hay un análisis geográfico disponible todavía. {razon}":
    "Geographic analysis is unavailable. {razon}",
    "Eje X": "X axis",
    "Eje Y": "Y axis",
    "Relación entre métricas": "Relationship between metrics",
    "{a} vs {b} · la línea muestra la tendencia general": "{a} vs {b} · the line shows the overall trend",
    "Se necesitan al menos dos métricas numéricas.": "At least two numeric metrics are required.",
    "La gráfica compara {a} con {b}. Una nube más alineada con la tendencia indica mayor asociación; no "
    "implica causalidad.":
    "The chart compares {a} with {b}. Points closer to the trend line indicate a stronger association.",
    "Mapa de relaciones": "Relationship map",
    "1 = relación muy fuerte · 0 = poca relación · -1 = relación inversa":
    "1 = strong relationship · 0 = little relationship · -1 = inverse relationship",
    "Se necesitan al menos tres métricas.": "At least three metrics are required.",
    "Descripción · todo el periodo": "Overview · full period",
    "🔎 Ver un punto, asesor o código en concreto": "🔎 View a specific outlet, rep, or code",
    "Cómo evolucionó · {metrica} por mes": "Trend · {metrica} by month",
    "Cómo se reparte · por {dimension}": "Breakdown · by {dimension}",
    "último mes completo contra el anterior": "last complete month vs previous month",
    "La mezcla · por {dimension}": "Mix · by {dimension}",
    "parte del periodo · cambio del último mes": "share of the period · latest monthly change",
    "De cuántos depende · {dimension}": "Concentration · {dimension}",
    "las alertas del análisis": "alerts from the analysis",
    "📋 Detalle: diagnóstico, desempeño y cómo se leyó el archivo":
    "📋 Details: diagnosis, performance, and how the file was read",
    "Evolución mensual detectada": "Monthly trend detected",
    "Se detectaron columnas mensuales, pero no hay valores suficientes.":
    "Monthly columns were detected, but there are not enough values.",
    "El sistema identificó los meses en las columnas y los convirtió automáticamente en una lectura "
    "temporal.":
    "The app identified month columns and used them to build a trend.",
    "🔬 Explorar a fondo": "🔬 Explore in depth",
    "📌 Diagnóstico": "📌 Diagnosis",
    "🏆 Desempeño": "🏆 Performance",
    "🗂️ Contexto y acción": "🗂️ Context and action",
    "#### 🔔 Qué revisar primero": "#### 🔔 What to review first",
    " · {cantidad} de atención alta": " · {cantidad} high priority",
    "#### 🔍 ¿Por qué cambió?": "#### 🔍 Why did it change?",
    "#### 📌 Señales positivas y puntos a vigilar": "#### 📌 Positive signals and points to watch",
    "No hay señales, alertas ni hallazgos suficientes con los datos visibles.":
    "The visible data has no signals, alerts, or findings to show.",
    "#### 🏆 Dónde está el mejor y peor resultado": "#### 🏆 Highest and lowest performance",
    "#### 🔎 Profundizar en el resultado": "#### 🔎 Drill down into the result",
    "#### 🗂️ Perfil del archivo y cómo se interpretó": "#### 🗂️ File profile and interpretation",
    "Cómo interpretó el sistema cada columna": "How each column was interpreted",
    "⚠ Sí": "⚠ Yes",
    "✓ No": "✓ No",
    "#### ✅ Qué conviene revisar": "#### ✅ What to review",
    "elige la cifra, la dimensión y el periodo: los gráficos se recalculan con los filtros":
    "choose the metric, dimension, and period to update the charts",
    "📊 Visión general": "📊 Overview",
    "🔍 Diagnóstico": "🔍 Diagnosis",
    "🌍 Geografía": "🌍 Geography",
    "🔗 Relaciones y detalle": "🔗 Relationships and details",
    "Registros visibles": "Visible records",
    "Máximo registrado": "Highest recorded",
    "Valor máximo": "Maximum value",
    "Cambio reciente": "Recent change",
    "Evolución": "Trend",
    "¿Está mejorando o empeorando?": "Is it improving or declining?",
    "Cambio por segmento": "Change by segment",
    "¿Quién explica la subida o caída?": "Who drove the rise or fall?",
    "Contribución": "Contribution",
    "¿Quién aporta más al resultado?": "Who contributes most to the result?",
    "¿Cómo se reparte el total?": "How is the total distributed?",
    "¿Cuántos explican la mayor parte del total?": "How many account for most of the total?",
    "¿Cuántos casos hay en cada rango?": "How many records are in each range?",
    "¿Qué variables se mueven juntas?": "Which variables move together?",
    "Mejor en {medida} · {dimension}": "Best in {medida} · {dimension}",
    "Mayor volumen · {dimension}": "Highest volume · {dimension}",
    "¿Cómo se movió dentro de {mes}?": "How did it move in {mes}?",
    "Día": "Day",
    "Semana": "Week",
    "Trimestre": "Quarter",
    "Año": "Year",
    "Columna": "Column",
    "Media": "Mean",
    "Alta": "High",
    "Oportunidad": "Opportunity",
    "Canal": "Channel",
    "Part.": "Share",
    "Crecim.": "Growth",
    "Por qué y qué atacar · {mes} vs {anterior}": "Why it happened and what to tackle · {mes} vs {anterior}",
    "PROFUNDIZAR": "DRILL DOWN",
    "Del total al detalle": "From total to detail",
    "Explora el resultado paso a paso": "Explore the result step by step",
    "Contexto, sin acción inmediata": "Context",
    "Describe la situación; no hay nada que corregir aquí.":
    "Background information with no immediate action needed.",
    "EXPLICACIÓN": "EXPLANATION",
    "¿Por qué cambió?": "Why did it change?",
    "PERFIL DEL ARCHIVO": "FILE PROFILE",
    "Qué entendió el sistema": "How the app reads the file",
    "DECISIONES": "DECISIONS",
    "Qué conviene revisar": "What to review",
    "DESEMPEÑO": "PERFORMANCE",
    "Dónde está el mejor y peor resultado": "Where performance is highest and lowest",
    "Calculado con los datos actuales": "Based on the current data",
    "Más productivo": "Most productive",
    "Menos productivo": "Least productive",
    "EXPLORACIÓN": "EXPLORATION",
    "Más respuestas, menos interpretación manual": "Explore the results",
    "DIAGNÓSTICO": "DIAGNOSIS",
    "Qué está moviendo el resultado": "What's driving the result",
    "GRÁFICOS INTELIGENTES": "SUGGESTED CHARTS",
    "Las preguntas que este Excel sí puede responder": "Questions this workbook can answer",
    "INTELIGENCIA GEOGRÁFICA": "GEOGRAPHIC ANALYSIS",
    "DETALLE": "DETAIL",
    "Tabla para tomar decisiones": "Data for decisions",
    "Variación del último periodo frente al anterior: {cambio}%.":
    "Change from the previous period: {cambio}%.",
    "participación promedio": "average share",
    "▲ crece · ▬ estable · ▼ cae": "▲ up · ▬ steady · ▼ down",
    "Color de la barra: de rojo, lejos de la meta, a verde, la cumple":
    "Bar color: red is far below goal and green is on goal",
    "Promedio {parte}%: arriba pesan más que el promedio, abajo pesan menos":
    "Average {parte}%: larger shares above this line, smaller shares below.",
    "Qué lo mueve": "What drives it",
    "Jugada": "Play",
    "«{nombre}» es el nombre oficial del municipio": "“{nombre}” is the municipality's official name",
    "se parece a «{nombre}», que aparece en {cantidad} filas":
    "resembles “{nombre}”, which appears in {cantidad} rows",
}
