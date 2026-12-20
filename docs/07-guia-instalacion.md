# 7. Guía de instalación (borrador)

> Esta guía se completará cuando el código esté listo. De momento resume los pasos previstos.

1. **Instalar Python 3.11+** desde python.org (marcar "Add Python to PATH").
2. **Crear un entorno virtual** en la carpeta del proyecto e instalar las dependencias
   (`pip install -r requirements.txt`).

> **Para ver la app Zentora** instala [Node.js](https://nodejs.org) 20.9 o superior. Después, `python -m nexa servir` en
> una terminal y, en otra, `cd zentora`, `npm install` (la primera vez) y `npm run dev`. Se abre en http://127.0.0.1:3000.
3. **Configurar** `config.yaml` (mercados y riesgo).
4. **Notificaciones al celular (ntfy):** instalar la app **ntfy** (Play Store / App Store),
   suscribirse a un tema con un nombre largo y difícil de adivinar, y poner ese mismo nombre
   en `.env` (`NTFY_TOPIC`).
5. **Descargar el histórico:** `python -m nexa descargar` (velas de los mercados de `config.yaml`, sin token). Si
   Deriv corta la conexión, vuelve a ejecutarlo: solo pide lo que falta.
6. **Backtest:** antes define `backtest.tramos` y `backtest.saldo_inicial` en `config.yaml`; después, `python -m nexa backtest`. El informe queda
   en `datos/resultados/`. Solo admite mercados que cotizan en USD.
7. **Automático (cuentas de práctica, [reglas](15-automatico.md)):** pon las claves de la testnet de Binance en `.env`
   y, para IBKR, abre IB Gateway con el usuario de papel (API activada, puerto 4002) y pon `automatico.ibkr.activo: true`.
   `python -m nexa saldo` comprueba la conexión.
   - Contado: entra en https://testnet.binance.vision con tu usuario de GitHub y genera la clave (HMAC).
   - Futuros: en https://testnet.binancefuture.com (sección «API Key») o en demo.binance.com, gestión de API. Las
     páginas de Binance no coinciden **(supuesto)**; la clave buena es la que `saldo` acepta.
   - Para que opere: `python -m nexa vigilar`. Para detenerlo y cerrar todo: `python -m nexa parar`.
