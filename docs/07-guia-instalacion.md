# 7. Guía de instalación (borrador)

> Esta guía se completará cuando el código esté listo. De momento resume los pasos previstos.

1. **Instalar Python 3.11+** desde python.org (marcar "Add Python to PATH").
2. **Crear un entorno virtual** en la carpeta del proyecto e instalar las dependencias
   (`pip install -r api/requirements.txt`).

> Los comandos `python -m zentora ...` se ejecutan dentro de la carpeta `api/` (`cd api`).
3. **Configurar** `config.yaml` (modo, índices, riesgo).
4. **Solo para el modo automático:** crear el token de API de Deriv **desde la cuenta demo**
   (permisos *Read* y *Trade*), copiar `.env.example` como `.env` y pegar el token
   **en ese archivo**, nunca en un chat.
5. **Notificaciones al celular (ntfy):** instalar la app **ntfy** (Play Store / App Store),
   suscribirse a un tema con un nombre largo y difícil de adivinar, y poner ese mismo nombre
   en `.env` (`NTFY_TOPIC`).
6. **Descargar el histórico:** `python -m zentora descargar` (no necesita token). Si Deriv corta la
   conexión, vuelve a ejecutarlo: solo pide lo que falta.
7. **Backtest:** `python -m zentora backtest`. El informe queda en `datos/resultados/`. Con
   `--ejemplo` narra operaciones de principio a fin y crea `datos/resultados/graficos.html`,
   que se abre en el navegador con doble clic.
   **Revisión a ciegas:** `python -m zentora revisar` crea `datos/revision/revision.html`. Son
   momentos al azar de BOOM500: marca la tendencia, la fuerza y la descripción en cada pestaña (se ve un caso cada vez; los
   atajos están en «Cómo se rellena»), pulsa «Descargar
   respuestas» y ejecuta `python -m zentora revisar --respuestas <ruta de respuestas.csv>`.
   Lo marcado queda en tu navegador, no en el archivo: para meterlo en el archivo y
   pasarlo, pulsa «Guardar en el archivo», elige el mismo `revision.html` y acepta reemplazarlo.
   Para ver solo tu forma de entrar: `python -m zentora backtest --entrada anticipada --ejemplo`.
8. **Modo alertas** (todavía no disponible): `python -m zentora alertas`.
