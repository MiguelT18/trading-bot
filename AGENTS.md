# Instrucciones para agentes de IA

Bot en Python (3.11+) de seguimiento de tendencia para los índices Boom y Crash de Deriv.
El propietario es Miguel. La documentación y los mensajes se escriben en español.

## Antes de empezar
1. Lee [docs/estado.md](docs/estado.md): fase actual, siguiente paso y preguntas pendientes.
2. Consulta [docs/README.md](docs/README.md) y abre solo los documentos que afecten a tu tarea.
3. Revisa [docs/decisiones.md](docs/decisiones.md) antes de proponer cambiar algo ya decidido.

## Dónde va cada cosa
- `src/`: código del bot. Imports `from src.<paquete> import ...`. Mapa en
  [docs/06-arquitectura.md](docs/06-arquitectura.md).
- `scripts/`: solo herramientas de desarrollo. `tests/`: pruebas.
- `config.yaml` y `.env`: en la raíz. `datos/`: todo lo generado, fuera de Git.
- Cada paquete y módulo empieza con un docstring de una línea: alimenta el mapa.

## Comandos
- Descargar velas: `python -m src descargar`
- Backtest: `python -m src backtest` (con `--ejemplo` narra operaciones y crea sus gráficos; `--entrada anticipada` se
  centra en un tipo de entrada)
- Revisión a ciegas: `python -m src revisar` (momentos al azar de BOOM500; `--indice` cambia el activo;
  con `--respuestas <archivo>` (el CSV o la página guardada con respuestas) ajusta las fórmulas de tendencia a tus marcas)
- Tendencia por temporalidades: `python -m src temporalidades --indice BOOM500` (sin `--indice`, cada
  activo por separado; `--n` fija las velas medidas)
- Pruebas: `python -m pytest`
- Estilo: `ruff check .`
- Regenerar el mapa: `python scripts/contexto.py actualizar`
- Comprobar el contexto: `python scripts/contexto.py comprobar`
- Activar el hook de Git (una vez por copia): `git config core.hooksPath .githooks`

## Trabajar por commits (obligatorio, DEC-017)
Miguel quiere ver el avance paso a paso en GitHub. Nunca hagas todos los cambios de una vez.

1. **Divide la tarea en porciones pequeñas** con sentido propio: un módulo o una función con sus
   pruebas, un ajuste de configuración, un documento. Cada porción es **un commit**.
2. **Cada commit deja el proyecto funcionando:** antes de confirmarlo pasan `python -m pytest`,
   `ruff check .` y `python scripts/contexto.py comprobar`.
3. **Cada commit lleva su documentación:** los documentos que indica la tabla de
   "Mantener el contexto al día" van en el mismo commit que el cambio, no en uno aparte al final.
4. **Añade solo los archivos de esa porción** (`git add <archivos>`), nunca `git add -A` ni `git add .`.
   Si al empezar ya hay cambios sin confirmar que no son tuyos, no los incluyas y avisa.
5. **Mensaje en español**, en imperativo y concreto: `Añadir detección de barridas en liquidez.py`.
   Si hace falta, un párrafo debajo con el porqué.
6. **Haz `git push` después de cada commit**, para que GitHub (`origin`, rama `main`) siempre esté
   al día. Si el push falla, para y avisa a Miguel. **Nunca** uses `--force` ni reescribas
   commits ya subidos.
7. Nunca subas `.env`, tokens ni nada de `datos/`.

## Reglas de seguridad
- Solo cuenta demo, salvo que Miguel cambie la configuración a propósito.
- No leas, muestres ni subas `.env`. No pidas el token en el chat.
- No ejecutes nada que abra operaciones sin que Miguel lo pida.

## Mantener el contexto al día (obligatorio)
Hazlo en la misma tarea que el cambio, antes de darla por terminada.

| Si cambia... | Actualiza |
|---|---|
| Algo en `src/`, `tests/`, `scripts/` o `config.yaml` | `docs/estado.md` |
| El comportamiento de estrategia, riesgo, modos o IA | Su documento en `docs/` |
| Una decisión que Miguel ha aprobado | `docs/decisiones.md` |
| Algo que Miguel notará al usar el proyecto | `CHANGELOG.md` |
| Un comando, una regla o la forma de trabajar | Este archivo |

- `docs/estado.md` describe el presente: reescribe, no acumules un historial.
- Cada dato vive en un solo documento. Enlázalo en vez de copiarlo.
- Las ideas nuevas y las convenciones siguen el proceso de [docs/README.md](docs/README.md).
- Lo no confirmado se marca como **(supuesto)**.
