"""Textos de proyeccion."""

TEXTOS = {
    "No se encontró una columna de fecha con datos suficientes para construir un histórico.":
    "No date column has enough data to build a history.",
    "Solo hay {historia} de historia. Hacen falta al menos {minimo} para distinguir una tendencia real "
    "de una casualidad.":
    "Only {historia} of history. At least {minimo} are needed to distinguish a trend from noise.",
    "El indicador no varía entre periodos: no hay una tendencia que proyectar.":
    "This metric is constant across periods, so there is no trend to forecast.",
    "hace {volumen} menos operaciones y cada una vale {ticket} menos":
    "has {volumen} fewer transactions and {ticket} less value per transaction",
    "hace {volumen} menos operaciones; el valor por operación se mantiene ({ticket})":
    "has {volumen} fewer transactions, with steady value per transaction ({ticket})",
    "cada operación vale {ticket} menos; el número de operaciones se mantiene ({volumen})":
    "has {ticket} less value per transaction, with steady transaction count ({volumen})",
    "recta de tendencia":
    "linear trend",
    "suavizado exponencial (da más peso a lo reciente)":
    "exponential smoothing (weights recent data more heavily)",
    "suavizado exponencial con estacionalidad anual":
    "exponential smoothing with annual seasonality",
    "Calculado con {metodo}, sobre {periodos} periodos de historia.":
    "Calculated using {metodo} over {periodos} historical periods.",
    "No hubo historia suficiente para medir qué tan acertado es: el rango se basa en la variación del "
    "propio indicador, tómalo como una referencia amplia.":
    "There was too little history to test accuracy. The range reflects the metric's past variation, so "
    "treat it as a broad guide.",
    "Puesto a prueba sobre tus propios datos, se equivocó en promedio un {error}.":
    "Tested on your data, the forecast had an average error of {error}.",
    "En su peor prueba se desvió un {error}, y el rango se dimensionó con ese peor caso.":
    "The largest test error was {error}, which was used to size the range.",
    "Es un margen alto: el indicador varía demasiado entre periodos, así que conviene leer el rango y no"
    " el valor central.":
    "The metric varies widely between periods. Focus on the range when interpreting this forecast.",
    "Ojo: hay menos de dos años de historia y el indicador da saltos entre periodos, así que no se puede"
    " descartar un efecto de temporada (un diciembre fuerte, una temporada baja). El rango se amplió por"
    " eso.":
    "The range was widened because less than two years of uneven data may hide seasonal effects, such as"
    " a strong December or a slow season.",
    "{mes} · real":
    "{mes} · actual",
    "último mes completo":
    "last complete month",
    "lleva {real}":
    "actual to date: {real}",
    "Cierre de {mes}":
    "{mes} close",
    "Para llegar a la meta de {mes}":
    "To reach the {mes} goal",
    "Faltan {falta}: **{diario} por día** en los {dias} días que quedan.":
    "{falta} short: **{diario} per day** over the remaining {dias} days.",
    "{mes} · estimado":
    "{mes} · forecast",
    "Cierre del año {anio}":
    "{anio} year-end close",
    "{real} real + {meses} por venir":
    "{real} actual + {meses} remaining",
    "Confianza":
    "Confidence",
    "se equivocó un {error} con tus datos":
    "{error} error on your data",
    "rango amplio":
    "wide range",
    "{mes} apunta a cerrar en **{cierre}**":
    "{mes} is on pace to close at **{cierre}**",
    " ({cumplimiento} de la meta)":
    " ({cumplimiento} of goal)",
    "{mes} apunta a ≈ **{cierre}**":
    "{mes} is forecast at ≈ **{cierre}**",
    "No hay historia suficiente para proyectar {metrica}.":
    "There is too little history to forecast {metrica}.",
    "Para proyectar los meses siguientes no alcanza la historia: {motivo}":
    "Too little history to forecast the next months: {motivo}",
    "{mes} no cuenta como historia porque va a medias.":
    "{mes} is excluded from the history because it is in progress.",
    "lo más probable: {bajo} – {alto} · ":
    "most likely: {bajo} – {alto} · ",
    "si va muy mal o muy bien: {bajo} – {alto}":
    "low and high scenarios: {bajo} – {alto}",
    " · hace un año: {real} ({cambio})":
    " · a year ago: {real} ({cambio})",
    "Estimado":
    "Forecast",
    "Atender a {nombre}":
    "Follow up with {nombre}",
    "Aporta el {peso} de la caída proyectada.":
    "Accounts for {peso} of the forecast decline.",
    ", {cambio} más que {mes}":
    ", {cambio} above {mes}",
    ", {cambio} menos que {mes}":
    ", {cambio} below {mes}",
    "no registra nada desde hace {n} periodo":
    "has had no activity for {n} period",
    "no registra nada desde hace {n} periodos":
    "has had no activity for {n} periods",
    "El descenso proyectado está repartido entre {total}, y los {principales} mayores apenas aportan el "
    "{parte}. No hay unos pocos responsables: la causa es común y hay que buscarla en el proceso, no en "
    "los nombres.":
    "The forecast decline is spread across {total} groups. The largest {principales} contribute only "
    "{parte}. Look for a shared cause in the process.",
    "El crecimiento proyectado está repartido entre {total}, y los {principales} mayores apenas aportan "
    "el {parte}. No hay unos pocos responsables: la causa es común y hay que buscarla en el proceso, no "
    "en los nombres.":
    "The forecast growth is spread across {total} groups. The largest {principales} contribute only "
    "{parte}. Look for a shared cause in the process.",
    "El descenso proyectado no es general: {principales} de {total} aportan el {parte} de la tendencia.":
    "The decline is concentrated: {principales} of {total} account for {parte} of the forecast trend.",
    "El crecimiento proyectado no es general: {principales} de {total} aportan el {parte} de la "
    "tendencia.":
    "Growth is concentrated: {principales} of {total} account for {parte} of the forecast trend.",
    "El descenso proyectado está repartido entre {total}; los {principales} primeros aportan el {parte}.":
    "The forecast decline is spread across {total} groups. The top {principales} account for {parte}.",
    "El crecimiento proyectado está repartido entre {total}; los {principales} primeros aportan el "
    "{parte}.":
    "Forecast growth is spread across {total} groups. The top {principales} account for {parte}.",
    "<div class=\"pr-leg\"><span><i class=\"real\"></i>real</span><span><i class=\"est\"></i>estimado (el mes "
    "en curso: lo que lleva, lleno; lo que le falta, rayado)</span><span><i class=\"rango\"></i>lo más "
    "probable</span></div>":
    "<div class=\"rd-leg\"><span><i></i>actual</span><span><i class=\"pro\"></i>forecast (month in progress:"
    " actuals solid, remaining striped)</span><span><i class=\"esp\"></i>most likely</span></div>",
    "**{peso}** de la tendencia · nivel {nivel}":
    "**{peso}** of the trend · level {nivel}",
    " · sin actividad hace {periodos}":
    " · inactive for {periodos}",
    " · {periodos} periodos seguidos a la baja":
    " · down for {periodos} consecutive periods",
    "Empuja hacia abajo":
    "Dragging the trend",
    "Empuja hacia arriba":
    "Driving the trend",
    "Para proyectar hacen falta una cifra numérica y una columna de fecha.":
    "A forecast needs a numeric metric and a date column.",
    "Este archivo no tiene las dos cosas que el motor haya podido reconocer.":
    "The app could not identify both in this file.",
    "Cifra a proyectar":
    "Metric to forecast",
    "No hay meses con fecha para proyectar.":
    "There are no dated months to forecast.",
    "cierre de {mes}":
    "{mes} close",
    "Proyección · {metrica}":
    "Forecast · {metrica}",
    "El cierre del mes en curso sale de cómo se llenaron los meses anteriores a esta altura ({ritmo}).":
    "The current month's close uses progress at the same point in prior months ({ritmo}).",
    "Sin historia suficiente, no se dibujan meses siguientes: sería una suposición disfrazada de dato.":
    "Forecasts for later months need more history.",
    "Hacia dónde va":
    "Where it's headed",
    "los últimos meses reales y lo que viene":
    "recent actuals and the forecast",
    "Mes por mes":
    "Month by month",
    "el estimado, lo más probable y los extremos":
    "forecast, likely range and extremes",
    "Quién empuja la tendencia · por {dimension}":
    "Who drives the trend · by {dimension}",
    "📋 En qué se basa y la tabla de estimados":
    "📋 Forecast basis and estimates table",
    "**Por qué no se proyectan los meses siguientes:** {motivo}":
    "**Why later months have no forecast:** {motivo}",
    "La proyección supone que se mantiene el comportamiento del histórico. No incorpora hechos que el "
    "archivo no contenga —una campaña, un cierre, un cambio de precio—: contrástala con lo que sabes del"
    " negocio.":
    "The forecast assumes past patterns continue. Check it against business changes the file cannot "
    "capture, such as a campaign, closure or price change.",
    "No hay datos suficientes para pronosticar.":
    "There is not enough data to forecast.",
    "Si va mal":
    "Low scenario",
    "Si va bien":
    "High scenario",
    "- **Cifra proyectada:** {metrica}, sumada por mes\n"
    "- **Columna de fecha:** `{fecha}`\n"
    "- **Historia usada:** {meses} meses completos (el mes en curso no cuenta como historia)\n"
    "- **Registros considerados:** {registros} (los que pasan los filtros)\n"
    "- **Método:** {metodo}\n"
    "\n"
    "**Cómo se calculó el rango:** se esconden los últimos meses del histórico, se predicen como si no se conocieran y se compara con lo que pasó. Ese error medido con **tus** datos define el rango.":
    "- **Forecast metric:** {metrica}, summed monthly\n"
    "- **Date column:** `{fecha}`\n"
    "- **History used:** {meses} complete months (excluding the month in progress)\n"
    "- **Records used:** {registros} after filters\n"
    "- **Method:** {metodo}\n"
    "\n"
    "**How the range was calculated:** the most recent months are held out, then forecast and compared with actuals. The error measured on **your** data sets the range.",
}
