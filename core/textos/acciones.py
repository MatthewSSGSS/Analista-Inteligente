"""Textos de acciones."""

TEXTOS = {
    "La mezcla del equipo es pareja: nadie se queda atrás en un producto que pese.":
    "The team's mix is balanced across its major products.",
    "No aparecen brechas con peso suficiente para recomendar una acción.":
    "No mix gaps are large enough to warrant action.",
    "Brechas": "Mix gaps",
    "Venta mensual del equipo": "Team's monthly sales",
    "Cerrar la mitad de la brecha de {producto} con {persona} vale {valor} al mes.":
    "Closing half the gap for {producto} with {persona} is worth {valor} per month.",
    "Cerrar la mitad de {cantidad} brechas de mezcla vale {total} al mes: la mayor, {producto} con "
    "{persona}.":
    "Closing half of {cantidad} mix gaps is worth {total} per month. The largest is {producto} with "
    "{persona}.",
    "Se compara qué parte de su venta hace cada persona en cada producto con la del equipo completo, en "
    "los últimos {meses} meses completos (el mes en curso no cuenta). Una brecha es un producto que pesa"
    " en el equipo y que esa persona vende en menos del 60 % de esa proporción; vale lo que sumaría "
    "cerrando la mitad de la diferencia.":
    "Each person's product share is compared with the full team over the last {meses} complete months. A"
    " gap occurs when their share in a major product is below 60% of the team's share. The value is what"
    " closing half the gap would add.",
    "Al mes en juego": "At stake per month",
    "{producto} con {persona}: {parte} de su venta vs {equipo} del equipo; que {referente} "
    "({referencia}) le cuente cómo lo vende":
    "{producto} with {persona}: {parte} of their sales vs {equipo} for the team. Ask {referente} "
    "({referencia}) to share how they sell it",
    "No hay fecha, persona y producto suficientes para comparar la mezcla.":
    "A date, person, and product are required to compare the mix.",
    "No hay otra columna categórica para usar como producto.":
    "There is no other categorical column to use as product.",
    "⚙️ Ajustar brechas": "⚙️ Mix gap settings",
    "Columna de persona": "Person column",
    "Columna de producto": "Product column",
    "Meses completos": "Complete months",
    "Con estas columnas no hay datos completos para comparar la mezcla.":
    "These columns do not have enough complete data to compare the mix.",
    "Oportunidad de mezcla": "Mix opportunity",
    "{parte} % frente al {grupo} % del equipo": "{parte}% vs {grupo}% for the team",
    "Las brechas que más valen": "Most valuable mix gaps",
    "Valor mensual al cerrar la mitad de la diferencia": "Monthly value of closing half the gap",
    "Las barras comparan persona y producto; el grupo de referencia incluye todas las personas visibles.":
    "Bars compare each person and product against the entire visible team.",
    "Mezcla de cada uno frente al equipo": "Each person's mix vs the team",
    "Cada celda muestra la parte de la venta de esa persona en el producto.":
    "Each cell shows the product's share of that person's sales.",
    "Quién enseña qué": "Who can coach whom",
    "{producto} con {persona}": "{producto} with {persona}",
    "Periodo: {meses} meses completos · venta mensual del grupo: {ventas}.":
    "Period: {meses} complete months · team monthly sales: {ventas}.",
    "vendió {ventas} en promedio": "averaged {ventas} in sales",
    "; su mejor mes cerrado fue {mejor}": "; their best complete month was {mejor}",
    " y este mes va camino a {actual}": " and this month is on track for {actual}",
    "todavía no tiene ventas con qué medir su potencial: arranca con la mediana del grupo (defínela con "
    "él)":
    "has no sales history to estimate potential, so starts at the group median. Confirm the goal with "
    "them",
    "No hay datos para proponer metas": "There is not enough data to suggest goals",
    "Para {mes} se reparten {total}: a {fuera} de {cantidad} les toca más de lo que nunca han vendido.":
    "{total} is allocated for {mes}. {fuera} of {cantidad} would need to beat their best month.",
    "Para {mes} se reparten {total}: todas las metas son alcanzables con lo que ya han hecho.":
    "{total} is allocated for {mes}. All goals are within past performance.",
    "lo que vendió (últimos 3 meses completos)": "their sales over the last 3 complete months",
    "su tendencia": "their trend",
    "sus clientes activos": "their active customers",
    "A cada uno le toca en proporción a {factor}: es lo único que este archivo permite comparar (sin "
    "clientes ni 6 meses de historia para medir su tendencia). ":
    "Goals are proportional to {factor}. The file lacks customer data or six months of history for "
    "trend analysis. ",
    "A cada uno le toca según su potencial: {reparto}. Un factor que el archivo no trae, o que no "
    "distingue a nadie, se deja fuera. ":
    "Each goal reflects potential: {reparto}. Missing factors and factors with no variation are "
    "excluded. ",
    "El total parte de las metas ya fijadas para ese mes.":
    "The allocation uses the goals already set for that month.",
    "{mes} aún no tiene metas: se reparte lo mismo que suman las de hoy ({total}); cámbialo en «⚙️ "
    "Ajustar».":
    "{mes} has no goals yet. The allocation matches current goals ({total}). Change it in “⚙️ Settings”.",
    "El total a repartir se fijó a mano en «⚙️ Ajustar».": "The total was set manually in “⚙️ Settings”.",
    "Sin metas para ese mes, el total es el potencial con un crecimiento de {crecimiento} %.":
    "There are no goals yet, so the total is based on potential with {crecimiento}% growth.",
    "La meta supera el 125 % de su mejor mes registrado.":
    "The goal exceeds 125% of their best month on record.",
    "Conversar el mayor aumento con {nombre}": "Discuss the largest increase with {nombre}",
    "Su sugerida sube {cambio} frente a su meta actual.":
    "Their suggested goal is {cambio} above their current goal.",
    "Total a repartir": "Total to allocate",
    "Frente a las metas de hoy": "Compared with current goals",
    "hoy suman {total}": "current goals total {total}",
    "Alcanzables": "Achievable",
    "Exigentes": "Stretch",
    "Improbables": "Unlikely",
    "Metas del próximo mes": "Next month's goals",
    "Para repartir metas hacen falta una fecha y una cifra.":
    "A date and a metric are required to allocate goals.",
    "Este archivo no trae ambas columnas reconocidas.":
    "The app could not identify both columns in this file.",
    "No encontré una dimensión de personas para repartir.":
    "No people dimension was found for allocating goals.",
    "Elige un archivo con personas y ventas asociadas.": "Choose a file with people and their sales.",
    "a repartir en {mes}": "to allocate for {mes}",
    " · era {anterior} ({signo}{cambio})": " · was {anterior} ({signo}{cambio})",
    " · sin meta antes": " · no previous goal",
    "Cuánto pedirle a cada uno": "Suggested goals by person",
    "El color dice qué tan realista es frente a lo mejor que ha hecho: verde alcanzable, ámbar exigente,"
    " rojo improbable.":
    "Colors show how goals compare with each person's best: green is achievable, amber is a stretch, red"
    " is unlikely.",
    "Por qué a cada uno": "Why each goal was suggested",
    "📋 Ver la tabla completa y descargar las metas": "📋 See the full table and download goals",
    "Metas para cargar (.xlsx)": "Download goals for upload (.xlsx)",
    "⚙️ Ajustar": "⚙️ Settings",
    "Repartir por": "Allocate by",
    "Crecimiento si no hay meta fijada": "Growth if no goal has been set",
    "Historia": "History",
    "Clientes activos": "Active customers",
    "Como otro mes": "Match another month",
    "Rezagados a la mediana": "Bring laggards to the median",
    "Por persona": "By person",
    "Todo el equipo": "Whole team",
    "Ticket": "Transaction value",
    "Reactivar clientes": "Reactivate customers",
    "Con este escenario, {mes} cierra en **{cierre}**": "In this scenario, {mes} closes at **{cierre}**",
    ": {parte} de la meta": ": {parte} of goal",
    " ({signo}{diferencia} frente a si todo sigue igual).": " ({signo}{diferencia} vs the baseline).",
    "Si todo sigue igual, {mes} cierra en **{cierre}**": "At the current pace, {mes} closes at **{cierre}**",
    ": {parte} de la meta.": ": {parte} of goal.",
    "Llevamos {actual} al {corte}; quedan {dias} días. La base es la misma proyección del tablero "
    "({ritmo}).":
    "At {corte}, actual is {actual} and {dias} days remain. The baseline uses the board's forecast "
    "({ritmo}).",
    "Para llegar a la meta, el resto del mes hay que vender **{parte} más** de lo normal, parejo entre "
    "todos.":
    "To meet goal, everyone needs to sell **{parte} more** than usual for the rest of the month.",
    "Ojo: a {nombres} el escenario le pide bastante más que lo mejor que se le conoce (su mejor cierre "
    "de mes o su ritmo de este mes).":
    "The scenario asks {nombres} to exceed their best month or usual current pace by a wide margin.",
    "Si todo sigue igual": "Baseline",
    "{parte} de la meta": "{parte} of goal",
    "proyección del tablero": "board forecast",
    "Con el escenario": "With this scenario",
    "cierre simulado": "projected close",
    "frente a si todo sigue igual": "vs baseline",
    "Faltaría para la meta": "Short of goal",
    "Sobre la meta": "Above goal",
    "si todo sigue igual: {parte}": "at current pace: {parte}",
    "En los últimos {meses} meses, esta misma proyección al día {dia} se equivocó típicamente un "
    "**{tipico}** (el peor mes, {peor}). Por eso el cierre del escenario se lee como **{minimo} a "
    "{maximo}**.":
    "Over the last {meses} months, forecasts issued on day {dia} were typically off by **{tipico}** "
    "(worst month: {peor}). The scenario range is **{minimo} to {maximo}**.",
    "Margen de error": "Margin of error",
    "medido en {meses} meses": "measured over {meses} months",
    " · {base} → {escenario} de su meta": " · {base} → {escenario} of their goal",
    "Le pide {valor} en los {dias} días que quedan, pero no vendió nada este mes ni en los anteriores: "
    "no hay con qué medir si es posible.":
    "It asks for {valor} in the remaining {dias} days. There is no sales history to judge whether that "
    "is achievable.",
    "su mejor cierre de mes real": "their best actual monthly close",
    "el ritmo que ya lleva este mes (mejor que sus cierres anteriores)":
    "their current pace, which is ahead of previous months",
    "Le pide {valor} en los {dias} días que quedan; lo mejor que se le conoce es {referencia}, {origen} "
    "({parte}).":
    "It asks for {valor} in the remaining {dias} days. Their best is {referencia}, based on {origen} "
    "({parte}).",
    "Simulador": "Simulator",
    "Para simular el cierre hacen falta una fecha y una cifra que sumar.":
    "A date and a metric that can be summed are required.",
    "Este archivo no trae las dos cosas que el motor haya podido reconocer.":
    "The app could not identify both in this file.",
    "⚙️ Qué simular": "⚙️ Simulation settings",
    "↺ Volver a la base": "↺ Reset to baseline",
    "Quita todas las palancas: el cierre vuelve a la proyección del tablero.":
    "Clear all adjustments and return to the board forecast.",
    "Por persona o grupo": "By person or group",
    "A quién se le pueden mover las palancas una por una. Primero las que tienen meta.":
    "Choose who to adjust individually. Groups with goals appear first.",
    "No hay datos con fecha para simular.": "There is no dated data to simulate.",
    "{mes} ya está cerrado: no queda mes por simular.": "{mes} has already closed.",
    "El simulador mueve lo que FALTA del mes en curso. Cuando lleguen datos del mes siguiente, podrás "
    "probar escenarios de cierre.":
    "The simulator adjusts the remaining days of the month. Try scenarios when data arrives for the next"
    " month.",
    "Todo el equipo, el resto del mes": "Whole team, rest of the month",
    "Más o menos que lo normal en los días que quedan, para todos.":
    "Adjustment to everyone's usual result for the remaining days.",
    "Que todos terminen el mes como terminaron…": "Have everyone finish the month like…",
    "Lo que cada uno vendió del día equivalente al cierre de ese mes, llevado a los días que quedan.":
    "Each person's result from the equivalent day to that month's close, adjusted for days remaining.",
    "Más (o menos) operaciones": "More or fewer transactions",
    "Visitas, pedidos o ventas que se cierran.": "Visits, orders, or closed sales.",
    "Mayor (o menor) ticket": "Higher or lower transaction value",
    "Cuánto vale en promedio cada operación (precio, mezcla, surtido).":
    "Average transaction value, reflecting price, mix, and product range.",
    "Reactivar clientes que no han comprado ({cantidad})":
    "Reactivate customers who haven't bought ({cantidad})",
    "Compraban al menos 2 de los últimos 3 meses y este mes no. Juntos compraban {valor} al mes.":
    "They bought in at least 2 of the last 3 months and haven't bought this month. Together they used to"
    " buy {valor} per month.",
    "Llevar a los rezagados al cumplimiento mediano del grupo ({parte} % de su meta)":
    "Bring underperformers to the group's median attainment ({parte}% of goal)",
    "Cada uno contra SU meta: no se le pide a nadie vender lo que vende el más grande.":
    "Each person is measured against their own goal.",
    "<p class=\"sim-s\" style=\"margin-top:10px\">Una por una, por {dimension}: cambia el ajuste del resto "
    "del mes o con qué mes termina.</p>":
    "Adjust each {dimension} individually, either by percentage or by matching another month.",
    "La proyección del tablero.": "The board's forecast.",
    "Más o menos que lo normal en lo que falta del mes.":
    "More or less than usual for the rest of the month.",
    "Simulador · corte {corte} · quedan {dias} días": "Simulator · as of {corte} · {dias} days left",
    "De dónde sale la diferencia": "Where the difference comes from",
    "cuánto aporta cada palanca, en el orden en que se aplican":
    "what each adjustment contributes, in the order applied",
    "Quién mueve el escenario · por {dimension}": "Who drives the scenario · by {dimension}",
    "Quién mueve el escenario": "Who drives the scenario",
    "lo que cambia el cierre de cada uno · en ámbar o rojo, lo que le pide más de lo que se le conoce":
    "change in each person's close · amber or red means above their past best",
    "¿Es realista?": "Is it realistic?",
    "lo que el escenario pide contra lo mejor que se le conoce a cada uno":
    "what the scenario asks for compared with each person's best result",
    "Qué tan confiable es la base": "How reliable is the baseline?",
    "Mueve una palanca arriba y la conclusión cambia sola.":
    "Adjust an input above to update the projected close.",
    "Lo que pidas a cada persona se compara con su mejor cierre de mes real: si es improbable, se avisa.":
    "Each person's result is compared with their best actual monthly close. Unlikely scenarios are "
    "flagged.",
    "«Volver a la base» deja todo como la proyección del tablero.":
    "“Reset to baseline” restores the board's forecast.",
    "📋 El escenario completo, persona por persona": "📋 Full scenario by person",
    "Alcanzable": "Achievable",
    "Exigente": "Stretch",
    "Improbable": "Unlikely",
    "Sin historia": "No history",
    "La base es la proyección del tablero: lo que lleva cada uno ÷ lo que normalmente se lleva a esta "
    "altura del mes. El simulador no conoce hechos que el archivo no trae (una campaña, un cierre de "
    "tienda, un cambio de precio): contrástalo con lo que sabes del negocio.":
    "The baseline uses the board forecast: actual so far divided by the usual share at this point in the"
    " month. Consider anything outside the file, such as campaigns, store closures, or price changes.",
    "{cantidad} de {total} están por debajo de la mediana del grupo en {medida} ({mediana}). Los más "
    "lejanos son {nombres}.":
    "{cantidad} of {total} are below the group median in {medida} ({mediana}). The furthest behind are "
    "{nombres}.",
    "Que la mitad de esos {cantidad} alcance la mediana en dos periodos.":
    "Get half of those {cantidad} to the median within two periods.",
    "{nombre} encabeza en {medida}: {valor} ({detalle}). Ojo: eso mide tamaño, no desempeño.":
    "{nombre} leads in {medida}: {valor} ({detalle}). This reflects size.",
    "Que al menos dos casos del tercio inferior se acerquen a {valor}.":
    "Bring at least two cases from the bottom third closer to {valor}.",
    "Que el próximo periodo confirme la mejora en vez de devolverla.":
    "Have the next period confirm the improvement.",
    "El archivo no trae una columna de meta, así que las comparaciones entre grupos se apoyan en lo que "
    "haya.":
    "There is no goal column. Groups are compared using the available measures.",
    "Que el próximo archivo incluya la meta de cada grupo.":
    "Include a goal for each group in the next file.",
    "el próximo mes": "next month",
    "Averiguar qué pasó este mes en {nombres}: la caída es puntual (el mes anterior estaba en su nivel "
    "normal). Revisar clientes que dejaron de comprar, quiebres de inventario y cambios de ruta o de "
    "personal de ese mes.":
    "Find out what happened this month in {nombres}. The decline was isolated and the previous month was"
    " normal. Check for customers who stopped buying, stockouts, and route or staffing changes.",
    "En {nombre} la caída no es de un mes: lleva {meses} meses seguidos bajando (≈{ritmo} por mes) y sin"
    " acción cerraría {mes} en {cierre}. Revisar cobertura y cartera desde que empezó, no solo el último"
    " mes.":
    "{nombre} has declined for {meses} consecutive months (about {ritmo} per month) and would close "
    "{mes} at {cierre} without intervention. Review coverage and accounts from when the slide began.",
    "Revisar con datos la meta de {nombres}: exige superar su mejor mes en más de 10%. O se cambia el "
    "plan (clientes nuevos, canal, precio) o se ajusta la meta.":
    "Review the goal for {nombres}: it requires beating their best month by more than 10%. Adjust the "
    "plan for customers, channels or price, or revise the goal.",
    "Tomar como referencia a {nombre}, quien mejor cumplió su meta ({parte}%): no el que más vende, el "
    "que mejor rinde contra lo que le tocaba. Documentar qué hace distinto y copiar una práctica "
    "concreta.":
    "Use {nombre} as the benchmark for goal attainment ({parte}%). Document what they do differently and"
    " copy one specific practice.",
    "Tomar como referencia a {nombre}, el de mejor resultado en {mes}: documentar qué hace distinto "
    "(ruta, clientes, argumento, surtido) y copiar una práctica concreta.":
    "Use {nombre}, the strongest performer in {mes}, as the benchmark. Take one specific practice from "
    "their routes, customer base, pitch, or assortment.",
    "{nombres}: está dentro de su variación normal; no intervenir, solo confirmar el próximo mes.":
    "{nombres}: within the usual range. Check again next month.",
    "Cada viernes, comparar el acumulado de {nombre} con su línea de objetivo ({hitos}).":
    "Every Friday, compare {nombre}'s running total with their goal line ({hitos}).",
    "Si a mitad de {mes} {nombre} lleva menos de {valor} (40% del objetivo), escalar: reasignar apoyo, "
    "revisar la ruta o ajustar el objetivo con datos.":
    "If {nombre} is below {valor} (40% of goal) halfway through {mes}, escalate: reassign support, "
    "review the route, or revise the goal.",
    "Vale {valor} al mes": "Worth {valor} per month",
    "Es donde más valor hay en juego con los datos de este archivo.":
    "This is where the file shows the most value at stake.",
    "Asignar un responsable por cada uno de {nombres}.": "Assign an owner for each of {nombres}.",
    "Revisar el avance cada semana, no al cierre del mes.": "Review progress weekly before month-end.",
    "{criticos} frente(s) crítico(s) y {atencion} en observación. El orden de abajo es el orden de "
    "atención: lo primero es lo que más pesa.":
    "Critical priorities: {criticos}. Areas to watch: {atencion}. Start with the items with the greatest"
    " impact.",
    "Nada crítico. {atencion} frente(s) en observación y {mejora} oportunidad(es) de mejora.":
    "Nothing critical. Areas to watch: {atencion}. Opportunities to improve: {mejora}.",
    "No hay ningún frente en rojo con los datos visibles. Lo de abajo son mejoras: dónde está el margen "
    "que el archivo sí permite ver.":
    "No priorities are flagged as critical. The items below show where the selected data suggests room "
    "for improvement.",
    "{nombre} es el mejor en {medida}: {valor} ({detalle}).":
    "{nombre} performs best on {medida}: {valor} ({detalle}).",
    "{nombre}: pasar de {actual} a {objetivo} en {mes} ({referencia}) — +{brecha}, unos {semana} por "
    "semana":
    "{nombre}: move from {actual} to {objetivo} in {mes} ({referencia}) — +{brecha}, about {semana} per "
    "week",
    ", o {cantidad} {unidad} más al ticket actual de {ticket}":
    ", or {cantidad} more {unidad} at the current transaction value of {ticket}",
    "semana {numero}: {valor}": "week {numero}: {valor}",
    ": ahí está el {parte}% del cambio": ": it accounts for {parte}% of the change",
    "Entrar primero por {donde}{peso}.": "Start with {donde}{peso}.",
    "Escribe quién se hace cargo de este frente.": "Enter the owner of this priority.",
    "Sale de los pasos marcados en cada plan.": "Taken from the steps marked complete in each plan.",
    "⬇ Descargar plan de acción (Excel)": "⬇ Download action plan (Excel)",
    "⬇ Descargar resumen (texto)": "⬇ Download summary (text)",
    "📋 Resumen listo para pegar en un correo o un chat": "📋 Summary to paste into an email or chat",
    "<span class=\"plan-dato\">{estado} · {hechos} de {total} pasos</span>":
    "{estado} · {hechos} of {total} steps",
    "{hechos} de {total} pasos completados": "{hechos} of {total} steps completed",
    "🎯 Cómo se sabe que funcionó": "🎯 How to measure success",
    "📅 Control semanal": "📅 Weekly check-in",
    "🚨 Cuándo escalar": "🚨 When to escalate",
    "Por qué importa": "Why it matters",
    "La primera jugada vale": "Value of the first play",
    "Críticos": "Critical",
    "atender primero": "act first",
    "En observación": "Watch",
    "revisar este periodo": "review this period",
    "Oportunidades": "Opportunities",
    "margen disponible": "room to improve",
    "Avance del plan": "Plan progress",
    "{hechos} de {total} pasos": "{hechos} of {total} steps",
    " · {cantidad} sin responsable": " · {cantidad} without an owner",
    " **Quiénes:** {nombres}.": " **Who:** {nombres}.",
    " · {parte} % del cambio": " · {parte}% of change",
    "de {inicio} a {fin}{parte}": "from {inicio} to {fin}{parte}",
    "Dentro de **{nombre}**, por {dimension}: {partes}.": "Within **{nombre}**, by {dimension}: {partes}.",
    "Volumen (operaciones)": "Volume (transactions)",
    "{parte} % de operaciones": "{parte}% in transactions",
    "Ticket (valor por operación)": "Value per transaction",
    "{parte} % de ticket": "{parte}% in transaction value",
    "**Qué hacer:** ": "**What to do:** ",
    " (el mes en curso va a medias y se dejó fuera)": " (excludes the month in progress)",
    "Qué atacar": "What to tackle",
    "vale la primera al mes": "per month for the first play",
    "Qué atacar primero": "What to tackle first",
    "en orden de lo que vale al mes · empieza por la de arriba": "ranked by monthly value",
    "Recuperar lo perdido, cerrar la meta y subir a los rezagados pueden solaparse (un caso puede estar "
    "en dos): no se suman entre sí.":
    "Recovery, goal gaps, and support for laggards can overlap. Their values should be considered "
    "individually.",
    "Dónde nació el cambio · por {dimension}": "Where the change started · by {dimension}",
    "lo que puso o quitó cada uno": "how each one added or lost value",
    "La palanca · volumen o ticket": "Driver · volume or transaction value",
    "si cambió por cuántas operaciones o por cuánto vale cada una":
    "whether transaction count or value per transaction changed",
    "No hay hallazgos que convertir en plan con los datos visibles. Si esperabas ver algo aquí, revisa "
    "los filtros activos.":
    "There are no actionable findings in the visible data. Check the active filters if you expected a "
    "plan.",
    "El tablero del plan": "Action plan board",
    "cada frente por urgencia, con quién lo lleva y su avance":
    "priorities by urgency, with owners and progress",
    "Asignar responsables y fechas": "Assign owners and dates",
    "Escribe quién se hace cargo de cada frente y para cuándo. El tablero se actualiza solo.":
    "Enter an owner and due date for each priority. The board updates automatically.",
    "Plan detallado": "Detailed plan",
    "Cada frente con sus metas por caso (calculadas con su historia), los pasos para marcar, el control "
    "semanal y cuándo escalar.":
    "Each priority has goals based on the case history, a checklist, weekly check-ins, and an escalation"
    " trigger.",
    "No hay planes en esta categoría con los datos visibles.":
    "There are no plans in this category with the visible data.",
    "Los planes salen del análisis de este archivo con los filtros activos. No incorporan lo que el "
    "archivo no contenga, como una campaña, un cierre o un cambio de precio, así que conviene "
    "contrastarlos con lo que sabes del negocio. Responsables, fechas y pasos marcados se guardan "
    "mientras dure la sesión: descarga el Excel para conservarlos.":
    "Plans use the visible data. Consider factors not captured in the file, such as campaigns, closures,"
    " or price changes. Owners, dates, and completed steps are kept during the session. Download Excel "
    "to retain them.",
    "El daño está concentrado: si no se atiende a esos pocos, el total no se recupera aunque todo lo "
    "demás mejore.":
    "The decline is concentrated. The total will recover only if those few cases improve.",
    "Confirmar con {nombres} que la caída es real y no un problema de registro.":
    "Check with {nombres} that the decline is real and not a reporting issue.",
    "Identificar qué cambió en el último periodo para cada uno: operación, precio, inventario o "
    "competencia.":
    "Find what changed last period in each case: operations, price, stock, or competition.",
    "Fijar una meta de recuperación por caso y un responsable por nombre.":
    "Set a recovery goal and name an owner for each case.",
    "Revisar el avance en el siguiente corte, sin esperar al cierre del trimestre.":
    "Check progress at the next reporting date.",
    "Que {primero} recupere al menos la mitad de lo que perdió en el próximo periodo.":
    "Have {primero} recover at least half the loss next period.",
    "La caída está repartida, así que no hay culpables: la causa es del proceso y perseguir casos uno "
    "por uno no la corrige.":
    "A widespread decline points to a shared process issue. Reviewing individual cases is unlikely to "
    "resolve it.",
    "Descartar primero lo transversal: cambio de precio, de disponibilidad, de proceso o del calendario.":
    "Start by checking shared factors: price, availability, process, or schedule changes.",
    "Comparar contra el mismo periodo del año anterior antes de concluir que es un problema nuevo.":
    "Compare with the same period last year to see whether the issue is new.",
    "Si la causa es externa, ajustar las metas en vez de exigir a cada área lo que no depende de ella.":
    "If the cause is external, adjust goals to what each team can influence.",
    "Que el total deje de caer en el próximo periodo, medido contra el mismo mes del año pasado.":
    "Stop the decline next period, measured against the same month last year.",
    "Tres periodos seguidos a la baja ya es una tendencia. Cada periodo que pasa, la recuperación cuesta"
    " más.":
    "Three consecutive periods of decline indicate a trend. The longer it lasts, the harder it is to "
    "recover.",
    "Revisar {nombres} empezando por el primer periodo de la caída, que es donde está la causa.":
    "Review {nombres} from the period when the decline began to identify the cause.",
    "Decidir explícitamente si se interviene o se acepta la salida: dejarlo correr es la peor de las "
    "dos.":
    "Decide whether to intervene or accept the loss.",
    "Si se interviene, definir qué cambia concretamente y para cuándo.":
    "If you intervene, specify the changes and deadlines.",
    "Que {primero} rompa la racha: un solo periodo al alza ya confirma que la intervención sirvió.":
    "Have {primero} reverse the trend with an increase next period.",
    "Una ausencia total no es una caída: o dejó de operar, o dejó de reportar. Las dos cosas se "
    "corrigen, pero distinto.":
    "A complete absence can mean operations stopped or reporting stopped. The response depends on which "
    "happened.",
    "Contactar {nombres} y confirmar si es cierre, pausa o falla de captura.":
    "Contact {nombres} and confirm whether they closed, paused, or had a recording issue.",
    "Si es falla de captura, recuperar los datos del periodo antes de que se pierdan.":
    "If records are missing, recover them before they are lost.",
    "Si es cierre, sacarlos de la base comparable para que no ensucien las tendencias futuras.":
    "Exclude closed operations from future like-for-like comparisons.",
    "Que en el próximo corte no quede ningún caso sin clasificar entre cierre, pausa o error de "
    "registro.":
    "By the next reporting date, classify each case as closed, paused, or a data entry error.",
    "La meta es el compromiso que ya existía. No llegar tiene dos lecturas —meta mal puesta o desempeño "
    "corto— y hay que separarlas.":
    "A goal represents an existing commitment. A miss can reflect an unrealistic goal or weaker "
    "performance.",
    "Revisar con {nombres} si la meta era alcanzable con los recursos que tenían.":
    "Ask {nombres} whether the goal was achievable with the resources available.",
    "Donde la meta era razonable, acordar un plan de recuperación con cifra y fecha.":
    "Where the goal was realistic, agree on a recovery amount and date.",
    "Donde la meta no lo era, corregirla ahora: una meta imposible deja de orientar a nadie.":
    "Revise unrealistic goals now so they can guide decisions.",
    "Que {primero} suba su cumplimiento en el próximo corte, aunque no llegue al 100%.":
    "Have {primero} improve attainment at the next reporting date, even if it remains below 100%.",
    "La brecha contra la mediana es el potencial más barato que hay: no requiere crecer el mercado, solo"
    " igualar lo que ya hace la mitad del grupo.":
    "Matching what half the group already achieves offers a path to growth without expanding the market.",
    "Mirar qué tienen en común {nombres}: puede ser tamaño, zona o surtido, y no desempeño.":
    "Check what {nombres} share, such as size, coverage, or product range.",
    "Si la causa es estructural, ajustar la expectativa; si no, definir un plan de nivelación.":
    "Adjust expectations if the cause is structural. Otherwise, agree on a catch-up plan.",
    "Emparejar cada rezagado con alguien del grupo que sí llega, y copiar la práctica concreta.":
    "Pair each laggard with a peer who meets the benchmark and copy one specific practice.",
    "Que la mitad de los rezagados alcance la mediana del grupo en dos periodos.":
    "Get half the laggards to the group median in two periods.",
    "En esta métrica el problema es tener más, no menos, y el exceso está concentrado en pocos casos.":
    "A high value is a problem for this metric, and a few cases account for most of the excess.",
    "Aislar los casos de {nombres} y revisar cuánto lleva cada uno en esa situación.":
    "Isolate the cases for {nombres} and check how long each has been affected.",
    "Definir el límite aceptable y qué pasa cuando se cruza.":
    "Define an acceptable limit and what to do when it is exceeded.",
    "Atacar primero el caso más grande: es donde una corrección tiene más recorrido.":
    "Start with the largest case, where a correction would have the greatest impact.",
    "Que {primero} baje al nivel normal del archivo en el próximo corte.":
    "Bring {primero} back to the usual level by the next reporting date.",
    "La tasa dice si el problema es del proceso o de unos pocos. Confundirlos hace que se corrija donde "
    "no duele.":
    "The rate shows whether the problem is widespread or affects a few cases.",
    "Revisar los casos de {primero}, que tiene la tasa más alta y no solo más casos.":
    "Review cases for {primero}, who has the highest rate.",
    "Comparar su forma de trabajar con la de quien tiene la tasa más baja.":
    "Compare how they work with the owner who has the lowest rate.",
    "Ajustar el proceso donde se vea la diferencia, y volver a medir la tasa, no el conteo.":
    "Adjust the process where it differs, then measure the rate again.",
    "Que la tasa de {primero} baje hasta el promedio del archivo.":
    "Reduce the rate for {primero} to the file average.",
    "Un cero no es un valor bajo, es una ausencia. Mezclado con el resto, arrastra hacia abajo cualquier"
    " promedio y esconde el problema real.":
    "A zero may represent no activity or a missing entry. Including it in an average can hide the "
    "underlying issue.",
    "Empezar por {primero}, que es donde más se concentran.":
    "Start with {primero}, where most zeros are concentrated.",
    "Si son reales, tratarlos como casos sin actividad y no como bajo desempeño.":
    "Treat confirmed zeros as cases with no activity.",
    "Que la proporción de registros en cero baje, o que quede documentado por qué son legítimos.":
    "Reduce the share of zeros or document why they are valid.",
    "Depender de unos pocos es una fortaleza mientras dure. El riesgo no es que vayan mal, es que se "
    "caiga uno.":
    "A few contributors account for much of the result. Losing one would affect the whole group.",
    "Verificar qué tan estable es la relación con {nombres}.":
    "Check how stable the relationships with {nombres} are.",
    "Calcular qué pasaría con el total si el primero se cae, y decidir si ese riesgo es aceptable.":
    "Estimate the effect on the total if the leading contributor is lost, then decide whether that risk "
    "is acceptable.",
    "Definir un plan de diversificación con plazo, aunque sea gradual.":
    "Set a timeline for gradually diversifying the business.",
    "Que el peso del primero baje, o que exista un plan de contingencia escrito por si se cae.":
    "Reduce the leading contributor's share or document a contingency plan.",
    "Si son errores están inflando promedios y rankings; si son reales son los casos que más enseñan. Lo"
    " que no se puede es dejarlos sin clasificar.":
    "Entry errors can inflate means and rankings. Genuine outliers can reveal important cases.",
    "Revisar los registros de {nombres}, que concentran los atípicos.":
    "Review records for {nombres}, where outliers are concentrated.",
    "Marcar cada uno como error de captura o como caso real.":
    "Classify each as an entry error or a genuine result.",
    "Corregir los errores y estudiar los casos reales: ahí suele estar la mejor práctica o el peor "
    "fallo.":
    "Correct the errors and review the genuine cases for practices or failures worth studying.",
    "Que no quede ningún atípico sin clasificar antes del próximo corte.":
    "Classify all outliers before the next reporting date.",
    "Cada corte que use esa columna deja fuera esas filas sin avisar, así que los totales por segmento "
    "no cuadran con el total del archivo.":
    "Breakdowns using that column skip these rows, so segment totals do not match the file total.",
    "Decidir qué se hace con las filas incompletas: completarlas, excluirlas o reportarlas aparte.":
    "Decide whether to complete, exclude, or separately report incomplete rows.",
    "Corregir el punto de captura para que dejen de llegar vacías.":
    "Fix data collection so the affected field is filled in.",
    "Volver a leer los indicadores afectados una vez completada la información.":
    "Recheck the affected metrics once the information is complete.",
    "Que el porcentaje de vacíos baje por debajo del 10% en la columna más afectada.":
    "Reduce the missing share below 10% in the worst affected column.",
    "Corregir los registros señalados en el origen, no en la copia.":
    "Correct the flagged records at the source.",
    "Revisar por qué el sistema los permitió, para que no vuelvan.":
    "Check why the system accepted the values and prevent them from recurring.",
    "Que el próximo archivo llegue sin ninguno de estos errores.":
    "Verify that the next file has none of these errors.",
    "Confirmar si es un cruce repetido o si el identificador no es único de verdad.":
    "Check whether a join duplicated rows or the identifier is not unique.",
    "Si es lo primero, rehacer el cruce y volver a leer los totales.":
    "If a join caused the duplicates, run it again and recalculate the totals.",
    "Que el identificador no se repita en el próximo archivo.":
    "Verify that identifiers are unique in the next file.",
    "Subir a los rezagados hasta la mediana": "Bring laggards to the median",
    "Es el crecimiento más barato disponible: no exige ganar mercado nuevo, solo igualar lo que ya hace "
    "la mitad del grupo.":
    "Matching what half the group already achieves offers a path to growth without expanding the market.",
    "Emparejar a {nombres} con alguien del grupo que sí llega a la mediana.":
    "Pair {nombres} with someone in the group who meets the median.",
    "Copiar una práctica concreta y medible, no un objetivo general.":
    "Copy one concrete, measurable practice.",
    "Revisar la brecha en dos periodos.": "Review the gap in two periods.",
    "Replicar lo que hace el líder": "Replicate the leader's practices",
    "El mejor del grupo ya demostró que el resultado es alcanzable con las mismas condiciones del "
    "archivo.":
    "The group's strongest performer has shown that the result is achievable.",
    "Documentar qué hace {primero} distinto del resto.": "Document what {primero} does differently.",
    "Probarlo en dos casos del tercio inferior antes de extenderlo.":
    "Try it with two cases in the bottom third before expanding.",
    "Medir el efecto antes de convertirlo en norma.":
    "Measure the effect before making it standard practice.",
    "Sostener lo que está creciendo": "Sustain what is growing",
    "Un crecimiento sin explicación se apaga solo. Entender por qué sube es lo que permite repetirlo.":
    "Understanding what drove growth helps repeat it.",
    "Identificar qué explica el avance reciente y si depende de algo puntual.":
    "Find what drove the recent improvement and check for one-off effects.",
    "Asegurar los recursos que lo sostienen antes de que se caiga por falta de apoyo.":
    "Protect the resources that support the improvement.",
    "Poner metas al archivo": "Add goals to the file",
    "Sin meta, cualquier comparación entre grupos mide tamaño y no desempeño: el grande siempre gana por"
    " serlo.":
    "Comparing totals favors larger groups. Goals let the panel compare attainment.",
    "Agregar una columna de meta por grupo y periodo al archivo.": "Add a goal column by group and period.",
    "Con eso, el panel compara cumplimiento y el ranking pasa a medir mérito.":
    "Use the attainment ranking to compare performance.",
    "los casos señalados": "the flagged cases",
    "el primero de la lista": "the first on the list",
    " Además suele quedarse corta ({parte} en la mediana).":
    " It also tends to run low (median error: {parte}).",
    " Además suele pasarse ({parte} en la mediana).": " It also tends to run high (median error: {parte}).",
    "Lo normal (la proyección)": "Baseline forecast",
    "Lleva": "Actual so far",
    "Si sigue igual": "Baseline",
    "Ajuste %": "Adjustment %",
    "Terminar como": "Finish like",
    "Cumple (base → escenario)": "Attainment (baseline → scenario)",
    "Mejor cierre real": "Best actual close",
    "¿Realista?": "Realistic?",
    "Nombre": "Name",
    "🎚️ Arma tu escenario": "🎚️ Build your scenario",
    "Todo se aplica a lo que falta del mes ({dias} días). Lo que ya se vendió no cambia.":
    "Adjustments apply to the {dias} remaining days. Sales already recorded stay as they are.",
    "Historia promedio": "Historical average",
    "Parte del potencial": "Share of potential",
    "Meta actual": "Current goal",
    "Sugerida": "Suggested goal",
    "Realismo": "Feasibility",
    "alcanzable": "achievable",
    "exigente": "stretch",
    "improbable": "unlikely",
    "sin historia": "no history",
    "Equipo": "Team",
    "Caída fuera de lo normal: {desviaciones} desviaciones por debajo de su promedio de {meses} meses "
    "({promedio}); no es variación del día a día.":
    "Unusual decline: {desviaciones} deviations below the {meses}-month average ({promedio}), beyond "
    "typical variation.",
    "Caída moderada: {desviaciones} desviaciones por debajo de su promedio de {meses} meses "
    "({promedio}).":
    "Moderate decline: {desviaciones} deviations below the {meses}-month average ({promedio}).",
    "Dentro de su variación normal ({desviaciones} desviaciones): vigilar antes de intervenir.":
    "Within usual variation ({desviaciones} deviations). Monitor before intervening.",
    "Por encima de lo normal: {desviaciones} desviaciones sobre su promedio.":
    "Above normal: {desviaciones} deviations above average.",
    "No es de un mes: lleva {meses} meses seguidos cayendo (≈{variacion} menos por mes); sin acción "
    "cerraría el próximo mes en {estimado}.":
    "Sales have fallen for {meses} consecutive months (about {variacion} per month). At this pace, next "
    "month closes at {estimado}.",
    "Dos meses seguidos a la baja (≈{variacion} por mes): todavía se corrige rápido.":
    "Two months in decline (about {variacion} per month), with time to correct it.",
    "Es una caída puntual: hasta el mes anterior estaba en su nivel normal, así que algo pasó este mes "
    "(un cliente, un quiebre de inventario, un cambio de ruta o de personal).":
    "This decline is isolated. Check for customer losses, stockouts, or changes in routes or staffing "
    "this month.",
    "🔻 Caída anómala · z {z}": "🔻 Unusual decline · z {z}",
    "🔻 Caída moderada · z {z}": "🔻 Moderate decline · z {z}",
    "〰️ Variación normal · z {z}": "〰️ Usual variation · z {z}",
    "🔺 Sobre lo normal · z {z}": "🔺 Above normal · z {z}",
    "📉 {meses} meses cayendo": "📉 Down for {meses} months",
    "⚡ puntual (solo este mes)": "⚡ isolated (this month only)",
    "Sin historia suficiente": "Not enough history",
    "Ya está en el objetivo: el trabajo es sostenerlo.":
    "The goal is already met. Focus on sustaining the result.",
    "La brecha cabe en su variación normal de un mes a otro.":
    "The gap is within the usual month-to-month variation.",
    "Exigente pero realista: ya lo logró en {mes} ({valor}).":
    "A stretch but realistic: they achieved it in {mes} ({valor}).",
    "Pide superar su mejor mes ({valor}, {mes}) en {parte}%: un esfuerzo extra, no un cambio de fondo.":
    "The goal is {parte}% above their best month ({valor}, {mes}) and calls for extra effort.",
    "Exige superar su mejor mes ({valor}, {mes}) en {parte}%: requiere un cambio de fondo (nuevos "
    "clientes, canal o precio), no solo más esfuerzo.":
    "The goal is {parte}% above their best month ({valor}, {mes}). It will likely take new customers, a "
    "different channel, or a price change.",
    "Sin historia suficiente para juzgar qué tan alcanzable es.":
    "There is not enough history to judge how achievable this is.",
    "Ya en el objetivo": "At goal already",
    "Cabe en su variación normal": "Within usual variation",
    "Ya lo logró: {valor} en {mes}": "Already achieved: {valor} in {mes}",
    "{parte}% sobre su récord ({valor})": "{parte}% above their record ({valor})",
    "El último mes está {desviaciones} desviaciones {direccion} del promedio de los {meses} anteriores: "
    "el cambio es real, no ruido.":
    "The last month is {desviaciones} deviations {direccion} the average of the preceding {meses} "
    "months, beyond usual variation.",
    "El último mes está {desviaciones} desviaciones {direccion} de su promedio: un cambio a tomar en "
    "serio, aunque todavía podría ser en parte variación normal.":
    "The last month is {desviaciones} deviations {direccion} average. Take the change seriously and keep"
    " monitoring.",
    "El último mes está a solo {desviaciones} desviaciones de su promedio: está dentro de la variación "
    "normal. Conviene vigilar y confirmar el próximo mes antes de mover recursos.":
    "The last month is within usual variation, just {desviaciones} deviations from average. Check again "
    "next month before moving resources.",
    "🎚️ Filtrar todos los archivos a la vez": "🎚️ Filter all files at once",
    "Se aplica a los {cantidad} archivos comparados usando la columna equivalente de cada uno, aunque se"
    " llame distinto (ej. 'Región' vs 'REGION_'). Los archivos que no tengan esa dimensión quedan sin "
    "filtrar en vez de vaciarse por error.":
    "The filter applies to the equivalent column in all {cantidad} files, even if it has a different "
    "name like “Región” or “REGION_”. Files without a match are left as they are.",
    "Aplicar filtros": "Apply filters",
    "No se pudo recalcular la comparación con ese filtro: {error}":
    "Could not rerun the comparison with this filter: {error}",
    "Quitar filtros": "Clear filters",
    "<div class=\"data-badge\" style=\"display:inline-block;margin-bottom:8px;\">Filtros activos en la "
    "comparativa: {filtros}</div>":
    "Active comparison filters: {filtros}",
    "Métricas a comparar": "Metrics to compare",
    "Elige qué indicadores destacar en las tarjetas y el gráfico. El resto de las pestañas de abajo "
    "siguen mostrando la comparación completa.":
    "Choose the metrics to highlight in the cards and chart. The tabs below show the full comparison.",
    "Selecciona al menos una métrica para ver las tarjetas y el gráfico de comparación directa.":
    "Select at least one metric to see the cards and chart.",
    "Comparación directa": "Direct comparison",
    "HALLAZGO COMPARATIVO": "COMPARISON FINDING",
    "Resumen": "Summary",
    "Ganadores y caídas": "Gains and declines",
    "📋 Registros": "📋 Records",
    "Variables comparables": "Comparable variables",
    "No se encontraron métricas compatibles para comparar.":
    "No compatible metrics were found for comparison.",
    "### Cambios por dimensión": "### Change by dimension",
    "**{dimension}** · usando **{metrica}**": "**{dimension}** · using **{metrica}**",
    "#### 🟢 Mayor mejora · {dimension}": "#### 🟢 Largest gain · {dimension}",
    "#### 🔴 Mayor caída · {dimension}": "#### 🔴 Largest decline · {dimension}",
    "Cada fila real de los archivos comparados (ya con tus filtros aplicados), no un agregado. Las "
    "columnas que coinciden entre archivos (como una dimensión o una métrica compartida) quedan bajo un "
    "mismo nombre; el resto conserva su nombre original.":
    "Individual records from the compared files after filtering. Matching columns share a header, and "
    "the others keep their original names.",
    "No hay registros para mostrar con la selección actual.":
    "There are no records to show for this selection.",
    "{cantidad} registros mostrados (de los {total} totales en los archivos comparados).":
    "Showing {cantidad} of {total} records across the compared files.",
    "⬇️ Descargar estos registros en CSV": "⬇️ Download these records as CSV",
    "Último": "Last",
    "No se encontraron variables equivalentes.": "No equivalent variables were found.",
    "#### 🌐 Informe HTML de esta comparación": "#### 🌐 HTML comparison report",
    "Sin filtros aplicados": "No filters applied",
    "Genera un HTML listo para compartir con exactamente lo que ves aquí — {cantidad} archivos, filtros:"
    " {filtros}.":
    "Generate an HTML report of the comparison for sharing. Files: {cantidad}. Filters: {filtros}.",
    "🌐 Exportar informe comparativo": "🌐 Export comparison report",
    "No se pudo preparar el informe comparativo: {error}":
    "The comparison report could not be prepared: {error}",
    "{n} frente para trabajar.": "{n} priority to work on.",
    "{n} frentes para trabajar.": "{n} priorities to work on.",
    "al mes · {jugada}": "per month · {jugada}",
    "Todos": "All",
    "🔴 Críticos": "🔴 Critical",
    "🟡 En observación": "🟡 Watch",
    "🟢 Oportunidades": "🟢 Opportunities",
    "⚠️ Con alerta": "⚠️ With alerts",
    "Hecho": "Done",
    "Pendiente": "Pending",
    "En curso": "In progress",
    "Vencido": "Overdue",
    "Sin fecha": "No date",
    " · vencido": " · overdue",
    "Atender primero": "Act first",
    "Revisar este periodo": "Review this period",
    "Margen disponible": "Room to improve",
    "Nada en esta categoría": "Nothing in this category",
    "Frente": "Priority",
    "✏️ Responsable": "✏️ Owner",
    "✏️ Fecha compromiso": "✏️ Due date",
    "Alerta": "Alert",
    "Fecha compromiso": "Due date",
    "{hechos}/{total} pasos": "{hechos}/{total} steps",
    "Plan de acción · marca cada paso cuando esté hecho": "Action plan · mark each step as you complete it",
    "PLAN DE MEJORA · {fecha}": "ACTION PLAN · {fecha}",
    "Responsable: {nombre}": "Owner: {nombre}",
    "sin asignar": "unassigned",
    "Fecha: {fecha}": "Due: {fecha}",
    "{estado}, {hechos} de {total} pasos": "{estado}, {hechos} of {total} steps",
    "   Cómo se mide: {medida}": "   Measure: {medida}",
    "¿Alcanzable?": "Achievable?",
    "Datos de la zona": "Zone data",
    "No encontramos registros asociados a ese punto.": "No records were found for that point.",
    "Personas / agentes": "People / reps",
    "Vs. otras zonas": "Vs. other zones",
    "Promedio otras zonas": "Average of other zones",
    "Zona vs. promedio de otras zonas": "Zone vs average of other zones",
    "¿{zona} está por encima o por debajo del resto?": "Is {zona} above or below the other zones?",
    "Resto de zonas": "All other zones",
    "<b>{parte}%</b><br><span style='font-size:10px'>participación</span>": "{parte}% share",
    "Peso de la zona": "Zone share",
    "Qué porcentaje del resultado total representa {zona}":
    "How much of the overall result comes from {zona}?",
    "Evolución de la zona": "Zone trend",
    "Cómo se comportó {metrica} en {zona}": "How {metrica} changed in {zona}",
    "Sobre promedio zona": "Above zone average",
    "Bajo promedio zona": "Below zone average",
    "Rendimiento de agentes": "Rep performance",
    "Quién está por encima o por debajo del promedio de la zona · {zona}":
    "Who is above or below the zone average · {zona}",
    "Qué mueve la zona: {dimension}": "What drives the zone: {dimension}",
    "Top elementos que explican el resultado de {zona}": "Top contributors to {zona}",
    "Ver registros de la zona": "See zone records",
    "Mostrando 100 de {cantidad} registros de esta ubicación.":
    "Showing 100 of {cantidad} records for this location.",
    "Los lugares de este archivo no son de Colombia: se muestra el mapa general. El color dice el tamaño"
    " (azul más intenso = más alto). Haz clic en un punto para ver su información.":
    "The locations are outside Colombia, so the general map is shown. Darker blue indicates a higher "
    "value. Click a point for details.",
    "Métrica del mapa": "Map metric",
    "Número de registros": "Record count",
    "Estilo de mapa": "Map style",
    "El mapa 3D es más vistoso; el clásico permite hacer clic en un punto para ver su detalle completo "
    "abajo.":
    "Use the classic map to click a point and see the full details below.",
    "No hay ubicaciones suficientes para construir el mapa. {razon}":
    "There are not enough resolved locations to build the map. {razon}",
    "Ubicaciones": "Locations",
    "Ubicación líder": "Leading location",
    "Puntos sin resolver": "Unresolved locations",
    "se leyó la ubicación dentro de la columna \"{columna}\"": "locations read from column \"{columna}\"",
    "{cantidad} nombre(s) se reconocieron pese a estar mal escritos": "{cantidad} misspelled names matched",
    "{cantidad} solo llegaron al departamento": "{cantidad} matched at department level only",
    "Ver {cantidad} valor(es) donde no se reconoció ningún lugar":
    "See {cantidad} values that could not be matched to a place",
    "No se ubicaron en el mapa. Si alguno es un municipio real, escribirlo completo en el archivo basta "
    "para que aparezca.":
    "These values were left off the map. If one is a municipality, use its full name in the file to "
    "locate it.",
    "No se pudo construir el mapa 3D ({error}); mostrando el mapa clásico.":
    "Could not build the 3D map ({error}). Showing the classic map.",
    "Arrastra para rotar, rueda del mouse para acercar/alejar. Para ver el detalle de una zona, cambia a"
    " \"🗺️ Clásico\" y haz clic sobre el punto.":
    "Drag to rotate and scroll to zoom. To see zone details, switch to “🗺️ Classic” and click its point.",
    "No se pudo construir el mapa con las ubicaciones disponibles.":
    "The available locations could not be mapped.",
    "⚔️ Comparar dos zonas": "⚔️ Compare two zones",
    "Zona A": "Zone A",
    "Zona B": "Zone B",
    "Diferencia A vs B": "Difference A vs B",
    "Comparación directa de zonas": "Zone comparison",
    "¿Cuál de las dos zonas tiene mejor resultado en {metrica}?": "Which zone performs better on {metrica}?",
    "Selecciona un punto del mapa para ver sus datos, indicadores, categorías relacionadas y registros.":
    "Select a point to see its data, metrics, related categories, and records.",
    "<div class=\"chart-reading\" style=\"margin-top:28px\">Por región natural, desde la columna "
    "<b>{columna}</b></div>":
    "By natural region, using {columna}",
    "Ninguna región natural tiene datos con los filtros actuales.":
    "There are no records for natural regions with the current filters.",
    "Regiones con datos": "Regions with data",
    "Región líder": "Leading region",
    "{metrica} de la líder": "Leading region's {metrica}",
    "Registros sin región": "Records without a region",
    "Mapa por región natural": "Map by natural region",
    "MAPA": "MAP",
    "{cantidad} regiones": "{cantidad} regions",
    "⚙️ Ajustar el mapa": "⚙️ Map settings",
    "Color según": "Color by",
    "Levanta cada zona como una columna: altura = volumen.":
    "Draw each zone as a column. Height reflects volume.",
    "🗺️ Abrir la consola completa →": "🗺️ Open full console →",
    "Análisis Territorial: todas las capas, modo presentación, plan por agente y descargas.":
    "Territorial Analysis: all layers, presentation mode, plans by rep, and downloads.",
    "Georreferenciación · {metrica} · {cuando}": "Map · {metrica} · {cuando}",
    "Todo el periodo · {inicio} – {fin}": "Full period · {inicio} – {fin}",
    "Todos los registros": "All records",
    "Abrir su ficha en la consola →": "Open its details in the console →",
    "Qué hacer · las jugadas del plan": "What to do · recommended plays",
    "los números de los pines del mapa, en orden de lo que valen": "map pins are numbered by value",
    "Las zonas que más pesan": "Zones with the largest share",
    "participación sobre las {cantidad} zonas · cambio de {mes}":
    "share across {cantidad} zones · change in {mes}",
    "Dónde crecer": "Where to grow",
    "rezagados y municipios sin presencia, con lo que valdría cerrar la mitad de la brecha":
    "underperforming and unserved municipalities, with the value of closing half the gap",
    "El plan completo ({cantidad} jugadas, plan por agente y dónde abrir), el modo presentación y las "
    "descargas en Excel y HTML están en la consola de Análisis Territorial.":
    "The full plan ({cantidad} plays, plans by rep, and expansion), presentation mode, and Excel and "
    "HTML downloads are in the Territorial Analysis console.",
    " al día {dia}": " as of day {dia}",
    "**{nombre}** concentra el {parte} de {metrica}": "**{nombre}** accounts for {parte} of {metrica}",
    "**{nombre}** va primero": "**{nombre}** leads",
    "{caen} de {total} zonas bajaron y {suben} subieron ({cuando})":
    "{caen} of {total} zones declined and {suben} grew ({cuando})",
    "{cantidad} zonas con actividad.": "{cantidad} active zones.",
    ", {cambio} en {cuando} frente al mes anterior al mismo corte":
    ", {cambio} in {cuando} vs last month at the same cutoff",
    ". Posición y participación, sobre las {cantidad} zonas.":
    ". Ranks and shares cover all {cantidad} zones.",
    " **{cantidad} de {total}** zonas cumplen su meta.": " **{cantidad} of {total}** zones meet their goal.",
    "Rezagado": "Below potential",
    "{nombre} · vale ≈ **{valor}**": "{nombre} · worth about **{valor}**",
    "Vende {valor} por cada 10.000 habitantes; lo típico donde ya se opera es {tipica}. Se valora la "
    "mitad del camino.":
    "Sells {valor} per 10,000 people vs a typical {tipica} in existing zones. The estimate assumes "
    "closing half the gap.",
    "Sin presencia": "Unserved",
    "{cantidad} habitantes en un departamento donde ya se opera.":
    "{cantidad} people in a department already served.",
    "{operacion} de {metrica}: **{valor}**": "{operacion} {metrica}: **{valor}**",
    "su mes anterior al mismo día": "the same day last month",
    "Rescatar": "Turn around",
    "Desarrollar": "Develop",
    "Replicar": "Replicate",
    "2 semanas": "2 weeks",
    "Este mes": "This month",
    "60 días": "60 days",
    "90 días": "90 days",
    "Seguimiento mensual": "Monthly follow-up",
    "Revisar qué ventas se perdieron y acordar el primer paso con el responsable.":
    "Review the lost sales and agree on the first step with the owner.",
    "Identificar clientes que dejaron de comprar y priorizar la recuperación.":
    "Identify customers who stopped buying and prioritize winning them back.",
    "Ampliar cobertura en los puntos con más potencial.": "Expand coverage at the most promising outlets.",
    "Identificar los primeros puntos para abrir en el municipio.":
    "Identify the first outlets to open in the municipality.",
    "Documentar las prácticas que impulsaron el crecimiento.": "Document the practices that drove growth.",
    "Mantener el resultado y vigilar el próximo corte.":
    "Maintain the result and monitor the next reporting date.",
    "📍 Ubicados <b>{ubicadas} de {total}</b> registros con los filtros del panel · el mismo mapa y los "
    "mismos cálculos de Análisis Territorial.":
    "📍 Mapped <b>{ubicadas} of {total}</b> records under the current filters · same map and calculations"
    " as Territorial Analysis.",
    "🚦 Semáforo: subió · estable · bajó": "🚦 Trend: up · steady · down",
    "🚦 Semáforo de meta": "🚦 Goal attainment",
    "Penetración por habitante": "Sales per resident",
    "Bajó más de 20%": "Down more than 20%",
    "Bajó 5% a 20%": "Down 5% to 20%",
    "Estable (±5%)": "Steady (±5%)",
    "Subió 5% a 20%": "Up 5% to 20%",
    "Subió más de 20%": "Up more than 20%",
    "Menos de 90% de la meta": "Below 90% of goal",
    "90% a 100%": "90% to 100%",
    "Cumple (100% o más)": "At goal (100%+)",
    " por 10.000 hab.": " per 10,000 people",
    "👆 Clic para abrir su ficha": "👆 Click for details",
    "sin dato del mes anterior": "no data for the previous month",
    "Sin actividad": "No activity",
    "Departamento": "Department",
    "🔢 Pines: jugadas del plan": "🔢 Pins: recommended plays",
    "🟣 Arcos: dónde abrir": "🟣 Arcs: where to open",
    "🔍 Pasa el cursor o toca: detalle": "🔍 Hover or tap: details",
    "👆 Clic: ficha": "👆 Click: profile",
    "Zonas con actividad": "Active zones",
    "Zona líder": "Leading zone",
    "Cobertura de población": "Population coverage",
    "de la gente de tus departamentos vive donde ya estás": "of residents live in areas you already serve",
    "sale de tu zona más cercana": "starts from your nearest zone",
    "al mes de potencial": "potential per month",
    "ganó este mes": "gained this month",
    "🎯 Dónde abrir": "🎯 Where to open",
    "🎯 Plan: Abrir · 90 días": "🎯 Plan: Open · 90 days",
    "{icono} {cambio} vs mes anterior": "{icono} {cambio} vs previous month",
    "{icono} empezó a tener actividad": "{icono} newly active",
    "{icono} sin actividad en el último mes": "{icono} no activity last month",
    "{cantidad} habitantes": "{cantidad} residents",
    "{valor} por cada 10.000 hab.": "{valor} per 10,000 people",
    " · vale ≈ {valor} al mes": " · worth about {valor} per month",
    "Semáforo · {mes}": "Zone trends · {mes}",
    "subieron · estables · bajaron, de {cantidad} zonas": "up · steady · down, out of {cantidad} zones",
    "de {cantidad} municipios de tus departamentos": "of {cantidad} municipalities in your departments",
    "Mayores movimientos · {mes}": "Biggest changes · {mes}",
    "▲ {n} subieron": "▲ {n} up",
    "● {n} estables": "● {n} steady",
    "▼ {n} bajaron": "▼ {n} down",
    "⏱ {mes} va hasta el día {dia}: se compara con {anterior} hasta ese mismo día.":
    "⏱ {mes} has data through day {dia}, compared with the same cutoff in {anterior}.",
    "Semáforo: {mes} frente a {anterior}": "Zone trends: {mes} vs {anterior}",
    "🎨 Color: {modo}": "🎨 Color: {modo}",
    "📏 Altura: {metrica}": "📏 Height: {metrica}",
    "{contexto}, todos subieron: más **{mejor}** ({subida}) y menos **{peor}** ({menor}).":
    "{contexto}, all rose: **{mejor}** the most ({subida}) and **{peor}** the least ({menor}).",
    "{contexto}, todos bajaron: la mayor caída fue **{peor}** ({caida}) y la menor **{mejor}** "
    "({menor}).":
    "{contexto}, all fell: **{peor}** the most ({caida}) and **{mejor}** the least ({menor}).",
    "{contexto}, **{mejor}** es el que más creció ({subida}) y **{peor}** el que más cayó ({caida}).":
    "{contexto}, **{mejor}** rose the most ({subida}) and **{peor}** fell the most ({caida}).",
    "**{mejor}** es el más alto con {maximo} y **{peor}** el más bajo con {minimo}; el promedio de los "
    "{grupos} es {promedio}.":
    "**{mejor}** is highest at {maximo} and **{peor}** is lowest at {minimo}. The average across all "
    "{grupos} is {promedio}.",
    "{grupos} de {total} ({porcentaje}%) explican el 80% del total. Los 3 primeros suman el {primeros}%.":
    "{grupos} of {total} ({porcentaje}%) account for 80% of the total. The top 3 account for "
    "{primeros}%.",
    "El resultado está **muy concentrado**: perder a uno de los primeros pesa más que mejorar a todos "
    "los de abajo.":
    "Performance is **highly concentrated**. Losing one of the leaders would outweigh improvements "
    "across all the lower-ranked groups.",
    "El resultado está **repartido**: ningún grupo por sí solo mueve el total.":
    "Performance is **spread out**. No single group drives the total.",
    "El primero multiplica por {veces} al último.":
    "The leader is {veces} times higher than the lowest group.",
    "{debajo} de {total} están más de 10% por debajo del promedio.":
    "{debajo} of {total} are more than 10% below average.",
    "entre {inicio} y {fin}": "between {inicio} and {fin}",
    "**{grupo}** cambió {cambio} {rango}.": "**{grupo}** changed by {cambio} {rango}.",
    "**{grupo}**: su mejor periodo fue {pico} ({maximo}) y el más bajo {valle} ({minimo}).":
    "**{grupo}** peaked in {pico} ({maximo}) and hit its low in {valle} ({minimo}).",
    "Caen dos periodos seguidos: {grupos}.": "Down for two consecutive periods: {grupos}.",
    "En {periodo}, {arriba} de los {visibles} que estás viendo están en o sobre el promedio de los "
    "{total} ({promedio}).":
    "In {periodo}, {arriba} of the {visibles} shown are at or above the average across all {total} "
    "({promedio}).",
    "⚠️ {periodo} parece incompleto (vale mucho menos que los anteriores o llega a menos días): se dejó "
    "fuera de estas conclusiones.":
    "⚠️ {periodo} appears incomplete (much lower than previous periods or covering fewer days), so it "
    "was excluded from these findings.",
    "{calculo} pasó de {antes} en {periodo_a} a {ahora} en {periodo_b} ({variacion}, {signo}{cambio}).":
    "{calculo} went from {antes} in {periodo_a} to {ahora} in {periodo_b} ({variacion}, "
    "{signo}{cambio}).",
    "Más sumaron: ": "Largest gains: ",
    "Más restaron: ": "Largest losses: ",
    "Esos 3 explican el {peso}% de la caída: por ahí empezar.":
    "Those 3 explain {peso}% of the decline. Start there.",
    "Esos 3 explican el {peso}% del crecimiento.": "Those 3 explain {peso}% of the growth.",
    "⚠️ {periodo} parece incompleto: una caída así puede ser solo que el periodo no ha terminado. "
    "Compara dos periodos cerrados antes de sacar conclusiones.":
    "⚠️ {periodo} appears incomplete. This drop may reflect an open period. Compare two closed periods "
    "before drawing conclusions.",
    "Aparecen en {ahora} sin actividad en {antes}: {grupos}.":
    "Active in {ahora} with no activity in {antes}: {grupos}.",
    "Tenían actividad en {antes} y nada en {ahora}: {grupos}.":
    "Active in {antes} with no activity in {ahora}: {grupos}.",
    "La combinación más alta es **{fila}** × **{columna}** con {valor}.":
    "The highest combination is **{fila}** × **{columna}** at {valor}.",
    "**{fila}** ({porcentaje}% en {columna})": "**{fila}** ({porcentaje}% in {columna})",
    "Dependen casi de una sola columna: ": "Rely heavily on one column: ",
    "De {antes} a {ahora}": "From {antes} to {ahora}",
    "⚠️ {periodo} parece incompleto: vale mucho menos que los periodos anteriores.":
    "⚠️ {periodo} appears incomplete. It is much lower than previous periods.",
    "{combinaciones} combinaciones no tienen actividad.": "{combinaciones} combinations have no activity.",
    "Se muestran las {filas} filas y {columnas} columnas con más registros.":
    "Showing the {filas} rows and {columnas} columns with the most records.",
    "{real} vs. {meta}": "{real} vs. {meta}",
    "En conjunto se ejecutó {real} de {meta}: **{porcentaje}** de cumplimiento ({estado} {diferencia}).":
    "Actuals are {real} against a target of {meta}: **{porcentaje}** attainment ({diferencia} {estado}).",
    "{cumplen} de {total} llegan al 100%.": "{cumplen} of {total} reach 100%.",
    " Lo logran {grupos}.": " Met by {grupos}.",
    "Mejor cumplimiento: **{mejor}** ({maximo}); peor: **{peor}** ({minimo}).":
    "Highest attainment: **{mejor}** ({maximo}). Lowest: **{peor}** ({minimo}).",
    "Donde más falta en cifras: ": "Largest shortfalls: ",
    ". Cerrar esas 3 brechas cubre el {peso}% de lo que falta.":
    ". Closing those 3 gaps covers {peso}% of the shortfall.",
    "Un cumplimiento tan bajo puede significar que el periodo aún está en curso o que la meta es de un "
    "periodo más largo: revisa que las dos columnas midan lo mismo.":
    "Low attainment may reflect an open period or a target set for a longer period. Check that both "
    "columns cover the same period.",
    "casi nula": "negligible",
    "suben juntas": "they tend to rise together",
    "cuando una sube la otra baja": "when one rises, the other tends to fall",
    "La relación entre «{x}» y «{y}» es **{fuerza}** (r = {r}): ":
    "The relationship between “{x}” and “{y}” is **{fuerza}** (r = {r}): ",
    "no se mueven juntas de forma clara.": "there is no clear link.",
    "En promedio, cada 1 más de «{x}» va con {cambio} de «{y}».":
    "On average, a 1-unit increase in “{x}” is associated with a change of {cambio} in “{y}”.",
    "Rinden **más de lo esperado** en «{y}» para su «{x}»: ":
    "Perform **better than expected** on “{y}” given their “{x}”: ",
    "Rinden **menos de lo esperado**: ": "Perform **below expectations**: ",
    ". Tienen el volumen para más.": ". They have enough volume to do better.",
    "{altos} de {total} están por encima de la mediana en las dos métricas.":
    "{altos} of {total} are above the median on both metrics.",
    "**{disperso}** es el más disparejo (sus registros varían ±{dispersion}% alrededor del promedio) y "
    "**{parejo}** el más parejo (±{variacion}%).":
    "**{disperso}** varies the most (records vary ±{dispersion}% around the average). **{parejo}** "
    "varies the least (±{variacion}%).",
    "En **{grupo}** el promedio ({promedio}) está {sesgo}% sobre la mediana ({mediana}): unos pocos "
    "registros muy altos inflan el promedio.":
    "In **{grupo}**, the average ({promedio}) is {sesgo}% above the median ({mediana}). A few high "
    "values push the average up.",
    "{registros} registros quedan fuera del rango habitual ({piso} a {techo}); son los puntos sueltos "
    "del gráfico.":
    "{registros} records fall outside the usual range ({piso} to {techo}). They appear as individual "
    "points on the chart.",
    "Valores": "Values",
    "% de la fila": "% of row",
    "% de la columna": "% of column",
    "% del total": "% of total",
    "Dispersión %": "Spread %",
    "El promedio": "The average",
    "sobran": "above target",
    "faltan": "short of target",
    "sem. {fecha}": "week of {fecha}",
    "T{trimestre} {anio}": "Q{trimestre} {anio}",
    "(conteo de registros)": "(record count)",
    "(sin agrupar)": "(no grouping)",
    "<div class=\"analitica-hallazgos\"><div class=\"analitica-hallazgos-titulo\">💡 Qué "
    "dice</div><ul>{hallazgos}</ul></div>":
    "💡 Findings {hallazgos}",
    "⬇️ Descargar tabla (CSV)": "⬇️ Download table (CSV)",
    "Analítica · {lente} · {titulo}": "Analytics · {lente} · {titulo}",
    "Cuántos mostrar en el gráfico": "Groups to show",
    "Orden": "Order",
    "Mayores primero": "Highest first",
    "Menores primero": "Lowest first",
    "No hay al menos dos valores de «{dimension}» con datos para ordenar.":
    "“{dimension}” needs at least two groups with data to rank.",
    " · se muestran {visibles} de {total}": " · showing {visibles} of {total}",
    "{metrica} por {dimension}": "{metrica} by {dimension}",
    "{calculo} por grupo · verde: 10% o más sobre el promedio · rojo: 10% o más por debajo{extra}":
    "{calculo} by group · green: 10% or more above average · red: 10% or more below{extra}",
    "{grupos} grupos": "{grupos} groups",
    "promedio de los {grupos}: {promedio}": "average across {grupos}: {promedio}",
    "RANKING": "RANKING",
    "Agrupar fechas por": "Group dates by",
    "Acumulado": "Cumulative",
    "Mostrar": "Show",
    "Índice: cada línea parte de 100, para comparar ritmos de grupos de tamaño muy distinto.":
    "Index: each line starts at 100 to compare growth across groups with different sizes.",
    "Qué {dimension} ver": "Which {dimension} to show",
    "Los 5 más altos": "Top 5",
    "Hacen falta al menos dos periodos con datos para ver una evolución.":
    "At least two periods with data are needed to show a trend.",
    "{metrica} por {grano}": "{metrica} by {grano}",
    "{calculo} de cada {grano} · {modo}": "{calculo} by {grano} · {modo}",
    " · discontinua = promedio de los {grupos}": " · dashed line = average across {grupos}",
    "Promedio de los {grupos}": "Average across {grupos}",
    "{periodos} periodos": "{periodos} periods",
    "incompleto": "incomplete",
    "Hacen falta al menos dos periodos para comparar.": "At least two periods are needed for a comparison.",
    "Periodo A (antes)": "Period A (earlier)",
    "Periodo B (después)": "Period B (later)",
    "⚠️ {periodo} parece incompleto, por eso la comparación propuesta usa periodos cerrados.":
    "⚠️ {periodo} appears incomplete, so the suggested comparison uses closed periods.",
    "Elige dos periodos distintos.": "Choose two different periods.",
    "No hay datos en esos periodos.": "There is no data for those periods.",
    "Quién sumó y quién restó · {antes} → {despues}": "Who drove the change · {antes} → {despues}",
    "Diferencia de {metrica} ({calculo}) por {dimension} · los 20 con más movimiento":
    "Change in {metrica} ({calculo}) by {dimension} · 20 biggest changes",
    "{porcentaje}% vs {periodo}": "{porcentaje}% vs. {periodo}",
    " (nuevo)": " (new)",
    "CAMBIO": "CHANGE",
    "Periodo (fechas)": "Period (dates)",
    "Hace falta una segunda columna para cruzar.": "Choose a second column for the cross-tab.",
    "Fechas por": "Group dates by",
    "% de la fila: cómo se reparte cada fila. % de la columna: qué fila pesa más en cada columna.":
    "% of row shows each row's breakdown. % of column shows which rows contribute most to each column.",
    "No hay suficientes combinaciones con datos para cruzar.":
    "There are too few combinations with data for a cross-tab.",
    "Los porcentajes solo tienen sentido sobre sumas o conteos; con {calculo} se muestran valores.":
    "Percentages require sums or counts. Showing values for {calculo}.",
    "{metrica} · {calculo} · {normalizar} · más oscuro = más alto":
    "{metrica} · {calculo} · {normalizar} · darker = higher",
    "MATRIZ": "CROSS-TAB",
    "Qué comparar": "Pair to compare",
    "Parejas detectadas por nombre: PPTO/Meta/Presupuesto contra EJEC/Real/Resultado de lo mismo.":
    "Pairs are matched by column name: budget or target columns and their corresponding actuals.",
    "La meta no tiene valores positivos con los filtros actuales.":
    "The target has no positive values under the current filters.",
    "Cumplimiento por {grupo}": "Attainment by {grupo}",
    "{real} ÷ {meta} · verde ≥100% · ámbar 90–99% · rojo menos de 90%":
    "{real} ÷ {meta} · green ≥100% · amber 90–99% · red below 90%",
    "Cumplimiento total": "Overall attainment",
    "Ejecutado ({metrica})": "Actuals ({metrica})",
    "Meta ({metrica})": "Target ({metrica})",
    " frente a la meta": " vs. target",
    "{porcentaje}% · {real} de {meta}": "{porcentaje}% · {real} of {meta}",
    "Comparar «{metrica}» contra": "Compare “{metrica}” against",
    "Hacen falta al menos 3 puntos con variación en las dos métricas.":
    "At least 3 points with variation in both metrics are needed.",
    "{x} contra {y}": "{x} vs. {y}",
    " · por {dimension}": " · by {dimension}",
    " · por registro": " · by record",
    "r = {r} · línea discontinua = lo esperado · verde rinde más de lo esperado, rojo menos · punteadas "
    "= medianas":
    "r = {r} · dashed line = expected · green = above expected, red = below · dotted lines = medians",
    " · se dibujan {visibles} de {total} puntos": " · showing {visibles} of {total} points",
    "{puntos} puntos": "{puntos} points",
    "Diferencia vs. esperado": "Difference vs. expected",
    "Lo esperado": "Expected",
    "RELACIÓN": "RELATIONSHIP",
    "mediana {mediana} · la mitad central entre {primero} y {tercero}":
    "median {mediana} · middle half between {primero} and {tercero}",
    "No hay valores para ver la distribución.": "There are no values to show in the distribution.",
    "Cómo se reparten los registros de {metrica}": "Distribution of {metrica} records",
    "Caja = mitad central de los registros · línea = mediana · puntos sueltos = fuera de lo habitual":
    "Box = middle half of records · line = median · individual points = outliers",
    "{registros} registros": "{registros} records",
    "DISTRIBUCIÓN": "DISTRIBUTION",
    "Qué quieres analizar": "What do you want to analyze?",
    "Analítica": "Analytics",
    "Elige la pregunta que quieres responder.": "Choose the question you want to answer.",
    "Cada lente trae su gráfico, lo que dice y la tabla, sobre los datos filtrados.":
    "Each view includes a chart, findings and a table based on the filtered data.",
    "Este archivo no tiene columnas para agrupar ni métricas numéricas que explorar.":
    "This file has no columns to group by or numeric metrics to explore.",
    "Esta vista necesita una columna para agrupar.": "This view needs a column to group by.",
    "Agrupar por": "Group by",
    "Solo columnas de texto o categoría: agrupar por una métrica o un código no compara nada.":
    "Choose a text or category column. Metrics and codes do not make useful groups.",
    "Esta vista necesita una métrica numérica.": "This view needs a numeric metric.",
    "Automático suma conteos y montos, y promedia tasas, precios y ARPU.":
    "Automatic adds counts and amounts, and averages rates, prices and ARPU.",
    "registros contados": "records counted",
    "por **{dimension}**": "by **{dimension}**",
    "sin agrupar": "no grouping",
    "{registros} registros visibles": "{registros} visible records",
    "{inicio} a {fin} (columna «{columna}»)": "{inicio} to {fin} (“{columna}” column)",
    "con los filtros del menú lateral": "with the sidebar filters",
    "🏆 Ranking": "🏆 Ranking",
    "¿Quién pesa más y cuántos explican el 80% del total?":
    "Who contributes the most, and how many account for 80% of the total?",
    "📈 Evolución": "📈 Trends",
    "¿Cómo se movió cada grupo en el tiempo?": "How did each group change over time?",
    "⚖️ Periodo vs. periodo": "⚖️ Period comparison",
    "¿Qué cambió entre dos periodos y quién lo explica?":
    "What changed between two periods, and who drove the change?",
    "🧮 Tabla cruzada": "🧮 Cross-tab",
    "¿Cómo se reparte una dimensión dentro de otra?": "How is one dimension distributed within another?",
    "🎯 Ejecutado vs. meta": "🎯 Actuals vs. target",
    "¿Cuánto se ejecutó de lo presupuestado y dónde falta?":
    "How much of the target was achieved, and where are the gaps?",
    "🔗 Relación": "🔗 Relationship",
    "¿Dos métricas se mueven juntas? ¿Quién rinde más o menos de lo esperado?":
    "Do two metrics move together? Who performs above or below expectations?",
    "📦 Distribución": "📦 Distribution",
    "¿Qué tan parejos son los registros dentro de cada grupo?":
    "How consistent are the records within each group?",
    "Índice (inicio = 100)": "Index (starts at 100)",
    "Qué dice": "Findings",
    "{n} hallazgo más en «Qué dice», debajo del gráfico.":
    "{n} more finding under “Findings”, below the chart.",
    "{n} hallazgos más en «Qué dice», debajo del gráfico.":
    "{n} more findings under “Findings”, below the chart.",
    "{metrica} ({calculo}, elegido automáticamente)": "{metrica} ({calculo}, automatically selected)",
    "{metrica} ({calculo})": "{metrica} ({calculo})",
    "{metrica} esperado": "Expected {metrica}",
    "Aporte al cambio %": "Contribution to change %",
    "Participación %": "Share %",
    "Desv. estándar": "Standard deviation",
    "Q1": "Q1",
    "Q3": "Q3",
    "{dimension}: {sube} presenta la mayor mejora y {baja} la mayor caída en términos absolutos.":
    "{dimension}: {sube} improved the most and {baja} fell the most in absolute terms.",
    "{metrica} se mantuvo estable frente al periodo anterior.":
    "{metrica} held steady compared with the prior period.",
    "{metrica} aumentó {cambio}% frente al periodo anterior.":
    "{metrica} rose {cambio}% from the prior period.",
    "{metrica} disminuyó {cambio}% frente al periodo anterior.":
    "{metrica} fell {cambio}% from the prior period.",
    "Lectura ejecutiva": "Executive summary",
    "Cambios detectados automáticamente a partir de variables comparables.":
    "Detected changes across comparable columns.",
    "Periodo anterior": "Previous period",
    "Archivo base": "First file",
    "Archivo final": "Last file",
    "Columna equivalente": "Matching column",
    "Coincidencia": "Match",
    "Que {nombre} cierre {mes} en al menos {objetivo}, y entre los {casos} se sumen {total}.":
    "{nombre} closes {mes} at {objetivo} or higher, and the {casos} together add {total}.",
    "Que {nombre} cierre {mes} en al menos {objetivo}.": "{nombre} closes {mes} at {objetivo} or higher.",
    "Difícil": "Difficult",
    "Hoy · {mes}": "Current · {mes}",
    "Objetivo · {mes}": "Target · {mes}",
    "Qué dicen sus datos": "What the data says",
    "Pasa el cursor o toca cada fila para ver la explicación": "Hover or tap a row to see the explanation",
    "Enseña": "Coach",
    "{parte} % de su venta frente al {grupo} % del equipo.":
    "{parte}% of their sales compared with {grupo}% for the team.",
    "Nadie supera el 150 % de la participación del equipo.": "No one exceeds 150% of the team’s share.",
    " Además suele quedarse corta ({sesgo} en la mediana).":
    " It usually underestimates (median bias: {sesgo}).",
    " Además suele pasarse ({sesgo} en la mediana).": " It usually overestimates (median bias: {sesgo}).",
    "🗺️ Clásico": "🗺️ Classic",
    "Haz clic para ver el detalle": "Click for details",
    "No se detectaron coordenadas, ciudad, región o país utilizables.":
    "No usable coordinates, city, region or country were found.",
    "No se detectó una ciudad, región, país ni coordenadas utilizables.":
    "No usable city, region, country or coordinates were found.",
    "{cantidad} de 6": "{cantidad} of 6",
    "<b>{departamento}</b><br>Región {region}: sin datos":
    "<b>{departamento}</b><br>{region} region: no data",
    "<b>Región {region}</b><br>{departamento}<br>{metrica} de la región: {valor}":
    "<b>{region} region</b><br>{departamento}<br>Regional {metrica}: {valor}",
    "Cada departamento lleva el color de su región · {metrica} {calculo} por región":
    "Each department is colored by region · {metrica} {calculo} by region",
    "Sin región natural en el mapa: {nombres}. Son nombres propios del archivo (no una región del país),"
    " así que no se ubican para no inventar.":
    "These names are specific to your file and don’t match natural regions on the map: {nombres}.",
    "{cantidad} departamentos": "{cantidad} departments",
    "Jugada {numero} del plan": "Play {numero} in the plan",
    "Sostener el crecimiento y replicarlo en 1–2 zonas": "Maintain growth and replicate it in 1–2 areas",
    "Semáforo en verde o amarillo": "Reach green or amber status",
    "≈ {valor} al mes": "≈ {valor} per month",
    "Mejorar frente al mes anterior": "Improve from the prior month",
    "Vs. promedio %": "Vs. average %",
    "Acumulado %": "Cumulative %",
    "Cambio %": "Change %",
    "Total registros": "Total records",
    "Índice": "Index",
    "Rango": "Range",
    "Mín.": "Min.",
    "Máx.": "Max.",
    "alta concentración": "high concentration",
    "baja concentración": "low concentration",
    "🎯 Sin presencia: para abrir": "🎯 Expansion opportunity",
    "· oportunidad": "· opportunity",
    "{departamento} · sin presencia": "{departamento} · no presence",
    "Potencial {valor}": "Potential {valor}",
    "{cantidad} municipios grandes sin presencia": "{cantidad} large municipalities with no presence",
    "{cantidad} mayores caídas": "{cantidad} largest declines",
    "{cantidad} mayores subidas": "{cantidad} largest gains",
    "Variación %": "Change %",
    "Cerca de {municipio}": "Near {municipio}",
    "Zona de {radio} km": "{radio} km area",
}
