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
