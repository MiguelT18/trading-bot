# Ideas y propuestas

Lista viva de ideas. Cada idea avanza por estos estados:
`Propuesta` → `En análisis` → `Aprobada` / `Descartada` → `Implementada`.

| Código | Fecha | Idea | Propuesta por | Estado | Enlaces |
|---|---|---|---|---|---|
| IDEA-001 | 2026-11-30 | Añadir un modelo de IA para afinar las señales | Miguel | Aprobada (fase 2) | [Filtro de IA](05-filtro-ia.md), DEC-004 |
| IDEA-002 | 2026-11-30 | Alertas por Telegram | Claude | Descartada (sustituida por IDEA-004) | DEC-008 |
| IDEA-003 | 2026-11-30 | Ejecutar el bot 24/7 en un servidor (VPS) | Claude | Propuesta (tras la fase 4) | [Visión general](01-vision-general.md) |
| IDEA-004 | 2026-11-30 | Alertas como notificación push al celular (ntfy) en lugar de Telegram | Miguel | Aprobada | DEC-008, [Modos](04-modos-de-funcionamiento.md) |
| IDEA-005 | 2026-11-30 | Panel web (dashboard) para ver y controlar el bot desde el navegador | Miguel | Propuesta (fase 2) | Ver detalle |
| IDEA-006 | 2026-11-30 | Ajustar las reglas con capturas de operaciones antiguas de Miguel | Claude | Propuesta | Ver detalle |

## Detalle

### IDEA-001 · Filtro de IA
- **Qué:** un modelo que puntúe cada señal y descarte las de baja calidad.
- **Análisis:** factible con LightGBM. Riesgo: al ser índices aleatorios, puede no aportar ventaja.
- **Cómo se mide:** comparación con datos no vistos, estrategia sola vs estrategia + IA.

### IDEA-002 · Alertas por Telegram
- **Qué:** recibir las señales en el móvil por Telegram.
- **Descartada:** Miguel prefiere notificaciones directas al celular (IDEA-004).

### IDEA-004 · Notificaciones push con ntfy
- **Qué:** el bot envía cada aviso a la app ntfy del celular como notificación.
- **Por qué ntfy:** gratuito, no requiere cuenta ni crear un bot, y funciona en Android e iOS.
- **Precaución:** el nombre del tema hace de contraseña; debe ser largo y secreto (va en `.env`).

### IDEA-005 · Panel web (dashboard)
- **Qué:** una página en el navegador para ver el estado del bot (tendencia de cada índice,
  señales, operaciones abiertas, resultado del día) y, más adelante, botones para pausar el bot
  o cambiar de modo.
- **Recomendación:** empezar solo con la terminal, porque es más simple y tiene menos cosas que
  puedan fallar, y con las notificaciones de ntfy ya se sabe lo importante. El panel se añadiría
  en la fase 2, primero solo de lectura (ver) y después con controles.
- **Pendiente:** aprobación de Miguel.

### IDEA-003 · Servidor 24/7
- **Qué:** un VPS (~5 USD/mes) para que el bot no dependa de tener el ordenador encendido.
- **Cuándo:** solo después de validar el bot en demo.

### IDEA-006 · Ajustar las reglas con capturas de operaciones antiguas
- **Qué:** Miguel comparte capturas de gráficos con sus dibujos para comparar lo que marcaba él
  con lo que marca el bot (swings, liquidez, barridas).
- **Pendiente:** que Miguel las tenga disponibles. Es opcional.

## Preguntas pendientes
Están en [Estado del proyecto](estado.md).
