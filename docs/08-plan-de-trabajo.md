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

## Rumbo actual (DEC-041, 2026-12-19)
La **predicción de entradas está cerrada**: no apareció ventaja (E1.9 y E1.14, en
[Estrategia](02-estrategia.md)). El trabajo sigue en la **etapa 7** (Zentora y guía al trader). Las
etapas 1 a 3 quedan cerradas sin cumplir su criterio de paso y las 4 a 6, en pausa. El resto de este
documento se conserva como registro; lo que las tareas E7 toman de la etapa 4 (como E4.2) se define en E7.1.

**Etapa 8 (DEC-049, 2026-12-19):** la predicción de entradas se reabre **solo en BTC** (BTCUSDT perpetuo de
Binance), con las mismas reglas de medición. Boom y Crash siguen cerrados; Zentora sigue como guía de riesgo.
El modo automático vuelve como meta, condicionada a que haya ventaja demostrada (E8.6).

**Etapa 8 cerrada (DEC-054, 2026-12-19):** la señal del público no se confirmó en la reserva. E8.5 a E8.7 se
cancelan.

## Etapa 1 · Estrategia de spikes que gane en el backtest
Objetivo: una estrategia de cazar spikes (entrada `anticipada`, DEC-018) que gane, después de
costes, en los datos que nunca vio.

| Tarea | Qué hacer | Entrega |
|---|---|---|
| E1.1 | **Más historial.** Bajar 6 a 12 meses de velas de 1m de los 6 índices. Comprobar cuánto da la API de Deriv; si no basta, usar el historial de MT5 (`copy_rates_range` del paquete `MetaTrader5`) **(supuesto)** | Archivos en `datos/historico/` y los meses que cubren, en [Estrategia](02-estrategia.md) |
| E1.2 | **Tramos por fecha.** Partir el historial en entrenamiento (60 %), validación (20 %) y reserva (20 %), por orden de fecha **(supuesto)**. Fechas fijas en `config.yaml` | Opción de tramo en `python -m nexa backtest`; pruebas |
| E1.3 | **Simulador de MT5.** Cambiar el simulador de multiplicadores a lotes: tamaño de contrato, lote mínimo y paso, spread y swap de cada índice. Los valores se leen una vez de la terminal (`symbol_info`) y se guardan en `config.yaml`. Pasar [Riesgo](03-gestion-de-riesgo.md) de stake y multiplicador a lotes | `nexa/laboratorio/simulador.py` con costes de MT5; pruebas con casos a mano |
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

## Etapa 4 · Personalización y modos automático y manual
Objetivo: que el usuario elija cómo opera el agente y que pueda pasar de automático a manual.
Especificación en [Personalización](09-personalizacion.md) y [Modos](04-modos-de-funcionamiento.md).

| Tarea | Qué hacer | Entrega |
|---|---|---|
| E4.1 | **Perfil de usuario** en `config.yaml` (sección `perfil`), validado al arrancar | `nexa/perfil.py` con pruebas |
| E4.2 | **Explicación de cada señal:** el «por qué» como una lista de pasos, cada uno con su frase corta **y lo que se dibujaría** (zona, línea, nivel o marca, con su temporalidad, sus velas y sus precios), a partir de los datos de la señal (tendencia, liquidez, barrida, nota de la IA). Así el gráfico de la etapa 7 la puede dibujar sin cambiar nada | Explicación en JSON y su texto para el aviso, con pruebas |
| E4.3 | **Modo manual:** el aviso llega al celular (ntfy) con entrada, stop, take profit, lote y el por qué; el usuario acepta o rechaza | Avisos con botones de ntfy; registro de la respuesta |
| E4.4 | **Conexión con MT5:** leer cuenta y posiciones, comprobar que es **demo** y abrir o cerrar órdenes | `nexa/mercado/mt5.py` con pruebas simuladas |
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
| E7.2 | **Gráfico en el navegador** (DEC-044): velas en vivo de los 6 índices con Lightweight Charts, cambio de temporalidad, zoom y desplazamiento, interfaz en Next.js (`zentora/`) y API en Python (DEC-045) | `python -m nexa servir` y `npm run dev` en `zentora/`, con pruebas |
| E7.3-a | **Líneas de la operación y ficha de riesgo:** el usuario coloca entrada, stop y objetivo y ve pérdida, costes, lote máximo y avisos | Panel en `zentora/` y `nexa/riesgo/ficha.py`, con pruebas |
| E7.3 | **Dibujos automáticos:** zonas, barridas y tendencia sobre el gráfico | `nexa/analisis/dibujos.py` y la app, con pruebas |
| E7.3-d | **Dibujos que pide el chat** (líneas, flechas y textos), junto con E7.4, a partir de la explicación de E4.2 | Dibujos sobre el gráfico, con pruebas |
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

## Etapa 8 · BTC en Binance
Objetivo: saber si en BTC existe una ventaja medible y, solo si existe, llevarla hasta que Nexa opere sola.
Diseño, costes y reglas en [BTC en Binance](12-btc-binance.md). Mismas reglas que todas las etapas, con los
costes de Binance (comisión y funding) en lugar de los de MT5.

| Tarea | Qué hacer | Entrega |
|---|---|---|
| E8.1 | **Datos:** velas de 5m de BTCUSDT perpetuo desde 2020-01 y tasas de funding, de data.binance.vision (sin cuenta ni claves). Tramos por fecha propios en `config.yaml` (`binance`) | `python -m nexa descargar-binance`; archivos en `datos/historico/`; pruebas |
| E8.2 | **Costes de Binance:** comisión por lado, deslizamiento **(supuesto)** y funding real cada 8 h, en R | Funciones de costes con pruebas a mano |
| E8.3 | **Medición base** (como E1.9 y E1.14), solo entrenamiento + validación: (a) ¿comprar o vender a intervalos fijos, sin reglas, tiene esperanza bruta y neta? (b) ¿cambia la probabilidad de que el precio recorra un tramo a favor antes que en contra según la tendencia (estructura), la cercanía a zonas de liquidez y las barridas? | `python -m nexa btc`; tablas y veredicto en [BTC en Binance](12-btc-binance.md#resultados) |
| E8.4 | **Backtest de reglas** en 1H y 4H (aprobado por Miguel tras E8.3): giro, continuación y ruptura de liquidez ([reglas](12-btc-binance.md#reglas-de-e84-escritas-antes-de-mirar-resultados-2026-12-19)), walk-forward en R con varias ventanas, contra el azar, contando variantes; al final, la reserva una vez | `python -m nexa btc-reglas`; resultados frente al criterio |
| E8.4-b | **Las entradas de Miguel en BTC** (anticipada y pullback) en 1H y 4H, con el umbral del 99 % ([reglas](12-btc-binance.md#reglas-de-e84-b-las-entradas-de-miguel-escritas-antes-de-mirar-resultados-2026-12-19)) | `python -m nexa btc-entradas`; resultados frente al criterio |
| E8.8 | **Datos que no son precio** (DEC-050): métricas de 5m de futuros de Binance desde 2020-09 (interés abierto, ratios de largos y cortos de los grandes y de todas las cuentas, volumen comprador frente a vendedor), de data.binance.vision. Las liquidaciones no tienen histórico público: el interés abierto que cae de golpe hace de aproximación **(supuesto)** | Datos en `datos/historico/`; pruebas |
| E8.9 | **Calendario macro de EE. UU.:** decisiones de la Fed (14:00 hora de Nueva York) e IPC y empleo (08:30), de las páginas oficiales de la Fed y del BLS, desde 2019 | Calendario con fuentes y pruebas |
| E8.10 | **¿Cambian el movimiento?** Como E8.3 pero a escala de 1H: ¿llega antes a +2 rangos típicos de 1H que a −2, en 24 h?, según funding, interés abierto, ratios, volumen comprador y cercanía a un dato macro, con percentiles de los 30 días anteriores (sin mirar el futuro) | Tabla y veredicto en [BTC en Binance](12-btc-binance.md#resultados) |
| E8.11 | **Combinar con LightGBM:** precio, liquidez, datos de Binance y calendario como características; walk-forward (entrena con lo anterior, prueba 3 meses); opera si la probabilidad pasa de un umbral, con stop y objetivo iguales al recorrido medido; en R tras costes, contra el azar y con el criterio de DEC-039 | `python -m nexa btc-ia`; resultados frente al criterio |
| E8.12 | **Último intento (DEC-052):** la señal del público como regla en 4H ([reglas](12-btc-binance.md#reglas-de-e812-la-señal-del-público-en-4h-escritas-antes-de-mirar-resultados-2026-12-19)) | `python -m nexa btc-publico`; resultado frente al criterio |
| E8.13 | **Control de tendencia (DEC-053):** la señal del público frente a compras al azar tras subidas de 24 h | `python -m nexa btc-tendencia`; aprobado o no |
| E8.14 | **Comando de la reserva de BTC:** evalúa el criterio propuesto una sola vez; por defecto solo ensaya. No abre la reserva | `python -m nexa btc-reserva`; pruebas; el ensayo reproduce E8.13 |
| E8.15 | **Miedo y codicia (DEC-055):** ¿anticipa movimientos de BTC tras costes? Una sola regla ([reglas](12-btc-binance.md#reglas-de-e815-el-índice-de-miedo-y-codicia-escritas-antes-de-mirar-resultados-2026-12-20)) | `python -m nexa btc-miedo`; aprobado o no |
| E8.5 | **Nexa propone, Miguel decide:** propuestas de entrada de BTC en Zentora con su ficha de riesgo; marcadas como experimento mientras E8.4 no pase el criterio | Propuestas en la app, con pruebas |
| E8.6 | **Opera sola en la testnet** de Binance unas semanas, solo si E8.4 cumple el criterio | Resultados en [Estado](estado.md) frente al backtest |
| E8.7 | **Dinero real**, solo si Miguel lo decide: poco capital y límite de pérdida diario | Decisión de Miguel |

**Criterio de paso:** el de DEC-039 con costes de Binance: beneficio neto en R fuera de muestra y en la
reserva, ventaja sobre el azar (95 %, o 99 % con más de 20 variantes) con bootstrap, al menos 100
operaciones fuera de muestra y 30 en la reserva, caída de 20R o menos y factor de recuperación de 1 o más.
**Si E8.3 no muestra nada,** se para y se avisa a Miguel. **Orden (DEC-050):** E8.4 no encontró ventaja; siguen
E8.8 a E8.11 y solo con ventaja se pasa a E8.5. Noticias y posts de X, después (IDEA-017). Al terminar BTC, el
análisis fundamental se hace general para cualquier activo (DEC-051, IDEA-018): primero como contexto en Zentora y,
para entradas, validado activo por activo.

## Etapa 9 · Seguimiento de tendencia en varios mercados
Objetivo: saber si la regla clásica de tendencia, en una cesta fija de mercados, gana tras costes (DEC-056).
Reglas, costes y criterio en [Tendencia en varios mercados](13-tendencia-multiactivo.md).

| Tarea | Qué hacer | Entrega |
|---|---|---|
| E9.1 | **Regla publicada, sin optimizar**, en 13 mercados, solo con el descubrimiento (hasta 2024-12) | `python -m nexa descargar-multiactivo` y `python -m nexa multiactivo`; aprobado o no |

**Criterio de paso:** el de [E9.1](13-tendencia-multiactivo.md#periodos-y-criterio), todo a la vez. **Si falla,** se
cierra la etapa 9. **Si aprueba,** se escribe el criterio de la reserva y Miguel decide si se abre.

**Cerrada (2026-12-20):** E9.1 no aprueba (Sharpe 0,17 y peor caída del 60 %).

## Etapa 6 · Dinero real
Solo si Miguel lo decide, con importes pequeños y las reglas de [riesgo](03-gestion-de-riesgo.md).
Antes hay que cerrar los puntos de «Por comprobar» de [Estado](estado.md).
