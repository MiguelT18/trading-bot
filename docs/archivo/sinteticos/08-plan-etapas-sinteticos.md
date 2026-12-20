# Plan: etapas de los índices sintéticos (archivado)

> **Archivado (DEC-057).** Las etapas 1 a 3 quedaron cerradas sin ventaja (DEC-041) y la 5 la sustituye la etapa 9.

## Etapa 1 · Estrategia de spikes que gane en el backtest
Objetivo: una estrategia de cazar spikes (entrada `anticipada`, DEC-018) que gane, después de
costes, en los datos que nunca vio.

| Tarea | Qué hacer | Entrega |
|---|---|---|
| E1.1 | **Más historial.** Bajar 6 a 12 meses de velas de 1m de los 6 índices. Comprobar cuánto da la API de Deriv; si no basta, usar el historial de MT5 (`copy_rates_range` del paquete `MetaTrader5`) **(supuesto)** | Archivos en `datos/historico/` y los meses que cubren, en [Estrategia](02-estrategia.md) |
| E1.2 | **Tramos por fecha.** Partir el historial en entrenamiento (60 %), validación (20 %) y reserva (20 %), por orden de fecha **(supuesto)**. Fechas fijas en `config.yaml` | Opción de tramo en `python -m nexa backtest`; pruebas |
| E1.3 | **Simulador de MT5.** Cambiar el simulador de multiplicadores a lotes: tamaño de contrato, lote mínimo y paso, spread y swap de cada índice. Los valores se leen una vez de la terminal (`symbol_info`) y se guardan en `config.yaml`. Pasar [Riesgo](../../03-gestion-de-riesgo.md) de stake y multiplicador a lotes | `nexa/laboratorio/simulador.py` con costes de MT5; pruebas con casos a mano |
| E1.4 | **Referencia al azar.** Entradas al azar, con la misma frecuencia, stop y take profit que la estrategia | Columna «azar» en el informe del backtest |
| E1.5 | **Criterio de éxito escrito** antes de mirar resultados: ver «Criterio de paso» abajo. Se anota en [Estrategia](02-estrategia.md) | Texto en el documento |
| E1.6 | **Criterios de descarte de Miguel** (en [Estrategia](02-estrategia.md)): fuerza débil, lateralización con piso y techo, pullback demasiado perfecto, temporalidad mayor en contra. Cada uno como filtro que se puede activar o no | Filtros en `nexa/analisis/`, con pruebas |
| E1.8 | **Revisión de discrepancias.** Recalibrar N y umbral de la tendencia (DEC-024) con casos marcados por Miguel en el tramo de **entrenamiento** (los 40 casos actuales caen en la reserva) y revisar con él los casos en que su marca y la fórmula no coinciden. Se hace dentro de E1.12 | Ajuste de N y umbral (DEC-024) |
| E1.9 | **Test de ventaja del proceso.** Medir si la probabilidad de spike por vela de 1m cambia cerca de las zonas de liquidez, tras una barrida o según el tiempo desde el último spike: tasa de riesgo (*hazard*) por tramos, comparada con la general, con intervalos de confianza. Solo entrenamiento + validación. **Si no cambia, se informa a Miguel antes de seguir:** ninguna regla de velas tendrá ventaja | Tabla de tasas con intervalos en [Estrategia](02-estrategia.md) y veredicto |
| E1.14 | **Economía del activo.** Medir si comprar a intervalos fijos, sin reglas de velas, tiene esperanza positiva en R tras costes, en los 6 índices | Tabla y veredicto en [Estrategia](02-estrategia.md) |
| E1.10 | **Validación robusta.** Walk-forward con varias ventanas (por ejemplo, ajustar 4 meses, probar 1, avanzar 1) sobre entrenamiento + validación; resultados en R; intervalo bootstrap de la media en R por operación; contador de variantes probadas guardado en `datos/resultados/` y mostrado en el informe. La reserva sigue intacta | Opción walk-forward en `python -m nexa backtest`; pruebas |
| E1.11 | **Más datos.** Un año de velas de 1m de los 6 índices (DEC-040); ticks (`ticks_history` de Deriv) para resolver las velas en que se tocan stop y objetivo a la vez; varias lecturas del spread de MT5 a distintas horas y simular con esa distribución en vez de un valor fijo | Archivos en `datos/historico/`, spread en `config.yaml`, simulador con pruebas |
| E1.12 | **Limpiar variantes.** Quitar o fusionar las que dan resultados idénticos («esperar tras spike», filtros redundantes como «sin filtro» frente a «a favor de 1H» con `fuerza_debil`), hacer E1.8 y revisar por qué la entrada `anticipada` (la de Miguel) no sale arriba | Menos combinaciones en el informe; análisis en [Estrategia](02-estrategia.md) |
| E1.13 | **Riesgo e informe.** Tiempo máximo por operación y cierre antes de las 00:00 UTC para no pagar swap, como **variantes medidas**; el informe calcula el criterio de DEC-039 (R, bootstrap, caída en R, factor de recuperación, umbral según el nº de variantes) leyendo los valores de `config.yaml` | Columnas del criterio en el informe; pruebas |
| E1.7 | **Búsqueda acotada (la última, con el criterio de DEC-039).** Probar como mucho unas 30 combinaciones **(supuesto)** en entrenamiento, elegir 1 a 3 en validación y pasar **solo esas** por la reserva | Tabla de resultados en [Estrategia](02-estrategia.md) |

**Orden (DEC-040):** E1.1 a E1.6 están hechas. Siguen E1.9 → E1.10 → E1.11 → E1.12 (con E1.8) →
E1.13 y, al final, E1.7. E1.9 va primero porque, si la probabilidad de spike no cambia con lo que mira
la estrategia, ninguna búsqueda de combinaciones tiene sentido. La estrategia se diseña con BOOM500,
pero la validación usa los 6 índices (matiza DEC-036).

**Criterio de paso (aprobado por Miguel el 2026-12-19, DEC-039, sustituye a DEC-038; detalle en [Estrategia](02-estrategia.md#criterio-de-éxito-de-la-etapa-1-dec-039)):**
resultados en R; beneficio neto positivo tras costes fuera de muestra (walk-forward) y en la reserva;
ventaja sobre el azar fuera de muestra (95 %, o 99 % con más de 20 variantes, y bootstrap con límite
inferior mayor que 0); al menos 100 operaciones fuera de muestra y 30 en la reserva; caída máxima de
20R o menos y factor de recuperación de 1 o más.
**Si no se cumple:** se informa a Miguel. No se pasa a la IA para «arreglar» una estrategia sin
ventaja: el filtro solo puede mejorar algo que ya funciona.

## Etapa 2 · Filtro de IA con aprendizaje automático
Objetivo: que LightGBM descarte las señales flojas de la estrategia de la etapa 1 (DEC-004).
Detalle en [Filtro de IA](05-filtro-ia.md). **Solo se empieza si E1.9 y E1.10 muestran algo de
ventaja** (DEC-040).

| Tarea | Qué hacer | Entrega |
|---|---|---|
| E2.1 | **Diario de señales:** guardar **todas** las señales brutas, antes de las reglas de riesgo (unas 1.600 en la mejor combinación, no solo las ~40 aceptadas), con sus características y su resultado en R | `datos/resultados/senales.csv` |
| E2.2 | **Entrenamiento walk-forward con purga y embargo:** entrenar con los meses antiguos, probar en el mes siguiente y avanzar, sin operaciones de entrenamiento que se solapen en el tiempo con las de prueba. Regresión logística como modelo base para comparar con LightGBM; probabilidades calibradas; importancia de cada característica | `nexa/ia/` con pruebas |
| E2.3 | **Comparación** estrategia sola vs estrategia + IA en meses no vistos, y elección del umbral de nota | Tabla en [Filtro de IA](05-filtro-ia.md) |
| E2.4 | **Reentrenamiento periódico:** comando que reentrena con los datos nuevos (mensual **(supuesto)**) y solo sustituye el modelo si mejora en el último mes no visto | `python -m nexa entrenar`; modelos fechados en `datos/modelos/` |

**Criterio de paso:** con la IA, el beneficio neto o la caída máxima mejoran en los meses no vistos.
**Si no mejora:** el filtro queda apagado y se sigue con la estrategia sola.

## Etapa 3 · Aprendizaje por refuerzo (experimento)
Objetivo: comprobar si un agente de refuerzo mejora decisiones acotadas. **No sustituye** a la
estrategia ni al filtro. Detalle en [Filtro de IA](05-filtro-ia.md#aprendizaje-por-refuerzo).

| Tarea | Qué hacer | Entrega |
|---|---|---|
| E3.1 | **Entorno de simulación** sobre el simulador de MT5: el agente solo decide dentro de la operación (salir antes, mover el stop) o el tamaño del lote dentro de los límites de riesgo | `nexa/ia/refuerzo/` con pruebas |
| E3.2 | **Entrenamiento y comparación** con la etapa 2 en meses no vistos | Tabla en [Filtro de IA](05-filtro-ia.md) |
| E3.3 | **Ajuste de vez en cuando:** si sirve, se reentrena con menos frecuencia que el filtro (trimestral **(supuesto)**) | Comando y registro de versiones |

**Criterio de paso:** mejora a la etapa 2 en meses no vistos. **Si no:** se descarta y se anota el motivo.

## Etapa 5 · Estilo largo plazo (holdear varios días)
Objetivo: añadir un segundo estilo, elegible en el perfil, que busque entradas para mantener días.

| Tarea | Qué hacer | Entrega |
|---|---|---|
| E5.1 | **Reglas del estilo** con Miguel: temporalidades (1D y 4H **(supuesto)**), entrada, stop, objetivo y cuándo cerrar | Sección nueva en [Estrategia](02-estrategia.md) |
| E5.2 | **Varios años de velas diarias y de 4H**, porque salen pocas operaciones | Datos y periodo cubierto |
| E5.3 | **Backtest con swap** de cada noche y las mismas reglas de tramos y referencia al azar | Resultados en [Estrategia](02-estrategia.md) |
| E5.4 | **IA del estilo:** reutilizar el filtro de la etapa 2, con datos de spikes como característica si ayuda | Comparación en [Filtro de IA](05-filtro-ia.md) |
| E5.5 | **Prueba en demo** en manual y después en automático | Resultados en [Estado](../../estado.md) |

**Criterio de paso:** el mismo de la etapa 1, con un mínimo de operaciones que Miguel fija en E5.1,
porque con pocas operaciones la suerte pesa más.
