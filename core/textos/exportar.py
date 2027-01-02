"""Textos de Exportar y las descargas del panel."""

TEXTOS = {
    'A fondo': 'Deep dive',
    'A4 · una página': 'A4 · one page',
    'A4 · una página por persona': 'A4 · one page per person',
    ('Analiza todas las hojas con datos del libro cargado, sin filtros.'):
        ('Analyzes all sheets with data in the uploaded workbook, with no filters.'),
    'Base_unida.xlsx': 'Merged_data.xlsx',
    'CSV (solo datos)': 'CSV (data only)',
    'Como_vamos_{fecha}.xlsx': 'Month_progress_{fecha}.xlsx',
    'Cómo se armó': 'How it was built',
    'Esta hoja no tiene fecha para preparar las fichas.': 'This sheet has no date for the meeting briefs.',
    ('Esta hoja no tiene una fecha para armar el informe semanal.'):
        ('This sheet has no date for the weekly report.'),
    'Excel ejecutivo': 'Executive Excel report',
    'Excel y datos': 'Excel and data',
    ('Exporta **{cantidad}** registros en Excel, PowerPoint, HTML o CSV.'):
        ('Export **{cantidad}** records to Excel, PowerPoint, HTML or CSV.'),
    'Exportar · lleva el análisis': 'Export · take the analysis with you',
    'Fichas para las reuniones 1 a 1 (PDF)': 'One-on-one meeting briefs (PDF)',
    'Filtros: {filtros}': 'Filters: {filtros}',
    ('Genera un informe de la hoja seleccionada, sin filtros.'):
        ('Generates a report for the selected sheet, with no filters.'),
    'Gráficos': 'Charts',
    'Gráficos editables': 'Editable charts',
    'HTML · pesa más porque lleva los datos': 'HTML · larger because it includes the data',
    'Hasta 60.000 filas': 'Up to 60,000 rows',
    'Hoja completa (sin filtros)': 'Entire sheet (no filters)',
    'Hojas en el mismo HTML': 'Sheets in the same HTML file',
    ('Incluye los datos de toda la hoja (hasta 60.000 filas) para que los filtros funcionen sin la app.'):
        ('Includes the entire sheet (up to 60,000 rows) so filters work without the app.'),
    'Informe de la semana (PDF)': 'Weekly report (PDF)',
    'Informe de lo que estás viendo': 'Report on your current view',
    ('Informe dedicado a una sola hoja, más corto que el del libro completo.'):
        ('A shorter report focused on a single sheet.'),
    'Interactivo': 'Interactive',
    ('La presentación del mes lista para proyectar: cifras clave, tendencia, lo más importante con qué '
     'hacer, cómo va cada uno, quién se movió, por qué cambió, qué cambió frente al mes pasado, tus '
     'alertas, hacia dónde va y el plan. Los gráficos son de PowerPoint: se pueden editar.'):
        ("This month's presentation is ready to show: key figures, trends, priorities and actions, "
         'individual performance, who moved, why results changed, what changed since last month, your '
         'alerts, the forecast and the plan. The PowerPoint charts are editable.'),
    'Listo para imprimir o enviar': 'Ready to print or send',
    'Lo que se hizo': 'What was done',
    ('Los datos planos, para cruzar con otras fuentes o cargarlos en otro sistema.'):
        ('Raw data for joining with other sources or uploading to another system.'),
    ('Los {cantidad} registros que ves ahora, en un libro listo para enviar: portada con indicadores y '
     'gráficos, plan de acción, el análisis a fondo (quién dejó de registrar, quién cae o crece más que '
     'el grupo, fichas de cada persona, volumen·precio·mezcla, cierre del año), matrices, tablas '
     'dinámicas, calidad del dato y un diccionario de cómo se calcula cada cifra.'):
        ('The {cantidad} records from your current view in a shareable workbook: a cover with indicators '
         "and charts, an action plan, a deep dive (who stopped recording, who's growing or declining faster "
         'than the group, individual briefs, volume·price·mix and year-end forecast), matrices, pivot '
         'tables, data quality and a glossary of calculations.'),
    'Mensaje': 'Message',
    'Mensajes': 'Messages',
    'Metas {metrica} {mes}.xlsx': 'Goals {metrica} {mes}.xlsx',
    'No hay hojas con datos para este informe.': 'There are no sheets with data for this report.',
    ('No hay personas con datos para preparar fichas.'):
        ('There are no people with data for the meeting briefs.'),
    'Otros informes': 'Other reports',
    'Plan de acción': 'Action plan',
    'Preparar reuniones': 'Prepare for meetings',
    'Presentación para el comité': 'Presentation for the committee',
    'Recomendado para presentar': 'Recommended for presenting',
    ('Se arma con lo que ves ahora ({filtros}). Excel y PowerPoint traen las mismas lecturas del panel, '
     'con títulos que dicen la conclusión.'):
        ("Uses your current view ({filtros}). The Excel and PowerPoint reports share the dashboard's "
         'findings and state the conclusion in their titles.'),
    ('Se arma con tus filtros actuales, en unos segundos.'):
        ('Uses your current filters and takes a few seconds.'),
    ('Se arma con tus filtros actuales. Las tablas dinámicas se actualizan al abrirlo.'):
        ('Uses your current filters. Pivot tables refresh when the file opens.'),
    'Sin filtros': 'No filters',
    'Sin filtros aplicados (vista completa)': 'No filters applied (full view)',
    'Tablas dinámicas': 'Pivot tables',
    'Toda la hoja': 'Entire sheet',
    'Todo el Excel': 'Entire workbook',
    ('Un tablero con cómo va cada hoja y las prioridades de todo el libro.'):
        ('A dashboard with performance by sheet and priorities across the workbook.'),
    ('Un tablero que se usa sin la app ni internet: con cada filtro se recalculan el veredicto, qué '
     'atacar, las alertas, los gráficos y cómo va cada uno.'):
        ('A dashboard that works offline: the conclusion, priorities, alerts, charts and individual '
         'performance update with each filter.'),
    'Una hoja': 'One sheet',
    ('Una hoja A4 con las cifras y lecturas del panel, con los filtros actuales.'):
        ('One A4 page with the figures and findings from the dashboard, using your current filters.'),
    ('Una hoja para el comité: conclusión, avance, equipo, acciones, clientes en juego y alertas.'):
        ('One page for the committee: conclusion, progress, team, actions, customers needing attention and '
         'alerts.'),
    ('Una página A4 por cada persona del grupo visible, ordenadas desde quien más necesita atención.'):
        ('One A4 page per person in the visible group, starting with those who need the most support.'),
    ('Una página por persona: avance frente a su meta, clientes, mezcla y acuerdos concretos.'):
        ('One page per person: progress toward their goal, customers, mix and specific commitments.'),
    ('Usa los datos que ves ahora mismo en el panel, con tus filtros aplicados.'):
        ('Uses the data shown on the dashboard with your current filters.'),
    'anomalias.csv': 'outliers.csv',
    'clientes.csv': 'customers.csv',
    'clientes.xlsx': 'customers.xlsx',
    'cruzada_{dimension}': 'cross_tab_{dimension}',
    'cumplimiento_{dimension}': 'attainment_{dimension}',
    'datos_filtrados.csv': 'filtered_data.csv',
    'distribucion_{dimension}': 'distribution_{dimension}',
    'evolucion_{dimension}': 'trend_{dimension}',
    'ficha_{persona}.pdf': 'brief_{persona}.pdf',
    'fichas_1_a_1_{hoja}.pdf': 'one_on_one_briefs_{hoja}.pdf',
    'hoja': 'sheet',
    'informe_comparativo.html': 'comparison_report.html',
    'informe_filtrado.html': 'filtered_report.html',
    'informe_general_todo_el_excel.html': 'workbook_report.html',
    'informe_interactivo.html': 'interactive_report.html',
    'informe_semana_{hoja}.pdf': 'weekly_report_{hoja}.pdf',
    'informe_{hoja}.html': 'report_{hoja}.html',
    'informe_{hoja}_{fecha}.xlsx': 'report_{hoja}_{fecha}.xlsx',
    'mensajes_del_dia.txt': 'daily_messages.txt',
    'mensajes_del_dia.xlsx': 'daily_messages.xlsx',
    'periodos_{dimension}': 'periods_{dimension}',
    'plan_de_mejora_{fecha}.txt': 'action_plan_{fecha}.txt',
    'plan_de_mejora_{fecha}.xlsx': 'action_plan_{fecha}.xlsx',
    'presentacion_{hoja}_{fecha}.pptx': 'presentation_{hoja}_{fecha}.pptx',
    'registros_comparados.csv': 'compared_records.csv',
    'relacion_{dimension}': 'relationship_{dimension}',
    '{base}_ordenado.xlsx': '{base}_tidied.xlsx',
    '{cantidad} hoja(s)': '{cantidad} sheet(s)',
    ('{cantidad} registros de «{hoja}» con tus filtros actuales. Abre con el resumen para decidir, '
     'sigue con el plan de acción y deja el detalle técnico al final.'):
        ('{cantidad} records from “{hoja}” with your current filters. It opens with a decision summary, '
         'continues with the action plan and ends with the technical details.'),
    '{visibles} de {total} registros': '{visibles} of {total} records',
    '⬇️ Descargar CSV': '⬇️ Download CSV',
    ('💡 Los informes se abren en Chrome o Edge sin internet. Dentro del archivo, <b>▶ Presentar</b> lo '
     'muestra sección por sección a pantalla completa (flechas para avanzar) y <b>Ctrl + P</b> lo '
     'guarda en PDF con todo desplegado.'):
        ('💡 Open the reports offline in Chrome or Edge. In the file, <b>▶ Present</b> shows one section at '
         'a time in full screen (use the arrow keys), and <b>Ctrl + P</b> saves a PDF with all sections '
         'expanded.'),
    'Consolidado': 'Consolidated',
    'Paso': 'Step',
    'Pasos': 'Steps',
    'datos': 'data',
    'todos': 'all',
    '{desde} – {hasta}': '{desde} – {hasta}',
    '{icono} {urgencia} {numero}. {frente}': '{icono} {urgencia} {numero}. {frente}',
    'A quién afecta': 'Who it affects',
    'Archivo de origen': 'Source file',
    'Avance': 'Progress',
    'Clientes': 'Customers',
    'Cómo se mide': 'How to measure it',
    'Metas vs real': 'Goals vs actual',
    'Situación': 'Situation',
    'Urgencia': 'Urgency',
    'Diseño':
        'Design',
    'Extensión':
        'Length',
    'Cuenta el mes en orden: cómo vamos, quién, por qué y qué sigue. Cada lámina se acomoda a lo que tiene para decir, y los gráficos son de PowerPoint: se pueden editar.':
        'It tells the month in order: how we are doing, who, why and what comes next. Each slide adapts to what it has to say, and the charts are native PowerPoint charts you can edit.',
    'Tecnológico':
        'Tech',
    'Editorial':
        'Editorial',
    'Cambia de un informe a otro: el de cada mes se ve distinto.':
        'It changes from one report to the next: each month looks different.',
    'Fondo oscuro y luces. Para pantalla grande.':
        'Dark background with lights. For a big screen.',
    'Claro y sobrio. Para proyectar o imprimir.':
        'Light and sober. To present or print.',
    'Como una revista: títulos grandes y mucho aire.':
        'Like a magazine: large titles and plenty of space.',
    'Completa, con todo el análisis':
        'Full, with the whole analysis',
    'Corta, 7 u 8 láminas con lo esencial':
        'Short, 7 or 8 slides with the essentials',
}
