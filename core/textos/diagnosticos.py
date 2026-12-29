"""Textos de diagnosticos."""

TEXTOS = {
    "{caen} de {total} cayeron frente a {mes} en {metrica}, y ninguno explica más del {parte} del "
    "retroceso.":
    "{caen} of {total} fell vs {mes} in {metrica}. No one accounts for more than {parte} of the decline.",
    "; {mes} no cuenta porque va a medias.":
    "; {mes} is excluded because it is in progress.",
    "{nombre} registró en {antes} y no tiene ninguna actividad en {ahora}. Aportaba {valor} de "
    "{metrica}.":
    "{nombre} recorded activity in {antes} and has none in {ahora}. It contributed {valor} in {metrica}.",
    "{cantidad} que sí registraron en {antes} no tienen actividad en {ahora}. Sumaban {valor} de "
    "{metrica}.":
    "{cantidad} with activity in {antes} have none in {ahora}. They contributed {valor} in {metrica}.",
    "En {mes}, ":
    "In {mes}, ",
    "{fecha}{cantidad} de {total} no llegaron a su meta de {metrica}. Faltaron {falta} en total. El "
    "mejor cumplimiento es {lider}, con {cumplimiento}%.":
    "{fecha}{cantidad} of {total} fell short of their {metrica} goal by {falta} in total. {lider} led at"
    " {cumplimiento}% of goal.",
    "{atras} de {total} están por debajo de la mitad de la mediana ({mediana}) en {metrica}. Llevarlos a"
    " la mediana valdría {brecha}.":
    "{atras} of {total} are below half the median ({mediana}) in {metrica}. Raising them to the median "
    "would add {brecha}.",
    "{cantidad} de {total} concentran el 80% de {metrica}. El primero solo, {lider}.":
    "{cantidad} of {total} account for 80% of {metrica}. The largest alone accounts for {lider}.",
    "Estado {estados}: quién concentra":
    "Status {estados}: concentration",
    "{cantidad} de {total} registros están en estado {estados} ({parte}).":
    "{cantidad} of {total} records have status {estados} ({parte}).",
    " La tasa más alta es {nombre}, con {tasa}.":
    " The highest rate is {nombre} at {tasa}.",
    "Exceso en {metrica}":
    "High {metrica}",
    "{nombre} promedia {valor} en {metrica}, {veces} veces lo normal del archivo ({tipico}).":
    "{nombre} averages {valor} in {metrica}, {veces} times the typical value ({tipico}).",
    "Registros en cero · {metrica}":
    "Zero values · {metrica}",
    "{ceros} de {total} registros tienen {metrica} en cero ({parte}).":
    "{ceros} of {total} records have zero {metrica} ({parte}).",
    " El caso más marcado es {nombre}.":
    " The most prominent case is {nombre}.",
    "{columna} está vacía en el {parte} de los registros":
    "{columna} is blank in {parte} of records",
    ", y hay {cantidad} columna(s) más en la misma situación.":
    ", with {cantidad} other column(s) in the same situation.",
    "{columna} se repite: {cantidad} valores aparecen más de una vez, {filas} filas de más ({parte} del "
    "archivo).":
    "{columna} contains {cantidad} repeated values, adding {filas} extra rows ({parte} of the file).",
    " El {parte} está en {nombres}.":
    " {parte} are in {nombres}.",
    " en {nombre}":
    " in {nombre}",
    "{veces} veces la mediana":
    "{veces} times the median",
    "{veces} veces por debajo de la mediana":
    "{veces} times below the median",
    " El más extremo es {valor}{grupo}, {relacion} de la columna.":
    " The most extreme is {valor}{grupo}, {relacion} for the column.",
    "{cantidad} valores atípicos en {columna}.{grupos}{extremo}":
    "{cantidad} outliers in {columna}.{grupos}{extremo}",
    "{cantidad} valores negativos":
    "{cantidad} negative values",
    "Caída generalizada":
    "Widespread decline",
    "Dónde se concentra la caída":
    "Where the decline is concentrated",
    "Deterioro sostenido":
    "Sustained decline",
    "Dejaron de registrar":
    "Stopped reporting",
    "Rezago frente a la mediana":
    "Below the median",
    "Concentración de riesgo":
    "Concentration risk",
    "Estados con problema: quién concentra":
    "Problem statuses: concentration",
    "Datos que faltan":
    "Missing data",
    "Identificador repetido":
    "Repeated identifier",
    "Valores atípicos: dónde están":
    "Where the outliers are",
    "Errores de captura":
    "Data entry errors",
    "{cantidad} fechas ilegibles":
    "{cantidad} unreadable dates",
    "El archivo trae {problemas}.":
    "The file contains {problemas}.",
    "{nombres} explica el {parte} de la caída de {metrica} frente a {mes} (el total bajó {caida}).":
    "{nombres} accounts for {parte} of the fall in {metrica} vs {mes} (total down {caida}).",
    "{nombres} explican el {parte} de la caída de {metrica} frente a {mes} (el total bajó {caida}).":
    "{nombres} account for {parte} of the fall in {metrica} vs {mes} (total down {caida}).",
    "El total subió {cambio} frente a {mes}, pero {n} de {total} cayó. {retroceso} {nombres}.":
    "The total rose {cambio} vs {mes}, but {n} of {total} fell. {retroceso} {nombres}.",
    "El total subió {cambio} frente a {mes}, pero {n} de {total} cayeron. {retroceso} {nombres}.":
    "The total rose {cambio} vs {mes}, but {n} of {total} fell. {retroceso} {nombres}.",
    "El total se mantuvo estable ({cambio} frente a {mes}), pero {n} de {total} cayó {umbral} o más. "
    "{retroceso} {nombres}.":
    "The total was steady ({cambio} vs {mes}), but {n} of {total} fell {umbral} or more. {retroceso} "
    "{nombres}.",
    "El total se mantuvo estable ({cambio} frente a {mes}), pero {n} de {total} cayeron {umbral} o más. "
    "{retroceso} {nombres}.":
    "The total was steady ({cambio} vs {mes}), but {n} of {total} fell {umbral} or more. {retroceso} "
    "{nombres}.",
    "El mayor retroceso es":
    "Largest decline:",
    "Los mayores retrocesos son":
    "Largest declines:",
    " Ojo: el último periodo parece incompleto, así que parte de la caída puede ser solo eso.":
    " The latest period appears incomplete and may explain part of the decline.",
    "{nombres} lleva tres periodos seguidos a la baja en {metrica} ({inicio} → {fin})":
    "{nombres} has declined for three consecutive periods in {metrica} ({inicio} → {fin})",
    "{nombres} llevan tres periodos seguidos a la baja en {metrica} ({inicio} → {fin})":
    "{nombres} have declined for three consecutive periods in {metrica} ({inicio} → {fin})",
    "{nombres} queda claramente por debajo del resto en {metrica}: {valor} frente a una mediana de "
    "{mediana}.":
    "{nombres} is well below the group in {metrica}: {valor} vs a median of {mediana}.",
    "{nombres} quedan claramente por debajo del resto en {metrica}: {valor} frente a una mediana de "
    "{mediana}.":
    "{nombres} are well below the group in {metrica}: {valor} vs a median of {mediana}.",
    "Hallazgo":
    "Finding",
    "Variabilidad relevante":
    "High variability",
    "Evolución reciente":
    "Recent trend",
    "Calidad para la toma de decisiones":
    "Data quality for decisions",
    "Valores que requieren revisión":
    "Values to review",
    "Concentración por dimensión":
    "Concentration by dimension",
    "{metrica} presenta una dispersión elevada: el rango intercuartílico equivale aproximadamente al "
    "{parte} de la mediana.":
    "{metrica} varies widely. The interquartile range is about {parte} of the median.",
    "El último periodo disponible registra un cambio de {cambio} en {metrica} frente al periodo "
    "anterior.":
    "{metrica} changed {cambio} in the latest period vs the prior period.",
    "Se detectaron {cantidad} observaciones atípicas que conviene revisar.":
    "{cantidad} outliers need review.",
    "Se detectaron {cantidad} observaciones atípicas.":
    "Detected {cantidad} outliers.",
    "{real} de una meta de {meta}":
    "{real} of a {meta} goal",
    "{real} entre {cantidad}":
    "{real} across {cantidad}",
    "{metrica} por {unidad}":
    "{metrica} per {unidad}",
    "{real} en {cantidad} registros":
    "{real} across {cantidad} records",
    "{metrica} por registro":
    "{metrica} per record",
    "sobre {cantidad} registros":
    "across {cantidad} records",
    "{nombre} es el de mayor volumen en {dimension}: aporta el {parte} del total de {metrica}.":
    "{nombre} has the largest volume in {dimension}, accounting for {parte} of total {metrica}.",
    " Eso mide tamaño, no desempeño: el archivo no trae una meta ni una base con qué compararlo.":
    " That measures size. This file has no goal or benchmark to compare performance.",
    " Y también es 1.º de {total} en {metrica} ({real}, {detalle}).":
    " It also ranks first of {total} in {metrica} ({real}, {detalle}).",
    " Pero medido por {metrica} queda {puesto}.º de {total} ({real}, {detalle}). El mejor en {metrica} "
    "es {mejor}, con {valor}.":
    " It ranks #{puesto} of {total} by {metrica} ({real}, {detalle}). {mejor} leads in {metrica} at "
    "{valor}.",
}
