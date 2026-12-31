"""Textos de tablero."""

TEXTOS = {
    "La meta está fijada por {claves}: no se puede recortar por {filtros}, así que con ese filtro se "
    "muestra lo real sin meta.":
    "The goal is set by {claves}. Filtering by {filtros} shows actuals without a goal.",
    "meta de «{tabla}» ({origen})":
    "goal from «{tabla}» ({origen})",
    " y el mes apunta a {cierre}":
    " and the month is on pace for {cierre}",
    "{mes} cerró en el {cumplimiento} de la meta.":
    "{mes} closed at {cumplimiento} of goal.",
    "Llevamos {real} de {metrica}":
    "Actual to date: {real} ({metrica})",
    "Llevamos":
    "Actual to date",
    "Total {mes}":
    "{mes} total",
    "{cambio} vs {mes} al mismo día":
    "{cambio} vs {mes} at the same point",
    "{cambio} vs {mes}":
    "{cambio} vs {mes}",
    "al {fecha}":
    "as of {fecha}",
    "Cumplimiento":
    "Attainment",
    "lo normal hoy: {esperado}":
    "expected by today: {esperado}",
    "meta {meta}":
    "goal {meta}",
    "Ritmo diario":
    "Daily pace",
    "en {dias} días":
    "over {dias} days",
    "Cierre proyectado":
    "Forecast close",
    "si sigue el ritmo normal":
    "at the usual pace",
    "Falta por día":
    "Daily gap",
    "para llegar a {meta}":
    "to reach {meta}",
    "vs {mes}":
    "vs {mes}",
    "{real} el año pasado":
    "{real} last year",
    "{anio} iba en {cumplimiento} ({rango})":
    "{anio} was at {cumplimiento} ({rango})",
    "{real} a la fecha":
    "{real} to date",
    "Año {anio} vs meta":
    "{anio} vs goal",
    "Año {anio}":
    "Year {anio}",
    "{real} vs el año pasado a la fecha":
    "{real} vs last year to date",
    "Mejor día":
    "Best day",
    "Al día {dia} van **{cambio}** frente a {mes} a la misma altura.":
    "By day {dia}: **{cambio}** vs {mes} at the same point.",
    "Si sigue el ritmo normal, el mes cierra en **{cierre}**":
    "At the usual pace, the month closes at **{cierre}**",
    " ({cumplimiento} de la meta).":
    " ({cumplimiento} of goal).",
    "El mejor día fue el **{dia} {fecha}** ({valor}).":
    "The best day was **{dia} {fecha}** ({valor}).",
    "Un día hábil deja en promedio **{promedio}**":
    "Weekdays average **{promedio}**",
    "; un fin de semana, {promedio}.":
    "; weekends average {promedio}.",
    "Los últimos 7 días van **{cambio}** frente a los 7 anteriores.":
    "The last 7 days are **{cambio}** vs the previous 7.",
    "{real} de {meta}":
    "{real} of {meta}",
    "{parte} del total":
    "{parte} of the total",
    "**{al_dia} de {total}** van al día":
    "**{al_dia} of {total}** are on track",
    " (lo normal hoy: {esperado}).":
    " (expected by today: {esperado}).",
    "Más atrasados: ":
    "Furthest behind: ",
    "El grupo completo ({total}) va en **{cumplimiento}** de su meta.":
    "The full group ({total}) is at **{cumplimiento}** of its goal.",
    "**{nombre}** es el que más pesa: el {parte} del total del grupo ({grupo}).":
    "**{nombre}** has the largest share: {parte} of the group total ({grupo}).",
    "{mes} al mismo día":
    "{mes} at the same point",
    "Los 3 primeros suman el **{parte}**.":
    "The top 3 account for **{parte}**.",
    "Lo que más empuja: **{nombre}** ({cambio}).":
    "Biggest driver: **{nombre}** ({cambio}).",
    "Lo que más frena: **{nombre}** ({cambio}).":
    "Biggest drag: **{nombre}** ({cambio}).",
    "{parte}":
    "{parte}",
    "**{nombre}** aporta el {parte} del mes.":
    "**{nombre}** accounts for {parte} of the month.",
    "Crece más **{nombre}** ({cambio}).":
    "Fastest growth: **{nombre}** ({cambio}).",
    "Cae **{nombre}** ({cambio}) frente al mes anterior al mismo día.":
    "**{nombre}** fell ({cambio}) vs the same point last month.",
    "El mejor mes cerrado fue **{mes}** ({valor}).":
    "The best complete month was **{mes}** ({valor}).",
    "Los últimos 3 meses cerrados van **{cambio}** frente a los 3 anteriores.":
    "The last 3 complete months are **{cambio}** vs the previous 3.",
    "Se cumplió la meta en **{cumplen} de {total}** meses cerrados.":
    "The goal was met in **{cumplen} of {total}** complete months.",
    "El día más fuerte es el **{dia}** ({cambio} sobre el promedio).":
    "The strongest day is **{dia}** ({cambio} vs average).",
    "El más flojo, el **{dia}** ({cambio}).":
    "The weakest is **{dia}** ({cambio}).",
    "El 20 % de {dimension} (**{primeros}** de {total}) hace el **{parte}** del mes.":
    "The top 20% of {dimension} (**{primeros}** of {total}) account for **{parte}** of the month.",
    "Va en {cumplimiento}; le faltan {falta}.":
    "At {cumplimiento} of goal with {falta} to go.",
    "Mirar qué hace distinto {nombre}":
    "See what {nombre} does differently",
    "Va en **{cumplimiento}**, el más adelantado de los {total}: llevar su práctica a los atrasados.":
    "At **{cumplimiento}**, the furthest ahead of the {total}. Share their approach with those behind.",
    "de {meta}":
    "of {meta}",
    "vs {mes} al mismo día":
    "vs {mes} at the same point",
    "{anio} en {rango}":
    "{anio} ({rango})",
    "de {mes} completo":
    "of full {mes}",
    "Vamos {diferencia} adelante de lo normal":
    "We are {diferencia} ahead of what is expected by today",
    "Vamos justo en lo normal para esta fecha":
    "We are right where we should be by today",
    "Vamos {diferencia} atrás de lo normal":
    "We are {diferencia} behind what is expected by today",
    ", {cambio} más que {mes} {corte}":
    ", {cambio} above {mes} ({corte})",
    ", {cambio} menos que {mes} {corte}":
    ", {cambio} below {mes} ({corte})",
    "**{grupo}** tenía movimiento en {mes} {corte} y este mes no: {valor} que no volvieron.":
    "**{grupo}** was active in {mes} ({corte}) and is inactive this month, accounting for {valor}.",
    "**{grupo}** tenían movimiento en {mes} {corte} y este mes no: {valor} que no volvieron.":
    "**{grupo}** were active in {mes} ({corte}) and are inactive this month, accounting for {valor}.",
    "Necesita **{diario} por día** hasta fin de mes (le faltan {falta}; va en {cumplimiento}).":
    "Needs **{diario} per day** through month-end ({falta} to go, at {cumplimiento} of goal).",
    "Cómo se llenó el mes · {metrica} acumulado":
    "How the month progressed · cumulative {metrica}",
    "los fines de semana, más suaves · la línea es el promedio del mes":
    "lighter bars mark weekends · the line is the monthly average",
    "cumplimiento de cada uno · la línea es lo normal hoy · {total} en total":
    "attainment by group · the line marks what is expected by today · {total} in all",
    "lo de cada uno este mes · {total} en total":
    "this month's actuals by group · {total} in all",
    "Por {dimension}":
    "By {dimension}",
    "Cada {dimension} contra su meta":
    "Each {dimension} vs its goal",
    "la raya es lo normal hoy · verde va al día, ámbar cerca, rojo atrasado":
    "the marker is expected by today · green is on track, amber is close, red is off track",
    "Quién empuja y quién frena · por {dimension}":
    "Who is driving or dragging growth · by {dimension}",
    "frente a {mes} {corte}":
    "vs {mes} ({corte})",
    "Mezcla por {dimension}":
    "Mix by {dimension}",
    "participación del mes · cambio vs el mes anterior":
    "share of the month · change vs the prior month",
    "promedio diario de las últimas {semanas} semanas":
    "daily average over the last {semanas} weeks",
    "Concentración · {dimension}":
    "Concentration · {dimension}",
    "qué parte del mes hacen los {total} que movieron algo":
    "share of the month across the {total} active",
    "Los últimos meses":
    "Recent months",
    "cada punto es un mes contra su meta · el mes en curso va hueco":
    "each dot is a month against its goal · hollow: month in progress",
    "mes a mes":
    "month by month",
    "Cumplimiento de meta {anio} contra {anterior}":
    "Goal attainment: {anio} vs {anterior}",
    "cada mes contra la meta de su año · el mes a medias no se juzga":
    "each month vs its year's goal · excludes the month in progress",
    "Cumplimiento acumulado en el año":
    "YTD attainment",
    "enero a cada mes completo con meta":
    "January through each complete month with a goal",
    "cumplimiento de su meta, {rango} de cada año · los {total}, el que más retrocede arriba":
    "attainment by group for {rango} each year · all {total}, largest declines first",
    "{rango} de cada año · los {total}, el que más cae arriba":
    "{rango} each year · all {total}, largest declines first",
    "<div class=\"rd-sub\">y {cantidad} más</div>":
    "<div class=\"rd-sub\">and {cantidad} more</div>",
    "Cada {dimension} frente a {anio}":
    "Each {dimension} vs {anio}",
    "¿Cómo cerraría {anio}?":
    "How could {anio} close?",
    "de la meta de {anio}":
    "of the {anio} goal",
    "Cierre estimado":
    "Forecast close",
    "Meta de {anio}":
    "{anio} goal",
    "Rango probable":
    "Likely range",
    "lo que ya se vendió + lo estimado para los meses que faltan":
    "actuals to date plus the forecast for remaining months",
    "Qué hacer hoy":
    "What to do today",
    "las jugadas que más valen, en plata":
    "actions with the highest estimated value",
    "⚙️ Ajustar la lectura":
    "⚙️ Reading settings",
    "Cifra":
    "Metric",
    "«Registros» cuenta filas (altas, visitas, pedidos…).":
    "“Records” counts rows such as sign-ups, visits and orders.",
    "Desglosar por":
    "Break down by",
    "Automático":
    "Automatic",
    "🎯 Qué atacar ({cantidad} jugadas)":
    "🎯 What to tackle ({cantidad} actions)",
    "📆 Avance del mes en detalle":
    "📆 Month progress details",
    "Comparar":
    "Compare",
    "Acumulado hasta":
    "YTD through",
    "Sin meses cerrados":
    "No complete months",
    "Detalle mes a mes":
    "Month-by-month detail",
    "📋 Detalle mes a mes":
    "📋 Month-by-month detail",
    "🆚 Comparar {anio} con {anterior}":
    "🆚 Compare {anio} with {anterior}",
    "{anio} contra {anterior}":
    "{anio} vs {anterior}",
    "Con los filtros que tienes puestos solo queda un año":
    "With the current filters, only one year is left",
    "Quita el filtro de periodo en «🎚️ Filtros» para poder comparar.":
    "Remove the period filter in “🎚️ Filters” to compare.",
    "No hay datos suficientes para comparar {anio} con {anterior}.":
    "There is not enough data to compare {anio} with {anterior}.",
    "Lo normal a hoy: {ritmo}.":
    "Expected by today: {ritmo}.",
    "Meta: {origen}.":
    "Goal: {origen}.",
    "este mes":
    "this month",
    "lo esperado para la meta":
    "expected progress toward goal",
    "proyección":
    "forecast",
    "Sin movimiento este mes: {nombres}{resto}":
    "No activity this month: {nombres}{resto}",
    "📅 {anio} contra {anterior}":
    "📅 {anio} vs {anterior}",
    "contra":
    "vs",
    "{rango}: {real} contra {anterior} · {cambio}":
    "{rango}: {real} vs {anterior} · {cambio}",
    "Recuperar lo perdido":
    "Recover lost activity",
    "Cerrar la brecha de meta":
    "Close the gap to goal",
    "Subir a los rezagados":
    "Lift groups below the median",
    "Revisar con cada uno qué cambió en {mes} (clientes perdidos, visitas, precio, disponibilidad) y "
    "fijar una meta de recuperación.":
    "Review what changed in {mes} with each group (lost customers, visits, pricing or availability) and "
    "set a recovery goal.",
    "Empezar por quienes más faltante acumulan: revisar si la meta era alcanzable y acordar un plan "
    "semanal de cierre, tomando como referencia lo que hace {referente}.":
    "Start with the largest gaps. Review whether the goals are achievable and agree on a weekly plan "
    "based on what {referente} does.",
    "Emparejar a cada rezagado con alguien que esté por encima de la mediana y copiar una práctica "
    "concreta (ruta, argumento, surtido).":
    "Pair each group below the median with a higher-performing peer to adopt one practice, such as "
    "routing, sales pitches or assortment.",
    "Por qué bajó {metrica}":
    "Why {metrica} fell",
    "Por qué subió {metrica}":
    "Why {metrica} rose",
    "{metrica} subió {cambio} en {mes} frente a {anterior}: {delta}.":
    "{metrica} rose {cambio} in {mes} vs {anterior}: {delta}.",
    "{metrica} bajó {cambio} en {mes} frente a {anterior}: {delta}.":
    "{metrica} fell {cambio} in {mes} vs {anterior}: {delta}.",
    ", {parte} del cambio":
    ", {parte} of the change",
    "La causa principal está en «{dimension}»: {nombre} ({delta}{parte})":
    "Main driver in «{dimension}»: {nombre} ({delta}{parte})",
    ", sobre todo en {dimension} {nombre}":
    ", mainly {nombre} in {dimension}",
    "{registros} registros ({monto}) no cruzaron con el maestro de {columna}: no se atribuyen a nadie. "
    "Revísalo en «🧩 Archivos unidos».":
    "{registros} records ({monto}) did not match the {columna} master data and are unassigned. Review "
    "them under «🧩 Merged files».",
}
