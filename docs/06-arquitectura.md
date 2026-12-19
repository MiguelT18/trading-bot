# 6. Arquitectura

## Estructura de carpetas
El bloque siguiente lo genera `python scripts/contexto.py actualizar`. No lo edites a mano:
la descripción de cada módulo sale de la primera línea de su docstring.

<!-- mapa:inicio -->
```
api/
  tests/                      Pruebas del servicio de Python.
    ayudas.py                 Utilidades comunes de las pruebas con velas inventadas.
    analisis/                 Pruebas de analisis.
      test_estructura.py      Pruebas de la tendencia y el reflejo de precios.
      test_filtros.py         Pruebas de los filtros de descarte.
      test_liquidez.py        Pruebas de las zonas de liquidez y las barridas.
      test_medidas.py         Pruebas de las medidas de tendencia.
      test_senales.py         Pruebas de las señales: no pueden usar información posterior.
    laboratorio/              Pruebas de laboratorio.
      test_azar.py            Pruebas de la referencia al azar.
      test_calibracion.py     Pruebas de la calibración con las marcas de Miguel.
      test_economia.py        Pruebas de la economía del activo (E1.14).
      test_graficos.py        Pruebas de la página de gráficos.
      test_revision.py        Pruebas de la revisión a ciegas.
      test_simulador.py       Pruebas del simulador de operaciones.
      test_temporalidades.py  Pruebas de la comparación de tendencia entre temporalidades.
      test_tramos.py
      test_ventaja.py         Pruebas del test de ventaja (E1.9).
    mercado/                  Pruebas de mercado.
      test_datos.py           Pruebas de la descarga y el guardado de velas.
    proyecto/                 Pruebas de proyecto.
      test_alta_usuario.py    Pruebas del alta de usuarios de Zentora (scripts/alta_usuario.py), sin red.
      test_contexto.py        Pruebas del mecanismo de contexto (scripts/contexto.py).
      test_versiones.py       Pruebas del versionado y de la validación de commits (scripts/versiones.py).
    riesgo/                   Pruebas de riesgo.
      test_riesgo.py          Pruebas de los límites de riesgo.
    servidor/                 Pruebas de servidor.
      test_servidor.py        Pruebas del gráfico de Zentora: velas en vivo y servidor local.
  zentora/                    Servicio de Python de Zentora: mercado, análisis, riesgo, laboratorio y API del gráfico.
    __main__.py               Punto de entrada: python -m zentora <orden>.
    analisis/                 Análisis del precio: estructura, tendencia, liquidez y señales.
      estructura.py           Puntos de giro, tendencia, rango típico y spikes.
      filtros.py              Filtros de descarte de Miguel (E1.6): cada uno se puede activar o no.
      liquidez.py             Zonas de liquidez y barridas (manipulación), en sentido de compra.
      medidas.py              Medidas matemáticas de dirección, fuerza y limpieza de un tramo de velas.
      senales.py              Señales de entrada: directa, tras pullback o anticipada, con stop y take profit.
    laboratorio/              Laboratorio: backtest, calibración y medidas de ventaja.
      azar.py                 Referencia al azar: las mismas operaciones, con la misma frecuencia, stop, objetivo y costes.
      calibracion.py          Ajusta las medidas de tendencia a lo que Miguel marcó y mide cuánto coinciden.
      economia.py             Economía del activo (E1.14): ¿tiene esperanza positiva comprar a intervalos fijos, sin reglas de velas?
      graficos.py             Página HTML con el gráfico de velas de cada operación de ejemplo.
      informe.py              Compara las variantes, controla contra el azar y escribe el informe.
      revision.py             Revisión a ciegas: Miguel marca la tendencia de momentos al azar de un activo, sin ver el futuro.
      simulador.py            Simula las operaciones de una lista de señales y calcula sus métricas.
      temporalidades.py       Compara la tendencia de un activo en 1D, 4H, 1H, 30m, 15m y 1m, un activo cada vez.
      tramos.py               Tramos de fechas del backtest: entrenamiento, validación y reserva final (DEC-026).
      ventaja.py              Test de ventaja (E1.9): ¿cambia la probabilidad de spike cerca de las zonas, tras una barrida o con el tiempo?
    mercado/                  Datos de mercado: descarga de Deriv y velas.
      deriv.py                Descarga de velas por la API pública de Deriv (sin token, solo lectura).
      velas.py                Velas: tipo de dato, lectura y escritura en CSV y cambio de temporalidad.
    riesgo/                   Reglas de riesgo y control de cuenta demo.
      reglas.py               Límites de riesgo de docs/03: deciden si una señal se puede operar.
    servidor/                 API local que alimenta la interfaz de web/.
      api.py                  API local de Zentora: entrega las velas a la interfaz (web/), solo en este equipo.
      velas_vivo.py           Velas recientes de Deriv para el gráfico, con la vela en formación y una caché corta.
scripts/
  alta_usuario.py             Da de alta en Supabase a una persona aceptada en Zentora, con usuario y contraseña al azar.
  contexto.py                 Mantiene al día el contexto del proyecto para los agentes de IA.
  versiones.py                Valida los mensajes de commit (Conventional Commits) y calcula y etiqueta las versiones.
```
<!-- mapa:fin -->

Dos servicios (DEC-045) y lo que comparten en la raíz (DEC-046):

| Carpeta | Qué es |
|---|---|
| `api/zentora/mercado/` | Datos: descarga de Deriv y velas |
| `api/zentora/analisis/` | Estructura, tendencia, liquidez y señales |
| `api/zentora/riesgo/` | Límites de riesgo |
| `api/zentora/laboratorio/` | Backtest, calibración y medidas de ventaja |
| `api/zentora/servidor/` | API local del gráfico |
| `api/tests/` | Pruebas, con las mismas subcarpetas más `proyecto/` |
| `web/src/` | Interfaz Next.js: `app/` (páginas), `componentes/` y `lib/` (comunicación con la API) |
| `scripts/` | Herramientas del repositorio: contexto, versiones y alta de usuarios |
| `datos/` | Todo lo generado (no se sube a Git): `historico/`, `resultados/`, `revision/` |

`config.yaml`, `.env.example` y `.env` van en la raíz. Los puntos de entrada están en
`api/zentora/__main__.py` (`python -m zentora <orden>`, desde `api/`).

## Flujo del gráfico
```
Navegador → web (Next.js, :3000) → /api → api/zentora/servidor (:8765) → Deriv
```

## Flujo de backtest
```
mercado descarga histórico → datos/historico/*.csv → analisis + riesgo simulados en laboratorio
    → datos/resultados/ (informe.md, variantes.csv, operaciones_backtest.csv)
```

## Principios
- La **misma lógica** de análisis y riesgo sirve al gráfico y al backtest.
- La configuración está separada del código: no hace falta tocar Python para cambiar parámetros.
- Los secretos solo viven en `.env`.
