# 3. Gestión de riesgo

Perfil elegido: **prudente**. Todos los valores se cambian en `config.yaml`.

| Regla | Valor inicial | Qué hace |
|---|---|---|
| Stake por operación | 1 USD | Importe arriesgado; con multiplicadores es la pérdida máxima por operación |
| Multiplicador | El más bajo permitido | Menos exposición al movimiento del precio |
| Stop loss | Detrás del extremo de la barrida | Nivel de precio que sale del análisis ([Estrategia](02-estrategia.md)) |
| Pérdida máxima hasta el stop | 0,50 USD **(supuesto)** | Si llegar al stop costaría más, la operación no se abre |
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

**Mínimo con multiplicadores:** cada operación arriesga al menos unos 0,12 USD (stop mínimo de
0,10 más 0,02 de comisión). Con el 1 % diario hacen falta unos 12 USD de capital por cada
operación del día: con 20 USD cabe una; con 50 USD, cuatro.

## Condiciones de Deriv
Consultadas el 2026-11-30 en los 6 índices, con stake de 1 USD y multiplicador 100:

| Condición | Valor |
|---|---|
| Comisión por operación | 0,02 USD |
| Stake mínimo | 1 USD |
| Stop loss admitido | de 0,10 a 0,90 USD |
| Take profit mínimo | 0,10 USD |

Las señales con un stop o un take profit por debajo del mínimo se descartan **(supuesto: se
compara el importe sin la comisión)**.

## Efecto del multiplicador
Con multiplicador 100, un movimiento del 1 % en contra pierde el stake completo. El stop loss que
salga del análisis tiene que caber en ese margen. Ejemplo: stake 1 USD con multiplicador 100 y
stop a un 0,3 % de distancia, la pérdida hasta el stop es 0,30 USD y se permite. Con el stop a un
0,8 % serían 0,80 USD, más que el límite de 0,50 USD, y la operación se descarta.

## Nota sobre los spikes
En un spike, el precio puede saltar más allá del stop loss y la operación puede cerrarse con
una pérdida mayor de la prevista hasta el stop. **Nunca supera el stake (1 USD)**. El backtest lo simula de forma
conservadora.

## Seguridad del token
- El token se guarda en el archivo `.env`, en tu ordenador, y está excluido de Git.
- Se crea desde la **cuenta demo**, solo con los permisos **Read** y **Trade**.
- Nunca se pega en un chat ni se comparte.
