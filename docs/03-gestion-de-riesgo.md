# 3. Gestión de riesgo

Perfil elegido: **prudente**. Todos los valores se cambian en `config.yaml`.

| Regla | Valor inicial | Qué hace |
|---|---|---|
| Lote | 0,2 (el mínimo de BOOM500) | Tamaño de la operación en MT5 (DEC-025); a 1 USD por punto de precio y lote, la pérdida hasta el stop es la distancia al stop × 0,2 |
| Stop loss | Detrás del extremo de la barrida | Nivel de precio que sale del análisis ([Estrategia](02-estrategia.md)) |
| Pérdida máxima hasta el stop | 2 USD (DEC-037), con el spread incluido | Si llegar al stop costaría más, la operación no se abre |
| Take profit | Siguiente liquidez o 2R | Variantes que compara el backtest |
| Operaciones abiertas | máx. 1 en total | Nunca hay más de una operación a la vez |
| Caída máxima aceptable | 20R (40 USD con stop de 2 USD) | Límite del criterio de éxito de la etapa 1 (DEC-039), medido fuera de muestra. 1R = pérdida hasta el stop con spread. Sustituye a los 10 USD de DEC-038 |
| Pérdida diaria máxima | 5 USD | Al alcanzarla, el bot deja de operar hasta el día siguiente (UTC) |
| Operaciones por día | máx. 15 | Evita sobreoperar |
| Pausa por racha | 3 pérdidas seguidas → 60 min | Corta las rachas malas |
| Solo demo | Activado | Si la cuenta no es demo, no opera (cómo comprobarlo: ver [Estado](estado.md)) |

> Los stop loss y take profit son **niveles de precio** según el análisis (DEC-014, DEC-016). Lo que
> se limita en dólares es cuánto se pierde si salta el stop.

## Ficha de riesgo en la app
Antes de una operación, `nexa/riesgo/ficha.py` compara la pérdida hasta el stop (con spread) con el máximo por
operación (`riesgo.perdida_maxima_stop`) y, si se escribe el saldo, con el 1 % de DEC-019. No sabe cuánto se
ha perdido ya en el día.

La pérdida calculada es la distancia al stop más el spread, tanto en compras como en ventas. En las ventas es una
estimación prudente **(supuesto)**: no está comprobado a qué precio salta el stop en MT5, así que se cuenta el
spread aunque pudiera estar ya incluido en la distancia.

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

## Seguridad del token
- El token se guarda en el archivo `.env`, en tu ordenador, y está excluido de Git.
- Se crea desde la **cuenta demo**, solo con los permisos **Read** y **Trade**.
- Nunca se pega en un chat ni se comparte.
