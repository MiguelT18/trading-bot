# Zentora y Nexa · mercados reales

Guía para operar en mercados reales (divisas, oro, plata, índices y criptomonedas). **Zentora** es la app y **Nexa**
su agente, en Python. El objetivo es la rentabilidad con seguimiento de tendencia en varios mercados; **todavía no hay
ninguna ventaja demostrada**, y el programa no predice entradas ni abre operaciones.

## Estructura y arranque
- `nexa/`: el agente (datos, análisis, riesgo, laboratorio y API).
- `zentora/`: la app, en Next.js.
- `tests/`, `docs/`, `scripts/`, `config.yaml` y `datos/` (generado) en la raíz.

```
python -m nexa servir                        # terminal 1
cd zentora && npm install && npm run dev     # terminal 2: http://127.0.0.1:3000
```

## Documentación

- [Estado del proyecto](docs/estado.md): en qué fase está y qué falta.
- [Índice de la documentación](docs/README.md): todos los documentos y cómo se actualizan.
- [CHANGELOG](CHANGELOG.md): qué ha cambiado en cada versión.
- [Instrucciones para agentes de IA](AGENTS.md): reglas de trabajo en este repositorio.

## Aviso

Operar con apalancamiento puede perder dinero rápido. Nada se usa con dinero real sin que el propietario lo decida.
