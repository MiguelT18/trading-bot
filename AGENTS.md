# Instrucciones para agentes de IA

Proyecto en Python (3.11+) y Next.js. Objetivo (DEC-057): rentabilidad con seguimiento de tendencia en varios
mercados reales, mostrados en Zentora, la app (etapa 7). Los índices sintéticos se archivaron (DEC-041, DEC-057) y
vuelven solo a la guía de Zentora (DEC-065);
todavía no hay ventaja demostrada (BTC, DEC-054; 13 mercados, E9.1).
El propietario es Miguel. La documentación y los mensajes se escriben en español.

## Antes de empezar
1. Lee [docs/estado.md](docs/estado.md): fase actual, siguiente paso y preguntas pendientes.
2. Consulta [docs/README.md](docs/README.md) y abre solo los documentos que afecten a tu tarea.
3. Revisa [docs/decisiones.md](docs/decisiones.md) antes de proponer cambiar algo ya decidido.
4. Sigue el [Proceso de trabajo](docs/10-proceso-de-trabajo.md): mira el [Tablero](docs/tablero.md),
   revisa primero lo que esté «En revisión» y, si no hay nada, toma la siguiente tarea del sprint
   activo del [Plan de trabajo](docs/08-plan-de-trabajo.md). Nunca revises tu propio trabajo.

## Dónde va cada cosa
- **Nombres (DEC-047):** Zentora es la app y Nexa el agente de IA.
- `nexa/`: el agente, en Python (`mercado`, `analisis`, `riesgo`, `laboratorio`, `servidor` y `chat`); se importa como
  `from nexa.<paquete> import ...`. Mapa en [docs/06-arquitectura.md](docs/06-arquitectura.md).
- `zentora/`: la app (Next.js y TypeScript): `src/app`, `src/componentes` y `src/lib`. Solo habla con la API
  de `nexa/servidor/`.
- `tests/`: pruebas de Nexa y de los scripts, en subcarpetas como las de `nexa/` más `proyecto/`. Las de la app
  están en `zentora/pruebas/`.
- `scripts/`: solo herramientas de desarrollo del repositorio.
- `config.yaml` y `.env`: en la raíz. `datos/`: todo lo generado, fuera de Git.
- Cada paquete y módulo empieza con un docstring de una línea: alimenta el mapa.

## Comandos
Todos los comandos de Python se ejecutan desde la raíz.
- Descargar velas: `python -m nexa descargar`
- Descargar velas de 5m, funding y métricas (interés abierto, ratios) de BTCUSDT perpetuo (data.binance.vision, sin cuenta): `python -m nexa descargar-binance`
- Medición base en BTC (esperanza sin reglas y efecto de la liquidez y la estructura): `python -m nexa btc` (escribe `datos/resultados/btc.md`)
- Reglas de liquidez en BTC en 1H y 4H, walk-forward contra el azar: `python -m nexa btc-reglas` (escribe `datos/resultados/btc_reglas.md`)
- Datos de Binance y calendario macro en BTC (¿cambian el movimiento en 1H?): `python -m nexa btc-datos` (escribe `datos/resultados/btc_datos.md`)
- LightGBM en BTC con todos los datos, walk-forward contra el azar: `python -m nexa btc-ia` (escribe `datos/resultados/btc_ia.md`)
- Backtest: `python -m nexa backtest` (antes hay que definir `backtest.tramos` y `backtest.saldo_inicial` en `config.yaml`; solo mercados en
  USD; con `--ejemplo` narra operaciones y crea sus gráficos; `--entrada anticipada` se centra en un tipo de entrada;
  `--tramo reserva` mira la reserva final, **solo una vez**; `--filtro <nombre>` activa un filtro de descarte)
- Entradas anticipada y pullback en BTC: `python -m nexa btc-entradas` (escribe `datos/resultados/btc_entradas.md`)
- La señal del público en 4H, último intento en BTC: `python -m nexa btc-publico` (escribe `datos/resultados/btc_publico.md`)
- Control de tendencia de la señal del público: `python -m nexa btc-tendencia` (escribe `datos/resultados/btc_tendencia.md`)
- Reserva de BTC: `python -m nexa btc-reserva` ensaya con datos ya usados; **`--abrir-reserva` solo si Miguel lo pide expresamente** (una vez)
- Índice de miedo y codicia: `python -m nexa descargar-miedo` y `python -m nexa btc-miedo` (E8.15)
- Tendencia en varios mercados (E9.1): `python -m nexa descargar-multiactivo` baja los cierres diarios hasta el fin
  del descubrimiento y `python -m nexa multiactivo` aplica la regla (escribe `datos/resultados/multiactivo.md`)
- Financiación de futuros (E10.1): `python -m nexa descargar-financiacion` baja contado, perpetuo y financiación del
  descubrimiento y `python -m nexa financiacion` aplica la regla (escribe `datos/resultados/financiacion.md`)
- Confirmación de E10.1: `python -m nexa financiacion-confirmacion` la ensaya con datos ya usados;
  **`--abrir-confirmacion` solo si Miguel lo pide expresamente** (una vez)
- Saldo y posiciones de las cuentas de práctica: `python -m nexa saldo`
- Automático en cuentas de práctica: `python -m nexa vigilar` (arranca `operar` y lo reinicia si se cae). **Envía
  órdenes: solo si Miguel lo pide**
- Servidor del despliegue de práctica ([guía](docs/16-despliegue-practica.md)): `python -m nexa.nube` (**envía órdenes**);
  `python -m nexa.nube comprobar` prueba el almacén sin operar
- Informe semanal del automático: `python -m nexa informe-semanal` (el bucle también lo escribe cada 7 días)
- **Botón de parada:** `python -m nexa parar` cancela y cierra todo; `python -m nexa reanudar` quita la marca
- Zentora son dos servicios, cada uno en su terminal: la API `python -m nexa servir` (`--puerto`, 8765) y la
  interfaz `cd zentora && npm install && npm run dev` (http://127.0.0.1:3000; `NEXA_API` si la API está en
  otra dirección). Antes de confirmar cambios en `zentora/`: `npm test`, `npm run typecheck` y `npm run build`
- **«Levanta los servidores de desarrollo»** incluye siempre los dos: la API de Nexa y la interfaz de Zentora (no
  incluye `vigilar`, `operar` ni `nexa.nube`, que envían órdenes)
- Tendencia por temporalidades: `python -m nexa temporalidades --mercado EURUSD` (sin `--mercado`, cada
  mercado por separado; `--n` fija las velas medidas)
- Alta de un usuario aceptado en Zentora: `python scripts/alta_usuario.py <correo> "<nombre>"`
- Pruebas: `python -m pytest`
- Estilo: `ruff check .`
- Regenerar el mapa: `python scripts/contexto.py actualizar`
- Comprobar el contexto: `python scripts/contexto.py comprobar`
- Versión que toca: `python scripts/versiones.py siguiente` (`comprobar` y `etiquetar` en
  [Versionado](#versionado-obligatorio-dec-031))
- Activar los hooks de Git (`pre-commit` y `commit-msg`, una vez por copia): `git config core.hooksPath .githooks`

## Cómo medir (para agentes, DEC-039 y DEC-040)
- **Criterio:** se escribe y se confirma **antes** de simular, con sus reglas. El de DEC-039 vale para reglas de
  entrada (umbrales en `config.yaml`, `backtest`); el de la etapa 9, en
  [Tendencia en varios mercados](docs/13-tendencia-multiactivo.md).
- **Descubrimiento y reserva intacta:** la reserva se mira una vez, al final, y solo si Miguel lo autoriza.
- **Cuenta cada variante probada** y anótala junto al resultado. Con más de 20, el umbral contra el azar sube del
  95 % al 99 %.
- **No añadas variantes que no cambien resultados:** si dos dan cifras idénticas, fusiónalas.
- **Costes reales:** spread y swap por noche en MT5 Deriv; en Binance, comisión por lado, deslizamiento y funding.
- **Contra el azar** con el mismo tamaño y los mismos costes, y en varios periodos y mercados.
- **Automático solo en cuentas de práctica** (testnet de Binance y papel de IBKR, DEC-062, [reglas](docs/15-automatico.md)).
  Las claves las crea y las pone Miguel en `.env`; no crees cuentas.
- **Nunca cuenta real:** exige otro DEC y la autorización expresa de Miguel. **No empieces IA** sin su criterio escrito.

## Trabajar por commits (obligatorio, DEC-017 y DEC-031)
Miguel quiere ver el avance paso a paso en GitHub. Nunca hagas todos los cambios de una vez.

1. **Divide cada tarea en commits pequeños** con sentido propio: un módulo o una función con sus
   pruebas, un ajuste de configuración, un documento. Orden habitual: `test` o `feat`/`fix` con
   sus pruebas, después `docs` si hay documentación que no acompaña a un cambio de código.
2. **Cada commit deja el proyecto funcionando:** antes de confirmarlo pasan `python -m pytest`,
   `ruff check .` y `python scripts/contexto.py comprobar`.
3. **Cada commit lleva su documentación:** los documentos que indica la tabla de
   "Mantener el contexto al día" van en el mismo commit que el cambio, no en uno aparte al final.
4. **Añade solo los archivos de ese commit** (`git add <archivos>`), nunca `git add -A` ni `git add .`.
   Si al empezar ya hay cambios sin confirmar que no son tuyos, no los incluyas y avisa.
5. **Mensaje con [Conventional Commits](https://www.conventionalcommits.org/es/v1.0.0/)**: tipo y
   ámbito en inglés estándar, descripción en español, en imperativo y en minúscula, sin punto
   final, y la primera línea de 72 caracteres como mucho. Si hace falta, un cuerpo tras una línea
   en blanco con el porqué. El hook `commit-msg` rechaza lo que no cumpla.
   - **Tipos:** `feat` (función nueva), `fix` (corrección), `perf` (rendimiento), `refactor`
     (sin cambiar el comportamiento), `docs`, `test`, `build` (dependencias), `ci`, `chore`
     (mantenimiento, publicar versión), `style` (formato), `revert`.
   - **Ámbitos habituales:** `estrategia`, `backtest`, `riesgo`, `ia`, `api`, `mt5`,
     `notificaciones`, `perfil`, `modos`, `grafico`, `plan`, `tablero`, `contexto`, `version`.
   - **Cambio incompatible** (config, comandos o datos guardados que dejan de valer): `!` tras el
     tipo o un pie `BREAKING CHANGE: <qué cambia y qué hacer>`.
   - Ejemplos: `feat(backtest): simular spread y swap de MT5`,
     `fix(liquidez): caducar la zona al cerrar al otro lado`, `docs(plan): añadir la etapa 7`.
6. **Haz `git push` después de cada commit**, para que GitHub (`origin`, rama `main`) siempre esté
   al día. Si el push falla, para y avisa a Miguel. **Nunca** uses `--force` ni reescribas
   commits ya subidos.
7. Nunca subas `.env`, tokens ni nada de `datos/`.
8. Nunca termines una tarea ni una sesión con cambios sin confirmar o sin subir: el hook Stop lo
   comprueba (DEC-032).

## Versionado (obligatorio, DEC-031)
[SemVer](https://semver.org/lang/es/) estricto. La versión vive en `nexa/__init__.py`
(`__version__`) y en la primera sección del `CHANGELOG.md`, y cada versión publicada tiene su
etiqueta `vX.Y.Z` en Git.

- **Qué cifra sube**, según los commits desde la última etiqueta: `feat` → menor; `fix` o `perf`
  → parche; incompatible → mayor (mientras sea `0.x`, sube la menor). Solo `docs`, `test`,
  `chore`, etc. → no se publica versión.
- **Cuándo se publica:** cuando el revisor aprueba una tarea ([Proceso de
  trabajo](docs/10-proceso-de-trabajo.md)), si sus commits publican algo:
  1. `python scripts/versiones.py siguiente` dice la versión que toca.
  2. Pon esa versión en `nexa/__init__.py` y una sección `## [X.Y.Z] · AAAA-MM-DD · Título` al
     principio del `CHANGELOG.md` con lo que notará Miguel.
  3. Commit `chore(version): publicar X.Y.Z`.
  4. `python scripts/versiones.py etiquetar` comprueba que todo cuadre y crea la etiqueta.
  5. `git push --follow-tags`.
- **El CHANGELOG lo leen los usuarios en la app** (DEC-033): escribe cada entrada en lenguaje
  claro, pensando en quien usa el bot, sin nombres internos (módulos, funciones) innecesarios.
- Nunca muevas ni borres una etiqueta subida. Si una versión sale mal, se corrige con otra nueva.
- `1.0.0` solo cuando Miguel declare el bot estable (ver [docs/README.md](docs/README.md)).

## Diseño de la interfaz (obligatorio)
Miguel lo pide siempre: la información se capta mirando, no leyendo.
- **Jerarquía clara:** en cada panel, una sola cosa manda (el paso que toca o la cifra que decide) y se nota por tamaño,
  color, borde o sitio. Si todo destaca, nada destaca.
- **Poco texto:** frases cortas; iconos, cifras grandes, colores y formas antes que párrafos. La explicación larga va en
  una ayuda que se abre al pedirla.
- **Lo que hay que hacer, junto a dónde se hace:** el paso resaltado lleva dentro sus campos o su botón.
- **Sin huecos ni saltos:** nada de tarjetas medio vacías, y abrir o cerrar algo no mueve ni ensancha lo de al lado.
- **Antes de darlo por hecho:** míralo renderizado a 320-390 px y en escritorio, en tema claro y oscuro.
- El color nunca es la única señal, y los avisos de riesgo no se quitan para ahorrar texto.

## Reglas de seguridad
- Solo cuentas de práctica. Pasar a real exige un DEC nuevo y la autorización expresa de Miguel.
- No leas, muestres ni subas `.env`. No pidas el token en el chat.
- No ejecutes nada que abra operaciones sin que Miguel lo pida.
- **Impeccable (skill de diseño, DEC-068):** no inicies sesión ni subas `DESIGN.md` o capturas. Se puede usar
  `/impeccable` sin avisar con `IMPECCABLE_NO_UPDATE_CHECK=1` (en `env` de `.claude/settings.local.json`; si la sesión
  no la tiene, ponla en el comando). Avisa a Miguel antes de usar una función que envíe otros datos a su servidor, como
  las propuestas de diseño de `concept-seed`. No reactives sus hooks ni su telemetría.

## Mantener el contexto al día (obligatorio)
Hazlo en la misma tarea que el cambio, antes de darla por terminada.

| Si cambia... | Actualiza |
|---|---|
| Algo en `nexa/`, `zentora/`, `tests/`, `scripts/` o `config.yaml` | `docs/estado.md` |
| El comportamiento de estrategia, riesgo, modos o IA | Su documento en `docs/` |
| Una decisión que Miguel ha aprobado | `docs/decisiones.md` |
| El estado de una tarea del plan | `docs/tablero.md` |
| Algo que Miguel notará al usar el proyecto | `CHANGELOG.md` |
| Un comando, una regla o la forma de trabajar | Este archivo |

- `docs/estado.md` describe el presente: reescribe, no acumules un historial.
- Cada dato vive en un solo documento. Enlázalo en vez de copiarlo.
- Las ideas nuevas y las convenciones siguen el proceso de [docs/README.md](docs/README.md).
- Lo no confirmado se marca como **(supuesto)**.
