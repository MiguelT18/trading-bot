# 13. Seguimiento de tendencia en varios mercados

> Etapa 9 (DEC-056). Regla clásica de *time-series momentum* (Moskowitz, Ooi y Pedersen, 2012), sin optimizar
> nada. Las reglas de abajo se escribieron el 2026-12-20, **antes de simular**. De los datos solo se habían
> mirado las fechas de inicio y el número de filas de cada fuente, ningún rendimiento.

## Reglas de E9.1 (escritas antes de mirar resultados, 2026-12-20)

### Cesta y datos diarios
Trece mercados, fijos. Todos tienen datos, así que no se quita ninguno. Las descargas **cortan en 2024-12-31**:
los datos de la reserva no se guardan.

| Mercado | Símbolo de MT5 Deriv | Fuente | Desde |
|---|---|---|---|
| Bitcoin | BTCUSD | Binance, spot BTCUSDT (`data-api.binance.vision`) | 2017-08 |
| Ether | ETHUSD | Binance, spot ETHUSDT | 2017-08 |
| Oro | XAUUSD | Yahoo Finance `GC=F` (futuro) | 2000-08 |
| Plata | XAGUSD | Yahoo Finance `SI=F` (futuro) | 2000-08 |
| Petróleo WTI | US Oil | Yahoo Finance `CL=F` (futuro) | 2000-08 |
| EURUSD | EURUSD | Reserva Federal, H.10 | 1999-01 |
| USDJPY | USDJPY | Reserva Federal, H.10 | 1971-01 |
| GBPUSD | GBPUSD | Reserva Federal, H.10 | 1971-01 |
| AUDUSD | AUDUSD | Reserva Federal, H.10 | 1971-01 |
| S&P 500 | US SP 500 | Yahoo Finance `^GSPC` | 1927-12 |
| Nasdaq 100 | US Tech 100 | Yahoo Finance `^NDX` | 1985-10 |
| DAX | Germany 40 | Yahoo Finance `^GDAXI` | 1987-12 |
| Nikkei 225 | Japan 225 | Yahoo Finance `^N225` | 1965-01 |

Stooq (exige pasar un control contra programas), FRED, la LBMA y la EIA (deniegan el acceso) no se usan.

### Regla y tamaño
- **Calendario:** días de lunes a viernes. Cada mercado vale su último cierre conocido; lo que se mueven las
  criptomonedas en fin de semana cuenta el lunes. Un cierre de cero o negativo (WTI, abril de 2020) se trata como
  dato que falta.
- **Cuándo se decide:** con el cierre del último día hábil de cada mes, y se opera a ese mismo cierre.
- **Signo:** comprar si el cierre es mayor que el de fin de mes de 12 meses antes, vender si es menor, nada si son
  iguales.
- **Un mercado entra** cuando tiene el cierre de 12 meses antes, 60 rendimientos diarios, volatilidad mayor que 0 y
  algún precio en los últimos 10 días. La cartera empieza en el primer mes con al menos un mercado.
- **Tamaño:** peso de cada mercado = signo / volatilidad (desviación de los 60 últimos rendimientos diarios,
  anualizada con 252). Todos los pesos se multiplican por el mismo número para que la volatilidad prevista de la
  cartera, con la covarianza de esos 60 días, sea del **10 % anual**.
- **Apalancamiento máximo: 4** (suma de los pesos en valor absoluto, sobre el capital) **(supuesto)**. Si se pasa,
  todos los pesos se reducen en la misma proporción.
- **Hasta el mes siguiente** se mantienen las mismas unidades; los pesos se mueven con el precio. El capital se
  acumula.

### Costes (símbolos de MT5 Deriv)
Leídos el 2026-12-20 de [deriv.com/trading-specifications](https://deriv.com/trading-specifications). `spread` es el
mínimo publicado, en precio (es optimista). La página titula el swap «pts» y no define la unidad; se interpreta así
**(supuesto)**:

- **Divisas, metales y petróleo:** puntos de precio por noche. Un punto es la última cifra decimal del precio.
- **Índices y criptomonedas:** porcentaje anual sobre el valor de la posición, con año de 360 días.

| Símbolo | Spread | Punto | Swap compra | Swap venta | Unidad |
|---|---|---|---|---|---|
| BTCUSD | 18,424 | | −17,59 | −17,59 | % anual |
| ETHUSD | 1,58 | | −17,28 | −17,28 | % anual |
| XAUUSD | 0,16 | 0,01 | −45,00 | 20,00 | puntos |
| XAGUSD | 0,03 | 0,001 | −7,65 | 1,97 | puntos |
| US Oil | 0,019 | 0,001 | −54,99 | −86,71 | puntos |
| EURUSD | 0,00007 | 0,00001 | −11,44 | −2,64 | puntos |
| USDJPY | 0,009 | 0,001 | 5,00 | −20,19 | puntos |
| GBPUSD | 0,00007 | 0,00001 | −8,77 | −8,77 | puntos |
| AUDUSD | 0,00007 | 0,00001 | −1,22 | −4,30 | puntos |
| US SP 500 | 0,36 | | −6,38 | 2,07 | % anual |
| US Tech 100 | 0,9 | | −6,38 | 2,07 | % anual |
| Germany 40 | 1,7 | | −4,66 | 0,67 | % anual |
| Japan 225 | 7,61 | | −3,23 | −0,62 | % anual |

- El spread y los swaps en puntos se pasan a fracción del precio dividiéndolos por el **último cierre del
  descubrimiento** (2024-12-31), y esa fracción se aplica a toda la historia.
- **Spread:** se paga la mitad sobre lo que se compra o se vende en cada cambio de mes.
- **Swap:** por cada noche natural (incluidos fines de semana), sobre el valor de la posición. Positivo se cobra.
- Los swaps de hoy se aplican a toda la historia, porque no hay histórico de swaps de Deriv.

### Periodos y criterio
- **Descubrimiento:** todo hasta 2024-12-31. **Reserva:** 2025-01 a 2026-11, sin mirar.
- **Aprueba si se cumple todo a la vez:**
  1. Rendimiento anual compuesto tras spread y swap mayor que 0.
  2. Sharpe tras costes de 0,3 o más (rendimientos diarios, anualizado con 252, tipo sin riesgo 0).
  3. El Sharpe supera al de al menos 950 de 1.000 carteras con el mismo tamaño de cada mercado y cada mes, signo
     al azar (semilla 1) y los mismos costes.
  4. Peor caída del capital, medida con los cierres diarios, del 25 % o menos.
- **Variantes probadas: 1.**
- Si falla, **se cierra la etapa 9**. Si aprueba, se escribe el criterio de la reserva y solo Miguel autoriza
  abrirla; después, de 3 a 6 meses en papel.

### Solo para informar (no cambia el veredicto)
Resultado sin costes; por décadas; antes y después de 2013 (la regla se publicó en 2012); aportación de cada
mercado; comprar siempre con los mismos tamaños; y qué pasa si el swap del petróleo fuera porcentaje anual.

### Límites conocidos antes de mirar
- Los índices son de precio, sin dividendos, salvo el DAX. Deriv ajusta dividendos en sus CFD y aquí no se cuentan.
- Oro, plata y petróleo son futuros sin ajustar: los saltos al cambiar de contrato entran en el rendimiento.
- DAX y Nikkei se miden en su moneda, sin el efecto del tipo de cambio.
- Los cierres de distintas plazas no son a la misma hora, así que la correlación diaria sale algo más baja.
- Hasta 1965 solo está el S&P 500, y hasta 2000 faltan metales y petróleo.
- BTC ya se miró hasta 2026-11 con otra estrategia (E8.14-b), así que para BTC la reserva no es del todo nueva.

## Resultado en el descubrimiento (E9.1, 2026-12-20)

**No aprueba: la etapa 9 se cierra** (DEC-056). La reserva no se ha guardado ni mirado (las páginas de la Reserva Federal traen datos
recientes, que se recortan antes de guardar). Del 1928-12 al 2024-12
(1.152 meses), con una sola variante. Se repite con `python -m nexa descargar-multiactivo` y `python -m nexa multiactivo`.

| Criterio | Pedido | Resultado | Cumple |
|---|---|---|---|
| Rendimiento anual tras costes | mayor que 0 | +1,32 % | Sí |
| Sharpe tras costes | 0,3 o más | 0,17 | **No** |
| Carteras al azar superadas | 950 de 1.000 | 1.000 (su Sharpe mediano, −0,37) | Sí |
| Peor caída | 25 % o menos | 60,3 % | **No** |

Para informar, sin efecto en el veredicto:

| | Anual | Sharpe | Peor caída |
|---|---|---|---|
| Sin spread ni swap | +7,11 % | 0,61 | 50,1 % |
| Comprar siempre, mismos tamaños | −1,22 % | −0,03 | 86,0 % |
| Swap del petróleo como % anual | +0,74 % | 0,12 | 69,7 % |
| Hasta 2012 | +1,81 % | 0,20 | 60,3 % |
| Desde 2013, tras publicarse | −2,05 % | −0,11 | 52,5 % |

- **Los costes se llevan casi 6 puntos al año**, sobre todo el swap. Los swaps de 2026 se aplican a toda la
  historia, así que el coste de las décadas antiguas es solo una aproximación **(supuesto)**.
- **Ningún supuesto sobre los costes cambia el veredicto:** sin spread ni swap la caída sigue siendo del 50 %.
- **Esa caída sin costes es antigua** (de 1956 a 1975, con pocos mercados). Desde 2013, sin costes la regla habría
  tenido un Sharpe de 0,62 y una caída del 22 %; son el swap y el spread los que la dejan en pérdida (cifras de la
  revisión).
- El apalancamiento medio fue de 1,62 y se llegó al máximo de 4 en 59 meses.
- Antes de ver ningún resultado se corrigieron dos errores de lectura de datos: las páginas de la Reserva Federal
  perdían su primera fila y los futuros de Yahoo salían fechados un día antes en verano. Después no se cambió nada.
