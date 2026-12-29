# LIA AI — Discord + Gemini

Asistente de Discord en Python con Gemini, memoria global explícita y contexto reciente por canal.

## Preparación

1. Crea una aplicación en https://discord.com/developers/applications y añade un bot.
2. En **Bot**, activa **Message Content Intent**.
3. En **OAuth2 > URL Generator**, selecciona `bot` y `applications.commands`. Concede permisos para ver canales, enviar mensajes, leer historial y usar comandos slash.
4. Obtén una clave en https://aistudio.google.com/apikey.
5. Instala Python 3.10 o superior.

## Ejecutar en Windows

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
py main.py
```

Rellena `DISCORD_TOKEN` y `GEMINI_API_KEY` en .env. No publiques ese archivo.

## Comandos

- Menciona a LIA para conversar.
- `!lia pregunta` — conversar con prefijo.
- `/lia` — conversar mediante slash command.
- `/recordar` — añade memoria global (requiere Gestionar servidor).
- `/memoria` — consulta memoria global.
- `/olvidar numero` — elimina memoria (requiere Gestionar servidor).
- `!ayuda` — ayuda.

## Memoria y privacidad

Los recuerdos guardados con `/recordar` son compartidos por toda la instancia del bot. El historial conversacional reciente se separa por canal. No guardes contraseñas, tokens ni datos sensibles en la memoria global.

SQLite requiere almacenamiento persistente. Si el host borra el disco al reiniciar, los recuerdos desaparecerán. Para despliegue estable, migraremos a PostgreSQL.

## Hosting

GitHub guarda el código, pero no mantiene procesos de bots activos. GitHub Actions tampoco es un alojamiento permanente para una conexión Discord Gateway. Se necesita un servicio de ejecución externo y almacenamiento persistente.
