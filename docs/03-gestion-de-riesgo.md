# 3. Gestión de riesgo

Perfil elegido: **prudente**. Todos los valores se cambian en `config.yaml`.

| Regla | Valor inicial | Qué hace |
|---|---|---|
| Lote | El que arriesga el 0,5 % del saldo actual (DEC-060), redondeado hacia abajo | La pérdida hasta el stop es (distancia + spread) × contrato × lote; si ni el mínimo cabe, no se opera |
| Stop loss | Detrás del extremo de la barrida | Nivel de precio que sale del análisis |
| Pérdida máxima hasta el stop | 1 % del saldo actual (DEC-061), con el spread incluido | Si llegar al stop costaría más, la operación no se abre |
| Take profit | Siguiente liquidez o 2R | Variantes que compara el backtest |
| Riesgo abierto total | 3 % del saldo actual; 1,5 % entre correlacionados (DEC-061) | BTC y ETH cuentan como un solo mercado |
| Operaciones abiertas | máx. 1 en total | Nunca hay más de una operación a la vez |
| Caída máxima aceptable | 20R | Límite del criterio de éxito de la etapa 1 (DEC-039), medido fuera de muestra. 1R = pérdida hasta el stop con spread. Sustituye a los 10 USD de DEC-038 |
| Pérdida diaria máxima | 2 % del saldo actual (DEC-061) | Al alcanzarla, el bot deja de operar hasta el día siguiente (UTC) |
| Operaciones por día | máx. 15 | Evita sobreoperar |
| Pausa por racha | 3 pérdidas seguidas → 60 min | Corta las rachas malas |
| Solo demo | Activado | Si la cuenta no es demo, no opera (cómo comprobarlo: ver [Estado](estado.md)) |

> Los stop loss y take profit son **niveles de precio** según el análisis (DEC-014, DEC-016). Lo que
> se limita, como porcentaje del saldo, es cuánto se pierde si salta el stop.

## En el backtest
`python -m nexa backtest` empieza con `backtest.saldo_inicial` (lo define quien lo ejecuta; no hay valor por defecto)
y dimensiona cada operación con el saldo que va quedando. La pérdida diaria se corta al 2 % de ese saldo. Cada mercado
tiene su cuenta aparte y, como solo hay una operación abierta, el riesgo abierto no pasa del de esa operación. Con un
lote que cambia, la comparación contra el azar se hace en R (1R = pérdida hasta el stop con spread).

## Ficha de riesgo en la app
Antes de una operación, `nexa/riesgo/ficha.py` compara la pérdida hasta el stop (con spread) con los límites de
DEC-061 sobre el saldo que escriba el usuario: el máximo por operación (`riesgo.perdida_maxima_pct`) y la pérdida
diaria (`riesgo.perdida_diaria_pct`). Recuerda además el riesgo abierto total y el de los mercados que van juntos
(`riesgo.correlacionados`), pero **no sabe** qué hay abierto ni cuánto se ha perdido ya en el día. Sin saldo no hay
límites: solo pérdida, ganancia, spread y swap.

La pérdida calculada es la distancia al stop más el spread, tanto en compras como en ventas. En las ventas es una
estimación prudente **(supuesto)**: no está comprobado a qué precio salta el stop en MT5, así que se cuenta el
spread aunque pudiera estar ya incluido en la distancia.

### Lote por riesgo
Con el saldo, la ficha calcula además el lote según la regla de
[tamaño de posición y capital](08-plan-de-trabajo.md#tamaño-de-posición-y-capital-dec-060): arriesga el porcentaje
escrito o, si se deja vacío, `riesgo.riesgo_por_operacion_pct` (0,5 %), y nunca más que el máximo por operación.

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
