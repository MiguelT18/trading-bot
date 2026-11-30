# 6. Arquitectura

## Estructura de carpetas
El bloque siguiente lo genera `python scripts/contexto.py actualizar`. No lo edites a mano:
la descripción de cada módulo sale de la primera línea de su docstring.

<!-- mapa:inicio -->
```
src/                Bot de seguimiento de tendencia para los índices Boom y Crash de Deriv.
  api/              Cliente WebSocket de Deriv.
  backtest/         Simulador con datos históricos.
  estrategia/       EMAs, tendencia y detección de spikes.
  ia/               Características, entrenamiento y puntuación del filtro de IA.
  notificaciones/   Avisos por pantalla, log y notificaciones push (ntfy).
  riesgo/           Reglas de riesgo y control de cuenta demo.
scripts/
  contexto.py       Mantiene al día el contexto del proyecto para los agentes de IA.
tests/
  test_contexto.py  Pruebas del mecanismo de contexto (scripts/contexto.py).
```
<!-- mapa:fin -->

- `src/` es el paquete del bot: se importa como `from src.estrategia import ...`.
- Los puntos de entrada estarán en `src/__main__.py` (fase 1): `python -m src alertas|backtest|entrenar`.
- `scripts/` es solo para herramientas de desarrollo.
- `config.yaml`, `.env.example` y `.env` van en la raíz (los dos primeros llegan en la fase 1).
- `datos/` guarda todo lo generado y no se sube a Git: `historico/` (velas de Deriv), `modelos/`,
  `resultados/` y `logs/`. El código debe crear estas carpetas si no existen.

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
    → datos/resultados/informe
```

## Principios
- La **misma lógica** de estrategia y riesgo se usa en vivo y en el backtest, para que los
  resultados sean comparables.
- La configuración está separada del código: no hace falta tocar Python para cambiar parámetros.
- Los secretos solo viven en `.env`.
