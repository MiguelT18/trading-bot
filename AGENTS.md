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
- Pruebas: `python -m pytest`
- Estilo: `ruff check .`
- Regenerar el mapa: `python scripts/contexto.py actualizar`
- Comprobar el contexto: `python scripts/contexto.py comprobar`
- Activar el hook de Git (una vez por copia): `git config core.hooksPath .githooks`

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
