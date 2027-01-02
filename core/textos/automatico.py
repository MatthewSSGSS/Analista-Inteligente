"""«⏰ Automático»: la carpeta que se abre sola, los avisos por correo, Teams y WhatsApp, y la hora en que se revisa."""

TEXTOS = {
    "⏰ Automático": "⏰ Automatic",
    "¿Y si los datos se actualizan solos y el panel te avisa?": "What if the data updated itself and the dashboard alerted you?",
    # Leer la carpeta
    "La carpeta {carpeta} no tiene archivos de Excel o CSV.": "The folder {carpeta} has no Excel or CSV files.",
    "Falta decir en qué carpeta o archivo están los datos.": "Say which folder or file the data is in.",
    "No encuentro {ruta} en este computador.": "I can't find {ruta} on this computer.",
    "«{archivo}» no es un Excel ni un CSV.": "“{archivo}” is not an Excel or CSV file.",
    "El archivo no tiene hojas con datos.": "The file has no sheets with data.",
    "No existe la hoja «{hoja}». Hojas: {hojas}": "There is no sheet called “{hoja}”. Sheets: {hojas}",
    "Se leyó {archivos}.": "Read {archivos}.",
    "No se pudo leer la versión nueva: {error}": "The new version could not be read: {error}",
    "La revisión falló: {error}": "The check failed: {error}",
    # Enviar
    "Correo": "Email",
    "Falta el servidor de correo (por ejemplo smtp.office365.com o smtp.gmail.com).":
        "The mail server is missing (for example smtp.office365.com or smtp.gmail.com).",
    "Falta la clave del correo: ponla en la variable de entorno {variable}.":
        "The email password is missing: put it in the environment variable {variable}.",
    "Falta a quién enviarle el correo.": "Say who should receive the email.",
    "Falta la dirección del canal de Teams: ponla en la variable de entorno {variable}.":
        "The Teams channel address is missing: put it in the environment variable {variable}.",
    "La dirección de Teams debe empezar por https://": "The Teams address must start with https://",
    "Falta la clave de WhatsApp: ponla en la variable de entorno {variable}.":
        "The WhatsApp key is missing: put it in the environment variable {variable}.",
    "Faltan el identificador del teléfono o el nombre de la plantilla de WhatsApp.":
        "The WhatsApp phone number ID or the template name is missing.",
    "Escribe los números de WhatsApp con el indicativo del país, por ejemplo 573001234567.":
        "Type the WhatsApp numbers with the country code, for example 573001234567.",
    "El servidor de correo no aceptó el usuario o la clave. Con verificación en dos pasos hace falta una «contraseña de "
    "aplicación», y en Microsoft 365 IT debe permitir «SMTP AUTH» para esa cuenta.":
        "The mail server did not accept the user or the password. With two-step verification you need an “app password”, and "
        "in Microsoft 365 IT must allow “SMTP AUTH” for that account.",
    "No se pudo enviar el correo: {error}": "The email could not be sent: {error}",
    "No se pudo conectar con {servicio}: {error}": "Could not connect to {servicio}: {error}",
    "{servicio} no aceptó el mensaje (código {codigo}). {detalle}": "{servicio} did not accept the message (code {codigo}). {detalle}",
    # El aviso
    "🔔 {n} aviso nuevo": "🔔 {n} new alert",
    "🔔 {n} avisos nuevos": "🔔 {n} new alerts",
    "Sin avisos nuevos": "No new alerts",
    "Ya no salta: {nombres}": "No longer going off: {nombres}",
    "también el mes pasado": "last month too",
    "Datos: {archivo}, guardado el {fecha}.": "Data: {archivo}, saved on {fecha}.",
    "Datos: {archivo}.": "Data: {archivo}.",
    "Ábrelo en el panel para ver quiénes son.": "Open the dashboard to see who they are.",
    "Abrir el panel": "Open the dashboard",
    "Mensaje de prueba": "Test message",
    "Si lees esto, los avisos ya llegan aquí.": "If you are reading this, alerts now arrive here.",
    "No trae ningún dato de tus archivos.": "It contains no data from your files.",
    "Los datos no se pudieron actualizar": "The data could not be updated",
    "No se revisaron las alertas de hoy. Revisa que el archivo esté en su carpeta y que no esté dañado o abierto.":
        "Today's alerts were not checked. Make sure the file is in its folder and is not damaged or open.",
    "Este aviso no se repite hasta que los datos vuelvan a leerse bien.":
        "This notice will not be repeated until the data can be read again.",
    # Lo que pasó
    "Hay {n} caso nuevo.": "There is {n} new case.",
    "Hay {n} casos nuevos.": "There are {n} new cases.",
    "Nada nuevo que avisar.": "Nothing new to report.",
    "No se envió nada: era una prueba.": "Nothing was sent: it was a test.",
    "Avisado por {canales}.": "Sent by {canales}.",
    "Todavía no hay a dónde enviarlo: activa el correo, Teams o WhatsApp.":
        "There is nowhere to send it yet: turn on email, Teams or WhatsApp.",
    "No se pudieron leer los datos: {error}": "The data could not be read: {error}",
    "Los datos se leyeron, pero no hay alertas que revisar: crea la primera en «🔔 Mis alertas».":
        "The data was read, but there are no alerts to check: create the first one in “🔔 My alerts”.",
    "Los datos se leyeron, pero ninguna de tus alertas aplica a este archivo: {motivo}":
        "The data was read, but none of your alerts apply to this file: {motivo}",
    "Se revisaron las alertas: nada nuevo que avisar.": "Alerts checked: nothing new to report.",
    "Se avisó por {canal}: {n} casos nuevos.": "Sent by {canal}: {n} new cases.",
    "No llegó el aviso por {canal}: {error}": "The alert by {canal} did not go through: {error}",
    "Falta guardar la clave del correo.": "The email password has not been saved yet.",
    "Faltan el servidor o la cuenta que envía el correo.": "The mail server or the sending account is missing.",
    "Falta guardar la dirección del canal de Teams.": "The Teams channel address has not been saved yet.",
    "Faltan datos de WhatsApp: el identificador del teléfono, la plantilla o los números.":
        "WhatsApp details are missing: the phone number ID, the template or the numbers.",
    "Falta guardar la clave de WhatsApp.": "The WhatsApp key has not been saved yet.",
    # La tarea de Windows
    "Lee los datos automáticos y avisa si saltó una alerta.": "Reads the automatic data and reports any alert that went off.",
    "Windows no dejó crear la tarea: {error}": "Windows did not allow creating the task: {error}",
    "Windows no dejó quitar la tarea: {error}": "Windows did not allow removing the task: {error}",
    "Windows no dejó guardar la clave: {error}": "Windows did not allow saving the password: {error}",
    # Fechas relativas
    "hace un momento": "just now",
    "hace {n} minuto": "{n} minute ago",
    "hace {n} minutos": "{n} minutes ago",
    "hoy a las {hora}": "today at {hora}",
    "ayer a las {hora}": "yesterday at {hora}",
    "el {fecha}": "on {fecha}",
    "guardado {cuando}": "saved {cuando}",
    # El menú
    "los datos automáticos": "the automatic data",
    "⏰ Se actualiza solo · archivo guardado {cuando}": "⏰ Updates itself · file saved {cuando}",
    "Sigues viendo la última lectura buena. La nueva no se pudo leer: {error}":
        "You are still seeing the last good reading. The new one could not be read: {error}",
    "🔄 Actualizar ahora": "🔄 Update now",
    "⏰ Volver a los datos automáticos": "⏰ Back to the automatic data",
    "Datos actualizados.": "Data updated.",
    "Quité los rangos que tenías filtrados para que entre lo nuevo.": "I removed the ranges you had filtered so the new data shows.",
    "No se pudieron abrir los datos automáticos: {error}": "The automatic data could not be opened: {error}",
    "Intentar otra vez": "Try again",
    "⏰ ¿El archivo cambia seguido? Que el panel lo abra solo": "⏰ Does the file change often? Let the dashboard open it on its own",
    # La pantalla: conclusión
    "Automático · que trabaje sola": "Automatic · let it work on its own",
    "El panel puede abrir los datos solo y avisarte cuando algo se sale de lo que pediste.":
        "The dashboard can open the data on its own and let you know when something falls outside what you asked for.",
    "Esta versión está en internet y no alcanza las carpetas de tu computador. Instala la app en un computador o servidor de la empresa para usarla.":
        "This version runs on the internet and cannot reach your computer's folders. Install the app on a company computer or server to use it.",
    "Estás probando con datos inventados. Para configurarla con tus archivos, entra.":
        "You are trying it with made-up data. Sign in to set it up with your files.",
    "Se configura desde el computador donde está instalada la app, abriéndola ahí mismo.":
        "It is set up from the computer where the app is installed, by opening it right there.",
    "Hoy subes el archivo a mano. Elige una carpeta y el panel se pondrá al día solo.":
        "Today you upload the file by hand. Choose a folder and the dashboard will keep itself up to date.",
    "Son tres pasos: la carpeta, a dónde llegan los avisos y a qué hora. El primero ya sirve por sí solo.":
        "It takes three steps: the folder, where the alerts go and at what time. The first one is already useful on its own.",
    "La última versión del archivo no se pudo leer: sigues viendo la anterior.":
        "The latest version of the file could not be read: you are still seeing the previous one.",
    "Todo funciona solo: el panel se actualiza y los avisos llegan por **{canales}**.":
        "Everything runs on its own: the dashboard updates itself and alerts arrive by **{canales}**.",
    "Se revisa {horario}. Solo llega lo nuevo.": "It is checked {horario}. Only what is new arrives.",
    "El panel ya abre los datos solo y se pone al día cuando el archivo cambia.":
        "The dashboard already opens the data on its own and updates when the file changes.",
    "Para que además te avise, falta {pasos}.": "For it to alert you as well, you still need to {pasos}.",
    "decir a dónde llegan los avisos": "say where the alerts go",
    "crear una alerta": "create an alert",
    "programar la hora": "schedule the time",
    "sin carpeta elegida": "no folder chosen",
    "Última lectura": "Last reading",
    "se mira cada minuto": "checked every minute",
    "Alertas que vigila": "Alerts it watches",
    "las de «🔔 Mis alertas»": "the ones in “🔔 My alerts”",
    "Avisos": "Alerts",
    "sin horario todavía": "no schedule yet",
    # Paso 1
    "De dónde salen los datos": "Where the data comes from",
    "El archivo original no se toca: solo se lee.": "The original file is never changed: it is only read.",
    "Sirve cualquier carpeta de este computador. Las de OneDrive y SharePoint también, si están sincronizadas: son las que ves en el Explorador de archivos.":
        "Any folder on this computer works. OneDrive and SharePoint ones too, if they are synced: those are the ones you see in File Explorer.",
    "Carpeta o archivo": "Folder or file",
    "En el Explorador: clic derecho en la carpeta › «Copiar como ruta», y pégala aquí.":
        "In File Explorer: right-click the folder › “Copy as path”, and paste it here.",
    "🔎 Buscar mis carpetas de OneDrive y SharePoint": "🔎 Find my OneDrive and SharePoint folders",
    "Buscando carpetas con Excel…": "Looking for folders with Excel files…",
    "p. ej. {ejemplo}": "e.g. {ejemplo}",
    "Carpetas encontradas": "Folders found",
    "Elige una…": "Choose one…",
    "No encontré carpetas de OneDrive o SharePoint con Excel en este computador. Pega la ruta arriba.":
        "I found no OneDrive or SharePoint folders with Excel files on this computer. Paste the path above.",
    "Si es una carpeta, leer": "If it is a folder, read",
    "El archivo más nuevo": "The newest file",
    "Todos los archivos, unidos en una base": "All the files, joined into one dataset",
    "El más nuevo: cuando cada día llega el archivo completo. Todos: cuando cada mes, las metas o la estructura vienen en su propio archivo.":
        "The newest: when the complete file arrives every day. All: when each month, the goals or the structure come in their own file.",
    "Encontré **{archivo}**, guardado {cuando}.": "Found **{archivo}**, saved {cuando}.",
    "Encontré **{n} archivos** para unir. El más nuevo es **{archivo}**, guardado {cuando}.":
        "Found **{n} files** to join. The newest is **{archivo}**, saved {cuando}.",
    "Quien abra este panel, también desde otro computador de la red, verá estos datos.":
        "Anyone who opens this dashboard, also from another computer on the network, will see this data.",
    "✓ Ya se abre sola": "✓ It already opens on its own",
    "Abrir siempre esta carpeta": "Always open this folder",
    "Dejar de abrirla sola": "Stop opening it automatically",
    "{n} correcciones no se pudieron repetir: el archivo nuevo ya no trae esas columnas.":
        "{n} corrections could not be repeated: the new file no longer has those columns.",
    # Paso 2
    "A dónde llegan los avisos": "Where the alerts go",
    "Elige uno o varios. De tus archivos solo sale el texto del aviso, nunca los registros.":
        "Choose one or more. Only the text of the alert leaves your files, never the records.",
    "✉️ Correo": "✉️ Email",
    "👥 Teams": "👥 Teams",
    "💬 WhatsApp": "💬 WhatsApp",
    "Guardado.": "Saved.",
    "Enviar mensaje de prueba": "Send test message",
    "Mensaje de prueba enviado. Revisa que haya llegado.": "Test message sent. Check that it arrived.",
    "Guardar clave": "Save password",
    "Clave guardada en tu usuario de Windows.": "Password saved in your Windows user.",
    "✓ Ya está guardada: escribe otra para cambiarla": "✓ Already saved: type another one to change it",
    "Queda en tu usuario de este computador (variable {variable}), no en los archivos de la app.":
        "It stays in your user on this computer (variable {variable}), not in the app's files.",
    "✓ Clave encontrada en la variable {variable}.": "✓ Password found in the variable {variable}.",
    "Pon la clave en la variable de entorno {variable} y reinicia la app.":
        "Put the password in the environment variable {variable} and restart the app.",
    "Avisar por correo": "Alert by email",
    "Para (separa varios con coma)": "To (separate several with commas)",
    "Cuenta que envía": "Sending account",
    "Servidor de correo": "Mail server",
    "Microsoft 365: smtp.office365.com. Gmail: smtp.gmail.com. Otro: pregúntalo a IT.":
        "Microsoft 365: smtp.office365.com. Gmail: smtp.gmail.com. Other: ask IT.",
    "Seguridad": "Security",
    "STARTTLS (587)": "STARTTLS (587)",
    "SSL (465)": "SSL (465)",
    "Ninguna (servidor interno)": "None (internal server)",
    "Puerto": "Port",
    "Clave de esa cuenta": "Password for that account",
    "Con verificación en dos pasos usa una «contraseña de aplicación», no la de siempre.":
        "With two-step verification use an “app password”, not the usual one.",
    "Avisar en un canal de Teams": "Alert in a Teams channel",
    "1. En Teams, en el canal: **⋯ › Flujos de trabajo**.\n2. Elige la plantilla que publica en el canal cuando se recibe un **webhook**.\n"
    "3. Copia la dirección que te da al final y pégala aquí.":
        "1. In Teams, on the channel: **⋯ › Workflows**.\n2. Choose the template that posts to the channel when a **webhook** is received.\n"
        "3. Copy the address it gives you at the end and paste it here.",
    "Dirección del canal (https://…)": "Channel address (https://…)",
    "Trátala como una clave: quien la tenga puede publicar en ese canal.":
        "Treat it like a password: anyone who has it can post to that channel.",
    "Para que llegue solo, la empresa necesita una cuenta de **WhatsApp Business** en Meta con una plantilla aprobada que tenga un único "
    "campo, por ejemplo «Aviso del panel: {{1}}». Meta cobra estos mensajes. Mientras tanto, el botón «Abrir en WhatsApp» de abajo lo deja "
    "escrito y tú eliges a quién mandarlo.":
        "To have it arrive on its own, the company needs a **WhatsApp Business** account with Meta and an approved template with a single "
        "field, for example “Dashboard alert: {{1}}”. Meta charges for these messages. Meanwhile, the “Open in WhatsApp” button below "
        "leaves it written and you choose who to send it to.",
    "Avisar por WhatsApp": "Alert by WhatsApp",
    "Números, con el indicativo del país": "Numbers, with the country code",
    "Identificador del teléfono": "Phone number ID",
    "«Phone number ID» en el panel de desarrolladores de Meta. No es el número.":
        "“Phone number ID” in Meta's developer dashboard. It is not the number.",
    "Nombre de la plantilla": "Template name",
    "Idioma de la plantilla": "Template language",
    "Clave de acceso (token)": "Access key (token)",
    "El token permanente de la app de Meta.": "The Meta app's permanent token.",
    "Idioma de los avisos": "Alert language",
    "Dirección del panel (opcional)": "Dashboard address (optional)",
    "Pone en el aviso un botón para abrirlo.": "Adds a button to the alert that opens it.",
    "Incluir nombres y cifras": "Include names and figures",
    "Apagado, el aviso solo dice cuántos casos hay, y los nombres se ven en el panel.":
        "When off, the alert only says how many cases there are, and the names are seen in the dashboard.",
    "Así llegaría": "This is how it would arrive",
    "con tus alertas y los datos de hoy": "with your alerts and today's data",
    "ejemplo con alertas sugeridas: crea las tuyas en «🔔 Mis alertas»": "example with suggested alerts: create yours in “🔔 My alerts”",
    "Con los datos de hoy no saltó ninguna alerta, así que no llegaría nada.":
        "With today's data no alert went off, so nothing would arrive.",
    "Abrir en WhatsApp": "Open in WhatsApp",
    "Lo deja escrito; tú eliges a quién y lo envías.": "It leaves it written; you choose who to send it to.",
    "🔔 Crear o cambiar mis alertas": "🔔 Create or change my alerts",
    # Paso 3
    "Cuándo se revisa": "When it is checked",
    "El panel abierto se actualiza siempre. Esto es para que revise y avise con la app cerrada.":
        "An open dashboard always updates itself. This is for checking and alerting while the app is closed.",
    "Primero elige la carpeta en el paso 1.": "Choose the folder in step 1 first.",
    "Hora": "Time",
    "Días": "Days",
    "De lunes a viernes": "Monday to Friday",
    "Todos los días": "Every day",
    "de lunes a viernes": "Monday to Friday",
    "todos los días": "every day",
    "{dias} a las {hora}": "{dias} at {hora}",
    "{dias}, cada hora desde las {hora}": "{dias}, every hour from {hora}",
    "Y seguir cada hora hasta las 7 p. m.": "And keep going every hour until 7 p.m.",
    "Solo llega lo nuevo, así que revisar más seguido no repite mensajes.":
        "Only what is new arrives, so checking more often does not repeat messages.",
    "Programar en este computador": "Schedule on this computer",
    "Cambiar el horario": "Change the schedule",
    "Quitar la revisión automática": "Remove the automatic check",
    "Listo: Windows lo hará solo, aunque la app esté cerrada.": "Done: Windows will do it on its own, even when the app is closed.",
    "Crea una tarea de Windows a tu nombre. El computador debe estar encendido y con tu sesión iniciada; si estaba apagado a esa hora, lo hace al encenderse.":
        "It creates a Windows task in your name. The computer must be on and signed in with your user; if it was off at that time, it runs when it is turned on.",
    "En este sistema prográmalo con cron. Por ejemplo, de lunes a viernes a las 7:00:":
        "On this system schedule it with cron. For example, Monday to Friday at 7:00:",
    "Revisar sin enviar": "Check without sending",
    "Dice qué avisaría ahora mismo.": "Says what it would report right now.",
    "Revisar y avisar ahora": "Check and alert now",
    "Primero activa un canal en el paso 2.": "Turn on a channel in step 2 first.",
    "Revisando los datos y tus alertas…": "Checking the data and your alerts…",
    "🕒 Lo que ha pasado": "🕒 What has happened",
    "Todavía no hay nada: aquí queda cada lectura y cada aviso.": "Nothing yet: every reading and every alert is kept here.",
    # Qué hace (cuando aquí no se puede configurar)
    "Abre los datos sola": "Opens the data on its own",
    "Eliges una carpeta, también de OneDrive o SharePoint, y el panel amanece con el último archivo.":
        "You choose a folder, OneDrive or SharePoint included, and the dashboard starts the day with the latest file.",
    "Repite tus correcciones": "Repeats your corrections",
    "Lo que arreglaste o dejaste fuera se aplica otra vez al archivo nuevo.":
        "What you fixed or left out is applied again to the new file.",
    "Avisa lo que importa": "Reports what matters",
    "Cuando salta una de tus alertas, llega por correo, Teams o WhatsApp. Cada caso, una vez al mes.":
        "When one of your alerts goes off, it arrives by email, Teams or WhatsApp. Each case, once a month.",
    # Otras pantallas
    "💾 La memoria se guarda sola en este computador: {meses} meses, {alertas} alertas y {compromisos} compromisos.":
        "💾 The memory saves itself on this computer: {meses} months, {alertas} alerts and {compromisos} commitments.",
    "No se pudo guardar la memoria en el computador: {error}": "The memory could not be saved on the computer: {error}",
    "Alerta agregada y guardada en este computador.": "Alert added and saved on this computer.",
    "⏰ Que me lleguen por correo, Teams o WhatsApp": "⏰ Have them sent by email, Teams or WhatsApp",
    "Las correcciones quedan guardadas y se repiten cuando llegue el archivo nuevo.":
        "Corrections are saved and repeated when the new file arrives.",
}
