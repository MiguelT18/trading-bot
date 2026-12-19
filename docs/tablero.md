# Tablero

Estado de las tareas del [Plan de trabajo](08-plan-de-trabajo.md). Cómo se usa: [Proceso de
trabajo](10-proceso-de-trabajo.md). Cada tarea aparece en **una sola** columna.

## Sprint activo
- **Sprint 1 · Prueba justa** (etapa 1). Objetivo: que `python -m src backtest` mida con costes de
  MT5, por tramos de fecha y contra la referencia al azar, con más historial.
- Tareas: E1.1 a E1.5, más E1.3-a y E1.4-a. **Cerrado** (ver el resumen abajo).
- **Sprint 2 · ¿Hay ventaja que medir?** (etapa 1), empezado el 2026-12-18 y replanteado el 2026-12-19 con
  el visto bueno de Miguel (DEC-039, DEC-040). Objetivo: saber si la probabilidad de spike cambia con lo que
  mira la estrategia y medir en R, con walk-forward y más datos, contra el criterio nuevo, sin tocar la
  reserva. Tareas en orden: E1.6-a (hecha), E1.9 (hecha), E1.14 (nueva, por el resultado de E1.9: mide la economía del activo sin reglas de velas), E1.10, E1.11, E1.12 (con E1.8), E1.13 y E1.7.

## Por hacer
| Tarea | Notas |
|---|---|
| E1.14 · Economía del activo | **Devuelta en la 1.ª revisión (2026-12-19). El veredicto se confirma** (ninguna variante positiva en los 6 índices, tampoco con spread y swap a 0); falta: (1) rehacer las cifras de CRASH1000 en `docs/02-estrategia.md`, `docs/estado.md` y `datos/resultados/economia.md`: el archivo ya está completo (525.558 velas, 2025-12-19 a 2026-12-19) y da 13.909 operaciones, mejor bruta +0,049 (stop 2, 30 min), mejor neta -0,032 (stop 64, 30 min), límite -0,042, 0 de 24; quitar el aviso de datos incompletos. (2) Corregir en `docs/02-estrategia.md` «con stops cortos pierde entre 0,03 y 0,35 R»: con stop 2 las medias netas van de unos -0,05 a -0,49 R. (3) Añadir pruebas que hoy faltan; sobreviven estas mutaciones de `economia.py`: `analizar` hasta el fin de la reserva, sin `invertir` en Crash, `rango_tipico(minutos, i + 1, ...)` (mira el futuro), entrada a `close`, stop con `<`, stop y tiempo en la misma vela (`<` en vez de `<=`), sin Bonferroni y spread supuesto 0 |
| E1.10 · Validación robusta | Walk-forward (4 meses / 1 / avanzar 1) sobre entrenamiento + validación, en R, bootstrap y contador de variantes. Reserva intacta |
| E1.11 · Más datos | 1 año de velas de 1m de los 6 índices, ticks para velas ambiguas y distribución real del spread de MT5 |
| E1.12 · Limpiar variantes | Quitar las que dan resultados idénticos, hacer E1.8 (recalibrar la tendencia con casos de entrenamiento; necesita marcas de Miguel) y revisar la entrada `anticipada` |
| E1.13 · Riesgo e informe | Tiempo máximo y cierre antes de 00:00 UTC como variantes; el informe calcula el criterio de DEC-039 desde `config.yaml` |
| E1.7 · Búsqueda acotada | La última del sprint: unas 30 combinaciones, 1 a 3 elegidas y un solo paso por la reserva con el criterio de DEC-039 |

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
| E1.9 · Test de ventaja del proceso | 2026-12-19 | Revisor (agente). pytest 137 ok, ruff ok, contexto ok. `observar` no mira el futuro: cada fila usa velas cerradas hasta el cierre de la vela i (estado de 15m = último con cierre <= cierre de i; barridas y spikes se actualizan antes de leer) y el objetivo es el spike de i+1; la reserva no se toca (límite en validación; no existe `reserva_usada.json`). Estadística revisada: Wilson, p con varianza conjunta, Bonferroni 0,05/14, cada tramo frente al resto de su dimensión (incluye minutos sin dato). Mutaciones en `ventaja.py` detectadas (1 fallo cada una): `bisect_right(cierres, cierre + 3600)`, `hasta + 600`, `ultimo_spike = i + 1`; restauradas. `python -m src ventaja` reproduce 420.025 minutos, 34.768 spikes, 8,28 % y ninguna fila marcada. Veredicto «no cambia» respaldado para efectos de más de ~0,3 puntos (IC de ±0,2); no descarta efectos menores ni otra definición de spike; solapamiento de velas hace los IC optimistas, lo que refuerza el «no cambia». Aviso a Miguel según la tarea. Publicada la 0.27.0 |
| E1.6-a · Probar que las medidas de los filtros no miran el futuro | 2026-12-19 | Revisor (agente). pytest 128 ok, ruff ok, contexto ok. Las tres pruebas no son tautológicas: comparan con las medidas de la última vela cerrada en el momento conocido y con un cálculo independiente del retroceso. Mutaciones en `generar` detectadas: `hora.medidas_en(conocido + 7200)` (1 fallo), `quince ... + 3600` (1), `cuatro_horas.en(conocido + 30000)` (2), retroceso hasta `indice + 1` (2) y desde `inicio_retroceso + 1` (1). Observación de proceso, sin fallo: el commit 05d4ffc (`docs(tablero)`) incluye también las pruebas y estado.md porque un commit previo fue rechazado por el hook. Solo `test`: no se publica versión |
| E1.6 · Criterios de descarte de Miguel como filtros | 2026-12-18 | Revisor (agente). pytest 125 ok, ruff ok, contexto ok. Los cuatro filtros hacen lo que dice `docs/02-estrategia.md`: límites (`fuerza_debil` y `lateral` con `<`, `pullback_perfecto` con `>=`), fuerza en sentido de compra (abs/ en contra también descarta) y `aplicar` falla con nombres desconocidos. Mutaciones en `filtros.py` (`<=`, `abs`, `>` en vez de `>=`, `!= "a_favor"`, quitar la guarda de `None`, quitar el error) hacen fallar las pruebas. Sin filtros `python -m src backtest` da las mismas cifras (16 de 108; 15m/directa/liquidez/1H supera al azar 90 % y 81 %), con `--filtro fuerza_debil` 24 de 108 y 95 % en validación; `--filtro inventado` se rechaza. No existe `reserva_usada.json`; la «primera mirada» está descrita como exploratoria (4 variantes, sin reserva) y los umbrales marcados como supuestos. Revisadas a mano las medidas (velas cerradas hasta el momento conocido; retroceso del máximo a la vela anterior a la entrada). Hueco sin bloqueo: ninguna prueba detecta que las medidas miren el futuro (3 mutaciones sobrevivieron); apuntado como E1.6-a. Publicada la 0.26.0 |
| E1.5 · Criterio de éxito escrito | 2026-12-18 | Revisor (agente). pytest 111 ok, ruff ok, contexto ok. El texto de `docs/02-estrategia.md`, DEC-038 y el criterio de `docs/08-plan-de-trabajo.md` coinciden y se calculan con columnas del informe: «neto/op» y «azar/op» (más USD por operación), «supera azar %» (95 %), «ops (comprob.)» (200) y «caída máx.» (= `caida_maxima`, lote 0,2, 10 USD). Escrito antes de abrir la reserva: no existe `reserva_usada.json` y ningún commit ejecutó `--tramo reserva`. La advertencia es correcta: 49 operaciones en 73 días de validación (15m directa, 1H, 15m) en `python -m src backtest`. Observaciones sin bloqueo: el plan no repite las cifras (remite a 02), y «superar al 95 %» no dice si es mayor o igual (se leerá como ≥ 95). Solo `docs`: no se publica versión |
| E1.4-a · Reforzar pruebas del azar | 2026-12-18 | Revisor (agente). 2.ª revisión: pytest 111 ok, ruff ok, contexto ok. Mutaciones en `azar.py`: `randrange(0, hasta)`, `randrange(desde, hasta + 1000)`, `escala = 1.0` y `if True:` hacen fallar pruebas; `randrange(desde, hasta - 1)` también falla. La prueba del tramo no es tautológica (100 % en la bajada, 0 % en la subida) y sus comentarios explican «supera». El informe avisa de las series omitidas. Solo `test`: no se publica versión |
| E1.3-a · Quitar código muerto | 2026-12-18 | Revisor (agente). pytest 111 ok, ruff ok, contexto ok; `motivo_importes`, `stop_minimo_usd` y `objetivo_minimo_usd` ya no aparecen en código, pruebas, docs vigentes ni config. Solo `refactor`: no se publica versión |
| E1.4 · Referencia al azar | 2026-12-18 | Revisor (agente). pytest 108 ok, ruff ok, contexto ok; mismo nº de operaciones, distancias escaladas por precio, costes y tramo por índice; promedios por operación (correcto); cifras de los documentos (16 de 108; 90 % y 81 %; 98,5 % y 78 %) coinciden con `python -m src backtest`; no se crea reserva_usada.json. Sin sesgo que invalide: el azar conserva la dirección pero no el filtro de tendencia; las series sin operaciones se omiten; sus resultados pueden usar velas del tramo siguiente (como las reales, ya anotado en E1.2); semilla fija y «supera» estricto. Publicada la 0.25.0 |
| E1.3 · Simulador de MT5 | 2026-12-18 | Revisor (agente). pytest 104 ok, ruff ok, contexto ok; P&L por lotes, spread una vez al abrir, swap por noche con peso del día que termina (comprobado a mano) y distancia mínima 1,173 correctos; el modo por defecto no crea reserva_usada.json. El hallazgo del stop de 0,50 USD está explicado en docs 02 y 03 (decisión de Miguel). Publicada la 0.24.0 |
| E1.2 · Tramos por fecha | 2026-12-18 | Revisor (agente). pytest 100 ok, ruff ok, contexto ok; tramos 60/20/20 contiguos (fin excluido), el modo por defecto no abre la reserva (no crea reserva_usada.json), sin referencias rotas. Observación sin bloqueo: los resultados de las operaciones del último día de cada tramo pueden usar velas del siguiente; recalibrar la tendencia (DEC-024) con casos de entrenamiento antes de abrir la reserva |
| E1.1 · Más historial (solo BOOM500, DEC-036) | 2026-12-18 | Revisor (agente). pytest 93 ok, ruff ok, contexto ok; 525.570 velas, sin duplicados, ordenadas, 5 huecos de 2 a 8 min |

## Siguientes sprints (propuesta)
- **Entregable del sprint 2:** tabla de tasas de E1.9, resultados walk-forward en R en [Estrategia](02-estrategia.md)
  y veredicto frente al criterio de DEC-039.
- **Qué necesita de Miguel:**
  1. Casos marcados en el tramo de **entrenamiento** para recalibrar la tendencia (E1.8 dentro de E1.12):
     los de la revisión a ciegas caen en la reserva y no sirven. La página nueva está lista en
     `datos/revision/revision_entrenamiento.html` (`python -m src revisar`) y espera sus marcas.
  2. Confirmar los umbrales de los filtros de descarte (E1.6), que son supuestos.
  3. Varias lecturas del spread en su terminal demo a distintas horas (E1.11).
- Si E1.9 no encuentra cambio en la probabilidad de spike, se para y decide Miguel antes de seguir.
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
