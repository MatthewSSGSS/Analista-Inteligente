"""Textos de los informes HTML: el de la selección, el de todo el Excel y el comparativo."""

TEXTOS = {
    # ── Piezas comunes ──
    'Sin clasificar': 'Unclassified',
    'Desviación estándar': 'Standard deviation',
    'Fecha y hora': 'Date and time',
    'Cómo leerlo': 'How to read it',
    '<b>Fuente</b> {fuente}': '<b>Source</b> {fuente}',
    '<b>Fuente</b> {ctx_h}': '<b>Source</b> {ctx_h}',
    '<b>Primer paso:</b> {pasos}': '<b>First step:</b> {pasos}',
    'Ver el plan completo →': 'See the full plan →',
    'Se cierra cuando…': 'Closed when…',
    'Mostrar una sección por pantalla (flechas para avanzar, Esc para salir)':
        'Show one section per screen (arrow keys to move, Esc to exit)',
    'Presentar': 'Present',
    'Anterior': 'Previous',
    'Siguiente': 'Next',
    'Salir': 'Exit',
    'Fila': 'Row',
    'Filtros': 'Filters',
    'Hojas': 'Sheets',
    'Libro': 'Workbook',
    'Contexto': 'Context',
    'Decisión': 'Decision',
    'Anexo': 'Appendix',
    'Alcance': 'Scope',
    'Generado': 'Generated',
    'Peso': 'Weight',
    'Hoy': 'Today',
    # ── Sobre este informe ──
    'columna «{nombre}»': 'column “{nombre}”',
    'columna «{etiqueta}»': 'column “{etiqueta}”',
    'columna «{etiqueta}», {mes_a} y {mes_b}': 'column “{etiqueta}”, {mes_a} and {mes_b}',
    'columna «{metrica}» por «{dims}», meses {etiqueta_a} y {etiqueta_b}':
        'column “{metrica}” by “{dims}”, months {etiqueta_a} and {etiqueta_b}',
    'columna «{metrica}» por «{canal}», {actual} frente a {anterior}':
        'column “{metrica}” by “{canal}”, {actual} vs {anterior}',
    '{columnas} por «{dim}»': '{columnas} by “{dim}”',
    '{metric_label} por «{dim_label}»': '{metric_label} by “{dim_label}”',
    ' y «{columna}»': ' and “{columna}”',
    'el último periodo frente al anterior': 'the latest period vs the previous one',
    'Sin periodo temporal detectado': 'No time period detected',
    'sin fechas en el archivo': 'no dates in the file',
    'Hoja «{hoja}» de {archivo}': 'Sheet “{hoja}” in {archivo}',
    'Hoja «{sheet}»': 'Sheet “{sheet}”',
    '{mes_b} frente a {mes_a}': '{mes_b} vs {mes_a}',
    'frente a {mes}': 'vs {mes}',
    'Sobre este informe': 'About this report',
    'Qué datos se usaron, cómo se midieron y cómo leer lo que sigue.':
        'Which data was used, how it was measured and how to read what follows.',
    'Qué contiene este informe': 'What this report contains',
    '📁 De dónde salen los datos': '📁 Where the data comes from',
    '📏 Qué se mide': '📏 What is measured',
    '🚦 Cómo leer los colores': '🚦 How to read the colors',
    'Ya está afectando el resultado: requiere acción ahora.': 'Already affecting the result: needs action now.',
    'Se está desviando: revisarlo antes de que crezca.': 'Drifting off course: check it before it grows.',
    'Margen de mejora que los datos permiten ver.': 'Room for improvement that the data shows.',
    "En las cifras, <b style='color:var(--pos)'>verde</b> es una mejora y <b style='color:var(--neg)'>rojo</b> un deterioro.":
        "In the figures, <b style='color:var(--pos)'>green</b> is an improvement and <b style='color:var(--neg)'>red</b> a decline.",
    'sumando todos los registros': 'by adding up all records',
    'como promedio de los registros': 'as the average of the records',
    'El indicador principal es <b>{metrica}</b>, calculado {como}.':
        'The main metric is <b>{metrica}</b>, calculated {como}.',
    'Para ver si mejora o empeora se compara el último mes con datos, <b>{mes_b}</b>, contra <b>{mes_a}</b>.':
        'To see whether it is improving, the last month with data, <b>{mes_b}</b>, is compared with <b>{mes_a}</b>.',
    'Los grupos se comparan por <b>{dim}</b> ({n_dim} valores distintos).':
        'Groups are compared by <b>{dim}</b> ({n_dim} distinct values).',
    'El archivo trae meta (<b>{meta_col}</b>): cumplimiento = resultado ÷ meta; 100% significa meta cumplida.':
        'The file includes a goal (<b>{meta_col}</b>): attainment = result ÷ goal; 100% means the goal was met.',
    'El archivo no tiene una métrica numérica principal.': 'The file has no main numeric metric.',
    # ── Resumen ──
    'Informe analítico': 'Analytical report',
    '{nombre_app} · Informe ejecutivo': '{nombre_app} · Executive report',
    'Informe ejecutivo — {sheet} · {filename}': 'Executive report — {sheet} · {filename}',
    'Resumen para decidir': 'Summary for decisions',
    'La conclusión primero: cómo va el resultado y qué conviene hacer.':
        'The conclusion first: how the result is doing and what to do about it.',
    'Qué atender primero': 'What to address first',
    'Semáforo de frentes': 'Status of priorities',
    'Arriba, cómo cerró el indicador principal en {mes_b} comparado con {mes_a}.':
        'At the top, how the main metric closed in {mes_b} compared with {mes_a}.',
    'Arriba, cómo cerró el indicador principal.': 'At the top, how the main metric closed.',
    ('Debajo, los tres frentes más urgentes que detectó el análisis: cada uno trae el dato que lo originó y el primer '
     'paso para atenderlo. El semáforo cuenta cuántos frentes hay de cada tipo.'):
        ('Below, the three most urgent priorities found by the analysis: each one shows the figure behind it and the '
         'first step to address it. The status panel counts how many priorities there are of each type.'),
    'el indicador': 'the metric',
    'El indicador': 'The metric',
    'el promedio': 'the average',
    'el periodo anterior': 'the previous period',
    '{metrica} pasó de {antes} en {mes_a} a {ahora} en {mes_b} ({que} de cada mes).':
        '{metrica} went from {antes} in {mes_a} to {ahora} in {mes_b} ({que} for each month).',
    'La variación es pequeña: menos del umbral que se considera un cambio real.':
        'The change is small: below the threshold considered a real change.',
    'Resultado de los {registros} registros.': 'Result across the {registros} records.',
    'El archivo no tiene fechas, así que no hay un periodo anterior contra el cual comparar.':
        'The file has no dates, so there is no previous period to compare with.',
    'Hay menos de dos meses con datos, así que todavía no hay contra qué comparar.':
        'There are fewer than two months with data, so there is nothing to compare with yet.',
    '{n} registros analizados': '{n} records analyzed',
    'con un total de {metrica} de {valor}': 'with total {metrica} of {valor}',
    'con un promedio de {metrica} de {valor}': 'with average {metrica} of {valor}',
    'repartidos en {unique_n} valores de {schema}': 'spread across {unique_n} values of {schema}',
    # ── Indicadores ──
    'Indicadores clave': 'Key indicators',
    'Indicador principal': 'Main metric',
    '{metrica} del periodo': '{metrica} for the period',
    'vs periodo anterior': 'vs previous period',
    'Frente crítico': 'Critical priority',
    'Las cifras generales de {metrica} en todo el periodo analizado ({periodo_corto}).':
        'The overall figures for {metrica} across the whole period analyzed ({periodo_corto}).',
    'Las cifras generales del periodo analizado.': 'The overall figures for the period analyzed.',
    'Las cifras generales y su evolución mes a mes.': 'The overall figures and how they evolved month by month.',
    ('Cada tarjeta dice debajo cómo se calculó su cifra. Los gráficos muestran la evolución mes a mes y cómo se '
     'reparte el resultado entre los grupos.'):
        ('Each card explains below how its figure was calculated. The charts show the month-by-month trend and how '
         'the result is split among the groups.'),
    'de los {n_registros} registros': 'across the {n_registros} records',
    'Suma de «{metrica}»{registros}': 'Sum of “{metrica}”{registros}',
    'Promedio de «{metrica}»{registros}': 'Average of “{metrica}”{registros}',
    'Valor del caso típico: la mitad de los registros está por encima y la mitad por debajo':
        'Value of the typical case: half of the records are above it and half below',
    'El registro individual más alto de todo el periodo': 'The highest single record in the whole period',
    # ── Gráficos ──
    '{m} mes a mes': '{m} month by month',
    '{m} día a día': '{m} day by day',
    '{nombres} mes a mes': '{nombres} month by month',
    'Cada punto es el resultado de un mes. La etiqueta del último punto es su variación frente al mes anterior.':
        'Each point is the result for one month. The label on the last point is its change vs the previous month.',
    'El archivo trae un solo mes: cada punto es un día de ese mes.':
        'The file covers a single month: each point is one day of that month.',
    'Una línea por indicador, para ver si se mueven juntos o por separado.':
        'One line per metric, to see whether they move together or separately.',
    '{m} por {d}': '{m} by {d}',
    '{m} por {d2}': '{m} by {d2}',
    'Cada barra es un valor de «{d}», de mayor a menor. La línea punteada marca la mediana del grupo.':
        'Each bar is a value of “{d}”, from largest to smallest. The dotted line marks the group median.',
    'Cada barra es un valor de «{d2}», de mayor a menor. La línea punteada marca la mediana del grupo.':
        'Each bar is a value of “{d2}”, from largest to smallest. The dotted line marks the group median.',
    'Participación de cada {d} en {m}': 'Share of each {d} in {m}',
    'Qué parte del total de «{m}» aporta cada valor de «{d}».':
        'What part of total “{m}” each value of “{d}” contributes.',
    'Relación entre {a} y {b}': 'Relationship between {a} and {b}',
    'Cada punto es un registro. Si forman una línea, los dos indicadores suben y bajan juntos.':
        'Each point is a record. If they form a line, the two metrics rise and fall together.',
    'Cómo se reparten los valores de {m}': 'How the values of {m} are distributed',
    'Cada barra agrupa registros con valores parecidos; la más alta es el rango más frecuente.':
        'Each bar groups records with similar values; the tallest is the most common range.',
    '{m} por rango de valores': '{m} by value range',
    'Cuántos registros caen en cada tramo de valores.': 'How many records fall in each range of values.',
    'Qué explica el cambio de {m}': 'What explains the change in {m}',
    'De {a} a {b}: cuánto sumó o restó cada parte.': 'From {a} to {b}: how much each part added or subtracted.',
    '{m} por {d}: último mes y anterior': '{m} by {d}: last month and the previous one',
    'Cada columna es un valor de «{d}»; los colores separan el último mes del anterior.':
        'Each column is a value of “{d}”; the colors separate the last month from the previous one.',
    'Qué indicadores se mueven juntos': 'Which metrics move together',
    'Cerca de 1: suben y bajan a la vez. Cerca de −1: cuando uno sube, el otro baja. Cerca de 0: no se relacionan.':
        'Close to 1: they rise and fall together. Close to −1: when one rises, the other falls. Close to 0: unrelated.',
    '{m} por ubicación': '{m} by location',
    'Cada punto es una ubicación del archivo; el tamaño indica cuánto pesa.':
        'Each point is a location in the file; its size shows how much it weighs.',
    'De {period_before} a {period_after}, segmento por segmento': 'From {period_before} to {period_after}, segment by segment',
    'Ranking por {schema}': 'Ranking by {schema}',
    'Concentración y rezagos en otra dimensión.': 'Concentration and laggards in another dimension.',
    'Comparación por periodo': 'Comparison by period',
    'Cada categoría en el periodo actual y el anterior.': 'Each category in the current and previous period.',
    'Qué variables se mueven juntas o en sentidos opuestos.': 'Which variables move together or in opposite directions.',
    'Mapa de desempeño': 'Performance map',
    'Distribución geográfica del indicador principal.': 'Geographic distribution of the main metric.',
    # ── De dónde sale el resultado ──
    'De dónde sale el resultado': 'Where the result comes from',
    'Peso de cada {dim_label} sobre el total de {metric_label}.': 'Weight of each {dim_label} in total {metric_label}.',
    'Cuánto depende el total de unos pocos.': 'How much the total depends on a few.',
    '{groups} valores de {dim_label}': '{groups} values of {dim_label}',
    '<b>Alta concentración:</b> {lider} concentra el {lider_share}% del total sobre {universo}. Una caída ahí arrastra el resultado completo.':
        '<b>High concentration:</b> {lider} holds {lider_share}% of the total across {universo}. A drop there drags down the whole result.',
    '<b>Concentración moderada-alta:</b> los 3 primeros suman el {top3}% del total, sobre {universo}.':
        '<b>Moderate to high concentration:</b> the top 3 add up to {top3}% of the total, across {universo}.',
    '<b>Distribución repartida:</b> los 3 primeros suman el {top3}% del total sobre {universo}, sin dependencia de un solo grupo.':
        '<b>Well spread:</b> the top 3 add up to {top3}% of the total across {universo}, with no dependence on a single group.',
    ('Cada fila es un valor de «{dim_label}». «% del total» es la parte de {metric_label} que aporta; «Acumulado» va '
     'sumando las filas anteriores y muestra cuántos concentran la mayor parte. Depender de pocos es un riesgo: si '
     'uno cae, arrastra el total.'):
        ('Each row is a value of “{dim_label}”. “% of total” is the part of {metric_label} it contributes; '
         '“Cumulative” adds up the previous rows and shows how many hold most of it. Depending on a few is a risk: '
         'if one falls, it drags down the total.'),
    'Top 10 y Bottom 10': 'Top 10 and bottom 10',
    'Mayor {schema}': 'Highest {schema}',
    'Menor {schema}': 'Lowest {schema}',
    'por {schema}': 'by {schema}',
    # ── Otros hallazgos y anexo ──
    'Otros hallazgos': 'Other findings',
    'Patrones que detectó el análisis y que no necesitan un plan propio.':
        'Patterns found by the analysis that do not need a plan of their own.',
    'Patrones adicionales que detectó el análisis.': 'Additional patterns found by the analysis.',
    ('El punto de color indica el tipo: verde es favorable, ámbar pide atención y gris es informativo. Bajo cada '
     'hallazgo, los nombres y cifras que lo sustentan y, tras la flecha, qué revisar.'):
        ('The colored dot shows the type: green is favorable, amber needs attention and gray is informational. Below '
         'each finding, the names and figures behind it and, after the arrow, what to check.'),
    '· Hallazgos generados por el análisis automático de la hoja.': '· Findings generated by the automatic analysis of the sheet.',
    'Anexo técnico': 'Technical appendix',
    'Material de soporte para quien quiera verificar las cifras.': 'Supporting material for anyone who wants to check the figures.',
    'Cada bloque se abre con un clic. Al imprimir o guardar en PDF salen todos desplegados.':
        'Click to open each block. When printing or saving as PDF, they all appear expanded.',
    'Estadística, atípicos, alertas y calidad del dato.': 'Statistics, outliers, alerts and data quality.',
    'Estadística descriptiva': 'Descriptive statistics',
    'valor típico, dispersión y extremos de cada columna numérica': 'typical value, spread and extremes of each numeric column',
    'Usar mediana': 'Use median',
    'Cola baja': 'Low tail',
    'Promedio fiable': 'Reliable average',
    '«Usar mediana»: el promedio está inflado por valores altos y no representa el caso típico.':
        '“Use median”: the average is inflated by high values and does not represent the typical case.',
    'Valores atípicos': 'Outliers',
    '{n_atipicos} registros fuera de lo normal': '{n_atipicos} records out of the ordinary',
    'Se muestran 12 de {total}.': 'Showing 12 of {total}.',
    'No son errores por definición, pero conviene confirmarlos antes de dar el dato por bueno.':
        'They are not necessarily errors, but they should be confirmed before relying on the data.',
    'Otras alertas': 'Other alerts',
    'Otros gráficos': 'Other charts',
    '{n_chart_blocks} vistas adicionales': '{n_chart_blocks} additional views',
    'puntaje {quality}': 'score {quality}',
    'Calidad global': 'Overall quality',
    'Lectura de completitud, consistencia y validez': 'Based on completeness, consistency and validity',
    'Campos con información disponible': 'Fields with available information',
    'Filas duplicadas detectadas': 'Duplicate rows found',
    'Campos incluidos en el análisis': 'Fields included in the analysis',
    'Qué tan libres de duplicados están los registros': 'How free of duplicates the records are',
    'Formato de los datos dentro de lo esperado': 'Data format within what is expected',
    ('El motor reconoció {n_metrics} métrica(s), {n_dates} fecha(s), {n_dims} dimensión(es) y {n_ids} '
     'identificador(es). El informe no presupone una estructura fija: cada sección aparece solo si el archivo da para '
     'ella.'):
        ('The engine recognized {n_metrics} metric(s), {n_dates} date(s), {n_dims} dimension(s) and {n_ids} '
         'identifier(s). The report does not assume a fixed structure: each section appears only if the file supports '
         'it.'),
    'Generado por {nombre_app} · El contenido se adapta a la estructura real del Excel.':
        'Generated by {nombre_app} · The content adapts to the actual structure of the workbook.',
    # ── Agenda ──
    'Cómo cerró el resultado y los tres frentes más urgentes.': 'How the result closed and the three most urgent priorities.',
    'Dónde nació el cambio, con qué palanca y qué vale más atacar.':
        'Where the change started, what drove it and what is worth tackling first.',
    'Qué hacer, en orden de urgencia, con pasos concretos.': 'What to do, in order of urgency, with concrete steps.',
    'Cuánto pesa cada canal, hacia dónde va y qué jugada le toca.':
        'How much each channel weighs, where it is heading and which play it needs.',
    'Cada uno contra su meta o contra el promedio del grupo.': 'Each one against its goal or the group average.',
    'Qué cambió y quién lo explica': 'What changed and who explains it',
    'Quién sumó y quién restó entre los dos últimos meses.': 'Who added and who subtracted between the last two months.',
    # ── Informe del libro completo ──
    'Informe del libro': 'Workbook report',
    '{nombre_app} · Informe general': '{nombre_app} · General report',
    'Informe general del Excel — {filename}': 'General workbook report — {filename}',
    'Resumen de todo el Excel': 'Summary of the whole workbook',
    'Lectura completa del libro, sin depender de los filtros activos: cómo va cada hoja, qué atender primero y el detalle de cada una.':
        'A complete reading of the workbook, regardless of active filters: how each sheet is doing, what to address first and the detail of each one.',
    'Tablero por hoja': 'Board by sheet',
    'Cómo va cada hoja del libro y cuántos frentes abiertos tiene.':
        'How each sheet in the workbook is doing and how many open priorities it has.',
    'Cómo va cada hoja, en una fila, con sus frentes abiertos.': 'How each sheet is doing, one row each, with its open priorities.',
    ('Una fila por hoja. «Lectura» es el veredicto de su indicador principal, «Cambio» compara su último mes con datos '
     'contra el anterior y «Frentes» cuenta los asuntos críticos o en observación que encontró el análisis. «Ver →» '
     'lleva al detalle de la hoja.'):
        ('One row per sheet. “Reading” is the verdict on its main metric, “Change” compares its last month with data '
         'against the previous one and “Priorities” counts the critical or watch items found by the analysis. “View →” '
         'goes to the detail of the sheet.'),
    'Total principal': 'Main total',
    'Frentes': 'Priorities',
    'Ver →': 'View →',
    'Sin métrica principal': 'No main metric',
    'Sin alertas': 'No alerts',
    '{n} crítico': '{n} critical',
    '{n} críticos': '{n} critical',
    '{atencion} en observación': '{atencion} to watch',
    '{n_df} registros · {metrica}': '{n_df} records · {metrica}',
    '{n_df} registros · {n_columns} columnas · {periodo}': '{n_df} records · {n_columns} columns · {periodo}',
    '· indicador principal: «{metrica}»': '· main metric: “{metrica}”',
    '{filename} · {n_reports} hoja(s) con datos · {total_rows} registros · sin filtros':
        '{filename} · {n_reports} sheet(s) with data · {total_rows} records · no filters',
    'No se encontraron hojas analizables.': 'No sheets to analyze were found.',
    'No se encontraron hojas con datos analizables.': 'No sheets with data to analyze were found.',
    'Prioridades del libro': 'Workbook priorities',
    'Los frentes críticos y en observación de todas las hojas, en orden de atención.':
        'The critical and watch items from every sheet, in order of attention.',
    'Los frentes más urgentes de todas las hojas juntas.': 'The most urgent priorities across all sheets.',
    'Y {n_todas_prioridades} frente(s) más en el detalle de cada hoja.':
        'And {n_todas_prioridades} more in the detail of each sheet.',
    ('Cada fila es un frente de trabajo; la etiqueta roja indica la hoja de donde sale. Debajo del título, el dato que '
     'lo originó y el primer paso para atenderlo.'):
        ('Each row is a priority; the red tag shows the sheet it comes from. Below the title, the figure behind it and '
         'the first step to address it.'),
    '{filename} · frentes generados por el análisis automático de cada hoja':
        '{filename} · priorities generated by the automatic analysis of each sheet',
    'Qué hacer en esta hoja': 'What to do in this sheet',
    'Análisis completo de esta hoja': 'Full analysis of this sheet',
    'plan, comparativos, cambios, hallazgos y calidad': 'plan, comparisons, changes, findings and quality',
    'y {n_reports} más': 'and {n_reports} more',
    'Veredicto, cifras, gráficos y qué hacer; el análisis completo va plegado.':
        'Verdict, figures, charts and what to do; the full analysis is folded.',
    'Cada hoja se analiza por separado, con su propio indicador principal (el que aparece en el tablero).':
        'Each sheet is analyzed separately, with its own main metric (the one shown on the board).',
    'En cada hoja se compara su último mes con datos contra el mes anterior; el veredicto de cada una nombra los meses que compara.':
        'For each sheet, its last month with data is compared with the previous month; each verdict names the months it compares.',
    'Este informe no usa los filtros de la app: cada hoja se analiza completa.':
        'This report does not use the app filters: every sheet is analyzed in full.',
    '{total_rows} en total': '{total_rows} in total',
    'Ninguno: cada hoja completa': 'None: every sheet in full',
    'Generado por {nombre_app} · Resumen del libro completo · Los análisis se adaptan a cada hoja.':
        'Generated by {nombre_app} · Summary of the whole workbook · The analysis adapts to each sheet.',
    # ── Informe comparativo ──
    '{nombre_app} · Informe comparativo': '{nombre_app} · Comparison report',
    'Informe comparativo — {n_files} archivos': 'Comparison report — {n_files} files',
    'Qué cambió entre {n_files} archivos': 'What changed across {n_files} files',
    'Comparación de archivos': 'File comparison',
    'Resumen de cambios': 'Summary of changes',
    'Cada métrica comparable, en el último archivo frente al anterior.':
        'Each comparable metric, in the latest file vs the previous one.',
    '{cp_txt} vs. anterior': '{cp_txt} vs previous',
    'No se encontraron métricas comparables entre los archivos.': 'No comparable metrics were found across the files.',
    'Qué cambió': 'What changed',
    'Lo que más se movió entre archivos.': 'What moved the most between files.',
    '{n_signals} lectura(s) más': '{n_signals} more reading(s)',
    'Quién mejoró y quién cayó': 'Who improved and who declined',
    'Hasta cinco categorías que subieron y cinco que bajaron, por dimensión.':
        'Up to five categories that rose and five that fell, by dimension.',
    'Mayor mejora': 'Largest gain',
    'Mayor caída': 'Largest drop',
    'Ninguna.': 'None.',
    'Evolución a través de los archivos': 'Trend across the files',
    'Evolución · {metrica}': 'Trend · {metrica}',
    '{operacion} por archivo comparado': '{operacion} per compared file',
    'Registros detallados': 'Detailed records',
    'Primeros {n_records} de {total_real} registros. El CSV completo se descarga desde la app.':
        'First {n_records} of {total_real} records. The full CSV can be downloaded from the app.',
    '{n_records} registros.': '{n_records} records.',
    'Variables que se cruzaron entre archivos': 'Variables matched across files',
    'Columna (primer archivo)': 'Column (first file)',
    'Equivalente (último)': 'Equivalent (latest)',
    '{n_matches} variables': '{n_matches} variables',
    'Métricas al alza': 'Metrics up',
    'Métricas a la baja': 'Metrics down',
    'Generado por {nombre_app} · Refleja los filtros activos al exportar.':
        'Generated by {nombre_app} · Reflects the filters active when exporting.',
    # ── Cómo va cada uno ──
    'Cómo va cada uno': 'How each one is doing',
    'Cómo va cada {dim}': 'How each {dim} is doing',
    'Posición de cada {dim}': 'Position of each {dim}',
    'Mejores y más rezagados de {total}': 'Best and furthest behind of {total}',
    'Los {total} valores de «{dim}» que hay en los datos.': 'The {total} values of “{dim}” in the data.',
    ('Los {extremos} mejores y los {extremos2} más rezagados de los {total} valores de «{dim}». Las posiciones, el '
     'promedio y el cumplimiento del grupo se calculan sobre los {total2}.'):
        ('The {extremos} best and the {extremos2} furthest behind of the {total} values of “{dim}”. Ranks, the average '
         'and group attainment are calculated over all {total2}.'),
    'Los {total} valores de «{dim}» medidos con la misma vara: su meta si el archivo la trae, o el promedio del grupo si no.':
        'The {total} values of “{dim}” measured by the same yardstick: their goal if the file has one, or the group average if not.',
    'Cumplimiento de meta · la línea marca el 100% · {alcance}': 'Goal attainment · the line marks 100% · {alcance}',
    '{etiqueta} · la línea marca el promedio de los {total} · {alcance}':
        '{etiqueta} · the line marks the average of all {total} · {alcance}',
    'Barra de color = {etiqueta} · barra gris = {meta_col}': 'Colored bar = {etiqueta} · gray bar = {meta_col}',
    '{etiqueta} por mes · discontinua = promedio de los {total}': '{etiqueta} by month · dashed = average of all {total}',
    'Tabla y gráficos de apoyo': 'Table and supporting charts',
    '{n_filas} filas': '{n_filas} rows',
    '{n_tabla} filas': '{n_tabla} rows',
    'Se muestran {maximo} de {n_tabla} filas.': 'Showing {maximo} of {n_tabla} rows.',
    ('Cada barra es el cumplimiento de meta de un valor de «{dim}»: su {etiqueta} dividido por su meta (columna '
     '«{meta_col}»). 100% es la meta cumplida; verde la cumple, amarillo está cerca (90–99%) y rojo por debajo.'):
        ('Each bar is the goal attainment of a value of “{dim}”: its {etiqueta} divided by its goal (column '
         '“{meta_col}”). 100% means the goal was met; green meets it, yellow is close (90–99%) and red is below.'),
    ('Cada barra es el {valor} de «{etiqueta}» de un valor de «{dim}». La línea punteada es el promedio de los '
     '{total}: por encima rinde más que el grupo, por debajo, menos.'):
        ('Each bar is the {valor} “{etiqueta}” of a value of “{dim}”. The dotted line is the average of all {total}: '
         'above it performs better than the group, below it, worse.'),
    'Se muestran los {extremos} mejores y los {extremos2} más rezagados; la posición de cada uno es sobre los {total}.':
        'Showing the {extremos} best and the {extremos2} furthest behind; each rank is over all {total}.',
    ' entre los mostrados': ' among those shown',
    ' de los elegidos': ' of those selected',
    ' de los mostrados': ' of those shown',
    # ── Qué cambió ──
    'Diferencia de {metrica} por {dims}': 'Difference in {metrica} by {dims}',
    '· los 6 que más sumaron y los 6 que más restaron, de {n_tabla}':
        '· the 6 that added the most and the 6 that subtracted the most, of {n_tabla}',
    'Quién sumó y quién restó · {etiqueta_a} → {etiqueta_b}': 'Who added and who subtracted · {etiqueta_a} → {etiqueta_b}',
    'Ver la tabla completa': 'See the full table',
    'Qué cambió entre {etiqueta_a} y {etiqueta_b}': 'What changed between {etiqueta_a} and {etiqueta_b}',
    'El total de {metrica} entre los dos últimos meses cerrados, abierto por quién lo empujó y quién lo frenó.':
        'Total {metrica} between the last two closed months, broken down by who pushed it up and who held it back.',
    ('Cada barra es la diferencia de «{metrica}» de un valor de «{dims}» entre {etiqueta_a} y {etiqueta_b}. Verde: sumó '
     'al total. Rojo: restó. Arriba los que más sumaron y abajo los que más restaron.'):
        ('Each bar is the difference in “{metrica}” for a value of “{dims}” between {etiqueta_a} and {etiqueta_b}. '
         'Green: added to the total. Red: subtracted. Those that added the most are at the top and those that '
         'subtracted the most at the bottom.'),
    ('El último mes con datos todavía está incompleto, por eso se comparan los dos anteriores: así una caída no es solo '
     'un mes a medias.'):
        ('The last month with data is still incomplete, so the two previous months are compared: that way a drop is '
         'not just a month in progress.'),
    # ── Estrategia por canal ──
    'Estrategia por canal': 'Strategy by channel',
    'Estrategia por {canal}': 'Strategy by {canal}',
    'Cuánto pesa cada {canal} en {metrica}, hacia dónde va y qué conviene hacer con cada uno.':
        'How much each {canal} weighs in {metrica}, where it is heading and what to do with each one.',
    'Cayó <b class="neg">{malos}</b> {contra}': 'Down <b class="neg">{malos}</b> {contra}',
    'Cayó {contra}': 'Down {contra}',
    'Va en <b class="neg">{malos}</b> de su meta': 'At <b class="neg">{malos}</b> of its goal',
    'Crece <b class="pos">{buenos}</b> con solo {pct} del negocio':
        'Growing <b class="pos">{buenos}</b> with only {pct} of the business',
    'Crece <b class="pos">{buenos}</b>': 'Growing <b class="pos">{buenos}</b>',
    'Aporta {pct} del negocio y está estable': 'Contributes {pct} of the business and is stable',
    'impacto': 'impact',
    'falta para la meta': 'short of goal',
    'base actual': 'current base',
    'Participación<b>{participacion}%</b>': 'Share<b>{participacion}%</b>',
    'Movimiento': 'Movement',
    'Jugadas, de mayor a menor impacto': 'Plays, from highest to lowest impact',
    'La cifra grande estima cuánto está en juego: lo que se perdió, lo que falta para la meta o la base que ya crece.':
        'The large figure estimates what is at stake: what was lost, what is short of goal or the base that is already growing.',
    ('Cada tarjeta es un valor de «{canal}». <b>Participación</b>: qué parte del total de {metrica} aportó en {actual}. '
     '<b>Movimiento</b>: cuánto cambió frente a {anterior}.'):
        ('Each card is a value of “{canal}”. <b>Share</b>: what part of total {metrica} it contributed in {actual}. '
         '<b>Movement</b>: how much it changed vs {anterior}.'),
    '<b>Meta</b>: cumplimiento de su meta.': '<b>Goal</b>: attainment of its goal.',
    'La recomendación sale de cruzar peso y rumbo: pesar mucho y estar cayendo es lo más urgente.':
        'The recommendation combines weight and direction: weighing a lot while falling is the most urgent.',
    # ── Planes ──
    'Planes de mejora': 'Improvement plans',
    'Frente de trabajo': 'Priority',
    'Qué muestran los datos': 'What the data shows',
    'A quiénes involucra': 'Who is involved',
    'Control semanal': 'Weekly check',
    'Cuándo escalar': 'When to escalate',
    '<b>Para cerrarlo:</b> {indicador}': '<b>To close it:</b> {indicador}',
    'Tablero de seguimiento para el equipo': 'Tracking board for the team',
    'responsable y fecha para llenar en la reunión': 'owner and date to fill in at the meeting',
    ('Cada tarjeta es un frente de trabajo que salió del análisis, en orden de urgencia. El color de la etiqueta dice '
     'qué tan urgente es; debajo, el dato que lo originó, a quiénes involucra, los pasos sugeridos y cómo saber que '
     'quedó resuelto.'):
        ('Each card is a priority from the analysis, in order of urgency. The color of the tag shows how urgent it is; '
         'below, the figure behind it, who is involved, the suggested steps and how to know it is resolved.'),
    '· Frentes generados a partir de los hallazgos del análisis automático.':
        '· Priorities generated from the findings of the automatic analysis.',
    '{n_resto} lectura(s) más': '{n_resto} more reading(s)',
    # ── Por qué se movió el número ──
    'Por qué se movió el número y qué atacar': 'Why the number moved and what to tackle',
    'La causa, la palanca y las oportunidades con su valor, antes del plan de acción.':
        'The cause, the driver and the opportunities with their value, before the action plan.',
    'Dónde nació el cambio · por {etiqueta}': 'Where the change started · by {etiqueta}',
    '↳ Por {etiqueta}: {partes}': '↳ By {etiqueta}: {partes}',
    '· {peso}% del cambio': '· {peso}% of the change',
    'amortiguó la caída': 'softened the drop',
    'frenó la subida': 'held back the rise',
    'En sentido contrario, <b>{nombre}</b> {delta} {efecto}.': 'In the opposite direction, <b>{nombre}</b> {delta} {efecto}.',
    'Qué atacar primero · en orden de valor': 'What to tackle first · in order of value',
    ('Las cifras pueden solaparse (un mismo caso puede estar en dos frentes), así que no se suman entre sí. «Subir a '
     'los rezagados» cuenta solo la mitad del camino hasta la mediana.'):
        ('The figures can overlap (one case can be in two priorities), so they are not added together. “Lift the '
         'laggards” counts only half the distance to the median.'),
    ('Se compara {mes_b} con {mes_a}. «Dónde nació el cambio» prueba todas las columnas y muestra la que concentra el '
     'movimiento en menos nombres y, dentro de cada uno, dónde está. «La palanca» separa si el cambio vino de hacer '
     'menos operaciones (volumen) o de que cada una valiera menos (ticket).'):
        ('{mes_b} is compared with {mes_a}. “Where the change started” tests every column and shows the one that '
         'concentrates the movement in the fewest names and, within each, where it is. “Driver” separates whether the '
         'change came from fewer transactions (volume) or from each one being worth less (transaction value).'),
}
