"""Textos de avance."""

TEXTOS = {
    "Según cómo se vende normalmente (meses anteriores)":
    "Based on the typical pace in prior months",
    "Parejo por días calendario":
    "Evenly across calendar days",
    "Días hábiles (lunes a sábado)":
    "Business days (Monday to Saturday)",
    "Días hábiles (lunes a viernes)":
    "Business days (Monday to Friday)",
    "✅ Al día":
    "✅ On track",
    "🟡 Cerca":
    "🟡 At risk",
    "🔴 Atrasado":
    "🔴 Off track",
    "⚪ Sin meta":
    "⚪ No goal",
    "el mes está completo":
    "the month is complete",
    "{hechos} de {total} días hábiles ({semana})":
    "{hechos} of {total} business days ({semana})",
    "es lo que se llevaba al día {dia} en los últimos {meses} meses; parejo por días sería el {parte}":
    "typical progress by day {dia} over the last {meses} months. An even daily pace would be {parte}",
    "; no hay al menos 2 meses anteriores con datos diarios para ver cómo se vende normalmente":
    "; fewer than 2 prior months have daily data to estimate a typical pace",
    "{dia} de {total} días del mes{nota}":
    "{dia} of {total} days in the month{nota}",
    "«{meta}» se repite en cada fila de cada «{grupo}»: se tomó una vez por «{clave}» y mes (sumarla la "
    "habría multiplicado)":
    "«{meta}» repeats for each row of «{grupo}». It was counted once per «{clave}» and month to avoid "
    "double counting",
    "«{meta}» se sumó fila a fila":
    "«{meta}» was summed row by row",
    "mes completo":
    "full month",
    "sin datos diarios":
    "no daily data",
    "al día {dia}":
    "through day {dia}",
    "Al {fecha}":
    "As of {fecha}",
    "En {mes}":
    "In {mes}",
    "{fecha} van **{real}** de {metrica}: el **{cumplimiento}** de la meta del mes ({meta}).":
    "{fecha}, **{real}** in {metrica}, or **{cumplimiento}** of the monthly goal ({meta}).",
    "A este ritmo cierran en **{cierre}**: el {cumplimiento} de la meta.":
    "At this pace, the month closes at **{cierre}**: {cumplimiento} of goal.",
    " (hoy van a {ritmo} por día)":
    " (current pace: {ritmo} per day)",
    "{fecha} van **{real}** de {metrica}.":
    "{fecha}, **{real}** in {metrica}.",
    " A este ritmo el mes cerraría en **{cierre}** ({ritmo}).":
    " At this pace, the month would close at **{cierre}** ({ritmo}).",
    " No hay meta cargada para este mes.":
    " No goal loaded for this month.",
    "Frente a {mes} {corte}: **{cambio}** ({real}).":
    "Vs {mes} ({corte}): **{cambio}** ({real}).",
    "Frente a {mes} {corte}: **{cambio}**.":
    "Vs {mes} ({corte}): **{cambio}**.",
    "Por {dimension}: **{aldia} de {total}** van al día.":
    "By {dimension}: **{aldia} of {total}** are on track.",
    "Los más atrasados: {lista}":
    "Furthest behind: {lista}",
    ", contra el {esperado} esperado.":
    ", against {esperado} expected.",
    "{nombres} explican el **{parte}** de lo que falta para la meta: ahí está la mayor parte del "
    "esfuerzo.":
    "{nombres} account for **{parte}** of the gap to goal. Focus most of the effort there.",
    "{cantidad} {dimension} con resultado y sin meta: {nombres}":
    "{cantidad} in {dimension} have actuals and no goal: {nombres}",
    "La meta no está fijada por «{columna}»: por {dimension} se muestra lo real, sin meta.":
    "Goals are unavailable for «{columna}». Actuals are shown by {dimension}.",
    "el total":
    "the total",
    "La meta no está fijada por «{dimension}»: se muestra el total.":
    "Goals are unavailable for «{dimension}». The total is shown.",
    "En {mes} cumplieron **{cumplen} de {total}** ({grupo})":
    "In {mes}, **{cumplen} of {total}** met their goal ({grupo})",
    "; en total se llegó al **{cumplimiento}** de la meta.":
    "; the total reached **{cumplimiento}** of goal.",
    "En {mes} se llegó al **{cumplimiento}** de la meta.":
    "In {mes}, the total reached **{cumplimiento}** of goal.",
    "Cumplieron todos los meses: {nombres}":
    "Met their goal every month: {nombres}",
    "No han cumplido ningún mes: {nombres}":
    "Have yet to meet their goal: {nombres}",
    "En lo que va de {anio} se lleva el **{cumplimiento}** de la meta a la fecha ({real} de {meta}":
    "So far in {anio}, actuals are at **{cumplimiento}** of the YTD goal ({real} of {meta}",
    ", contando del mes en curso solo lo que se debería llevar hoy)":
    ", using only what's expected by today for the month in progress)",
    "lunes a sábado":
    "Monday to Saturday",
    "lunes a viernes":
    "Monday to Friday",
    " A esta altura se debería llevar el {esperado} ({ritmo}): van **{diferencia} adelante**.":
    " Expected by today: {esperado} ({ritmo}). We are **{diferencia} ahead**.",
    " A esta altura se debería llevar el {esperado} ({ritmo}): van **{diferencia} atrás**.":
    " Expected by today: {esperado} ({ritmo}). We are **{diferencia} behind**.",
    "A este ritmo cierran en **{cierre}** ({cumplimiento} de la meta): no alcanza. Faltan **{falta}**, "
    "**{diario} por día**":
    "At this pace, the month closes at **{cierre}** ({cumplimiento} of goal). The gap is **{falta}**, or"
    " **{diario} per day**",
    "Meta del mes":
    "Monthly goal",
    "Debería llevar":
    "Expected by today",
    "Cumpl. proyectado":
    "Forecast attainment",
    "Falta":
    "Gap",
    "vs mes anterior":
    "vs prior month",
    "{cumplen} de {total}":
    "{cumplen} of {total}",
    "✅ {n} cumpliendo":
    "✅ {n} meeting goal",
    "🔴 {n} sin cumplir":
    "🔴 {n} below goal",
    "cumplió {cumplen} de {total} meses":
    "met goal in {cumplen} of {total} months",
    "La meta (100 %)":
    "Goal (100%)",
    "Para medir el avance del mes hace falta una columna de fecha.":
    "Month progress requires a date column.",
    "Esta tabla no tiene fechas, así que no hay «mes en curso». Si vienen con otro nombre, corrígelo en "
    "«🔎 Columnas»; si el periodo está en el nombre de cada archivo, súbelos juntos.":
    "This table has no dates to identify a month in progress. If the dates use a different header, "
    "correct it under «🔎 Columns». If periods are in the file names, upload the files together.",
    "Ver por":
    "View by",
    "Ritmo esperado":
    "Expected pace",
    "Cuánto se debería llevar a la fecha del corte. «Según cómo se vende normalmente» usa lo que pasó en"
    " los meses anteriores al mismo día: si el cierre de mes pesa más, lo tiene en cuenta.":
    "Expected progress by the cutoff. The typical pace uses prior months through the same day and "
    "accounts for activity that picks up at month-end.",
    "No hay datos con fecha para medir el avance.":
    "No dated data to measure month progress.",
    "Avance del mes · corte {fecha} · quedan {dias} días":
    "Month progress · as of {fecha} · {dias} days left",
    "Avance del mes · {mes} cerrado":
    "Month progress · {mes} closed",
    "vs {corte}":
    "vs {corte}",
    "cumplimiento de cada uno · la raya es lo normal hoy · los {total}":
    "attainment by group · the line marks what is expected by today · all {total}",
    "lo de cada uno este mes · los {total}":
    "this month's actuals by group · all {total}",
    "Qué dice el avance":
    "What the month shows",
    "🎯 Cómo van las metas":
    "🎯 Goal progress",
    "mes a mes: quién cumple, quién no y desde cuándo":
    "month by month: who meets their goal and since when",
    "El año a la fecha contra la meta · por {dimension}":
    "YTD vs goal · by {dimension}",
    "la raya es el 100 % · pasa el cursor o toca una barra para ver cuántos meses cumplió cada uno":
    "the line marks 100% · hover or tap a bar to see how many months met goal",
    "Lo que dicen las metas":
    "What the goals show",
    "🎯 Meta: {origen}":
    "🎯 Goal: {origen}",
    "Ritmo esperado: {ritmo}":
    "Expected pace: {ritmo}",
    "**Por {dimension}** · los {total} del grupo visible":
    "**By {dimension}** · all {total} in the visible group",
    "No hay metas para esta cifra. Súbelas junto con los archivos (un archivo de metas por persona, "
    "región o total, con los meses en filas o en columnas) o agrega una columna «Meta» a la tabla.":
    "No goals for this metric. Upload them with the data (by person, region or total, with months in "
    "rows or columns) or add a goal column to the table.",
    "**Cómo van las metas, mes a mes**":
    "**Goal progress by month**",
    "Preparar el Excel del avance":
    "Prepare the month progress Excel",
    "⬇️ Descargar el avance (Excel)":
    "⬇️ Download month progress (Excel)",
    "El avance, cómo van las metas":
    "Month and goal progress",
    ", cómo se armó la base y la base consolidada":
    ", how the data was assembled and the consolidated data",
    "lo que necesita cada atrasado para llegar a su meta":
    "what each group behind pace needs to hit its goal",
    "Avance del mes":
    "Month progress",
    "Cumpl. {periodo}":
    "Attainment {periodo}",
    "Cumpl. {anio} a la fecha":
    "{anio} YTD attainment",
    "Meses cumplidos":
    "Months at goal",
    "Racha":
    "Streak",
}
