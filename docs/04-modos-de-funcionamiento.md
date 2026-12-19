# 4. Modos de funcionamiento

> **Modo automático descartado en Boom y Crash (DEC-043)** y etapa 4 en pausa (DEC-041). En BTC vuelve como
> meta, solo si hay ventaja demostrada y primero en la testnet de Binance (DEC-049, [etapa 8](08-plan-de-trabajo.md#etapa-8--btc-en-binance)).
> Lo que sigue se conserva como diseño.

El usuario elige el modo en su perfil (`perfil.modo` en `config.yaml`, ver
[Personalización](09-personalizacion.md)) y **puede cambiarlo en cualquier momento**, también
desde el celular (DEC-027). Los dos modos operan en **MT5** (DEC-025) y, por defecto, en demo.
Se implementan en la etapa 4 del [Plan de trabajo](08-plan-de-trabajo.md).

## Modo manual (antes «alertas»)
- El agente vigila el mercado y, cuando encuentra una entrada, **avisa y espera** la decisión del
  usuario. Sin respuesta, **no opera**.
- El aviso llega como notificación push al celular con **ntfy** (DEC-008) y trae:
  - índice, dirección, precio de entrada, stop loss, take profit y lote;
  - **el porqué**, en frases cortas: tendencia en 1H y 15m, zona de liquidez, barrida o entrada
    anticipada, y la nota del filtro de IA si está activo;
  - botones **Aceptar** y **Rechazar**.
- **Más adelante (etapa 7):** el aviso abre el gráfico de Zentora, donde el agente explica la
  entrada en el chat y la va dibujando en las velas.
- **Aceptar** abre la operación tal cual; **Rechazar** la descarta. Ambas respuestas se guardan
  con la señal: sirven para comparar el criterio del usuario con el del agente.
- La señal **caduca** si el precio se aleja de la entrada o pasan unos minutos sin respuesta
  (5 min **(supuesto)**).
- **Cómo vuelve la respuesta (supuesto):** los botones de ntfy publican en un segundo tema
  privado que el agente escucha. No hace falta abrir puertos ni tener un servidor.
- Ejemplo de aviso:
  `[13:25] BOOM500 · COMPRA 5733,6 · SL 5728,1 · TP 5744,0 · 0,20 lotes`
  `Por qué: tendencia alcista fuerte en 1H y 15m; 3 velas pequeñas antes de la liquidez de 15m; nota IA 72/100`

## Modo automático
- El agente abre y cierra las operaciones solo, con el stop y el take profit del análisis, y
  **avisa** al celular de cada apertura y cierre, con el mismo «por qué».
- Aplica todas las reglas de [gestión de riesgo](03-gestion-de-riesgo.md).
- Al arrancar, revisa en MT5 si ya hay operaciones abiertas para no duplicarlas, y comprueba que la
  cuenta sea demo salvo que el perfil diga `real`.
- Si se corta la conexión, se reconecta solo.

## Cambiar de modo
- Desde el celular, con un mensaje de ntfy (`modo manual` o `modo automatico`) en el tema de
  control **(supuesto)**, o editando el perfil.
- El cambio vale para las **señales nuevas**: las operaciones abiertas siguen con su stop y su
  take profit.
- El agente confirma el cambio con un aviso.
- Pasar a cuenta **real** no se puede hacer desde el celular (ver [Personalización](09-personalizacion.md)).

## Para los dos modos
- **Conexión con MT5:** paquete `MetaTrader5` de Python, con la terminal abierta en el Windows de
  Miguel. La contraseña de MT5 vive solo en `.env` (DEC-007).
- Cada señal y cada operación se guardan en `datos/resultados/` con su porqué, el modo y la
  respuesta del usuario.
- Avisos con prioridad alta para señales y operaciones; normal para los del sistema (arranque,
  reconexión, límite diario).
- El nombre de los temas de ntfy funciona como contraseña: largo, secreto y en `.env`.

## Recomendación de uso
1. Primero, **manual** en demo durante 1-2 semanas, aceptando o rechazando según tu criterio.
2. Después, **automático en demo** durante 1-2 semanas.
3. Solo entonces, valorar dinero real.
