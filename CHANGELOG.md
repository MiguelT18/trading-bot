# Registro de cambios (CHANGELOG)

Todos los cambios del proyecto se anotan aquí, del más reciente al más antiguo.
Formato de cada entrada: fecha, versión y lista de cambios (Añadido / Cambiado / Eliminado / Corregido).

## [0.50.0] · 2026-12-22 · Tres proveedores gratuitos en el chat

### Cambiado
- El chat pregunta ahora a tres proveedores gratuitos, en este orden: Gemini, OpenRouter y Groq. Si uno falla, está saturado, llegó a su límite o le falta la clave, pasa solo al siguiente; una pregunta tarda como mucho un minuto en ellos.
- Debajo de cada respuesta se ve qué proveedor y modelo contestó.
- Cada proveedor tiene su propio tope de preguntas, por debajo de lo gratuito, y tras avisar de un límite descansa unos minutos.
- Pon las claves `GEMINI_API_KEY`, `OPENROUTER_API_KEY` y `GROQ_API_KEY` en `.env` (basta con una). Ya no se leen de las variables del sistema. Deja la facturación desactivada en Google y en Groq: así no pueden cobrarte.
- Si cambiaste a mano la sección del chat en `config.yaml`, tiene una forma nueva.
- Para usar esta versión, reinicia `python -m nexa servir`.

### Añadido
- Aviso en el chat: «No escribas datos personales: el proveedor gratuito puede usar lo que escribas».

## [0.49.0] · 2026-12-21 · Chat con Nexa

### Añadido
- Pestaña «Chat con Nexa» a la derecha del gráfico: preguntas lo que ves y Nexa lo explica paso a paso, dibujando en el gráfico las líneas, flechas y notas que cita (solo sobre zonas, barridas y precios que ya calculó). No predice ni recomienda comprar o vender.
- Los dibujos del chat se pueden borrar con un botón.
- Pestaña «Ajustes» con el modelo del chat como opción avanzada: «Automático» por defecto o uno de los modelos gratuitos de la lista.
- Necesita la clave `OPENROUTER_API_KEY` en `.env`; sin ella el chat avisa y el resto de Zentora sigue igual. Solo usa modelos gratuitos, con un tope de 20 preguntas por minuto y 50 al día (las fallidas también cuentan) y sin reintentos.
- Nexa nunca envía tu saldo ni datos de la cuenta al modelo; si has colocado una operación, solo ve sus precios.
- Si los modelos gratuitos están saturados, el chat lo dice con un mensaje distinto al de cupo agotado.

## [0.48.0] · 2026-12-20 · Saber qué versión corre en el servidor

### Añadido
- La dirección `/salud` del servidor de práctica dice ahora la versión y el commit que está ejecutando, sin saldos ni otros datos.
- `python -m nexa.nube comprobar` compara tu equipo y el servidor con la última versión publicada y avisa si alguno se quedó atrás.
- Para verlo en Render hay que publicar allí a mano («Manual Deploy»).

## [0.47.1] · 2026-12-20 · El botón de parada cierra sin esperar al precio

### Corregido
- `parar` ya no pide el precio antes de cerrar, así que una consulta lenta no lo retrasa. El deslizamiento de esas órdenes se mide después y es aproximado; el informe lo dice.
- El informe semanal ya no puede confundir dos órdenes de monedas distintas con el mismo número.
- Para que Render lo use hay que publicar allí a mano («Manual Deploy»).

## [0.47.0] · 2026-12-20 · El botón de parada queda en el registro

### Añadido
- Las órdenes con las que `parar` cierra todo se anotan en el registro, después de cerrar.
- El informe semanal incluye las órdenes antiguas que ningún informe hubiera recogido, una sola vez.
- Para que Render lo use hay que publicar allí a mano («Manual Deploy»).

## [0.46.0] · 2026-12-20 · Nexa de práctica puede vivir en un servidor

### Añadido
- Todo lo preparado para que la Nexa **de práctica** (solo Binance Demo) funcione en Render sin tu equipo encendido, guardando en Supabase el registro, los informes y la parada. **Todavía no está desplegada ni probada contra Supabase o Render**, y no vale para dinero real.
- Un turno para que nunca operen dos Nexa a la vez y una dirección `/salud`, que no muestra saldos, con aviso al celular si deja de responder.
- `python -m nexa parar` detiene también la del servidor si tu `.env` tiene `NEXA_ALMACEN=supabase`; si no, te avisa de que solo vale en tu equipo.

## [0.45.2] · 2026-12-20 · Nexa ya no se cae al operar futuros

### Corregido
- En Binance Demo, Nexa se caía y se reiniciaba después de cada orden de futuros porque la respuesta llegaba incompleta. Ahora consulta la orden para saber cómo quedó, sin volver a enviarla.
- Si vuelve a caerse por un error, queda escrito en `datos/operar/errores.log`.

## [0.45.1] · 2026-12-20 · Nexa usa Binance Demo

### Corregido
- Las cuentas de práctica de Binance son ahora las de **Binance Demo**: crea ahí tus claves y guárdalas en `.env` como `BINANCE_DEMO_API_KEY` y `BINANCE_DEMO_API_SECRET`. La testnet de contado sigue admitida, con sus propias claves (`BINANCE_TESTNET_API_KEY` y `..._SECRET`). Los nombres anteriores ya no valen, y la antigua testnet de futuros tampoco.
- Un fallo al conectar con IBKR ya no impide que el botón de parada cierre Binance.

## [0.45.0] · 2026-12-20 · Nexa puede operar sola en cuentas de práctica

### Añadido
- Nexa puede enviar y cancelar órdenes por su cuenta **solo en cuentas de práctica** (testnet de Binance; la de papel de IBKR solo para saldo y parada por ahora). No hay forma de usar una cuenta real. **Todavía no se ha probado contra ninguna cuenta:** faltan tus claves de prueba.
- Lo que opera es una candidata **que no está aprobada** (cobrar la financiación de cripto, que no se confirmó): sirve para medir costes y comparar con las pruebas, no para ganar dinero.
- Antes de cada orden aplica tus límites sobre el saldo, y si una mitad de la cobertura falla, deshace la otra y te avisa.
- Botón de parada (`python -m nexa parar`): cancela y cierra todo. Si algo no se puede cerrar, te dice qué revisar a mano.
- Vigilante que la reinicia si se cae, avisos al celular, registro de cada operación e informe semanal.

## [0.44.0] · 2026-12-20 · Los límites de riesgo siguen a tu saldo

### Cambiado
- La ficha de riesgo ya no usa cifras fijas en dólares: los límites son un porcentaje de **tu saldo actual** (1 % por operación y 2 % al día) y te recuerda no pasar del 3 % con todo lo abierto (1,5 % entre Bitcoin y Ether). **Si no escribes tu saldo, no muestra límites.**
- Con tu saldo, la ficha calcula siempre el lote sugerido: arriesga el 0,5 % si no escribes otro porcentaje (como máximo, el 1 %).
- La prueba con datos históricos (backtest) dimensiona cada operación según el saldo que va quedando. **Antes de ejecutarla hay que indicar el saldo de partida** en la configuración.

La ficha no sabe qué tienes abierto ni cuánto llevas perdido hoy: esas dos cuentas las llevas tú.

## [0.43.0] · 2026-12-20 · La financiación de cripto no se confirma

### Cambiado
- **Cobrar la financiación de cripto no superó la segunda prueba.** Con datos de 2025 y 2026 que no se habían usado para esta regla habría rendido un 1,29 % anual, por debajo del 4 % que se exigía (lo que dan los dólares sin riesgo). La regla apenas tuvo caídas, pero paga demasiado poco para el riesgo de dejar el dinero en un exchange. Se descarta: no se prueba en demo ni con dinero.

### Añadido
- Orden para confirmar esa estrategia: por defecto solo hace un ensayo con datos ya usados; la confirmación real se abre una sola vez, con permiso expreso, y no se gasta si la descarga falla o faltan datos. Ya se usó.

## [0.42.0] · 2026-12-20 · Zentora pasa a mercados reales

### Cambiado
- El proyecto deja los índices Boom y Crash y trabaja con **mercados reales**. Zentora muestra 12: Bitcoin, Ether, oro, plata, cuatro pares de divisas y cuatro índices bursátiles (el petróleo no está disponible en la fuente de precios).
- La ficha de riesgo calcula en los 12 mercados, pasa a dólares (de forma aproximada) los que cotizan en yenes o euros y dice si el swap **se paga o se cobra**. El spread que usa es el mínimo publicado por Deriv: el real puede ser mayor.
- Con el mercado cerrado (fines de semana, noches) el gráfico se queda en las últimas velas, y en 1 minuto se ven muy pocas.
- Los ajustes de tendencia y de zonas todavía no se han comprobado en estos mercados. **Todavía no hay ninguna ventaja confirmada en ellos.**
- Si usas el proyecto desde la terminal: `config.yaml` lista `mercados` en lugar de `indices` y `mt5`, `temporalidades` usa `--mercado` en lugar de `--indice`, y antes de `backtest` hay que definir sus periodos (solo mercados en dólares). Vuelve a ejecutar `python -m nexa descargar` para bajar las velas nuevas.

### Añadido
- **Lote según tu saldo:** en la ficha puedes escribir tu saldo y un riesgo del 0,5 % al 1 %, y te dice el lote que arriesga como mucho esa parte; crece y baja con la cuenta y nunca pasa de 5 USD. Está apagado si no escribes el porcentaje, y avisa si supera tu máximo por operación. En yenes la conversión es aproximada y el riesgo real puede pasarse un poco. Es la regla para las pruebas en cuenta demo: en real no se activa sin una estrategia aprobada y tu autorización. El interés compuesto multiplica lo que ya se gana o se pierde, no crea ganancias.
- **Cobrar la financiación de cripto: primera prueba superada.** Probamos a comprar Bitcoin y Ether y a la vez vender la misma cantidad en futuros, para no depender de si el precio sube o baja y cobrar el pago periódico entre quienes operan futuros. Entre 2020 y 2024, descontadas comisiones y costes simulados, habría rendido un 7,26 % anual. No es regular: la mayor parte viene de 2020 y 2021; 2022 dio un 0,23 % y 2023 un 3,64 %. Es una simulación con datos pasados y falta comprobarla con 2025 y 2026. No incluye riesgos como la quiebra o el bloqueo de Binance, una liquidación en un movimiento brusco o que la moneda USDT pierda su valor, con los que se puede perder mucho o todo el capital. La app no opera con esto. Se repite con `python -m nexa descargar-financiacion` y `python -m nexa financiacion`.

### Eliminado
- Los estudios que solo servían para los índices sintéticos (órdenes `revisar` y `ventaja`, y la medición de su economía). Sus resultados quedan archivados en la documentación.

## [0.41.0] · 2026-12-20 · Seguir la tendencia en 13 mercados no pasa la prueba

### Añadido
- `python -m nexa descargar-multiactivo` baja los cierres diarios de 13 mercados (criptomonedas, oro, plata, petróleo, divisas e índices) hasta 2024, y `python -m nexa multiactivo` prueba una regla publicada: **comprar lo que subió en los últimos 12 meses y vender lo que bajó**, sin ajustar nada.
- Resultado: **no aprueba**. Tras costes rindió un 1,3 % anual, con un Sharpe de 0,17 (hacía falta 0,3) y una caída máxima del 60 % (se permitía un 25 %). Lo que se paga por mantener posiciones de un día a otro (swap) se lleva casi toda la ganancia.
- Esta vía queda cerrada. Los datos de 2025 en adelante siguen sin mirarse y no se ha operado nunca.

## [0.40.0] · 2026-12-20 · El gráfico marca zonas, barridas y tendencia

### Añadido
- El gráfico dibuja las **zonas de liquidez** más cercanas al precio (hasta 3 por encima y 3 por debajo) y las últimas **barridas** (hasta 10 de cada lado) como flechas. Cada una se puede ocultar con su casilla.
- Junto al gráfico se ve la **tendencia** de 1 hora y de 15 minutos, con su fuerza.
- Los dibujos solo usan velas ya cerradas: nada cambia por la vela que todavía se está formando.
- Son una descripción de lo que pasó, **no una señal de entrada**. Solo en BOOM500 se midió si la probabilidad de spike cambia cerca de las zonas de abajo o tras las barridas de 15 minutos, y no cambió. En los demás índices no se ha medido, y los ajustes se hicieron con BOOM500.

## [0.39.1] · 2026-12-20 · Ficha de riesgo: avisos más precisos

### Corregido
- Si la pérdida hasta el stop es **justo** el máximo por operación (por ejemplo 2,00 USD), la ficha ya no avisa de que te pasas.
- Con precios de entrada absurdamente grandes, la ficha ahora dice que no puede calcular en lugar de fallar al mostrar el resultado.

## [0.39.0] · 2026-12-20 · BTC se cierra; el miedo y codicia no sirve para entrar

### Añadido
- `python -m nexa descargar-miedo` baja el histórico del índice de miedo y codicia cripto (fuente: alternative.me), y `python -m nexa btc-miedo` prueba una sola regla: **comprar con miedo extremo (20 o menos) y vender con codicia extrema (80 o más)**.
- Resultado: **no aprueba**. De 2020 a junio de 2025 hizo 132 operaciones y perdió de media, ya con costes (unas 13,5 veces lo arriesgado en una operación en total), con una caída mayor que la permitida. Perdió menos que entrar al azar en días parecidos, pero perder menos no es ganar.
- El sentimiento queda **solo como contexto** en Zentora, no para decidir entradas.

### Cambiado
- **BTC se cierra como vía de ganar dinero.** La prueba final de la regla de la versión anterior se ejecutó una sola vez, con tu autorización: ganó muy poco (126 operaciones) y quedó por encima del 81 % de las compras al azar, cuando hacía falta el 95 %. No se ha operado nunca.

## [0.38.0] · 2026-12-19 · BTC: la prueba final está preparada, sin ejecutar

### Añadido
- `python -m nexa btc-reserva` **ensaya** la prueba final de la regla de BTC con los datos ya usados. No decide nada ni toca los datos guardados para esa prueba.
- La prueba de verdad solo se ejecuta escribiendo la opción completa `--abrir-reserva`, **una única vez** y con tu autorización. Si faltan datos o hay huecos grandes, se niega sin gastar el intento.
- **La prueba final no se ha ejecutado.** La regla sigue sin confirmar y no hay ninguna promesa de que gane dinero.

## [0.37.0] · 2026-12-19 · BTC: la regla pasa un segundo control, sigue sin confirmar

### Añadido
- `python -m nexa btc-tendencia` comprueba si la regla de BTC (comprar cuando la mayoría de las cuentas está muy vendida) es solo una forma de **comprar después de una subida**. La compara con 1.000 series de compras al azar hechas únicamente cuando BTC había subido en las 24 horas anteriores, con los mismos costes. La condición para aprobar se escribió antes de calcular.
- Resultado: **aprueba**. Comprar al azar tras una subida perdió de media; con la señal se ganó, y quedó por encima de las 1.000 series.
- **Sigue sin significar que vaya a ganar dinero:** se ha medido con los mismos datos de los que salió la idea. Los datos guardados para la prueba final siguen sin tocar, y solo se miran si tú lo autorizas.
- Queda propuesto qué resultado contaría como confirmado en esa prueba final. Aun así, puede fallar aunque la regla sirva: se estima que la aprobaría como mucho unas 7 de cada 10 veces.

## [0.36.0] · 2026-12-19 · BTC: la primera regla que pasa el examen, aún sin confirmar

### Añadido
- `python -m nexa btc-publico` prueba una sola regla en BTC: **comprar cuando la mayoría de las cuentas está muy vendida** (comparado con los 30 días anteriores), mirando cada 4 horas. Las reglas se escribieron antes de calcular el resultado.
- Resultado: es la primera prueba que **cumple el criterio** fijado. De octubre de 2020 a junio de 2025 hizo 484 operaciones y ganó unas 47 veces lo arriesgado en una operación, ya con comisiones y funding, mejor que comprar en momentos al azar.
- **Esto no significa que vaya a ganar dinero.** La idea salió de mirar esos mismos datos, así que en parte era de esperar. Además, suele comprar después de que BTC ya ha subido, 2022 terminó en pérdida y casi la mitad de los meses no ganan. Falta confirmarlo con datos nuevos; los guardados para la prueba final siguen sin tocar.
- Nexa todavía no propone entradas ni opera en BTC.

## [0.35.0] · 2026-12-19 · Más datos de BTC y un primer modelo de IA: aún sin ventaja

### Añadido
- `python -m nexa descargar-binance` baja ahora también, de los archivos públicos de Binance y sin cuenta, el **interés abierto** de BTC y cuántos traders están comprados o vendidos (todos y los más grandes), cada 5 minutos desde septiembre de 2020. Binance no publica las liquidaciones pasadas. Hace falta instalar las dependencias nuevas: `pip install -r requirements.txt`.
- Nexa conoce el **calendario de datos económicos de EE. UU.** de 2020 a 2026: reuniones de la Fed, inflación (IPC) y empleo, con su hora exacta.
- `python -m nexa btc-datos` mira si esos datos cambian hacia dónde va BTC en las horas siguientes. Lo único claro: cuando la mayoría de las cuentas está más vendida de lo normal, BTC tiende a subir, y al revés. Es una observación, todavía no una regla probada.
- `python -m nexa btc-ia` prueba un primer **modelo de IA** (LightGBM) que junta todo: precio, liquidez, datos de Binance y calendario. Se pone a prueba como en la realidad: cada trimestre aprende solo con lo que ya había pasado y se mira cómo le va en los tres meses siguientes, con los costes reales de Binance.
- Resultado: **el modelo no cumple el criterio**. Acierta algo más que tirar una moneda y gana un poco antes de costes, pero la comisión y el funding se comen esa ventaja y termina perdiendo. Por eso Nexa sigue sin proponer entradas en BTC. Los datos guardados para la prueba final siguen sin tocar.

## [0.34.0] · 2026-12-19 · Tus entradas en BTC: tampoco hay ventaja

### Añadido
- `python -m nexa btc-entradas` prueba en BTC tus dos formas de entrar: la **anticipada** (la orden unas velas pequeñas antes de la zona) y la de **retroceso**, con zonas de 1 y 4 horas, comprando y vendiendo, con los costes reales de Binance y sin tocar los datos de la prueba final. Aclaración sobre la 0.33.0: aquel «giro tras la barrida» **no era tu entrada anticipada**; la tuya se ha probado ahora.
- Resultado: **ninguna cumple el criterio**. Las 8 variantes pierden antes y después de costes y ninguna gana de forma distinguible a entrar al azar con el mismo stop y objetivo. La prueba se hizo en BTC, con las reglas fijadas de antemano y sin ajustarlas; no dice cómo te iría operando tú a ojo.
- En preparación, todavía sin revisar: `python -m nexa descargar-binance` baja además el interés abierto y otras métricas de BTC, y ya está el calendario de datos económicos de EE. UU. Hay dependencias nuevas: `pip install -r requirements.txt`.

### Cambiado
- `python -m nexa btc-reglas` exige ahora superar al 99 % de las entradas al azar (antes 95 %), porque ya van muchas variantes probadas. El resultado no cambia.

## [0.33.0] · 2026-12-19 · Reglas de BTC en 1 y 4 horas: aún sin ventaja

### Añadido
- `python -m nexa btc-reglas` prueba 12 reglas de entrada en BTC basadas en la liquidez, en velas de 1 hora y de 4 horas: operar el giro tras barrer mínimos o máximos, seguir en la misma dirección tras la barrida, o entrar cuando el precio está cerca de una zona. Cada operación tiene un stop según lo que se mueve el precio, un objetivo del doble del riesgo y un tiempo máximo, y paga los costes reales de Binance.
- Las reglas se escribieron antes de ver ningún resultado y se ponen a prueba como se haría en la realidad: cada trimestre se elige la regla que mejor fue el año anterior y se mira cómo le va en los tres meses siguientes, y se compara con entradas al azar. Los datos guardados para la prueba final siguen sin tocar.
- Resultado: **ninguna regla cumple el criterio**. Eligiendo así, Nexa habría perdido unas 14,5 veces lo arriesgado por operación en 314 operaciones, sin ganar a las entradas al azar. Solo una regla fija termina en positivo (seguir la barrida en 4 horas con el stop amplio) y no se distingue de la suerte. El giro tras la barrida pierde incluso antes de costes. Por eso Nexa todavía no propone entradas en BTC.

## [0.32.0] · 2026-12-19 · Primera medición en BTC

### Añadido
- Nexa empieza a estudiar **BTC** (el contrato perpetuo BTCUSDT de Binance). `python -m nexa descargar-binance` baja casi siete años de velas de 5 minutos y las tasas de funding desde los archivos públicos de Binance, sin cuenta ni claves, y comprueba que cada archivo llegue entero.
- Las cuentas usan los costes reales de Binance: comisión al entrar y al salir, un pequeño deslizamiento y el funding cada 8 horas (con tasa positiva paga quien compra).
- `python -m nexa btc` hace una primera medición, sin tocar los datos que se guardan para la prueba final. Resultado: entrar sin reglas solo ganaba comprando, y solo porque BTC subió mucho en esos años; tras costes, casi nada queda. Las zonas de liquidez y las barridas sí cambian un poco hacia dónde va el precio (de 2 a 6 puntos), pero a 15 minutos no basta para cubrir los costes. Todavía no hay entradas que propongan ganar: es un punto de partida, no una señal para operar.

## [0.31.0] · 2026-12-19 · Mira cuánto arriesgas antes de operar

### Añadido
- En Zentora, el botón «Colocar operación» pone tu entrada, stop y objetivo como líneas sobre el gráfico. Puedes arrastrarlas o escribir los precios.
- Al lado ves cuánto perderías si salta el stop, cuánto ganarías si llega al objetivo, lo que cuestan el spread y cada noche abierta, el lote máximo que respeta tu límite (2 USD por operación y, si escribes tu saldo, el 1 %) y los avisos importantes.
- No predice si la operación va a salir bien ni la abre por ti. De momento solo calcula en BOOM500.

### Corregido
- La app solo responde cuando la abres desde tu equipo, para que otra página web no pueda llegar a ella.
- La guía de instalación explica ya cómo arrancar la app.

## [0.30.0] · 2026-12-19 · Zentora es la app y Nexa su agente

### Cambiado
- Cada cosa tiene ya su nombre: **Zentora** es la app y **Nexa** su agente de IA. Nexa te ayuda a entender el riesgo y el gráfico; no predice entradas.
- Las carpetas cambian de nombre: Nexa está en `nexa/`, la app en `zentora/` y las pruebas en `tests/`. `datos/` y `config.yaml` siguen donde estaban.
- **Tienes que cambiar cómo escribes los comandos:** ahora se ejecutan desde la carpeta principal del proyecto (ya no entres en `api/`) y empiezan por `python -m nexa` (por ejemplo, `python -m nexa backtest`). Las dependencias se instalan con `pip install -r requirements.txt`.
- Para abrir la app, cada cosa en su terminal: `python -m nexa servir`; y `cd zentora`, `npm install` (la primera vez) y `npm run dev`. Ábrela en http://127.0.0.1:3000.
- Si habías puesto la variable `ZENTORA_API` para indicar dónde está el servicio, ahora se llama `NEXA_API`.

## [0.29.0] · 2026-12-19 · Zentora: tu gráfico en el navegador

### Cambiado
- El proyecto cambia de rumbo: deja de intentar predecir entradas, porque las pruebas no encontraron ninguna ventaja, y pasa a ser Zentora, un gráfico de los índices Boom y Crash que te guiará antes de operar. No propone entradas ni abre operaciones.
- Las carpetas están reorganizadas: el programa en `api/` y la página en `web/`. `datos/` y `config.yaml` siguen donde estaban.
- **Tienes que cambiar cómo escribes los comandos:** ahora se ejecutan dentro de `api/` y empiezan por `python -m zentora` en vez de `python -m src` (por ejemplo, `cd api` y luego `python -m zentora backtest`). Las dependencias se instalan con `pip install -r api/requirements.txt`.

### Añadido
- Gráfico de velas en vivo en el navegador con los 6 índices y temporalidades de 1 minuto a 1 día, con zoom y desplazamiento, tema claro u oscuro y horas en UTC. Recuerda el índice y la temporalidad que elegiste.
- Se arranca con dos programas, cada uno en su terminal (la página necesita Node.js): `cd api` y `python -m zentora servir`; después `cd web`, `npm install` (la primera vez) y `npm run dev`. Ábrelo en http://127.0.0.1:3000.
- Las velas salen de la API pública de Deriv, sin contraseña ni token, y el gráfico solo se puede abrir desde tu equipo.

## [0.28.0] · 2026-12-19 · ¿Se gana comprando sin mirar las velas?

### Añadido
- Medición de la economía del activo en los 6 índices: comprar en los Boom (vender en los Crash) cada 30 minutos sin mirar velas, probando 6 distancias de stop y 4 tiempos máximos, con entrenamiento y validación y nunca con la reserva final.
- Resultado: ninguna de las 24 combinaciones tiene una ganancia esperada positiva, distinguible del azar, después de spread y swap en ningún índice. Antes de costes tampoco se ve ventaja.
- Aviso: el spread solo es el real de MetaTrader 5 en BOOM500; en los otros 5 índices es una estimación.

## [0.27.0] · 2026-12-19 · ¿Avisan las zonas de un spike?

### Añadido
- Comando `python -m src ventaja`: mide si la probabilidad de que la vela siguiente sea un spike cambia cuando el precio está cerca de una zona de liquidez, justo después de una barrida o según el tiempo desde el último spike. Usa solo entrenamiento y validación, nunca la reserva final.
- Resultado en BOOM500: no cambia en ningún caso (alrededor del 8,3 % de las velas de 1 minuto, con 420.025 minutos medidos). Con esto, ninguna regla basada en velas daría ventaja para anticipar el spike, y te toca decidir hacia dónde seguir.

## [0.26.0] · 2026-12-18 · Filtros con tus criterios de descarte

### Añadido
- Cuatro filtros que descartan señales según tus criterios: fuerza débil de la tendencia de 1H, mercado lateral en 15m, pullback demasiado perfecto y 4H en contra. Todos vienen apagados y se activan en `config.yaml` (`filtros_activos`) o con `python -m src backtest --filtro <nombre>`, que se puede repetir.
- El informe del backtest indica qué filtros estaban activos.
- Una primera mirada, un filtro cada vez y sin abrir la reserva final, muestra que ninguno es una mejora clara. Los umbrales de los filtros son supuestos y falta que los confirmes.

## [0.25.0] · 2026-12-18 · El backtest se compara con el azar

### Añadido
- El informe del backtest compara cada combinación con entradas al azar: mismo número de operaciones, mismos stops y objetivos y mismos costes. Las columnas nuevas son «neto/op» (lo que gana la estrategia por operación), «azar/op» (lo que ganaría al azar) y «supera azar %» (en qué porcentaje de series al azar sale mejor la estrategia).
- Con ellas se ve que 16 de las 108 combinaciones ganan en entrenamiento y validación; la mejor con muestra suficiente supera al azar al 90 % y al 81 %, todavía por debajo del 95 % que se pide.

### Cambiado
- Miguel subió la pérdida máxima por operación de 0,50 a 2 USD, con lo que el bot ya no descarta casi todas las señales por tener el stop demasiado lejos.

## [0.24.0] · 2026-12-18 · El backtest simula MetaTrader 5

### Cambiado
- El backtest ya no usa los multiplicadores de Deriv: simula las operaciones por lotes, como en MetaTrader 5, con los datos reales de BOOM500 (spread, swap por noche, distancia mínima al stop y al objetivo y lote permitido).
- El tamaño de la operación se fija con `riesgo.lote` (0,2, el mínimo de BOOM500) en vez de `stake`.
- Con el lote mínimo y la regla de perder como máximo 0,50 USD, casi todas las señales se descartan por tener el stop demasiado lejos. Es un límite de esa regla, no de la estrategia; queda pendiente que Miguel decida.

### Eliminado
- Los importes mínimos y la comisión de Deriv de `config.yaml`.

## [0.23.0] · 2026-12-18 · Prueba por tramos de fecha

### Añadido
- El historial de BOOM500 se divide ahora en tres tramos por fecha: entrenamiento (60 %), validación (20 %) y una reserva final (20 %). Las estrategias se ordenan con el primero y se comprueban en el segundo.
- La reserva final solo se puede mirar una vez (`--tramo reserva`); un segundo intento se rechaza para que no se pueda hacer trampa sin querer.

### Cambiado
- El informe del backtest muestra las fechas de cada tramo en vez de un corte único.

## [0.22.0] · 2026-12-18 · Un año de historial de BOOM500

### Añadido
- La descarga de velas de 1 minuto de BOOM500 ahora llega a un año completo (unas 525.000 velas),
  en vez de 60 días. Así las pruebas de la estrategia se hacen con mucho más historial.

### Cambiado
- Por ahora el trabajo se centra solo en BOOM500 (DEC-036); los otros índices conservan sus 60 días.

## [0.21.0] · 2026-12-18 · Primeros pasos del acceso privado a Zentora

### Añadido
- La base del acceso a Zentora: quien quiera usarla podrá enviar su nombre y su correo, y solo
  Miguel podrá ver esas solicitudes (DEC-034).
- Una herramienta para dar de alta a cada persona aceptada con un usuario y una contraseña al azar,
  propios de cada una, como `e136928` y `UdDX-633`.
- Novedades previstas en el plan: avisos de cada versión nueva y un panel «Novedades» en Zentora
  (DEC-033), y bloqueo temporal tras varios intentos fallidos de inicio de sesión (DEC-035).

## [0.20.0] · 2026-12-18 · Ningún trabajo se queda sin subir

### Añadido
- Antes de terminar, los agentes comprueban que no quedan cambios sin confirmar ni commits sin
  subir a GitHub; si los hay, se les pide hacer commit y push primero (DEC-032).

## [0.19.0] · 2026-12-18 · Plan de trabajo y proceso de los agentes

### Añadido
- [Plan de trabajo](docs/08-plan-de-trabajo.md) por etapas: spikes, filtro de IA, refuerzo,
  personalización y modos, largo plazo y dinero real, con tareas y criterios de paso (DEC-026).
- [Personalización](docs/09-personalizacion.md): perfil del usuario en `config.yaml` (DEC-028).
- [Proceso de trabajo](docs/10-proceso-de-trabajo.md) y [Tablero](docs/tablero.md): agentes en
  ciclo continuo con sprints, Kanban y un revisor (DEC-029).
- Visión de Zentora y etapa 7: gráfico de velas propio en C++ con chat de IA que explica y dibuja
  cada entrada (DEC-030).
- Reentrenamiento periódico y aprendizaje por refuerzo en [Filtro de IA](docs/05-filtro-ia.md).

- Versionado SemVer estricto: `__version__` en `src/__init__.py`, etiquetas `vX.Y.Z` y
  `python scripts/versiones.py siguiente | comprobar | etiquetar` (DEC-031).
- Hook `commit-msg` que exige Conventional Commits (actívalo con
  `git config core.hooksPath .githooks`).

### Cambiado
- El bot operará en MT5 por lotes, como Miguel (DEC-025).
- Modos automático y manual, conmutables desde el celular; el manual avisa la entrada y el
  porqué y el usuario acepta o rechaza (DEC-027).
- Las fases de [Estado](docs/estado.md) pasan a las etapas del plan.

## [0.18.0] · 2026-12-18 · Tendencia por fuerza en 1H y 15m

### Cambiado
- La estrategia mide la tendencia con la fuerza F en 1H y 15m (N y umbral en
  `estrategia.tendencia` de `config.yaml`), en lugar de los giros de 1D y 4H (DEC-024).
- Los filtros del backtest pasan a «1H» y «1H y 15m»; el informe cita 1H y 15m en cada operación.
- El backtest ya no exige velas diarias.
- Resultado: 8 de 108 combinaciones ganan en los dos periodos (antes ninguna), con la salvedad de
  que N y umbral se ajustaron con los mismos días.

## [0.17.1] · 2026-12-18 · Corregir leyendo la página guardada

### Cambiado
- `python -m src revisar --respuestas` acepta también la página HTML guardada con las respuestas,
  no solo el `respuestas.csv`.

## [0.17.0] · 2026-12-11 · Rediseño de la revisión

### Cambiado
- Nueva estructura: acciones arriba, barra de avance de los 40 casos, gráfico grande y tarjeta de
  respuestas.
- Las pestañas de temporalidad resumen lo marcado y dicen qué falta.
- Se cambia de caso con una píldora flotante; en su centro se abre la cuadrícula de casos, con el
  avance de cada uno y en verde los completos.
- «Cómo se rellena» se abre en un panel lateral que se desliza, sin mover el resto.
- Atajos de teclado: A, B, L (tendencia), 1, 2, 3 (fuerza) y flechas para cambiar de caso.
- Un caso solo cuenta como completo si además tiene la descripción en las 4 temporalidades.
- Transiciones al cambiar de caso o de temporalidad y al abrir la cuadrícula y la ayuda.

## [0.16.0] · 2026-12-11 · Un caso cada vez

### Cambiado
- La revisión a ciegas muestra un caso cada vez, sin el scroll interminable: botones para pasar o
  saltar de caso (los completos se pintan en verde) y una pestaña por temporalidad.
- Tendencia y fuerza se marcan con un clic, en lugar de con desplegables.
- Al abrir la página se va al primer caso sin completar. Las instrucciones quedan en «Cómo se rellena».
- Al volver a ejecutar `python -m src revisar`, las respuestas guardadas en el archivo pasan a la
  página nueva si los casos son los mismos.

## [0.15.0] · 2026-12-11 · Revisión en 1H, 15m, 5m y 1m

### Cambiado
- La revisión a ciegas muestra y pide solo 1H, 15m, 5m y 1m (se quitan 1D, 4H y 30m).
- El `revision.html` anterior deja de valer: hay que volver a generarlo.

### Corregido
- Los casos se parecían demasiado: ahora hay al menos un día entre dos (antes 4 horas) y salen
  mezclados, no por fecha.

## [0.14.0] · 2026-12-11 · Guardar en el mismo archivo

### Cambiado
- El botón pasa a llamarse **Guardar en el archivo** y en Chrome y Edge escribe en el propio
  `revision.html`, en lugar de descargar otro archivo.
- `python -m src revisar` no sobrescribe una página con respuestas: la renombra y la conserva.

## [0.13.0] · 2026-12-11 · Copia de la revisión con respuestas

### Añadido
- Botón **Guardar copia con respuestas** en `revision.html`: descarga el archivo con lo marcado
  dentro, para pasarlo a otra persona o seguir en otro equipo.

## [0.12.1] · 2026-12-02 · Descripción por temporalidad

### Cambiado
- La revisión a ciegas pide una descripción libre del escenario en cada temporalidad de cada caso, en
  lugar de una sola nota por caso. El `respuestas.csv` tiene `<tf>_desc` además de `<tf>_dir` y `<tf>_fuerza`.

## [0.12.0] · 2026-12-02 · Revisión a ciegas de BOOM500

### Cambiado
- `python -m src revisar` usa solo BOOM500 (`--indice` cambia el activo) y muestra momentos al azar,
  no entradas. Se quitan Entraría/Dudo/No y `soluciones.csv`; solo se marca tendencia y fuerza.
- Se marca tendencia y fuerza en 1D, 4H, 1H, 30m, 15m, 5m y 1m, y las fórmulas se ajustan a cada una.
- El `revision.html` anterior deja de valer: hay que volver a generarlo.

## [0.11.0] · 2026-12-02 · Temporalidades por activo

### Añadido
- `python -m src temporalidades --indice BOOM500`: compara la tendencia de un activo en 1D, 4H, 1H,
  30m, 15m y 1m (fuerza, eficiencia, R² y acuerdo de signo entre temporalidades). Cada activo se
  mide por separado, sin mezclar índices.

## [0.10.0] · 2026-11-30 · Tendencia y fuerza

### Añadido
- La revisión a ciegas pide la tendencia y la fuerza en 1D, 4H y 30m.
- Al corregir, se ajustan las fórmulas (F, ER, R²) a esas marcas y se mide cuánto coinciden.

## [0.9.0] · 2026-11-30 · Alineación de tendencias

### Cambiado
- El backtest compara tres filtros de tendencia (ninguno, 1D, 1D y 4H): 108 combinaciones.

## [0.8.1] · 2026-11-30 · Revisión con 1D

### Corregido
- La revisión a ciegas muestra también el gráfico de 1 día.

## [0.8.0] · 2026-11-30 · Revisión a ciegas

### Añadido
- `python -m src revisar`: 40 entradas anticipadas al azar con los gráficos cortados antes de
  entrar, para decidir sin ver el desenlace, y comparación de esas decisiones con lo ocurrido.

## [0.7.0] · 2026-11-30 · Entrada anticipada

### Añadido
- Variante de entrada `anticipada`, la de Miguel: orden 3 velas pequeñas antes de la zona y stop
  bajo el mínimo anterior. El backtest compara ahora 72 combinaciones.
- `python -m src backtest --entrada anticipada` centra el informe y los gráficos en ella.

## [0.6.0] · 2026-11-30 · Gráficos de las operaciones

### Añadido
- `python -m src backtest --ejemplo` crea `datos/resultados/graficos.html` con las velas, la zona,
  la barrida, la entrada y la salida de cada operación de ejemplo.

## [0.5.0] · 2026-11-30 · Estrategia y backtest

### Añadido
- `python -m src backtest`: compara 48 combinaciones de la estrategia en los 6 índices, con
  periodo de comprobación y control contra el azar. `--ejemplo` narra operaciones.
- Límites de riesgo, comisión e importes mínimos de Deriv en la simulación.

## [0.4.2] · 2026-11-30 · Descarga prudente

### Cambiado
- La descarga hace unas 20 peticiones por minuto, espera antes de reintentar, se detiene tras dos
  fallos seguidos y reanuda lo que quedó a medias.

## [0.4.1] · 2026-11-30 · Forma de trabajar con Git

### Añadido
- Regla para agentes y personas: commits pequeños, uno por porción de cambios con su
  documentación, y `git push` a GitHub después de cada commit (DEC-017, `AGENTS.md`).
- IDEA-007 (aprender de los errores) e IDEA-008 (comercializar el bot y adaptarlo a cada usuario).

## [0.4.0] · 2026-11-30 · Estrategia de estructura y liquidez

### Cambiado
- La estrategia deja las EMAs y pasa a reproducir el método de Miguel: tendencia en 1D/4H,
  liquidez en 30m/15m/5m, barrida y entrada (DEC-015).
- Stop loss detrás de la barrida y take profit en la siguiente liquidez o a 2R; el límite en
  dólares pasa a ser la pérdida máxima hasta el stop.
- Actualizados: visión general, gestión de riesgo, modos, filtro de IA y estado.

### Añadido
- DEC-015 y DEC-016: reglas de la estrategia y variantes que comparará el backtest.
- IDEA-006: ajustar las reglas con capturas de operaciones antiguas.

## [0.3.0] · 2026-11-30 · Descarga de histórico

### Añadido
- `python -m src descargar`: velas de Deriv sin token, con reconexión y descarga incremental.
- `config.yaml` con los índices y los días de histórico, y la plantilla `.env.example`.
- DEC-012, DEC-013 y DEC-014: alcance de la primera versión y forma de operar de Miguel.

### Cambiado
- La estrategia pasa a operar solo a favor del spike y sus reglas quedan en revisión.

## [0.2.0] · 2026-11-30 · Reorganización y contexto para agentes

### Añadido
- `docs/estado.md` con la fase actual, las preguntas pendientes y lo que falta comprobar.
- `AGENTS.md`, `CLAUDE.md` y `scripts/contexto.py` para mantener al día el contexto de los agentes,
  con un hook de Claude Code y un hook de Git.
- `requirements.txt` y repositorio Git.

### Cambiado
- `src/trading_bot/` pasa a `src/`.
- `modelos/`, `resultados/` y `logs/` pasan dentro de `datos/`.
- `config.yaml` y `.env.example` irán en la raíz.
- Cada dato de la documentación vive ahora en un solo sitio (DEC-010, DEC-011).

### Eliminado
- Carpeta `config/` y marcadores `.gitkeep` innecesarios.

## [0.1.1] · 2026-11-30 · Notificaciones al celular

### Cambiado
- Las alertas se envían como **notificaciones push al celular con ntfy**, en lugar de Telegram
  (DEC-008). Actualizados: modos de funcionamiento, arquitectura y guía de instalación.

### Añadido
- IDEA-004 (ntfy, aprobada) e IDEA-005 (panel web, propuesta para la fase 2).
- DEC-008 (ntfy) y DEC-009 (terminal primero).

## [0.1.0] · 2026-11-30 · Diseño inicial

### Añadido
- Estructura de carpetas del proyecto.
- Documentación inicial: visión general, estrategia, gestión de riesgo, modos, filtro de IA,
  arquitectura, guía de instalación (borrador), ideas y propuestas, registro de decisiones.
- `.gitignore` para que el archivo `.env` (token) nunca se suba.
