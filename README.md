# LIA AI — Discord + Gemini

Asistente de Discord en Python con Gemini, memoria global, memoria privada por usuario y configuración de respuesta por canal.

## Preparación

1. Crea una aplicación en https://discord.com/developers/applications y añade un bot.
2. En **Bot**, activa **Message Content Intent**.
3. En **OAuth2 > URL Generator**, selecciona `bot` y `applications.commands`. Concede permisos para ver canales, enviar mensajes, leer historial y usar comandos slash.
4. Obtén una clave en https://aistudio.google.com/apikey.
5. Configura `DISCORD_TOKEN` y `GEMINI_API_KEY` como variables privadas en tu alojamiento. No las subas al repositorio.

## Comandos de Discord

- Menciona a LIA o usa `!lia pregunta` — respuesta por mención.
- `/lia` — hablar con LIA.
- `/lia_canal` — configura un canal (requiere Gestionar servidor):
  - **Siempre**: responde a cada mensaje del canal.
  - **Solo mención**: solo responde cuando la mencionan.
  - **Desactivada**: no responde en ese canal.
- `/lia_canales` — muestra la configuración de canales (administradores).
- `/recordar`, `/memoria`, `/olvidar` — memoria global compartida.
- `/recordar_privado`, `/memoria_privada`, `/olvidar_privado` — memoria personal, solo disponible por mensaje directo con LIA.
- `!ayuda` — ayuda rápida.

Por defecto, los canales sin configurar funcionan en modo **Solo mención**. Los comandos de configuración requieren el permiso **Gestionar servidor**.

## Memoria y privacidad

La memoria global se comparte entre los usuarios de esta instancia. No guardes contraseñas, tokens ni información sensible ahí.

La memoria privada se guarda asociada al ID de Discord de cada usuario y solo se carga en conversaciones por DM con ese mismo usuario. No se carga en canales del servidor. Aun así, no guardes contraseñas, datos financieros ni información extremadamente sensible.

El historial reciente se separa por canal. SQLite necesita almacenamiento persistente en el alojamiento; si el host borra el disco al reiniciar, se perderán recuerdos y ajustes de canales.

## Personalidad

LIA habla en español de España, con un tono cercano y natural. No revela espontáneamente detalles técnicos internos ni secretos. Si alguien pregunta directamente si es una IA, debe responder con honestidad y no fingir ser una persona real.

## Hosting

GitHub almacena el código. FadeHost u otro servicio ejecuta el proceso del bot. Configura el despliegue para que instale `requirements.txt` y ejecute `python main.py`.
