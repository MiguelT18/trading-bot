# 9. Personalización

> Etapa 4 en pausa (DEC-041). La opción `modo: automatico` queda descartada (DEC-043).

> Aprobada el 2026-12-18 (DEC-028). Se implementa en la etapa 4 del
> [Plan de trabajo](08-plan-de-trabajo.md). Los valores marcados **(supuesto)** se confirman al
> implementarla.

## Idea
Cada usuario decide **cómo** quiere que opere el agente: su estilo, sus índices, su riesgo y si el
agente decide solo o le pregunta. Todo vive en la sección `perfil` de `config.yaml`, de modo que
cambiar de forma de operar no exige tocar el código. Es la base de IDEA-008 (ofrecer el bot a
otros traders).

## Qué se puede elegir

| Opción | Valores | Por defecto |
|---|---|---|
| `estilo` | `spikes` (intradía) o `largo_plazo` (holdear días). `largo_plazo` solo se activa tras la etapa 5 | `spikes` |
| `modo` | `automatico` o `manual` ([Modos](04-modos-de-funcionamiento.md)) | `manual` |
| `indices` | Cualquiera de Boom y Crash 300, 500 y 1000 | Los 6 |
| `riesgo_diario` | Porcentaje del saldo al empezar el día que se puede perder (DEC-019); el agente lo reparte entre las operaciones | 1 % |
| `operaciones_por_dia` | Máximo de operaciones al día, dentro del tope de [riesgo](03-gestion-de-riesgo.md) | 4 **(supuesto)** |
| `entradas` | Variantes permitidas (`anticipada`, `directa`, `pullback`) | Las que pasen la etapa 1 |
| `filtro_ia` | Activado o no, y nota mínima | El que gane en la etapa 2 |
| `horario` | Horas en que el agente puede operar o avisar | Todo el día |
| `cuenta` | `demo` o `real` | `demo` |

## Reglas
- El agente **valida el perfil al arrancar** y no empieza si algo no tiene sentido (por ejemplo,
  un riesgo por encima del tope).
- Pasar `cuenta` a `real` exige escribirlo a propósito en `config.yaml`; no se puede cambiar desde
  el celular.
- El usuario **no puede** desactivar las reglas de riesgo duras: tope diario, stop loss obligatorio
  y no duplicar operaciones.
- Cada cambio de perfil se anota en el registro con su fecha, para saber con qué ajustes salió
  cada operación.

## Más adelante (propuesta, IDEA-008)
- Varios perfiles guardados y elegir uno al arrancar.
- Que la IA proponga ajustes del perfil a partir del historial del usuario. El usuario los
  aprueba; nunca se aplican solos.
