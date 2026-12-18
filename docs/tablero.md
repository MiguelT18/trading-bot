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
| E1.5 · Criterio de éxito escrito | Miguel lo confirma |

## En curso
| Tarea | Desde | Agente |
|---|---|---|

## En revisión
| Tarea | Resumen y commits | Cómo comprobarlo |
|---|---|---|
| E1.3-a · Quitar código muerto | Se borra `motivo_importes` de `src/riesgo/reglas.py` (usaba `stop_minimo_usd`, que ya no existe en la configuración y nadie llamaba). Commit: `refactor(riesgo): quitar los importes mínimos de Deriv sin uso` | `grep -rn motivo_importes src tests` sin resultados; `python -m pytest` (111), `ruff check .`, `python scripts/contexto.py comprobar` |
| E1.4-a · Reforzar pruebas del azar | Tres pruebas nuevas en `tests/test_azar.py`: las entradas al azar caen dentro del tramo, las distancias se escalan por el precio de entrada y las series sin operaciones se omiten. Comprobé que fallan si se rompe el escalado o el límite del tramo (mutaciones a mano). El informe avisa de que se omiten series y de que el azar no repite el filtro de tendencia. Commit: `test(backtest): probar el tramo y el escalado de la referencia al azar` | `python -m pytest tests/test_azar.py` (7), cambiar `escala` a 1.0 o `randrange(desde, hasta)` en `src/backtest/azar.py` y ver que fallan (restaurar después) |

## Bloqueado
| Tarea | Motivo | Qué hace falta |
|---|---|---|

## Hecho
| Tarea | Fecha | Revisada por |
|---|---|---|
| E1.4 · Referencia al azar | 2026-12-18 | Revisor (agente). pytest 108 ok, ruff ok, contexto ok; mismo nº de operaciones, distancias escaladas por precio, costes y tramo por índice; promedios por operación (correcto); cifras de los documentos (16 de 108; 90 % y 81 %; 98,5 % y 78 %) coinciden con `python -m src backtest`; no se crea reserva_usada.json. Sin sesgo que invalide: el azar conserva la dirección pero no el filtro de tendencia; las series sin operaciones se omiten; sus resultados pueden usar velas del tramo siguiente (como las reales, ya anotado en E1.2); semilla fija y «supera» estricto. Publicada la 0.25.0 |
| E1.3 · Simulador de MT5 | 2026-12-18 | Revisor (agente). pytest 104 ok, ruff ok, contexto ok; P&L por lotes, spread una vez al abrir, swap por noche con peso del día que termina (comprobado a mano) y distancia mínima 1,173 correctos; el modo por defecto no crea reserva_usada.json. El hallazgo del stop de 0,50 USD está explicado en docs 02 y 03 (decisión de Miguel). Publicada la 0.24.0 |
| E1.2 · Tramos por fecha | 2026-12-18 | Revisor (agente). pytest 100 ok, ruff ok, contexto ok; tramos 60/20/20 contiguos (fin excluido), el modo por defecto no abre la reserva (no crea reserva_usada.json), sin referencias rotas. Observación sin bloqueo: los resultados de las operaciones del último día de cada tramo pueden usar velas del siguiente; recalibrar la tendencia (DEC-024) con casos de entrenamiento antes de abrir la reserva |
| E1.1 · Más historial (solo BOOM500, DEC-036) | 2026-12-18 | Revisor (agente). pytest 93 ok, ruff ok, contexto ok; 525.570 velas, sin duplicados, ordenadas, 5 huecos de 2 a 8 min |

## Siguientes sprints (propuesta)
- **Sprint 2 · Estrategia de spikes:** E1.6, E1.7 y, si hace falta, E1.8. Termina con el criterio
  de paso de la etapa 1.
- Las etapas 2 a 6 se convierten en sprints al llegar a ellas.

## Resúmenes de sprints cerrados
(ninguno todavía)
