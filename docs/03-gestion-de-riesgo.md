# 3. Gestión de riesgo

Perfil elegido: **prudente**. Todos los valores se cambian en `config.yaml`.

| Regla | Valor inicial | Qué hace |
|---|---|---|
| Lote | El mínimo de cada mercado | Tamaño de la operación en MT5 (DEC-025): la pérdida hasta el stop es (distancia + spread) × contrato × lote |
| Stop loss | Detrás del extremo de la barrida | Nivel de precio que sale del análisis |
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

### Lote por riesgo (opcional)
Con el saldo y un porcentaje de riesgo, la ficha calcula además el lote según la regla de
[tamaño de posición y capital](08-plan-de-trabajo.md#tamaño-de-posición-y-capital-dec-060); sin porcentaje, todo funciona como antes. El
riesgo de ese lote nunca pasa de la pérdida diaria máxima (5 USD), así que con 0,5 % deja de crecer a partir de
1.000 USD de saldo.

**Por decidir:** el máximo de 2 USD por operación (DEC-037) no está entre los límites fijos de DEC-060, pero sigue
vigente. Con 0,5 % se supera a partir de 400 USD; la ficha lo avisa y no recorta el lote.

## Regla de Miguel (DEC-019, pendiente de programar)
Arriesgar como mucho el **1 % del capital al día**, repartido en 3, 4 o las operaciones necesarias.
El capital es **dinámico**: cambia según lo que recargue (por ejemplo 20 o 50 USD), así que el
límite se calcula sobre el **saldo al empezar el día** y no es fijo; una recarga a mitad del día
cuenta desde el siguiente. Todavía no está programada; el backtest usa
la tabla de arriba, cuyos 5 USD diarios solo equivalen al 1 % con 500 USD.

## Condiciones de MT5 y huecos
Contrato, lote, spread y swap de cada mercado están en `config.yaml` (`mercados`), leídos de
[deriv.com/trading-specifications](https://deriv.com/trading-specifications); las unidades del swap y sus límites,
en [Tendencia en varios mercados](13-tendencia-multiactivo.md#costes-símbolos-de-mt5-deriv). La distancia mínima del
stop que exige MT5 no está publicada, así que la ficha no la comprueba.

Con lotes **no hay tope** de pérdida: un hueco (fin de semana, noticia) puede perder más de lo previsto hasta el stop.

## Seguridad del token
- El token se guarda en el archivo `.env`, en tu ordenador, y está excluido de Git.
- Se crea desde la **cuenta demo**, solo con los permisos **Read** y **Trade**.
- Nunca se pega en un chat ni se comparte.
