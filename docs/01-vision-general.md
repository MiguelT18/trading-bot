# 1. Visión general

## Objetivo
Automatizar el trading manual que hacía Miguel en los índices **Boom y Crash** de Deriv,
que consistía en **seguir la tendencia del mercado**, porque ya no tiene tiempo de
analizar el mercado a mano.

## Qué hace el bot
- Vigila uno o varios índices (por defecto BOOM1000 y CRASH1000 **(supuesto)**).
- Detecta cuándo empieza una tendencia alcista o bajista.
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

| Fase | Descripción | Estado |
|---|---|---|
| 0 | Diseño, estructura y documentación | En curso |
| 1 | Bot de tendencia + backtest con histórico real | Pendiente |
| 2 | Filtro de IA y comparación con la estrategia sola | Pendiente |
| 3 | 1-2 semanas en modo alertas | Pendiente |
| 4 | 1-2 semanas en modo automático en demo | Pendiente |
| 5 | Dinero real con importes pequeños (solo si Miguel lo decide) | Pendiente |

## Avisos importantes
- Boom y Crash son **índices sintéticos** generados por Deriv con un generador de números
  aleatorios. No dependen de noticias ni de oferta y demanda reales, así que cualquier
  ventaja estadística puede ser pequeña o inexistente.
- Los resultados del backtest no garantizan resultados futuros.
