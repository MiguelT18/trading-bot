# Registro de cambios (CHANGELOG)

Todos los cambios del proyecto se anotan aquí, del más reciente al más antiguo.
Formato de cada entrada: fecha, versión y lista de cambios (Añadido / Cambiado / Eliminado / Corregido).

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
