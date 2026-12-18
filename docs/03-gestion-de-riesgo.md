# 3. Gestión de riesgo

Perfil elegido: **prudente**. Todos los valores se cambian en `config.yaml`.

| Regla | Valor inicial | Qué hace |
|---|---|---|
| Lote | 0,2 (el mínimo de BOOM500) | Tamaño de la operación en MT5 (DEC-025); a 1 USD por punto de precio y lote, la pérdida hasta el stop es la distancia al stop × 0,2 |
| Stop loss | Detrás del extremo de la barrida | Nivel de precio que sale del análisis ([Estrategia](02-estrategia.md)) |
| Pérdida máxima hasta el stop | 0,50 USD **(supuesto)**, con el spread incluido | Si llegar al stop costaría más, la operación no se abre |
| Take profit | Siguiente liquidez o 2R | Variantes que compara el backtest |
| Operaciones abiertas | máx. 1 en total | Nunca hay más de una operación a la vez |
| Pérdida diaria máxima | 5 USD | Al alcanzarla, el bot deja de operar hasta el día siguiente (UTC) |
| Operaciones por día | máx. 15 | Evita sobreoperar |
| Pausa por racha | 3 pérdidas seguidas → 60 min | Corta las rachas malas |
| Solo demo | Activado | Si la cuenta no es demo, no opera (cómo comprobarlo: ver [Estado](estado.md)) |

> Los stop loss y take profit son **niveles de precio** según el análisis (DEC-014, DEC-016). Lo que
> se limita en dólares es cuánto se pierde si salta el stop.

## Regla de Miguel (DEC-019, pendiente de programar)
Arriesgar como mucho el **1 % del capital al día**, repartido en 3, 4 o las operaciones necesarias.
El capital es **dinámico**: cambia según lo que recargue (por ejemplo 20 o 50 USD), así que el
límite se calcula sobre el **saldo al empezar el día** y no es fijo; una recarga a mitad del día
cuenta desde el siguiente. Todavía no está programada; el backtest usa
la tabla de arriba, cuyos 5 USD diarios solo equivalen al 1 % con 500 USD.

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

**Efecto con el lote mínimo (0,2):** el stop debe estar entre 1,173 y unos 1,96 de precio del
punto de entrada (0,50 USD de pérdida máxima menos el spread de 0,108 USD). En el backtest esto
descarta casi todas las señales por «stop demasiado lejos»; es un límite de la regla del 0,50 USD, no de
la estrategia (decisión pendiente de Miguel).

## Nota sobre los spikes
En un spike, el precio puede saltar más allá del stop loss y la operación puede cerrarse con
una pérdida mayor de la prevista hasta el stop. Con lotes **no hay tope** de pérdida igual al stake: un hueco puede perder más que lo previsto hasta el stop. El backtest lo simula
de forma conservadora (sale al precio de apertura si abre más allá del stop).

## Seguridad del token
- El token se guarda en el archivo `.env`, en tu ordenador, y está excluido de Git.
- Se crea desde la **cuenta demo**, solo con los permisos **Read** y **Trade**.
- Nunca se pega en un chat ni se comparte.
