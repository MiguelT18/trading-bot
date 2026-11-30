# Ideas y propuestas

Lista viva de ideas. Cada idea avanza por estos estados:
`Propuesta` → `En análisis` → `Aprobada` / `Descartada` → `Implementada`.

| Código | Fecha | Idea | Propuesta por | Estado | Enlaces |
|---|---|---|---|---|---|
| IDEA-001 | 2026-11-30 | Añadir un modelo de IA para afinar las señales | Miguel | Aprobada (fase 2) | [Filtro de IA](05-filtro-ia.md), DEC-004 |
| IDEA-002 | 2026-11-30 | Alertas por Telegram | Claude | Propuesta | [Modos](04-modos-de-funcionamiento.md) |
| IDEA-003 | 2026-11-30 | Ejecutar el bot 24/7 en un servidor (VPS) | Claude | Propuesta (tras la fase 4) | [Visión general](01-vision-general.md) |

## Detalle

### IDEA-001 · Filtro de IA
- **Qué:** un modelo que puntúe cada señal y descarte las de baja calidad.
- **Análisis:** factible con LightGBM. Riesgo: al ser índices aleatorios, puede no aportar ventaja.
- **Cómo se mide:** comparación con datos no vistos, estrategia sola vs estrategia + IA.

### IDEA-002 · Alertas por Telegram
- **Qué:** recibir las señales en el móvil.
- **Pendiente:** confirmación de Miguel.

### IDEA-003 · Servidor 24/7
- **Qué:** un VPS (~5 USD/mes) para que el bot no dependa de tener el ordenador encendido.
- **Cuándo:** solo después de validar el bot en demo.

## Preguntas pendientes para Miguel
- ¿Qué temporalidad usabas: 1, 5 o 15 minutos?
- En Boom y en Crash, ¿operabas en las dos direcciones o solo en una?
- ¿Qué índices operabas (1000, 500, 300...)?
- ¿Quieres alertas por Telegram?
