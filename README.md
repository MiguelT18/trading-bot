# Trading Bot · Boom & Crash (Deriv)

Bot en Python que sigue la tendencia en los índices sintéticos **Boom** y **Crash** de Deriv.
Puede funcionar en **modo alertas** (solo avisa) o en **modo automático** (opera solo),
siempre empezando en **cuenta demo** y con un riesgo prudente.

> **Estado actual:** fase 0, diseño y documentación. Todavía no hay código funcional.
> Consulta el [CHANGELOG](CHANGELOG.md) para ver qué ha cambiado.

## Documentación

| Documento | Contenido |
|---|---|
| [Índice de la documentación](docs/README.md) | Cómo está organizada la documentación y cómo se actualiza |
| [Visión general](docs/01-vision-general.md) | Objetivo, alcance, fases y avisos importantes |
| [Estrategia](docs/02-estrategia.md) | Cómo detecta la tendencia y cuándo entra o sale |
| [Gestión de riesgo](docs/03-gestion-de-riesgo.md) | Stake, stop loss, límites diarios, solo demo |
| [Modos de funcionamiento](docs/04-modos-de-funcionamiento.md) | Modo alertas y modo automático |
| [Filtro de IA](docs/05-filtro-ia.md) | Cómo puntúa la IA las señales y cómo se comprueba si sirve |
| [Arquitectura](docs/06-arquitectura.md) | Carpetas, módulos y flujo de datos |
| [Guía de instalación](docs/07-guia-instalacion.md) | Paso a paso para ponerlo en marcha (se completará con el código) |
| [Ideas y propuestas](docs/ideas-y-propuestas.md) | Lista de ideas y su estado |
| [Registro de decisiones](docs/decisiones.md) | Qué se decidió, cuándo y por qué |

## Aviso

Ningún bot garantiza ganancias. Boom y Crash son índices sintéticos que se generan
con números aleatorios. Este proyecto se prueba primero con backtest y en demo, y solo
pasa a dinero real si el propietario lo decide.
