# Índice de la documentación

Esta documentación está pensada para **crecer con el proyecto**. Cada vez que surge una idea
nueva (como la del filtro de IA), sigue el mismo camino.

## Documentos

- [Estado del proyecto](estado.md): fase actual, siguiente paso y preguntas pendientes

1. [Visión general](01-vision-general.md)
2. [Estrategia](02-estrategia.md)
3. [Gestión de riesgo](03-gestion-de-riesgo.md)
4. [Modos de funcionamiento](04-modos-de-funcionamiento.md)
5. [Filtro de IA](05-filtro-ia.md)
6. [Arquitectura](06-arquitectura.md)
7. [Guía de instalación](07-guia-instalacion.md)
- [Ideas y propuestas](ideas-y-propuestas.md): lista viva de ideas
- [Registro de decisiones](decisiones.md): lo aprobado y por qué
- [CHANGELOG](../CHANGELOG.md): lo que cambió en cada versión

## Cómo se actualiza la documentación

Cuando propones un cambio o una idea nueva:

1. **Se apunta** en [ideas-y-propuestas.md](ideas-y-propuestas.md) con estado `Propuesta`.
2. **Se analiza**: ventajas, riesgos y cómo se comprobaría si funciona. El estado pasa a `En análisis`.
3. **Decides tú.** Si la apruebas, se anota en [decisiones.md](decisiones.md) y el estado pasa a
   `Aprobada`. Si no, pasa a `Descartada` (se guarda el motivo para no repetir la discusión).
4. **Se implementa** y se actualiza el documento afectado (estrategia, riesgo, etc.).
   El estado pasa a `Implementada`.
5. **Se anota** en el [CHANGELOG](../CHANGELOG.md) con una versión nueva.

### Convenciones
- Fechas en formato `AAAA-MM-DD`.
- Cada idea tiene un código (`IDEA-001`, `IDEA-002`...) y cada decisión otro (`DEC-001`...),
  para poder enlazarlas entre sí.
- Lo que todavía es una suposición se marca con **(supuesto)** hasta confirmarlo.
- Versiones: `0.x` mientras se prueba en demo; `1.0` cuando esté listo para uso estable.
- **Commits pequeños y push a GitHub después de cada uno** (DEC-017). Cada cambio de la
  documentación va en el mismo commit que el código que describe. Detalle en
  [AGENTS.md](../AGENTS.md#trabajar-por-commits-obligatorio-dec-017).
