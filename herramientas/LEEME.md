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
schtasks /Create /SC WEEKLY /D MON /ST 07:00 /TN "Informe ClearSift" ^
  /TR "\"C:\ruta\a\python.exe\" \"C:\ruta\Analista_inteligente\herramientas\informe_programado.py\" --config \"C:\ruta\Analista_inteligente\herramientas\informe_programado.ini\""
```

Para verlo o borrarlo: Programador de tareas de Windows → «Informe ClearSift».
Con Linux o un servidor: la misma línea en `cron` (`0 7 * * 1 python …`).

## Base de datos

`origen = sql`, `url_base` con la conexión (SQLAlchemy) y `consulta` con el `SELECT`. Postgres ya
viene en los requisitos; SQL Server necesita además `pip install pyodbc` y el «ODBC Driver for SQL
Server» de Microsoft; MySQL, `pip install pymysql`.
