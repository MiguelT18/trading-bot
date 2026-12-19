# Estado del proyecto

Foto del momento actual. Se **reescribe** para reflejar la realidad, no es un historial
(para eso está el [CHANGELOG](../CHANGELOG.md)).

## Ahora
- **Fase actual:** etapa 1 del [Plan de trabajo](08-plan-de-trabajo.md), estrategia de spikes que gane en el
  backtest. Sprint activo y tareas en el [Tablero](tablero.md); los agentes siguen el
  [Proceso de trabajo](10-proceso-de-trabajo.md).
- **Hecho:** `python -m src descargar` baja las velas por la API pública, sin token, a unas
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
  los otros 5 índices conservan 60 días. Un año de diarias de los 6.
- **Liquidez:** el recorrido de velas entrega las zonas vigentes en cada momento.
- **Revisión a ciegas (DEC-021, DEC-022):** solo BOOM500. `python -m src revisar` saca los casos de un tramo de
  `config.yaml` (`--tramo entrenamiento`, por defecto, o `validacion`; la reserva nunca) y crea
  `datos/revision/revision_<tramo>.html` y `medidas_<tramo>.csv`, sin tocar `revision.html` ni las respuestas
  antiguas. La de entrenamiento está generada y espera las marcas de Miguel (E1.8). Muestra 40 momentos al azar, separados al menos un día (sin ver el futuro), y pide
  tendencia y fuerza, y una descripción libre, en 1H, 15m, 5m y 1m (12 campos por caso). Sin decisión de entrada.
  Un caso está completo con tendencia, fuerza y descripción en las 4 (DEC-023).
  La página muestra un caso cada vez (píldora flotante con la cuadrícula de casos; las pestañas
  resumen lo marcado y lo que falta) y permite guardar las
  respuestas dentro del propio archivo, para pasarlo a otra persona. Regenerarla las conserva.
  Su guion y su estilo están en `src/backtest/revision.js` y `revision.css`. Tiene
  atajos de teclado. Las
  transiciones se reducen si el sistema pide menos movimiento.
  Las fórmulas de tendencia aún no las usa la estrategia.
- **Medidas de tendencia:** fuerza, eficiencia y R² en `src/estrategia/medidas.py` (DEC-020).
  `src/backtest/calibracion.py` las ajusta a las marcas de Miguel y mide el acuerdo.
- **Temporalidades:** `src/backtest/temporalidades.py` compara la tendencia de un activo en 1D, 4H,
  1H, 30m, 15m y 1m (un activo cada vez, sin mezclar). Se usa con `python -m src temporalidades --indice BOOM500`.
  Resultado en [Estrategia](02-estrategia.md): 1H, 30m y 15m se parecen; 1D y 1m casi no.
- **Gráficos:** `python -m src backtest --ejemplo` crea `datos/resultados/graficos.html`.
  El alto y el margen derecho de cada gráfico se pueden ajustar.
- **Tendencia de la estrategia (DEC-024):** fuerza F en 1H y 15m, N y umbral en `config.yaml`, ajustados
  a los 40 casos de BOOM500 que marcó Miguel (coincidencia en casos no usados: 1H 58 %, 15m 67 %; 5m
  36 %, descartada). Los datos diarios ya no se usan en el backtest.
- **Versionado (DEC-031):** `scripts/versiones.py` valida los commits (hook `commit-msg`, Conventional
  Commits) y calcula, comprueba y etiqueta la versión SemVer; versión actual (0.27.0) en `src/__init__.py`.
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
  (`src/backtest/azar.py`). Con el tope de 2 USD, 16 de 108 combinaciones ganan en entrenamiento y
  validación; la mejor con muestra suficiente supera al azar al 90 % y al 81 %, aún por debajo del 95 %.
- **Criterio de éxito (DEC-039, sustituye a DEC-038):** aprobado por Miguel el 2026-12-19; en [Estrategia](02-estrategia.md#criterio-de-éxito-de-la-etapa-1-dec-039). Mide en R, fuera de muestra (walk-forward) y en la reserva: 100 operaciones fuera y 30 en la reserva, caída de 20R como mucho, factor de recuperación ≥ 1 y ventaja sobre el azar al 95 % (99 % con más de 20 variantes) con bootstrap. Los umbrales ya están en `config.yaml` (`backtest`), pero el código aún no los lee (E1.13).
- **Revisión del 2026-12-19:** aún no se ve ventaja. La mejor combinación supera al azar con pocas operaciones y un 26 % de aciertos; muchas de las 108 combinaciones son idénticas; el spread se come cerca de la mitad de la ganancia y el swap cuesta unos 0,82 USD por noche. Detalle y motivos del criterio nuevo en [Estrategia](02-estrategia.md#criterio-de-éxito-de-la-etapa-1-dec-039).
- **Filtros de descarte (E1.6):** `src/estrategia/filtros.py` tiene los cuatro criterios de Miguel (fuerza débil, lateral, pullback perfecto, 4H en contra), apagados por defecto y con umbrales supuestos. Se activan con `estrategia.filtros_activos` o `--filtro`. Primera mirada en [Estrategia](02-estrategia.md): ninguno es una mejora clara.
- **Test de ventaja (E1.9):** `python -m src ventaja` mide si la probabilidad de spike cambia cerca de zonas, tras barridas o con el tiempo. Resultado en BOOM500: **no cambia** (tasa 8,28 %, ningún tramo significativo), revisado y publicado en la 0.27.0. Ver [Estrategia](02-estrategia.md#test-de-ventaja-del-proceso-e19-2026-12-19).
- **Economía del activo (E1.14):** `src/backtest/economia.py` compra cada 30 minutos sin mirar velas, con 6 stops y 4 tiempos máximos, y mide la media de R tras spread y swap (bootstrap por días, corrección por las 24 variantes). Resultado en los 6 índices (entrenamiento + validación): **ninguna de las 24 variantes tiene esperanza positiva tras costes**. Ver [Estrategia](02-estrategia.md#economía-del-activo-e114-2026-12-19). Los datos de velas de 1m de los 6 índices ya están completos en `datos/historico/`. **Devuelta en revisión** (ver el [Tablero](tablero.md)): el veredicto se confirma, pero las cifras de CRASH1000 son de datos incompletos y faltan pruebas.
- **Siguiente paso:** parado por E1.9: Miguel decide cómo seguir (E1.10 a E1.13 y E1.7, o cambiar de enfoque) antes de continuar el sprint 2. Antes de abrir la reserva siguen pendientes los casos de entrenamiento para recalibrar la tendencia.

## Etapas

| Etapa | Descripción | Estado |
|---|---|---|
| 0 | Diseño, estructura y documentación | Hecha |
| 1 | Estrategia de spikes que gane en el backtest (con costes de MT5) | En curso |
| 2 | Filtro de IA (LightGBM) con reentrenamiento periódico | Pendiente |
| 3 | Aprendizaje por refuerzo (experimento) | Pendiente |
| 4 | Personalización, modos automático y manual, MT5 y prueba en demo | Pendiente |
| 5 | Estilo largo plazo (holdear varios días) | Pendiente |
| 6 | Dinero real con importes pequeños (solo si Miguel lo decide) | Pendiente |
| 7 | Zentora: gráfico de velas propio con chat de IA (puede empezar tras la 4) | Pendiente |

Detalle de cada etapa y su criterio de paso en el [Plan de trabajo](08-plan-de-trabajo.md).

## Preguntas pendientes para Miguel
- ¿Cómo se lanzan los agentes en ciclo (tarea programada, script)? Ver
  [Proceso de trabajo](10-proceso-de-trabajo.md#cómo-se-pone-en-marcha-supuesto).
- Capturas de operaciones antiguas con sus dibujos (opcional, IDEA-006).
- ¿Apruebas el panel web (IDEA-005) para la fase 2?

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
