# Registro de decisiones

Cada decisión aprobada se anota aquí con su motivo, para no tener que volver a discutirla.

| Código | Fecha | Decisión | Motivo |
|---|---|---|---|
| DEC-001 | 2026-11-30 | Estrategia de seguimiento de tendencia simple (EMAs). **Sustituida por DEC-015** | Es lo que Miguel hacía manualmente, sin "magia" |
| DEC-002 | 2026-11-30 | Dos modos: alertas y automático | Miguel quiere ambas cosas |
| DEC-003 | 2026-11-30 | Riesgo prudente y solo demo por defecto | Petición de Miguel; proteger el capital mientras se valida |
| DEC-004 | 2026-11-30 | Añadir un filtro de IA (LightGBM), activo solo si mejora con datos no vistos | Petición de Miguel (IDEA-001); se mide antes de confiar en él |
| DEC-005 | 2026-11-30 | Python + API WebSocket oficial de Deriv | Fácil de mantener, buenas librerías de datos e IA, multiplataforma |
| DEC-006 | 2026-11-30 | El proyecto vive en el ordenador de Miguel (`C:\Users\migue\OneDrive\Desktop\code\trading-bot`) | Elección de Miguel; el bot se ejecuta en local al principio |
| DEC-007 | 2026-11-30 | El token solo se guarda en `.env` local, nunca en el chat ni en Git | Seguridad de la cuenta |
| DEC-008 | 2026-11-30 | Alertas como notificaciones push al celular con **ntfy**, en lugar de Telegram (IDEA-004) | Petición de Miguel: quiere los avisos como notificación del celular; ntfy es gratis y no necesita cuenta |
| DEC-009 | 2026-11-30 | Fase 1: el bot se maneja desde la terminal; panel web propuesto para más adelante (IDEA-005) | Más simple y fiable para empezar; las notificaciones cubren el seguimiento diario |
| DEC-010 | 2026-11-30 | `src/` es el paquete; `config.yaml` y `.env` en la raíz; lo generado en `datos/` | Evitar niveles y carpetas redundantes (petición de Miguel) |
| DEC-011 | 2026-11-30 | Contexto de agentes en `AGENTS.md` y `docs/estado.md`, vigilado por `scripts/contexto.py` | Que cualquier agente de IA arranque al día y actualice el contexto |
| DEC-012 | 2026-11-30 | La primera versión solo genera señales y hace backtest, sin token ni operaciones | Elección de Miguel: saber si habría ganado antes de recibir avisos |
| DEC-013 | 2026-11-30 | Boom y Crash 300, 500 y 1000, a favor del spike (compra en Boom, venta en Crash) | Es como operaba Miguel |
| DEC-014 | 2026-11-30 | Análisis de 1 día a 1 minuto; stop loss y take profit según el análisis (reglas en DEC-015 y DEC-016) | Es como operaba Miguel |
| DEC-015 | 2026-11-30 | Estrategia por estructura de mercado y liquidez, sin indicadores: tendencia en 1D/4H, liquidez en 30m/15m/5m, barrida (manipulación) y entrada | Es como operaba Miguel, con herramientas de dibujo |
| DEC-016 | 2026-11-30 | Programar las dos entradas (`directa` y `pullback`) y dos take profit (`liquidez` y `2R`), con el stop detrás de la barrida; el backtest las compara y Miguel elige | Miguel no recuerda el detalle exacto; mejor medirlo con datos reales |
| DEC-017 | 2026-11-30 | Trabajar por commits pequeños (uno por porción de cambios, con su documentación) y hacer `git push` a GitHub después de cada commit | Petición de Miguel: seguir el avance paso a paso en GitHub y poder volver atrás con facilidad |
| DEC-018 | 2026-11-30 | Añadir la entrada `anticipada`: 3 velas pequeñas antes del spike, con el stop bajo el mínimo anterior (máximo en Crash) | Es como entraba Miguel, según revisó en los gráficos |
| DEC-019 | 2026-11-30 | Arriesgar como mucho el 1 % del saldo al día, calculado con el saldo al empezar el día; una recarga cuenta desde el día siguiente | Capital variable; no ampliar el riesgo después de perder |
| DEC-020 | 2026-11-30 | Medir la tendencia y su fuerza con fórmulas (F, ER, R²) calibradas con lo que Miguel marque en la revisión a ciegas (IDEA-009) | Que el bot vea la tendencia como él, y comprobarlo con casos no usados |
| DEC-021 | 2026-12-02 | La revisión a ciegas se centra en BOOM500: momentos al azar, sin decisión de entrada, con tendencia y fuerza en 1D, 4H, 1H, 30m, 15m, 5m y 1m (IDEA-010) | Cada índice se comporta distinto y con un activo hay pocas entradas; así se recogen muchas marcas por temporalidad |
| DEC-022 | 2026-12-11 | La revisión a ciegas usa solo 1H, 15m, 5m y 1m. Cambia las temporalidades de DEC-021 | Es la estructura con la que Miguel mira la entrada |
| DEC-023 | 2026-12-11 | En la revisión a ciegas, un caso está completo con tendencia, fuerza y descripción en las 4 temporalidades (en lateral no se exige fuerza) | Miguel quiere que cada caso quede explicado, no solo marcado |
| DEC-024 | 2026-12-18 | La tendencia de la estrategia se mide con la fuerza F en 1H y 15m (N y umbral ajustados a las marcas de Miguel), en vez de los giros de 1D y 4H | Miguel lo aprobó tras ver la revisión: 1H y 15m coinciden con su ojo (58 % y 67 % en casos no usados) y 5m no |
| DEC-025 | 2026-12-18 | El bot opera como Miguel: en **MetaTrader 5, por lotes**, en lugar de multiplicadores de Deriv. El backtest pasa a costes de MT5 (spread, swap, lote mínimo) | Es como operaba Miguel; los resultados deben valer para su forma real de operar |
| DEC-026 | 2026-12-18 | Plan por etapas ([Plan de trabajo](08-plan-de-trabajo.md)): primero cazar spikes intradía, luego filtro LightGBM, refuerzo como experimento, personalización y modos, y al final largo plazo. Datos separados en entrenamiento, validación y reserva final, con referencia al azar | Con spikes hay muchas operaciones para distinguir ventaja de suerte y entrenar la IA; el largo plazo necesita años de datos |
| DEC-027 | 2026-12-18 | Modos **automático** y **manual** (antes «alertas»), elegibles y conmutables también desde el celular. En manual el agente avisa la entrada y el porqué, y el usuario acepta o rechaza. Amplía DEC-002 | Petición de Miguel: que el usuario decida cuánto control quiere |
| DEC-028 | 2026-12-18 | El usuario personaliza cómo opera el agente con un perfil en `config.yaml` ([Personalización](09-personalizacion.md)) | Petición de Miguel; base para ofrecerlo a otros traders (IDEA-008) |
| DEC-029 | 2026-12-18 | Los agentes trabajan en ciclo continuo con sprints, tablero Kanban y un agente revisor distinto del que implementa ([Proceso de trabajo](10-proceso-de-trabajo.md)) | Petición de Miguel: avanzar solo de tarea en tarea, con cada entregable revisado |
| DEC-030 | 2026-12-18 | Zentora tendrá un gráfico de velas propio (motor en C++) con un chat de IA al lado que explica y dibuja cada entrada en tiempo real (IDEA-014, etapa 7). La explicación de cada señal se guarda desde ya como pasos dibujables | Es la idea central de Zentora según Miguel: que la IA guíe al trader sobre el gráfico |
| DEC-031 | 2026-12-18 | Commits con Conventional Commits (tipo y ámbito en inglés, descripción en español), validados por el hook `commit-msg`; versionado SemVer estricto con `__version__`, CHANGELOG y etiquetas `vX.Y.Z` calculadas con `scripts/versiones.py`. Amplía DEC-017 | Petición de Miguel: buenas prácticas y que los agentes hagan commit, versión y push solos sin desordenar el historial |
| DEC-032 | 2026-12-18 | Nunca se termina una tarea ni una sesión con cambios sin confirmar o commits sin subir: el hook Stop (`scripts/contexto.py hook`) lo comprueba y bloquea la primera vez. Amplía DEC-031 | Petición de Miguel: que no quede trabajo fuera de GitHub |
| DEC-033 | 2026-12-18 | Las notas de versión salen del CHANGELOG y se muestran al usuario: aviso por ntfy desde la etapa 4 (E4.7) y panel «Novedades» en Zentora (E7.7). El CHANGELOG se escribe pensando en el usuario (IDEA-015) | Petición de Miguel: que los usuarios estén siempre notificados de cualquier cambio en la app |
| DEC-034 | 2026-12-18 | Zentora usa autenticación con Supabase y solo permite «Iniciar sesión» con usuario y contraseña, sin registro público. El acceso se pide con nombre completo y correo; a quien se acepta se le genera un usuario tipo `e136928` y una contraseña tipo `UdDX-633` (E7.8 a E7.10, IDEA-016) | Petición de Miguel: la idea es que lo use él; no cualquiera puede entrar, solo perfiles que convengan a la empresa |
