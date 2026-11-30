# Registro de decisiones

Cada decisión aprobada se anota aquí con su motivo, para no tener que volver a discutirla.

| Código | Fecha | Decisión | Motivo |
|---|---|---|---|
| DEC-001 | 2026-11-30 | Estrategia de seguimiento de tendencia simple (EMAs) | Es lo que Miguel hacía manualmente, sin "magia" |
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
