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
| E1.4-a · Reforzar pruebas del azar | Devuelta por el revisor: falta probar el límite inferior del tramo. Mutación `randrange(0, hasta)` (ignorar `desde`) no hace fallar ninguna prueba (7 pasan); `test_las_entradas_al_azar_caen_dentro_del_tramo` con tramo (600, 1000) sigue dando media > 0 porque la mitad de las entradas caen en la subida. Cambiar los datos para que cualquier entrada fuera de `desde` pierda (p. ej. un tramo en la mitad del mercado donde lo anterior a `desde` sea siempre pérdida y lo posterior siempre ganancia, con el tramo pedido en la parte ganadora y la media comparada con un umbral que una mezcla no alcance, o comprobar que todas las entradas ganan). El resto (escalado, límite superior, series omitidas, aviso del informe, docs) está bien: las mutaciones `escala = 1.0`, `hasta + 1000` y `if True` sí fallan |

## En curso
| Tarea | Desde | Agente |
|---|---|---|

## En revisión
| Tarea | Resumen y commits | Cómo comprobarlo |
|---|---|---|

## Bloqueado
| Tarea | Motivo | Qué hace falta |
|---|---|---|

## Hecho
| Tarea | Fecha | Revisada por |
|---|---|---|
| E1.3-a · Quitar código muerto | 2026-12-18 | Revisor (agente). pytest 111 ok, ruff ok, contexto ok; `motivo_importes`, `stop_minimo_usd` y `objetivo_minimo_usd` ya no aparecen en código, pruebas, docs vigentes ni config. Solo `refactor`: no se publica versión |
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
