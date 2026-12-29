"""Textos de los informes de Excel."""

TEXTOS = {
    ('Se revisó cada dimensión{dims} y {n} indicadores: mes contra el anterior, contra el mismo mes del año pasado, '
     'acumulado del año y últimos 3 meses. Solo se reporta lo que se sale de lo normal PARA ESE segmento (prueba '
     'estadística sobre su propia historia), no cualquier variación. Lo mal escrito se avisa primero y no cuenta '
     'hasta corregirlo. «Impacto por mes» está en la unidad de la métrica principal.'):
        ('Every dimension{dims} and {n} indicators were reviewed: month vs previous month, vs the same month last '
         'year, year to date and the last 3 months. Only what is out of the ordinary FOR THAT segment is reported '
         '(statistical test on its own history), not every variation. Misspelled values are flagged first and do '
         'not count until corrected. “Impact per month” is in the unit of the main metric.'),
    ('Tres meses seguidos por debajo del grupo y fuera de lo que ese segmento suele variar (2 desviaciones de su '
     'propia historia). «Diferencia promedio» = su variación menos la del grupo, promediada en los 3 meses (en puntos '
     'porcentuales). «Brecha 3 meses» = cuánto le faltó frente a lo que habría tenido moviéndose como el grupo.'):
        ('Three months in a row below the group and beyond how much that segment usually varies (2 deviations from '
         "its own history). “Average difference” = its change minus the group's, averaged over the 3 months (in "
         'percentage points). “3-month gap” = how far short it fell of what it would have had by moving with the '
         'group.'),
    ('Tres meses seguidos por encima del grupo y fuera de lo que ese segmento suele variar (2 desviaciones de su '
     'propia historia). «Diferencia promedio» = su variación menos la del grupo, promediada en los 3 meses (en puntos '
     'porcentuales). «Brecha 3 meses» = cuánto ganó frente a lo que habría tenido moviéndose como el grupo.'):
        ('Three months in a row above the group and beyond how much that segment usually varies (2 deviations from '
         "its own history). “Average difference” = its change minus the group's, averaged over the 3 months (in "
         'percentage points). “3-month gap” = how much it gained over what it would have had by moving with the '
         'group.'),
    '{etiqueta} · {n} valores': '{etiqueta} · {n} values',
    'vs 3 meses anteriores': 'vs previous 3 months',
    'Brecha 3 meses (valor)': '3-month gap (value)',
    'Faltante 3 meses': '3-month shortfall',
    'Sin esa persona': 'Without that person',
    '{a} de {b}': '{a} of {b}',
    'Real {anio}': '{anio} actual',
    'Sin fechas en el archivo': 'No dates in the file',
    'Meta del mes siguiente': "Next month's goal",
    'Recuperar la brecha de {nombre}': 'Recover the gap of {nombre}',
    'Avance frente a la meta mensual': 'Progress vs the monthly goal',
    'Acordar el aumento semanal y revisar el avance cada viernes.':
        'Agree on the weekly increase and review progress every Friday.',
    (' (confianza {confianza}). «Lo más probable» = estimado ± ese error; «peor caso» usa el peor error '
     'medido. No sabe de campañas, cierres ni cambios que el archivo no tenga.'):
        (' (confidence: {confianza}). The likely range is the estimate ± the measured error. The worst case '
         'uses the largest measured error. The forecast excludes campaigns, closures or changes absent from '
         'the file.'),
    ' Es la misma división que «{dimension}».': ' It uses the same grouping as “{dimension}”.',
    (' La meta de cada grupo es la suma de las de sus miembros.'):
        (" Each group's goal is the sum of its members' goals."),
    (' La meta está fijada por {niveles}: más abajo no se reparte a ojo.'):
        (' Goals are set by {niveles} and are shown at those levels.'),
    (' La meta no está fijada por estas columnas: solo el total la trae.'):
        (' The goal is set only for the total across these columns.'),
    (' La última barra clara muestra solo lo registrado hasta el corte.'):
        (' The last, lighter bar shows only what was recorded through the cut-off.'),
    ' · el mes en curso va a medias': ' · month in progress',
    ' · lo normal hoy: {parte}': ' · expected by today: {parte}',
    '% de las filas': '% of rows',
    '% vacío': '% blank',
    ('({actual} ÷ {anterior}) − 1. Quita el efecto de la temporada.'):
        ('({actual} ÷ {anterior}) − 1. This accounts for seasonality.'),
    ('* {mes} va a medias: solo trae hasta el día {dia}. No se compara ni se juzga contra un mes '
     'completo.'):
        ('* {mes} is in progress, with data through day {dia}. It is excluded from comparisons against '
         'complete months.'),
    ('; precio = el valor por unidad de cada tipo. Así se distingue «vendimos más» de «vendimos más '
     'barato».'):
        ('; price = value per unit for each type. This separates selling more from selling at a lower price.'),
    ('; {mes} va a medias y se muestra aparte, en la última columna.'):
        ('; {mes} is in progress and appears separately in the last column.'),
    'AFondo': 'DeepDive',
    'Acciones': 'Actions',
    'Acumulado vs año pasado': 'YTD vs last year',
    'Acumulado {anio}': '{anio} YTD',
    'Al corte': 'At the cut-off',
    'Al mismo día': 'Through the same day',
    'Al ritmo actual': 'At the current pace',
    'Alertas y hallazgos': 'Alerts and findings',
    ('Alertas y hallazgos del análisis, con evidencia.'):
        ('Alerts and findings from the analysis, with evidence.'),
    'AnioPorElemento': 'YearByMember',
    'AnioVsAnio': 'YearOverYear',
    'Análisis a fondo: lo que no se ve a simple vista': 'Deep dive: findings beneath the surface',
    'Aporte por mes (antes)': 'Prior monthly contribution',
    'Avance de meta': 'Goal progress',
    'Año contra año': 'Year over year',
    'Año {anio} a la fecha': '{anio} year to date',
    'Bajo la meta (3 meses)': 'Below goal (3 months)',
    'Bajo la meta ({parte})': 'Below goal ({parte})',
    'Bajo la meta de forma sostenida': 'Consistently below goal',
    'Bajo la meta sostenido': 'Consistently below goal',
    'Bajo meta en el equipo': 'Team members below goal',
    'BajoMeta': 'BelowGoal',
    'Base consolidada': 'Merged data',
    'BaseConsolidada': 'ConsolidatedData',
    ('Cada bloque es un tipo de movimiento, en todas las dimensiones. Si un grupo ya aparece (un '
     'supervisor), sus miembros no se repiten uno por uno salvo que destaquen dentro de él; la columna '
     '«Incluye» dice cuántos hay adentro. Las cifras de 3 meses son la suma de los últimos 3 meses.'):
        ('Each section shows one type of movement across all dimensions. Members of a listed group appear '
         'individually only if they stand out. “Includes” shows how many members the group has. Three-month '
         'figures are totals for the last three months.'),
    ('Cada dimensión con todos sus valores: mes, año pasado, acumulado, meta y semáforo.'):
        ('Every value of each dimension: month, last year, YTD, goal and status.'),
    'Cada dimensión, segmento por segmento': 'Each dimension by segment',
    ('Cada fila tiene su propia escala de color: color más intenso = mes más alto de ese indicador (en '
     'los que menos es mejor, el más intenso es el peor). Sirve para ver la temporada y los quiebres de '
     'un vistazo.'):
        ('Each row has its own color scale. The strongest color marks the highest month, which is the worst '
         'month for indicators where lower is better. Use it to spot seasonality and shifts.'),
    ('Cada grupo abierto por la segunda dimensión, con su total y cuántos registros tiene. Clic en los '
     'signos +/− para abrir o cerrar un grupo.'):
        ('Each group is expanded by the second dimension, with its total and record count. Click + or − to '
         'expand or collapse a group.'),
    ('Cada uno de los últimos 3 meses contra el mismo mes del año pasado (o los 3 meses contra los 3 '
     'anteriores) está por debajo/encima de la variación del grupo, y la diferencia está a 2+ '
     'desviaciones de lo que ese segmento suele variar en su historia.'):
        ('Each of the last three months is below or above the group change against the same month last year '
         '(or the latest three months against the prior three), and the difference is at least two '
         "deviations from the segment's historical variation."),
    ('Cada uno frente a su meta o, si no la tiene, frente a su mes anterior completo. Sin referencia '
     'solo se muestra el peso. El puesto se calcula antes de limitar la lista.'):
        ('Each member is measured against their own goal or previous complete month. If neither is '
         'available, only their share is shown. Rank is calculated across the full list.'),
    'Cada uno pertenece a un solo grupo de arriba.': 'Each member belongs to one parent group.',
    'Cae / crece más que el grupo': 'Declining / growing faster than the group',
    'Cae más que el grupo': 'Declining faster than the group',
    'Cae más que el total ({puntos} pts)': 'Declining faster than the total ({puntos} pts)',
    'Cae más que su grupo ({puntos} pts)': 'Declining faster than its group ({puntos} pts)',
    'Caen más que el grupo': 'Declining faster than the group',
    'Calidad del dato': 'Data quality',
    ('Calidad del dato: qué corregir antes de concluir'):
        ('Data quality: what to fix before drawing conclusions'),
    'Calidad por columna': 'Quality by column',
    ('Cambio = (unidades nuevas − viejas) × valor medio anterior [volumen] + cambio en la proporción de '
     'cada tipo × su valor anterior [mezcla] + cambio del valor por unidad de cada tipo [precio]. Suman '
     'exactamente el cambio total.'):
        ('Change = (new units − prior units) × prior average value [volume] + change in share of each type '
         '× prior value [mix] + change in value per unit by type [price]. The effects add up to the total '
         'change.'),
    'Cambio del último mes': 'Change in last month',
    'Cambio del último mes completo': 'Change in last complete month',
    'Cambio entre cierres': 'Change between closes',
    'Casos de más': 'Excess cases',
    'Celdas vacías': 'Blank cells',
    'Celdas vacías por columna': 'Blank cells by column',
    'Cierre de {mes} (en curso)': '{mes} close (month in progress)',
    ('Cierre estimado del mes y del año, con lo más probable y el peor caso.'):
        ('Estimated month and year close, with likely range and worst case.'),
    'Clic en el nombre de una hoja para ir a ella.': 'Click a sheet name to open it.',
    'Cobertura': 'Coverage',
    'Columna de la base': 'Column in merged data',
    'Columna {numero}': 'Column {numero}',
    'Columnas agregadas': 'Added columns',
    'Columnas del archivo': 'File columns',
    'Columnas numéricas': 'Numeric columns',
    'Como está': 'As recorded',
    'ComoVamos': 'MonthProgress',
    'Con los filtros aplicados': 'With your current filters',
    'Concentracion': 'Concentration',
    'Contenido del libro': 'Workbook contents',
    'Corregir a': 'Correct to',
    'Corte: {corte} · {origen}': 'As of {corte} · {origen}',
    ('Corte: {corte} · {origen} · ritmo esperado: {ritmo}'):
        ('As of {corte} · {origen} · expected pace: {ritmo}'),
    'Crece más que el grupo': 'Growing faster than the group',
    'Crece más que el total ({puntos} pts)': 'Growing faster than the total ({puntos} pts)',
    'Crece más que su grupo ({puntos} pts)': 'Growing faster than its group ({puntos} pts)',
    'Crecen más que el grupo': 'Growing faster than the group',
    'Cruces tipo tabla dinámica con mapa de calor.': 'Cross-tabulations with a heatmap.',
    'Cumple la meta ({parte})': 'Meets its goal ({parte})',
    'Cumplen la meta gracias a una persona': 'One member keeps the team on goal',
    'Cumplieron': 'Met goal',
    'Cumplimiento a la fecha{normal}': 'Attainment to date{normal}',
    ('Cumplimiento de los 3 últimos meses < 95% y al menos 8 puntos por debajo del grupo.'):
        ('Attainment over the last three months is below 95% and at least 8 points under the group.'),
    ('Cumplimiento de los últimos 3 meses por debajo del 95% y al menos 8 puntos por debajo del grupo.'):
        ('Attainment over the last three months is below 95% and at least 8 points under the group.'),
    'Cumplimiento del grupo': 'Group attainment',
    'Cumplimiento del mes': 'Monthly attainment',
    'Cumplimiento proyectado': 'Forecast attainment',
    'Cumplimiento {mes}': '{mes} attainment',
    'Cumplimiento {periodo}': '{periodo} attainment',
    ('Cuánto de {metrica} está en juego cada mes por ese hallazgo, en la unidad de la métrica.'):
        ("How much {metrica} is at stake each month for this finding, in the metric's units."),
    'Cómo leerla': 'How to read it',
    ('Cómo leerla: usa los botones 1 · 2 · 3 de la izquierda (o los signos + y −) para ver solo los '
     'grupos o abrir el detalle. «Parte de su grupo» dice qué parte de su grupo hace cada uno; la '
     'lectura compara a cada uno con SU grupo completo («cae más que su grupo» = su variación está 10 '
     'puntos o más por debajo de la de su grupo). Mes analizado: {mes}'):
        ('Use 1 · 2 · 3 on the left, or + and −, to expand or collapse group details. “Share of group” '
         "shows each member's contribution. Findings compare each member with their full group. “Declining "
         "faster than the group” means their change is at least 10 points below the group's. Month "
         'analyzed: {mes}'),
    'Cómo se agrega': 'Aggregation',
    'Cómo se armó la base': 'How the data was merged',
    'Cómo se buscó': 'How the analysis was done',
    'Cómo se calcula': 'Calculation',
    'Cómo se calcula cada cifra': 'How each figure is calculated',
    'Cómo se calculó': 'How it was calculated',
    'Cómo se formó el cambio': 'Components of the change',
    'Cómo se lee': 'How to read it',
    ('Cómo se leyó cada columna. Si algo está mal (una fecha leída como texto, un código sumado como '
     'número), corrígelo en la app en «🔎 Columnas» y vuelve a exportar.'):
        ('How each column was interpreted. If a date was read as text or a code was summed as a number, '
         'correct it under “🔎 Columns” and export again.'),
    'Cómo va': 'Performance',
    'Cómo va cada {dimension}': 'How each {dimension} is doing',
    ('Cómo va cada {dimension}: posición, participación, meta, variación y estado.'):
        ('Performance by {dimension}: rank, share, goal, change and status.'),
    'Cómo vamos': 'Month progress',
    'Cómo van las metas': 'Goal progress',
    'Cómo van · {periodo}': 'Performance · {periodo}',
    'Datos': 'Data',
    'Datos por mes': 'Data by month',
    'Debería llevar hoy': 'Expected by today',
    'Dejaron': 'StoppedRecording',
    ('Dejaron de registrar, caen, crecen, bajo meta, cumplen gracias a uno, nuevos y recuperados.'):
        ('Members who stopped recording, declined, grew, fell short of goal, depend on one person, are new '
         'or returned.'),
    'Dejó de registrar': 'Stopped recording',
    'Del grupo (último mes)': 'Group (last month)',
    'Depende de uno': 'Depends on one member',
    'Desempeño y peso': 'Performance and share',
    'Desviación': 'Deviation',
    'Diccionario': 'Dictionary',
    ('Diccionario: qué es cada columna y cómo se calcula cada cifra'):
        ('Dictionary: column definitions and how figures are calculated'),
    'Diferencia promedio 3 meses': 'Average 3-month difference',
    'Dim_{dimension}': 'Dimension_{dimension}',
    'Dimensión (para agrupar)': 'Dimension (for grouping)',
    'DinamicaDetalle': 'DetailPivot',
    'DinamicaPorMes': 'MonthlyPivot',
    'Dinámica detalle': 'Detail pivot',
    'Dinámica por mes': 'Monthly pivot',
    'Duplicados': 'Duplicates',
    'Efecto': 'Effect',
    'Ejecución mensual': 'Monthly actual',
    ('Ejecución y cumplimiento de los años elegidos, por mes y por elemento.'):
        ('Actuals and attainment for the selected years, by month and member.'),
    'Ejemplo': 'Example',
    ('El cambio de {metrica} se reparte EXACTO en tres efectos (suman el cambio total): volumen = más o '
     'menos {unidades}; mezcla = vender más de lo caro o de lo barato{detalle}; precio = el valor por '
     'unidad de cada tipo. Así se distingue «vendimos más» de «vendimos más barato».'):
        ('The change in {metrica} breaks down into three effects that add up to the total: volume = more or '
         'fewer {unidades}; mix = a shift toward higher- or lower-priced items{detalle}; price = value per '
         'unit for each type.'),
    ('El cambio repartido en volumen, mezcla y precio (suman exacto), total y por segmento.'):
        ('Change broken down into volume, mix and price, in total and by segment.'),
    ('El equipo se ve bien en total, pero sin su mejor integrante quedaría claramente por debajo y la '
     'mayoría no llega. «Riesgo 3 meses» = lo que faltaría para la meta sin esa persona.'):
        ('The team looks on track overall. Without its top performer it would fall well short, and most '
         'members miss their goal. “3-month risk” is the gap without that person.'),
    ('El histórico no alcanza para una proyección honesta.'):
        ('There is not enough history for a reliable forecast.'),
    ('El importe es la brecha mensual estimada. Las notas de cada acción contienen el plan completo.'):
        ('The amount is the estimated monthly gap. The notes for each action contain the full plan.'),
    ('El mes a medias no se juzga. Acumulado de los mismos meses completos.'):
        ('The month in progress is excluded from the comparison. YTD totals use the same complete months.'),
    ('El mes en curso · corte {corte}, quedan {dias} días'):
        ('Month in progress · as of {corte}, {dias} days left'),
    ('El mismo reparto para cada valor de las dimensiones con pocos valores (hasta 12).'):
        ('The same breakdown for dimensions with up to 12 distinct values.'),
    ('El que más retrocede frente a su propia meta primero.'):
        ("Sorted by the largest drop against each member's own goal."),
    ('El volumen y el valor por unidad van en sentidos opuestos. Detalle completo en «Volumen, precio y '
     'mezcla».'):
        ('Volume and value per unit move in opposite directions. See “Volume, price and mix” for details.'),
    'En % de lo de antes': 'As % of the prior result',
    ('En las métricas de una hoja normal, vacío cuenta como 0; en un informe por meses, vacío = «aún no '
     'reportado» y no se compara.'):
        ('A blank metric counts as zero on a regular sheet. In a monthly report, it means “not yet '
         'reported” and is excluded from comparisons.'),
    'En {mes}, {lectura}. {aviso}': 'In {mes}, {lectura}. {aviso}',
    'Encabezados': 'Headers',
    'Encabezados por mejorar': 'Headers to review',
    'Encabezados por mejorar · {n}': 'Headers to review · {n}',
    ('Equipo con 95%+ de cumplimiento que sin su mejor integrante quedaría < 85%, donde esa persona '
     'aporta 25%+ y la mitad o más del equipo no llega a la meta.'):
        ('A team with at least 95% attainment would fall below 85% without its top member, who contributes '
         'at least 25%, while half or more of the team misses the goal.'),
    'Errores': 'Errors',
    'Estadística': 'Statistics',
    ('Estadística descriptiva y calidad de cada columna.'):
        ('Descriptive statistics and data quality for each column.'),
    'Estadística y calidad del dato': 'Statistics and data quality',
    ('Estas columnas no están una dentro de la otra: se agrupa por la primera y, dentro, por la segunda.'):
        ('These columns are grouped by the first dimension, then by the second within each group.'),
    'Evidencia': 'Evidence',
    'Evolución mes a mes · {metrica}': 'Month-over-month trend · {metrica}',
    'Factibilidad': 'Feasibility',
    ('Favorable, atención o informativo, con los nombres y cifras que los sustentan.'):
        ('Favorable, worth attention or informational, with the supporting names and figures.'),
    'Fechas que no se leyeron · {columna}': 'Unrecognized dates · {columna}',
    'Ficha de cada persona y punto': 'Brief for each person and location',
    'Ficha_{dimension}': 'Brief_{dimension}',
    'Fichas': 'Individual briefs',
    'Filas sin cruce': 'Unmatched rows',
    'Frentes críticos': 'Critical priorities',
    ('Frentes en orden de urgencia, con pasos, cómo se mide y su valor.'):
        ('Priorities in order of urgency, with steps, how to measure them and their value.'),
    'General': 'General',
    'Gerencia': 'Management',
    'GraciasAUno': 'DependsOnOne',
    'Gráficos principales': 'Main charts',
    'Hace el {parte} del total': 'Accounts for {parte} of the total',
    'Hacia dónde va: cierre del mes y del año': 'Forecast: month and year close',
    'Hasta el corte': 'Through the cut-off',
    'Histórico y proyección': 'History and forecast',
    'Hoja completa': 'Entire sheet',
    ('INFORME EJECUTIVO     /     {metrica}     ·     {corte}'):
        ('EXECUTIVE REPORT     /     {metrica}     ·     {corte}'),
    'INFORME EJECUTIVO · PANEL ANALÍTICO UNIVERSAL': 'EXECUTIVE REPORT · ANALYTICS DASHBOARD',
    'Impacto por mes': 'Monthly impact',
    'Impacto por mes ({metrica})': 'Monthly impact ({metrica})',
    'Implicación': 'Implication',
    'Incluye': 'Includes',
    'Indicadores': 'Indicators',
    'Indicadores malos por encima de lo normal': 'Adverse indicators above normal',
    'Informe': 'Report',
    'Informe ejecutivo   /   &A': 'Executive report   /   &A',
    'Informe · {hoja}': 'Report · {hoja}',
    'Inicio': 'Home',
    'LO QUE SE HIZO Y LO QUE HAY QUE REVISAR': 'WHAT WAS DONE AND WHAT TO REVIEW',
    'La información por grupos': 'Results by group',
    ('La información por grupos (p. ej. Región › Asesor), con subtotales que se pliegan, la parte de su '
     'grupo y una lectura de cada uno.'):
        ('Groups such as Region › Sales rep, with collapsible subtotals, group share and findings for each '
         'member.'),
    ('La mediana es el caso típico (la mitad está por encima y la mitad por debajo); si se aleja mucho '
     'del promedio, hay valores extremos que lo arrastran.'):
        ('The median is the midpoint, with half the values above it and half below. A large gap from the '
         'average indicates that extreme values are pulling the average away.'),
    ('La variación compara cierres consecutivos. El acumulado parte del primer mes.'):
        ('Change compares consecutive closes. The running total starts in the first month.'),
    ('Las demás métricas se suman o promedian según su tipo.'):
        ('Other metrics are summed or averaged according to their type.'),
    'Llave del maestro': 'Master table key',
    'Lleva {valor} a la fecha': 'Actual to date: {valor}',
    ('Lo de cada uno ÷ el total de TODOS los valores de la dimensión (no de una selección).'):
        ("Each member's result divided by the total across the entire dimension."),
    'Lo más probable (desde)': 'Likely low',
    'Lo más probable (hasta)': 'Likely high',
    ('Lo que detectó el análisis automático, con la evidencia y qué revisar.'):
        ('What the automated analysis found, with evidence and what to review.'),
    'Lo que hay que saber': 'What to know',
    ('Lo que hay que saber, en orden: cómo vamos, quién, por qué, cómo cerramos y qué hacer. El mes a '
     'medias se compara con el anterior AL MISMO DÍA.'):
        ('What to know in order: progress, who, why, the forecast and what to do. A month in progress is '
         'compared with the previous month through the same day.'),
    ('Lo que no se ve a simple vista: quién dejó de registrar, quién cae o crece más que el grupo, '
     'quién sostiene a su equipo… con qué hacer y cuánto vale.'):
        ('Who stopped recording, moved faster than the group, or sustains their team, with actions and '
         'amounts at stake.'),
    'Lo que puede torcer una cifra, con el arreglo exacto': 'What can distort the figures and how to fix it',
    ('Los datos de cada gráfico están en su hoja; ahí también están las tablas completas.'):
        ('The data and full tables for each chart are on its sheet.'),
    ('Los frentes más urgentes y su primer paso. El detalle completo, con metas y control semanal, está '
     'en la hoja «Plan de acción».'):
        ('The most urgent priorities and their first steps. See the “Action plan” sheet for the goals and '
         'weekly follow-up.'),
    'Los mismos datos, una fila por elemento y mes.': 'The same data, with one row per member and month.',
    ('Los {cantidad} registros como tabla de Excel con filtros.'):
        ('{cantidad} records in a filterable Excel table.'),
    'Líder': 'Leader',
    'MES A MES': 'MONTH OVER MONTH',
    'Matrices cruzadas': 'Cross-tabulations',
    'Matriz': 'Matrix',
    'Mes a mes · últimos 13 meses': 'Month over month · last 13 months',
    ('Mes a mes, con variación, acumulado y meta si existe.'):
        ('Month over month, with change, running total and goal when available.'),
    'Mes analizado': 'Month analyzed',
    'Mes anterior (mismo corte)': 'Previous month (same cut-off)',
    'MesAMes': 'MonthOverMonth',
    'Meta ({columna})': 'Goal ({columna})',
    'Meta a la fecha': 'YTD goal',
    'Meta anual': 'Annual goal',
    'Meta asociada': 'Associated goal',
    'Meta de referencia': 'Reference goal',
    'Meta semanal': 'Weekly goal',
    'Meta {mes}': '{mes} goal',
    'Meta {periodo}': '{periodo} goal',
    'Metas por caso': 'Goals by case',
    'MetasCasos': 'CaseGoals',
    'MetasMensual': 'MonthlyGoals',
    ('Método elegido según la historia disponible; el rango sale del error que el método tuvo al '
     'predecir los meses que ya se conocen.'):
        ('The method depends on available history. The range comes from its error when predicting months '
         'with known results.'),
    'Método: {metodo}': 'Method: {metodo}',
    ('Método: {metodo}. Se probó a sí mismo: escondió los últimos meses, los predijo y se equivocó en '
     'promedio un {parte}%'):
        ('Method: {metodo}. It predicted the held-out months with an average error of {parte}%'),
    'Métrica (número)': 'Metric (number)',
    'Métrica principal': 'Primary metric',
    'N.º': 'No.',
    'N.º de registros': 'Record count',
    'Negativas': 'Adverse',
    'No se encontró la hoja de datos en el libro.': 'The data sheet was not found in the workbook.',
    ('No se encontró nada que corregir: las cifras del libro salen de datos limpios.'):
        ('No corrections were found. The workbook figures come from clean data.'),
    'No se puede proyectar': 'Forecast unavailable',
    'Nombre sugerido': 'Suggested name',
    'Nota': 'Note',
    ('Nuevo: su primer registro es de los últimos 3 meses. Recuperado: tenía historia, 2 meses en cero '
     'y volvió en el último.'):
        ('New: first recorded in the last three months. Won back: returned in the last month after two '
         'months with zero records.'),
    ('Nuevos: empezaron a registrar en los últimos 3 meses. Recuperados: tenían historia, pasaron 2 '
     'meses sin registrar y en el último volvieron.'):
        ('New: began recording in the last three months. Won back: returned in the last month after two '
         'months without records.'),
    'Numérica': 'Numeric',
    'Objetivo': 'Target',
    ('Objetivo del próximo mes para cada caso, con su brecha, el ritmo semanal para lograrlo y si es '
     'factible según su propia historia.'):
        ("Next month's goal for each case, its gap, the weekly pace needed and whether it's achievable "
         'based on its own history.'),
    ('Ordenadas por urgencia. «Impacto» es el monto en juego cuando el análisis lo pudo calcular.'):
        ('Sorted by urgency. “Impact” shows the amount at stake when it can be calculated.'),
    'Ordenado por cumplimiento o variación propia.': "Sorted by each segment's attainment or change.",
    'Origen': 'Source',
    'Otra': 'Other',
    'Otro': 'Other',
    'POR {dimension}': 'BY {dimension}',
    'Palancas': 'Drivers',
    ('Para que cualquiera pueda rehacer los números del libro'):
        ('For anyone who needs to reproduce the workbook figures'),
    ('Para verificar las cifras: valores típicos, dispersión y qué tan completas vienen las columnas.'):
        ('Check typical values, spread and how complete each column is.'),
    'Parte de su grupo': 'Share of group',
    'Parte del total': 'Share of total',
    'Participación (de {total})': 'Share (of {total})',
    'Peor caso': 'Worst case',
    'Peor caso (desde)': 'Worst-case low',
    'Peor caso (hasta)': 'Worst-case high',
    'Percentil 25': '25th percentile',
    'Percentil 75': '75th percentile',
    'Periodo (mes)': 'Period (month)',
    'Periodo analizado': 'Period analyzed',
    'Periodo del nombre': 'Period from filename',
    'Peso de esa persona': "That person's share",
    'Peso por {dimension} · {n} elementos': 'Share by {dimension} · {n} members',
    'Por definir': 'To be assigned',
    'Por dimensión': 'By dimension',
    'Por qué cambió: más unidades, mejor precio u otra mezcla': 'What changed: volume, price or mix',
    'Por qué lo decimos': 'Supporting evidence',
    'Por segmento': 'By segment',
    'Por {dimension} · {mes}': 'By {dimension} · {mes}',
    'Por_{dimension}': 'By_{dimension}',
    'Previsto {parte}': 'Expected {parte}',
    'Primer paso': 'First step',
    'Prioridad': 'Priority',
    'Prioridades de la semana': "This week's priorities",
    'Promedio de {metrica}': 'Average {metrica}',
    'Promedio por segmento (la métrica no se suma).': 'Average by segment.',
    'Proyección anual': 'Annual forecast',
    'Proyección mensual': 'Monthly forecast',
    'Proyectado': 'Forecast',
    ('Puesto en el mes sobre el grupo completo («3.º de 30»): con meta, por cumplimiento de su meta; '
     'sin meta, por la variación propia.'):
        ('Monthly rank across the full group (“3 of 30”), by attainment when there is a goal or by each '
         "member's own change otherwise."),
    'Puesto en su grupo': 'Rank in group',
    'Página &P de &N': 'Page &P of &N',
    'QUÉ DICE': 'WHAT IT MEANS',
    ('Quejas, devoluciones… por cada 100 de la base: 1,8+ veces la tasa del grupo y una diferencia de '
     '3+ desviaciones (Poisson).'):
        ('Complaints, returns and similar counts per 100 in the base: at least 1.8 times the group rate and '
         'at least three deviations apart (Poisson).'),
    'Quién lo sostiene': 'Who sustains it',
    'Quién se movió y cuánto': 'Who moved and by how much',
    ('Qué corregir antes de concluir: valores mal escritos, encabezados, fechas, repetidas y vacíos.'):
        ('What to correct before drawing conclusions: typos, headers, dates, duplicates and blanks.'),
    ('Qué es cada columna y cómo se calcula cada cifra del libro.'):
        ('What each column means and how each figure is calculated.'),
    'Qué pasa': "What's happening",
    'Real': 'Actual',
    'Real hasta {mes}: {real} + {n} meses proyectados': 'Actual through {mes}: {real} + {n} forecast months',
    'Real {periodo}': '{periodo} actual',
    ('Registraban con regularidad y llevan uno o más meses sin hacerlo (descartado el azar). «Aporte '
     'por mes» = promedio de sus últimos 3 meses activos: lo que se deja de ver cada mes.'):
        ('They reported regularly but have gone one or more months without recording beyond what chance '
         'would explain. “Monthly contribution” is the average of their last three active months.'),
    'Registros analizados': 'Records analyzed',
    'Responsable de {nombres}': 'Owner of {nombres}',
    ('Responsables propuestos · Importes en la métrica principal'):
        ('Suggested owners · Amounts in the primary metric'),
    'Riesgo 3 meses': '3-month risk',
    ('Se incluyen las primeras {cantidad} filas de {total} (límite de Excel).'):
        ('This file includes the first {cantidad} of {total} rows (Excel limit).'),
    ('Se listan los {cantidad} primeros de {total} (por desempeño); la posición es sobre todos.'):
        ('Showing the top {cantidad} of {total} by performance. Rank uses the full group.'),
    ('Se listan los {cantidad} primeros de {total}; el total y la participación sí incluyen a todos.'):
        ('The top {cantidad} of {total} are shown. Totals and shares use the full group.'),
    'Segmento': 'Segment',
    'Selección actual': 'Current selection',
    'SerieMensual': 'MonthlySeries',
    'Señal': 'Signal',
    'Sin asignar': 'Unassigned',
    'Sin base': 'No comparison base',
    'Sin cierre comparable': 'No comparable close',
    'Sin dos meses comparables en el archivo': 'Fewer than two comparable months in the file',
    'Sin estimar': 'No estimate',
    'Sin registros este mes': 'No records this month',
    'Sostiene a su grupo ({parte})': 'Sustains its group ({parte})',
    'Su variación (último mes)': 'Own change (last month)',
    ('Suma de enero a {mes}; «acumulado vs año pasado» lo compara con los mismos meses del año anterior.'):
        ('Sum from January through {mes}. “YTD vs last year” compares the same months in the previous year.'),
    ('Suma de los 3 últimos meses ÷ suma de los 3 anteriores − 1.'):
        ('Sum of the last 3 months ÷ sum of the prior 3 months − 1.'),
    'Suma de {metrica}': 'Sum of {metrica}',
    'Tabla dinámica': 'Pivot table',
    ('Tabla dinámica real de Excel: filtra y reorganiza arrastrando campos.'):
        ('Excel pivot table: filter and rearrange by dragging fields.'),
    ('Tabla dinámica real de Excel: se actualiza al abrir. Usa los filtros de arriba o arrastra campos '
     'en «Campos de tabla dinámica» para reorganizarla. Fuente: hoja «{hoja}».'):
        ('This Excel pivot table refreshes on open. Use the filters above or drag fields in the PivotTable '
         'Fields pane. Source: “{hoja}” sheet.'),
    'Tabla dinámica · {dimension}': 'Pivot table · {dimension}',
    'Tabla dinámica · {dimension} por mes': 'Pivot table · {dimension} by month',
    'Tabla dinámica · {primera} y {segunda}': 'Pivot table · {primera} and {segunda}',
    'Tabla mensual': 'Monthly table',
    'TablaDatos': 'DataTable',
    'TablaDatosMes': 'MonthlyDataTable',
    'Tabla_{nombre}': 'Table_{nombre}',
    'Tasa del grupo': 'Group rate',
    ('Tasas por cada 100 de la base (últimos 3 meses). Se exige al menos 1,8 veces la del grupo y una '
     'diferencia que no pueda ser azar (prueba de Poisson, 3 desviaciones).'):
        ('Rates per 100 in the base over the last three months. A signal needs at least 1.8 times the group '
         'rate and a statistically significant difference (Poisson test, three deviations).'),
    ('Tenía registros con regularidad y lleva 1+ meses en cero. Se exige que no pueda ser azar: reporte '
     'estable 12 meses y 2+ meses sin registrar, o un silencio con probabilidad menor al 1% repartido '
     'entre todos los que se revisan (Bonferroni).'):
        ('Recorded regularly, then went at least one month with zero records. The test requires 12 stable '
         'months and at least two empty months, or a gap with a probability below 1% after adjustment for '
         'all comparisons (Bonferroni).'),
    'Tipo detectado': 'Detected type',
    'Todos los indicadores, en todas sus comparaciones': 'All indicators and comparisons',
    ('Todos los indicadores: mes, año pasado, acumulado, últimos 3 meses, meta y 13 meses de historia.'):
        ('All indicators: month, last year, YTD, last three months, goal and 13 months of history.'),
    'Total de los {total}': 'Total across all {total}',
    ('Un valor casi igual a otro mucho más frecuente (una letra de más, sin tilde, espacios).'):
        ('A value nearly identical to a much more common one, such as a typo or a spacing difference.'),
    ('Una fila por persona (o punto): sus últimos 12 meses con escala de color propia (más intenso = su '
     'mejor mes), cómo va frente al año pasado y a su meta, su puesto en el grupo COMPLETO y la señal '
     'que le encontró el análisis a fondo. Filtra por «Señal» para ver solo a quien necesita atención.'):
        ('One row per person or location: 12 months with a separate color scale highlighting the best '
         'month, performance against last year and goal, rank in the full group and the deep dive signal. '
         'Filter by “Signal” to see who needs attention.'),
    ('Una fila por persona y punto: 12 meses, año pasado, meta, posición y señal.'):
        ('One row per person or location: 12 months, last year, goal, rank and signal.'),
    ('Una tabla por dimensión, con TODOS sus valores: mes, mes anterior, mismo mes del año pasado, '
     'acumulado del año y meta. Participación y posición son sobre el total de la dimensión. El estado '
     'compara con la meta propia y, si falta, con el mes anterior completo.'):
        ('One table per dimension with every value: current and previous month, same month last year, YTD '
         'total and goal. Shares and ranks are for the entire dimension. Status compares with each '
         "segment's own goal or previous complete month."),
    'Vacios': 'Blanks',
    'Vacíos': 'Blanks',
    ('Vacíos = celdas sin dato. Un identificador (cédula, NIT, código) no se suma aunque sea un número.'):
        ('Blanks are cells with missing data. Identifiers such as ID numbers or codes are excluded from '
         'sums.'),
    'Validaciones': 'Validations',
    'Validación': 'Validation',
    'Valor al mes': 'Value per month',
    'Valor estimado': 'Estimated value',
    'Valor por unidad': 'Value per unit',
    'Valores distintos': 'Distinct values',
    'Valores mal escritos · {n}': 'Mistyped values · {n}',
    'Valores sin cruce': 'Unmatched values',
    'Var. año corrido': 'YTD change',
    'Var. vs año pasado': 'YoY change',
    'Var. vs mes anterior': 'Change vs prior month',
    'Venden más pero más barato (o al revés)': 'Selling more at lower prices, or the reverse',
    'Ver Diccionario': 'See Dictionary',
    ('Verde = mejora y rojo = empeora; en los indicadores donde subir es malo (quejas, devoluciones) '
     'los colores se invierten. «Calculado» = un indicador que sale de dividir otros dos (por ejemplo '
     'ventas ÷ unidades = valor por unidad).'):
        ('Green means improvement and red means deterioration. The colors are reversed for indicators that '
         'are worse when higher (complaints, returns). A calculated indicator is a ratio, for example sales '
         '÷ units = value per unit.'),
    'Veredicto': 'Conclusion',
    'Vista completa, sin filtros': 'Full view, no filters',
    'Volumen, precio y mezcla': 'Volume, price and mix',
    'Volvieron': 'ResumedRecording',
    'Volvió a registrar': 'Resumed recording',
    'Vs. año pasado': 'Vs. last year',
    'Vs. mes anterior': 'Vs. previous month',
    'de prioridad alta': 'high-priority',
    'de prioridad media': 'medium-priority',
    'de {total} frentes en el plan': 'of {total} priorities in the plan',
    'del {desde} al {hasta}': 'from {desde} to {hasta}',
    'el mes anterior': 'the previous month',
    'el mismo mes del año pasado': 'the same month last year',
    'el último mes completo': 'the last complete month',
    'menos es mejor': 'lower is better',
    'más es mejor': 'higher is better',
    'que van bien': 'on track',
    'vs mismo mes del año pasado': 'vs same month last year',
    'vs promedio de los {total}': 'vs average of all {total}',
    'vs. mes anterior': 'vs. previous month',
    '{actual} contra {anterior} · {metrica}': '{actual} vs {anterior} · {metrica}',
    '{actual} frente a {anterior}': '{actual} vs {anterior}',
    ('{actual} frente a {anterior}. El detalle de cada uno, por {dimension}, está en la hoja «Por '
     'grupos».'):
        ('{actual} vs {anterior}. See the “By group” sheet for details by {dimension}.'),
    '{archivo}  ·  {hoja}  ·  {cantidad} registros': '{archivo}  ·  {hoja}  ·  {cantidad} records',
    ('{calculo} de «{metrica}» por mes, {periodo}. Fuente: columna «{columna}».'):
        ('{calculo} of “{metrica}” by month, {periodo}. Source: “{columna}” column.'),
    '{cantidad} archivo(s) unidos': '{cantidad} file(s) merged',
    '{cantidad} de los {total} registros': '{cantidad} of {total} records',
    ('{cantidad} filas son copia exacta de otra. Si es un pegado doble, inflan las sumas.'):
        ('{cantidad} rows are exact duplicates. If they were pasted twice, they inflate the totals.'),
    '{cantidad} registros en {hoja}': '{cantidad} records in {hoja}',
    '{dimension} × mes': '{dimension} × month',
    '{mes_b} vs {mes_a} · {actual} frente a {anterior}': '{mes_b} vs {mes_a} · {actual} vs {anterior}',
    '{mes} a la fecha (va a medias)': '{mes} to date (month in progress)',
    '{mes} cerró en {valor}': '{mes} closed at {valor}',
    ('{mes} va atrasado: {parte} (lo normal hoy, {normal})'):
        ('{mes} is behind: {parte} (expected by today: {normal})'),
    '{mes}, mes cerrado': '{mes}, closed month',
    ('{mes}. Si el último mes del archivo está a medias, se toma el anterior completo para no comparar '
     'un mes recortado.'):
        ('{mes}. If the last month is still in progress, the previous complete month is used.'),
    ('{metrica}   /   {periodo}   ·   Grupo completo de {n} elementos'):
        ('{metrica}   /   {periodo}   ·   Full group of {n} members'),
    ('{metrica} ({calculo}) cruzada por dimensiones y por mes. Color más intenso = valor más alto.'):
        ('{metrica} ({calculo}) by dimension and month. Darker color means a higher value.'),
    ('{metrica} de {mes} · cada grupo con su subtotal y sus miembros debajo, del mayor al menor'):
        ('{metrica} in {mes} · groups and subtotals with members sorted from highest to lowest'),
    ('{metrica} · los últimos 12 meses de cada uno, con su posición y su señal'):
        ('{metrica} · last 12 months by member, with rank and signal'),
    ('{metrica} · proyectado desde {periodo} con su propio histórico'):
        ('{metrica} · forecast from {periodo} based on its own history'),
    '{metrica}: real contra meta': '{metrica}: actual vs goal',
    ('{n} cosa por corregir. Mientras tanto, lo mal escrito NO se cuenta como otro segmento en el '
     'análisis a fondo. En la app, «🧹 Ordenar y corregir» lo arregla con un clic.'):
        ('{n} issue to correct. The deep dive excludes mistyped values as separate segments. Use “🧹 Tidy & '
         'fix” in the app to correct it.'),
    ('{n} cosas por corregir. Mientras tanto, lo mal escrito NO se cuenta como otro segmento en el '
     'análisis a fondo. En la app, «🧹 Ordenar y corregir» lo arregla con un clic.'):
        ('{n} issues to correct. The deep dive excludes mistyped values as separate segments. Use “🧹 Tidy & '
         'fix” in the app to correct them.'),
    '{n} cumpliendo': '{n} meeting goal',
    '{n} sin cumplir': '{n} missing goal',
    '{parte} de su meta': '{parte} of their goal',
    '{parte} vs. mes anterior': '{parte} vs. previous month',
    '{periodo}   ·   {cantidad} de {total}': '{periodo}   ·   {cantidad} of {total}',
    '{periodo} · {actual} frente a {anterior}': '{periodo} · {actual} vs {anterior}',
    ('{real} ÷ meta del mismo periodo. 100% o más = cumple; {parte}% o más = cerca.'):
        ('{real} ÷ goal for the same period. At least 100% meets the goal and at least {parte}% is close.'),
    ('{unidades}: {variacion} · valor por unidad: {precio}.'):
        ('{unidades}: {variacion} · value per unit: {precio}.'),
    '¿Cómo cerraría el año?': 'Where might the year close?',
    '¿Cómo evoluciona el resultado mes a mes?': 'How are results changing month over month?',
    '¿Cómo ha sido el último año de cada persona?': 'How has each person performed over the last year?',
    '¿Cómo se distribuyen las cifras?': 'How are the figures distributed?',
    ('¿Cómo se reparte cada mes? (tabla dinámica para filtrar y mover campos)'):
        ('How is each month distributed? (Filter and rearrange fields in the pivot table)'),
    '¿Cómo va cada {dimension}?': 'How is each {dimension} doing?',
    ('¿Cómo vamos frente al año elegido y cómo cerraría el año?'):
        ('How are we doing against the selected year, and where might this year close?'),
    '¿Cómo vamos? · {metrica}': 'How are we doing? · {metrica}',
    '¿Cómo van las metas? · {metrica}': 'How are goals progressing? · {metrica}',
    '¿Dónde se concentra la actividad?': 'Where is activity concentrated?',
    '¿En cuánto podríamos cerrar?': 'Where might we close?',
    '¿Quién dejó de registrar o cambió de ritmo?': 'Who stopped recording or changed pace?',
    '¿Qué cambió en cada indicador?': 'What changed in each indicator?',
    '¿Qué datos hay que validar?': 'Which data needs validation?',
    '¿Qué equipos necesitan apoyo?': 'Which teams need support?',
    ('¿Qué explica el resultado y cuáles son las prioridades?'):
        ('What explains the result and what are the priorities?'),
    '¿Qué hacemos esta semana y quién responde?': 'What should we do this week and who owns it?',
    '¿Qué hallazgos merecen atención?': 'Which findings need attention?',
    ('¿Qué hay detrás de cada cifra? (tabla dinámica con todo el detalle)'):
        ('What is behind each figure? (Detailed pivot table)'),
    '¿Qué parte del cambio explica cada factor?': 'How much of the change does each factor explain?',
    '¿Qué registros sustentan las cifras?': 'Which records support the figures?',
    '¿Qué segmentos cumplen y por qué?': 'Which segments are meeting their goals and why?',
    '¿Qué señales conviene revisar?': 'Which signals should we review?',
    '¿Qué significa cada campo?': 'What does each field mean?',
    'Índice    /    Elige una hoja para abrirla': 'Index    /    Choose a sheet to open',
    'Último mes con registro': 'Last month with records',
    'Último periodo vs el anterior': 'Last period vs previous period',
    'Últimos 3 meses vs 3 anteriores': 'Last 3 months vs prior 3',
    '← Inicio': '← Home',
    '← Volver a Inicio': '← Back to Home',
    'Este archivo no tiene el formato del historial consolidado (faltan columnas: {columnas}). Súbelo solo si es el archivo que esta misma herramienta te entregó para descargar.':
        'This file is not in the combined history format (missing columns: {columnas}). Upload it only if it is the file this same tool gave you to download.',
    'Severidad': 'Severity',
    'Impacto': 'Impact',
    'Alcance / filtros': 'Scope / filters',
    'informativos': 'for information',
    'Encontrado: {partes}.': 'Found: {partes}.',
    'Identificador (no se suma)': 'ID (not added up)',
    'Nombre en el informe': 'Name in the report',
    'Papel': 'Role',
    'Nuevo': 'New',
    'Cumple gracias a {nombre}': 'Meets its goal thanks to {nombre}',
    'Mal escrito → {correcto}': 'Misspelled → {correcto}',
    'Ir a:': 'Go to:',
    'Tasa (por 100)': 'Rate (per 100)',
    'Veces el grupo': 'Times the group',
    'Unidades': 'Units',
    'Efecto volumen': 'Volume effect',
    'Efecto precio y mezcla': 'Price and mix effect',
    'Palanca': 'Lever',
    'Nuevos y recuperados': 'New and recovered',
    'Sostiene a {nombre}': 'Carries {nombre}',
    'Calculado · ': 'Calculated · ',
    'Vacias': 'Empty',
    'Cumple gracias a uno': 'Meets the goal thanks to one person',
    'Indicador malo alto': 'High bad indicator',
    'Volumen / mezcla / precio': 'Volume / mix / price',
    'Volumen vs. precio': 'Volume vs. price',
    'Nuevos / recuperados': 'New / recovered',
    'Concepto': 'Concept',
    'búsqueda global: {busqueda}': 'global search: {busqueda}',
    '{n} archivos unidos': '{n} combined files',
    '🔗 Combinado: {hojas}': '🔗 Combined: {hojas}',
    'El conjunto analizado contiene {n} registros y {columnas} columnas. El motor identificó {metricas} métricas, {fechas} campos de fecha, {dimensiones} dimensiones y {ids} identificadores.': 'The analyzed data has {n} records and {columnas} columns. The engine identified {metricas} metrics, {fechas} date fields, {dimensiones} dimensions and {ids} IDs.',
    'El informe necesita un nombre.': 'The report needs a name.',
    'No hay ningún análisis abierto para guardar.': 'There is no open analysis to save.',
    'Ese archivo no es un informe guardado por la app.': 'That file is not a report saved by the app.',
    'Ese informe se guardó con una versión más nueva de la app.': 'That report was saved with a newer version of the app.',
    '{n} hab.': '{n} inhab.',
    '{n} hab/km²': '{n} inhab./km²',
    '{n} habitantes': '{n} inhabitants',
    'Booleano': 'Yes/No',
    'Dato numérico no medible': 'Non-measurable number',
    'Promedio por registro': 'Average per record',
    'Favorable': 'Favorable',
    'Informativo': 'Informational',
    'Negativo': 'Negative',
}
