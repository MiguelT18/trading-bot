# Trading Bot · Boom & Crash (Deriv)

Bot en Python que sigue la tendencia en los índices sintéticos **Boom** y **Crash** de Deriv.
Puede funcionar en **modo alertas** (solo avisa) o en **modo automático** (opera solo),
siempre empezando en **cuenta demo** y con un riesgo prudente.

## Estructura y arranque
- `api/`: servicio de Python (datos, análisis, backtest y API del gráfico).
- `web/`: interfaz de Zentora en Next.js.
- `docs/`, `scripts/`, `config.yaml` y `datos/` (generado) en la raíz.

```
cd api && python -m zentora servir     # terminal 1
cd web && npm install && npm run dev   # terminal 2: http://127.0.0.1:3000
```

## Documentación

- [Estado del proyecto](docs/estado.md): en qué fase está y qué falta.
- [Índice de la documentación](docs/README.md): todos los documentos y cómo se actualizan.
- [CHANGELOG](CHANGELOG.md): qué ha cambiado en cada versión.
- [Instrucciones para agentes de IA](AGENTS.md): reglas de trabajo en este repositorio.

## Aviso

Ningún bot garantiza ganancias. Boom y Crash son índices sintéticos que se generan
con números aleatorios. Este proyecto se prueba primero con backtest y en demo, y solo
pasa a dinero real si el propietario lo decide.
