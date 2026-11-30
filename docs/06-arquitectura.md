# 6. Arquitectura

## Estructura de carpetas
```
trading-bot/
├── docs/                  Documentación
├── config/                config.yaml y plantilla .env.example
├── src/trading_bot/       Código fuente
│   ├── api/               Cliente WebSocket de Deriv
│   ├── estrategia/        EMAs, tendencia, detección de spikes
│   ├── riesgo/            Reglas de riesgo y control de cuenta demo
│   ├── ia/                Características, entrenamiento y puntuación
│   ├── backtest/          Simulador con histórico
│   └── notificaciones/    Pantalla, log y notificaciones push (ntfy)
├── scripts/               Puntos de entrada (bot, backtest, entrenar IA)
├── tests/                 Pruebas automáticas
├── datos/historico/       Velas descargadas de Deriv (no se sube a Git)
├── modelos/               Modelos de IA entrenados (no se sube a Git)
├── resultados/            Informes y operaciones (no se sube a Git)
└── logs/                  Registros de ejecución (no se sube a Git)
```

## Flujo en vivo
```
Deriv (WebSocket) → api → velas cerradas → estrategia → señal
    → [ia: nota ≥ umbral?] → riesgo: ¿se permite operar?
        → modo alertas: notificaciones
        → modo automático: api compra el contrato → seguimiento → resultado → riesgo
```

## Flujo de backtest
```
api descarga histórico → datos/historico/*.csv → estrategia + riesgo (+ ia) simulados
    → resultados/informe
```

## Principios
- La **misma lógica** de estrategia y riesgo se usa en vivo y en el backtest, para que los
  resultados sean comparables.
- La configuración está separada del código: no hace falta tocar Python para cambiar parámetros.
- Los secretos solo viven en `.env`.
