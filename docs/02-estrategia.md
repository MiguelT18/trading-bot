# 2. Estrategia: seguimiento de tendencia

> Parámetros iniciales **(supuesto)**: se ajustarán cuando Miguel confirme qué temporalidad
> e índices usaba, y con los resultados del backtest.

## Datos
- Velas de **5 minutos** (configurable: 1, 5 o 15 minutos).
- Se usan solo velas **cerradas**. La vela en formación nunca genera señales.

## Indicadores
| Indicador | Valor inicial | Para qué sirve |
|---|---|---|
| EMA rápida | 20 velas | Dirección a corto plazo |
| EMA lenta | 50 velas | Dirección de fondo |
| Pendiente de la EMA lenta | comparada con hace 5 velas | Confirma que la tendencia avanza |
| Rango típico de vela | mediana de las últimas 50 velas | Referencia para detectar spikes |

## Definición de tendencia
- **Alcista:** EMA 20 > EMA 50, la EMA 50 sube y el cierre está por encima de la EMA 50.
- **Bajista:** EMA 20 < EMA 50, la EMA 50 baja y el cierre está por debajo de la EMA 50.
- **Lateral:** cualquier otro caso. No se opera.

## Entrada
- Solo en las **primeras 3 velas** de una tendencia nueva, para no entrar tarde.
- Como máximo **una operación por tramo de tendencia**.
- Alcista → **COMPRA** (contrato MULTUP). Bajista → **VENTA** (contrato MULTDOWN).
- Direcciones permitidas por índice: `ambas`, `solo_compra` o `solo_venta` **(pendiente de confirmar con Miguel)**.

## Spikes (Boom) y caídas (Crash)
- Un spike o caída es una vela cuyo rango supera **4 veces** el rango típico.
- Después de uno, el bot **espera 3 velas** antes de poder entrar.
- Motivo: el precio justo después de un spike es poco fiable y las EMAs se distorsionan.

## Salida
1. **Stop loss** o **take profit** (los gestiona Deriv dentro del contrato).
2. **Cambio de tendencia:** si la tendencia se da la vuelta, el bot cierra la operación (configurable).

## Tipo de contrato
Boom y Crash se operan en Deriv con **multiplicadores**. La pérdida máxima de una
operación es el stake. Se usa el multiplicador más bajo disponible **(supuesto: se consulta
a Deriv al arrancar)**.
