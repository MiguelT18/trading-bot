# 11. Diseño de Zentora (E7.1)

> Aprobado para empezar por Miguel el 2026-12-19, en el navegador (DEC-044). Lo marcado **(supuesto)** no está confirmado.

## Qué es
**Zentora** es la app: un gráfico de velas de mercados reales con un chat al lado, donde responde
**Nexa**, el agente de IA (DEC-047). **Guía, no predice**
(DEC-042): explica lo que se ve y, antes de una operación que propone el usuario, muestra cuánto
arriesga y cuánto cuesta. **No abre, cambia ni cierra operaciones** (DEC-043).

## Qué no hace
- Todavía no propone entradas ni puntúa probabilidades: no hay ventaja demostrada. Llegará en la
  [etapa 12](08-plan-de-trabajo.md#etapa-12--de-la-guía-al-automático), si lo demuestra (DEC-064).
- No usa la contraseña de MT5 ni el token de Deriv: las velas en vivo salen de la API pública.

## Pantallas
| Pantalla | Contenido |
|---|---|
| Iniciar sesión | Usuario y contraseña (DEC-034, E7.8) |
| Gráfico | Mercado (12: sin petróleo, que la API pública no da), temporalidad (1m, 5m, 15m, 30m, 1H, 4H, 1D), velas en vivo, zoom y desplazamiento. A la derecha, el chat |
| Mi operación | Sobre el gráfico: líneas de entrada, stop y objetivo que el usuario arrastra, y la ficha de riesgo |
| Novedades | Notas de cada versión (E7.7) |

## Cesta de mercados (DEC-065)
| Grupo | Fuente | Estado |
|---|---|---|
| Divisas, metales, índices bursátiles, BTC y ETH (12) | API pública de Deriv | En la app |
| Sintéticos (45): Volatility, Boom, Crash, Jump, Range Break y Step | API pública de Deriv | En la app (DEC-075) |
| Más cripto | Binance | E7.12 |
| Mercados de Interactive Brokers | IBKR, con IB Gateway abierto | E7.13 |

En los sintéticos la guía es solo técnica: su precio lo genera Deriv, así que no hay noticias que lo muevan (ni se muestran
ni se mandan a Nexa). La ficha avisa en Boom y Crash de que no dieron ventaja tras costes (DEC-041). Sus cifras salen de
`sinteticos` en `config.yaml`; la app pide precios solo de la pestaña que se mira, para no pasar del límite de Deriv.

## Velas y precios (E7.28)
- Una sola conexión con la API pública de Deriv (`nexa/servidor/conexion_deriv.py`), abierta mientras Nexa corre, con un
  ping cada 30 s, respuestas emparejadas por `req_id` y reconexión con pausas crecientes (hasta 30 s).
- Dos cupos por minuto, según [los límites de Deriv](https://developers.deriv.com/docs/limits/) (leídos el 2026-12-23:
  220 en general y 30 para lo de hace más de 60 días): 180 el general y 30 el de historial, donde cuentan las 1.000 velas
  de 1H, 4H y 1D. Si Deriv rechaza por exceso, ese cupo va a medio ritmo un minuto y se reintenta a los 2, 4 y 8 s.
- Los precios de la lista nunca hacen esperar a las velas: usan lo que sobra del cupo general menos 40.
- **Caché (E7.29):** Nexa guarda en memoria hasta 60 combinaciones de mercado y temporalidad y solo pide las velas que
  faltan desde la última, que se vuelve a comprobar. Si queda un hueco, o faltan más de 1.000, la recarga entera.
- El navegador guarda las que ya vio y precarga las otras seis del mercado; la precarga deja 10 huecos del cupo de
  historial. Lo guardado se pinta con «Actualizando…», y «Preparar operación» espera a «En vivo».
- Nada se guarda en disco, y las temporalidades altas no se calculan con las bajas.
- **Precio en vivo (E7.30):** Nexa se suscribe al precio del mercado abierto y de los de la lista que se mira (se deja
  a los 15 s sin mirarlos). Cada precio mueve la vela en formación de las temporalidades guardadas, sin pedirlas; al
  cerrar una se pide la oficial. Tras un corte se vuelve a suscribir y se rellena el hueco antes de darlas por buenas.
- **Precio en vivo (E7.30):** Nexa se suscribe al precio del mercado abierto y de los de la lista que se mira (se deja
  a los 15 s sin mirarlos). Cada precio mueve la vela en formación de las temporalidades guardadas, sin pedirlas; al
  cerrar una se pide la oficial. Tras un corte se vuelve a suscribir y se rellena el hueco antes de darlas por buenas.

## Ficha de riesgo
Al colocar entrada, stop, objetivo y lote muestra, calculado por el programa (nunca por el chat):
- pérdida en USD si salta el stop, con spread; con el saldo que escriba el usuario, si pasa de los límites de
  DEC-061 (1 % por operación, 2 % al día), el recordatorio del riesgo abierto y el lote para arriesgar un 0,5 %
  (o el porcentaje que escriba, hasta el 1 %);
- coste del spread y swap por cada noche abierta;
- lote mínimo del mercado y el lote máximo que respeta el límite;
- ganancia si llega al objetivo y relación con la pérdida;
- aviso: un hueco o un movimiento brusco puede saltarse el stop y perder más de lo calculado.

Los datos de cada mercado están en `config.yaml` (`mercados`). En los que cotizan en yenes o euros, los importes se
pasan a USD con el último cierre diario.

## Nexa, la guía en el chat
- **Explica** lo visible: tendencia medida en 1H y 15m, zonas de liquidez y barridas,
  y lo dibuja mientras lo cuenta (E7.3 y E7.4).
- **Responde** preguntas sobre el gráfico y sobre la ficha (E7.5).
- **Reglas:** nunca dice que comprar o vender tenga ventaja; los números salen del programa, no del
  modelo de lenguaje; si no tiene el dato, lo dice.

### Dibujos automáticos (E7.3)
`nexa/analisis/dibujos.py` los calcula y `/api/dibujos` los entrega como datos; la app los pinta y se pueden ocultar.
- **Zonas:** las 3 de liquidez más cercanas bajo los mínimos y sobre los máximos, en la temporalidad del gráfico. **No son
  puntos de entrada**, y la leyenda y el chat lo dicen.
- **Barridas:** las 10 últimas de cada lado, como flechas.
- **Tendencia:** la fuerza de 1H y 15m (DEC-024).
- Solo cuentan las velas cerradas: la última de Deriv, en formación, se descarta siempre. Los parámetros se ajustaron con un índice sintético: en mercados reales son un
  **supuesto**, y la pantalla lo avisa.

## Chat (E7.4 y E7.3-d)
Explica lo que se ve en el gráfico (E4.2 sigue sin hacer: no da señales de entrada). `POST /api/chat` en `nexa/servidor/api.py`:
- **Quién puede llamar:** solo este equipo (`Host`), con `Origin` local y `Content-Type: application/json`. La petición
  no pasa de 32 KB; la pregunta, de 500 caracteres; el historial, de 8 mensajes y 6.000 caracteres. Cualquier campo que no
  esté en la lista (por ejemplo el saldo) se rechaza con un 400.
- **Qué recibe el modelo** (`nexa/chat/contexto.py`): reglas fijas (español sencillo, explica y no predice, no recomienda
  comprar ni vender, una zona no es un punto de entrada, usa solo los números recibidos) y un bloque DATOS calculado por el programa: mercado,
  temporalidad, último precio, tendencia de 1H y 15m, zonas, barridas y, si hay operación colocada, su ficha de riesgo
  **sin saldo**. Cada nivel lleva un id (`zona_abajo_1`, `barrida_arriba_2`, `entrada`…).
- **Qué contesta** (`nexa/chat/respuesta.py`): un JSON con pasos (`texto` y `dibujos`), hasta 5 pasos y 6 dibujos por
  paso. Tipos: `zona`, `linea`, `tendencia`, `flecha`, `velas`, `barrida`, `rango`, `riesgo` y `texto`. Un dibujo cita
  niveles por su id (o por un precio que coincide con uno) y **los precios y las horas los pone el programa**; lo que no
  existe o no encaja con el tipo se descarta. Si un paso llega sin dibujos, se marcan los niveles cuyo precio nombra el
  texto y, si no nombra ninguno, lo que menciona (tendencia, zonas, barridas u operación). Si el JSON no vale, se muestra solo el texto.
- **Qué puede señalar además** (`nexa/analisis/dibujos.py`): el ancho de cada zona (el margen con el que se juntan los
  giros), las líneas de tendencia (desde el máximo y el mínimo de las últimas 96 velas hasta el giro posterior que deja a
  los demás giros de su lado; si no hay ninguno detrás, los dos últimos; giro = 8 velas a cada lado, `giro_lineas`;
  supuesto), y la mayor subida o bajada de las
  últimas 96 velas. Describen lo ocurrido, no predicen. También se citan los dibujos del trader (`tuyo_1`…, 10 como
  mucho), que la petición manda en «dibujos», y los precios de la pregunta que sean de una vela (`dicho_1`…, 3).
- **Cómo explica:** una idea por paso y en este orden: contexto y tendencia, zonas, qué pasó en ellas, la operación si
  la hay y qué vigilar; sin predecir ni recomendar, y diciendo cuándo los datos no bastan.
- **La app** (`zentora/src/componentes/Chat.tsx`) pinta la respuesta como texto, nunca como HTML. El chat es una pestaña
  junto a «Operación», con estados de carga, error, sin conexión y cupo agotado. La última respuesta se ve paso a paso (y las anteriores se pueden reabrir), y cada paso
  dibuja sus líneas, flechas y notas (`capa/nexa.ts`), que se pueden borrar y recuperar. De la operación solo envía precios
  y lote: nunca el saldo ni el riesgo. Bajo el campo avisa de no escribir datos personales. Cómo se ve y el dictado:
  [Rediseño](17-rediseno-zentora.md).

## Gráfico (DEC-069)
No hay motor gráfico propio: la librería pone velas, zoom y escalas, y Zentora pone encima su propia capa. Se revisa solo
con un límite concreto y comprobado que la librería no resuelva.

### Librería y atribución
[Lightweight Charts](https://github.com/tradingview/lightweight-charts) 5.4.0, de TradingView, con licencia Apache 2.0.
Pide mostrar al usuario el texto de su [`NOTICE`](https://github.com/tradingview/lightweight-charts/blob/v5.4.0/NOTICE) y un
enlace a <https://www.tradingview.com/>. Comprobado el 2026-12-22 leyendo el código, sin abrir el navegador:
- **Enlace: se cumple.** La app no desactiva `attributionLogo`, activo por defecto, que pone el enlace sobre el gráfico.
- **Texto del `NOTICE`: falta.** No aparece en la app ni en el repositorio (el paquete de npm no lo trae). Tarea E7.2-b.

El texto es: «TradingView Lightweight Charts™ Copyright (с) 2025 TradingView, Inc. https://www.tradingview.com/».

### Orden
Antes iba el rediseño de la interfaz (E7.14). El 2026-12-23 Miguel pidió empezar las herramientas de dibujo; los
indicadores (E7.17) quedan para después.

1. **Capa propia (E7.15), hecha:** la app habla con una interfaz de Zentora (`zentora/src/capa/`) y solo esa carpeta
   importa la librería; `pruebas/capa.test.mjs` falla si otro módulo lo hace.
2. **Dibujo (E7.16), hecha:** línea horizontal, línea de tendencia y zona. Seleccionar, mover, editar, borrar, deshacer y
   guardar por mercado, con ratón y con el dedo.
3. **Indicadores (E7.17):** primero medias y RSI; después MACD y Bollinger. Solo para ver y explicar: **nunca son señal de
   entrada** (DEC-042).
4. **Dibujos con Nexa (E7.18), hecha salvo mover los de Nexa, que se copian a los del trader:** Nexa lee los dibujos del trader y los comenta en el chat, y el trader puede mover los de
   Nexa copiándolos a los suyos.
5. **Otras herramientas (E7.19):** Fibonacci y las demás, solo si hacen falta.

### Por decidir
- Los dibujos se guardan en el navegador **(provisional)**; guardarlos en Nexa queda por decidir.
- Un dibujo de Nexa que el trader copia y mueve pasa a ser suyo, y Nexa lo comenta como tal **(provisional)**.

## Cómo está hecho
```
Deriv (API pública) ─> Nexa (Python, :8765, solo API) <─ /api ─ Zentora (Next.js, :3000) <─ Navegador
                        velas, medidas, zonas, riesgo              gráfico y chat
                        └─> Modelo de lenguaje (texto y qué dibujar)
```
- Son dos servicios (DEC-045): la interfaz en Next.js con Lightweight Charts y la API en Python. Los dos
  escuchan solo en `127.0.0.1`; el navegador habla con Next.js, que reenvía `/api` a Python, así que no
  hace falta abrir CORS.
- La parte en Python reutiliza `nexa/mercado`, `nexa/mercado/velas.py` y `nexa/analisis`.
- Los dibujos viajan como datos (tipo, temporalidad, horas y precios), el formato de E4.2.
- La clave del modelo de lenguaje vive en `.env` del lado de Python, nunca en la interfaz.

## Cómo habla Nexa
Conversa: lo primero contesta lo que se pregunta (un saludo, sin análisis; un concepto, explicándolo) y solo recorre el
gráfico en varios pasos cuando hace falta. Los dibujos son solo para lo que está en el gráfico. Ante lo imposible (cuándo
vendrá un spike) lo dice claro y ofrece lo que sí puede. Las reglas están en `nexa/chat/contexto.py`.

## Planes de entrada (DEC-077)
`nexa/analisis/planes.py` arma, sin el modelo, alternativas de compra y de venta a partir de la zona más cercana de cada
lado. La holgura del stop es la mayor entre el margen de la zona y el rango de una vela normal.

| Nivel | Cuándo entra | Stop | Riesgo sugerido |
|---|---|---|---|
| Conservador (por defecto) | La zona se perfora y una vela cierra de vuelta | A dos holguras de la zona | 0,5 % |
| Prudente | El precio llega a la zona | A una holgura | 0,75 % |
| Agresivo | Ahora, al precio actual | A una holgura | 1 % |

El objetivo es la primera zona del otro lado con la que se gane al menos lo que se arriesga, contando el spread (no el
swap); si no hay ninguna, ese plan no se propone. Cada uno dice cuánto habría que acertar para no perder. **No está
comprobado que ganen** y la app lo dice. Los tres niveles y sus reglas son **(supuesto)**: no se han probado con el
laboratorio. Para saber si alguno sirve habría que medirlo como en la etapa 12, con el criterio escrito antes.

- **El nivel se elige en «Ajustes»**, se recuerda en el navegador y viaja con cada pregunta. Marca los planes y el tono
  de Nexa; no cambia los datos.
- **Solo hay planes si la pregunta busca una entrada** (`pide_entrada`: entrar, comprar, vender, stop, «qué hago»…;
  preguntar por «mi stop» o «mi operación» no cuenta). Se decide por palabras, así que puede fallar con frases raras.
- Salen bajo la última respuesta al llegar a su **último paso**, con «Poner en el gráfico».

## Análisis fundamental (DEC-051)
**Fase 1, calendario:** las decisiones de tipos de la Fed y la inflación y el empleo de EE. UU., con la fecha y hora que
publican la Fed y el BLS (`nexa/mercado/calendario_macro.csv`). `GET /api/eventos` da los de los próximos 7 días o, si no
hay, el siguiente. Nexa los recibe y avisa de que el precio puede moverse, sin decir hacia dónde; la app muestra el
próximo sobre el gráfico (en pantallas anchas) y la lista en «Operación», con un aviso si falta menos de un día. Las
fechas se añaden a mano: hay hasta finales de 2027.

**Fase 2, titulares:** `nexa/mercado/noticias.py` lee canales RSS públicos, sin clave y a coste 0: FXStreet en español
(divisas, metales e índices), Cointelegraph en español (cripto) y las notas de política monetaria de la Reserva Federal
(en inglés). Elige como mucho 5 de las últimas 72 h: primero las que nombran el mercado y hasta 2 generales sobre la Fed.
Se guardan 10 minutos y se renuevan por detrás. `GET /api/noticias?mercado=` alimenta la lista «Noticias» de la pestaña
«Operación», y Nexa recibe titular, fuente y hora (sin enlace), con la regla de no darlos por causa ni decir hacia dónde
irá el precio. Los sintéticos no tienen noticias. La elección de fuentes y el filtro por palabras son **(supuesto)**:
falta que Miguel los confirme y revisar las condiciones de uso de cada canal antes de abrir Zentora a más gente.

## Modelo de lenguaje (DEC-066 y DEC-067)
0 USD de gasto: tres proveedores, **solo en sus niveles gratuitos**, en este orden (el de `config.yaml`; DEC-074 puso a Groq
primero porque era el que contestaba):

| Orden | Proveedor | Modelos | Clave en `.env` | El cupo del día se renueva |
|---|---|---|---|---|
| 1 | [Groq](https://console.groq.com/docs/openai) | `openai/gpt-oss-120b` | `GROQ_API_KEY` | No lo dice: se cuentan las últimas 24 h |
| 2 | Gemini ([API compatible con OpenAI](https://ai.google.dev/gemini-api/docs/openai)) | `gemini-3.6-flash` | `GEMINI_API_KEY` | A medianoche del Pacífico |
| 3 | OpenRouter | `google/gemma-4-31b-it:free` y, en la misma petición, `z-ai/glm-5.3:free` | `OPENROUTER_API_KEY` | A las 00:00 UTC |

Las claves las crea y las pone Miguel; basta una para que el chat funcione.

### Cambio automático
- Cualquier fallo pasa al siguiente: 429, cupo agotado, error 5xx u otro, tiempo agotado, sin conexión, falta la clave o la
  clave se rechaza.
- **Un intento por proveedor y pregunta**, sin reintentos. Cada uno tiene su `espera_s` (15, 22 y 22 s) y la pregunta entera,
  `tiempo_total_s` (60 s). Las esperas deben caber en el total, para que el último tenga turno aunque los otros dos se cuelguen.
- Un proveedor que no responde o tarda demasiado pasa al final de la cola durante `pausa_429_s`: las preguntas
  siguientes no vuelven a esperarlo. Se le sigue preguntando si fallan los demás, y con un modelo elegido va primero.
- Repetir la misma pregunta, con la misma conversación, operación y dibujos, sin que haya cerrado otra vela y en
  menos de 5 minutos, devuelve la respuesta guardada: es instantánea, no gasta cupo y la app lo dice. Es de cada usuario.
- Tras un 429 el proveedor queda en pausa lo que diga `Retry-After` (como mucho un día) o `pausa_429_s` (5 minutos).
- Si fallan los tres, el chat dice por qué falló cada uno y el resto de Zentora sigue funcionando.
- Con la respuesta, el chat muestra qué proveedor y modelo contestó, y Nexa lo guarda en `datos/chat/cupo.json`.

### Sin gasto
- **Lista cerrada** de modelos por proveedor en `nexa/chat/modelo.py` (en OpenRouter, solo los `:free`). Nexa no arranca si
  `config.yaml` pide otro, y el servidor rechaza con un 400 cualquier otro que pida la app. Las direcciones también están
  fijas en el código.
- **El programa no puede saber si una cuenta tiene facturación activa. Debe estar desactivada en Google y en Groq:** sin
  facturación no pueden cobrar. En Gemini, el proyecto de la clave no debe tener una cuenta de facturación; en Groq, plan
  «Free», sin tarjeta. En OpenRouter, sin crédito comprado.
- **Cupo propio por proveedor**, por minuto y por día, guardado en disco (un reinicio no lo olvida) y contando las
  fallidas. La variable `NEXA_CUPO` lo desvía a otro archivo para pruebas y revisiones.

| Proveedor | Límite gratuito | Cupo de Nexa |
|---|---|---|
| Gemini | Google no publica cifras: se ven en [AI Studio](https://aistudio.google.com/rate-limit) | 5 por minuto, 20 al día **(supuesto)** |
| OpenRouter | [20 por minuto y 50 al día](https://openrouter.ai/docs/api/reference/limits) | 18 y 45 |
| Groq | [Tabla de límites](https://console.groq.com/docs/rate-limits): el 2026-12-22, 10 por minuto, 100 al día, 8.000 tokens por minuto y 200.000 al día **(supuesto: la página la presenta como del plan Developer; el límite gratuito no está confirmado)** | 2 y 50 |

**Comprobado el 2026-12-22** en la documentación oficial: `gemini-3.5-flash`, el modelo pedido, está
[obsoleto](https://ai.google.dev/gemini-api/docs/deprecations) y Google redirige sus peticiones a `gemini-3.6-flash`, que
tiene nivel gratuito: Nexa usa ese directamente. También se permite `gemini-3.8-flash`, el Flash más nuevo.

### Privacidad
- Se envían el mercado, las medidas, la pregunta, el historial del chat y los dibujos del trader (tipo, precios y horas);
  nunca claves, saldo ni datos de la cuenta.
- Las claves solo se leen de `.env` (una variable del sistema no vale), en cada pregunta; no salen de Python ni se registran.
- **Gemini gratuito** [usa lo que recibe para mejorar sus productos](https://ai.google.dev/gemini-api/terms) y puede leerlo
  una persona; un proveedor de OpenRouter gratuito puede guardarlo. Groq dice no conservarlo ni entrenar con ello. El chat
  avisa: «No escribas datos personales» y que el chat se guarda.
- Las condiciones de Gemini exigen el nivel **de pago** para ofrecer la app a usuarios del Espacio Económico Europeo, Suiza o
  el Reino Unido: antes de abrir Zentora a otras personas hay que mirarlo.

### Elegir modelo (E7.4-b)
Solo en la pestaña «Ajustes», sin plegable y con su explicación en una ayuda, entre los de `config.yaml` (`/api/opciones` los lista). El elegido y su
proveedor van primero y los demás quedan de reserva; «Automático» (el valor por defecto) no envía nada.

- **Más adelante:** con el registro (E12.1) se puede ver cuál explica mejor y ponerlo primero.

## Decisiones que faltan
| Pregunta | Opciones | Recomendación |
|---|---|---|
| ¿Dónde se ejecuta? | En el equipo de Miguel, o en un servidor para otros usuarios | En tu equipo primero; el acceso con Supabase (E7.8) antes de abrirlo a otros |

## Orden propuesto
1. Gráfico con velas en vivo (E7.2).
2. Líneas de la operación y ficha de riesgo (E7.3 en parte): útil sin modelo de lenguaje.
3. Dibujos automáticos de tendencia, zonas y barridas (E7.3).
4. Chat (E7.4 y E7.5).
5. Acceso, novedades y prueba con Miguel (E7.6 a E7.9).

**Criterio de paso (propuesto):** Miguel lo usa y, antes de cada operación, sabe cuánto arriesga y
cuánto le cuesta sin calcularlo a mano. Sustituye al de «entender cada entrada».
