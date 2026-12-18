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
| E1.4 · Referencia al azar | Depende de E1.3 |
| E1.5 · Criterio de éxito escrito | Miguel lo confirma |

## En curso
| Tarea | Desde | Agente |
|---|---|---|

## En revisión
| Tarea | Resumen y commits | Cómo comprobarlo |
|---|---|---|
| E1.3 · Simulador de MT5 | El simulador pasa de multiplicadores a lotes con la especificación de BOOM500 (`mt5.simbolos`): spread al abrir, swap por noche (00:00 UTC, supuesto), distancia mínima de 1,173 al stop y al objetivo, y validación del lote. `riesgo.lote` (0,2) sustituye a `stake`; se quitan `mercado` y los importes mínimos de Deriv. Docs: 02, 03 y estado. Commits: `feat(riesgo): exigir la distancia mínima de MT5 al stop y al objetivo`, `feat(backtest): simular por lotes con los costes de MT5`. Hallazgo: con lote 0,2 y 0,50 USD de pérdida máxima, 1.471 de 1.641 señales se descartan por stop lejos; 2 de 108 combinaciones ganan en entrenamiento y validación y ninguna supera al azar (28,5 % y 26,5 %). Se dejó la regla de 0,50 USD como está: es decisión de Miguel | `python -m pytest` (104), `ruff check .`, `python scripts/contexto.py comprobar`, `python -m src backtest` (informe con lote 0,2, 100 s), leer `tests/test_simulador.py`. **No ejecutar `--tramo reserva`** |

## Bloqueado
| Tarea | Motivo | Qué hace falta |
|---|---|---|

## Hecho
| Tarea | Fecha | Revisada por |
|---|---|---|
| E1.2 · Tramos por fecha | 2026-12-18 | Revisor (agente). pytest 100 ok, ruff ok, contexto ok; tramos 60/20/20 contiguos (fin excluido), el modo por defecto no abre la reserva (no crea reserva_usada.json), sin referencias rotas. Observación sin bloqueo: los resultados de las operaciones del último día de cada tramo pueden usar velas del siguiente; recalibrar la tendencia (DEC-024) con casos de entrenamiento antes de abrir la reserva |
| E1.1 · Más historial (solo BOOM500, DEC-036) | 2026-12-18 | Revisor (agente). pytest 93 ok, ruff ok, contexto ok; 525.570 velas, sin duplicados, ordenadas, 5 huecos de 2 a 8 min |

## Siguientes sprints (propuesta)
- **Sprint 2 · Estrategia de spikes:** E1.6, E1.7 y, si hace falta, E1.8. Termina con el criterio
  de paso de la etapa 1.
- Las etapas 2 a 6 se convierten en sprints al llegar a ellas.

## Resúmenes de sprints cerrados
(ninguno todavía)
