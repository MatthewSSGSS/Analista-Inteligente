# Informe automático por correo

`informe_programado.py` arma el informe del mes con el mismo análisis de la app y lo envía por
correo con el Excel y la presentación adjuntos. No hace falta abrir la app ni tener un servidor
propio: corre en cualquier PC con Python, y Windows lo ejecuta solo cada lunes.

## 1. Configurar

1. Copia `informe_programado.ejemplo.ini` como `informe_programado.ini` y llena:
   - `origen`: el archivo, la carpeta (toma el más reciente; sirve la carpeta de SharePoint u
     OneDrive sincronizada en el PC) o `sql` con la conexión a la base de datos.
   - `todos_los_archivos = true` (con `origen` = carpeta): lee TODOS los archivos de la carpeta
     —las ventas de cada mes, la estructura, las metas—, los reconoce y los une en una base, igual
     que al subir varios archivos en la app, y adjunta además el Excel «Cómo vamos» (el mes contra
     la meta y lo que se debería llevar hoy). Basta con ir dejando los archivos nuevos en la carpeta.
   - `memoria`: el `memoria_analista.json` que se descarga en la app («📅 Mes a mes» o
     «🔔 Mis alertas»). Con él, el correo trae lo que cambió frente al mes pasado y las alertas
     del área.
   - `idioma`: `es` (español, si no se pone nada) o `en` (inglés). Cambia el Excel, la presentación,
     el asunto y el texto del correo; los nombres y valores del archivo quedan como vienen.
   - `presentacion_estilo`: `automatico` (cambia de un informe a otro), `tecnologico`, `ejecutivo` o
     `editorial`; `presentacion_extension`: `completa` o `corta` (7 u 8 láminas).
   - `para`, `remitente` y los datos del servidor de correo.
2. Guarda la clave del correo como variable de entorno (una sola vez, en una ventana de comandos):

   ```bat
   setx ANALISTA_SMTP_CLAVE "la-clave-del-correo"
   ```

   Con Office 365 o Gmail con verificación en dos pasos, usa una *contraseña de aplicación*.

## 2. Probar sin enviar

```bat
python herramientas\informe_programado.py --config herramientas\informe_programado.ini --sin-enviar
```

Deja en la carpeta `salida` el Excel, el PowerPoint y el correo como `.eml` (se abre con Outlook
para ver cómo llegaría). Lo que pasó queda en `salida\informe_programado.log`.

Para sacar una corrida en el otro idioma sin tocar la configuración, agrega `--idioma en` (o `--idioma es`).

## 3. Programarlo cada lunes a las 7:00

```bat
schtasks /Create /SC WEEKLY /D MON /ST 07:00 /TN "Informe Datorbit" ^
  /TR "\"C:\ruta\a\python.exe\" \"C:\ruta\Analista_inteligente\herramientas\informe_programado.py\" --config \"C:\ruta\Analista_inteligente\herramientas\informe_programado.ini\""
```

Para verlo o borrarlo: Programador de tareas de Windows → «Informe Datorbit».
Con Linux o un servidor: la misma línea en `cron` (`0 7 * * 1 python …`).

## Base de datos

`origen = sql`, `url_base` con la conexión (SQLAlchemy) y `consulta` con el `SELECT`. Postgres ya
viene en los requisitos; SQL Server necesita además `pip install pyodbc` y el «ODBC Driver for SQL
Server» de Microsoft; MySQL, `pip install pymysql`.

# Avisos por correo, Teams o WhatsApp

`avisos_programados.py` lee el archivo o la carpeta de «⏰ Automático», revisa las «🔔 Mis alertas» y
avisa solo lo nuevo: cada caso, una vez al mes por canal. Todo se configura en la app
(«🗂️ Tus datos › ⏰ Automático»), que también crea la tarea de Windows. No hay que escribir ningún `.ini`.

Para probarlo a mano, sin enviar nada:

```bat
python herramientas\avisos_programados.py --sin-enviar
```

`--idioma en` cambia el idioma de esa corrida. `--carpeta` usa otra carpeta de configuración; si no se
pone, es `Analista Inteligente\automatico` en la carpeta del usuario.

## Qué pedirle a sistemas

| Canal | Qué se necesita | Dónde queda la clave |
|---|---|---|
| Correo | Una cuenta que envíe y permiso de envío por SMTP (en Microsoft 365, «SMTP autenticado» para esa cuenta). Con verificación en dos pasos, una contraseña de aplicación | `ANALISTA_SMTP_CLAVE` |
| Teams | En el canal: ··· › Flujos de trabajo › la plantilla que publica al recibir un webhook. Se copia la dirección que da al final | `ANALISTA_TEAMS_URL` |
| WhatsApp | Una cuenta de WhatsApp Business en Meta: identificador del número, clave de acceso y una plantilla aprobada con un solo campo. Meta cobra los mensajes | `ANALISTA_WHATSAPP_TOKEN` |

Las claves quedan como variables de entorno del usuario de Windows, no en los archivos de la app. Sin
WhatsApp Business, el botón «Abrir en WhatsApp» deja el mensaje escrito para enviarlo a mano.

## Qué tener en cuenta

- El computador tiene que estar encendido y con la sesión iniciada. Si estaba apagado a esa hora, la
  tarea corre al volver.
- De los archivos solo sale el texto del aviso. Con «Incluir nombres y cifras» apagado, tampoco salen
  nombres ni valores.
- En Streamlit Cloud no funciona: esa copia no puede leer las carpetas de tu computador.
