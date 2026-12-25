# 8. Plan de trabajo

> Aprobado por Miguel el 2026-12-18 (DEC-025 a DEC-030). Este documento dice **qué se hace, en
> qué orden y cuándo se pasa a la etapa siguiente**. El avance real está en [Estado](estado.md).

## Objetivo
Rentabilidad con **seguimiento de tendencia en varios mercados reales** (DEC-057). **Zentora** muestra esos mercados y
ayuda a calcular el riesgo; si la estrategia funciona, se abre a los traders que Miguel acepte.

El primer intento (etapa 9, E9.1) **no aprobó**, así que hoy no hay ventaja demostrada. El camino es ir de la guía al
automático en 4 pasos (DEC-064, [etapa 12](#etapa-12--de-la-guía-al-automático)).

## Cómo se usa
- Este documento es el **qué**: etapas, tareas (`E1.1`, `E1.2`...) y criterios de paso.
- El **cómo** (ciclo de trabajo en loop, sprints, revisión por otro agente) está en
  [Proceso de trabajo](10-proceso-de-trabajo.md).
- El **estado de cada tarea** solo se lleva en el [Tablero](tablero.md).
- Si un criterio de paso no se cumple, los agentes paran y deciden Miguel.

## Reglas que valen para todas las etapas
- **Datos separados por fechas** (DEC-026): se ajusta en el descubrimiento y la **reserva** se usa **una sola vez**.
- **Referencia al azar** y **costes reales** (spread, swap, lote mínimo) en cada resultado.
- **Pocas variantes**, y se apunta cuántas se probaron.
- **Solo demo** hasta que Miguel decida lo contrario (DEC-003).

## Rumbo actual (DEC-057 y DEC-065, 2026-12-20)
La búsqueda de ventaja trabaja con mercados reales. Los índices sintéticos vuelven solo a la guía de Zentora (DEC-065); para
proponer u operar con ellos hay que repetir la prueba de costes. Las etapas 1 a 3 y 5 están en el
[archivo](archivo/sinteticos/08-plan-etapas-sinteticos.md). La 4 y la 6 siguen en pausa; la 7 (Zentora) sigue; la 8
(BTC) y la 9 (tendencia) se cerraron sin ventaja.

## Tamaño de posición y capital (DEC-060)
Vale para los modos **manual y automático**.

### Tamaño: interés compuesto
- **Riesgo por operación:** un porcentaje fijo del **saldo actual**, no del inicial: si la cuenta crece, el lote crece;
  si baja, baja. Entre **0,5 % y 1 %**, por defecto 0,5 % (`riesgo.riesgo_por_operacion_pct`). La pérdida se cuenta
  hasta el stop, con el spread. El lote se redondea hacia abajo; si ni el mínimo cabe, no se opera.
- **Sin stop** (como la financiación, E10.1): se reinvierte lo cobrado.
- **Límites, todos en % del saldo actual** (DEC-061); no hay cifras fijas en USD:
  - **Por operación:** como mucho **1 %**.
  - **Pérdida diaria:** **2 %**.
  - **Riesgo abierto total:** **3 %**, y como mucho **1,5 %** entre mercados correlacionados. BTC y ETH cuentan como
    uno; qué otros mercados van juntos **está por definir**.
  - El lote mínimo, máximo y el paso los pone cada símbolo y no cambian.
- **Aviso:** el interés compuesto multiplica la esperanza, no la crea. Con esperanza negativa vacía la cuenta más
  rápido.

### Capital: dinero nuevo que añade Miguel
- **Cuándo:** como mucho cada **3 meses**, y solo si el resultado real se parece al de las pruebas (rentabilidad, peor
  caída y costes dentro de lo esperado). **Nunca** por una buena racha.
- **Cuánto:** como mucho se **duplica** el capital en cada aporte.
- **Parada:** si la caída real supera la peor de las pruebas, o los costes reales salen claramente más altos, **se para
  todo** y se revisa antes de añadir dinero.
- **Registro:** Nexa anota los depósitos aparte de lo que gana la estrategia, para que un aporte no parezca ganancia.
- **Parecido a las pruebas** (DEC-061): la rentabilidad real es al menos la **mitad** de la probada y la caída real no
  pasa de la peor probada.
- **Claramente más alto** (DEC-061): los costes reales pasan de **1,5 veces** los calculados.

### Dónde se aplica
Al afinar Nexa en **demo** (IBKR paper, testnet de Binance) y después en **real**. En real **no se activa nada** sin una
estrategia aprobada y la autorización expresa de Miguel. Todavía no hay conexión con ninguna de las dos cuentas, y los
costes que usa hoy el programa son los de MT5 Deriv, no los de IBKR.

| Tarea | Qué hacer | Entrega |
|---|---|---|
| E4.8 | **Lote por riesgo en la ficha:** opción «riesgo % del saldo actual», sin cambiar lo que hace por defecto (hecha, 0.42.0) | `nexa/riesgo/ficha.py`, la app y pruebas |
| E4.9 | **Registro de depósitos, resultados y regla de parada**, cuando haya una cuenta demo conectada | Depósitos aparte de ganancias y aviso de parada, con pruebas |
| E4.10 | **Límites en % del saldo (DEC-061)** en la ficha, el backtest y `config.yaml`, quitando los 2 y 5 USD (hecha, 0.44.0) | Pruebas; el riesgo abierto, cuando haya una cuenta conectada |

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

## Etapa 7 · Zentora: gráfico de velas con chat de IA
Objetivo: la visión de [Zentora](01-vision-general.md#visión-zentora). Puede empezar cuando la
etapa 4 esté hecha, a la par que la 5. Detalle en IDEA-014.

| Tarea | Qué hacer | Entrega |
|---|---|---|
| E7.1 | **Diseño:** pantallas, cómo llega el motor en C++ a la pantalla (app de escritorio o navegador con WebAssembly **(supuesto)**) y cómo habla con el agente en Python | Documento de diseño en `docs/`, aprobado por Miguel |
| E7.2 | **Gráfico en el navegador** (DEC-044): velas en vivo (entonces, de los 6 índices sintéticos) con Lightweight Charts, cambio de temporalidad, zoom y desplazamiento, interfaz en Next.js (`zentora/`) y API en Python (DEC-045) | `python -m nexa servir` y `npm run dev` en `zentora/`, con pruebas |
| E7.3-a | **Líneas de la operación y ficha de riesgo:** el usuario coloca entrada, stop y objetivo y ve pérdida, costes, lote máximo y avisos | Panel en `zentora/` y `nexa/riesgo/ficha.py`, con pruebas |
| E7.3 | **Dibujos automáticos:** zonas, barridas y tendencia sobre el gráfico | `nexa/analisis/dibujos.py` y la app, con pruebas |
| E7.3-d | **Dibujos que pide el chat** (líneas, flechas y textos), junto con E7.4, a partir de la explicación de E4.2 | Dibujos sobre el gráfico, con pruebas |
| E7.4-a | **Conexión con el modelo (DEC-066):** OpenRouter, solo con modelos gratuitos: Gemma de principal y GLM de reserva, en `config.yaml`, y la clave en `.env`; si fallan todos o se acaba el cupo, un aviso claro | Módulo en `nexa/` con pruebas simuladas |
| E7.4 | **Chat al lado del gráfico:** un modelo de lenguaje explica la señal paso a paso y cada paso se dibuja a la vez | Chat sincronizado con los dibujos |
| E7.4-b | **Selector de modelo** en los ajustes, como opción avanzada; por defecto, automático | Ajuste con pruebas |
| E7.4-e | **Chat con tres proveedores gratuitos (DEC-067):** Gemini, OpenRouter y Groq, con cambio automático, pausa tras un 429, tiempo máximo por pregunta, cupo por proveedor, lista cerrada de modelos y aviso de privacidad | Módulo, `config.yaml` y app, con pruebas simuladas y una comprobación real |
| E7.5 | **Guía del trader:** el usuario pregunta sobre lo que ve en el gráfico y la IA responde marcando en él | Preguntas y respuestas con dibujos |
| E7.6 | **Prueba con Miguel** en demo, en modo manual | Ajustes y resultados en [Estado](estado.md) |
| E7.7 | **Notas de versión en la interfaz:** panel «Novedades» que muestra las secciones del CHANGELOG; al abrir la app tras una actualización aparece solo con lo nuevo, y un punto marca las notas sin leer (DEC-033) | Panel con pruebas |
| E7.8 | **Acceso con Supabase:** una sola pantalla de «Iniciar sesión» con usuario y contraseña; el registro público está desactivado en Supabase. Como Supabase inicia sesión con correo, cada usuario tiene un correo interno derivado de su usuario (por ejemplo `e136928@usuarios.zentora`) **(supuesto)** y la app lo traduce (DEC-034) | Inicio de sesión con pruebas |
| E7.9 | **Lista de espera:** formulario con nombre completo y correo al final de la presentación, que se guarda en la tabla `solicitudes` (RLS: el público solo inserta pendientes, [`0001_acceso.sql`](../supabase/migrations/0001_acceso.sql)), con campo trampa y límite de envíos, sin captcha. Miguel revisa cada solicitud. No crea cuenta ni da acceso | Formulario y ruta con pruebas; una solicitud real en Supabase |
| E7.10 | **Alta de un usuario aceptado:** un script de administración (con la clave de servicio, nunca dentro de la app) genera el usuario `e` + 6 dígitos (como `e136928`) y la contraseña `LLLL-DDD` (4 letras mayúsculas o minúsculas, guion y 3 dígitos, como `UdDX-633`) con un generador criptográfico (`secrets`), crea la cuenta y se la entrega a la persona. Ya hecho en [`scripts/alta_usuario.py`](../scripts/alta_usuario.py) | Script con pruebas |
| E7.11 | **Sintéticos en Zentora (DEC-065):** Boom, Crash, Step 100 y otros de Deriv, con velas en vivo y su ficha de riesgo (contrato, lote, spread y swap leídos de Deriv). Qué otros entran lo dice Miguel | Mercados en `config.yaml` y la app, con pruebas |
| E7.12 | **Más cripto, con datos de Binance:** hoy BTC y ETH salen de Deriv | Fuente de velas de Binance, con pruebas |
| E7.13 | **Mercados de IBKR:** velas y ficha. Necesita IB Gateway abierto en el equipo y puede pedir suscripciones de datos de pago **(supuesto)**; comprobar el coste antes de programar | Lista de mercados aprobada por Miguel; velas con pruebas |
| E7.2-b | **Atribución de la librería del gráfico:** mostrar en la app el texto de su `NOTICE`, con el enlace ([detalle](11-diseno-zentora.md#librería-y-atribución)) | Texto visible, con prueba |
| E7.14 | **Rediseño de la interfaz:** cómo conviven gráfico, herramientas de dibujo, indicadores, ficha de riesgo y chat, con ratón y con el dedo. Parte de [PRODUCT.md](../PRODUCT.md). Tres fases: propuesta, componentes propios y pantallas adaptables, en móvil, tableta y escritorio | [Propuesta](17-rediseno-zentora.md) aprobada por Miguel y la app con el diseño nuevo |
| E7.15 | **Capa propia sobre la librería** ([Gráfico](11-diseno-zentora.md#gráfico-dec-069), DEC-069): solo ella importa la librería | La app se ve igual, y una prueba falla si otro módulo la importa |
| E7.16 | **Dibujo del trader:** línea horizontal, línea de tendencia y zona; seleccionar, mover, editar, borrar, deshacer y guardar por mercado; con ratón y con el dedo | La app, con pruebas y una comprobación en pantalla táctil |
| E7.17 | **Indicadores:** medias y RSI; después MACD y Bollinger. Solo para ver y explicar, nunca como señal de entrada | Indicadores que se pueden ocultar, con pruebas de sus cálculos |
| E7.18 | **Nexa y los dibujos:** lee los del trader y los comenta en el chat; el trader puede mover los de Nexa | Chat y app, con pruebas simuladas y el aviso de privacidad al día |
| E7.19 | **Fibonacci y otras herramientas,** solo si hacen falta | Las que Miguel pida |
| E7.20 | **Pasos de la explicación:** anterior, siguiente, repetir y borrar con iconos y ayuda, progreso, transición y deshacer | Recorrer una respuesta y deshacer el borrado, con teclado y en móvil |
| E7.21 | **Ayudas en la ficha:** relación ganancia/pérdida, spread y swap, con los números de la operación | Se abren al pasar, enfocar o tocar y se cierran con Escape o fuera |
| E7.22 | **«Capas» condensada:** filas con icono, muestra, nombre e interruptor, mostrar u ocultar todas y las explicaciones en la ayuda | No se pierde ninguna advertencia |
| E7.23 | **Confirmar al quitar una operación:** diálogo propio, ajuste guardado y deshacer si no se pregunta | Foco en «Cancelar»; el ajuste sigue igual al volver |
| E7.24 | **Explicaciones de Nexa más visuales:** más tipos de dibujo, uno por idea, sin precios inventados | Miguel aprueba antes un ejemplo completo |
| E7.28 | **Conexión única con Deriv y cupos reales:** una conexión que se reconecta sola, cupos de 180 y 30 por minuto, peticiones compartidas y los precios de todos los mercados al arrancar | Los precios de los sintéticos están completos en menos de 2 s y una temporalidad nueva tarda menos de 1 s |
| E7.29 | **Caché y precarga de velas:** solo se piden las que faltan, caché en el navegador y precarga de las 7 temporalidades | Cambiar a una temporalidad cargada tarda menos de 100 ms; una nueva, menos de 1 s |
| E7.30 | **Precio en vivo:** flujo de Deriv para el mercado abierto y la pestaña visible | La vela se mueve cada segundo y se recupera tras un corte sin huecos |
| E7.31 | **Categorías de mercados:** cinco pestañas, grupos y nombres en español con el oficial debajo | Se encuentra «Volatility 75» y «Volatilidad 75»; los dibujos siguen ahí |
| E7.32 | **Ayudas sin recortes:** nivel aparte para todas | Se leen enteras en «Capas» y en la ficha, a 390 y 1440 px, con ratón, toque y teclado |
| E7.33 | **«Dibujar» y «Capas» en cuadrícula,** en hoja inferior en móvil | Columnas iguales en los dos temas y zonas táctiles de 44 px; Miguel ve capturas |
| E7.34 | **Barra abajo y temporalidades favoritas** (favoritas solo en escritorio) y espacios nuevos en móvil. Cambia DEC-070 y DEC-073: lleva decisión nueva | Las favoritas siguen al recargar; en móvil la barra cabe en una fila a 360 px; Miguel ve capturas |
| E7.35 | **Aspecto del gráfico:** un botón para elegir velas, velas rellenas, barras, línea o área (DEC-079) | Las zonas, líneas y dibujos se ven en todos; la elección sigue al recargar |
| E7.36 | **Ajustes del panel:** agrupados en tarjetas; las flechas giran; las opciones avanzadas, que se abrían con transición, se quitaron en el rediseño posterior | Sin saltos al abrir; una sola fila de flecha por desplegable, a 360 y 1440 px |
| E7.37 | **Operación más clara:** pasos arriba, «Preparar operación» abajo y aviso para ajustar stop y objetivo | Se entiende que no se abre nada y qué hay que ajustar |
| E7.38 | **Logotipo en la app (DEC-080):** `Logo.tsx` en la cabecera, el acceso y la presentación, e iconos de pestaña y de móvil | Se ve bien a 360 y 1440 px en los dos temas; ya no queda «Zentora» como texto en el sitio de la marca |
| E7.40 | **Tu cuenta (DEC-081):** cambiar desde `/perfil` el nombre, el usuario, la contraseña y la foto | Se entra con el usuario y la contraseña nuevos; la foto se ve en el menú y en el perfil; se usa a 360 y 1440 px |
| E7.41 | **Fundamental, fase 2 (DEC-051):** titulares recientes de cada mercado, en la app y en el chat | Con su fuente y enlace; Nexa no los da por causa ni anuncia dirección |
| E7.42 | **Planes de entrada (DEC-077):** si se pregunta por una entrada, compra y venta según el riesgo elegido | Cuentas correctas, con el aviso visible; no está comprobado que ganen |
| E7.43 | **Publicar Zentora en internet:** que se pueda usar fuera de este equipo. Sin empezar; antes, Miguel decide dónde y con qué coste Al publicar, comprobar que el límite por visitante de la lista de espera no se salta con un `X-Forwarded-For` inventado. | Por definir |
| E7.44 | **Explicar velas elegidas:** pulsar una vela o seleccionar un tramo y que Nexa lo explique con los datos de esas velas. Mejora sin empezar; no bloquea E7.5 | La explicación usa las velas elegidas y no inventa precios |
| E7.45 | **Prueba del acceso con cuentas reales (Miguel):** obligatoria antes de E7.43 | Políticas iguales a las migraciones y ninguna cuenta ve lo de otra |
| E7.46 | **Rediseño de la presentación (`/`):** primera pantalla con un vídeo que se reproduce solo (scroll bloqueado hasta que acaba o se salta, sin poder atrapar a nadie), tarjetas de Zentora y Nexa animadas, sin cifras y con la lista de espera (E7.9). Oscura, un solo acento. Primero una propuesta que aprueba Miguel | Propuesta aprobada; desbloqueo y formulario con pruebas; vista de 390 a 1920 px y con zoom; revisor |
| E7.47 | **Capas en «Ajustes»:** las zonas y las barridas se muestran u ocultan desde ahí; se quita el botón «Capas» | La barra no lo lleva y los avisos de las zonas siguen a la vista |
| E7.48 | **Ayudas sin zona sensible de más:** con ratón, la «i» solo se abre encima del icono | Acercar el ratón no la abre; en táctil sigue siendo de 44 px |
| E7.49 | **Respuestas breves y enteras:** Nexa va al grano y lo largo se reparte en pasos | Ningún mensaje acaba cortado con «…» y no se pierde información de la pregunta |
| E7.50 | **Velas al cambiar de mercado:** el mercado o la temporalidad elegidos se abren con las velas a la vista | Tras estirar el eje de precios o ir al pasado, el mercado nuevo se ve en sus últimas velas |
| E7.51 | **Nexa cambia la temporalidad:** el gráfico pasa a la que nombra el paso que se lee | Al llegar la respuesta o moverse por sus pasos; un cambio a mano se respeta |
| E7.52 | **Activo sobre el gráfico:** el mercado y la temporalidad, arriba a la izquierda, con la tendencia | Desde 1024 px se lee sin abrir nada |
| E7.53 | **Mano al arrastrar el gráfico:** cursor abierto sobre las velas y cerrado mientras se arrastra | Los ejes, las líneas y los dibujos conservan su cursor |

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

## Etapa 10 · Financiación de futuros de cripto
Objetivo: saber si cobrar la financiación, con el contado comprado y el perpetuo vendido, rinde tras costes (DEC-058).
Reglas, costes, criterio y riesgos en [Financiación](14-financiacion.md).

| Tarea | Qué hacer | Entrega |
|---|---|---|
| E10.1 | **Una regla fija** en BTC y ETH, solo con el descubrimiento (2020 a 2024) | `python -m nexa descargar-financiacion` y `python -m nexa financiacion`; aprobado o no |

**Criterio de paso:** el de [E10.1](14-financiacion.md#periodos-y-criterio), todo a la vez. **Si falla,** se cierra la
etapa 10. **Si aprueba,** se escribe el criterio de confirmación y Miguel decide si se mira; después, testnet y papel.

| Tarea | Qué hacer |
|---|---|
| E10.2 | Comando que abre la confirmación una sola vez, con permiso de Miguel |

**Cerrada (2026-12-20):** E10.1 aprobó en el descubrimiento (7,26 % anual) y **no se confirmó** en 2025-2026 (1,29 %,
se pedía 4 %). Cifras en [Financiación](14-financiacion.md#resultado-en-la-confirmación-2025-01-a-2026-11-2026-12-20).

## Etapa 11 · Nexa en automático en cuentas de práctica
Objetivo: que Nexa opere sola en la testnet de Binance y en papel de IBKR (DEC-062), sin dinero real. Reglas en
[Automático](15-automatico.md). Las tareas van en este orden.

| Tarea | Qué hacer | Entrega |
|---|---|---|
| E11.1 | Decisión, reglas, plan y tablero | [Automático](15-automatico.md) |
| E11.2 | Conexión y lectura de saldo, con el bloqueo de cuentas reales | `python -m nexa saldo`, con pruebas |
| E11.3 | Envío y cancelación de órdenes | Funciones con pruebas simuladas |
| E11.4 | Límites de DEC-061 en cada orden y botón de parada | `python -m nexa parar` y `reanudar`, con pruebas |
| E11.5 | Bucle automático en un proceso vigilado | `python -m nexa vigilar`, con pruebas |
| E11.6 | Registro por candidata e informe semanal | `python -m nexa informe-semanal`, con pruebas |
| E11.7 | Campeón y aspirante, cuando haya un modelo | Reentrenamiento mensual con el criterio escrito |
| E11.8 | Despliegue de práctica en Render con Supabase (DEC-063) | [Despliegue](16-despliegue-practica.md) |

**Criterio de paso:** semanas funcionando sin órdenes duplicadas ni límites superados. Ni así se pasa a real.

## Etapa 12 · De la guía al automático
Objetivo: que Nexa pase de guiar al trader a proponer operaciones y, solo si lo demuestra, a operar sola (DEC-064).
El paso 1 es la etapa 7; esta etapa empieza cuando el chat (E7.4) funcione.

| Paso | Qué hace Nexa | Quién decide | Para pasar al siguiente |
|---|---|---|---|
| 1. Guía (etapa 7) | Explica el gráfico y el contexto: técnico y, en mercados reales, noticias y datos fundamentales (DEC-051) | El trader | El criterio de la etapa 7 |
| 2. Registro | Guarda cada análisis y operación: qué vio el trader, por qué entró y cómo salió | El trader | Datos suficientes; cuántos se escribe en E12.2 |
| 3. Propuesta | Propone entradas con una probabilidad y un riesgo | El trader acepta o rechaza | Gana en datos que no vio y acierta más que el trader solo |
| 4. Automático | Opera sola en cuentas de práctica, con los límites de DEC-061 | Nexa, con botón de parada | Dinero real: otro DEC y la autorización expresa de Miguel |

| Tarea | Qué hacer | Entrega |
|---|---|---|
| E12.1 | **Registro del trader:** mercado, temporalidad, lo que se veía, motivo, entrada, stop, objetivo, riesgo, salida y resultado en R; también los análisis que no acaban en operación | Registro con pruebas y una pantalla para verlo |
| E12.2 | **Criterio escrito antes de entrenar:** datos mínimos, tramos por fecha, costes, comparación con el azar y con el trader solo, y si las probabilidades se cumplen (de las de 60 %, aciertan unas 60 de cada 100) | Documento aprobado por Miguel |
| E12.3 | **Propuestas** con probabilidad y riesgo, marcadas como experimento; se guarda si el trader acepta o rechaza y qué pasó en los dos casos | Propuestas en la app, con pruebas |
| E12.4 | **Automático en práctica**, solo si E12.3 cumple el criterio, con [campeón y aspirante](15-automatico.md#aprendizaje-campeón-y-aspirante-criterio-escrito-antes-sin-programar-e117) (E11.7) | Resultados frente a E12.3 |

**Si E12.3 no cumple el criterio,** Nexa se queda en guía y registro. Sin ventaja, los límites de riesgo solo hacen que
se pierda más despacio.

## Etapa 6 · Dinero real
Solo si Miguel lo decide, con importes pequeños y las reglas de [riesgo](03-gestion-de-riesgo.md).
Antes hay que cerrar los puntos de «Por comprobar» de [Estado](estado.md).
