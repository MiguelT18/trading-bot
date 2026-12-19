# 6. Arquitectura

## Estructura de carpetas
El bloque siguiente lo genera `python scripts/contexto.py actualizar`. No lo edites a mano:
la descripción de cada módulo sale de la primera línea de su docstring.

<!-- mapa:inicio -->
```
src/                      Bot de seguimiento de tendencia para los índices Boom y Crash de Deriv.
  __main__.py             Punto de entrada: python -m src <orden>.
  velas.py                Velas: tipo de dato, lectura y escritura en CSV y cambio de temporalidad.
  api/                    Cliente WebSocket de Deriv.
    deriv.py              Descarga de velas por la API pública de Deriv (sin token, solo lectura).
  backtest/               Simulador con datos históricos.
    azar.py               Referencia al azar: las mismas operaciones, con la misma frecuencia, stop, objetivo y costes.
    calibracion.py        Ajusta las medidas de tendencia a lo que Miguel marcó y mide cuánto coinciden.
    economia.py           Economía del activo (E1.14): ¿tiene esperanza positiva comprar a intervalos fijos, sin reglas de velas?
    graficos.py           Página HTML con el gráfico de velas de cada operación de ejemplo.
    informe.py            Compara las variantes, controla contra el azar y escribe el informe.
    revision.py           Revisión a ciegas: Miguel marca la tendencia de momentos al azar de un activo, sin ver el futuro.
    simulador.py          Simula las operaciones de una lista de señales y calcula sus métricas.
    temporalidades.py     Compara la tendencia de un activo en 1D, 4H, 1H, 30m, 15m y 1m, un activo cada vez.
    tramos.py             Tramos de fechas del backtest: entrenamiento, validación y reserva final (DEC-026).
    ventaja.py            Test de ventaja (E1.9): ¿cambia la probabilidad de spike cerca de las zonas, tras una barrida o con el tiempo?
  estrategia/             Estructura de mercado, liquidez, barridas y señales de entrada.
    estructura.py         Puntos de giro, tendencia, rango típico y spikes.
    filtros.py            Filtros de descarte de Miguel (E1.6): cada uno se puede activar o no.
    liquidez.py           Zonas de liquidez y barridas (manipulación), en sentido de compra.
    medidas.py            Medidas matemáticas de dirección, fuerza y limpieza de un tramo de velas.
    senales.py            Señales de entrada: directa, tras pullback o anticipada, con stop y take profit.
  ia/                     Características, entrenamiento y puntuación del filtro de IA.
  notificaciones/         Avisos por pantalla, log y notificaciones push (ntfy).
  riesgo/                 Reglas de riesgo y control de cuenta demo.
    reglas.py             Límites de riesgo de docs/03: deciden si una señal se puede operar.
  zentora/                Zentora: gráfico de velas en el navegador y, más adelante, la guía al trader.
    servidor.py           API local de Zentora: entrega las velas a la interfaz (web/), solo en este equipo.
    velas_vivo.py         Velas recientes de Deriv para el gráfico, con la vela en formación y una caché corta.
scripts/
  alta_usuario.py         Da de alta en Supabase a una persona aceptada en Zentora, con usuario y contraseña al azar.
  contexto.py             Mantiene al día el contexto del proyecto para los agentes de IA.
  versiones.py            Valida los mensajes de commit (Conventional Commits) y calcula y etiqueta las versiones.
tests/
  ayudas.py               Utilidades comunes de las pruebas con velas inventadas.
  test_alta_usuario.py    Pruebas del alta de usuarios de Zentora (scripts/alta_usuario.py), sin red.
  test_azar.py            Pruebas de la referencia al azar.
  test_calibracion.py     Pruebas de la calibración con las marcas de Miguel.
  test_contexto.py        Pruebas del mecanismo de contexto (scripts/contexto.py).
  test_datos.py           Pruebas de la descarga y el guardado de velas.
  test_economia.py        Pruebas de la economía del activo (E1.14).
  test_estructura.py      Pruebas de la tendencia y el reflejo de precios.
  test_filtros.py         Pruebas de los filtros de descarte.
  test_graficos.py        Pruebas de la página de gráficos.
  test_liquidez.py        Pruebas de las zonas de liquidez y las barridas.
  test_medidas.py         Pruebas de las medidas de tendencia.
  test_revision.py        Pruebas de la revisión a ciegas.
  test_riesgo.py          Pruebas de los límites de riesgo.
  test_senales.py         Pruebas de las señales: no pueden usar información posterior.
  test_simulador.py       Pruebas del simulador de operaciones.
  test_temporalidades.py  Pruebas de la comparación de tendencia entre temporalidades.
  test_tramos.py
  test_ventaja.py         Pruebas del test de ventaja (E1.9).
  test_versiones.py       Pruebas del versionado y de la validación de commits (scripts/versiones.py).
  test_zentora.py         Pruebas del gráfico de Zentora: velas en vivo y servidor local.
```
<!-- mapa:fin -->

- `src/` es el paquete del bot: se importa como `from src.estrategia import ...`.
- Los puntos de entrada están en `src/__main__.py`: `descargar` y `backtest`; después
  `alertas` y `entrenar`.
- `scripts/` es solo para herramientas de desarrollo.
- `config.yaml`, `.env.example` y `.env` van en la raíz (`.env` lo creas tú a partir de la plantilla).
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
    → datos/resultados/ (informe.md, variantes.csv, operaciones_backtest.csv)
```

## Principios
- La **misma lógica** de estrategia y riesgo se usa en vivo y en el backtest, para que los
  resultados sean comparables.
- La configuración está separada del código: no hace falta tocar Python para cambiar parámetros.
- Los secretos solo viven en `.env`.

## Interfaz de Zentora (`web/`)
Servicio aparte en Next.js (DEC-045). `web/app/grafico.tsx` es el gráfico; `web/next.config.mjs` reenvía
`/api` a la API de Python (`src/zentora/servidor.py`). No accede a nada más.
