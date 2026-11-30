# 7. Guía de instalación (borrador)

> Esta guía se completará cuando el código esté listo. De momento resume los pasos previstos.

1. **Instalar Python 3.11+** desde python.org (marcar "Add Python to PATH").
2. **Crear un entorno virtual** en la carpeta del proyecto e instalar las dependencias
   (`pip install -r requirements.txt`).
3. **Configurar** `config/config.yaml` (modo, índices, riesgo).
4. **Solo para el modo automático:** crear el token de API de Deriv **desde la cuenta demo**
   (permisos *Read* y *Trade*), copiar `config/.env.example` como `.env` y pegar el token
   **en ese archivo**, nunca en un chat.
5. **(Opcional) Telegram:** crear un bot con @BotFather y poner sus datos en `.env`.
6. **Probar:** ejecutar el backtest, y después el bot en modo alertas.
