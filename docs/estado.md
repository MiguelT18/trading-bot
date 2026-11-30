# Estado del proyecto

Foto del momento actual. Se **reescribe** para reflejar la realidad, no es un historial
(para eso está el [CHANGELOG](../CHANGELOG.md)).

## Ahora
- **Fase actual:** 0, diseño, estructura y documentación.
- **Código:** el bot todavía no tiene nada funcional (paquetes vacíos en `src/`). Sí funciona el
  mecanismo de contexto para agentes (`scripts/contexto.py` y sus pruebas).
- **Siguiente paso:** empezar la fase 1 (bot de tendencia y backtest con histórico real).

## Fases

| Fase | Descripción | Estado |
|---|---|---|
| 0 | Diseño, estructura y documentación | En curso |
| 1 | Bot de tendencia + backtest con histórico real | Pendiente |
| 2 | Filtro de IA y comparación con la estrategia sola | Pendiente |
| 3 | 1-2 semanas en modo alertas | Pendiente |
| 4 | 1-2 semanas en modo automático en demo | Pendiente |
| 5 | Dinero real con importes pequeños (solo si Miguel lo decide) | Pendiente |

## Preguntas pendientes para Miguel
- ¿Qué temporalidad usabas: 1, 5 o 15 minutos?
- En Boom y en Crash, ¿operabas en las dos direcciones o solo en una?
- ¿Qué índices operabas (1000, 500, 300...)?
- ¿Apruebas el panel web (IDEA-005) para la fase 2?

## Por comprobar
- **Control de cuenta demo:** [Gestión de riesgo](03-gestion-de-riesgo.md) dice que un token demo
  empieza por `VRTC`. Es posible que ese prefijo sea del ID de cuenta y no del token (sin verificar).
  Confirmarlo en la documentación de Deriv **antes** de programar la regla.
- **OneDrive:** la carpeta del proyecto se sincroniza con la nube, también un futuro `.env`.
  Decidir cómo evitarlo antes del modo automático (afecta a DEC-007).
