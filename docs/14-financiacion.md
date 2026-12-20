# 14. Cobrar la financiación de futuros de cripto

> Etapa 10 (DEC-058). Comprar al contado y vender lo mismo en el perpetuo: no apuesta a la dirección, cobra (o paga)
> la financiación. Las reglas se escribieron el 2026-12-20, **antes de simular**.

## Reglas de E10.1 (escritas antes de mirar resultados, 2026-12-20)

### Mercados y datos
- **BTCUSDT y ETHUSDT** de Binance, la mitad del capital en cada uno. Las dos mitades son independientes: no se
  pasa dinero de una a otra.
- Velas de **8 h** de contado y del perpetuo USDⓈ-M, y la financiación real de cada 8 h, de
  `data.binance.vision`, sin cuenta ni claves. Solo se piden los meses de 2020-01 a 2024-12.
- **Ya usado:** la financiación de BTC (hasta 2026-11, incluida la reserva abierta en E8) se usó en la etapa 8 para
  predecir el precio, no para esta regla. La de ETH no se había usado.

### Regla (una sola, sin variantes)
- De la mitad de cada mercado, **una parte compra al contado** y **la otra es la garantía** de un corto en el
  perpetuo por **la misma cantidad** de monedas. Sin préstamo ni apalancamiento: el corto vale como su garantía.
- Se abre al precio de apertura del 2020-01-01 00:00 UTC, se mantiene siempre y se cierra al último cierre de 2024.
- **Reequilibrio:** al cierre de cada vela de 8 h se compara el valor de la pata de contado con el dinero de la
  cuenta de futuros (garantía más lo ganado o perdido). Si difieren en **más de un 5 %** de su media, se ajustan las
  dos patas para que vuelvan a valer lo mismo, con la misma cantidad. La financiación queda en la cuenta de futuros.

### Ingresos y costes
- **Financiación:** en cada cobro, tasa × cantidad × precio de cierre del perpetuo **(supuesto: Binance usa el precio
  de marca)**. Con tasa positiva el corto cobra; con negativa paga. El cobro que coincide con la apertura no se cuenta.
- **Comisiones** *taker* sin descuentos: **0,1 %** al contado (tarifa base publicada, según fuentes secundarias) y
  **0,05 %** en futuros ([tabla de Binance](https://www.binance.com/support/faq/360033544231)).
- **Deslizamiento:** 0,01 % del precio por lado y por pata **(supuesto)**, al entrar, salir y reequilibrar.
- **Diferencia contado-futuros:** cada pata usa su propio precio, así que entra al abrir, al cerrar y en la valoración.
- El dinero de la garantía no da intereses.
- Si falta una vela en alguno de los dos mercados, ese momento se salta; su financiación se cobra en la siguiente vela
  con los dos precios.

### Periodos y criterio
- **Descubrimiento:** 2020-01 a 2024-12. **Confirmación:** 2025-01 a 2026-11, sin mirar.
- **Aprueba si se cumple todo a la vez**, tras costes:
  1. Rentabilidad anual compuesta del **4 % o más** (lo que dan los dólares sin riesgo).
  2. **Sharpe de 1 o más** (rendimientos diarios, anualizado con 365, tipo sin riesgo 0).
  3. **Peor caída del 10 % o menos**, medida en cada cierre de 8 h.
  4. **Al menos el 70 % de los trimestres** con rentabilidad positiva (14 de 20).
- **Variantes probadas: 1.**
- Si falla, **se cierra la etapa 10**. Si aprueba, se escribe el criterio de confirmación y **solo Miguel autoriza**
  mirarla; después, testnet y papel.

## Resultado en el descubrimiento (E10.1, 2026-12-20)
**Aprueba**, con 1 variante. Se ejecutó una vez, sin cambiar la regla ni los parámetros. Sin huecos en los datos
(5.481 velas y cobros por mercado). Informe en `datos/resultados/financiacion.md`.

| Criterio | Resultado | Exigido | ¿Cumple? |
|---|---|---|---|
| Rentabilidad anual | 7,26 % | 4 % o más | sí |
| Sharpe | 8,70 | 1 o más | sí |
| Peor caída | 0,86 % | 10 % o menos | sí |
| Trimestres positivos | 18 de 20 | 14 o más | sí |

| Año | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|
| Rentabilidad | +10,55 % | +17,01 % | +0,23 % | +3,64 % | +5,69 % |

| En los 5 años, sobre el capital de cada mercado | BTCUSDT | ETHUSDT |
|---|---|---|
| Anual | 6,64 % | 7,87 % |
| Financiación | +42,56 % | +53,57 % |
| Comisiones | −3,87 % | −5,94 % |
| Deslizamiento | −0,52 % | −0,79 % |
| Diferencia contado-futuros | −0,22 % | −0,76 % |
| Reequilibrios | 1.013 | 1.388 |

Cómo leerlo:
- **La media se apoya en 2020 y 2021.** En 2022 y 2023 quedó por debajo del 4 % que se gana sin riesgo, y en 2024 lo
  superó por poco.
- **El Sharpe y la caída son engañosamente buenos:** miden las oscilaciones diarias, no la quiebra del exchange ni una
  liquidación.
- **Picos:** el 2020-03-13 el perpetuo de ETH llegó a operar un 202 % por encima de la apertura de la vela, pero su
  precio de marca, el que usa Binance para liquidar, subió un 28 %. Con garantía igual al corto aguantaba; si se
  liquidara por el último precio, no. La simulación no liquida.

### Criterio de confirmación (escrito el 2026-12-20, sin mirar 2025-2026)
- La misma regla, mercados y costes, del 2025-01-01 al último cierre de 2026-11, empezando de nuevo con el capital.
- **Aprueba con los mismos cuatro criterios:** anual de 4 % o más, Sharpe de 1 o más, peor caída de 10 % o menos y
  trimestres positivos en al menos 6 de 8 (el último, octubre y noviembre de 2026).
- **Se mira una sola vez y solo con la autorización expresa de Miguel.** Sus datos no se han
  descargado para esta prueba.
- Comando: `python -m nexa financiacion-confirmacion` ensaya con el descubrimiento; con `--abrir-confirmacion`
  descarga 2025-01 a 2026-11, comprueba que no falte más de un día seguido, aplica el criterio y anota que se miró en
  `datos/resultados/confirmacion_financiacion_usada.json`. Si la descarga falla o faltan datos, no se gasta.
- La financiación de BTC de esos años ya se usó en la etapa 8 para predecir el precio; la de ETH, no.

## Resultado en la confirmación (2025-01 a 2026-11, 2026-12-20)
**No confirmada: se cierra la etapa 10.** Se abrió una sola vez, con la autorización de Miguel y el criterio tal cual,
después de aprobar las revisiones de E10.1 y E10.2. Sin huecos (2.097 velas y cobros por mercado). El resultado y la
marca están en `datos/resultados/` (`financiacion_confirmacion.md` y `confirmacion_financiacion_usada.json`).

| Criterio | Resultado | Exigido | ¿Cumple? |
|---|---|---|---|
| Rentabilidad anual | 1,29 % | 4 % o más | **no** |
| Sharpe | 7,28 | 1 o más | sí |
| Peor caída | 0,45 % | 10 % o menos | sí |
| Trimestres positivos | 6 de 8 | 6 o más | sí |

2025 dio un 1,75 % y 2026 (hasta noviembre) un 0,71 %.

| En los 23 meses, sobre el capital de cada mercado | BTCUSDT | ETHUSDT |
|---|---|---|
| Anual | 1,64 % | 0,93 % |
| Financiación | +4,18 % | +3,53 % |
| Comisiones | −0,88 % | −1,48 % |
| Deslizamiento | −0,12 % | −0,20 % |
| Diferencia contado-futuros | 0,00 % | −0,06 % |
| Reequilibrios | 276 | 443 |

La cobertura funcionó (casi sin caídas), pero la financiación cobrada fue demasiado baja: rinde menos que tener dólares
sin riesgo, y con el riesgo de perderlo todo si falla el exchange. No se pasa a testnet ni a papel.

## Riesgos que el backtest no simula
- **Quiebra o bloqueo del exchange:** todo el capital está en Binance. Si quiebra, congela retiradas o cierra la
  cuenta, se puede perder todo, también la pata que «cubre».
- **Liquidación del corto en un pico:** si el precio sube de golpe antes de reequilibrar (una vela brutal, una
  plataforma caída), la garantía puede no bastar. Binance liquida antes de agotarla, con comisión, y quedaría la
  compra al contado sin cubrir. El *auto-deleveraging* también puede cerrar el corto en un desplome.
- **Cambios de reglas:** Binance puede cambiar comisiones, el cálculo o la frecuencia de la financiación, sus límites
  o los países admitidos, o retirar un contrato.
- **Ejecución:** las dos órdenes no se cruzan a la vez; en un mercado rápido la diferencia puede superar el
  deslizamiento supuesto. La API puede fallar justo cuando hace falta.
- **USDT:** el capital está en una moneda estable que puede perder su paridad con el dólar.
- **Rendimiento:** la financiación depende de la demanda de apalancamiento y puede pasar meses baja o negativa; si
  muchos hacen lo mismo, baja.
