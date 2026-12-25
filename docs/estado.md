# Estado del proyecto

Foto del momento actual. Se **reescribe** para reflejar la realidad, no es un historial
(para eso está el [CHANGELOG](../CHANGELOG.md)).

## Ahora
- **Lista de espera (E7.9, en curso):** `POST /api/solicitud` guarda nombre y correo en `solicitudes` con la clave pública,
  sin sesión, con campo trampa y tope de envíos (**supuesto**: 5 cada 10 minutos por visitante y 30 por hora). Un correo
  repetido responde igual. Sin migración nueva. Probado con un Supabase simulado; falta probarlo con el real.
- **Tu cuenta (E7.40, DEC-081, en revisión):** en `/perfil`, pulsando tu nombre, se cambian foto, nombre, usuario y
  contraseña. Probado de punta a punta con un Supabase simulado, a 320-1440 px; sin teléfono real.
  La migración `0005` está aplicada en el proyecto real (2026-12-24); falta probarlo entrando con una cuenta real.
- **Dibujos, historial del chat y preguntas a Nexa (E7.5, E7.15, E7.16, E7.18 y E7.39):** revisados y aprobados
  (2026-12-24). E7.24 espera que Miguel apruebe un ejemplo completo.
- **Acceso y registro (E7.8 y E12.1):** revisados y aprobados (2026-12-24). Falta que Miguel los pruebe con cuentas reales.
- **Cuenta y perfil (E7.8 y E12.1, DEC-072):** acceso con Supabase, chats y operaciones guardados y perfil del
  trader ([detalle](18-cuenta-y-perfil.md)). Módulo en `nexa/cuenta/` y rutas en `nexa/servidor/cuenta_api.py`. Pantallas de acceso,
  «Apuntar en mi registro» y la página «/perfil» (DEC-076: cifras, gráficos, calendario de días y operaciones, con ShadCN) hechas,
  probadas en el navegador con un Supabase simulado. La migración `0003` está
  aplicada en el proyecto real (2026-12-23). **Falta probarlo entrando con una cuenta real** y en un teléfono.
  **Sin iniciar sesión no se puede usar la app.**
- **Pantalla de acceso rediseñada (2026-12-23, sin revisar):** casilla y avisos propios, el ojo dentro del campo, cómo
  pedir una cuenta y página `/terminos` (borrador sin revisión legal). Probada con sesión simulada, sin teléfono real. Corregido: un estilo de las tarjetas le
  encogía la letra y a 360 px el formulario se salía de su caja.
- **Rutas (DEC-082, sin revisar):** `/` presentación, `/auth` acceso y `/app` la app; `/inicio` ya no existe.
- **Presentación en `/` (E7.46, DEC-083, en revisión):** primera pantalla con el vídeo en un reproductor propio; el
  desplazamiento se bloquea hasta verlo o saltarlo («Saltar», a partir de la mitad) y se suelta solo si falla o no
  avanza en 8 s. Neón en los bordes, red de puntos de fondo, tarjetas animadas y lista de espera. Corregidos los tres fallos de la primera revisión; en revisión otra vez. El vídeo es el
  anterior (67 s): Miguel hará otro aparte. Probada en Edge sin pantalla; falta teléfono real. La app solo atiende en
  este equipo: hasta publicarla (E7.43) la lista no recibe a nadie de fuera.
- **Logotipo (DEC-080, E7.38):** en revisión. `Logo.tsx` en la cabecera, el acceso y la presentación, e iconos de pestaña y de
  móvil; sin teléfono real. [Cómo usarlo](17-rediseno-zentora.md#logotipo-dec-080). Es el «C · Relevo» del ZIP de Miguel adaptado a los
  colores de la app, con el trazo algo retocado: no es una copia exacta.
- **Perfil en rejilla (sin revisar):** `/perfil` reordenado con el resultado total y su curva como pieza principal, y un
  esqueleto mientras carga. Probado en un navegador sin pantalla con datos simulados; falta una cuenta y un teléfono reales.
- **«Operación» y «Ajustes» más visuales (pedido de Miguel, sin revisar):** tres pasos con icono, el de ajustar Stop y
  Objetivo resaltado con sus dos campos dentro, y el riesgo de Nexa como tres niveles dibujados. La regla de diseño
  visual está en `AGENTS.md`. Falta un teléfono real.
- **Etapa 11 en curso (DEC-062):** Nexa en automático **solo en cuentas de práctica** (testnet de Binance y papel de IBKR). [Reglas](15-automatico.md). Programado: conexión y lectura de saldo (`python -m nexa saldo`). Envío y cancelación de órdenes. Límites de DEC-061 y botón de parada (`parar`, `reanudar`). Bucle automático con la financiación (`operar`) y vigilante (`vigilar`). Registro e informe semanal (`informe-semanal`). Publicado en la 0.45.0; el paso a Binance Demo, revisado y publicado en la 0.45.1. **Primer arranque en Demo (2026-12-20):** abrió la cobertura de BTC y ETH, pero `operar` se cayó al leer la respuesta de cada orden de futuros; corregido consultando la orden. Registro, estado, parada, informes y turno pueden ir a Supabase (`automatico.almacen`, DEC-063); la migración `0002_operar.sql` está aplicada. `/salud` dice la versión y el commit, y `comprobar` avisa si no es la última publicada (en Render, tras desplegarla). Servidor con `/salud` (`python -m nexa.nube`), `render.yaml` y aviso cada 10 minutos desde GitHub Actions. `parar` anota sus órdenes (sin pedir precios antes de cerrar) y el informe recoge las antiguas nunca informadas (en Render, tras un «Manual Deploy»). **Desplegado el 2026-12-20:** `nexa-practica` en Render opera la financiación en Demo con el turno en Supabase; en el equipo de Miguel no corre `vigilar`. El despliegue (0.46.0) y el registro de `parar` (0.47.0, con ajustes en la 0.47.1) están revisados. Un fallo al conectar con IBKR ya no impide que `parar` cierre Binance. Adaptado a Binance Demo (`demo-api` y `demo-fapi`) y a los nombres de `.env` de Miguel.
- **Objetivo (DEC-057):** rentabilidad con seguimiento de tendencia en varios mercados reales, mostrados en Zentora.
  Los índices sintéticos se [archivaron](archivo/sinteticos/README.md) como laboratorio y vuelven solo a la guía (DEC-065).
  **No hay ventaja demostrada.**
- **Rumbo de Nexa (DEC-064):** guía → registro del trader → propuestas con probabilidad y riesgo → automático solo si
  ganan en datos no vistos. Hoy va por el paso 1. Detalle en la [etapa 12](08-plan-de-trabajo.md#etapa-12--de-la-guía-al-automático).
- **Etapa 10 cerrada sin ventaja (DEC-058):** cobrar la financiación aprobó en 2020-2024 (7,26 % anual) y no se
  confirmó en 2025-2026 (1,29 %, se pedía 4 %). La confirmación ya se miró y no se repite. Cifras en
  [Financiación](14-financiacion.md).
- **Fase actual:** etapa 7, gráfico de Zentora y guía al trader. Sprints y tareas en el [Tablero](tablero.md); los
  agentes siguen el [Proceso de trabajo](10-proceso-de-trabajo.md).
- **Sintéticos (E7.11, DEC-075, en revisión):** 45 índices de Deriv en `sinteticos` de `config.yaml`, con velas, ficha,
  dibujos y chat sin noticias. La ventana de mercados tiene pestañas (Sintéticos, Criptomonedas, Divisas, Metales e
  Índices bursátiles) con grupos y nombres en español (E7.31, en revisión), busca en todos y sigue en vivo los que se ven; probada en un navegador sin pantalla. El swap se toma como % anual **(supuesto, comprobado solo en Boom 500)**.
- **Planes de entrada (DEC-077, E7.42 en revisión):** si se pregunta por una entrada, Nexa propone compra y venta con el
  riesgo elegido en «Ajustes» (conservador, prudente o agresivo). **No está comprobado que ganen**; reglas: **supuesto**.
- **Tono de Nexa (en revisión):** contesta primero lo preguntado y conversa; solo recorre el gráfico cuando hace falta.
- **Respuestas de Nexa (E7.49, en revisión):** se le piden breves y ya no se cortan: lo largo sigue en otro paso.
  Probado con respuestas simuladas, no con el modelo real.
- **Nexa cambia la temporalidad (E7.51, en revisión):** el gráfico pasa a la que nombra el paso que se lee. Probado con
  respuestas simuladas, no con el modelo real.
- **Activo sobre el gráfico (E7.52, en revisión):** mercado y temporalidad arriba a la izquierda, desde 1024 px.
- **Mano al arrastrar (E7.53, en revisión):** visto en Edge sin pantalla a 1440 px.
- **Historial del chat (E7.39):** «Historial» y «Nueva» en el chat; cada mensaje se copia, se cita, se reacciona,
  se edita (los propios) y se elimina. La migración `0004` está aplicada ([detalle](18-cuenta-y-perfil.md#historial-del-chat)).
- **Chat rediseñado (en revisión):** tus mensajes a la derecha, cada uno con su hora (con fecha si no es de hoy) y sus
  acciones; sin cupo, el aviso es de una línea y no deja enviar durante un minuto. El historial carga por tandas y las preguntas sugeridas cambian según el mercado.
- **Mercados en Zentora:** 12 reales (BTCUSD, ETHUSD, oro, plata, 4 pares de divisas y 4 índices bursátiles), con velas en
  vivo de la API pública de Deriv, de 1m a 1D (`python -m nexa servir` y `npm run dev` en `zentora/`). El petróleo no
  está: esa API no lo da. Contrato, lote, spread y swap de cada uno en `config.yaml` (`mercados`), leídos de la web
  de Deriv el 2026-12-20; el spread es el mínimo publicado. `/api/precios` da el último precio y el cierre del día anterior de cada uno sin esperar a
  Deriv: los renueva por detrás cada minuto como mucho y pide los de todos al arrancar. Las velas del análisis se
  guardan hasta que cierra la siguiente. Todo va por **una sola conexión** y dos cupos por minuto (E7.28, en revisión):
  los 57 precios están en 1,4 a 3 s (antes, 20 en 20 s) y una temporalidad nueva en 0,4 a 0,8 s (antes, 1,3 a 2,1 s).
  Las velas se guardan en Nexa y en el navegador, que precarga las 7 temporalidades (E7.29, en revisión);
  «Colocar operación» espera a que Nexa confirme el precio. La vela se mueve cada segundo con el flujo de precios de
  Deriv (E7.30, en revisión). En la app, el mercado se elige en una
  ventana con buscador que los muestra (E7.25, en revisión); los pide al cargar y recuerda los últimos 10 minutos. Con una API anterior avisa de que hay que reiniciarla.
- **Carpetas (DEC-048):** `nexa/` (el agente, en Python), `zentora/` (la app, Next.js) y `tests/`; los
  comandos son `python -m nexa ...` desde la raíz.
- **E7.2-a:** la app rechaza peticiones con otro nombre de equipo (`zentora/src/proxy.ts`), hay pruebas de
  que la API solo escucha aquí y respeta el ritmo de Deriv, y la guía explica cómo arrancarla. Revisado.
- **Ficha de riesgo (E7.3-a, DEC-057):** pérdida, ganancia, spread, swap (se paga o se cobra), lote máximo y avisos
  en los 12 mercados. Los importes en yenes y euros se pasan a USD con el último cierre diario.
- **E7.3-b:** la ficha ya no avisa de más en el límite exacto de 2 USD y rechaza números descomunales (400).
  Revisado y publicado en la 0.39.1. Queda un caso extremo en E7.3-c.
- **Dibujos automáticos (E7.3):** el gráfico muestra las zonas de liquidez más cercanas (3 por lado), las últimas
  barridas (10 por lado) y la tendencia de 1H y 15m, sin la vela en formación (`nexa/analisis/dibujos.py`, ruta
  `/api/dibujos`). Se pueden ocultar. Aprobado en la segunda revisión y publicado en la 0.40.0; detalles menores en E7.3-e.
- **Descarga:** `python -m nexa descargar` baja las velas de los mercados de `config.yaml`, sin token, y se detiene
  si fallan dos archivos seguidos.
- **Laboratorio que se conserva:** backtest (hay que definir `backtest.tramos`; solo mercados en USD), referencia al
  azar, filtros de descarte, temporalidades, BTC y tendencia multiactivo. La tendencia por fuerza (DEC-024) y las
  zonas se ajustaron con un índice sintético: en mercados reales son un **supuesto**.
- **Datos locales:** los de Boom y Crash y las marcas de la revisión a ciegas están en `datos/archivo/sinteticos/`.
- **Versionado (DEC-031):** `scripts/versiones.py` valida los commits (hook `commit-msg`, Conventional
  Commits) y calcula, comprueba y etiqueta la versión SemVer; versión actual (0.50.0) en `nexa/__init__.py`. La etiqueta
  `v0.39.1` quedó en el commit anterior al de publicación (mismo código, sin el número nuevo) y no se mueve.
- **Nada sin subir (DEC-032):** el hook Stop de `scripts/contexto.py` avisa si quedan cambios sin
  confirmar o commits sin subir antes de terminar.
- **Acceso a Zentora (DEC-034):** el proyecto `zentora` de Supabase existe (organización Personal
  Projects, plan gratuito, región São Paulo), con el registro público desactivado y
  `supabase/migrations/0001_acceso.sql` aplicado (tabla `solicitudes` con RLS: el público solo
  inserta). Falta que Miguel ponga `SUPABASE_URL` y `SUPABASE_SERVICE_ROLE_KEY` en su `.env`. `python scripts/alta_usuario.py <correo> "<nombre>"`
  crea la cuenta de una persona aceptada con usuario y contraseña al azar (lee `SUPABASE_URL` y
  `SUPABASE_SERVICE_ROLE_KEY` del `.env`).
- **Riesgo:** la pérdida máxima por operación es el 1 % del saldo (DEC-061), ver [Riesgo](03-gestion-de-riesgo.md).
- **BTC en Binance (etapa 8), cerrada (DEC-054):** se midieron reglas de liquidez, las entradas de Miguel, datos que no
  son precio, calendario macro y LightGBM. Solo la señal del público (ratio de cuentas muy corto, 4H) pasó en
  entrenamiento y validación; en la reserva, abierta una vez, **no se confirmó** (126 operaciones, +0,023R netas,
  supera al 81 % del azar y hacía falta el 95 %). Cifras en [BTC en Binance](12-btc-binance.md). El código y los
  comandos `btc*` y `descargar-binance` quedan como registro. Nunca se operó.
- **Miedo y codicia (E8.15, DEC-055):** `python -m nexa btc-miedo`. Comprar con miedo extremo y vender con codicia
  extrema pierde tras costes (132 operaciones, −0,10R): **no aprueba**; el sentimiento solo sirve como contexto en
  Zentora. La confirmación no se miró. Revisado y
  publicado en la 0.39.0.
- **Etapa 9 cerrada sin ventaja (DEC-056):** la tendencia de 12 meses en 13 mercados, sin optimizar, no aprueba
  (Sharpe 0,17 tras costes y peor caída del 60 %). La reserva no se ha mirado. Cifras en
  [Tendencia en varios mercados](13-tendencia-multiactivo.md#resultado-en-el-descubrimiento-e91-2026-12-20).
- **Siguiente paso:** que Miguel publique en Render la 0.48.0 («Manual Deploy», [guía](16-despliegue-practica.md)) y confirme las candidatas. En Zentora, el modelo del chat se
  elige en la pestaña «Ajustes» (E7.4-b): «Automático» por defecto y solo los de `config.yaml`.
- **Rediseño (E7.14, [diseño](17-rediseno-zentora.md), DEC-070):** pantalla principal aprobada por Miguel (paneles desde
  1024 px, hoja inferior por debajo, selector propio sobre React Aria). Chat nuevo con dictado del navegador (DEC-071),
  pendiente de su visto bueno y probado solo con respuestas y voz simuladas. Sin revisar.
- **Mosaico y tema claro (DEC-073, pedido el 2026-12-23, sin revisar):** barra del usuario arriba, controles sobre el
  gráfico y panel a la derecha; tema oscuro o claro; el perfil se abre en su página desde el menú de la cuenta; «Recordarme» mantiene la sesión 30 días. Probado con una sesión simulada y sin teléfono real.
- **Mejoras de Zentora (E7.20 a E7.23, en revisión):** pasos de Nexa con iconos, progreso y deshacer; ayudas en la
  ficha; «Capas» condensada; confirmación al quitar una operación, con ajuste guardado. En el chat se puede volver a
  cualquier paso de una respuesta anterior, con sus dibujos.
- **Dibujo (E7.15 y E7.16, pedidas por Miguel el 2026-12-23, sin revisar):** capa propia en `zentora/src/capa/` y
  herramientas de línea horizontal, línea de tendencia y zona, guardadas en este navegador por mercado **(provisional)**.
  Probadas con ratón y dedo en un navegador sin pantalla; falta un teléfono real.
- **Nexa y los dibujos (E7.24 y E7.18; el revisor pidió arreglos en estas y en E7.16, hechos y por revisar):** nueve tipos de dibujo sin precios inventados, el paso actual
  resaltado y con desplazamiento, precios que se pulsan, tus dibujos enviados a Nexa y «Copiar a mis dibujos». Dos
  preguntas reales (contestó Groq) siguieron el formato; falta probarlo con Gemini y OpenRouter. Tras actualizar hay que
  reiniciar `python -m nexa servir`. La línea de tendencia probada con el modelo real (Groq) el 2026-12-23; desde entonces la línea sale del máximo o mínimo del último tramo de 96 velas (giros de 8 velas a cada lado). Nexa puede señalar un precio que se le nombre si es de una vela. El chat tiene «Limpiar dibujos», con deshacer. Los de Nexa
  siguen al cambiar de temporalidad.
- **Barra abajo (E7.34, DEC-078, en revisión):** los controles van bajo el gráfico, con temporalidades favoritas en
  escritorio; en móvil, la cuenta en «Ajustes». Miguel aprobó el diseño junto con E7.33 (2026-12-23).
- **Panel lateral (E7.36 y E7.37, en revisión):** Ajustes en tarjetas y flechas que giran. «Operación» explica los pasos
  con «Preparar operación» abajo y pide ajustar stop y objetivo. Las «opciones avanzadas» ya no existen: el modelo del
  chat está a la vista. Visto en Edge sin pantalla a 360 y 1440 px, en los dos temas; sin teléfono real.
- **Plegar el panel lateral (sin revisar):** en escritorio se pliega y se muestra con un rebote corto; con «menos
  movimiento» activado en el sistema, el cambio es inmediato. Visto en Edge sin pantalla a 1440 px.
- **Menú de la cuenta (sin revisar):** avatar con iniciales, una ficha de color por opción, filas que entran escalonadas
  y «Cerrar sesión» en rojo. El tema se cambia solo desde este menú (en móvil, desde «Ajustes») y el menú sigue
  abierto al cambiarlo. Visto en Edge sin pantalla a 1440 px.
- **Aspecto del gráfico (E7.35, DEC-079, en revisión):** botón para elegir velas, velas rellenas, barras, línea o área;
  se recuerda en este navegador. Visto en Edge sin pantalla a 360 y 1440 px; sin teléfono real.
- **«Dibujar» (E7.33, en revisión):** tarjetas en columnas iguales, en hoja inferior por debajo de 1024 px.
- **Capas en «Ajustes» (E7.47, pedido de Miguel, en revisión):** ya no hay botón «Capas» ni lista de tendencias; por
  debajo de 1024 px la tendencia no se ve. Visto en Edge sin pantalla a 360 y 1440 px, en los dos temas; sin teléfono real.
- **Ayudas (E7.32, en revisión):** se abren por encima de todo y ninguna caja las recorta. Con ratón solo se abren
  encima de la «i» (E7.48, en revisión; medido en Edge sin pantalla).
- **Velas al cambiar de mercado (E7.50, en revisión):** se ven aunque antes se hubiera estirado el eje de precios o mirado el
  pasado. Reproducido y comprobado en Edge sin pantalla a 1440 px.
- **Gráfico (DEC-069):** sin motor propio, sobre Lightweight Charts. Los indicadores (E7.17) quedan para después.
  Falta mostrar el texto de atribución de la librería (E7.2-b). [Plan](11-diseno-zentora.md#gráfico-dec-069).
- **Chat de Nexa (E7.4-e, DEC-067):** `nexa/chat/modelo.py` prueba Groq, Gemini y OpenRouter, en ese orden (DEC-074) y solo en sus
  niveles gratuitos (`chat` en `config.yaml`; claves solo de `.env`), con cupo propio por proveedor (`nexa/chat/cupo.py`), pausa
  tras un 429, 60 s como máximo por pregunta y el que falla o se cuelga al final de la cola durante 5 minutos; una pregunta repetida en la misma vela sale de una caché en memoria (la prueba real de hoy: Gemini no contestó en 22 s, OpenRouter falló y Groq tardó 1,6 s) ([detalle](11-diseno-zentora.md#modelo-de-lenguaje-dec-066-y-dec-067)). Las
  pruebas usan un contador temporal (`NEXA_CUPO`), nunca `datos/chat/cupo.json`: falla la que intente escribirlo. Nexa habla al trader del mercado, sin mencionar programas ni de dónde salen las cifras. Sabe los próximos datos de
  EE. UU. (Fed, inflación y empleo, fase 1 del fundamental, E7.27 en revisión), que la app también muestra sobre el gráfico y en «Operación». También recibe titulares recientes del mercado (fase 2, E7.41 en revisión), que se ven con su fuente y enlace bajo «Próximos datos» (fuentes: **supuesto**). La conversación de cada mercado sigue en pantalla al ir a «Mi perfil» y volver (se pierde al recargar). El chat no repite el título bajo las pestañas y el aviso bajo el campo ocupa una línea, sin quitar alto a la conversación. La app muestra quién contestó y el aviso corto
  de privacidad. **`POST /api/chat` (E7.4):** Nexa manda al modelo el mercado, el precio, la tendencia, las zonas, las
  barridas y la ficha de la operación colocada (nunca el saldo ni datos de la cuenta); la respuesta son pasos con texto y
  dibujos que solo pueden citar niveles que Nexa calculó. **El panel está en la app:** pestaña «Nexa» del panel
  lateral (en pantallas estrechas, la hoja inferior), con pasos que se dibujan al mostrarse y botón para borrar los dibujos.
- **Prueba real del chat (2026-12-22):** una pregunta por `POST /api/chat` la contestó Gemini (`gemini-3.6-flash`), con JSON
  y dibujos válidos, y una llamada directa validó la clave de Groq. E7.4-e está revisada (0.50.0). La leyenda y el chat aclaran que una zona no es un punto de entrada (E7.4-g, en revisión). La API ya no imprime una
  traza cuando el navegador cancela una petición.
- **Tamaño y capital (DEC-060, E4.8):** un % fijo del saldo actual (0,5 a 1, por defecto 0,5). Con el saldo, la
  ficha calcula el lote (0,5 % si no se escribe otro porcentaje). Está en la app (la opción, desde la 0.42.0).
  Los aportes de dinero y la regla de parada están escritos, sin programar (E4.9).
- **Límites en % del saldo (DEC-061, E4.10, revisado):** la ficha y el backtest ya no tienen cifras en USD. Sin
  saldo la ficha no muestra límites; el backtest pide `backtest.saldo_inicial`. El riesgo abierto entre varias
  operaciones no se calcula: nada lleva más de una abierta.

## Etapas

| Etapa | Descripción | Estado |
|---|---|---|
| 0 | Diseño, estructura y documentación | Hecha |
| 1-3 | Sintéticos: estrategia de spikes, filtro de IA y refuerzo ([archivo](archivo/sinteticos/README.md)) | Cerradas sin ventaja (DEC-041) |
| 4 | Personalización, modos automático y manual, MT5 y prueba en demo | En pausa |
| 5 | Estilo largo plazo (holdear varios días) | Sustituida por la 9 (DEC-057) |
| 6 | Dinero real con importes pequeños (solo si Miguel lo decide) | En pausa |
| 7 | Zentora: gráfico de velas propio con chat de IA | En curso |
| 8 | Buscar ventaja en BTC (Binance) | Cerrada sin ventaja (DEC-054) |
| 9 | Seguimiento de tendencia en varios mercados | Cerrada sin ventaja (DEC-056) |
| 10 | Cobrar la financiación de futuros de cripto | Cerrada: no se confirmó (DEC-058) |
| 11 | Nexa en automático en cuentas de práctica | En curso |
| 12 | De la guía al automático: registro, propuestas y automático | Sin empezar (después del chat) |

Detalle de cada etapa y su criterio de paso en el [Plan de trabajo](08-plan-de-trabajo.md).

## Preguntas pendientes para Miguel
- Si sobra algún sintético de los 45 (DEC-075), y qué mercados de IBKR entran en la cesta (DEC-065).
- Qué mercados cuentan como correlacionados además de BTC y ETH (DEC-061). No urge mientras no se opere.
- Chat (DEC-067): claves `GEMINI_API_KEY`, `OPENROUTER_API_KEY` y `GROQ_API_KEY` en `.env`, y la facturación desactivada en
  Google y en Groq. Revisar en AI Studio los límites gratuitos de Gemini.

## Por comprobar
- **Control de cuenta demo:** la regla antigua (token que empieza por `VRTC`) no aparece en la
  documentación actual de Deriv. La API nueva separa los WebSocket `demo` y `real`. Diseñar la
  comprobación sobre eso **antes** del modo automático.
- **Token de Deriv expuesto:** Miguel pegó uno en el chat el 2026-11-30 y después dijo que ya
  guardó el suyo en `.env`. Falta confirmar que revocó el expuesto y que es otro.
- **Contraseña de MT5 expuesta:** Miguel pegó la de su cuenta demo en el chat el 2026-11-30.
  Debe cambiarla.
- **OneDrive:** la carpeta del proyecto se sincroniza con la nube, también un futuro `.env`.
  Decidir cómo evitarlo antes del modo automático (afecta a DEC-007).
