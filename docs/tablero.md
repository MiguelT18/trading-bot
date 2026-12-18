# Tablero

Estado de las tareas del [Plan de trabajo](08-plan-de-trabajo.md). Cómo se usa: [Proceso de
trabajo](10-proceso-de-trabajo.md). Cada tarea aparece en **una sola** columna.

## Sprint activo
- **Sprint 1 · Prueba justa** (etapa 1). Objetivo: que `python -m src backtest` mida con costes de
  MT5, por tramos de fecha y contra la referencia al azar, con más historial.
- Tareas: E1.1, E1.2, E1.3, E1.4, E1.5.

## Por hacer
| Tarea | Notas |
|---|---|
| E1.3 · Simulador de MT5 | Necesita los datos de los símbolos de la terminal de MT5 de Miguel |
| E1.4 · Referencia al azar | Depende de E1.3 |
| E1.5 · Criterio de éxito escrito | Miguel lo confirma |

## En curso
| Tarea | Desde | Agente |
|---|---|---|

## En revisión
| Tarea | Resumen y commits | Cómo comprobarlo |
|---|---|---|
| E1.2 · Tramos por fecha | Nuevo `src/backtest/tramos.py`: entrenamiento 60 % / validación 20 % / reserva 20 % con fechas fijas en `config.yaml` (`backtest.tramos`); el backtest ordena con el entrenamiento y comprueba en la validación; `--tramo reserva` la abre una sola vez y una segunda se rechaza. Sustituye `fraccion_eleccion`. Commit: `feat(backtest): partir el historial en tres tramos por fecha`. Aviso anotado: la tendencia (DEC-024) se calibró con casos que caen en la reserva | `python -m pytest` (100, con `tests/test_tramos.py`), `python -m src backtest` (entrenamiento y validación; 4 de 108 ganan en ambos), leer «Tramos por fecha» en docs/02-estrategia.md. **No ejecutar `--tramo reserva` al revisar** |

## Bloqueado
| Tarea | Motivo | Qué hace falta |
|---|---|---|

## Hecho
| Tarea | Fecha | Revisada por |
|---|---|---|
| E1.1 · Más historial (solo BOOM500, DEC-036) | 2026-12-18 | Revisor (agente). pytest 93 ok, ruff ok, contexto ok; 525.570 velas, sin duplicados, ordenadas, 5 huecos de 2 a 8 min |

## Siguientes sprints (propuesta)
- **Sprint 2 · Estrategia de spikes:** E1.6, E1.7 y, si hace falta, E1.8. Termina con el criterio
  de paso de la etapa 1.
- Las etapas 2 a 6 se convierten en sprints al llegar a ellas.

## Resúmenes de sprints cerrados
(ninguno todavía)
