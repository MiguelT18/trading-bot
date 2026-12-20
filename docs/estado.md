# Estado del proyecto

Foto del momento actual. Se **reescribe** para reflejar la realidad, no es un historial
(para eso está el [CHANGELOG](../CHANGELOG.md)).

## Ahora
- **Fase actual:** dos frentes. Etapa 7, gráfico de Zentora y guía al trader (DEC-041), y **etapa 8, BTC en
  Binance** (DEC-049): la predicción de entradas se reabre solo en BTCUSDT perpetuo, con las mismas reglas de
  medición ([BTC en Binance](12-btc-binance.md)). En Boom y Crash sigue cerrada. Sprints y tareas en el
  [Tablero](tablero.md); los agentes siguen el [Proceso de trabajo](10-proceso-de-trabajo.md).
- **Gráfico (E7.2, DEC-045):** dos servicios: la API de velas en Python (`python -m nexa servir`, `nexa/servidor/`) y la interfaz Next.js de `zentora/` (`npm run dev`, puerto 3000), con los 6 índices de 1m a 1D. Probado en Chrome; revisado.
- **Carpetas (DEC-048):** `nexa/` (el agente, en Python), `zentora/` (la app, Next.js) y `tests/`; los
  comandos son `python -m nexa ...` desde la raíz.
- **E7.2-a:** la app rechaza peticiones con otro nombre de equipo (`zentora/src/proxy.ts`), hay pruebas de
  que la API solo escucha aquí y respeta el ritmo de Deriv, y la guía explica cómo arrancarla. Revisado.
- **Ficha de riesgo (E7.3-a):** en la app, «Colocar operación» pone entrada, stop y objetivo como líneas que se
  arrastran; `nexa/riesgo/ficha.py` calcula pérdida, ganancia, spread, swap, lote máximo y avisos. Solo
  BOOM500, el único con datos de MT5. Probado en Chrome; revisado y publicado en la 0.31.0. Detalles menores en
  E7.3-b.
- **Hecho:** `python -m nexa descargar` baja las velas por la API pública, sin token, a unas
  20 peticiones por minuto, y se detiene si fallan dos archivos seguidos.
- **Entradas:** `directa`, `pullback` y `anticipada` (la de Miguel, DEC-018).
- **Backtest:** con la tendencia por fuerza en 1H y 15m (DEC-024), 8 de 108 combinaciones ganan en los dos periodos,
  pero N y umbral se ajustaron con los mismos días: hay que comprobarlo con datos nuevos. Cifras en
  [Estrategia](02-estrategia.md).
- **Tramos por fecha (DEC-026):** el backtest parte el año de BOOM500 en entrenamiento (hasta 2026-07-25),
  validación (hasta 2026-10-06) y reserva (hasta 2026-12-19), con fechas fijas en `config.yaml`. Por defecto
  compara entrenamiento con validación; `--tramo reserva` mira la reserva una sola vez y lo anota en
  `datos/resultados/reserva_usada.json`. Con ellos, 4 de 108 combinaciones ganan en los dos tramos y en
  validación ninguna se distingue del azar (44 %).
- **Alcance (DEC-036, matizado por DEC-040):** la estrategia se diseña con BOOM500 y `config.yaml` solo lista ese índice; la validación usará los 6 índices cuando haya datos (E1.11).
- **Datos locales:** BOOM500 tiene 365 días de velas de 1 minuto (525.570, del 2025-12-18 al 2026-12-18);
  los otros 5 índices también tienen un año. Un año de diarias de los 6.
- **Liquidez:** el recorrido de velas entrega las zonas vigentes en cada momento.
- **Revisión a ciegas (DEC-021, DEC-022):** solo BOOM500. `python -m nexa revisar` saca los casos de un tramo de
  `config.yaml` (`--tramo entrenamiento`, por defecto, o `validacion`; la reserva nunca) y crea
  `datos/revision/revision_<tramo>.html` y `medidas_<tramo>.csv`, sin tocar `revision.html` ni las respuestas
  antiguas. La de entrenamiento está generada y espera las marcas de Miguel (E1.8). Muestra 40 momentos al azar, separados al menos un día (sin ver el futuro), y pide
  tendencia y fuerza, y una descripción libre, en 1H, 15m, 5m y 1m (12 campos por caso). Sin decisión de entrada.
  Un caso está completo con tendencia, fuerza y descripción en las 4 (DEC-023).
  La página muestra un caso cada vez (píldora flotante con la cuadrícula de casos; las pestañas
  resumen lo marcado y lo que falta) y permite guardar las
  respuestas dentro del propio archivo, para pasarlo a otra persona. Regenerarla las conserva.
  Su guion y su estilo están en `nexa/laboratorio/revision.js` y `revision.css`. Tiene
  atajos de teclado. Las
  transiciones se reducen si el sistema pide menos movimiento.
  Las fórmulas de tendencia aún no las usa la estrategia.
- **Medidas de tendencia:** fuerza, eficiencia y R² en `nexa/analisis/medidas.py` (DEC-020).
  `nexa/laboratorio/calibracion.py` las ajusta a las marcas de Miguel y mide el acuerdo.
- **Temporalidades:** `nexa/laboratorio/temporalidades.py` compara la tendencia de un activo en 1D, 4H,
  1H, 30m, 15m y 1m (un activo cada vez, sin mezclar). Se usa con `python -m nexa temporalidades --indice BOOM500`.
  Resultado en [Estrategia](02-estrategia.md): 1H, 30m y 15m se parecen; 1D y 1m casi no.
- **Gráficos:** `python -m nexa backtest --ejemplo` crea `datos/resultados/graficos.html`.
  El alto y el margen derecho de cada gráfico se pueden ajustar.
- **Tendencia de la estrategia (DEC-024):** fuerza F en 1H y 15m, N y umbral en `config.yaml`, ajustados
  a los 40 casos de BOOM500 que marcó Miguel (coincidencia en casos no usados: 1H 58 %, 15m 67 %; 5m
  36 %, descartada). Los datos diarios ya no se usan en el backtest.
- **Versionado (DEC-031):** `scripts/versiones.py` valida los commits (hook `commit-msg`, Conventional
  Commits) y calcula, comprueba y etiqueta la versión SemVer; versión actual (0.38.0) en `nexa/__init__.py`.
- **Nada sin subir (DEC-032):** el hook Stop de `scripts/contexto.py` avisa si quedan cambios sin
  confirmar o commits sin subir antes de terminar.
- **Acceso a Zentora (DEC-034):** el proyecto `zentora` de Supabase existe (organización Personal
  Projects, plan gratuito, región São Paulo), con el registro público desactivado y
  `supabase/migrations/0001_acceso.sql` aplicado (tabla `solicitudes` con RLS: el público solo
  inserta). Falta que Miguel ponga `SUPABASE_URL` y `SUPABASE_SERVICE_ROLE_KEY` en su `.env`. `python scripts/alta_usuario.py <correo> "<nombre>"`
  crea la cuenta de una persona aceptada con usuario y contraseña al azar (lee `SUPABASE_URL` y
  `SUPABASE_SERVICE_ROLE_KEY` del `.env`).
- **MT5 (DEC-025, E1.3):** el simulador trabaja por lotes con la especificación de BOOM500 de `config.yaml`
  (`mt5.simbolos`, leída de la terminal demo el 2026-12-18): spread al abrir, swap por noche y distancia
  mínima al stop. La pérdida máxima por operación es 2 USD (DEC-037; con 0,50 USD casi todas las señales se
  descartaban por stop lejos, ver [Riesgo](03-gestion-de-riesgo.md)).
- **Referencia al azar (E1.4):** el informe del backtest compara cada combinación con entradas al azar
  (`nexa/laboratorio/azar.py`). Con el tope de 2 USD, 16 de 108 combinaciones ganan en entrenamiento y
  validación; la mejor con muestra suficiente supera al azar al 90 % y al 81 %, aún por debajo del 95 %.
- **Criterio de éxito (DEC-039, sustituye a DEC-038):** aprobado por Miguel el 2026-12-19; en [Estrategia](02-estrategia.md#criterio-de-éxito-de-la-etapa-1-dec-039). Mide en R, fuera de muestra (walk-forward) y en la reserva: 100 operaciones fuera y 30 en la reserva, caída de 20R como mucho, factor de recuperación ≥ 1 y ventaja sobre el azar al 95 % (99 % con más de 20 variantes) con bootstrap. Los umbrales ya están en `config.yaml` (`backtest`), pero el código aún no los lee (E1.13).
- **Revisión del 2026-12-19:** aún no se ve ventaja. La mejor combinación supera al azar con pocas operaciones y un 26 % de aciertos; muchas de las 108 combinaciones son idénticas; el spread se come cerca de la mitad de la ganancia y el swap cuesta unos 0,82 USD por noche. Detalle y motivos del criterio nuevo en [Estrategia](02-estrategia.md#criterio-de-éxito-de-la-etapa-1-dec-039).
- **Filtros de descarte (E1.6):** `nexa/analisis/filtros.py` tiene los cuatro criterios de Miguel (fuerza débil, lateral, pullback perfecto, 4H en contra), apagados por defecto y con umbrales supuestos. Se activan con `estrategia.filtros_activos` o `--filtro`. Primera mirada en [Estrategia](02-estrategia.md): ninguno es una mejora clara.
- **Test de ventaja (E1.9):** `python -m nexa ventaja` mide si la probabilidad de spike cambia cerca de zonas, tras barridas o con el tiempo. Resultado en BOOM500: **no cambia** (tasa 8,28 %, ningún tramo significativo), revisado y publicado en la 0.27.0. Ver [Estrategia](02-estrategia.md#test-de-ventaja-del-proceso-e19-2026-12-19).
- **Economía del activo (E1.14):** `nexa/laboratorio/economia.py` compra cada 30 minutos sin mirar velas, con 6 stops y 4 tiempos máximos, y mide la media de R tras spread y swap (bootstrap por días, corrección por las 24 variantes). Resultado en los 6 índices (entrenamiento + validación): **ninguna de las 24 variantes tiene esperanza positiva tras costes**. Ver [Estrategia](02-estrategia.md#economía-del-activo-e114-2026-12-19). Los datos de velas de 1m de los 6 índices ya están completos en `datos/historico/`. Revisado y publicado en la 0.28.0.
- **BTC en Binance (sprint 4):** E8.1 a E8.3 hechas, revisadas y publicadas en la 0.32.0; detalles menores en E8.3-a. `python -m nexa descargar-binance` baja de
  data.binance.vision (sin cuenta ni claves) los meses completos que falten de velas de 5m y funding de
  BTCUSDT perpetuo desde 2020-01 (`nexa/mercado/binance.py`), comprueba la suma SHA-256 de cada zip y los
  guarda en `datos/historico/BTCUSDT_300.csv` y `BTCUSDT_funding.csv`. Tramos propios en `config.yaml`
  (`binance`); `tramos.limites` acepta la sección. Descargado: 726.523 velas (2020-01-01 a 2026-11-30) y
  7.578 cobros de funding, con un solo hueco (2021-10-28, unas 80 h sin velas en los archivos de Binance).
  `nexa/laboratorio/costes_binance.py` (E8.2) da la R bruta y neta de una operación con comisión,
  deslizamiento y funding (con tasa positiva paga el comprador), y suma los cobros de funding dentro de una operación.
  `python -m nexa btc` (`nexa/laboratorio/btc.py`, E8.3) hace la medición base y escribe `datos/resultados/btc.md`.
  **Resultado:** sin reglas, solo la compra gana antes de costes, por la subida de BTC en esos años; tras
  costes, una variante de 40 apenas pasa. La liquidez sí cambia la probabilidad del movimiento (zonas de
  máximos, barridas de mínimos), pero de 2 a 6 puntos, por debajo del 59,3 % que piden los costes en 15m, y
  en sentido de continuación, no de giro. Detalle en [BTC en Binance](12-btc-binance.md#resultados).
- **Reglas de BTC (E8.4):** `python -m nexa btc-reglas` (`nexa/laboratorio/btc_reglas.py`) prueba 12 variantes
  de liquidez en 1H y 4H (giro, continuación y ruptura, con 2 stops) y una selección walk-forward de 18 ventanas
  sobre 2021-01 a 2025-07, contra el azar y con el criterio de DEC-039. **Resultado: no cumple** (selección
  −14,5R en 314 operaciones; la mejor variante fija, +19,7R, no se distingue del azar). Detalle en
  [BTC en Binance](12-btc-binance.md#reglas-en-1h-y-4h-e84-2026-12-19). Revisado y publicado en la 0.33.0; detalles
  menores en E8.4-a.
- **Entradas de Miguel en BTC (E8.4-b):** `python -m nexa btc-entradas` prueba la anticipada y el pullback en
  1H y 4H (8 variantes, umbral del 99 %). **Resultado: no cumple** (selección
  −41,2R en 86 operaciones; las 8 variantes pierden antes y después de costes). Detalle en
  [BTC en Binance](12-btc-binance.md#las-entradas-de-miguel-anticipada-y-pullback-e84-b-2026-12-19). Revisado y
  publicado en la 0.34.0; pruebas que faltan en E8.4-c. `btc-reglas` usa ya también el 99 %.
- **Datos que no son precio (E8.8):** `python -m nexa descargar-binance` también baja las métricas
  diarias de BTCUSDT (interés abierto y ratios de cuentas, posiciones y taker, cada 5 minutos desde 2020-09) a
  `datos/historico/BTCUSDT_metricas.csv`, con 8 descargas a la vez (`nexa/mercado/binance_metricas.py`). No hay
  historial público de liquidaciones. Descargado: 660.000 medidas, de 2020-09-01 a 2026-12-18. Binance deja
  vacíos los ratios de cuentas grandes de 2021-12-31 a 2022-12-13 (y el taker hasta 2022-09-14): esas medidas
  quedan vacías y la fila se conserva.
- **Calendario macro (E8.9):** `nexa/mercado/calendario_macro.csv` tiene las fechas de FOMC, IPC y empleo de
  EE. UU. de 2020 a 2026 (Fed y BLS) y `nexa/mercado/macro.py` da las horas hasta y desde el dato más cercano,
  en UTC (el horario de verano de Nueva York se calcula a mano, sin tzdata).
- **¿Cambian el movimiento? (E8.10):** `python -m nexa btc-datos` (`nexa/laboratorio/btc_datos.py`) compara, en
  cada cierre de 1H, si el precio llega antes a +2 o a −2 rangos según funding, interés abierto, ratios y calendario
  macro. **Resultado:** solo el ratio largos/cortos de todas las cuentas cambia la probabilidad, y a la contra
  (público muy corto: sube el 57,5 % de las veces; muy largo: el 46,8 %), por encima del 54,5 % que piden los
  costes. Es descriptivo, no una regla probada fuera de muestra. Ver
  [BTC en Binance](12-btc-binance.md#datos-de-binance-y-calendario-macro-e810-2026-12-19).
- **LightGBM (E8.11):** `python -m nexa btc-ia` (`nexa/laboratorio/btc_ia.py`) entrena el modelo con todo lo
  anterior en 14 ventanas walk-forward (2022-01 a 2025-07) y opera con umbral 0,55 o 0,60. **Resultado: no cumple**:
  gana algo antes de costes (+0,05R por operación, mejor que el 96 a 98 % del azar, por debajo del 99 %), pero
  pierde tras costes (−273R y −167R). Ver [BTC en Binance](12-btc-binance.md#lightgbm-con-todos-los-datos-e811-2026-12-19).
  E8.8 a E8.11, revisadas y publicadas en la 0.35.0; detalles menores en E8.11-a.
- **La señal del público en 4H (E8.12, DEC-052):** `python -m nexa btc-publico` compra cuando el ratio de todas las
  cuentas está muy corto. Cumple el criterio de DEC-039 en entrenamiento y validación (484 operaciones, +0,098R
  netas), pero la señal se descubrió en esos datos: no demuestra rentabilidad. Revisada y publicada en la 0.36.0;
  detalles menores en E8.12-a. Riesgos: se parece a comprar tras subidas, y la reserva sola confirma poco.
- **Control de tendencia (E8.13, DEC-053):** `python -m nexa btc-tendencia`. La señal del público supera al 100 % de
  las compras al azar tras subidas de 24 h (+0,098R frente a −0,061R). Sigue sin demostrar rentabilidad. Revisado y
  publicado en la 0.37.0; pruebas que faltan en E8.13-a.
- **Comando de la reserva (E8.14):** `python -m nexa btc-reserva` ensaya con los datos ya usados y reproduce E8.13;
  solo `--abrir-reserva` (sin abreviaturas) mira la reserva, una vez, y si no hay huecos. **No se ha abierto.**
  Revisado y publicado en la 0.38.0; detalles menores en E8.14-a.
  Corregido tras la primera revisión; pendiente de la segunda.
- **Siguiente paso:** Miguel decide si autoriza abrir la reserva de BTC con el criterio
  escrito en [BTC en Binance](12-btc-binance.md#criterio-de-confirmación-en-la-reserva-de-btc-propuesto-escrito-antes-de-abrirla). Noticias y posts de X, después (IDEA-017). En
  Zentora, cerrar E7.3-b y los dibujos de tendencia, zonas y barridas (E7.3). Para la ficha de los otros 5 índices
  faltan sus datos de MT5. La reserva de Boom sigue sin abrir.

## Etapas

| Etapa | Descripción | Estado |
|---|---|---|
| 0 | Diseño, estructura y documentación | Hecha |
| 1 | Estrategia de spikes que gane en el backtest (con costes de MT5) | Cerrada sin ventaja (DEC-041) |
| 2 | Filtro de IA (LightGBM) con reentrenamiento periódico | Cancelada (DEC-041) |
| 3 | Aprendizaje por refuerzo (experimento) | Cancelada (DEC-041) |
| 4 | Personalización, modos automático y manual, MT5 y prueba en demo | En pausa |
| 5 | Estilo largo plazo (holdear varios días) | En pausa |
| 6 | Dinero real con importes pequeños (solo si Miguel lo decide) | En pausa |
| 7 | Zentora: gráfico de velas propio con chat de IA | En curso |

Detalle de cada etapa y su criterio de paso en el [Plan de trabajo](08-plan-de-trabajo.md).

## Preguntas pendientes para Miguel
- Ninguna urgente. Antes del chat (E7.4) habrá que elegir el modelo de lenguaje y aceptar su coste.

## Por comprobar
- **Reserva y calibración de la tendencia:** los 40 casos de la revisión a ciegas salen de los últimos
  60 días, que caen dentro de la reserva (desde 2026-10-06). N y umbral de DEC-024 ya la «vieron».
  Antes de mirar la reserva (E1.7) hay que recalibrar la tendencia con casos de entrenamiento.
- **Control de cuenta demo:** la regla antigua (token que empieza por `VRTC`) no aparece en la
  documentación actual de Deriv. La API nueva separa los WebSocket `demo` y `real`. Diseñar la
  comprobación sobre eso **antes** del modo automático.
- **Token de Deriv expuesto:** Miguel pegó uno en el chat el 2026-11-30 y después dijo que ya
  guardó el suyo en `.env`. Falta confirmar que revocó el expuesto y que es otro.
- **Contraseña de MT5 expuesta:** Miguel pegó la de su cuenta demo en el chat el 2026-11-30.
  Debe cambiarla.
- **OneDrive:** la carpeta del proyecto se sincroniza con la nube, también un futuro `.env`.
  Decidir cómo evitarlo antes del modo automático (afecta a DEC-007).
