# 5. Filtro de IA

> Estado: **Aprobada (IDEA-001 / DEC-004)**. Se implementará en la fase 2.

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

**Etiqueta:** 1 si la operación habría ganado y 0 si habría perdido, calculada con las mismas
reglas de stop loss y take profit del backtest.

## Cómo se comprueba si sirve
1. **Separación por fechas:** el modelo se entrena con los meses más antiguos y se evalúa en
   meses que **nunca ha visto** (validación *walk-forward*). Mezclar fechas daría resultados
   falsamente buenos.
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
- El modelo se reentrena cada mes **(supuesto)** con los datos nuevos (`python -m src entrenar`,
  tarea E2.4 del [Plan de trabajo](08-plan-de-trabajo.md)).
- El modelo nuevo solo sustituye al anterior si gana en el último mes que ninguno de los dos vio.
  Cada modelo se guarda con su fecha en `datos/modelos/` para poder volver atrás.

## Aprendizaje por refuerzo
> Estado: **Aprobado como experimento** (IDEA-011, DEC-026). Etapa 3 del
> [Plan de trabajo](08-plan-de-trabajo.md).

- **Qué:** un agente aprende probando en el simulador de MT5 y recibe una recompensa por el
  resultado de cada operación.
- **Alcance acotado:** no elige las entradas (eso es la estrategia y el filtro). Solo decide
  dentro de la operación, por ejemplo salir antes o mover el stop, o el tamaño del lote dentro de
  los límites de [riesgo](03-gestion-de-riesgo.md).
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
