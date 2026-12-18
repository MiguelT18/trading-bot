# Tablero

Estado de las tareas del [Plan de trabajo](08-plan-de-trabajo.md). Cómo se usa: [Proceso de
trabajo](10-proceso-de-trabajo.md). Cada tarea aparece en **una sola** columna.

## Sprint activo
- **Sprint 1 · Prueba justa** (etapa 1). Objetivo: que `python -m src backtest` mida con costes de
  MT5, por tramos de fecha y contra la referencia al azar, con más historial.
- Tareas: E1.1 a E1.5, más E1.3-a y E1.4-a. **Cerrado** (ver el resumen abajo).
- **Sprint 2 · Estrategia de spikes** (etapa 1), empezado el 2026-12-18 con el visto bueno de Miguel para E1.6. Detalle en «Siguientes sprints».

## Por hacer
| Tarea | Notas |
|---|---|

## En curso
| Tarea | Desde | Agente |
|---|---|---|

## En revisión
| Tarea | Resumen y commits | Cómo comprobarlo |
|---|---|---|
| E1.6 · Criterios de descarte de Miguel como filtros | Cuatro filtros en `src/estrategia/filtros.py` (`fuerza_debil`, `lateral`, `pullback_perfecto`, `4h_en_contra`), apagados por defecto y con umbrales supuestos en `config.yaml` (`estrategia.filtros`); cada señal guarda sus medidas (fuerza de 1H, eficiencia de 15m, tendencia de 4H, eficiencia del retroceso) con velas cerradas. Se activan con `filtros_activos` o `--filtro`, y el informe lo indica. Primera mirada con un filtro cada vez (4 variantes probadas; sin tocar la reserva): ninguno es una mejora clara. Commits: `feat(estrategia): añadir a cada señal las medidas de los filtros`, `feat(estrategia): programar los cuatro filtros de descarte de Miguel`, `feat(backtest): activar los filtros de descarte desde config o --filtro`. Necesita de Miguel: confirmar los umbrales y la definición de «pullback perfecto» y «4H» (supuestos) | `python -m pytest` (125, con `tests/test_filtros.py`), `ruff check .`, `python scripts/contexto.py comprobar`, `python -m src backtest --filtro lateral` (el informe dice «Filtros de descarte activos: lateral»), leer «Filtros de descarte (E1.6)» en `docs/02-estrategia.md`. **No ejecutar `--tramo reserva`** |

## Bloqueado
| Tarea | Motivo | Qué hace falta |
|---|---|---|

## Hecho
| Tarea | Fecha | Revisada por |
|---|---|---|
| E1.5 · Criterio de éxito escrito | 2026-12-18 | Revisor (agente). pytest 111 ok, ruff ok, contexto ok. El texto de `docs/02-estrategia.md`, DEC-038 y el criterio de `docs/08-plan-de-trabajo.md` coinciden y se calculan con columnas del informe: «neto/op» y «azar/op» (más USD por operación), «supera azar %» (95 %), «ops (comprob.)» (200) y «caída máx.» (= `caida_maxima`, lote 0,2, 10 USD). Escrito antes de abrir la reserva: no existe `reserva_usada.json` y ningún commit ejecutó `--tramo reserva`. La advertencia es correcta: 49 operaciones en 73 días de validación (15m directa, 1H, 15m) en `python -m src backtest`. Observaciones sin bloqueo: el plan no repite las cifras (remite a 02), y «superar al 95 %» no dice si es mayor o igual (se leerá como ≥ 95). Solo `docs`: no se publica versión |
| E1.4-a · Reforzar pruebas del azar | 2026-12-18 | Revisor (agente). 2.ª revisión: pytest 111 ok, ruff ok, contexto ok. Mutaciones en `azar.py`: `randrange(0, hasta)`, `randrange(desde, hasta + 1000)`, `escala = 1.0` y `if True:` hacen fallar pruebas; `randrange(desde, hasta - 1)` también falla. La prueba del tramo no es tautológica (100 % en la bajada, 0 % en la subida) y sus comentarios explican «supera». El informe avisa de las series omitidas. Solo `test`: no se publica versión |
| E1.3-a · Quitar código muerto | 2026-12-18 | Revisor (agente). pytest 111 ok, ruff ok, contexto ok; `motivo_importes`, `stop_minimo_usd` y `objetivo_minimo_usd` ya no aparecen en código, pruebas, docs vigentes ni config. Solo `refactor`: no se publica versión |
| E1.4 · Referencia al azar | 2026-12-18 | Revisor (agente). pytest 108 ok, ruff ok, contexto ok; mismo nº de operaciones, distancias escaladas por precio, costes y tramo por índice; promedios por operación (correcto); cifras de los documentos (16 de 108; 90 % y 81 %; 98,5 % y 78 %) coinciden con `python -m src backtest`; no se crea reserva_usada.json. Sin sesgo que invalide: el azar conserva la dirección pero no el filtro de tendencia; las series sin operaciones se omiten; sus resultados pueden usar velas del tramo siguiente (como las reales, ya anotado en E1.2); semilla fija y «supera» estricto. Publicada la 0.25.0 |
| E1.3 · Simulador de MT5 | 2026-12-18 | Revisor (agente). pytest 104 ok, ruff ok, contexto ok; P&L por lotes, spread una vez al abrir, swap por noche con peso del día que termina (comprobado a mano) y distancia mínima 1,173 correctos; el modo por defecto no crea reserva_usada.json. El hallazgo del stop de 0,50 USD está explicado en docs 02 y 03 (decisión de Miguel). Publicada la 0.24.0 |
| E1.2 · Tramos por fecha | 2026-12-18 | Revisor (agente). pytest 100 ok, ruff ok, contexto ok; tramos 60/20/20 contiguos (fin excluido), el modo por defecto no abre la reserva (no crea reserva_usada.json), sin referencias rotas. Observación sin bloqueo: los resultados de las operaciones del último día de cada tramo pueden usar velas del siguiente; recalibrar la tendencia (DEC-024) con casos de entrenamiento antes de abrir la reserva |
| E1.1 · Más historial (solo BOOM500, DEC-036) | 2026-12-18 | Revisor (agente). pytest 93 ok, ruff ok, contexto ok; 525.570 velas, sin duplicados, ordenadas, 5 huecos de 2 a 8 min |

## Siguientes sprints (propuesta)
- **Sprint 2 · Estrategia de spikes (propuesto, sin empezar).**
  - **Objetivo:** encontrar, con una búsqueda acotada y sin tocar la reserva, 1 a 3 combinaciones que se
    puedan pasar por el criterio de la etapa 1 (DEC-038).
  - **Tareas:** E1.6 (filtros con los criterios de descarte de Miguel), E1.7 (búsqueda de unas 30
    combinaciones en entrenamiento, elección en validación y paso único por la reserva) y, si la tendencia
    falla mucho, E1.8 (revisión de discrepancias). Orden sugerido: E1.8 antes que E1.7 si Miguel aporta casos.
  - **Entregable:** tabla de resultados en [Estrategia](02-estrategia.md) y veredicto frente al criterio.
  - **Qué necesita de Miguel antes de abrir la reserva:**
    1. Recalibrar la tendencia (DEC-024) con casos de **entrenamiento**: los casos de la revisión a ciegas
       ya caen en la reserva y no sirven. Hacen falta marcas nuevas (E1.8).
    2. Decidir qué hacer con las 200 operaciones: con unas 49 por tramo de ~73 días no se llegará. Opciones:
       bajar el mínimo, ampliar la reserva con el tiempo o probar más índices (DEC-036). La regla de 200 la
       aprobó él: no se cambia sin su decisión.
    3. Confirmar los criterios de descarte (E1.6), que son suyos.
  - No se empieza hasta que Miguel lo apruebe, porque depende de sus datos y decisiones.
- Las etapas 2 a 6 se convierten en sprints al llegar a ellas.
- Las etapas 2 a 6 se convierten en sprints al llegar a ellas.

## Resúmenes de sprints cerrados
### Sprint 1 · Prueba justa (cerrado el 2026-12-18)
- **Entregado:** `python -m src backtest` mide ya con costes de MT5 (lotes, spread, swap; E1.3), por tramos
  de fecha 60/20/20 con reserva sin abrir (E1.2), con un año de velas de BOOM500 (E1.1), contra una
  referencia al azar (E1.4) y con el criterio de éxito escrito antes de mirar la reserva (E1.5, DEC-038).
  Más E1.3-a (quitar código muerto) y E1.4-a (pruebas del azar).
- **Versiones publicadas:** 0.22.0 a 0.25.0 (E1.2 la 0.23.0, E1.3 la 0.24.0, E1.4 la 0.25.0).
- **Hallazgos:** 16 de 108 combinaciones ganan en entrenamiento y validación, pero ninguna llega al 95 % del
  azar en validación (la mejor con muestra suficiente: 90 % y 81 %). Las candidatas tienen caídas máximas de
  13 a 21 USD, por encima de los 10 del criterio, y como mucho 49 operaciones en validación, lejos de 200.
  Con el tope de 2 USD (DEC-037) ya no se descartan casi todas las señales.
- **Pendientes:** recalibrar la tendencia con casos de entrenamiento antes de abrir la reserva; decidir el
  mínimo de operaciones; los resultados de las operaciones del último día de un tramo pueden usar velas del
  siguiente (observación de E1.2).
