# 12. BTC en Binance (etapa 8)

> Aprobado por Miguel el 2026-12-19 (DEC-049). La predicción de entradas se reabre **solo en BTC**: Boom y
> Crash siguen cerrados (DEC-041). Tareas en el [Plan de trabajo](08-plan-de-trabajo.md#etapa-8--btc-en-binance);
> estado en el [Tablero](tablero.md).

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
Las mismas de la etapa 1 ([criterio de DEC-039](02-estrategia.md#criterio-de-éxito-de-la-etapa-1-dec-039)),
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

## Resultados
Se anotan aquí al terminar cada tarea.
