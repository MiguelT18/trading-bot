# 12. BTC en Binance (etapa 8)

> Aprobado por Miguel el 2026-12-19 (DEC-049). La predicción de entradas se reabre **solo en BTC**: Boom y
> Crash siguen cerrados (DEC-041). Tareas en el [Plan de trabajo](08-plan-de-trabajo.md#etapa-8--btc-en-binance);
> estado en el [Tablero](tablero.md).

> **Cerrada el 2026-12-19 (DEC-054):** la señal del público no se confirmó en la reserva. Ver
> [Resultado en la reserva](#resultado-en-la-reserva-e814-b-2026-12-19).

## Por qué BTC
En Boom y Crash el spike sale con probabilidad fija (E1.9) y la esperanza antes de costes ronda 0 (E1.14):
ninguna regla de velas puede tener ventaja ahí. BTC es un mercado real, con participantes que dejan liquidez
y estructura, opera 24/7 y tiene datos públicos de muchos años. Cambiar de mercado **no garantiza** ventaja:
solo hace posible que exista. Se mide antes de confiar.

## Mercado y datos
- **Contrato:** BTCUSDT perpetuo de Binance (futuros USDⓈ-M).
- **Datos:** velas de 5 minutos y tasas de funding desde 2020-01, de [data.binance.vision](https://data.binance.vision),
  público, **sin cuenta ni claves**. Se guardan en `datos/historico/BTCUSDT_300.csv` y `BTCUSDT_funding.csv`.
  Descargado el 2026-12-19: 726.523 velas (2020-01-01 a 2026-11-30) y 7.578 cobros de funding, todos a las
  00, 08 y 16 UTC. Un solo hueco: el 2021-10-28 faltan unas 80 h de velas; el laboratorio no entra si le
  falta una vela. Se usan velas de 5m (y no de 1m) para que siete años quepan en memoria con el código actual: el
  laboratorio construye 15m, 1H y 4H con ellas **(supuesto: 5m basta para resolver stop y objetivo; si
  una vela toca los dos, cuenta el stop)**.
- **Tramos por fecha** (DEC-026, fechas en `config.yaml`, sección `binance`): entrenamiento
  2020-01-01 a 2024-03-01, validación hasta 2025-07-01 y **reserva** hasta 2026-12-01 (unos 60/20/20 de
  los meses). La reserva solo se mira una vez, al final.

## Costes de Binance
- **Comisión:** 0,05 % del nominal por lado como *taker* (orden a mercado) y 0,02 % como *maker*, para
  usuarios normales (VIP 0), según la [tabla de comisiones de Binance](https://www.binance.com/support/faq/360033544231)
  consultada el 2026-12-19. El laboratorio supone órdenes a mercado en la entrada y la salida (0,10 % ida y
  vuelta), lo prudente.
- **Deslizamiento:** 0,01 % del precio por lado **(supuesto)**; el spread de BTCUSDT suele ser de un tick.
- **Funding:** cada 8 horas (00, 08 y 16 UTC) se paga o se cobra la tasa real de ese momento sobre el
  nominal: con tasa positiva, el comprador paga y el vendedor cobra. Se usan las tasas históricas reales.
- **Medida en R:** 1R = pérdida hasta el stop con la comisión y el deslizamiento de entrada y salida. El
  funding se suma al resultado, no al riesgo, y se aplica sobre el nominal de entrada **(supuesto: Binance
  usa el precio de marca de cada cobro)**. Al abrir justo en un cobro, ese no se paga; al cerrar en uno, sí.
  Código: `nexa/laboratorio/costes_binance.py`.

## Reglas de medición
Las mismas de la etapa 1 ([criterio de DEC-039](archivo/sinteticos/02-estrategia.md#criterio-de-éxito-de-la-etapa-1-dec-039)),
con los costes de Binance en lugar de los de MT5:
- Esperanza en R tras comisiones y funding, nunca solo en USD.
- Comparación contra el azar y bootstrap por días, con corrección por el número de variantes.
- Walk-forward con varias ventanas sobre entrenamiento + validación; la reserva, una vez y al final.
- Al menos 100 operaciones fuera de muestra y 30 en la reserva; caída máxima de 20R o menos y factor de
  recuperación de 1 o más.
- Cada variante probada se cuenta y se anota junto al resultado.

## Camino hasta operar sola
1. **Nexa propone, Miguel decide** (modo manual). Mientras no haya ventaja demostrada, cada propuesta se
   marca como experimento.
2. **Buscar ventaja** con el laboratorio (E8.3 y E8.4).
3. **Si hay ventaja fuera de muestra** (criterio de arriba), Nexa opera sola en la **testnet** de Binance
   durante unas semanas.
4. **Dinero real** solo si Miguel lo decide, con poco capital y un límite de pérdida diario.

Si E8.3 no encuentra nada que medir, se para y se avisa a Miguel antes de seguir.

## Reglas de E8.4 (escritas antes de mirar resultados, 2026-12-19)
Miguel aprobó buscar reglas con movimientos de 1H y 4H, donde los costes pesan menos que en 15m (E8.3).
- **Señales**, al cierre de cada vela de 1H o 4H, con las zonas y barridas de `nexa/analisis/liquidez.py` en
  los dos sentidos (mínimos y máximos reflejados):
  - **giro tras barrida** (la idea de Miguel): tras barrer mínimos, compra; tras barrer máximos, vende;
  - **continuación tras barrida** (lo que sugiere E8.3): tras barrer mínimos, vende; tras barrer máximos, compra;
  - **ruptura**: con una zona de máximos a menos de 1 rango típico por encima, compra; con una zona de mínimos a
    menos de 1 rango por debajo, vende. Si hay señales opuestas en la misma vela, no se opera.
- **Operación:** entra a la apertura siguiente, stop a 1 o 2 rangos típicos de la temporalidad, objetivo a 2R y
  salida a las 24 velas de la temporalidad si no toca ninguno (1 día en 1H, 4 días en 4H). Se resuelve con
  velas de 5m; si una toca stop y objetivo, cuenta el stop. Una operación abierta a la vez por variante.
- **Variantes:** 2 temporalidades × 3 ideas × 2 stops = **12**. Con 20 o menos, el umbral contra el azar es el
  95 %. Objetivo y tiempo máximo fijos **(supuesto)**, para no multiplicar variantes.
- **Walk-forward** sobre entrenamiento + validación: se elige la variante con mejor R neta media (al menos 20
  operaciones y media mayor que 0; si ninguna, no se opera) en los 12 meses anteriores, se prueba en los 3
  siguientes y se avanza 3 meses, desde 2021-01 hasta 2025-07 (18 ventanas). Para elegir solo cuentan
  operaciones ya cerradas. Se informa también cada variante fija en todo ese periodo.
- **Azar:** misma ventana, mismo sentido, stop, objetivo y tiempo máximo que cada operación, entrando en una vela
  al azar de la ventana; 200 series.
- **Criterio fuera de muestra** (DEC-039, umbrales de `config.yaml`): R neta total positiva, límite inferior
  del intervalo bootstrap del 90 % (por días) mayor que 0, superar al 95 % de las series al azar, al menos
  100 operaciones, caída máxima de 20R o menos y factor de recuperación de 1 o más. La reserva sigue cerrada.

## Reglas de E8.4-b: las entradas de Miguel (escritas antes de mirar resultados, 2026-12-19)
E8.4 no probó la entrada anticipada (la de Miguel, DEC-018) ni la de retroceso. Miguel aprobó probarlas.
En sentido de compra; para vender se usa el reflejo (precios cambiados de signo). Parámetros de
`config.yaml` (`estrategia`), sin ajustar para BTC **(supuesto)**.
- **Zonas y barridas** en velas de 1H o 4H; las entradas se resuelven con velas de 5m.
- **anticipada:** orden pendiente 3 velas pequeñas por encima de la zona, válida durante la vela de 1H o 4H
  siguiente; cada zona se usa una vez. Vela pequeña: mediana del cuerpo de las velas bajistas de 5m entre
  las 200 anteriores **(supuesto: en Boom se mide en 1m)**. Stop tras el mínimo de giro anterior a la zona,
  con 0,1 rangos de margen.
- **pullback:** tras una barrida, una vela de 5m cierra por encima del último máximo menor y después el
  precio retrocede el 50 % del impulso; si no ocurre en el plazo de una vela de 1H o 4H **(supuesto)**, o se
  pierde antes el extremo de la barrida, no hay operación. Stop tras ese extremo, con 0,1 rangos de margen.
- **Objetivo:** la siguiente zona contraria (`liquidez`) o el doble del stop (`2R`). Salida como mucho a las
  24 velas de 1H o 4H. Una operación abierta a la vez, también en la selección.
- En la vela de entrada cuenta el stop si lo toca y no cuenta el objetivo **(prudente)**. Comisión de orden a
  mercado en las dos puntas, aunque la orden pendiente podría pagar menos.
- **Variantes:** 2 temporalidades × 2 entradas × 2 objetivos = **8**. Con las 40 y 12 anteriores van 60: el
  umbral contra el azar es el **99 %**.
- **Walk-forward, periodo y criterio:** los de E8.4.
- **Azar:** por cada operación, 30 entradas al azar de la misma ventana, temporalidad y sentido, con las mismas
  distancias de stop y objetivo medidas en rangos típicos; 200 series que toman una de cada grupo.

## Reglas de E8.10 y E8.11: datos de Binance, macro y LightGBM (escritas antes de mirar resultados, 2026-12-19)
- **Datos que no son precio (E8.8):** métricas diarias de data.binance.vision (interés abierto, ratios de
  cuentas y posiciones de los grandes y de todos, y ratio comprador/vendedor taker), cada 5 minutos desde
  2020-09, en `datos/historico/BTCUSDT_metricas.csv`. Binance no publica el historial de liquidaciones; se usa
  como aproximación la caída brusca del interés abierto. Cada hora solo usa métricas con 5 minutos de
  antigüedad **(supuesto)**.
- **Calendario macro (E8.9):** FOMC (14:00 de Nueva York), IPC y empleo (08:30) de EE. UU., de 2020 a 2026, en
  `nexa/mercado/calendario_macro.csv`, con fechas de las páginas de la Fed y del BLS. Las dos reuniones
  extraordinarias de marzo de 2020 tienen la hora supuesta.
- **Momentos y etiqueta (E8.10 y E8.11):** cada cierre de 1H en entrenamiento y validación, desde que hay
  30 días de métricas. ¿Llega antes a +2 rangos típicos de 1H que a −2, en 24 h, desde la apertura de la vela
  siguiente? Si una vela de 5m toca los dos, no cuenta.
- **E8.10, comparaciones:** 21 (funding en 3 bandas; percentil de 30 días del cambio del interés abierto en 1H
  y 4H, del ratio de los grandes, del de cuentas y del taker, en 3 bandas cada uno; y 3 bandas de distancia a
  un dato macro, a menos de 6 h antes o después). Bootstrap por días y corrección de Bonferroni. Es una mirada
  descriptiva, como la de E8.3: no cuenta como variante de operación.
- **E8.11, modelo:** LightGBM con todas las características de E8.10 (datos de Binance, macro, rendimientos,
  fuerza, zonas, barridas, rango, hora y día), parámetros fijos sin ajustar (300 árboles, aprendizaje 0,03,
  15 hojas, 200 casos por hoja como mínimo) **(supuesto)**.
- **Walk-forward:** ventanas de prueba de 3 meses de 2022-01 a 2025-07 (14). Cada modelo se entrena con todas
  las horas anteriores cuyo resultado terminó antes de empezar la ventana.
- **Operación:** compra si la probabilidad de subir llega al umbral; vende si baja de 1 − umbral. Stop y
  objetivo a 2 rangos típicos (1R), salida a las 24 h, una operación a la vez, con comisión, deslizamiento y
  funding.
- **Variantes:** umbral 0,55 y 0,60 = **2**. Con las 60 anteriores van 62: umbral contra el azar del **99 %**.
- **Azar y criterio:** los de E8.4 (cada operación se cambia por otra del mismo sentido en una hora al azar de
  su ventana; 200 series) y DEC-039 fuera de muestra. La reserva no se toca.

## Reglas de E8.12: la señal del público en 4H (escritas antes de mirar resultados, 2026-12-19)
Último intento en BTC (DEC-052), pedido por Miguel: la señal de E8.10 como regla propia.
- **Señal:** al cierre de cada vela de 4H, si el ratio de largos y cortos de **todas las cuentas** está en el
  **20 % más bajo** de sus 30 días anteriores (percentil menor que 0,2, calculado como en E8.10, con 5 minutos
  de retraso), **compra**. No hay venta: la idea es «la mayoría está muy corta».
- **Operación:** entra a la apertura siguiente; stop y objetivo a **2 rangos típicos de 4H** (1R, simétricos
  como la medida de E8.10), salida a las 24 velas de 4H (4 días). Una operación a la vez. Velas de 5m; si una
  toca stop y objetivo, cuenta el stop. Comisión, deslizamiento y funding de siempre.
- **Variantes:** **1**. Con las 62 anteriores van 63: azar al **99 %**.
- **Periodo:** 2020-10-01 a 2025-07-01. **La reserva no se toca.** No se ajusta nada, así que no hay walk-forward.
- **Azar:** por cada operación, otra compra en un cierre de 4H al azar de la misma ventana de 3 meses, con el
  mismo stop, objetivo y tiempo; 200 series. Así la subida de BTC no cuenta como ventaja.
- **Criterio:** las seis condiciones de DEC-039 (R neta total positiva, límite inferior del bootstrap del 90 %
  mayor que 0, 99 % contra el azar, 100 operaciones, caída de 20R o menos y factor de recuperación de 1 o más).
- **Qué significa el resultado:** **si falla alguna condición, se cierra BTC** (DEC-052). Si pasa todas, **no
  demuestra rentabilidad**: la señal se descubrió en estos mismos datos; decidiría Miguel cómo confirmarla.

## Reglas de E8.13: ¿es la señal algo más que seguir la subida? (escritas antes de ejecutar, 2026-12-19)
La revisión de E8.12 vio que el 77 % de las horas con señal vienen de una subida de 24 h (45 % sin señal). Esta
prueba (DEC-053) solo puede descartar la señal; no cambia la regla ni prueba otra.
- **Subida de 24 h:** al cierre de la vela, el precio está por encima de la apertura de la vela de 1H de 23 h
  antes (`ret_24h > 0` de E8.10; reproduce el 77 % y el 45 %).
- **Señal:** la de E8.12 tal cual, con sus 484 operaciones, también las que no vienen de una subida.
- **Base:** por cada operación de la señal, una compra en un cierre de 4H al azar **con subida de 24 h** de la
  misma ventana de 3 meses (incluye los cierres que además tienen señal). Mismo stop, objetivo, tiempo máximo,
  costes y funding. **1.000 series**, semilla 1.
- **Periodo:** 2020-10-01 a 2025-07-01. **La reserva no se abre.**
- **Aprueba solo si cumple las tres:** (a) la R neta media de la señal supera al menos al **95 %** de las 1.000
  series; (b) su R neta media tras costes es positiva (en E8.12 ya se vio: +0,098); (c) la R neta media de la
  señal menos la media de las series es mayor que 0.
- **Si no aprueba:** se cierra BTC como vía de ganar dinero y la reserva queda sin abrir.
- **Si aprueba:** se escribe el criterio de confirmación de la reserva y se espera la autorización expresa de
  Miguel para abrirla.

## Resultados

### Medición base (E8.3, 2026-12-19)
`python -m nexa btc` (código en `nexa/laboratorio/btc.py`; tablas completas en `datos/resultados/btc.md`, unos
4 minutos). Solo entrenamiento y validación: velas del 2020-01-01 al 2025-06-30, con BTC de 7.189 a 107.087
USDT. **Variantes contadas:** 40 en la economía (lado × 5 stops × 4 tiempos) y una sola definición del
movimiento (K = 2, 8 h) con 17 comparaciones. Nada se ajustó a los resultados.

**1. Economía del activo.** Una entrada cada 4 h, en compra y en venta, sin mirar velas, con stop a 2, 4, 8, 16
o 32 rangos típicos de 5m y salida a 1 h, 4 h, 1 día o 3 días (11.991 operaciones por variante).

| | Esperanza bruta > 0 (límite inferior) | Mejor R bruta | Mejor R neta | Neta positiva |
|---|---|---|---|---|
| Compra | 9 de 20 | +0,284 (stop 4, 3 días) | +0,088 (stop 16, 3 días; límite −0,008) | 1 de 20: stop 32, 3 días, +0,061 R (límite +0,001) |
| Venta | 0 de 20 | −0,002 (stop 32, 1 h) | −0,023 | 0 de 20 |

- La esperanza bruta de la compra es la **subida de BTC en esos años** (multiplicó su precio por 15), no una
  regla: mantener comprado ganaba y vender perdía. La única variante neta positiva es justo la que más se
  parece a «comprar y mantener» y apenas supera el límite (+0,001). Nada asegura que esa subida se repita.
- Los costes pesan más cuanto más corto es el stop: con 2 rangos de 5m (un 0,4 % del precio) se comen unos
  0,26 R por operación; con 32 rangos, unos 0,03 R. El funding resta algo más a la compra a 3 días.

**2. Liquidez, estructura y movimiento.** Al cierre de cada vela de 15m (180.892 momentos con resultado), ¿llega
el precio antes a +2 rangos típicos de 15m que a −2, en 8 h? La tasa general es **50,15 %**. Cada tramo se
compara con el resto, con bootstrap por días y corrección de Bonferroni (17 comparaciones: p < 0,0029).

| Tramo que cambia | Sube primero | Resto | p |
|---|---|---|---|
| Zona de máximos a menos de 1 rango por encima | 51,57 % | 49,74 % | 0,0001 |
| Zona de máximos a 3-10 rangos | 48,25 % | 50,61 % | 0,0002 |
| Zona de máximos a más de 10 rangos (2.014 momentos) | 43,89 % | 50,22 % | 0,0010 |
| Barrida de mínimos hace 0-15 min | 48,33 % | 50,25 % | 0,0002 |
| Barrida de mínimos hace 15-60 min | 48,79 % | 50,36 % | 0,0011 |

La tendencia de 1H (fuerza F, DEC-024) apunta en el sentido esperado (51,0 % con 1H alcista, 49,1 % con bajista)
pero no llega al umbral (p = 0,09 y 0,07). Las zonas de mínimos y las barridas de máximos no cambian nada.

**Veredicto:**
- **A diferencia de Boom y Crash, en BTC sí hay algo que medir:** la liquidez cambia la probabilidad del
  movimiento de forma que el azar no explica.
- **Pero el efecto es pequeño, de 2 a 6 puntos, y a esta escala no cubre los costes:** con un recorrido de 2
  rangos de 15m, la comisión y el deslizamiento son el 19 % del recorrido, y para ganar con objetivo igual al
  stop hay que acertar más del 59,3 %. Ningún tramo llega (el mejor, vender lejos de las zonas de máximos,
  acierta un 56,1 % con solo 2.014 momentos).
- **Va en contra de la idea de giro:** tras barrer mínimos, el precio tiende a **seguir bajando**, no a girar,
  y cerca de una zona de máximos tiende a **romperla hacia arriba**. Se parece más a continuación que a
  reversión **(inferencia)**.
- **Lo que implica para E8.4 (inferencia, sin comprobar):** los costes pesan menos cuanto mayor es el
  movimiento, así que las reglas tendrían que buscar recorridos de 1H o 4H y no de 15m, y probar la
  continuación tras barrida además del giro. Antes de seguir, decide Miguel.
- **Limitaciones:** una sola definición de movimiento (K = 2, 8 h), sin probar otras; los tramos de una
  misma dimensión no son independientes; las velas de 5m no dicen qué se tocó antes dentro de una vela
  (esos casos y los que no llegan a ningún lado, un 6 % entre los dos, quedan fuera).

### Reglas en 1H y 4H (E8.4, 2026-12-19)
`python -m nexa btc-reglas` (código en `nexa/laboratorio/btc_reglas.py`; tablas en `datos/resultados/btc_reglas.md`,
menos de 1 minuto). Las 12 variantes y el walk-forward son los [escritos antes](#reglas-de-e84-escritas-antes-de-mirar-resultados-2026-12-19);
no se cambió nada tras ver los resultados. Fuera de muestra: 2021-01-01 a 2025-07-01, 18 ventanas de 3 meses.

**Selección walk-forward** (lo que cuenta): 314 operaciones, 39,2 % de aciertos, R bruta media +0,011 y **R neta
media −0,046 (total −14,5R)**. Límite inferior del bootstrap −0,162, supera solo al 35 % de las series al azar,
caída máxima de 57,5R y factor de recuperación −0,25. Cumple únicamente el mínimo de operaciones. En 7 de las 18
ventanas ninguna variante tenía media positiva en los 12 meses anteriores y no se operó; la variante elegida
cambia a menudo y lo que gana en unos trimestres lo devuelve en otros.

**Cada variante fija** en todo el periodo (12 miradas a los mismos datos):

| Variante | Operaciones | R neta media | R neta total | Límite 90 % | Supera azar |
|---|---|---|---|---|---|
| Mejor: 4H continuación, stop 2 | 467 | +0,042 | +19,7 | −0,051 | 79 % |
| 1H ruptura, stop 2 | 2252 | −0,074 | −165,7 | −0,112 | 84 % |
| 4H giro, stop 2 | 483 | −0,056 | −27,2 | −0,146 | 41 % |
| Peor: 1H ruptura, stop 1 | 4332 | −0,162 | −702,8 | −0,192 | 71 % |

Solo una de las 12 termina en positivo (4H continuación con stop 2), sin distinguirse del azar ni de 0 y con una
caída de 48,7R. El giro tras barrida, la idea de Miguel, pierde en las 4 variantes también antes de costes
(R bruta de −0,013 a −0,052). Ese «giro» entra a la apertura tras la barrida (como la `directa` de Boom): no es la
entrada anticipada ni la de retroceso de Miguel, que se prueban [abajo](#las-entradas-de-miguel-anticipada-y-pullback-e84-b-2026-12-19). Lo que mejor sale es la continuación en 4H, coherente con E8.3, pero no lo bastante.
- **Costes:** en 1H con stop de 1 rango se comen unos 0,17R por operación; con stop de 2 rangos en 4H, unos 0,05R.
  Pasar a 1H y 4H los reduce, pero la ventaja bruta que queda es de +0,01 a +0,10R.

**Veredicto: ninguna regla de liquidez cumple el criterio de DEC-039 fuera de muestra en BTC**, ni la selección
walk-forward ni ninguna variante fija. Según el plan, se para y decide Miguel antes de seguir (E8.5 en adelante). La
reserva sigue sin abrir.
- **Limitaciones:** objetivo (2R) y tiempo máximo (24 velas) fijos; zonas y barridas con los parámetros de
  BOOM500 de `config.yaml` (`estrategia`), sin calibrar para BTC **(supuesto)**; una operación a la vez.
- **Umbral corregido (revisión de E8.4):** con las 40 variantes de la economía van 52, así que el azar se compara al **99 %** y no al 95 % escrito arriba. No cambia el veredicto.

### Las entradas de Miguel: anticipada y pullback (E8.4-b, 2026-12-19)
`python -m nexa btc-entradas` (código en `nexa/laboratorio/btc_entradas.py`; tablas en
`datos/resultados/btc_entradas.md`, alrededor de 1 minuto). Reglas [escritas antes](#reglas-de-e84-b-las-entradas-de-miguel-escritas-antes-de-mirar-resultados-2026-12-19);
no se cambió nada tras ver los resultados. Mismo periodo fuera de muestra que E8.4.

| Variante | Operaciones | R bruta media | R neta media | R neta total | Supera azar |
|---|---|---|---|---|---|
| **Selección walk-forward** | 86 | −0,305 | −0,479 | −41,2 | 4 % |
| 1H anticipada, liquidez | 2557 | −0,022 | −0,124 | −316,6 | 35 % |
| 1H anticipada, 2R | 2378 | −0,037 | −0,137 | −325,7 | 12 % |
| 1H pullback, liquidez | 556 | −0,155 | −0,326 | −181,2 | 2 % |
| 1H pullback, 2R | 561 | −0,077 | −0,268 | −150,1 | 7 % |
| 4H anticipada, liquidez | 686 | −0,111 | −0,164 | −112,7 | 7 % |
| 4H anticipada, 2R | 669 | −0,059 | −0,118 | −79,2 | 15 % |
| 4H pullback, liquidez | 353 | −0,151 | −0,270 | −95,5 | 16 % |
| 4H pullback, 2R | 366 | −0,136 | −0,255 | −93,2 | 8 % |

**Veredicto: ni la entrada anticipada ni la de retroceso cumplen el criterio en BTC.** Las 8 variantes pierden
antes y después de costes y ninguna mejora de forma distinguible a entrar al azar con el mismo stop y objetivo
(el umbral es el 99 %). El walk-forward solo encontró algo que elegir en 3 de 18 ventanas, y perdió en las 3.
La reserva sigue sin abrir.
- **Limitaciones:** parámetros de BOOM500 sin ajustar a BTC; la vela pequeña se mide en 5m y no en 1m; no se
  usa el filtro de tendencia; las zonas son de 1H y 4H, no de 30m o 15m como en Boom **(supuesto)**.

### Datos de Binance y calendario macro (E8.10, 2026-12-19)
`python -m nexa btc-datos` (código en `nexa/laboratorio/btc_datos.py`; tablas en `datos/resultados/btc_datos.md`,
menos de 1 minuto). Reglas [escritas antes](#reglas-de-e810-y-e811-datos-de-binance-macro-y-lightgbm-escritas-antes-de-mirar-resultados-2026-12-19).
41.488 horas del 2020-10-01 al 2025-06-30 (37.811 con resultado); «sube primero» en el 50,99 %. Con los costes,
hace falta acertar más del **54,5 %** (o menos del 45,5 % para vender).

| Tramo | Horas con resultado | Sube primero | Resto | p | ¿Cambia? |
|---|---|---|---|---|---|
| Largos/cortos de todas las cuentas, 20 % más bajo | 8.915 | **57,51 %** | 48,98 % | < 0,0001 | Sí |
| Largos/cortos de todas las cuentas, 20 % más alto | 10.179 | **46,76 %** | 52,54 % | 0,0004 | Sí |
| Funding negativo | 4.593 | 54,87 % | 50,45 % | 0,022 | No (Bonferroni) |
| Dato macro en las próximas 6 h | 840 | 57,14 % | 50,85 % | 0,061 | No |

Las otras 17 comparaciones (interés abierto en 1 h y 4 h, ratio de los grandes, volumen comprador/vendedor y el
resto de bandas) se quedan a menos de 2,5 puntos y ninguna es significativa.
- **Lectura:** cuando el público está más corto de lo normal en los últimos 30 días, BTC tiende a subir, y al
  revés: el ratio de cuentas funciona **a la contra**. Es el primer efecto en BTC que supera lo que piden los costes
  (57,5 % frente a 54,5 %), pero es una mirada descriptiva sobre entrenamiento y validación juntos, no una regla
  probada fuera de muestra.
- **Limitaciones:** Binance deja vacíos los ratios de cuentas grandes durante 2022 (y el taker hasta septiembre);
  esas horas no entran en esas comparaciones. No hay historial de liquidaciones.

### LightGBM con todos los datos (E8.11, 2026-12-19)
`python -m nexa btc-ia` (código en `nexa/laboratorio/btc_ia.py`; tablas en `datos/resultados/btc_ia.md`, alrededor
de 1,5 minutos). Reglas [escritas antes](#reglas-de-e810-y-e811-datos-de-binance-macro-y-lightgbm-escritas-antes-de-mirar-resultados-2026-12-19);
no se cambió nada tras ver los resultados. 14 ventanas de 3 meses, de 2022-01 a 2025-07.

| Variante | Operaciones | Aciertos | R bruta media | R neta media | R neta total | Caída | Supera azar |
|---|---|---|---|---|---|---|---|
| Umbral 0,55 | 3.889 | 51,7 % | +0,046 | −0,070 | −273,2 | 288,8R | 98 % |
| Umbral 0,60 | 2.627 | 51,7 % | +0,051 | −0,063 | −166,8 | 182,5R | 96 % |

**Veredicto: el modelo no cumple el criterio.** Acierta el sentido en el 51,9 % de las horas (la clase
mayoritaria daría el 50,9 %) y gana un poco antes de costes, mejor que el azar en el 96 a 98 % de las series,
pero por debajo del 99 % que toca con 62 variantes. Comisión, deslizamiento y funding cuestan unos 0,116R por
operación y se comen esa ventaja: las dos variantes pierden tras costes. La reserva sigue sin abrir.
- **Lo que más usa el modelo:** la distancia a los datos macro (11 % y 9 %), el tamaño del rango, el ratio de
  cuentas y el de los grandes, la fuerza de 4H y el funding. El interés abierto y el volumen taker casi no cuentan.
- **Limitaciones:** parámetros del modelo fijos, sin ajustar; stop y objetivo iguales (1R) y a 2 rangos de 1H, con
  lo que los costes pesan mucho; una operación a la vez.

### La señal del público en 4H (E8.12, 2026-12-19)
`python -m nexa btc-publico` (código en `nexa/laboratorio/btc_publico.py`; tablas en `datos/resultados/btc_publico.md`).
Regla [escrita antes](#reglas-de-e812-la-señal-del-público-en-4h-escritas-antes-de-mirar-resultados-2026-12-19); no se cambió.

484 operaciones del 2020-10 al 2025-06, 58,1 % de aciertos, R bruta media +0,166 y **R neta media +0,098 (total
+47,5R)**. Límite inferior del bootstrap +0,031, supera al 100 % de las 200 series al azar, caída máxima 13,8R y
factor de recuperación 3,43. Por año: 2020 +7,5R, 2021 +8,1R, 2022 −5,2R, 2023 +19,0R, 2024 +17,3R, 2025 +0,8R.

**Veredicto: cumple las seis condiciones de DEC-039 en entrenamiento y validación. Es la primera prueba del
proyecto que lo hace, y todavía no demuestra rentabilidad:** la señal se descubrió en estos mismos datos (E8.10),
así que este resultado era en buena parte esperable. La reserva sigue sin abrir.

**Comprobaciones posteriores** (hechas tras ver el resultado; no cambian la regla ni eligen otra):
- La señal calculada por separado desde las métricas coincide (2.429 de 2.429 velas; 2 de más por los huecos) y
  da la misma R neta.
- Decidiendo con el dato de 1, 4, 12 y 24 h antes, la R neta es +0,112, +0,082, +0,013 y +0,030: el efecto se
  apaga con la antigüedad del dato, sin indicio de que mire el futuro.
- Desplazando la señal en el tiempo (1.000 veces, conservando sus rachas), la original supera al 99,7 %.
- Con bootstrap por meses y por trimestres, el límite al 90 % sigue en positivo (+0,025 y +0,014; corregido en la revisión, antes decía +0,044 y +0,033, que eran el límite al 80 %) y al 99 %
  queda algo bajo cero (−0,003 y −0,027).
- **Puntos débiles:** 23 de 56 meses no terminan en positivo; 2022 pierde y 2025 apenas gana; solo compra, en
  años en que BTC subió (el azar lo descuenta, pero no cubre una caída larga distinta de la de 2022).

**Revisión de E8.12 (2026-12-19).** Aprobada. Un cálculo aparte desde los archivos, sin usar el código del
laboratorio, da las mismas 484 operaciones, +47,52R y 13,84R de caída. No cambia la regla ni el veredicto.
- **La marca de tiempo de las métricas no adelanta datos:** el cambio del ratio con marca T se mueve junto con
  el precio de los 5 minutos anteriores a T (correlación de 0,25 a 0,46 según el año) y no con los posteriores
  (alrededor de 0 o algo negativa). Con 5 minutos de retraso hay margen **(inferencia: no se encontró
  documentación de Binance sobre los archivos)**.
- **Azar:** con 20.000 series la supera al azar al 99,95 %; contando además las 21 comparaciones de E8.10 (84
  miradas, Bonferroni p < 0,0006) pasa por muy poco. Ningún cálculo de estos corrige que la señal se eligiera
  con los mismos datos.
- **Se parece a seguir la tendencia (riesgo):** el 77 % de las horas con señal vienen de una subida de 24 h
  (45 % sin señal) y el 86 % de una de 72 h (43 %). El azar de la misma ventana de 3 meses no descarta que lo
  que funcione sea comprar tras subidas, y no el ratio en sí.
- **Concentración:** quitando cualquier año sigue en positivo (de +0,076 a +0,137 R por operación), pero los 8
  mejores meses de 56 suman más que el total.
- **Costes:** con un deslizamiento del 0,05 % y una comisión del 0,07 % por lado queda en +0,046 R; con 0,10 % y
  0,05 %, en +0,022 R.
- **La reserva tiene poca fuerza para confirmarla (aproximación):** DEC-039 pide en ella solo resultado neto
  positivo y 30 operaciones. Con unas 150 operaciones esperadas, una señal sin ventaja saldría en positivo
  cerca de una vez de cada tres, según cómo se mueva BTC. Conviene que Miguel fije qué cuenta como confirmada
  **antes** de abrirla.

### Control de tendencia de la señal del público (E8.13, 2026-12-19)
`python -m nexa btc-tendencia` (código en `nexa/laboratorio/btc_tendencia.py`; tabla en
`datos/resultados/btc_tendencia.md`). Reglas [escritas antes](#reglas-de-e813-es-la-señal-algo-más-que-seguir-la-subida-escritas-antes-de-ejecutar-2026-12-19)
(DEC-053); se ejecutó una vez, sin cambios.

| Operaciones | R neta señal | R neta base (tras subidas) | Diferencia | 95 % de la base | Series superadas |
|---|---|---|---|---|---|
| 484 | +0,098 | −0,061 | +0,159 | +0,008 | 100 % de 1.000 |

**Veredicto: aprueba las tres condiciones.** Comprar tras una subida de 24 h, sin la señal, pierde; la señal no es
solo seguir esa subida. Sigue siendo con los datos en los que se descubrió, y no se probó con otras definiciones
de tendencia (por ejemplo 72 h): no demuestra rentabilidad.

**Revisión de E8.13 (2026-12-19).** Aprobada. Un cálculo aparte desde los archivos, sin usar el código del
laboratorio, da las mismas 484 operaciones, +0,0982 R y una base de −0,061 R (calculada sin azar: −0,0614 R).
Comprobaciones posteriores, que no cambian la regla ni el criterio:
- **El solapamiento de la base no la favorece:** con compras al azar también de una en una, la base da −0,062 R y
  su 95 % baja a −0,017 R; la prueba escrita es la más exigente de las dos.
- **No depende de las operaciones sin subida:** las 412 que sí vienen de una subida dan +0,081 R y superan al
  99,7 % de la base; las 72 restantes, +0,197 R. Los cierres con subida y sin señal dan −0,093 R.
- **Fuerza de la prueba de la reserva:** con 150 operaciones aprueba cerca del 68 % si el efecto es el medido,
  28 % si es la mitad y 5 % si no existe **(aproximación por remuestreo)**. Lo medido suele ser optimista, y si BTC
  cae en ese periodo, exigir R neta mayor que 0 es más difícil.
- **Antes de autorizar la reserva:** todavía no hay comando que la evalúe; hay que escribirlo y revisarlo antes de
  mirarla. Conviene dejar fijado que repite E8.13 (semilla 1, ventanas de 3 meses desde 2025-07-01), que empieza
  sin operación abierta, que el percentil usa los 30 días anteriores aunque sean de validación, que solo entran
  operaciones que caben enteras antes del 2026-12-01 y que su registro de «ya mirada» es propio de BTC (el
  `reserva_usada.json` actual es el de Boom).

## Criterio de confirmación en la reserva de BTC (propuesto, escrito antes de abrirla)
**La reserva no se abre sin la autorización expresa de Miguel**, que puede cambiar este criterio antes de darla;
después, no. Se mira **una sola vez**, del 2025-07-01 al 2026-12-01, con la regla de E8.12 sin cambios. La señal
queda confirmada solo si cumple **todo**:
1. Al menos 30 operaciones.
2. R neta media tras costes mayor que 0.
3. Supera al menos al **95 %** de 1.000 series de compras al azar tras subidas de 24 h (como E8.13).
4. Caída máxima de 20R o menos.

**Si falla cualquiera, se cierra BTC como vía de ganar dinero.** Si cumple todas, el paso siguiente es seguirla en
papel con datos en vivo, no operar. **Fuerza de la prueba (aproximación):** con unas 150 operaciones, si el efecto
real fuera como el medido, aprobaría unas 6 de cada 10 veces; si no hubiera efecto frente a la base, 1 de cada 20.
Es decir, puede descartar una señal que sí funcione.

### Detalles de ejecución (E8.14, escritos antes de abrirla; no cambian el criterio)
- **Comando:** `python -m nexa btc-reserva` hace un **ensayo** con entrenamiento y validación, sin tocar la
  reserva. Solo `python -m nexa btc-reserva --abrir-reserva`, **con la autorización expresa de Miguel**, la mira.
- Regla de E8.12 y base de E8.13, con **semilla 1**, 1.000 series y ventanas de 3 meses desde 2025-07-01.
- Se empieza sin operación abierta. El percentil usa los 30 días anteriores, también los de antes de la reserva.
  Solo entran operaciones que caben enteras antes del 2026-12-01.
- **Una sola vez:** antes de calcular comprueba que los datos llegan al final; el resultado se guarda en
  `datos/resultados/reserva_btc_usada.json` antes de mostrarse, y con ese archivo el comando se niega a
  repetirlo. `reserva_usada.json` es el de Boom y no interviene.
- **Datos completos** (revisión de E8.14): antes de calcular comprueba, solo con las fechas, que no haya huecos
  de más de 1 h en velas, 12 h en el ratio de cuentas (también en los 30 días anteriores) y 9 h en funding. Los
  límites salen de los datos ya usados (fuera de dos anomalías de 2021, los mayores fueron 5 min, 10,5 h y 8 h).
  Si no se cumplen, no abre y no gasta la reserva; decide Miguel.
- **Al abrirla**, anotar el resultado en este documento en el mismo momento: la marca está fuera de Git.

## Resultado en la reserva (E8.14-b, 2026-12-19)
Miguel autorizó abrirla una sola vez. Se ejecutó `python -m nexa btc-reserva --abrir-reserva` con el código
revisado en la 0.38.0 y el criterio sin cambios. Periodo: del 2025-07-01 al 2026-12-01.

| Operaciones | R neta media | R neta total | Caída | Base (tras subidas) | Series superadas |
|---|---|---|---|---|---|
| 126 | +0,0234 | +2,9 | 10,1R | −0,0498 | 81,2 % de 1.000 |

- Cumple: al menos 30 operaciones (126).
- Cumple: R neta media mayor que 0 (+0,023).
- **No cumple:** superar al menos al 95 % de las series (81,2 %).
- Cumple: caída máxima de 20R o menos (10,1R).

**Veredicto: NO confirmada. Se cierra BTC como vía de ganar dinero.** La media quedó en positivo, pero es la
cuarta parte de la medida en los datos usados (+0,098R) y no se distingue lo suficiente de comprar al azar tras
subidas. No se prueban más reglas ni se vuelve a mirar la reserva. La copia del resultado está en
`datos/resultados/reserva_btc_usada.json` (fuera de Git).

## Reglas de E8.15: el índice de miedo y codicia (escritas antes de mirar resultados, 2026-12-20)
Una sola prueba, pedida por Miguel (DEC-055), para descartar o no. Sin variantes.
- **Datos:** [Fear & Greed Index de alternative.me](https://alternative.me/crypto/fear-and-greed-index/), diario
  desde 2018-02 (su uso pide citar la fuente), y las velas de 5m y el funding de BTCUSDT perpetuo que ya hay.
- **Hora de publicación:** cada valor lleva la marca de las 00:00 UTC de su día y la API anuncia la siguiente
  actualización a las 00:00. Se usa desde la **01:00** de ese día **(supuesto: una hora de margen)**. No se puede
  comprobar que la fuente no haya recalculado valores antiguos.
- **Regla:** a la 01:00, **comprar** si el valor es **20 o menos** y **vender** si es **80 o más**. Entra a la
  apertura de la vela de 5m de la 01:00.
- **Operación:** stop y objetivo a **1 ATR diario** (media del rango verdadero de los 14 días cerrados
  anteriores) **(supuesto)**; como mucho **24 días** **(supuesto, las 24 velas de las pruebas anteriores)**; una
  abierta a la vez. Si una vela toca stop y objetivo, cuenta el stop. Comisión, deslizamiento y funding de E8.12.
- **Base:** por cada operación, una entrada a la 01:00 de un día al azar de la misma ventana de 3 meses, con el
  mismo sentido y la misma dirección de las 24 h anteriores (el día anterior subió o no), con su propio ATR.
  **1.000 series**, semilla 1.
- **Descubrimiento:** 2020-01-15 a 2025-07-01. Las velas de futuros que hay empiezan en 2020-01, así que
  **2018 y 2019 quedan fuera**.
- **Confirmación:** 2025-07-01 a 2026-12-01, **una sola vez** y solo si el descubrimiento aprueba. **No es una
  reserva virgen:** ya se abrió para la señal del público (E8.14-b).
- **Criterio, todo a la vez y en los dos periodos:** superar al menos al **95 %** de las series, R neta media
  mayor que 0, al menos **30 operaciones** y caída máxima de **20R** o menos.
- **Si falla:** el sentimiento solo se usa como contexto en Zentora, no para entradas. **Si aprueba:** se propone
  una prueba con sentimiento de noticias o X y se pregunta a Miguel antes de pagar ninguna fuente.

## Resultado de E8.15: miedo y codicia (2026-12-20)
`python -m nexa descargar-miedo` (3.241 días, de 2018-02-01 a 2026-12-20; faltan 3 días en 2018 y 1 en 2024) y
`python -m nexa btc-miedo`. Reglas [escritas antes](#reglas-de-e815-el-índice-de-miedo-y-codicia-escritas-antes-de-mirar-resultados-2026-12-20);
no se cambió nada tras ver los resultados.

| Descubrimiento (2020-01 a 2025-06) | Operaciones (compras) | R neta media | R neta total | Caída | Base | Series superadas |
|---|---|---|---|---|---|---|
| Miedo y codicia | 132 (62) | −0,1025 | −13,5 | 25,0R | −0,2467 | 96,6 % |

- Cumple: superar al 95 % de las series y tener al menos 30 operaciones.
- **No cumple:** R neta media mayor que 0 (−0,10) ni caída de 20R o menos (25,0R).

**Veredicto: no aprueba. El sentimiento solo se usa como contexto en Zentora, no para entradas.** La regla pierde
dinero; que supere al azar solo dice que pierde menos que entrar en días parecidos. La confirmación (2025-07 a
2026-11) **no se miró**. No se probaron variantes ni se busca otra fuente de sentimiento.
