# Estado del proyecto

Foto del momento actual. Se **reescribe** para reflejar la realidad, no es un historial
(para eso está el [CHANGELOG](../CHANGELOG.md)).

## Ahora
- **Fase actual:** 1, bot de tendencia y backtest.
- **Hecho:** `python -m src descargar` baja velas de 1 minuto y diarias por la API pública
  (`wss://api.derivws.com/trading/v1/options/ws/public`, sin token). Es incremental.
- **Datos locales:** velas de 1 minuto y diarias de BOOM300N, BOOM500 y BOOM1000; de CRASH1000
  solo las diarias; nada de CRASH300N ni CRASH500.
- **Problema abierto:** Deriv responde «The request timed out» o corta la conexión en casi todas
  las peticiones desde que se hicieron cientos seguidas (causa sin confirmar). Reintentar más tarde.
- **Estrategia definida** (DEC-015, DEC-016): estructura y liquidez, con variantes que decidirá el
  backtest. Ver [Estrategia](02-estrategia.md).
- **Siguiente paso:** programar en `src/estrategia/` los swings, la tendencia, la liquidez y las
  barridas, y en `src/backtest/` la comparación de variantes. Empezar con los datos de Boom ya
  descargados y completar los de Crash cuando Deriv responda.

## Fases

| Fase | Descripción | Estado |
|---|---|---|
| 0 | Diseño, estructura y documentación | Hecha |
| 1 | Bot de tendencia + backtest con histórico real | En curso |
| 2 | Filtro de IA y comparación con la estrategia sola | Pendiente |
| 3 | 1-2 semanas en modo alertas | Pendiente |
| 4 | 1-2 semanas en modo automático en demo | Pendiente |
| 5 | Dinero real con importes pequeños (solo si Miguel lo decide) | Pendiente |

## Preguntas pendientes para Miguel
- Capturas de operaciones antiguas con sus dibujos (opcional, IDEA-006).
- ¿Apruebas el panel web (IDEA-005) para la fase 2?

## Por comprobar
- **Control de cuenta demo:** la regla antigua (token que empieza por `VRTC`) no aparece en la
  documentación actual de Deriv. La API nueva separa los WebSocket `demo` y `real`. Diseñar la
  comprobación sobre eso **antes** del modo automático.
- **Token de Deriv expuesto:** Miguel pegó uno en el chat el 2026-11-30. Debe revocarlo y no usarlo
  (recordado el 2026-11-30; sin confirmar).
- **OneDrive:** la carpeta del proyecto se sincroniza con la nube, también un futuro `.env`.
  Decidir cómo evitarlo antes del modo automático (afecta a DEC-007).
