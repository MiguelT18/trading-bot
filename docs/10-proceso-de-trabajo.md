# 10. Proceso de trabajo de los agentes

> Aprobado por Miguel el 2026-12-18 (DEC-029). Los agentes de IA trabajan **en ciclo continuo**:
> al terminar una tarea, otro agente la revisa y el trabajo sigue con la siguiente, al estilo de
> Scrum (sprints con entregables) y Kanban (tablero con columnas).

## Piezas
- **Plan de trabajo** ([08](08-plan-de-trabajo.md)): las tareas de cada etapa y sus criterios de paso.
  Es el *product backlog*.
- **Tablero** ([tablero.md](tablero.md)): en qué columna está cada tarea. Es la **única** fuente del
  estado de las tareas.
- **Sprint:** un grupo de 2 a 5 tareas de la misma etapa con un objetivo y un entregable que se
  puede probar (un comando que funciona, un resultado de backtest, un documento). El sprint activo
  y su objetivo van al principio del tablero.
- **Product owner:** Miguel. Aprueba los sprints, cambia prioridades y decide cuando un criterio
  de paso no se cumple.

## Roles de los agentes
| Rol | Qué hace | Qué no hace |
|---|---|---|
| **Desarrollador** | Toma la primera tarea de «Por hacer» del sprint, la implementa por commits (DEC-017) y la pasa a «En revisión» con un resumen | Revisar su propio trabajo; cambiar decisiones aprobadas |
| **Revisor** | Comprueba la tarea con la lista de revisión de abajo y la aprueba («Hecho») o la devuelve («Por hacer», con lo que falta) | Implementar la tarea él mismo; aprobar sin ejecutar las comprobaciones |
| **Planificador** | Al cerrar un sprint, lo resume, propone el siguiente (o ajustes y optimizaciones) y actualiza [Estado](estado.md) | Empezar un sprint de otra etapa sin cumplir el criterio de paso |

Puede ser el mismo programa en sesiones distintas, pero **quien revisa nunca es la misma sesión
que implementó**.

## El ciclo
1. **Leer** [Estado](estado.md), el [Tablero](tablero.md) y [AGENTS.md](../AGENTS.md).
2. **Si hay algo en «En revisión»**, se revisa primero (rol revisor). Así nada se acumula sin revisar.
3. **Si no**, se toma la primera tarea de «Por hacer» del sprint activo (rol desarrollador) y se
   mueve a «En curso» con la fecha.
4. **Al terminar la tarea**, pasa a «En revisión» con: qué se hizo, commits, comandos para
   comprobarlo y resultados.
5. **Revisión:** aprobada → «Hecho» y, si sus commits publican algo, el revisor publica la
   versión ([Versionado](../AGENTS.md#versionado-obligatorio-dec-031)); con cambios → vuelve a «Por hacer» con la lista de cambios.
   Una mejora que no bloquea se apunta como tarea nueva de optimización (`E1.3-a`...) en «Por hacer».
6. **Fin del sprint** (todas sus tareas en «Hecho»): el planificador escribe el resumen del sprint
   en el tablero y propone el siguiente. Si es de la misma etapa, empieza solo. **Si se termina
   una etapa**, se comprueba su criterio de paso y se espera la decisión de Miguel.
7. Vuelta al paso 1.

## Lista de revisión (definición de hecho)
- [ ] Hace lo que pide la tarea en el [Plan](08-plan-de-trabajo.md) y entrega lo indicado.
- [ ] `python -m pytest`, `ruff check .` y `python scripts/contexto.py comprobar` pasan.
- [ ] Hay pruebas nuevas para lo nuevo, incluidos los casos límite.
- [ ] No usa datos de la reserva final ni mira el futuro en el backtest.
- [ ] Los documentos afectados están al día (tabla de [AGENTS.md](../AGENTS.md)).
- [ ] Commits pequeños, con Conventional Commits y subidos (DEC-017, DEC-031).
- [ ] No toca `.env`, ni abre operaciones, ni cambia la cuenta a real.

## Cuándo se para el ciclo y se avisa a Miguel
- Un criterio de paso de etapa se cumple o no se cumple (decide él).
- Una tarea vuelve de revisión **3 veces**: se marca «Bloqueado» con el motivo.
- Hace falta algo de Miguel: una regla de su forma de operar, datos, credenciales, una prueba en
  demo o una decisión que cambie algo de [Decisiones](decisiones.md).
- Algo no se puede deshacer: operar en real, borrar datos, reescribir commits subidos.
- Falla el `git push` o las pruebas fallan por algo ajeno a la tarea.

El aviso va por ntfy al celular **(supuesto)** y queda en «Bloqueado» del tablero. Mientras, el
ciclo sigue con otra tarea que no dependa de la bloqueada, si la hay.

## Cómo se pone en marcha (supuesto)
Cualquier herramienta que lance agentes en sesiones repetidas sirve, por ejemplo Claude Code con
una tarea programada que ejecute un ciclo cada cierto tiempo, o un script que lo relance al
terminar. Cada ejecución hace **una** vuelta del ciclo (revisar o implementar una tarea) y termina,
para que la siguiente empiece con el contexto limpio.
