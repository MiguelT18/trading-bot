# Índice de la documentación

Esta documentación está pensada para **crecer con el proyecto**. Cada vez que surge una idea
nueva (como la del filtro de IA), sigue el mismo camino.

## Documentos

- [Estado del proyecto](estado.md): fase actual, siguiente paso y preguntas pendientes

1. [Visión general](01-vision-general.md)
2. [Archivo: índices sintéticos](archivo/sinteticos/README.md): estrategia de spikes (antes, documento 2)
3. [Gestión de riesgo](03-gestion-de-riesgo.md)
4. [Modos de funcionamiento](04-modos-de-funcionamiento.md)
5. El filtro de IA está en el [archivo](archivo/sinteticos/05-filtro-ia.md)
6. [Arquitectura](06-arquitectura.md)
7. [Guía de instalación](07-guia-instalacion.md)
8. [Plan de trabajo](08-plan-de-trabajo.md): etapas, tareas y criterios de paso
9. [Personalización](09-personalizacion.md): cómo elige el usuario que opere el agente
10. [Proceso de trabajo](10-proceso-de-trabajo.md): ciclo de los agentes, sprints y revisión
11. [Diseño de Zentora](11-diseno-zentora.md): gráfico y guía al trader
12. [BTC en Binance](12-btc-binance.md): etapa 8, datos, costes y resultados
13. [Tendencia en varios mercados](13-tendencia-multiactivo.md): etapa 9, reglas y resultados
14. [Financiación de futuros](14-financiacion.md): etapa 10, reglas, riesgos y resultados
15. [Automático en cuentas de práctica](15-automatico.md): etapa 11, reglas, límites y parada
16. [Despliegue de práctica](16-despliegue-practica.md): Render y Supabase, límites y puesta en marcha
17. [Rediseño de Zentora](17-rediseno-zentora.md): propuesta visual y de componentes (E7.14)
- [18. Cuenta y perfil](18-cuenta-y-perfil.md): acceso, qué se guarda y el perfil del trader.
- [Producto](../PRODUCT.md): para quién es Zentora y sus principios; base para diseñar la app
- [Tablero](tablero.md): estado de cada tarea (Kanban)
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
- Versiones con SemVer estricto y etiquetas `vX.Y.Z`: `0.x` mientras se prueba en demo; `1.0`
  cuando esté listo para uso estable (DEC-031). Detalle en
  [AGENTS.md](../AGENTS.md#versionado-obligatorio-dec-031).
- **Commits pequeños con Conventional Commits y push a GitHub después de cada uno** (DEC-017,
  DEC-031). Cada cambio de la documentación va en el mismo commit que el código que describe.
  Detalle en [AGENTS.md](../AGENTS.md#trabajar-por-commits-obligatorio-dec-017-y-dec-031).
