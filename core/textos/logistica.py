"""Rótulos de Logística y avisos compartidos de la fase 5."""

TEXTOS = {
    "Ubicación": "Location",
    ('<div class="logistica-hero"><span class="eyebrow">🚚 SEGUIMIENTO DE LOGÍSTICA</span>'
     '<h1>Seguimiento de logística</h1>'
     '<p>Tu operación logística en un solo lugar: carga el archivo de seguimiento y revisa cómo va.</p></div>'): (
        '<div class="logistica-hero"><span class="eyebrow">🚚 LOGISTICS TRACKING</span>'
        '<h1>Logistics tracking</h1>'
        '<p>Upload your tracking file to review your logistics operation in one place.</p></div>'),
    ('<div class="logistica-pronto"><div class="icono">🚚</div><b>El análisis de logística está en construcción</b>'
     '<p>El archivo ya quedó cargado y listo. Las vistas de seguimiento se irán agregando en esta sección.</p></div>'): (
        '<div class="logistica-pronto"><div class="icono">🚚</div><b>Logistics analysis is in development</b>'
        '<p>Your file is loaded. Tracking views will be added here.</p></div>'),
    "Leyendo el archivo...": "Reading the file...",
    "Sube el Excel o CSV de seguimiento logístico, o usa el archivo que ya tengas abierto en el panel.":
        "Upload the logistics tracking Excel or CSV file, or use the file already open in the board.",
    "Fecha detectada": "Detected date",
    "Vista previa de los datos": "Data preview",
    "{archivo} · hoja {hoja} · {registros} registros · {columnas} columnas":
        "{archivo} · sheet {hoja} · {registros} records · {columnas} columns",
    ("{archivo} · hoja {hoja} · {registros} registros · {columnas} columnas"
     " · se muestran los primeros 200"):
        "{archivo} · sheet {hoja} · {registros} records · {columnas} columns · showing the first 200",
    "Sin nombre": "No name",
    "Es una zona comercial, no un lugar": "Commercial zone without a specific location",
    "País no reconocido: {pais}": "Unrecognized country: {pais}",
    "Región {nombre}, Colombia": "{nombre} region, Colombia",
    "No está en el directorio local": "Missing from the local directory",
    "versión no identificada": "Unknown version",
    ("DATABASE_URL está vacío en los Secrets. Debe ser la cadena de conexión de la base, con esta forma: "
     "postgresql://usuario:contraseña@servidor:5432/nombre_de_la_base"): (
        "DATABASE_URL is empty in Secrets. Enter the database connection string in this format: "
        "postgresql://user:password@server:5432/database_name"),
    ("DATABASE_URL no parece una conexión de PostgreSQL: empieza por «{esquema}». "
     "Revisa el valor en los Secrets; tiene que empezar por «postgresql://» "
     "(por ejemplo: postgresql://usuario:contraseña@servidor:5432/postgres)."): (
        "DATABASE_URL starts with “{esquema}”. Use a PostgreSQL URL in Secrets starting with “postgresql://”, "
        "such as postgresql://user:password@server:5432/postgres."),
}
