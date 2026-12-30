"""Textos de equipo."""

TEXTOS = {
    "en {mes} compró {actual}, menos de la mitad de lo suyo ({promedio} al mes)":
    "bought {actual} in {mes}, less than half their usual amount ({promedio} per month)",
    "compró {valor} en {mes} y no ha vuelto": "bought {valor} in {mes} and hasn't returned",
    "No hay suficientes camadas para medir la recompra":
    "There aren't enough cohorts to measure repeat purchases",
    "Los nuevos desde {mes} vuelven como siempre: {parte} al mes siguiente.":
    "New customers since {mes} are returning at their usual rate: {parte} the next month.",
    "Todavía no hay camadas recientes para compararlas con lo de siempre.":
    "There are no recent cohorts to compare with the usual rate yet.",
    "{parte} al mes siguiente": "{parte} the following month",
    "{parte} a los 3 meses": "{parte} after 3 months",
    "{parte} a los 6 meses": "{parte} after 6 months",
    "A los 3 meses, cada camada compra el {parte} de lo que compró en su primer mes.":
    "After 3 months, each cohort buys {parte} of what it bought in its first month.",
    "No hay una columna de clientes para analizar": "There is no customer column to analyze",
    "Ningún cliente habitual se dejó de mover en {mes}.": "No regular customers went dormant in {mes}.",
    "vs {cantidad} el mes anterior": "vs {cantidad} the previous month",
    "Nuevos": "New",
    "Dormidos": "Dormant",
    "Llamar primero a {cliente}": "Call {cliente} first",
    "Repartir llamadas con {responsable}": "Share the calls with {responsable}",
    "{cantidad} clientes · {valor} al mes": "{cantidad} customers · {valor} per month",
    "Cuidar a {cliente}": "Look after {cliente}",
    "Dar seguimiento a los nuevos": "Follow up with new customers",
    "Cada cliente se mide contra su propia historia (los 6 meses completos hasta {mes}).":
    "Each customer is measured against their own history over the 6 complete months through {mes}.",
    "Los 10 clientes más grandes de {mes} y su parte de la venta.":
    "The 10 biggest customers in {mes} and their share of sales.",
    "+1 mes": "+1 month",
    "+2 meses": "+2 months",
    "+3 meses": "+3 months",
    "+6 meses": "+6 months",
    "Sin responsable": "No owner",
    "Priorizar a los nuevos que aún no han vuelto.": "Prioritize new customers who haven't returned yet.",
    "Clientes · recuperación y cuidado": "Customers · retention and recovery",
    "al mes en juego": "at stake per month",
    "Clientes activos mes a mes": "Active customers by month",
    "Clientes con al menos una compra cada mes; {mes} es el último mes completo.":
    "Customers with at least one purchase each month. {mes} is the last complete month.",
    "Cómo están tus clientes": "Customer segments",
    "Cada cliente va en un solo segmento (la barra es cuántos). En dormidos, en riesgo y perdidos, la "
    "cifra es lo que dejan de comprar al mes.":
    "Each customer belongs to one segment. Bars show how many. The amounts for dormant, at-risk and lost"
    " customers show lost purchases per month.",
    "A quién llamar primero": "Who to call first",
    "Dormidos y en riesgo van primero por valor mensual; después, los perdidos recientes.":
    "Start with dormant and at-risk customers by monthly value, then call recently lost customers.",
    "¿Se quedan los nuevos?": "Are new customers coming back?",
    "Nuevos sin segunda compra": "New customers without a second purchase",
    "Los 10 primeros, ordenados por el valor de su primera compra.": "Top 10 by value of the first purchase.",
    "Por responsable": "By owner",
    "Valor mensual en juego que corresponde a cada responsable.": "Monthly value at stake for each owner.",
    "De quién depende el negocio": "Customer concentration",
    "Columna de cliente": "Customer column",
    "Columna de responsable": "Owner column",
    "Descargar Excel": "Download Excel",
    "Su resultado": "Their result",
    "Mediana del grupo": "Group median",
    "sobre {total} comparables": "out of {total} comparable cases",
    "Mejor: {nombre}": "Best: {nombre}",
    "Está en el tercio superior de su grupo.": "Ranks in the top third of the group.",
    "Está en el tercio inferior de su grupo.": "Ranks in the bottom third of the group.",
    "Está en la zona media de su grupo.": "Ranks in the middle third of the group.",
    "Posición: {puesto} de {total}": "Rank: {puesto} of {total}",
    "Medido por {medida}, queda {puesto} de {total}. {lectura}":
    "By {medida}, ranks {puesto} of {total}. {lectura}",
    "Comparar sus prácticas con {lider}, que lidera el grupo con {valor}.":
    "Compare practices with {lider}, who leads the group at {valor}.",
    "Sostener el resultado y revisar qué se puede replicar hacia el resto del grupo.":
    "Maintain the result and see what the rest of the group can replicate.",
    "último periodo": "latest period",
    "periodo anterior": "previous period",
    "Mejor periodo": "Best period",
    "Viene cayendo": "Declining",
    "Dos o más periodos consecutivos ya no es ruido. Cuanto más tarde la revisión, más caro sale "
    "corregirla.":
    "Two or more periods in a row point to a trend. Delaying the review makes it more costly to fix.",
    "Revisar qué cambió en el primer periodo de la caída: es donde está la causa, no en el último.":
    "Review what changed when the decline began to find its cause.",
    "Sin cambio relevante: la atención puede ir a otro lado, pero conviene vigilar la dirección.":
    "No material change. Focus elsewhere for now and keep an eye on the trend.",
    "Mantener el seguimiento y comparar contra el grupo, no solo contra sí mismo.":
    "Keep monitoring and compare progress with the group.",
    "Mejoró": "Improved",
    "Retrocedió": "Declined",
    "Un buen periodo puede ser tendencia o casualidad; la diferencia está en si se repite.":
    "One strong period could be a trend or a one-off. See whether it repeats.",
    "Un retroceso de un periodo todavía se corrige antes de volverse tendencia.":
    "A one-period setback can still be corrected before it becomes a trend.",
    "Confirmar si el avance se sostiene el próximo periodo antes de dar el caso por resuelto.":
    "Confirm the improvement holds next period before closing the case.",
    "Revisar qué pasó en este periodo mientras el dato está fresco.":
    "Review what happened this period while the data is fresh.",
    "Su aporte": "Their contribution",
    "Total del archivo": "File total",
    "{cantidad} comparables": "{cantidad} comparable cases",
    "Registros propios": "Their records",
    "de {total} del archivo": "of {total} in the file",
    "Pesa mucho en el total": "Large share of the total",
    "Una parte importante del resultado depende de este solo caso: si falla, se nota en el total.":
    "A significant share of the result depends on this case. A setback will affect the total.",
    "Tratarlo como cuenta crítica: seguimiento más frecuente y un plan de contingencia si se cae.":
    "Treat this as a critical account. Follow up more often and plan for a setback.",
    "Peso en el total": "Share of the total",
    "Sirve para dimensionar: una mejora aquí mueve el total en esa proporción, no más.":
    "Use this share to gauge how much an improvement here affects the total.",
    "Dimensionar cualquier meta que se le fije con este peso en mente.":
    "Set any goal with this share in mind.",
    "Su tasa": "Their rate",
    "Tasa del archivo": "File rate",
    "todos los comparables": "all comparable cases",
    "Estado «{estado}»": "Status: “{estado}”",
    "Está por encima del promedio del archivo: el problema es suyo, no del proceso general.":
    "The rate is above the file average and points to an issue specific to this case.",
    "Está en línea o por debajo del promedio del archivo.": "The rate is at or below the file average.",
    "Revisar los casos en «{estado}» de este registro antes de generalizar la causa.":
    "Review the “{estado}” cases for this record before drawing a broader conclusion.",
    "Sin acción específica por este frente.": "No specific action here.",
    "Datos incompletos en sus registros": "Incomplete data in their records",
    "Cualquier corte que use esas columnas deja fuera estas filas sin avisar, así que su resultado real "
    "puede ser otro.":
    "Any analysis using those columns silently omits these rows, so the true result may differ.",
    "Completar {columna} en los registros de este caso antes de tomar decisiones sobre él.":
    "Fill in {columna} for this case before making decisions about it.",
    "Registros fuera de «{estados}»": "Records outside “{estados}”",
    "El archivo no tiene ninguna columna numérica que sumar, así que se compara la proporción de "
    "registros que NO quedaron en «{estados}» según {columna}. Es una tasa, así que no depende del "
    "tamaño del grupo.":
    "The file has no numeric column to sum. The comparison uses the share of records outside “{estados}”"
    " in {columna}, a rate independent of group size.",
    "en los meses que tienen meta": "in the months with a goal",
    " En {metrica} el mejor es el que menos tiene, así que el orden va al revés.":
    " Lower {metrica} is better, so the ranking runs in reverse.",
    "Se compara cuánto cumplió cada grupo de su propia meta {origen}, no cuánto vendió, {periodo}. Así "
    "un grupo pequeño que supera su meta gana a uno grande que no llega a la suya.":
    "Groups are ranked by attainment of their own goals {origen}, {periodo}. A small group can outrank a"
    " larger one by beating its goal.",
    "Se compara cuánto cumplió cada grupo de su propia meta ({meta}), no cuánto vendió. Así un grupo "
    "pequeño que supera su meta gana a uno grande que no llega a la suya.":
    "Groups are ranked by attainment of their own goals ({meta}). A small group can outrank a larger one"
    " by beating its goal.",
    "El total de cada grupo se divide entre cuántos valores distintos de «{unidad}» tiene. Comparar "
    "totales premiaría al grupo más grande por serlo.":
    "Each group's total is divided by its number of distinct values in “{unidad}”. Unadjusted totals "
    "would favor larger groups.",
    "El archivo no trae metas ni una unidad que contar, así que se compara el valor promedio por "
    "registro. No mide tamaño, pero tampoco sustituye a una meta.":
    "The file has no goals or units to count, so groups are compared by average value per record. This "
    "accounts for group size but cannot measure goal attainment.",
    "Se comparan promedios, que no dependen del tamaño de cada grupo.":
    "Averages are comparable across groups of different sizes.",
    "Todos los grupos tienen el mismo número de registros ({cantidad}), así que comparar totales no "
    "premia a ninguno por tamaño.":
    "All groups have the same number of records ({cantidad}), so comparing totals gives no advantage to "
    "larger groups.",
    "Ojo: este orden mide tamaño, no desempeño. El archivo no trae metas ni una unidad con la que "
    "dividir, así que un grupo grande aparece arriba por serlo. Agregar una columna de meta cambia la "
    "lectura por completo.":
    "This ranking reflects group size. The file has no goals or units to divide by, so larger groups "
    "rank higher. Add a goal column to compare performance.",
    "En otras hojas del archivo": "In other sheets in the file",
    "INFORMACIÓN RELACIONADA": "RELATED INFORMATION",
    "Ver los {cantidad} registros de {hoja}": "See all {cantidad} records from {hoja}",
    "Persona": "Person",
    "Caso seleccionado": "Selected case",
    "de su meta": "of goal",
    "Su mejor mes": "Best month",
    "Su peor mes": "Worst month",
    "{cantidad} registros": "{cantidad} records",
    "promedio: {valor}": "average: {valor}",
    "Participación en el total": "Share of total",
    "en {metrica}": "in {metrica}",
    "Mitad baja": "Bottom half",
    "del grupo": "of the group",
    "Sobre el promedio": "Above average",
    "Bajo el promedio": "Below average",
    "Registros relacionados": "Related records",
    "de {cantidad} visibles": "of {cantidad} visible",
    "{nombre} es lo que más pesa en su resultado: {valor}.":
    "{nombre} is the largest contributor to their result: {valor}.",
    "Sin fecha válida": "No valid date",
    "mín {minimo} · prom {promedio} · máx {maximo}": "min {minimo} · avg {promedio} · max {maximo}",
    "Sin valor numérico": "No numeric value",
    "Sin dato": "No data",
    " · +{cantidad} más": " · +{cantidad} more",
    "Va al día con su meta": "On track for their goal",
    "Cerca de su meta": "Close to their goal",
    "Atrasado frente a su meta": "Behind on their goal",
    "{valor} frente al {grupo}": "{valor} vs. the {grupo}",
    "{cantidad} registros.": "{cantidad} records.",
    "Seguimiento · {entidad}": "Follow-up · {entidad}",
    "En {mes}: **{valor}** contra {grupo} del {referencia}.":
    "In {mes}: **{valor}** vs. {grupo}, the {referencia}.",
    "En {mes}: **{valor}**.": "In {mes}: **{valor}**.",
    "{mes} va a medias (punto hueco): no cuenta para el cambio ni para su mejor o peor mes.":
    "{mes} is still in progress (hollow dot) and is excluded from the change and the best and worst months.",
    "Mes a mes, contra el grupo": "Month by month, against the group",
    "la raya de cada mes es el {grupo}": "the line for each month marks the {grupo}",
    " **Qué hacer:** {accion}": " **What to do:** {accion}",
    "Lo que hay que mirar": "What to watch",
    "comparado con el resto del grupo": "compared with the rest of the group",
    "Su puesto entre todos": "Rank across the group",
    "Del más bajo ({minimo}) al más alto ({maximo}).": "From lowest ({minimo}) to highest ({maximo}).",
    "Qué pesa en su resultado · por {dimension}": "What drives their result · by {dimension}",
    "Este Excel no contiene una persona ni un código identificable para construir un perfil individual.":
    "This workbook has no identifiable person or code for an individual profile.",
    "Analizar por": "Analyze by",
    "Columna que identifica al sujeto del análisis. Se eligió automáticamente por el formato de sus "
    "valores y por las columnas que describe.":
    "Column identifying the subject of the analysis. It was selected based on its values and the columns"
    " it describes.",
    "La columna seleccionada no está disponible con los filtros actuales.":
    "The selected column is unavailable with the current filters.",
    "Selecciona una persona y revisa todo lo que el Excel permite conocer sobre ella.":
    "Select a person to see what the workbook says about them.",
    "Seguimiento de un caso": "Follow one case",
    "Escribe para buscar…": "Type to search…",
    "📇 Descargar ficha para la reunión (PDF)": "📇 Download meeting brief (PDF)",
    "📋 Su ficha y los {cantidad} registros originales": "📋 Profile and {cantidad} original records",
    "Mostrando 500 de {cantidad} registros relacionados.": "Showing 500 of {cantidad} related records.",
    "{nombre} va adelante por {diferencia}": "{nombre} leads by {diferencia}",
    "{a} y {b} empatan en {metrica}.": "{a} and {b} tie on {metrica}.",
    "Gana en {ganadas_a} indicador(es) {a} y en {ganadas_b} {b}. El puesto se mide sobre todo el grupo "
    "visible, no solo entre los dos.":
    "{a} leads on {ganadas_a} metrics and {b} leads on {ganadas_b}. Ranks are based on the full visible "
    "group.",
    "Comparar personas · {metrica}": "Compare people · {metrica}",
    "Indicadores ganados": "Metrics won",
    "Cara a cara": "Head to head",
    "A = {a} · B = {b} · en verde, quien gana ese indicador":
    "A = {a} · B = {b} · green marks the leader on each metric",
    "Qué explica la diferencia · por {dimension}": "What explains the difference · by {dimension}",
    "dónde saca ventaja cada uno": "where each one leads",
    "La comparación A vs B requiere una identidad individual detectable en el Excel.":
    "Comparing A and B requires an identifiable person in the workbook.",
    "No hay suficientes nombres o métricas para construir una comparación A vs B.":
    "There aren't enough names or metrics to compare A and B.",
    "Métrica a comparar": "Metric to compare",
    "Persona A": "Person A",
    "Persona B": "Person B",
    "Gráfico comparativo": "Comparison chart",
    "elige el tipo: barras, líneas mes a mes, apiladas, 100 % o radar":
    "choose bars, monthly lines, stacked bars, 100% stacked bars, or radar",
    "Tipo de comparación": "Comparison type",
    "Datos de A y B": "Data for A and B",
    "compraba {valor} al mes y desde {mes} no compra":
    "used to buy {valor} per month and hasn't bought since {mes}",
    "compraba {valor} al mes y no compra desde {mes}":
    "used to buy {valor} per month and hasn't bought since {mes}",
    "De cada 10 clientes nuevos, {uno} vuelven al mes siguiente.":
    "Of every 10 new customers, {uno} return the following month.",
    "De cada 10 clientes nuevos, {uno} vuelven al mes siguiente y {tres} siguen a los 3 meses.":
    "Of every 10 new customers, {uno} return the following month and {tres} still buy after 3 months.",
    "Los nuevos desde {mes} vuelven más que lo normal: {reciente} al mes siguiente, frente al {habitual}"
    " de siempre ({diferencia} más).":
    "New customers since {mes} return more often: {reciente} the next month vs. the usual {habitual} "
    "({diferencia} higher).",
    "Los nuevos desde {mes} vuelven menos que lo normal: {reciente} al mes siguiente, frente al "
    "{habitual} de siempre ({diferencia} menos).":
    "New customers since {mes} return less often: {reciente} the next month vs. the usual {habitual} "
    "({diferencia} lower).",
    "Lo de siempre (todas las camadas): siguen comprando el {tasas}.":
    "Typical repeat purchase rates across all cohorts: {tasas}.",
    "{n} cliente que compraba se dejó de mover": "{n} regular customer went dormant",
    "{n} clientes que compraban se dejaron de mover": "{n} regular customers went dormant",
    "{n} compra menos de la mitad de lo suyo": "{n} buys less than half their usual amount",
    "{n} compran menos de la mitad de lo suyo": "{n} buy less than half their usual amount",
    "{situacion}: valen {valor} al mes.": "{situacion}: {valor} per month at stake.",
    "Activos en {mes}": "Active in {mes}",
    "{valor} al mes": "{valor} per month",
    "{valor} al mes en juego": "{valor} per month at stake",
    "Top 20 %": "Top 20%",
    "{parte} de la venta": "{parte} of sales",
    "el equipo": "the team",
    "Hace el {parte} de la venta de {mes}: si se va, se nota.":
    "Accounts for {parte} of sales in {mes}, so losing them would hurt.",
    "Lo que dejan de comprar equivale al {parte} de la venta de {mes}. Cada cliente se mide contra su "
    "propia historia (últimos 6 meses completos); el mes en curso solo evita marcar como dormido a quien"
    " ya volvió a comprar.":
    "Lost purchases amount to {parte} of sales in {mes}. Each customer is measured against their last 6 "
    "complete months. A purchase this month keeps a customer out of the dormant segment.",
    "dormido": "dormant",
    "en riesgo": "at risk",
    "perdido": "lost",
    "recuperado": "won back",
    "fiel": "loyal",
    "activo": "active",
    "El {quintil} de los clientes ({top} de {total}) hace el {parte} de la venta de {mes}; el más "
    "grande, {lider}, el {parte_lider}.":
    "The top {quintil} of customers ({top} of {total}) account for {parte} of sales in {mes}, including "
    "{parte_lider} from {lider}, the largest customer.",
    "Típico": "Typical",
    "Camada": "Cohort",
    "No hay clientes recientes esperando su segunda compra.":
    "All recent customers have made a second purchase.",
    "No hay clientes dormidos, en riesgo o perdidos.": "There are no dormant, at-risk or lost customers.",
    "Llamar para la segunda compra a {clientes}": "Call {clientes} to encourage a second purchase",
    "{clientes} · {valor} al mes": "{clientes} · {valor} per month",
    "cliente": "Customer",
    "primer_mes": "First month",
    "ultimo_mes": "Last month",
    "meses_activos_6": "Active months (last 6)",
    "promedio_mensual": "Monthly average",
    "valor_m0": "Last complete month",
    "valor_mes_curso": "Current month",
    "segmento": "Segment",
    "valor_mensual": "Monthly value",
    "responsable": "Owner",
    "que_decirle": "What to say",
    "{puesto}.º": "#{puesto}",
    "Lleva {n} periodos seguidos a la baja: {cambio} en el último.":
    "Down for {n} periods in a row, with a {cambio} change in the latest.",
    "Se mantuvo estable frente al periodo anterior ({cambio}).":
    "Steady compared with the previous period ({cambio}).",
    "Subió {cambio} frente al periodo anterior.": "Up {cambio} from the previous period.",
    "Bajó {cambio} frente al periodo anterior.": "Down {cambio} from the previous period.",
    "Aporta el {parte} de todo el archivo.": "Accounts for {parte} of the file total.",
    "Aporta el {parte} del total, con {cantidad} registros.":
    "Accounts for {parte} of the total across {cantidad} records.",
    "{parte} de sus registros quedaron en «{estado}», frente al {referencia} del archivo.":
    "{parte} of their records were marked “{estado}”, compared with {referencia} across the file.",
    "{parte} vacío": "{parte} missing",
    "{columna} está vacía en el {parte} de sus filas.": "{columna} is missing in {parte} of their rows.",
    "{columna} está vacía en el {parte} de sus filas, y hay {cantidad} columna(s) más igual.":
    "{columna} is missing in {parte} of their rows. Other columns with missing data: {cantidad}.",
    "en {mes}, el último mes completo": "in {mes}, the last complete month",
    "{metrica} total": "Total {metrica}",
    "{puesto}.º de {total}": "#{puesto} of {total}",
    "Empatan en {metrica}": "Tied on {metrica}",
    "{metrica} (total)": "{metrica} (total)",
    "{metrica} (promedio)": "{metrica} (average)",
    "{cambio} de B frente a A": "{cambio} for B vs. A",
    "**{ganador}** va adelante de {otro} por **{diferencia}** en {metrica} ({puesto} contra "
    "{referencia}).":
    "**{ganador}** leads {otro} by **{diferencia}** on {metrica} ({puesto} vs. {referencia}).",
    "**{ganador}** va adelante de {otro} por **{diferencia}** en {metrica}.":
    "**{ganador}** leads {otro} by **{diferencia}** on {metrica}.",
    "Barras comparativas": "Grouped bars",
    "Líneas": "Lines",
    "Barras apiladas": "Stacked bars",
    "Barras 100%": "100% stacked bars",
    "Radar": "Radar",
    "Comparación": "Comparison",
    "Lo que el resto del libro sabe sobre este {entidad}, cruzado por su valor.":
    "Information on this {entidad} from other sheets, linked by its value.",
    "**{hoja}** · vinculada por `{columna}` ({parte} de coincidencia)":
    "**{hoja}** · linked by `{columna}` ({parte} match)",
    "{hoja} — sin registros para este {entidad}.": "{hoja} — no records for this {entidad}.",
    "{hoja} · {cantidad} registro(s)": "{hoja} · Records: {cantidad}",
    "Abre en <b>{nombre}</b>: el que más cayó en {mes}, {diferencia}{cambio}. Puedes elegir cualquier "
    "otro en la lista.":
    "Opens on <b>{nombre}</b>, who fell the most in {mes}: {diferencia}{cambio}. Choose another case "
    "from the list.",
    "persona": "person",
    "código": "code",
    "códigos": "codes",
    "grupo": "group",
    "promedio de {grupo}": "average of {grupo}",
    "de su meta · lo normal hoy {parte}": "of goal · {parte} expected by today",
    "{cambio} en {mes}": "{cambio} in {mes}",
    "Frente al {grupo}": "Against the {grupo}",
    "del total de {grupo}": "of the total for {grupo}",
    "{cantidad} {entidades} debajo": "{cantidad} {entidades} below",
    "Medido por {metrica} ({operacion}) entre {grupo} visibles. Cada punto es uno; el resaltado es "
    "{nombre}.":
    "Ranked by {metrica} ({operacion}) across the {grupo} in view. Each dot is one case, with {nombre} "
    "highlighted.",
    "promedio": "average",
    "de {total}": "of {total}",
    "**{posicion}** {medida} · {percentil} {grupo}.": "**{posicion}** {medida} · {percentil} {grupo}.",
    "No hay valores de {entidad} disponibles con los filtros actuales.":
    "There are no {entidad} values with the current filters.",
    "Selecciona un {entidad} y revisa todo lo que el Excel permite conocer sobre él, con sus alertas y "
    "su comparación contra el resto.":
    "Select a {entidad} to see its alerts and how it compares with the rest of the group.",
    "Elige una persona para ver todo lo que el archivo dice de ella.":
    "Choose a person to see what the file says about them.",
    "Elige un {entidad} para ver todo lo que el archivo dice de él.":
    "Choose a {entidad} to see what the file says about it.",
    "Entidad detectada automáticamente · {detalle}": "Entity detected automatically · {detalle}",
    "Buscar y seleccionar {entidad}": "Search and select {entidad}",
    "nombre completo": "full name",
    "Campo": "Field",
    "Información encontrada": "Information found",
    "No se encontró una columna que identifique a una entidad en este archivo.":
    "The file has no column that identifies an entity.",
    "**{columna}** · {cantidad} valores distintos": "**{columna}** · {cantidad} distinct values",
    "formato consistente `{formato}` en el {parte} de los casos":
    "consistent format `{formato}` in {parte} of cases",
    " +{cantidad} más": " +{cantidad} more",
    "determina {cantidad} columnas ({columnas}{extra})": "determines {cantidad} columns ({columnas}{extra})",
    "agrupa {cantidad} filas en promedio": "groups {cantidad} rows on average",
    "{inicio} a {fin}": "{inicio} to {fin}",
    "min {minimo} · promedio {promedio} · max {maximo}": "min {minimo} · avg {promedio} · max {maximo}",
    "Valor": "Value",
}
