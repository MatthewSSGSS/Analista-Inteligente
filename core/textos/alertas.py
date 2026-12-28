"""Textos de alertas."""

TEXTOS = {
    "Indicador desconocido: {indicador}":
    "Unknown metric: {indicador}",
    "Falta el umbral.":
    "A threshold is required.",
    "El operador es «<» o «>».":
    "Use «<» or «>» as the operator.",
    "El total de {metrica}":
    "Total for {metrica}",
    "Cada {dimension}":
    "Each {dimension}",
    "{quien} que {condicion}":
    "{quien} that {condicion}",
    "por debajo de":
    "below",
    "por encima de":
    "above",
    "{quien} con {indicador} {lado} {umbral}":
    "{quien} with {indicador} {lado} {umbral}",
    "Indicador desconocido.":
    "Unknown metric.",
    "Ese indicador no aplica al total.":
    "This metric does not apply to the total.",
    "Este archivo no da para calcular {indicador}.":
    "This file cannot provide {indicador}.",
    "Total · {metrica}":
    "Total · {metrica}",
    "Este archivo no tiene la columna «{dimension}».":
    "This file has no «{dimension}» column.",
    "dentro de {nombre}":
    "within {nombre}",
    "Este archivo no da para calcular {indicador} por {dimension}.":
    "This file cannot provide {indicador} by {dimension}.",
    "Todavía no tienes alertas: crea la primera o agrega una de las sugeridas para este archivo.":
    "You have no alerts yet. Create one or add a suggestion for this file.",
    "Ninguna de tus {cantidad} alertas saltó: todo dentro de lo que pediste.":
    "None of your {cantidad} alerts triggered. All values are within your settings.",
    " y {cantidad} más":
    " and {cantidad} more",
    "Sin novedad":
    "No change",
    "No aplica":
    "Not applicable",
    "Revisar a {nombres}":
    "Review {nombres}",
    "Saltó «{alerta}».":
    "«{alerta}» triggered.",
    "Alertas activas":
    "Active alerts",
    "de {cantidad} creadas":
    "of {cantidad} created",
    "Saltaron":
    "Triggered",
    "con el análisis de hoy":
    "in today's analysis",
    "Casos":
    "Cases",
    "personas, zonas o indicadores":
    "people, zones or metrics",
    "Sugeridas":
    "Suggested",
    "listas para agregar":
    "ready to add",
    "cumplimiento de la meta del mes":
    "monthly goal attainment",
    "cumplimiento de la meta del año":
    "annual goal attainment",
    "variación frente al mes anterior":
    "change vs prior month",
    "variación frente al mismo mes del año pasado":
    "change vs the same month last year",
    "acumulado del año frente al año pasado":
    "YTD change vs last year",
    "participación en el total":
    "share of the total",
    "valor del mes":
    "monthly value",
    "deja de registrar":
    "stop reporting",
    "cae más que el grupo":
    "drop more than the group",
    "está bajo la meta 3 meses seguidos":
    "miss goal 3 months in a row",
    "{n} caso":
    "{n} case",
    "{n} casos":
    "{n} cases",
    "Saltaron **{disparadas} de tus {activas}** alertas, con **{casos}** para revisar.":
    "**{disparadas} of your {activas}** alerts triggered, with **{casos}** to review.",
    "Esa alerta ya estaba.":
    "That alert already exists.",
    "Alerta agregada y guardada para todo el equipo.":
    "Alert added and saved for the whole team.",
    "Alerta agregada. Descarga la memoria (abajo) para tenerla la próxima vez.":
    "Alert added. Download the analysis history below to keep it for next time.",
    "Revisando tus alertas…":
    "Checking your alerts…",
    "No se pudo hacer el análisis: {error}":
    "Could not complete the analysis: {error}",
    "Mis alertas · tus reglas, con tu criterio":
    "My alerts · your rules",
    "Se evalúa lo que deja el filtro de la barra lateral. Inicio te avisa cuando alguna salta.":
    "Alerts use the sidebar filters. Home lets you know when one triggers.",
    "🔔 Lo que saltó":
    "🔔 Triggered alerts",
    "Ninguna de tus alertas saltó.":
    "None of your alerts triggered.",
    "cada alerta con los casos que la hicieron saltar":
    "each alert and the cases that triggered it",
    "a quién revisar primero":
    "who to review first",
    "✅ Sin novedad":
    "✅ No change",
    "No aplican a este archivo":
    "Do not apply to this file",
    "💡 Sugeridas para este archivo":
    "💡 Suggested for this file",
    "un clic y quedan guardadas":
    "add and save with one click",
    "➕ Agregar":
    "➕ Add",
    "⚙️ Tus alertas: crear, pausar o quitar":
    "⚙️ Create, pause or remove alerts",
    "**Tus alertas**":
    "**Your alerts**",
    " · (pausada)":
    " · (paused)",
    "Pausar":
    "Pause",
    "Activar":
    "Activate",
    "Quitar":
    "Remove",
    "**➕ Nueva alerta**":
    "**➕ New alert**",
    "Este archivo no tiene fechas con al menos dos meses: no hay sobre qué poner alertas.":
    "Alerts need at least two months of dated data.",
    "¿Sobre quién?":
    "Who to track?",
    "El total":
    "The total",
    "¿Qué mirar?":
    "What to track?",
    "Avisar si queda":
    "Notify me when it is",
    "Umbral (%)":
    "Threshold (%)",
    "Umbral":
    "Threshold",
    "Nombre (opcional)":
    "Name (optional)",
    "p. ej. Supervisores en riesgo":
    "e.g. Supervisors at risk",
    "➕ Agregar alerta":
    "➕ Add alert",
    "No se pudo guardar en la base del equipo ({error}). Descarga la memoria para no perderla.":
    "Could not save to the team database ({error}). Download the analysis history to keep it.",
    "🗄️ La memoria se guarda en la base del equipo: {meses} mes(es) guardado(s) y {alertas} alerta(s) y "
    "{compromisos} compromiso(s). Todos los que abren la app ven lo mismo.":
    "🗄️ The team database stores your analysis history: {meses} saved month(s), {alertas} alert(s) and "
    "{compromisos} commitment(s). Everyone using the app sees the same history.",
    "📂 Memoria del análisis · {meses} mes(es), {alertas} alertas, {compromisos} compromisos":
    "📂 Analysis history · {meses} month(s), {alertas} alerts, {compromisos} commitments",
    "Sin base de datos, la app no recuerda nada al cerrarla. Descarga la memoria (un archivo pequeño) y "
    "súbela el mes que viene junto con el archivo nuevo: trae los meses guardados y tus alertas y "
    "compromisos.":
    "Without a database, download the small analysis history file before closing. Upload it with next "
    "month's file to restore saved months, alerts and commitments.",
    "Subir memoria (.json)":
    "Upload history (.json)",
    "Memoria cargada: {meses} mes(es), {alertas} alerta(s) y {compromisos} compromiso(s).":
    "History loaded: {meses} month(s), {alertas} alert(s) and {compromisos} commitment(s).",
    "⬇ Descargar memoria":
    "⬇ Download history",
    "Guárdala junto a tus informes. El mes que viene súbela aquí.":
    "Save it with your reports and upload it here next month.",
    "Ver mis alertas →":
    "View my alerts →",
    "🔔 {n} alerta tuya se disparó ({casos}) — {detalle}":
    "🔔 {n} of your alerts triggered ({casos}) — {detalle}",
    "🔔 {n} alertas tuyas se dispararon ({casos}) — {detalle}":
    "🔔 {n} of your alerts triggered ({casos}) — {detalle}",
    "Mes analizado: {mes} (frente a {anterior})":
    "Month analyzed: {mes} (vs {anterior})",
    "Mes analizado: {mes} (frente a {anterior} y a {pasado})":
    "Month analyzed: {mes} (vs {anterior} and {pasado})",
    "El último mes del archivo está a medias y se deja fuera":
    "The latest month is in progress and is excluded",
    "Sin el mismo mes del año pasado, lo sostenido se mide contra los 3 meses anteriores":
    "With no data for the same month last year, sustained changes use the prior 3 months as a baseline",
}
