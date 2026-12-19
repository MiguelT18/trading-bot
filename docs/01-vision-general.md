# 1. Visión general

## Objetivo
Automatizar el trading manual que hacía Miguel en los índices **Boom y Crash** de Deriv,
que consistía en **seguir la tendencia del mercado** leyendo la estructura y la liquidez, sin
indicadores, porque ya no tiene tiempo de analizar el mercado a mano.

## Visión: Zentora
Zentora es la app: un **gráfico de velas con un chat al lado**, donde **Nexa**, el agente de IA, ayuda y guía
al trader (DEC-047). **No predice
entradas** (DEC-041, DEC-042): explica lo que se ve, lo dibuja en el gráfico y, antes de una operación
que propone el usuario, muestra cuánto arriesga y cuánto cuesta. No opera solo (DEC-043). Diseño en
[Diseño de Zentora](11-diseno-zentora.md).

## Qué hay hecho en este repositorio
El trabajo de la etapa 1 buscó automatizar la forma de operar de Miguel y **no encontró ventaja**
([Estrategia](02-estrategia.md)). Quedan como base la descarga de velas, las medidas de tendencia, las
zonas de liquidez y las reglas de riesgo.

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
