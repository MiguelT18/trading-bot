# 2. Estrategia: estructura de mercado y liquidez

> **Archivado (DEC-057):** índices sintéticos Boom y Crash. No describe el proyecto actual; los comandos y archivos que cita pueden no existir.

> Método de Miguel pasado a reglas (DEC-015, DEC-016). Los parámetros marcados como
> **(supuesto)** son el punto de partida y se ajustarán con el backtest.

## Cómo operaba Miguel
- **Índices:** Boom y Crash 300, 500 y 1000 (DEC-013).
- **Plataforma:** operaba en **MetaTrader 5**, por lotes. Desde E1.3 el backtest simula **MT5 por lotes**
  con el spread, el swap y los límites de BOOM500 ([Riesgo](../../03-gestion-de-riesgo.md)).
- **Dirección:** a favor del spike. En Boom **solo compra** y en Crash **solo venta** (DEC-013).
- **Sin indicadores:** todo con herramientas de dibujo, por acción del precio.
- **De arriba hacia abajo** (DEC-014):
  1. En **1H y 15m** mira la tendencia (DEC-024; antes miraba 1D y 4H).
  2. En **30m, 15m o 5m** busca **puntos de liquidez** que el precio pueda volver a tomar.
  3. Espera a ver si hay **manipulación** (barrida de esa liquidez) o no.
  4. Entra: a veces espera a que se dibuje un **pullback**; otras veces entra **directamente**
     en la zona de liquidez.
- **Las temporalidades no tienen que coincidir todas.** La tendencia de 1H no basta: la
  oportunidad tiene que dibujarse en las temporalidades bajas.
- **Salida:** stop loss y take profit según el análisis, no un importe fijo.
- Al revisar los gráficos (2026-11-30) confirmó que las zonas se parecen a las suyas y que
  normalmente **entraba antes**: 3 velas pequeñas (las contrarias al spike, a las que llama
  pips) antes del spike, con el stop bajo el mínimo anterior (DEC-018).
- **Criterios para descartar** que describió al revisar cuatro gráficos (programados en E1.6, ver
  [Filtros de descarte](#filtros-de-descarte-e16)):
  - Fuerza de compra débil, que sugiere un cambio de tendencia: no entra.
  - Pullback demasiado perfecto: sospecha manipulación y duda, incluso a favor de la tendencia.
  - Manipulación primero y pullback claro después: es su mejor entrada.
  - Lateralización con piso y techo claros: no entra (incertidumbre, riesgo alto).
  - **«Alineación de planetas»** (hoy 1H y 15m en la misma dirección que la operación) es la entrada
    que busca, en el pullback y atento a la manipulación. Con 4H en contra, el riesgo sube.
  - También valora la **fuerza** de la tendencia: si es poca, más riesgo.
- **Dos estilos** (2026-12-18): **cazar spikes** intradía, con muchas operaciones al día, y
  buscar **entradas de largo plazo** que se mantienen varios días. Al principio cazaba spikes y
  últimamente holdeaba. Las **3 velas pequeñas antes de la zona** (DEC-018) son del estilo spikes,
  y la temporalidad en que mira el spike depende del estilo. El bot empieza con spikes; el largo
  plazo es la etapa 5 del [Plan de trabajo](../../08-plan-de-trabajo.md) (DEC-026).
- **El bot opera en MT5 por lotes**, como él (DEC-025). El cambio del simulador es la tarea E1.3.
- **Objetivo:** no se considera experto; quiere que la IA le ayude a mejorar y actualizar su
  estrategia.
- Miguel no recuerda todos los detalles con precisión (operaba hace tiempo). Por eso las partes
  dudosas se programan como **variantes** y el backtest decide (DEC-016).

## Datos
- Velas de **1 minuto** descargadas de Deriv; con ellas se construyen 5m, 15m, 30m, 1H y 4H.
  Las velas diarias se descargan aparte.
- Solo se usan velas **cerradas**. La vela en formación nunca genera señales.

## Reglas

### 1. Puntos de giro (swings)
Un **máximo de giro** es una vela cuyo máximo es mayor que el de las N velas anteriores y las N
siguientes; un **mínimo de giro**, lo mismo con los mínimos. N = 3 en temporalidades altas y
N = 2 en las bajas **(supuesto)**. Es la versión automática de lo que Miguel dibujaba a mano.

### 2. Tendencia (1H y 15m) (DEC-024)
- Se mide con la **fuerza** F de [medidas.py](../../../nexa/analisis/medidas.py) sobre las últimas N
  velas **cerradas**: alcista si F ≥ umbral, bajista si F ≤ -umbral, **sin tendencia** si |F| es menor.
- N y umbral salen de las marcas de Miguel en BOOM500 (`config.yaml`, `estrategia.tendencia`):
  1H N = 90, umbral 0,30; 15m N = 90, umbral 0,45.
- Sirve de **contexto**, no de condición obligatoria: el backtest compara no exigirla, exigir 1H a
  favor, o exigir 1H y 15m a favor **(variante)**.
- Las reglas de giros (1D y 4H) quedan en `estructura.py`, sin uso en la estrategia.

### 3. Liquidez (30m, 15m y 5m)
- **Boom (compra):** la liquidez está **por debajo** de mínimos de giro anteriores, sobre todo
  de varios mínimos casi iguales (diferencia menor que una fracción del rango típico de vela).
- **Crash (venta):** igual, pero **por encima** de máximos de giro anteriores.
- Dos mínimos son "casi iguales" si difieren como mucho 0,25 veces el rango típico, la mediana
  del rango de las 50 velas anteriores **(supuesto)**.
- Basta un toque para marcar la zona. Caduca tras 100 velas sin tocarse, al barrerse o si el precio
  cierra al otro lado **(supuesto)**.
- El backtest compara en qué temporalidad (30m, 15m o 5m) funciona mejor **(variante)**.

### 4. Manipulación (barrida)
- **Boom:** una vela perfora la zona de liquidez con la mecha y **cierra de nuevo por encima**.
- **Crash:** una vela perfora la zona por arriba y **cierra de nuevo por debajo**.
- Si el precio atraviesa la zona y **se queda al otro lado**, no es manipulación: no se entra.

### 5. Entrada (tres variantes, DEC-016 y DEC-018)
| Variante | Regla |
|---|---|
| `directa` | Se entra al cierre de la vela que confirma la barrida. |
| `pullback` | Tras la barrida, en 5m o 1m el precio rompe el último máximo menor (Boom) o mínimo mayor (Crash), lo que se llama **cambio de carácter**. Después se espera a que el precio **retroceda** a la zona del impulso (**(supuesto)** hasta el 50 %) y ahí se entra. Si no retrocede en un plazo máximo, se cancela. |
| `anticipada` | **La de Miguel.** Orden pendiente 3 velas pequeñas **antes** de que el precio llegue a la zona (por encima en Boom, por debajo en Crash). No espera la barrida. |

En `anticipada` **(supuesto)**: el spike se espera en la zona; la vela pequeña es la mediana del
cuerpo de las velas de 1m contrarias al spike (últimas 200); cada zona se usa una vez.

Valores usados **(supuesto)**: la barrida la confirma la vela de la temporalidad de la liquidez; el
cambio de carácter y el retroceso se miran en 1m, con un plazo de 60 minutos; la señal se anula si
antes se pierde el extremo de la barrida.

### 6. Salida
- **Stop loss:** detrás del extremo de la barrida (por debajo de la mecha en Boom, por encima en
  Crash), con un margen de 0,1 veces el rango típico **(supuesto)**.
- En la entrada `anticipada`, el stop va detrás del **mínimo de giro anterior** a la zona (máximo
  en Crash), con el mismo margen. Sin un giro anterior no hay operación.
- **Take profit (dos variantes):**
  - `liquidez`: en la siguiente zona de liquidez del lado contrario (el máximo de giro anterior
    en Boom, el mínimo de giro anterior en Crash).
  - `2R`: al doble de la distancia del stop.
- Los límites de riesgo de [Gestión de riesgo](../../03-gestion-de-riesgo.md) se aplican siempre.

### 7. Spikes (Boom) y caídas (Crash)
- Un spike o caída es una vela cuyo rango supera **4 veces** el rango típico **(supuesto)**.
- Como se opera **a favor** del spike, un spike suele ser el que lleva la operación al take
  profit. Se medirá en el backtest si conviene esperar unas velas después de uno antes de
  volver a entrar **(variante)**.

## Cómo se simula
- La entrada `directa` es la apertura de la vela de 1m siguiente; la `pullback`, el nivel del retroceso; la
  `anticipada`, el precio de la orden pendiente.
- Si una vela toca el stop y el take profit, cuenta el stop. Si abre más allá del stop, se sale a
  ese precio, peor.
- Se descuentan el spread (al abrir) y el swap (cada noche abierta) de MT5, por lotes ([Riesgo](../../03-gestion-de-riesgo.md)).

## Cómo se elige la combinación
El backtest prueba todas las combinaciones de variantes (temporalidad de liquidez, entrada
`directa`, `pullback` o `anticipada`, take profit `liquidez` o `2R`, sin filtro de tendencia, a favor de 1H o con 1H y 15m a favor) en cada
índice, con las mismas reglas de riesgo. Muestra operaciones, % de aciertos, beneficio neto y
peor racha. **Miguel elige** la combinación con la que seguir. Para evitar resultados falsamente
buenos, la elección se hace con una parte de los datos y se confirma con otra que no se usó.

## Criterio de éxito de la etapa 1 (DEC-039)
Aprobado por Miguel el 2026-12-19, **antes** de abrir la reserva final. Sustituye a DEC-038 (ver
«Criterio anterior» abajo). Se aplica a cada combinación elegida (de 1 a 3, E1.7).

**Unidad: R.** 1R es lo que se pierde si salta el stop, con el spread incluido (hoy 2 USD, DEC-037).
Una operación que gana 3 USD con un stop de 2 USD es +1,5R. Medir en R permite comparar stops,
lotes e índices distintos.

**Dónde se mide:**
- **Fuera de muestra (walk-forward, E1.10):** varias ventanas sobre entrenamiento + validación (por
  ejemplo, ajustar con 4 meses, probar en el mes siguiente y avanzar un mes). Se suman las operaciones
  de prueba de todas las ventanas y de todos los índices de validación (DEC-040).
- **Reserva final:** se mira una sola vez, al final (E1.7).

Deben cumplirse las cuatro:
1. **Beneficio neto positivo** tras spread y swap de MT5, fuera de muestra **y** en la reserva.
2. **Ventaja sobre el azar fuera de muestra:** supera al **95 %** de las series al azar **y** el límite
   inferior del intervalo bootstrap del 90 % de la media en R por operación es **mayor que 0**. Si en
   total se probaron **más de 20 variantes** (contando las de E1.6 y siguientes), el umbral sube al
   **99 %**.
3. **Muestra:** al menos **100 operaciones fuera de muestra** y al menos **30 en la reserva**.
4. **Caída máxima fuera de muestra de 20R o menos** (40 USD con stop de 2 USD) y **factor de
   recuperación** (beneficio neto / caída máxima) de **1 o más**. La pérdida diaria de 5 USD y la
   pausa por racha de [Riesgo](../../03-gestion-de-riesgo.md) siguen igual.

Los valores están en `config.yaml` (`backtest`: `minimo_operaciones_fuera`, `minimo_operaciones_reserva`,
`caida_maxima_r`, `factor_recuperacion_minimo`, `supera_azar_pct`, `supera_azar_pct_muchas_variantes`,
`variantes_para_umbral_alto`). **20R y 100 operaciones son propuestas** que Miguel puede ajustar ahí,
siempre antes de mirar la reserva. Hasta E1.13 el informe del backtest todavía no los calcula.

**Por qué 20R.** Con una tasa de aciertos p, la racha de pérdidas más larga que cabe esperar en N
operaciones es de unas ln(N·p) / ln(1/(1−p)) seguidas. Con p = 26 % (la de las mejores combinaciones):
unas 11 en 100 operaciones y unas 13 en 200; la peor racha vista en el backtest fue de 8 a 11. Una caída
de 10 USD (5 stops) se rompe casi seguro aunque la estrategia tenga ventaja; 20R deja sitio a una racha
normal más algo de ruido. Si la tasa de aciertos cambia, se rehace esta cuenta.

**Por qué 100 fuera de muestra y 30 en la reserva.** BOOM500 da unas 6 operaciones al mes: la reserva
(unos 74 días) no llega a 200. La muestra grande se consigue sumando ventanas walk-forward e índices;
la reserva solo confirma.

**Por qué sube a 99 %.** De las 108 combinaciones, muchas dan resultados idénticos («esperar tras spike»
no cambia nada; con `fuerza_debil`, «sin filtro» es igual que «a favor de 1H»). Con 108 pruebas, que
alguna supere el 95 % por suerte es lo esperable. Cada variante probada se cuenta y se anota (E1.10).

Si no se cumple, se informa a Miguel y no se pasa a la IA ([Plan](../../08-plan-de-trabajo.md)).

**Criterio anterior (DEC-038, sustituido):** en la reserva, beneficio neto positivo, superar al 95 % del
azar, al menos 200 operaciones y caída máxima de 10 USD o menos. Se cambió porque las dos últimas
condiciones no se podían cumplir con BOOM500.

**Costes vistos en la revisión del 2026-12-19:** el spread (~0,11 USD por operación con lote 0,2) se come
cerca de la mitad de lo que gana la mejor combinación, y se leyó una sola vez de la terminal (E1.11 mide
su distribución). El swap cuesta unos 0,82 USD por noche (6.480 × 0,2 × 23 % / 365), casi medio R:
cerrar antes de las 00:00 UTC se medirá como variante (E1.13).

## Filtros de descarte (E1.6)
Cuatro filtros en `nexa/analisis/filtros.py`, **apagados por defecto**; cada uno descarta la señal si se
cumple. Los umbrales son supuestos (`estrategia.filtros` de `config.yaml`) que Miguel no ha confirmado:

| Filtro | Criterio de Miguel | Se descarta si |
|---|---|---|
| `fuerza_debil` | Fuerza de compra débil, cambio de tendencia | La fuerza F de 1H a favor es menor de 0,6 (una fuerza en contra también cuenta) |
| `lateral` | Lateralización con piso y techo | La eficiencia ER de 15m (N = 90) es menor de 0,08: el precio va y viene |
| `pullback_perfecto` | Pullback demasiado perfecto | El retroceso del pullback tiene eficiencia ER de 0,8 o más (casi recto). Solo afecta a `pullback` |
| `4h_en_contra` | Con 4H en contra, el riesgo sube | La tendencia de 4H (F con N = 30 y umbral 0,30, sin calibrar) va en contra |

Cada señal guarda las medidas que usan (`fuerza_1h`, `eficiencia_15m`, `tendencia_4h`,
`eficiencia_retroceso`), calculadas solo con velas cerradas. Se activan con `estrategia.filtros_activos` de
`config.yaml` o con `python -m nexa backtest --filtro <nombre>` (repetible; sustituye a la lista de config). **Primera mirada (2026-12-18, solo para ver que funcionan; no es una elección):** un filtro cada vez, con
el tope de 2 USD y las 108 combinaciones. Combinaciones que ganan en entrenamiento y validación: sin filtro
16; `fuerza_debil` 24; `lateral` 18; `pullback_perfecto` 14; `4h_en_contra` 18. La mejor combinación según
el entrenamiento supera al azar en validación al 78 % sin filtro, 95 % con `fuerza_debil`, 56,5 % con
`lateral`, 86 % con `pullback_perfecto` y 68 % con `4h_en_contra`. **Cuenta de variantes probadas: 4 filtros**,
que se suman a las de E1.7. No se abrió la reserva. Son cifras de una sola mirada, con la mejor
combinación cambiando de un filtro a otro, así que no se pueden tomar como mejora.

«Manipulación primero y pullback claro
después» (su mejor entrada) ya es la entrada `pullback`.

## Primer resultado (2026-11-30)
60 días de datos, 42 para elegir y 18 para comprobar.
- **Ninguna de las 48 combinaciones gana en los dos periodos.**
- La mejor en la elección (liquidez 30m, `directa`, take profit `liquidez`, a favor de 1D) pierde
  0,52 USD en elección y 0,10 en comprobación, con muestra insuficiente en esta última.
- En la comprobación supera al 70,5 % de las series al azar: no se distingue de la suerte.
- La comisión pesa: esa combinación suma +1,10 USD sin ella y -0,62 USD con ella.
- La variante "esperar tras spike" casi no se activa en 30m y 15m, así que no aporta información.
  Habría que decidir en qué temporalidad se mide el spike.

Con estos resultados **no hay una combinación que recomendar**.

## Resultado de la entrada anticipada (2026-11-30)
Mismos 60 días. **Ninguna de las 72 combinaciones gana en los dos periodos.**
- La mejor `anticipada` en la elección (30m, take profit `2R`, a favor de 1D) pierde 4,75 USD en
  elección y 3,33 en comprobación, y en la comprobación solo supera al 42,5 % de las series al azar.
- De sus 544 señales, 357 se descartan porque el stop bajo el mínimo anterior arriesga más de
  0,50 USD con multiplicadores. El resultado en USD solo refleja las de stop corto.
- Midiendo **todas** las señales, sin límites en dinero ni comisión (take profit `2R`): acierta
  entre el 29 % y el 36 % según temporalidad, filtro y periodo, con una media de -0,14 a +0,07 veces
  el riesgo. Sin ventaja se esperaría cerca del 33 %.

## Historial disponible (2026-12-18)
La API pública de Deriv entrega un año completo de velas de 1m de BOOM500 (525.570 velas, del
2025-12-18 al 2026-12-18), sin recurrir al historial de MT5. Los otros índices siguen con 60 días
mientras el trabajo se limite a BOOM500 (DEC-036).

## Tramos por fecha (2026-12-18)
El historial de BOOM500 se parte por orden de fecha (DEC-026, fechas fijas en `config.yaml`):
**entrenamiento** 60 % (2025-12-18 a 2026-07-25), **validación** 20 % (hasta 2026-10-06) y
**reserva final** 20 % (hasta 2026-12-19). El backtest ordena las combinaciones con el
entrenamiento y las comprueba en la validación. La reserva solo se mira con `--tramo reserva`, una
vez: queda anotado y un segundo intento se rechaza.
- **Aviso:** N y umbral de la tendencia (DEC-024) se ajustaron con casos de los últimos 60 días, que
  ya están en la reserva. Hay que recalibrarlos con casos de entrenamiento antes de abrirla.

## Resultado con los costes de MT5 (2026-12-18)
Simulación por lotes (lote 0,2) con el spread y el swap de BOOM500, y los tramos entrenamiento y
validación: **2 de 108 combinaciones ganan en los dos**. En la mejor combinación hubo 1.641 señales:
1.471 se descartan por stop demasiado lejos (la regla de 0,50 USD, entonces vigente, con lote mínimo deja una banda muy
estrecha; DEC-037 la subió a 2 USD) y 40 por demasiado cerca. Sin spread ni swap el neto sería -10,90 USD; con ellos, -20,73 USD.
Supera al 28,5 % (entrenamiento) y al 26,5 % (validación) de las series al azar: sin ventaja.

## Referencia al azar y tope de 2 USD (2026-12-18)
Cada resultado del informe lleva ahora su referencia al azar: columnas «neto/op», «azar/op» y
«supera azar %». El azar repite el número de operaciones y las distancias de stop y objetivo, con
los mismos costes, pero entra en momentos al azar del mismo tramo (200 series). Se comparan
**promedios por operación**, porque las reglas de riesgo pueden descartar entradas al azar. Las series al
azar sin ninguna operación se omiten y el azar no repite el filtro de tendencia ni el tipo de señal.
Con el tope de 2 USD (DEC-037), 108 combinaciones, entrenamiento y validación:
- **16 de 108 ganan en los dos tramos** (antes 2).
- Con muestra suficiente (≥ 30 operaciones en ambos), la mejor es 15m, `directa`, take profit
  `liquidez`, a favor de 1H: +0,167 USD por operación en entrenamiento (71 operaciones, azar -0,272,
  supera al 90 %) y +0,132 en validación (49 operaciones, azar -0,182, supera al 81 %).
- La primera del ranking (30m, `pullback`, `liquidez`, sin filtro) supera al 98,5 % y al 78 %,
  pero con solo 26 operaciones en validación.
- **Cuidado:** se miran 108 combinaciones y se elige la mejor en entrenamiento; algunas ganan por
  casualidad. Ninguna llega al 95 % en validación y la reserva sigue sin abrirse.

## Test de ventaja del proceso (E1.9, 2026-12-19)
Pregunta: ¿cambia la probabilidad de que la **vela de 1m siguiente** sea un spike según lo que mira la
estrategia? Se mide con el módulo `nexa/laboratorio/ventaja.py` (`python -m nexa ventaja`, escribe
`datos/resultados/ventaja.md`) sobre BOOM500, **solo entrenamiento y validación** (420.025 minutos, 34.768
con spike: **8,28 % por vela**). Spike = la definición de la estrategia (vela alcista con rango mayor de 4
veces el típico). Tres dimensiones, cada tramo frente al resto de su dimensión, con intervalo de Wilson del
95 % y corrección de Bonferroni (14 comparaciones: se marca si p < 0,0036):

| dimensión | tramo | minutos | spikes | tasa % | IC 95 % | resto % | p | cambia |
|---|---|---|---|---|---|---|---|---|
| cercania | zona a menos de 1 rango | 68743 | 5740 | 8.35 | 8.15-8.56 | 8.26 | 0.4516 | no |
| cercania | zona a 1-3 rangos | 160255 | 13270 | 8.28 | 8.15-8.42 | 8.28 | 0.9565 | no |
| cercania | zona a 3-10 rangos | 138507 | 11436 | 8.26 | 8.11-8.40 | 8.29 | 0.7292 | no |
| cercania | zona a más de 10 rangos | 2949 | 212 | 7.19 | 6.31-8.18 | 8.29 | 0.0313 | no |
| barrida | barrida hace 0-15 min | 13350 | 1068 | 8.00 | 7.55-8.47 | 8.29 | 0.2368 | no |
| barrida | barrida hace 15-60 min | 39090 | 3287 | 8.41 | 8.14-8.69 | 8.26 | 0.3229 | no |
| barrida | barrida hace 60-240 min | 120645 | 9980 | 8.27 | 8.12-8.43 | 8.28 | 0.9358 | no |
| espera | último spike hace 0 velas | 34768 | 2972 | 8.55 | 8.26-8.85 | 8.25 | 0.0560 | no |
| espera | último spike hace 1-2 | 60881 | 5133 | 8.43 | 8.21-8.65 | 8.25 | 0.1369 | no |
| espera | último spike hace 3-5 | 73707 | 6026 | 8.18 | 7.98-8.38 | 8.30 | 0.2684 | no |
| espera | último spike hace 6-10 | 87499 | 7172 | 8.20 | 8.02-8.38 | 8.30 | 0.3288 | no |
| espera | último spike hace 11-20 | 94188 | 7799 | 8.28 | 8.11-8.46 | 8.28 | 0.9733 | no |
| espera | último spike hace 21-40 | 56504 | 4633 | 8.20 | 7.98-8.43 | 8.29 | 0.4685 | no |
| espera | último spike hace más de 40 | 12456 | 1032 | 8.29 | 7.81-8.78 | 8.28 | 0.9752 | no |

**Veredicto: la probabilidad de spike NO cambia en ningún tramo.** La tasa va de 7,2 % a 8,6 % y todas las
diferencias caben en el azar; la más cercana, «último spike hace 0 velas» (8,55 % frente a 8,25 %), tiene
p = 0,056, lejos del umbral de 0,0036. Se comporta como un proceso **sin memoria**: la distancia a una zona de
liquidez, una barrida reciente o el tiempo desde el último spike no mueven la tasa.
- **Sensibilidad:** con 68.000 minutos el intervalo del 95 % mide unos ±0,2 puntos, así que un cambio de
  0,4 puntos (un 5 % relativo) ya se vería; los tramos más pequeños (13.000 minutos) detectan cambios de
  ±0,5 puntos. Si existe un efecto, es menor que eso.
- **Alcance:** mide *cuándo* llega un spike, no su tamaño ni lo que hace el precio entre spikes. Las velas
  seguidas no son independientes, así que los intervalos son optimistas, lo que refuerza la conclusión.
- **Lo que implica (inferencia, sin comprobar):** si la hora del spike no se puede anticipar con velas, entrar
  «antes del spike» no da ventaja de entrada; lo que cambian el stop, el objetivo y el lote es el reparto del
  riesgo, no la esperanza. Según la descripción de Deriv, el spike sale al azar con probabilidad fija por tick
  **(supuesto, sin comprobar aquí)**, lo que encajaría con este resultado.
- **Según DEC-040 y E1.9, se para y se avisa a Miguel antes de seguir** con E1.10 en adelante.

## Economía del activo (E1.14, 2026-12-19)
Tras E1.9, se mide si **comprar sin reglas de velas** tiene esperanza positiva: una compra cada 30 minutos
(en Crash, una venta), con stop a 2, 4, 8, 16, 32 o 64 rangos típicos y salida a los 30, 120, 480 o 1440
minutos (24 variantes). R = resultado entre lo que se pierde si salta el stop, con spread y swap. Solo
entrenamiento y validación; límite inferior con bootstrap por días y corrección de Bonferroni (24 variantes).
Código: `nexa/laboratorio/economia.py`; las tablas completas se escriben en `datos/resultados/economia.md`.

| Índice | Operaciones por variante | Mejor R bruta | Mejor R neta | Su límite inferior | Positivas |
|---|---|---|---|---|---|
| BOOM500 | 13953 | +0.042 (stop 2, 30 min) | -0.016 (stop 64, 30 min) | -0.023 | 0 de 24 |
| BOOM300N | 13913 | +0.022 (stop 2, 30 min) | -0.006 (stop 64, 30 min) | -0.011 | 0 de 24 |
| BOOM1000 | 13912 | +0.146 (stop 2, 1440 min) | -0.025 (stop 64, 30 min) | -0.034 | 0 de 24 |
| CRASH300N | 13910 | -0.002 (stop 64, 30 min) | -0.005 (stop 64, 30 min) | -0.010 | 0 de 24 |
| CRASH500 | 13910 | +0.067 (stop 64, 1440 min) | +0.007 (stop 64, 1440 min) | -0.179 | 0 de 24 |
| CRASH1000 | 13909 | +0.049 (stop 2, 30 min) | -0.032 (stop 64, 30 min) | -0.042 | 0 de 24 |

**Veredicto: ninguna de las 24 variantes tiene esperanza positiva tras costes en ninguno de los 6 índices.**
- Antes de costes, la esperanza ronda 0 (la mejor, BOOM1000 con +0,146 R, no resiste el intervalo): coherente con
  un reloj de spikes sin memoria (E1.9) y un precio que cae entre spikes lo justo para compensarlos.
- Los costes se comen cualquier ventaja bruta: con el stop más corto (2 rangos) las medias netas van de unos
  -0,05 a -0,53 R por operación según el índice y el tiempo. La única media neta mayor que 0 (CRASH500, stop 64,
  1440 min, +0,007 R) tiene un límite inferior de -0,179: no se distingue del azar.
- El veredicto no depende del spread supuesto: la revisión lo repitió con spread y swap a 0 y sigue sin
  ninguna variante positiva.
- **Limitaciones:** solo BOOM500 usa el spread real de MT5; en los demás se supone la misma fracción del
  precio **(supuesto)**. Los intervalos son optimistas por el solapamiento
  de operaciones (el stop de 64 rangos con 1440 minutos se solapa casi siempre).
- **Lo que no cubre:** entradas con ventaja de información distinta de las velas, ni gestión que cambie el
  tamaño con el tiempo. Si nada da ventaja, lo que sigue es una decisión de Miguel sobre el rumbo del proyecto.

## Resultado con la tendencia por fuerza en 1H y 15m (2026-12-18)
Mismos 60 días, 108 combinaciones. **8 ganan en los dos periodos**, antes ninguna. Las dos con
muestra suficiente: 15m, `directa`, take profit `liquidez`, 1H y 15m a favor (+0,56 USD en
elección, 54 operaciones; +2,19 en comprobación, 36) y 30m, `directa`, `liquidez`, 1H a favor
(pierde en comprobación: no cuenta). Las demás tienen menos de 30 operaciones en algún periodo.
- **Cuidado:** N y umbral se ajustaron con 40 momentos al azar de BOOM500 de esos mismos 60 días,
  así que la comprobación no es del todo limpia. Falta repetirlo con datos nuevos y en otros índices.
- La mejor combinación supera al 55 % de las series al azar en la comprobación: no se distingue de
  la suerte.

## Resultado del filtro de alineación (2026-11-30)
Mismos 60 días. **Ninguna de las 108 combinaciones gana en los dos periodos.**
- Exigir 1D y 4H a favor no mejora: midiendo todas las señales (take profit `2R`, sin límites en
  dinero ni comisión), en el periodo de comprobación el resultado medio es negativo en las 9
  combinaciones de entrada y temporalidad, y en varias con muy pocas operaciones (de 6 a 61).
- La mejor combinación en la elección usa este filtro (5m, `pullback`, `2R`): gana 1,37 USD en
  elección y pierde 2,40 en comprobación (9 operaciones).
- Alcance: solo prueba la tendencia **como la calcula el bot** (puntos de giro), que puede no
  coincidir con la que ve Miguel, y no mide su «fuerza».

## Tendencia por temporalidades (2026-12-02)
`python -m nexa temporalidades` mide, **activo por activo** (sin mezclar índices) y sin juicio, las
últimas 20 velas de 1D, 4H, 1H, 30m, 15m y 1m (1.359 muestras por activo, una por hora). El acuerdo
es el porcentaje de momentos en que dos temporalidades marcan el mismo signo de F; el azar es 50 %.
- **Se parecen entre sí 1H, 30m y 15m** en los 6 activos: 1H–30m 72-77 % y 30m–15m 73-75 %.
  Cada una coincide 65-74 % con la mayoría del resto.
- **4H** coincide 59-66 % con la mayoría y **1D** 51-56 %: se parecen poco a las demás.
- **1m** queda en torno al azar con todas (45-61 %). Su |F| medio (2,2-4,1) está inflado por los
  spikes, no indica más tendencia.
- Con 20 velas la eficiencia media es parecida de 1D a 15m (0,15-0,29): ninguna temporalidad
  intermedia tiene claramente más tendencia propia. El 1D es el más flojo en CRASH300N y CRASH500
  (ER 0,15-0,16; R² 0,24-0,36) y el más fuerte en BOOM300N y BOOM500 (|F| 0,69-0,70).
- Alcance: solo el signo de F con N = 20 y sin umbral de lateral (aún sin calibrar); las muestras
  del 1D se solapan mucho y los datos de 1m cubren solo 60 días.

## Tipo de contrato
> Histórico: hasta E1.3 el backtest usaba **multiplicadores** de Deriv; ahora usa MT5 por lotes (DEC-025).

Boom y Crash se operaban en Deriv con **multiplicadores**. La pérdida máxima de una
operación era el stake. Se usaba el multiplicador más bajo disponible. Consultado el 2026-11-30:
100 es el mínimo en BOOM1000 y CRASH500.
