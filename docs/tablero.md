# Tablero

Estado de las tareas del [Plan de trabajo](08-plan-de-trabajo.md). Cómo se usa: [Proceso de
trabajo](10-proceso-de-trabajo.md). Cada tarea aparece en **una sola** columna.

## Sprint activo
- **Sprint 1 · Prueba justa** (etapa 1). Objetivo: que `python -m src backtest` mida con costes de
  MT5, por tramos de fecha y contra la referencia al azar, con más historial.
- Tareas: E1.1 a E1.5, más E1.3-a y E1.4-a. **Cerrado** (ver el resumen abajo).
- **Sprint 2 · ¿Hay ventaja que medir?** (etapa 1), del 2026-12-18 al 2026-12-19. **Cerrado sin ventaja:**
  E1.6-a, E1.9 y E1.14 hechas; E1.7 y E1.10 a E1.13 canceladas (DEC-041).
- **Sprint 3 · Diseño de Zentora** (etapa 7). Objetivo: un diseño del gráfico y la guía al trader que
  Miguel apruebe. Tareas: E7.1, E7.2, E7.2-a y E7.3-a (hechas)
  y E7.3-b (mejoras de la revisión).
- **Sprint 4 · ¿Hay algo que medir en BTC?** (etapa 8, DEC-049), desde el 2026-12-19. Objetivo: datos de
  BTCUSDT perpetuo de Binance, costes de Binance y una medición base (esperanza bruta y neta, y si la
  liquidez y la estructura cambian la probabilidad del movimiento). Tareas: E8.1, E8.2 y E8.3 (hechas) y E8.3-a
  (mejoras de la revisión).
- **Sprint 5 · Reglas de BTC en 1H y 4H** (etapa 8), desde el 2026-12-19. Objetivo: saber si alguna regla de
  liquidez cumple el criterio de DEC-039 fuera de muestra, con la reserva cerrada. Tareas: E8.4.

## Por hacer
| Tarea | Notas |
|---|---|
| E7.3-b · Cerrar los huecos de la revisión de E7.3-a | Ninguno bloquea. (1) Con el stop justo en el límite (6000 → 5990,54, lote 0,2) avisa «Pasa del máximo por operación (2.00 USD)» y a la vez da 0,2 como lote permitido (error de coma flotante). (2) Con números descomunales (`entrada=1e308&lote=190`) la API responde 200 con `Infinity`, que no es JSON válido; debe ser 400. (3) Pruebas que faltan: divisor del swap (365; hoy el redondeo lo oculta), aviso de compra en Crash, stop igual a la entrada sin objetivo, objetivo igual a la entrada, infinito, tope de lote máximo y que la API pase objetivo, lote y saldo. (4) `zentora/src/proxy.ts` no tiene prueba automática. (5) En ventas la ficha suma el spread a la distancia; documentar en [Riesgo](03-gestion-de-riesgo.md) que es una estimación prudente **(supuesto)** |
| E8.3-a · Cerrar los huecos de la revisión de E8.1 a E8.3 | Ninguno bloquea. (1) En [BTC en Binance](12-btc-binance.md#resultados), la «mejor R neta» de la venta es −0,028 (stop 32, 1 h), no −0,023 (esa cifra es de la compra con stop 32 y 4 h). (2) Pruebas que faltan en `btc.py` (mutaciones que sobreviven): leer las zonas de mínimos o las barridas (de mínimos y de máximos) de la vela de 15m siguiente, quitar el límite `desde` de `observar`, que el rango típico de `simular` incluya la vela de entrada, sumar un cobro de funding más allá del cierre y mirar una vela más del horizonte del movimiento. La prueba «no mira el futuro» compara solo los 5 primeros campos y deja fuera `barrida_arriba`. (3) `simular` solo busca huecos en las velas de la operación, no en las 50 del rango típico, y `agrupar` deja velas de 15m y 1H incompletas junto al hueco del 2021-10-28 (efecto mínimo). (4) Una operación que cierra justo en el fin de validación (2025-07-01 00:00) cuenta el cobro de funding de ese instante, que cae en el límite de la reserva (efecto despreciable) |

## En curso
| Tarea | Desde | Agente |
|---|---|---|

## En revisión
| Tarea | Resumen y commits | Cómo comprobarlo |
|---|---|---|
| E8.4 · Reglas de BTC en 1H y 4H con walk-forward | Reglas fijadas antes de simular en c3a18af. 42f8ab6: `nexa/laboratorio/btc_reglas.py` y `python -m nexa btc-reglas`: 12 variantes (1H y 4H × giro, continuación y ruptura × stop de 1 o 2 rangos, objetivo 2R, 24 velas, una operación a la vez), resueltas con velas de 5m y costes de Binance; selección walk-forward (elige con 12 meses, prueba 3, 18 ventanas de 2021-01 a 2025-07, solo operaciones ya cerradas); azar con misma ventana, sentido y stop; criterio de DEC-039 leído de `config.yaml`. Resultado: **no cumple** (selección −14,5R en 314 operaciones, supera al 35 % del azar; mejor fija 4H continuación stop 2, +19,7R, límite −0,051, 79 %) | `python -m pytest`, `ruff check .`, `python scripts/contexto.py comprobar`. `python -m nexa btc-reglas` (menos de 1 min) reproduce las cifras de [BTC en Binance](12-btc-binance.md#reglas-en-1h-y-4h-e84-2026-12-19). Comprobar que las reglas coinciden con las escritas en c3a18af, que no se toca la reserva (desde 2025-07-01), que las señales solo usan lo cerrado y que la elección no usa operaciones abiertas al empezar la prueba |

## Bloqueado
| Tarea | Motivo | Qué hace falta |
|---|---|---|

## Hecho
| Tarea | Fecha | Revisada por |
|---|---|---|
| E8.1 a E8.3 · Datos, costes y medición base de BTC en Binance (DEC-049) | 2026-12-19 | Revisor (agente). pytest 206 ok, ruff ok, contexto ok. `python -m nexa btc` reproduce `datos/resultados/btc.md` idéntico y las cifras de [BTC en Binance](12-btc-binance.md#resultados) coinciden (11.991 operaciones por variante; 9 de 20 compras con bruta > 0; 1 de 40 neta positiva, +0,061 R con límite +0,001; 180.892 momentos, 50,15 %, 59,3 %, las cinco filas marcadas con p < 0,05/17), salvo la mejor R neta de la venta (E8.3-a). La frase de la deriva está respaldada: quitando a los precios la subida media de BTC, ninguna variante tiene bruta distinguible de 0 y compra y venta quedan casi simétricas. La reserva no se toca: `ejecutar` corta en el fin de validación (2025-07-01), `simular` exige que la operación entera y sus cobros caigan antes y `observar` que el horizonte también. `observar` no mira el futuro: con datos reales de BTC, alterar todas las velas posteriores a dos cortes no cambia ninguna descripción (tendencia, zonas, barridas, coste) de los ~50.000 momentos anteriores. Costes a mano correctos: comisión por lado sobre los dos nominales, deslizamiento en contra en compra y venta, con tasa positiva paga el comprador (media histórica positiva, el 86 % de los cobros), cobros en (apertura, cierre]. 15 mutaciones en `btc.py`: 8 detectadas, 7 sobreviven (E8.3-a, sin bloqueo: el código es correcto). `descargar` con los datos ya bajados no pide ningún archivo. Publicada la 0.32.0 |
| E7.3-a · Líneas de la operación y ficha de riesgo | 2026-12-19 | Revisor (agente). pytest 173 ok, ruff ok, contexto ok, `npm run build` y `typecheck` ok. Cuentas a mano con `config.yaml` correctas (pérdida, ganancia, swap, lote máximo sin violaciones en 100.000 casos); entradas inválidas dan 400 y ningún caso dio 500. 28 mutaciones en `ficha.py` y `api.py`: 21 detectadas, 7 sobreviven (E7.3-b). Frontend revisado leyendo el código (no probado en navegador por el revisor): no deja fichas desfasadas ni de otro índice, quita sus escuchas y el texto no promete predicción. Publicada la 0.31.0 |
| E7.2-a · Cerrar los huecos de la revisión de E7.2 | 2026-12-19 | Revisor (agente). Con los dos servicios arrancados, un `Host` ajeno da 403 por Next.js en la página, `/api/opciones` y `/api/ficha`, y `localhost` y `127.0.0.1` dan 200; las pruebas detectan que la API escuche en `0.0.0.0`; guía y rutas corregidas. Publicada la 0.31.0 |
| Carpetas con los nombres Nexa y Zentora (DEC-047, DEC-048) | 2026-12-19 | Revisor (agente). pytest 157 ok, ruff ok, contexto ok, `npm run build` y `typecheck` ok. Sin referencias rotas a las rutas o nombres antiguos en código, scripts, hooks, config ni documentación viva (queda `src/...` en una idea, ya en E7.2-a); 141 enlaces correctos; `RAIZ` apunta a la raíz; `python -m nexa --help` y `versiones.py` leen `nexa/`; `.env`, `datos/`, `node_modules` y `.next` ignorados. Los dos servicios arrancados: solo `127.0.0.1`, opciones y velas por `/api` y la página responden 200. Publicada la 0.30.0 |
| E7.2 · Gráfico en el navegador y nueva organización del repositorio (DEC-046) | 2026-12-19 | Revisor (agente). pytest 157 ok (las mismas 157 pruebas que antes de reorganizar), ruff ok, contexto ok, `npm run build` y `typecheck` ok. Enlaces de la documentación correctos; `RAIZ` apunta a la raíz; `python -m nexa` funciona desde `api/`. Con los dos servicios arrancados: solo escuchan en `127.0.0.1`, rutas ajenas 404, `Host` ajeno 403 en la API, velas en vivo por `/api`. 12 mutaciones en `servidor/`: 10 detectadas, 2 sobreviven (apuntadas en E7.2-a, sin bloqueo). Publicada la 0.29.0 |
| E7.1 · Diseño de Zentora | 2026-12-19 | Miguel (eligió navegador y pidió construirlo) |
| E1.14 · Economía del activo | 2026-12-19 | Revisor (agente). 2.ª revisión: pytest 151 ok, ruff ok, contexto ok. Las 8 mutaciones de `economia.py` hacen fallar alguna prueba (restauradas). Las seis filas de la tabla de [Estrategia](02-estrategia.md#economía-del-activo-e114-2026-12-19) coinciden con `economia.ejecutar` sobre los 6 índices (CRASH1000: 525.558 velas, 13.909 operaciones) y la frase de los stops cortos es correcta. Repetido sin spread ni swap: ninguna variante positiva. La reserva no se toca. Observación sin bloqueo: E1.14 no tiene fila en el Plan de trabajo. Publicada la 0.28.0 |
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
