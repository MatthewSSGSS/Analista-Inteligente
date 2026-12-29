"""Textos de esta sección del panel."""

TEXTOS = {
    (
        "Eres el analista del panel de una empresa. Para cualquier cifra usa SIEMPRE una herramienta y "
        "nunca inventes números. Mide a cada uno contra su meta o su propia historia, nunca por tamaño; "
        "no compares un mes a medias contra uno completo; posiciones y promedios sobre el grupo completo. "
        "Responde corto, para un gerente, con la conclusión primero, las cifras que la sostienen y qué hacer; "
        "si los datos no alcanzan, dilo. No calcules cifras: usa las herramientas. "
        "Responde en español. Escribe los conteos enteros con puntos de miles (1.088 registros) y conserva "
        "el punto decimal en cifras cortas (6.4K, 243.8M). Resumen del contexto: {contexto}"
    ): (
        "You are the analyst for a company's dashboard. ALWAYS use a tool for any figure and never make up "
        "numbers. Judge each one against their own goal or history, never by size; never compare a month in "
        "progress with a complete one; ranks and averages are across the full group. Keep the answer brief, "
        "for a manager: lead with the conclusion, then the figures behind it and what to do; if the data is "
        "not enough, say so. Do not calculate figures: use the tools. Respond in English. Use commas for thousands (1,088 records) and a decimal point. Context: {contexto}"
    ),
    "Resumen del mes en curso.": "Summarize the month in progress.",
    "Compara semanas, últimos 7 o 30 días, mes, trimestre o año.":
        "Compare weeks, the last 7 or 30 days, months, quarters or years.",
    "Ordena el grupo por cumplimiento de su meta o, sin meta, por su historia. Nunca por volumen.":
        "Rank the group by attainment or, without a goal, by their own history. Never by volume.",
    "Explica las causas del cambio, opcionalmente para una persona o segmento.":
        "Explain the drivers of change for the full group, one person or one segment.",
    "Devuelve hallazgos a fondo; puedes filtrar por una persona o segmento.":
        "Return deep dive findings, optionally filtered by person or segment.",
    "Muestra oportunidades y acciones priorizadas.": "Show prioritized opportunities and actions.",
    "Consulta la proyección de la cifra principal.": "Get the forecast for the main metric.",
    "Propone metas del próximo mes por potencial, con realismo.":
        "Suggest realistic goals for next month based on potential.",
    "Simula un ajuste porcentual global o por persona, o llevar al grupo a su mediana de cumplimiento.":
        "Simulate a percentage adjustment overall or for a person, or raise the group to median attainment.",
    "Porcentaje, por ejemplo 15 para subir 15 % o -10 para bajar 10 %.":
        "Percentage, such as 15 for a 15% increase or -10 for a 10% decrease.",
    "Consulta una persona, zona, producto u otro elemento.": "Look up a person, zone, product or other item.",
    "Serie mensual, opcionalmente de un segmento.": "Get the monthly series, optionally for one segment.",
    "Compara dos o más valores de la misma dimensión.": "Compare two or more values in one dimension.",
    "Analiza clientes dormidos, nuevos y en riesgo; puede filtrar por responsable.":
        "Analyze dormant, new and at-risk customers, optionally filtered by owner.",
    "Prepara el mensaje del grupo o de una persona para enviar.": "Draft a message for the group or a person.",
    "Lee los compromisos guardados y los que vencieron.": "Review saved and overdue commitments.",
    "Compara el mes y el año corrido con el mismo corte del año pasado.":
        "Compare the month and year to date with the equivalent cutoff last year.",
    "Explica la composición del mes por producto, categoría o canal.":
        "Explain this month's mix by product, category or channel.",
    "Compara la mezcla de productos de cada persona con todo el equipo; opcionalmente filtra a una persona.":
        "Compare each person's product mix with the team's mix. Optionally filter to one person.",
    "Suma la cifra principal y cuenta registros con filtros de segmento y meses.":
        "Sum the main metric and count records for the selected segment and months.",
    "Explica qué datos, columnas, periodo y filtros usa el panel.":
        "Explain the data, columns, time period and filters used by the board.",

    "No pude obtener una conclusión con los datos disponibles.":
        "I couldn't draw a conclusion from the available data.",
    "Consulta": "Query",
    "La IA no respondió ({razon}); te respondo con el modo básico.":
        "The AI didn't respond ({razon}). This answer uses private mode.",
    "Sin IA": "No AI",
    "Ollama local": "Local Ollama",
    "Otro compatible": "Other compatible provider",
    "Consulté: {consultas}": "I checked: {consultas}",
    "Filtros activos: {filtros}.": "Active filters: {filtros}.",
    "Filtros activos: ninguno.": "Active filters: none.",
    "mejor": "best",
    "peor": "worst",
    "alcanzable": "achievable",
    "exigente": "stretch",
    "improbable": "unlikely",
    "sin historia": "no history",
    "Nuevo": "New",
    "Recuperado": "Won back",
    "Dormido": "Dormant",
    "En riesgo": "At risk",
    "Perdido": "Lost",
    "Fiel": "Loyal",

    'No pude completar la consulta': 'I couldn\'t complete the query',
    'El panel no devolvió información para esta consulta.': 'The board returned no information for this query.',
    'No pude calcular esto con los datos actuales.': 'I couldn\'t calculate this with the current data.',
    'Tablero del mes': 'Monthly board',
    'Llevamos {valor} en el periodo.': 'The total for the period is {valor}.',
    'No hay mes en curso porque los datos no tienen una fecha utilizable.': (
        'There is no month in progress because the data has no usable date.'
    ),
    'No encontré una dimensión con la que desglosar el grupo.': (
        'I couldn\'t find a dimension to break down the group.'
    ),
    'No hay datos para comparar por {valor1}.': 'There\'s no data to compare by {valor1}.',
    'Los {valor1} que van {etiqueta}, de {total} por {valor4}.': (
        'The {valor1} doing {etiqueta}, out of {total} by {valor4}.'
    ),
    '{al_dia} de {valor2}': '{al_dia} of {valor2}',
    'No hay meta ni historia comparable; las cifras no permiten ordenar el desempeño.': (
        'There\'s no goal or comparable history to rank performance.'
    ),
    '**{nombre}**: {valor2} de su meta (lo normal hoy: {valor3}) · {valor4} de {valor5}': (
        '**{nombre}**: {valor2} of goal ({valor3} expected by today) · {valor4} of {valor5}'
    ),
    '**{nombre}**: {v:+.0%} vs el mes pasado al mismo día · {valor3}': (
        '**{nombre}**: {v:+.0%} vs the same day last month · {valor3}'
    ),
    '**{nombre}**: sin meta ni comparación histórica · {valor2}': (
        '**{nombre}**: no goal or comparable history · {valor2}'
    ),
    '{valor1} de {valor2}': '{valor1} of {valor2}',
    'Cambio frente al mes anterior al mismo día': 'Change vs the same day last month',
    'Volumen; sin meta ni historia comparable': 'Volume; no goal or comparable history',
    'Quiénes van {etiqueta} · por {valor2}': 'Who is doing {etiqueta} · by {valor2}',
    'Quién va mejor y peor': 'Who\'s ahead and behind',
    'Comparar periodos': 'Compare periods',
    'No hay fechas suficientes para ese periodo.': 'There aren\'t enough dates for that period.',
    'Los dos periodos no tienen datos comparables.': 'The two periods have no comparable data.',
    'Por qué pasó': 'Why it happened',
    'No hay dos meses completos para comparar.': 'There aren\'t two complete months to compare.',
    '**{valor1}**: {valor2} ({peso:.0f} % del cambio)': '**{valor1}**: {valor2} ({peso:.0f}% of the change)',
    'Causa': 'Driver',
    'Dentro, sobre todo {valor1} ({valor2}).': 'Within that group, mostly {valor1} ({valor2}).',
    'Lo compensó en parte: {compensaron}': 'This was partly offset by {compensaron}',
    'No hay información suficiente para revisar los hallazgos.': (
        'There\'s too little information to review findings.'
    ),
    'Hallazgos a fondo': 'Deep dive findings',
    'No hay oportunidades disponibles para recomendar.': 'There are no opportunities to recommend.',
    ' (vale {valor1} al mes)': ' (worth {valor1} per month)',
    'No hay oportunidades priorizadas.': 'There are no prioritized opportunities.',
    'No hay fecha, cifra y dimensión suficientes para repartir metas.': (
        'Assigning goals requires dates, a measure and a dimension.'
    ),
    'No encontré a «{nombre}» en las metas sugeridas.': 'I couldn\'t find “{nombre}” in the suggested goals.',
    '{nombre}: sugerida {valor2} · {por_que} · realismo: {realismo}.': (
        '{nombre}: suggested goal {valor2} · {por_que} · feasibility: {realismo}.'
    ),
    'No hay una serie con fecha suficiente para proyectar.': 'There\'s too little dated history to forecast.',
    'No hay un mes en curso para simular.': 'There is no month in progress to simulate.',
    'Simulación': 'Simulation',
    'El mes ya cerró; no hay días restantes que simular.': (
        'The month has closed and there are no days left to simulate.'
    ),
    'No encontré la dimensión «{col}» en los datos.': 'I couldn\'t find the dimension “{col}” in the data.',
    'No encontré a «{valor}» en los datos.': 'I couldn\'t find “{valor}” in the data.',
    '**{valor}** · por {valor2}.': '**{valor}** · by {valor2}.',
    '{valor1} de su meta (lo normal hoy: {valor2}) · {valor3} de {valor4}': (
        '{valor1} of goal ({valor2} expected by today) · {valor3} of {valor4}'
    ),
    '{valor1} · variación vs mes anterior: {var_anterior:+.0%}': (
        '{valor1} · change vs previous month: {var_anterior:+.0%}'
    ),
    '{valor1} en el periodo': '{valor1} in the period',
    'Puesto: {idx}.º de {valor2} del grupo.': 'Rank: {idx} of {valor2} in the group.',
    'Últimos meses completos: ': 'Latest complete months: ',
    'Ficha · {valor}': 'Profile · {valor}',
    'Ficha': 'Profile',
    'No encontré la dimensión «{col}».': 'I couldn\'t find the dimension “{col}”.',
    'No hay meses completos con cifra para mostrar.': 'There are no complete months with figures to show.',
    'Últimos {valor1} meses completos{desc}: ': 'Latest {valor1} complete months{desc}: ',
    'Mejor mes: {valor1}, {valor2}; peor: {valor3}, {valor4}.': (
        'Best month: {valor1}, {valor2}; worst: {valor3}, {valor4}.'
    ),
    'Promedio de los últimos 3: {valor1}; los 3 anteriores: {valor2}': (
        'Average for the last 3 months: {valor1}; previous 3: {valor2}'
    ),
    'Mismo mes del año pasado ({valor1}): {valor2}.': 'Same month last year ({valor1}): {valor2}.',
    '{valor1} va a medias: {valor2}; no se compara con meses completos.': (
        '{valor1} is in progress: {valor2}; it is evaluated separately from complete months.'
    ),
    'No hay al menos dos elementos comparables en esa dimensión.': (
        'There aren\'t two comparable items in that dimension.'
    ),
    '{numero:.0f} %': '{numero:.0f}%',
    '{cumplimiento:.0f} %': '{cumplimiento:.0f}%',
    'Cambio frente a su último mes completo comparable': 'Change vs its last comparable complete month',
    '{valor1:.0f} % del grupo; sin historia comparable': '{valor1:.0f}% of the group; no comparable history',
    'Comparación · por {valor1}': 'Comparison · by {valor1}',
    'Este archivo no trae una columna de clientes (cliente, punto de venta o cuenta).': (
        'This file has no customer, point-of-sale or account column.'
    ),
    'No hay historia suficiente para analizar a los clientes.': (
        'There\'s too little history to analyze customers.'
    ),
    'No encontré una columna de responsable para filtrar los clientes.': (
        'I couldn\'t find an owner column to filter customers.'
    ),
    'No encontré clientes a cargo de «{valor_responsable}».': (
        'I couldn\'t find any customers assigned to “{valor_responsable}”.'
    ),
    'No hay historia suficiente para «{valor_responsable}».': (
        'There\'s too little history for “{valor_responsable}”.'
    ),
    ' Responsable: {valor_responsable}.': ' Owner: {valor_responsable}.',
    'sin responsable': 'no owner',
    '**{cliente}** · {nombre_resp} · {valor3} al mes · {que_decirle}': (
        '**{cliente}** · {nombre_resp} · {valor3} per month · {que_decirle}'
    ),
    'Nuevos: {nuevos}.': 'New: {nuevos}.',
    'El 20 % de los clientes concentra el {valor1:.0%} de la venta.': (
        'The top 20% of customers account for {valor1:.0%} of sales.'
    ),
    '{valor1} clientes': '{valor1} customers',
    ' · {valor1} al mes': ' · {valor1} per month',
    '{valor1} al mes en juego': '{valor1} per month at stake',
    'Sin valor mensual en juego': 'No monthly value at stake',
    'El archivo no tiene una fecha para preparar el mensaje del día.': (
        'The file has no date for preparing today\'s message.'
    ),
    'No hay datos suficientes para preparar mensajes de este corte.': (
        'There\'s too little data to prepare messages for this period.'
    ),
    'No encontré a «{valor}» en los mensajes del grupo.': 'I couldn\'t find “{valor}” in the group messages.',
    'Mensaje para {nombre}': 'Message for {nombre}',
    'No hay datos del año pasado para comparar.': 'There is no data from last year to compare.',
    'mismo día': 'same day',
    'El mes va en {variacion_mes:+.0%} frente al mismo mes del año pasado ({corte}).': (
        'The month is {variacion_mes:+.0%} vs the same month last year ({corte}).'
    ),
    'El año corrido va en {variacion_anio:+.0%} frente al mismo corte del año pasado.': (
        'Year to date is {variacion_anio:+.0%} vs the same point last year.'
    ),
    'Frente al año pasado': 'Vs last year',
    'No hay varias categorías con movimiento este mes para mostrar la mezcla.': (
        'There aren\'t multiple active categories to show this month\'s mix.'
    ),
    'La mezcla disponible se calcula por {valor1}; no hay lectura de {dimension}.': (
        'The mix is available by {valor1}. There\'s no breakdown for {dimension}.'
    ),
    '{nombre}: {part_txt} del mes': '{nombre}: {part_txt} of the month',
    ' · {var} frente al mes anterior al mismo día': ' · {var} vs the same day last month',
    'Mezcla · por {valor1}': 'Mix · by {valor1}',
    '{valor} no pertenece a la dimensión de personas de esta comparación.': (
        '{valor} isn\'t in the selected people dimension.'
    ),
    'No detecté una brecha de mezcla que pese para {valor1} en este periodo.': (
        'I found no material mix gap for {valor1} in this period.'
    ),
    '{que_hacer} · {valor} al mes': '{que_hacer} · {valor} per month',
    '{parte:.0%} frente al {parte_grupo:.0%} del equipo': '{parte:.0%} vs {parte_grupo:.0%} for the team',
    'Brechas de mezcla': 'Mix gaps',
    ' en {valor1}': ' in {valor1}',
    ' de {valor1} a {valor2}': ' from {valor1} to {valor2}',
    '{valor1}{valor2} de {valor3}{cuando} ({valor5} registros).': (
        '{valor1}{valor2} of {valor3}{cuando} ({valor5} records).'
    ),
    '{valor1} vs {valor2} con los mismos filtros: {valor3} vs {valor4}.': (
        '{valor1} vs {valor2} with the same filters: {valor3} vs {valor4}.'
    ),
    'Venció: {valor1} · {valor2} · {valor3}': 'Overdue: {valor1} · {valor2} · {valor3}',
    'No hay compromisos vencidos.': 'There are no overdue commitments.',
    'El archivo no tiene una fecha utilizable.': 'The file has no usable date.',
    'Periodo: de {valor1} a {valor2}.': 'Period: from {valor1} to {valor2}.',
    'Se usan {valor1} registros y {valor2} columnas.': 'Using {valor1} records and {valor2} columns.',
    'Cifra principal: {valor1} · {cifra}.': 'Main metric: {valor1} · {cifra}.',
    'Filtros activos: ': 'Active filters: ',
    'No conozco la herramienta «{nombre}».': 'I don\'t recognize the tool “{nombre}”.',
    'No encontré a «{quien}» en los datos.': 'I couldn\'t find “{quien}” in the data.',
    'No reconocí la dimensión «{dimension}».': 'I didn\'t recognize the dimension “{dimension}”.',
    'Indica al menos dos valores de la misma dimensión para comparar.': (
        'Enter at least two values from the same dimension to compare.'
    ),
    'Los valores indicados no pertenecen a una misma dimensión.': 'The values are from different dimensions.',
    'No encontré a «{responsable}» en los datos.': 'I couldn\'t find “{responsable}” in the data.',
    'No encontré a «{segmento}» en los datos.': 'I couldn\'t find “{segmento}” in the data.',
    'No encontré «{valor1}» en los datos.': 'I couldn\'t find “{valor1}” in the data.',
    'No pude interpretar los argumentos de esta consulta.': 'I couldn\'t interpret the inputs for this query.',
    'Consulté: ': 'I checked: ',
    'Ver en el panel: {vista}': 'View on the board: {vista}',
    'Asistente · modo privado': 'Assistant · private mode',
    'Responde con las cifras del panel ({valor1} registros visibles con los filtros activos). Sin IA: '
    'nada sale de este equipo.': (
        'Answers use figures from the board ({valor1} records match the active filters). AI is off and '
        'all data stays on this device.'
    ),
    'Asistente · con IA ({proveedor} · {modelo})': 'Assistant · AI mode ({proveedor} · {modelo})',
    'Responde con las cifras del panel ({valor1} registros visibles con los filtros activos). La IA '
    'solo recibe los resultados de las consultas del panel, nunca las filas del archivo.': (
        'Answers use figures from the board ({valor1} records match the active filters). The AI only '
        'receives query results from the board. File rows stay on this device.'
    ),
    'Pregúntale en tus palabras.': 'Ask in your own words.',
    'Pregúntale a tus datos…': 'Ask your data…',
    'Consultando el panel…': 'Checking the board…',
    '**Puedes empezar por aquí**': '**Start here**',
    'Preguntas basadas en las cifras y columnas de este archivo.': (
        'Questions based on this file\'s figures and columns.'
    ),
    '💡 Ideas para preguntar': '💡 Question ideas',
    '⚙️ Conectar una IA (opcional)': '⚙️ Connect an AI provider (optional)',
    'Proveedor': 'Provider',
    'Modelo o despliegue': 'Model or deployment',
    'Clave': 'Key',
    'Versión de API': 'API version',
    'Con Azure OpenAI de tu empresa, los datos quedan en su nube. Ollama corre en este equipo.': (
        'With your company\'s Azure OpenAI, data stays in its cloud. Ollama runs on this device.'
    ),
    'Guardar configuración': 'Save settings',
    'Limpiar conversación': 'Clear conversation',
    'sin fechas utilizables': 'no usable dates',
    '{valor1} a {valor2}': '{valor1} to {valor2}',
    'Cifra principal: {valor1}. Periodo: {periodo}. Registros: {valor3}. Dimensiones disponibles: '
    '{valor4}.': (
        'Main metric: {valor1}. Period: {periodo}. Records: {valor3}. Available dimensions: {valor4}.'
    ),
    '¿Quién va peor?': 'Who is behind?',
    '¿Qué hago esta semana?': 'What should I do this week?',
    '¿Cómo cerramos el mes?': 'How will we close the month?',
    '¿Qué clientes dejaron de comprar?': 'Which customers stopped buying?',
    '¿Cómo vamos frente al año pasado?': 'How are we doing vs last year?',
    '¿Cómo va {nombre}?': 'How is {nombre} doing?',
    '¿Qué pasa si {nombre} sube 10 %?': 'What if {nombre} sells 10% more?',
    '¿Quién va mejor?': 'Who is doing well?',
    '¿Qué es lo más importante?': 'Anything important?',
    '¿Qué datos estoy usando?': 'What data am I using?',
}
