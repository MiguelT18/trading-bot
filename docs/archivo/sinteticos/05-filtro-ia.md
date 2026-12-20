# 5. Filtro de IA

> **Archivado (DEC-057):** índices sintéticos Boom y Crash. No describe el proyecto actual; los comandos y archivos que cita pueden no existir.

> Estado: **Aprobada (IDEA-001 / DEC-004)**. Se implementará en la etapa 2, **solo si E1.9 y E1.10**
> **muestran algo de ventaja** (DEC-040): el filtro mejora una estrategia con ventaja, no la crea.

## Idea
La IA **no sustituye** a la estrategia de estructura y liquidez: actúa como **filtro**.
1. La estrategia genera una señal (compra en Boom o venta en Crash).
2. El modelo le da una **nota de 0 a 100**: la probabilidad estimada de que la operación
   llegue al take profit antes que al stop loss.
3. Solo se opera (o se avisa) si la nota supera un **umbral** (inicial: 60 **(supuesto)**).

## Modelo
- **LightGBM** (gradient boosting). Funciona bien con pocos datos, entrena en segundos en un
  ordenador normal y permite ver qué datos pesan más en cada decisión.
- Se reentrena periódicamente (p. ej., cada mes) con datos nuevos.

## Datos que usa en cada señal (características)
- Tendencia en 1H y 15m (alcista, bajista o sin tendencia clara) y si la señal va a su favor.
- Temporalidad de la liquidez (30m, 15m o 5m) y cuántos mínimos o máximos casi iguales la forman.
- Profundidad de la barrida (cuánto perforó la mecha) y fuerza del cierre de vuelta.
- Variante de entrada (`directa`, `pullback` o `anticipada`) y distancia al stop y al take profit.
- Volatilidad reciente (rango típico de vela).
- Velas transcurridas desde el último spike o caída.
- Hora del día y día de la semana.
- Índice (BOOM1000, CRASH1000...) y dirección de la señal.
- Distancia a la zona de liquidez y profundidad de la barrida, en rangos típicos.
- Tiempo desde el último spike y pendiente de la deriva desde ese spike.
- Distancia al stop en R y spread en el momento de la señal.

**Datos de entrenamiento:** **todas** las señales brutas, antes de las reglas de riesgo (unas 1.600 en
la mejor combinación), no solo las ~40 que se aceptan. Con 40 el modelo no puede aprender nada.

**Etiqueta:** el resultado en **R** (1R = pérdida hasta el stop con spread), calculado con las mismas
reglas de stop loss, take profit y costes del backtest. También se guarda 1/0 (ganó o perdió), pero la
R distingue una operación que gana poco de una que gana mucho.

## Cómo se comprueba si sirve
1. **Separación por fechas:** el modelo se entrena con los meses más antiguos y se evalúa en
   meses que **nunca ha visto** (validación *walk-forward*). Mezclar fechas daría resultados
   falsamente buenos. Con **purga y embargo**: se quitan del entrenamiento las operaciones que
   siguen abiertas cuando empieza el periodo de prueba, y se deja un margen tras él.
   - **Modelo base:** una regresión logística con las mismas características. LightGBM solo vale si
     la supera.
   - **Probabilidades calibradas:** una nota de 60 debe significar que gana unas 6 de cada 10.
   - **Importancia de cada característica**, para ver en qué se fija y detectar fugas de futuro.
2. **Comparación lado a lado** en esos meses no vistos, con las mismas reglas de riesgo:

   | Métrica | Estrategia sola | Estrategia + IA |
   |---|---|---|
   | Nº de operaciones | | |
   | % de aciertos | | |
   | Beneficio neto | | |
   | Peor racha / máxima caída | | |

3. **Criterio de aceptación:** la IA se activa solo si mejora el beneficio neto o reduce
   claramente la caída máxima en el periodo no visto. Si no, queda **desactivada**
   (`ia.activa: false`) y se documenta el resultado.

## Reentrenamiento periódico
- El modelo se reentrena cada mes **(supuesto)** con los datos nuevos (`python -m nexa entrenar`,
  tarea E2.4 del [Plan de trabajo](../../08-plan-de-trabajo.md)).
- El modelo nuevo solo sustituye al anterior si gana en el último mes que ninguno de los dos vio.
  Cada modelo se guarda con su fecha en `datos/modelos/` para poder volver atrás.

## Aprendizaje por refuerzo
> Estado: **Aprobado como experimento** (IDEA-011, DEC-026). Etapa 3 del
> [Plan de trabajo](../../08-plan-de-trabajo.md).

- **Qué:** un agente aprende probando en el simulador de MT5 y recibe una recompensa por el
  resultado de cada operación.
- **Alcance acotado:** no elige las entradas (eso es la estrategia y el filtro). Solo decide
  dentro de la operación, por ejemplo salir antes o mover el stop, o el tamaño del lote dentro de
  los límites de [riesgo](../../03-gestion-de-riesgo.md).
- **Por qué acotado:** en datos generados al azar, el refuerzo es lo que más fácil aprende
  patrones que no existen. Cuantas menos decisiones tome, menos puede sobreajustarse.
- **Cómo se mide:** igual que el filtro, en meses no vistos, contra la etapa 2. Si no mejora, se
  descarta.
- **Frecuencia:** se reentrena de vez en cuando (trimestral **(supuesto)**), con menos frecuencia
  que el filtro.

## Expectativa realista
Como Boom y Crash se generan con números aleatorios, es muy posible que la IA **no encuentre
patrones útiles**. Donde más puede aportar es en **evitar entradas malas** (por ejemplo, en
momentos de volatilidad extrema), lo que reduciría pérdidas aunque no aumente los aciertos.
