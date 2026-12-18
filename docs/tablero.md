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
| E1.3-a · Quitar código muerto | Borrar `motivo_importes` en `src/riesgo/reglas.py` (usa `stop_minimo_usd`, ya sin config ni llamadas) |
| E1.5 · Criterio de éxito escrito | Miguel lo confirma |

## En curso
| Tarea | Desde | Agente |
|---|---|---|

## En revisión
| Tarea | Resumen y commits | Cómo comprobarlo |
|---|---|---|
| E1.4 · Referencia al azar | Nuevo `src/backtest/azar.py`: series al azar con el mismo número de operaciones, distancias de stop y objetivo y costes, en el mismo tramo; se comparan **promedios por operación** (las reglas de riesgo pueden descartar entradas al azar). El informe añade «neto/op», «azar/op» y «supera azar %» a cada combinación y a cada tramo. Sustituye a `control_azar`. Aparte, Miguel subió la pérdida máxima por operación a 2 USD (DEC-037, commit `feat(riesgo): subir la pérdida máxima por operación a 2 USD`). Commit: `feat(backtest): comparar cada combinación con entradas al azar`. Resultado: 16 de 108 ganan en entrenamiento y validación; la mejor con muestra suficiente supera al azar al 90 % y al 81 % | `python -m pytest` (108, con `tests/test_azar.py`), `ruff check .`, `python scripts/contexto.py comprobar`, `python -m src backtest` (~70 s) y leer «Referencia al azar» en `datos/resultados/informe.md`. **No ejecutar `--tramo reserva`** |

## Bloqueado
| Tarea | Motivo | Qué hace falta |
|---|---|---|

## Hecho
| Tarea | Fecha | Revisada por |
|---|---|---|
| E1.3 · Simulador de MT5 | 2026-12-18 | Revisor (agente). pytest 104 ok, ruff ok, contexto ok; P&L por lotes, spread una vez al abrir, swap por noche con peso del día que termina (comprobado a mano) y distancia mínima 1,173 correctos; el modo por defecto no crea reserva_usada.json. El hallazgo del stop de 0,50 USD está explicado en docs 02 y 03 (decisión de Miguel). Publicada la 0.24.0 |
| E1.2 · Tramos por fecha | 2026-12-18 | Revisor (agente). pytest 100 ok, ruff ok, contexto ok; tramos 60/20/20 contiguos (fin excluido), el modo por defecto no abre la reserva (no crea reserva_usada.json), sin referencias rotas. Observación sin bloqueo: los resultados de las operaciones del último día de cada tramo pueden usar velas del siguiente; recalibrar la tendencia (DEC-024) con casos de entrenamiento antes de abrir la reserva |
| E1.1 · Más historial (solo BOOM500, DEC-036) | 2026-12-18 | Revisor (agente). pytest 93 ok, ruff ok, contexto ok; 525.570 velas, sin duplicados, ordenadas, 5 huecos de 2 a 8 min |

## Siguientes sprints (propuesta)
- **Sprint 2 · Estrategia de spikes:** E1.6, E1.7 y, si hace falta, E1.8. Termina con el criterio
  de paso de la etapa 1.
- Las etapas 2 a 6 se convierten en sprints al llegar a ellas.

## Resúmenes de sprints cerrados
(ninguno todavía)
