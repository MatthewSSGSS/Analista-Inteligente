"""Textos de esta sección del panel."""

TEXTOS = {
    "{nodo}: {meta} vs {suma}": "{nodo}: {meta} vs {suma}",

    "Por día": "Per day",
    "Jefe": "Manager",
    "jefe": "manager",
    "Supervisor": "Supervisor",
    "supervisor": "supervisor",
    "Agente": "Sales rep",
    "agente": "sales rep",
    "PDV": "Store",
    "pdv": "store",
    "regiones": "regions",
    "jefes": "managers",
    "supervisores": "supervisors",
    "agentes": "sales reps",
    "PDV{plural}": "stores{plural}",
    "puntos de venta": "stores",
    "PDV (nombre)": "Store (name)",
    "región": "region",
    "{nivel} (código / cédula)": "{nivel} (code / ID)",
    "{nivel} (nombre)": "{nivel} (name)",
    "Código PDV": "Store code",
    "Código M.": "Store code",
    "Resultado (ventas / avance)": "Actuals (sales / progress)",
    "Ciudad / municipio": "City / municipality",
    "Dato adicional": "Additional field",
    "Presupuesto": "Budget",
    "presupuesto": "budget",
    "Vende al mes": "Monthly sales",
    "Puntos de venta": "Stores",
    "Población": "Population",
    "Meta sugerida": "Suggested goal",
    "Metas sugeridas": "Suggested goals",
    "Origen de la meta": "Goal source",
    "Esperado hoy": "Expected by today",
    "Proyección cierre": "Forecast close",
    "Cumplimiento proyectado": "Forecast attainment",
    "Proyección al cierre": "Forecast close",
    "Faltante por día": "Gap per day",
    "Compartido": "Shared",
    "Compartido con otro superior": "Shared with another manager",
    "Cuántos": "Count",
    "Algo atrasados": "Slightly behind",
    "Atrasados": "Behind",
    "Puesto": "Rank",
    "— Todos —": "— All —",
    "🟢 Al día": "🟢 On track",
    "🟢 Cumplió": "🟢 Goal met",
    "🟡 Algo atrasado": "🟡 Slightly behind",
    "🔴 Lejos": "🔴 Well behind",
    "Estructura comercial ({n} archivo)": "Commercial structure ({n} file)",
    "Estructura comercial ({n} archivos)": "Commercial structure ({n} files)",
    "Estructura comercial cruzada": "Merged commercial structure",
    "estructura ({niveles})": "structure ({niveles})",
    "{primero}, {segundo}": "{primero}, {segundo}",
    "{primero} · {segundo}": "{primero} · {segundo}",
    "resultados": "actuals",
    "declarada": "set in the file",
    "metas": "goals",
    "lo que ha vendido": "past sales",
    "cuántos puntos de venta tiene": "store count",
    "la población de sus municipios": "municipal population",
    "metas_sugeridas_{nivel}.csv": "suggested_goals_{nivel}.csv",
    "informe_estructura.xlsx": "structure_report.xlsx",
    "estructura_{nivel}.csv": "structure_{nivel}.csv",
    "Cómo se supo": "Evidence",
    "Es": "Role",
    "supuesto": "inferred",

    'Código PDV (Código M.)': 'Store code',
    'PDV (nombre)': 'Store (name)',
    'Región (código)': 'Region (code)',
    'código / cédula': 'code / ID',
    'La {rol} de {valor2} «{nodo}» viene distinta en dos archivos ({valor4} y {valor5}): se usa la '
    'primera.': (
        'The {rol} for {valor2} “{nodo}” differs between files ({valor4} and {valor5}). The first value '
        'is used.'
    ),
    'Los archivos no traen ninguna tabla con datos.': 'The files contain no data tables.',
    'No se reconoció ninguna columna de la estructura (jefe, supervisor, agente, PDV o código del '
    'punto) en los archivos. Revisa «lo que entendí» y marca las columnas a mano.': (
        'No structure columns were recognized (manager, supervisor, rep, store or store code). Review the '
        'column mapping and assign the roles manually.'
    ),
    'no se usa (no trae columnas de la estructura)': 'unused (no structure columns)',
    '{valor1} {valor2} no tienen {valor3} ni ningún superior asignado en los archivos: sus resultados '
    'no suman a ningún equipo.': (
        '{valor1} {valor2} have no {valor3} or other manager in the files. Their actuals aren\'t included '
        'in any team\'s total.'
    ),
    '{valor1} {valor2} están con más de un superior a la vez. Sus resultados cuentan completos para '
    'cada uno, así que la suma de los equipos puede superar el total.': (
        '{valor1} {valor2} report to more than one manager. Their actuals count in full for each team, so '
        'the team totals may exceed the overall total.'
    ),
    '{valor1} {valor2} están en la estructura pero no tienen ningún resultado en los archivos: quedan '
    'en cero.': (
        '{valor1} {valor2} appear in the structure and have no results in the files. Their actuals are '
        'zero.'
    ),
    '{valor1} {valor2} no tienen meta asignada.': '{valor1} {valor2} have no assigned goal.',
    '{valor1} nombre(s) de {valor2} aparecen con más de un código: se tratan como personas o puntos '
    'distintos.': (
        '{valor1} {valor2} names appear with multiple codes. Each code is treated as a separate person or '
        'store.'
    ),
    'La meta de {valor1} {valor2} no es igual a la suma de la meta de sus {valor3} (meta declarada vs '
    'suma).': (
        'The goal for {valor1} {valor2} differs from the combined goal of their {valor3} (declared goal '
        'vs sum).'
    ),
    'suma de {valor1}': 'sum of {valor1}',
    'Tabla armada cruzando: {valor1}.': 'Table built by joining: {valor1}.',
    'Sin meta actual: la sugerida es un punto de partida': (
        'No current goal. The suggested goal is a starting point'
    ),
    'Meta alta para su potencial ({r:+.0%})': 'Goal above potential ({r:+.0%})',
    'Meta baja para su potencial ({r:+.0%})': 'Goal below potential ({r:+.0%})',
    'En línea con su potencial': 'In line with potential',
    'Cómo se repartió: ': 'How the goal was allocated: ',
    '**{w:.0%}** según {valor2}': '**{w:.0%}** based on {valor2}',
    'Se reparten **{valor1}** entre los {valor2} {valor3}': '**{valor1}** is divided among {valor2} {valor3}',
    ' de {valor1}.': ' reporting to {valor1}.',
    'Meta alta para su potencial: ': 'Goals above potential: ',
    'Meta baja para su potencial: ': 'Goals below potential: ',
    'El archivo no trae ventas por mes: el reparto no usa lo que ha vendido cada uno.': (
        'The file has no monthly sales, so the allocation uses the other available factors.'
    ),
    'Sube los archivos en «🧰 Herramientas avanzadas › 🏢 Estructura comercial» para empezar.': (
        'Upload files under “🧰 Advanced tools › 🏢 Commercial structure” to get started.'
    ),
    'Con los filtros actuales no queda nadie de la estructura a la vista.': (
        'The active filters leave no one in the structure.'
    ),
    '{valor1} archivos cruzados': '{valor1} files joined',
    ' · datos al {fecha} (día {dia} de {dias_mes})': (
        ' · data through {fecha} (day {dia} of {dias_mes})'
    ),
    'Los archivos traen varios meses: el cumplimiento se mide sobre {fecha:%m/%Y}, el mes de los '
    'datos más recientes (la meta es mensual).': (
        'These files span several months. Attainment uses {fecha:%m/%Y}, the month with the latest data, '
        'because goals are monthly.'
    ),
    'Medir por': 'Measure by',
    'La meta se compara contra esta medida.': 'Compare the goal with this measure.',
    'Los archivos no traen una columna de resultados (ventas, avance…): se muestran solo metas.': (
        'The files have no actuals column. Only goals are shown.'
    ),
    'Buscar {valor1}': 'Search for a {valor1}',
    'Escribe parte del nombre, el código o la cédula.': 'Enter part of a name, code or ID.',
    'La estructura va en **{valor1}** de su meta': 'The structure is at **{valor1}** of goal',
    ' (lo normal hoy: {valor1})': ' ({valor1} expected by today)',
    '; {atrasados} de {valor2} {plural} van atrasados.': '; {atrasados} of {valor2} {plural} are behind.',
    '{valor1} {plural} con {valor3} de {valor4}.': '{valor1} {plural} with {valor3} in {valor4}.',
    'La estructura comercial.': 'Commercial structure.',
    'Estructura comercial · {cadena}': 'Commercial structure · {cadena}',
    'de la meta': 'of goal',
    'Real ({medida})': 'Actual ({medida})',
    'debería ir en {valor1}': 'expected at {valor1}',
    '{atrasados} atrasados': '{atrasados} behind',
    '🎯 Metas sugeridas': '🎯 Suggested goals',
    'repartir una meta según el potencial de cada uno': 'allocate a goal based on each member\'s potential',
    'Repartir entre': 'Allocate among',
    'De qué {valor1}': 'Which {valor1}',
    'Todos los {valor1}': 'All {valor1}',
    '⚖️ Cuánto pesa cada factor y cuánto repartir': '⚖️ Factor weights and total goal',
    'Meta a repartir (vacío = la meta actual)': 'Goal to allocate (leave blank to use the current goal)',
    'la meta actual': 'the current goal',
    'No hay con qué repartir: hacen falta al menos dos y un factor que los distinga (ventas por mes, '
    'puntos de venta o ciudad).': (
        'Allocation needs at least two members and a factor that distinguishes them (monthly sales, '
        'stores or city).'
    ),
    'meta actual {valor1} · {Lectura}': 'current goal {valor1} · {Lectura}',
    'Meta sugerida por {valor1}': 'Suggested goal by {valor1}',
    'la barra es la sugerida · a la derecha, cuánto se aparta la meta actual': (
        'The bar shows the suggested goal and the right-hand figure shows how far the current goal differs'
    ),
    '📋 El reparto completo, en tabla': '📋 Full allocation table',
    '⬇️ Descargar el reparto (CSV)': '⬇️ Download the allocation (CSV)',
    '⚙️ Preparar el informe de la estructura (Excel)': '⚙️ Prepare the structure report (Excel)',
    '⬇️ Descargar el informe de la estructura': '⬇️ Download the structure report',
    'Una hoja por nivel con real, meta, cumplimiento, lo que debería llevar hoy, proyección y '
    'semáforo; las metas sugeridas y lo que no cruzó.': (
        'One sheet per level with actuals, goal, attainment, expected pace, forecast and status, plus '
        'suggested goals and unmatched records.'
    ),
    '✅ Todo cruzó: cada punto y cada persona quedó con su cadena de mando.': (
        '✅ All matched. Every store and person has a reporting line.'
    ),
    '⚠️ Lo que no cruzó o no cuadra ({valor1})': '⚠️ Unmatched records or discrepancies ({valor1})',
    'ℹ️ Notas del cruce ({valor1})': 'ℹ️ Join notes ({valor1})',
    'Ej.: ': 'E.g.: ',
    '🔍 Lo que entendí de cada archivo': '🔍 Column mapping by file',
    'Si alguna columna quedó mal, cámbiala y pulsa «Volver a cruzar». Lo que diga «(supuesto)» se '
    'dedujo sin que el encabezado lo dijera.': (
        'Correct any column role, then select “Rejoin files”. A role marked “inferred” was inferred from '
        'the data.'
    ),
    '**{valor1}** · hoja {valor2} · {valor3} filas — se usa como: {valor4}': (
        '**{valor1}** · sheet {valor2} · {valor3} rows — used for: {valor4}'
    ),
    'por el encabezado o los datos': 'from the header or data',
    '🔁 Volver a cruzar': '🔁 Rejoin files',
    'No se pudo cruzar con esos cambios: {exc}': 'The files couldn\'t be joined with these changes: {exc}',
    'Puesto (de {de})': 'Rank (of {de})',
    'Entre los {de} de este grupo, no solo los que se ven arriba.': 'Rank among all {de} members of this group.',
    'Real ÷ meta del mes.': 'Actual ÷ monthly goal.',
    'Cumplimiento con que cerraría el mes a este ritmo.': 'Expected attainment at this pace by month end.',
    'Meta × día {dia} de {dias_mes}: lo que debería llevar hoy para cumplir.': (
        'Goal × day {dia} of {dias_mes}: the expected actual by today to stay on track.'
    ),
    'Compartido': 'Shared',
    'Parte del real que viene de alguien que también está con otro superior: cuenta completa para '
    'ambos.': (
        'Actuals from members who also report to another manager count in full for both.'
    ),
    'No hay nadie en este nivel con los filtros actuales.': 'No one at this level matches the active filters.',
    'Ordenado del que va peor al que va mejor · clic en una fila para abrirla': (
        'Ordered from lowest to highest performance · select a row to open it'
    ),
    '⬇️ Descargar esta tabla (CSV)': '⬇️ Download this table (CSV)',
    'meta {valor1}': 'goal {valor1}',
    ' · debería ir en {valor1}': ' · expected at {valor1}',
    'sin meta para este nivel': 'no goal at this level',
    'Atrasados': 'Behind',
    '{rojos} de {valor2}': '{rojos} of {valor2}',
    'Cómo va cada {valor1}': 'Performance by {valor1}',
    'Depende de {valor1} cadenas de mando a la vez: sus resultados cuentan completos para cada una.': (
        'Reports through {valor1} lines at once. Actuals count in full for each.'
    ),
    '↩️ Ver todos': '↩️ Show everyone',
    'No tiene resultados con los filtros actuales.': 'No results match the active filters.',
    '{valor1}.º de {valor2} {valor3}': 'Rank {valor1} of {valor2} {valor3}',
    '{valor1} a este ritmo': '{valor1} at this pace',
    '{valor1} por unidad lograda': '{valor1} per unit achieved',
    'Presupuesto': 'Budget',
    '{valor1} por día': '{valor1} per day',
    'Su meta declarada ({valor1}) no es igual a la suma de la de sus {hijos} ({valor3}): diferencia '
    'de {valor4}.': (
        'The declared goal ({valor1}) differs from the sum of the goals of their {hijos} ({valor3}) by '
        '{valor4}.'
    ),
    'De su real, {valor1} viene de gente que también está con otro superior.': (
        'Of the actuals, {valor1} comes from members who also report to another manager.'
    ),
    'Sus {valor1}': 'Their {valor1}',
    'Sin meta para este {valor1}: se muestra solo su resultado.': (
        'This {valor1} has no goal. Only actuals are shown.'
    ),
    'Cumplió: lleva {valor1} de la meta.': 'Goal met: at {valor1} of goal.',
    'Lleva {valor1} de la meta; le faltan {valor2}.': 'At {valor1} of goal, with {valor2} to go.',
    'Lleva {valor1} de la meta al día {dia} de {dias_mes} (debería ir en {valor4}). A este ritmo '
    'cerraría en {valor5}.': (
        'At {valor1} of goal on day {dia} of {dias_mes} (expected at {valor4}). At this pace, the month '
        'would close at {valor5}.'
    ),
    ' Para cumplir necesita {valor1} por día los {valor2} días que quedan.': (
        ' To meet the goal, {valor1} is needed per day over the remaining {valor2} days.'
    ),
    ' Ya cumplió la meta del mes.': ' The monthly goal has already been met.',
    'Este punto no tiene registros de resultados en los archivos.': 'This store has no results in the files.',
    'Sus registros': 'Store records',
    'Puesto (de {valor1})': 'Rank (of {valor1})',
    'Lo normal a hoy (días del mes)': 'Expected by today (calendar days)',
    'Cómo va cada nivel': 'Performance by level',
    'Del total de cada nivel, cuántos van al día, algo atrasados y atrasados frente a lo que deberían '
    'llevar hoy. El detalle de cada uno, en su hoja.': (
        'Counts at each level by status against the expected pace. See each level\'s sheet for details.'
    ),
    '{valor1} · del que va peor al que va mejor': '{valor1} · from lowest to highest performance',
    '{valor1} {valor2} · el puesto es entre todos los del nivel': (
        '{valor1} {valor2} · rank among all members at this level'
    ),
    'Metas sugeridas': 'Suggested goals',
    'Metas sugeridas según el potencial de cada uno': 'Suggested goals based on each member\'s potential',
    'Cada nivel reparte su meta actual entre sus miembros, por lo que han vendido, sus puntos de '
    'venta y la población de sus municipios': (
        'Each level splits its current goal among its members using sales, store counts and municipal '
        'population'
    ),
    'No hay con qué repartir: hacen falta al menos dos por nivel y un factor que los distinga.': (
        'Allocation needs at least two members at a level and a factor that distinguishes them.'
    ),
    'Lo que no cruzó': 'Unmatched records',
    'Lo que no cruzó o no cuadra': 'Unmatched records or discrepancies',
    '{valor1} aviso(s) del cruce': '{valor1} join notice(s)',
    '🟡 Aviso': '🟡 Warning',
    'ℹ️ Nota': 'ℹ️ Note',
    'Todo cruzó: cada punto y cada persona quedó con su cadena de mando.': (
        'All matched. Every store and person has a reporting line.'
    ),
}
