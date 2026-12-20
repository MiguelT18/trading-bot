# Riesgo en BOOM500 (archivado)

> **Archivado (DEC-057).**

## Condiciones de MT5 (BOOM500, 2026-12-18)
Leídas de la terminal web de la cuenta demo y guardadas en `config.yaml` (`mt5.simbolos`). El
simulador del backtest las usa (E1.3):

| Condición | Valor |
|---|---|
| Contrato | 1 USD por unidad de precio y lote |
| Lote | de 0,2 a 190, de 0,01 en 0,01 |
| Spread | flotante; el backtest usa 0,54 de precio, fijo **(supuesto)**. Se paga al abrir (se compra al ask) |
| Distancia mínima del stop y del objetivo al precio | 1,173 de precio |
| Swap | −23 % anual del valor de la posición, cada noche, sin triple. La noche cambia a las 00:00 UTC **(supuesto)** |

Las señales con el stop o el objetivo a menos de la distancia mínima se descartan.

**Swap por noche:** con lote 0,2 y precio de unos 6.480, cada noche cuesta unos 0,82 USD
(6.480 × 0,2 × 23 % / 365), casi medio R. La tarea E1.13 mide como **variante** un tiempo máximo por
operación y el cierre antes de las 00:00 UTC; no se aplica hasta que gane en el backtest.

**Spread:** el fijo de 0,54 se leyó una sola vez y ya es cerca de la mitad de lo que gana la mejor
combinación. La tarea E1.11 registra varias lecturas a distintas horas y el simulador pasará a usar esa
distribución.

**Efecto con el lote mínimo (0,2):** el stop debe estar entre 1,173 y unos 9,46 de precio del
punto de entrada (2 USD de pérdida máxima menos el spread de 0,108 USD, entre 0,2). Con el tope
anterior de 0,50 USD el máximo era 1,96 y casi todas las señales se descartaban por «stop demasiado
lejos»; Miguel lo subió a 2 USD (DEC-037).

## Nota sobre los spikes
En un spike, el precio puede saltar más allá del stop loss y la operación puede cerrarse con
una pérdida mayor de la prevista hasta el stop. Con lotes **no hay tope** de pérdida igual al stake: un hueco puede perder más que lo previsto hasta el stop. El backtest lo simula
de forma conservadora (sale al precio de apertura si abre más allá del stop).
