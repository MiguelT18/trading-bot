# 1. Visión general

## Objetivo
Automatizar el trading manual que hacía Miguel en los índices **Boom y Crash** de Deriv,
que consistía en **seguir la tendencia del mercado** leyendo la estructura y la liquidez, sin
indicadores, porque ya no tiene tiempo de analizar el mercado a mano.

## Visión: Zentora
Zentora es un **gráfico de velas con un chat de IA al lado**, para que la IA ayude y guíe al
trader. El gráfico muestra solo los activos que opera el agente. Cuando el agente encuentra una
entrada, la explica en el chat **y la va dibujando en el gráfico en tiempo real** (tendencia,
zonas de liquidez, barrida, entrada, stop y take profit), como lo haría un trader con sus
herramientas de dibujo. El motor de velas será propio, en C++ (DEC-030). Es la etapa 7 del
[Plan de trabajo](08-plan-de-trabajo.md); el bot de trading de este repositorio es su base.

## Qué hace el bot
- Vigila uno o varios índices (Boom y Crash 300, 500 y 1000).
- Lee la tendencia (1H y 15m), marca las zonas de liquidez (30m, 15m y 5m) y detecta las barridas
  (manipulación) para proponer una entrada, como hacía Miguel. Detalle en [Estrategia](02-estrategia.md).
- **Modo alertas:** avisa de la señal (en pantalla y como notificación en el celular, con ntfy). **Modo automático:** abre y cierra la operación.
- Aplica reglas de riesgo prudentes y, por defecto, solo opera en **cuenta demo**.
- Opcionalmente, un **filtro de IA** puntúa cada señal y descarta las de baja calidad.

## Qué NO hace
- No garantiza ganancias.
- No opera en cuenta real salvo que se cambie la configuración a propósito.
- No necesita que pegues tu token en ningún chat: se guarda solo en tu ordenador (`.env`).

## Tecnología
- **Lenguaje:** Python 3.11 o superior. Es fácil de leer, tiene buenas librerías para datos
  e IA y funciona en Windows, Mac y Linux.
- **Conexión:** API oficial de Deriv por WebSocket.
- **IA:** LightGBM (aprendizaje automático clásico, gratuito y ligero).
- **Dónde se ejecuta:** en tu ordenador al principio. Más adelante, opcionalmente, en un servidor (VPS).

## Fases
Las fases del proyecto y su avance están en [Estado del proyecto](estado.md).

## Avisos importantes
- Boom y Crash son **índices sintéticos** generados por Deriv con un generador de números
  aleatorios. No dependen de noticias ni de oferta y demanda reales, así que cualquier
  ventaja estadística puede ser pequeña o inexistente.
- Los resultados del backtest no garantizan resultados futuros.
