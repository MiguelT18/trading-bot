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
| E1.2 · Tramos por fecha | Depende de E1.1 |
| E1.3 · Simulador de MT5 | Necesita los datos de los símbolos de la terminal de MT5 de Miguel |
| E1.4 · Referencia al azar | Depende de E1.3 |
| E1.5 · Criterio de éxito escrito | Miguel lo confirma |

## En curso
| Tarea | Desde | Agente |
|---|---|---|

## En revisión
| Tarea | Resumen y commits | Cómo comprobarlo |
|---|---|---|
| E1.1 · Más historial (solo BOOM500, DEC-036) | `historico.dias_1m` pasa de 60 a 365 y se descargó BOOM500: 525.570 velas de 1m (2025-12-18 a 2026-12-18) por la API de Deriv, sin necesitar MT5. Los otros 5 índices quedan con 60 días por DEC-036. Commit: `feat(backtest): descargar 365 días de velas de 1m` | `python -m src descargar` (no baja nada nuevo), contar velas de `datos/historico/BOOM500_60.csv`, leer «Historial disponible» en docs/02-estrategia.md |

## Bloqueado
| Tarea | Motivo | Qué hace falta |
|---|---|---|

## Hecho
| Tarea | Fecha | Revisada por |
|---|---|---|

## Siguientes sprints (propuesta)
- **Sprint 2 · Estrategia de spikes:** E1.6, E1.7 y, si hace falta, E1.8. Termina con el criterio
  de paso de la etapa 1.
- Las etapas 2 a 6 se convierten en sprints al llegar a ellas.

## Resúmenes de sprints cerrados
(ninguno todavía)
