"""Lo que se puede encontrar con el buscador de arriba: por lo que la persona QUIERE, no por el nombre de la pantalla.

`ASUNTOS` = {pantalla: [(español, inglés, otras palabras con que la gente lo pide)]}. La primera frase de cada pantalla es
la principal. Las otras palabras no se ven: solo sirven para encontrar, y van juntas en los dos idiomas porque hay quien
busca en uno con el panel en el otro. Una pantalla nueva necesita su línea aquí (`tests/buscador_test.py` lo exige).
"""

ASUNTOS = {
    "🏠 Inicio": [
        ("Lo más importante de hoy", "What matters most today",
         "portada principal resumen comenzar empezar volver home start summary overview"),
    ],
    "🧭 Tablero del mes": [
        ("¿Cómo vamos este mes?", "How are we doing this month?",
         "como va el mes how is the month going ventas de este mes meta cumplimiento tablero hoy dia avance dashboard this month sales goal attainment"),
        ("Las ventas de cada día", "Sales by day",
         "diario dias dia de la semana mejor dia lunes viernes daily weekday"),
    ],
    "🆚 Año contra año": [
        ("Comparar este año con el anterior", "Compare this year with last year",
         "ano pasado anos anteriores interanual vs versus frente contra mismo mes historico crecimiento ejecucion cumplimiento "
         "last year previous year over year yoy growth annual"),
        ("¿Cómo vamos a cerrar el año?", "How will the year close?",
         "cierre anual fin de ano diciembre proyeccion del ano year end close annual forecast"),
    ],
    "📆 Avance del mes": [
        ("¿Cuánto falta para la meta y cuánto vender por día?", "How much is left to reach the goal, and how much to sell per day?",
         "falta faltante diario ritmo dias restantes avance detalle remaining pace gap to goal daily target"),
    ],
    "🔔 Mis alertas": [
        ("Avísame cuando algo vaya mal", "Warn me when something goes wrong",
         "alerta alarma aviso regla notificacion umbral campana alerts notify rule threshold"),
    ],
    "📊 Cómo va cada uno": [
        ("¿Quién va bien y quién va atrás?", "Who is doing well and who is behind?",
         "ranking mejor peor asesor vendedor supervisor equipo puesto lista personas region top lider rezagado mal cumple "
         "best worst rep team position leader laggard"),
    ],
    "🧲 Clientes": [
        ("Clientes que dejaron de comprar", "Customers who stopped buying",
         "perdidos dormidos recuperar llamar a quien llamar riesgo cartera clientes lost dormant win back call churn"),
        ("¿Los clientes nuevos se quedan?", "Do new customers stay?",
         "retencion recompra segunda compra fieles nuevos retention repeat loyal new"),
    ],
    "🔎 Seguimiento de un caso": [
        ("Ver a una sola persona, tienda o producto", "See a single person, store or product",
         "buscar asesor vendedor caso ficha individual detalle historia punto one rep profile individual history"),
    ],
    "⚔️ Comparar personas": [
        ("Comparar una persona con otra", "Compare one person with another",
         "versus vs dos asesores vendedores frente cara a cara duelo diferencia two reps head to head"),
    ],
    "🏢 Estructura": [
        ("La estructura comercial, nivel por nivel", "The commercial structure, level by level",
         "jerarquia organigrama jefe supervisor agente pdv punto de venta red hierarchy manager points of sale"),
    ],
    "🗺️ Georreferenciación": [
        ("El mapa: dónde se vende", "The map: where we sell",
         "mapa ciudad ciudades municipio departamento zona zonas region ubicacion geografia georeferenciacion georreferencia "
         "donde lugares crecer map city zone location geography where"),
    ],
    "🔍 A fondo": [
        ("¿Por qué subió o bajó?", "Why did it go up or down?",
         "causa causas razon explicacion motivo cayo caida cambio paso analisis profundo cause reason drop explain change analysis"),
    ],
    "🗓️ Comparar periodos": [
        ("Comparar esta semana, este mes o este trimestre", "Compare this week, month or quarter",
         "semana pasada mes pasado trimestre ultimos dias fechas periodo rango antes previous week last month quarter period dates"),
    ],
    "📈 Canales": [
        ("¿Qué canal crece y cuál cae?", "Which channel grows and which one falls?",
         "canal canales producto categoria linea mezcla tienda digital mayorista channel product category mix"),
    ],
    "📋 Resumen": [
        ("El resumen para gerencia, en una página", "The one-page summary for management",
         "ejecutivo jefe comite sintesis executive boss committee"),
    ],
    "🧾 Descripción": [
        ("Las cifras generales del archivo", "The file's overall figures",
         "descripcion total promedio estadisticas periodo completo graficos description total average statistics charts"),
    ],
    "🚨 Anomalías": [
        ("Datos raros o fuera de lo normal", "Unusual data",
         "anomalia raro extrano atipico error pico sospechoso outlier anomaly strange spike"),
    ],
    "💵 Finanzas": [
        ("Margen, costos y rentabilidad", "Margin, costs and profitability",
         "ganancia utilidad plata dinero ingreso ticket finanzas profit money income revenue finance"),
    ],
    "🎯 Qué atacar": [
        ("¿Qué hacer primero?", "What should we do first?",
         "plan accion acciones prioridad oportunidad oportunidades jugadas atacar mejorar recomendacion action priority opportunity improve"),
    ],
    "🧩 Brechas de mezcla": [
        ("¿Qué producto le falta vender a cada uno?", "Which product should each rep sell more of?",
         "brecha mezcla surtido portafolio empujar oportunidad gap mix portfolio push"),
    ],
    "🔮 Proyección": [
        ("¿Cómo vamos a cerrar el mes?", "How will the month close?",
         "proyeccion pronostico futuro cierre estimado llegamos alcanza proximos meses predecir forecast projection future close predict"),
    ],
    "🧪 Simulador": [
        ("¿Qué pasa si vendemos más?", "What if we sell more?",
         "simular simulador escenario que pasa si probar suponer what if scenario simulate"),
    ],
    "📐 Metas del próximo mes": [
        ("¿Qué meta ponerle a cada uno?", "What goal should each one get?",
         "metas proximo mes repartir presupuesto cuota objetivo sugerida goals next month quota budget target split"),
    ],
    "🔬 Analítica": [
        ("Explorar los datos a mi manera", "Explore the data my way",
         "explorar grafico libre cruzar correlacion distribucion segmentos lente avanzado explore chart correlation distribution advanced"),
    ],
    "⚖️ Comparar archivos": [
        ("Comparar dos archivos", "Compare two files",
         "excel antes despues diferencia corte version files before after difference"),
    ],
    "📨 Mensajes del día": [
        ("¿Qué le escribo hoy a cada uno?", "What should I write to each one today?",
         "mensaje whatsapp correo escribir equipo decir copiar message email team tell"),
    ],
    "✅ Compromisos": [
        ("Lo que se acordó y si se cumplió", "What was agreed and whether it was done",
         "compromiso tarea pendiente acuerdo seguimiento reunion responsable commitment task follow up meeting agreement"),
    ],
    "📅 Mes a mes": [
        ("¿Qué cambió frente al mes pasado?", "What changed since last month?",
         "mes anterior nuevo resuelto evolucion sirvio previous month new solved"),
    ],
    "🧩 Archivos unidos": [
        ("¿Cómo se unieron mis archivos?", "How were my files joined?",
         "varios excel unir juntar cruzar maestro metas multiple join merge"),
    ],
    "🔗 ¿De dónde sale?": [
        ("¿De dónde sale esta cifra?", "Where does this figure come from?",
         "origen numero valor formula cuenta calculo suma comprobar verificar soporte auditar trazabilidad source formula trace audit check proof"),
    ],
    "⚖️ ¿Por qué no cuadra?": [
        ("A otra persona le da una cifra distinta", "Someone else gets a different figure",
         "no cuadra cuadran cuadrar diferencia jefe otro informe distinto conciliar mismatch different reconcile boss other report"),
        ("Comparar mi archivo con el de otro", "Compare my file with someone else's",
         "no cuadra conciliacion dos excel diferencias conciliar reconcile two files differences"),
    ],
    "⏰ Automático": [
        ("Que los datos se actualicen solos", "Have the data update itself",
         "automatico automatizar onedrive sharepoint carpeta sincronizar diario cada dia programar automatic folder sync daily schedule refresh"),
        ("Que los avisos me lleguen solos", "Have the alerts reach me on their own",
         "avisos alertas notificar notificacion correo teams whatsapp llegar mensaje notify notification email alert"),
    ],
    "✂️ Qué usar del archivo": [
        ("Quitar columnas o registros que no cuentan", "Leave out columns or records that don't count",
         "excluir eliminar borrar ignorar anuladas devoluciones pruebas exclude remove ignore cancelled returns"),
        ("El último mes todavía no ha cerrado", "The last month has not closed yet",
         "no cuadra cuadran informes diferentes resultados distintos incompleto parcial mismatch different incomplete partial"),
    ],
    "🧮 Datos": [
        ("Ver la tabla, fila por fila", "See the table, row by row",
         "datos registros filas excel tabla base data records rows table"),
    ],
    "🧹 Ordenar y corregir": [
        ("Corregir errores del archivo", "Fix errors in the file",
         "limpiar limpieza ordenar duplicados repetidos mal escrito fecha clean duplicates misspelled typo"),
    ],
    "✅ Calidad del dato": [
        ("¿Puedo confiar en los datos?", "Can I trust the data?",
         "calidad vacios faltantes confiable completo problemas quality missing blanks reliable"),
    ],
    "🔎 Columnas": [
        ("Cambiar cómo se leyó una columna", "Change how a column was read",
         "columna campo tipo papel metrica reconocer column field type role"),
    ],
    "🗂️ Varias hojas": [
        ("Ver las hojas del archivo", "See the sheets in the file",
         "hoja hojas pestana libro sheet sheets tab workbook"),
    ],
    "📍 Seguimiento consolidado": [
        ("El seguimiento de cada funcionario entre archivos", "Track each employee across files",
         "funcionario empleado evaluacion consolidado employee evaluation tracking"),
    ],
    "📚 Vista principal": [
        ("Consultar el contenido del archivo", "Look up the file's contents",
         "catalogo lista buscar contenido catalog list lookup content"),
    ],
    "🤖 Asistente IA": [
        ("Hacer una pregunta con mis palabras", "Ask a question in my own words",
         "asistente ia chat preguntar inteligencia artificial assistant ai ask"),
    ],
    "⬇️ Exportar": [
        ("Descargar en Excel, PowerPoint, PDF o HTML", "Download as Excel, PowerPoint, PDF or HTML",
         "exportar bajar informe reporte presentacion diapositivas enviar compartir imprimir export report slides share print"),
        ("El informe de la semana para el comité", "The weekly report for the committee",
         "semanal pdf una pagina reunion weekly one page meeting"),
        ("La ficha de cada persona para el uno a uno", "Each person's one-page sheet for the one-on-one",
         "ficha 1 a 1 uno a uno reunion individual pdf 1:1 one on one sheet"),
    ],
    "📘 Guía": [
        ("Aprender a usar la app", "Learn how to use the app",
         "ayuda tutorial guia manual instrucciones como se usa ejemplo help guide how to example"),
        ("Cambiar el color, el tema o el idioma", "Change the color, theme or language",
         "ajustes configuracion oscuro claro modo ingles espanol colores guardar settings dark light mode english spanish save"),
    ],
}

# Lo que se ofrece antes de escribir nada: las preguntas de siempre, en el orden en que se hacen.
POPULARES = ("🧭 Tablero del mes", "🆚 Año contra año", "📊 Cómo va cada uno", "🗺️ Georreferenciación",
             "🔍 A fondo", "🔮 Proyección", "🎯 Qué atacar", "⬇️ Exportar")

TEXTOS = {es: en for asuntos in ASUNTOS.values() for es, en, _ in asuntos}
