# 8. Plan de trabajo

> Aprobado por Miguel el 2026-12-18 (DEC-025 a DEC-030). Este documento dice **qué se hace, en
> qué orden y cuándo se pasa a la etapa siguiente**. El avance real está en [Estado](estado.md).

## Objetivo
Un agente de trading que el usuario configura a su medida ([Personalización](09-personalizacion.md))
y que opera en **MT5 por lotes**, en modo **automático** o **manual**
([Modos](04-modos-de-funcionamiento.md)). Se empieza con el estilo **cazar spikes intradía** y,
cuando esté validado, se añade el estilo **largo plazo (holdear varios días)**.

## Cómo se usa
- Este documento es el **qué**: etapas, tareas (`E1.1`, `E1.2`...) y criterios de paso.
- El **cómo** (ciclo de trabajo en loop, sprints, revisión por otro agente) está en
  [Proceso de trabajo](10-proceso-de-trabajo.md).
- El **estado de cada tarea** solo se lleva en el [Tablero](tablero.md).
- Si un criterio de paso no se cumple, los agentes paran y deciden Miguel.

## Reglas que valen para todas las etapas
- **Datos separados por fechas** en tres tramos (DEC-026): **entrenamiento** (se ajusta todo),
  **validación** (se eligen variantes) y **reserva final** (se usa **una sola vez**, al cerrar la
  etapa). Nunca se ajusta nada con la reserva. Si se mira dos veces, deja de valer y hace falta
  historial nuevo.
- **Referencia al azar:** cada resultado se compara con entradas al azar con el mismo stop, take
  profit y costes. Ganar a la referencia es lo que demuestra ventaja, no solo ganar dinero.
- **Costes de MT5** en todos los cálculos: spread, swap y lote mínimo (DEC-025).
- **Pocas variantes:** cada combinación nueva aumenta la probabilidad de encontrar una ganadora
  por casualidad. Se apunta cuántas se probaron junto a cada resultado.
- **Solo demo** hasta que Miguel decida lo contrario (DEC-003).

## Etapa 1 · Estrategia de spikes que gane en el backtest
Objetivo: una estrategia de cazar spikes (entrada `anticipada`, DEC-018) que gane, después de
costes, en los datos que nunca vio.

| Tarea | Qué hacer | Entrega |
|---|---|---|
| E1.1 | **Más historial.** Bajar 6 a 12 meses de velas de 1m de los 6 índices. Comprobar cuánto da la API de Deriv; si no basta, usar el historial de MT5 (`copy_rates_range` del paquete `MetaTrader5`) **(supuesto)** | Archivos en `datos/historico/` y los meses que cubren, en [Estrategia](02-estrategia.md) |
| E1.2 | **Tramos por fecha.** Partir el historial en entrenamiento (60 %), validación (20 %) y reserva (20 %), por orden de fecha **(supuesto)**. Fechas fijas en `config.yaml` | Opción de tramo en `python -m src backtest`; pruebas |
| E1.3 | **Simulador de MT5.** Cambiar el simulador de multiplicadores a lotes: tamaño de contrato, lote mínimo y paso, spread y swap de cada índice. Los valores se leen una vez de la terminal (`symbol_info`) y se guardan en `config.yaml`. Pasar [Riesgo](03-gestion-de-riesgo.md) de stake y multiplicador a lotes | `src/backtest/simulador.py` con costes de MT5; pruebas con casos a mano |
| E1.4 | **Referencia al azar.** Entradas al azar, con la misma frecuencia, stop y take profit que la estrategia | Columna «azar» en el informe del backtest |
| E1.5 | **Criterio de éxito escrito** antes de mirar resultados: ver «Criterio de paso» abajo. Se anota en [Estrategia](02-estrategia.md) | Texto en el documento |
| E1.6 | **Criterios de descarte de Miguel** (en [Estrategia](02-estrategia.md)): fuerza débil, lateralización con piso y techo, pullback demasiado perfecto, temporalidad mayor en contra. Cada uno como filtro que se puede activar o no | Filtros en `src/estrategia/`, con pruebas |
| E1.7 | **Búsqueda acotada.** Probar como mucho unas 30 combinaciones **(supuesto)** en entrenamiento, elegir 1 a 3 en validación y pasar **solo esas** por la reserva | Tabla de resultados en [Estrategia](02-estrategia.md) |
| E1.8 | **Revisión de discrepancias (opcional).** Si la tendencia falla mucho, revisar con Miguel solo los casos en que su marca y la fórmula no coinciden | Ajuste de N y umbral (DEC-024) |

**Criterio de paso (aprobado por Miguel el 2026-12-19, DEC-039, sustituye a DEC-038; detalle en [Estrategia](02-estrategia.md#criterio-de-éxito-de-la-etapa-1-dec-039)):**
resultados en R; beneficio neto positivo tras costes fuera de muestra (walk-forward) y en la reserva;
ventaja sobre el azar fuera de muestra (95 %, o 99 % con más de 20 variantes, y bootstrap con límite
inferior mayor que 0); al menos 100 operaciones fuera de muestra y 30 en la reserva; caída máxima de
20R o menos y factor de recuperación de 1 o más.
**Si no se cumple:** se informa a Miguel. No se pasa a la IA para «arreglar» una estrategia sin
ventaja: el filtro solo puede mejorar algo que ya funciona.

## Etapa 2 · Filtro de IA con aprendizaje automático
Objetivo: que LightGBM descarte las señales flojas de la estrategia de la etapa 1 (DEC-004).
Detalle en [Filtro de IA](05-filtro-ia.md).

| Tarea | Qué hacer | Entrega |
|---|---|---|
| E2.1 | **Diario de señales:** guardar cada señal del backtest con sus características y si habría ganado | `datos/resultados/senales.csv` |
| E2.2 | **Entrenamiento walk-forward:** entrenar con los meses antiguos, probar en el mes siguiente y avanzar | `src/ia/` con pruebas |
| E2.3 | **Comparación** estrategia sola vs estrategia + IA en meses no vistos, y elección del umbral de nota | Tabla en [Filtro de IA](05-filtro-ia.md) |
| E2.4 | **Reentrenamiento periódico:** comando que reentrena con los datos nuevos (mensual **(supuesto)**) y solo sustituye el modelo si mejora en el último mes no visto | `python -m src entrenar`; modelos fechados en `datos/modelos/` |

**Criterio de paso:** con la IA, el beneficio neto o la caída máxima mejoran en los meses no vistos.
**Si no mejora:** el filtro queda apagado y se sigue con la estrategia sola.

## Etapa 3 · Aprendizaje por refuerzo (experimento)
Objetivo: comprobar si un agente de refuerzo mejora decisiones acotadas. **No sustituye** a la
estrategia ni al filtro. Detalle en [Filtro de IA](05-filtro-ia.md#aprendizaje-por-refuerzo).

| Tarea | Qué hacer | Entrega |
|---|---|---|
| E3.1 | **Entorno de simulación** sobre el simulador de MT5: el agente solo decide dentro de la operación (salir antes, mover el stop) o el tamaño del lote dentro de los límites de riesgo | `src/ia/refuerzo/` con pruebas |
| E3.2 | **Entrenamiento y comparación** con la etapa 2 en meses no vistos | Tabla en [Filtro de IA](05-filtro-ia.md) |
| E3.3 | **Ajuste de vez en cuando:** si sirve, se reentrena con menos frecuencia que el filtro (trimestral **(supuesto)**) | Comando y registro de versiones |

**Criterio de paso:** mejora a la etapa 2 en meses no vistos. **Si no:** se descarta y se anota el motivo.

## Etapa 4 · Personalización y modos automático y manual
Objetivo: que el usuario elija cómo opera el agente y que pueda pasar de automático a manual.
Especificación en [Personalización](09-personalizacion.md) y [Modos](04-modos-de-funcionamiento.md).

| Tarea | Qué hacer | Entrega |
|---|---|---|
| E4.1 | **Perfil de usuario** en `config.yaml` (sección `perfil`), validado al arrancar | `src/perfil.py` con pruebas |
| E4.2 | **Explicación de cada señal:** el «por qué» como una lista de pasos, cada uno con su frase corta **y lo que se dibujaría** (zona, línea, nivel o marca, con su temporalidad, sus velas y sus precios), a partir de los datos de la señal (tendencia, liquidez, barrida, nota de la IA). Así el gráfico de la etapa 7 la puede dibujar sin cambiar nada | Explicación en JSON y su texto para el aviso, con pruebas |
| E4.3 | **Modo manual:** el aviso llega al celular (ntfy) con entrada, stop, take profit, lote y el por qué; el usuario acepta o rechaza | Avisos con botones de ntfy; registro de la respuesta |
| E4.4 | **Conexión con MT5:** leer cuenta y posiciones, comprobar que es **demo** y abrir o cerrar órdenes | `src/api/mt5.py` con pruebas simuladas |
| E4.5 | **Modo automático y cambio de modo** sin reiniciar, también desde el celular | Comando o aviso de ntfy para cambiar de modo |
| E4.6 | **Prueba en demo:** 1 a 2 semanas en manual y después 1 a 2 en automático | Resultados en [Estado](estado.md) |
| E4.7 | **Aviso de versión nueva:** al arrancar, si la versión cambió desde la última ejecución, el agente manda por ntfy un resumen de las novedades sacado de la sección del [CHANGELOG](../CHANGELOG.md) (DEC-033) | Aviso con pruebas |

**Criterio de paso:** en demo, los resultados se parecen a los del backtest y no hay fallos de
órdenes ni operaciones duplicadas.

## Etapa 5 · Estilo largo plazo (holdear varios días)
Objetivo: añadir un segundo estilo, elegible en el perfil, que busque entradas para mantener días.

| Tarea | Qué hacer | Entrega |
|---|---|---|
| E5.1 | **Reglas del estilo** con Miguel: temporalidades (1D y 4H **(supuesto)**), entrada, stop, objetivo y cuándo cerrar | Sección nueva en [Estrategia](02-estrategia.md) |
| E5.2 | **Varios años de velas diarias y de 4H**, porque salen pocas operaciones | Datos y periodo cubierto |
| E5.3 | **Backtest con swap** de cada noche y las mismas reglas de tramos y referencia al azar | Resultados en [Estrategia](02-estrategia.md) |
| E5.4 | **IA del estilo:** reutilizar el filtro de la etapa 2, con datos de spikes como característica si ayuda | Comparación en [Filtro de IA](05-filtro-ia.md) |
| E5.5 | **Prueba en demo** en manual y después en automático | Resultados en [Estado](estado.md) |

**Criterio de paso:** el mismo de la etapa 1, con un mínimo de operaciones que Miguel fija en E5.1,
porque con pocas operaciones la suerte pesa más.

## Etapa 7 · Zentora: gráfico de velas con chat de IA
Objetivo: la visión de [Zentora](01-vision-general.md#visión-zentora). Puede empezar cuando la
etapa 4 esté hecha, a la par que la 5. Detalle en IDEA-014.

| Tarea | Qué hacer | Entrega |
|---|---|---|
| E7.1 | **Diseño:** pantallas, cómo llega el motor en C++ a la pantalla (app de escritorio o navegador con WebAssembly **(supuesto)**) y cómo habla con el agente en Python | Documento de diseño en `docs/`, aprobado por Miguel |
| E7.2 | **Motor de velas en C++:** velas en vivo de los activos del agente, cambio de temporalidad, zoom y desplazamiento fluidos | Motor con pruebas y una demo que se puede abrir |
| E7.3 | **Herramientas de dibujo** que el agente controla: zonas, líneas, niveles, flechas y textos, a partir de la explicación de E4.2 | Dibujos sobre el gráfico, con pruebas |
| E7.4 | **Chat al lado del gráfico:** un modelo de lenguaje explica la señal paso a paso y cada paso se dibuja a la vez | Chat sincronizado con los dibujos |
| E7.5 | **Guía del trader:** el usuario pregunta sobre lo que ve en el gráfico y la IA responde marcando en él | Preguntas y respuestas con dibujos |
| E7.6 | **Prueba con Miguel** en demo, en modo manual | Ajustes y resultados en [Estado](estado.md) |
| E7.7 | **Notas de versión en la interfaz:** panel «Novedades» que muestra las secciones del CHANGELOG; al abrir la app tras una actualización aparece solo con lo nuevo, y un punto marca las notas sin leer (DEC-033) | Panel con pruebas |
| E7.8 | **Acceso con Supabase:** una sola pantalla de «Iniciar sesión» con usuario y contraseña; el registro público está desactivado en Supabase. Como Supabase inicia sesión con correo, cada usuario tiene un correo interno derivado de su usuario (por ejemplo `e136928@usuarios.zentora`) **(supuesto)** y la app lo traduce (DEC-034) | Inicio de sesión con pruebas |
| E7.9 | **Solicitud de acceso:** formulario con nombre completo y correo que se guarda en una tabla `solicitudes` (RLS: el público solo puede insertar), con límite de envíos y captcha **(supuesto)**. Miguel revisa cada solicitud y la acepta o la rechaza. Tabla y reglas ya preparadas en [`supabase/migrations/0001_acceso.sql`](../supabase/migrations/0001_acceso.sql) | Formulario y tabla con pruebas |
| E7.10 | **Alta de un usuario aceptado:** un script de administración (con la clave de servicio, nunca dentro de la app) genera el usuario `e` + 6 dígitos (como `e136928`) y la contraseña `LLLL-DDD` (4 letras mayúsculas o minúsculas, guion y 3 dígitos, como `UdDX-633`) con un generador criptográfico (`secrets`), crea la cuenta y se la entrega a la persona. Ya hecho en [`scripts/alta_usuario.py`](../scripts/alta_usuario.py) | Script con pruebas |

**Seguridad del inicio de sesión (DEC-035):** cada usuario recibe su propia contraseña aleatoria
con el formato `LLLL-DDD` y no se le obliga a cambiarla. Como ese formato tiene unos 33 bits de
azar, el inicio de sesión se bloquea un rato tras varios intentos fallidos (parte de E7.8).

**Criterio de paso:** Miguel lo usa en demo y entiende cada entrada solo con el gráfico y el chat.

## Etapa 6 · Dinero real
Solo si Miguel lo decide, con importes pequeños y las reglas de [riesgo](03-gestion-de-riesgo.md).
Antes hay que cerrar los puntos de «Por comprobar» de [Estado](estado.md).
