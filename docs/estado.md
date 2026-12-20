# Estado del proyecto

Foto del momento actual. Se **reescribe** para reflejar la realidad, no es un historial
(para eso está el [CHANGELOG](../CHANGELOG.md)).

## Ahora
- **Fase actual:** etapa 7, gráfico de Zentora y guía al trader (DEC-041). La predicción de entradas está cerrada
  en Boom y Crash (DEC-041) y en BTC (DEC-054). Sprints y tareas en el [Tablero](tablero.md); los agentes siguen el
  [Proceso de trabajo](10-proceso-de-trabajo.md).
- **Gráfico (E7.2, DEC-045):** dos servicios: la API de velas en Python (`python -m nexa servir`, `nexa/servidor/`) y la interfaz Next.js de `zentora/` (`npm run dev`, puerto 3000), con los 6 índices de 1m a 1D. Probado en Chrome; revisado.
- **Carpetas (DEC-048):** `nexa/` (el agente, en Python), `zentora/` (la app, Next.js) y `tests/`; los
  comandos son `python -m nexa ...` desde la raíz.
- **E7.2-a:** la app rechaza peticiones con otro nombre de equipo (`zentora/src/proxy.ts`), hay pruebas de
  que la API solo escucha aquí y respeta el ritmo de Deriv, y la guía explica cómo arrancarla. Revisado.
- **Ficha de riesgo (E7.3-a):** en la app, «Colocar operación» pone entrada, stop y objetivo como líneas que se
  arrastran; `nexa/riesgo/ficha.py` calcula pérdida, ganancia, spread, swap, lote máximo y avisos. Solo
  BOOM500, el único con datos de MT5. Probado en Chrome; revisado y publicado en la 0.31.0. Detalles menores en
  E7.3-b.
- **E7.3-b:** la ficha ya no avisa de más en el límite exacto de 2 USD y rechaza números descomunales (400).
  Revisado y publicado en la 0.39.1. Queda un caso extremo en E7.3-c.
- **Dibujos automáticos (E7.3):** el gráfico muestra las zonas de liquidez más cercanas (3 por lado), las últimas
  barridas (10 por lado) y la tendencia de 1H y 15m, sin la vela en formación (`nexa/analisis/dibujos.py`, ruta
  `/api/dibujos`). Se pueden ocultar. Aprobado en la segunda revisión y publicado en la 0.40.0; detalles menores en E7.3-e.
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
  Commits) y calcula, comprueba y etiqueta la versión SemVer; versión actual (0.40.0) en `nexa/__init__.py`. La etiqueta
  `v0.39.1` quedó en el commit anterior al de publicación (mismo código, sin el número nuevo) y no se mueve.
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
- **Siguiente paso:** en Zentora, las líneas y textos que pida el chat (E7.3-d) y el chat (E7.4). Para la ficha
  de los otros 5 índices faltan sus datos de MT5. La reserva de Boom sigue sin abrir.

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
| 8 | Buscar ventaja en BTC (Binance) | Cerrada sin ventaja (DEC-054) |
| 9 | Seguimiento de tendencia en varios mercados | Cerrada sin ventaja (DEC-056) |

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
