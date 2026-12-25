# 6. Arquitectura

## Estructura de carpetas
El bloque siguiente lo genera `python scripts/contexto.py actualizar`. No lo edites a mano:
la descripción de cada módulo sale de la primera línea de su docstring.

<!-- mapa:inicio -->
```
nexa/                             Nexa, el agente de IA de Zentora: mercado, análisis, riesgo, laboratorio y API de la app.
  __main__.py                     Punto de entrada: python -m nexa <orden>.
  nube.py                         Arranque en un servidor (Render): el vigilante en segundo plano y un /salud por HTTP. Solo Binance Demo.
  analisis/                       Análisis del precio: estructura, tendencia, liquidez y señales.
    dibujos.py                    Lo que Zentora dibuja sobre el gráfico: tendencia, zonas de liquidez y barridas, como datos (E7.3).
    estructura.py                 Puntos de giro, tendencia, rango típico.
    filtros.py                    Filtros de descarte de Miguel (E1.6): cada uno se puede activar o no.
    liquidez.py                   Zonas de liquidez y barridas (manipulación), en sentido de compra.
    medidas.py                    Medidas matemáticas de dirección, fuerza y limpieza de un tramo de velas.
    planes.py                     Planes de entrada a partir de las zonas, del más prudente al más agresivo. Son alternativas, no predicciones.
    senales.py                    Señales de entrada: directa, tras pullback o anticipada, con stop y take profit.
  chat/                           El chat de Nexa: conexión con el modelo de lenguaje, contexto que se le envía y respuesta validada (E7.4).
    cifras.py                     Los precios que un texto puede estar nombrando.
    contexto.py                   Lo que Nexa le cuenta al modelo: reglas fijas y números ya calculados por el programa (E7.4, E7.3-d).
    cupo.py                       Cupo gratuito de cada proveedor del chat: por minuto, por día y pausa tras un 429 (E7.4-e, DEC-067).
    guardadas.py                  Respuestas recientes del chat: repetir una pregunta en la misma vela contesta al instante y sin gastar cupo.
    modelo.py                     Conexión con el modelo de lenguaje del chat: tres proveedores gratuitos, en orden y con cupo propio (DEC-067).
    peticion.py                   Lo que el navegador puede pedirle al chat, con límites de tamaño. Todo lo demás se rechaza (E7.4).
    respuesta.py                  Lo que contesta el modelo, validado: pasos con texto y dibujos que citan niveles que Nexa calculó (E7.4, E7.3-d).
  cuenta/                         Acceso con Supabase, registro de chats y operaciones de cada trader y su perfil (E7.8 y E12.1, DEC-072).
    conversaciones.py             El historial del chat: agrupa las preguntas guardadas en conversaciones (E12.1).
    foto.py                       La foto de perfil: un JPEG pequeño que la app ya manda recortado, guardado en la tabla `perfiles`.
    lista.py                      Lista de espera: valida la solicitud, frena a los bots y la inserta en `solicitudes` con la clave pública.
    perfil.py                     El perfil del trader: cuentas sencillas sobre lo que ha guardado y preguntado. Describe, no predice (E12.1).
    recordadas.py                 Las sesiones que se pidió recordar, en un archivo fuera del proyecto para que sigan tras reiniciar la API.
    registro.py                   Lo que se guarda de cada persona: sus preguntas al chat y las operaciones que decide apuntar (E12.1).
    sesiones.py                   Las sesiones abiertas: al navegador solo va un identificador, nunca los tokens de Supabase.
    supabase.py                   La API de Supabase con la clave pública y el token de cada persona: nunca con la clave de servicio (DEC-072).
  laboratorio/                    Laboratorio: backtest, calibración y medidas de ventaja.
    azar.py                       Referencia al azar: las mismas operaciones, con la misma frecuencia, stop, objetivo y costes.
    btc.py                        Medición base en BTC (E8.3): esperanza sin reglas y si la liquidez y la estructura cambian el movimiento.
    btc_datos.py                  Datos que no son precio en BTC (E8.10): ¿cambian el movimiento de 1H el funding, el interés abierto, los ratios y la macro?
    btc_entradas.py               Las entradas de Miguel en BTC (E8.4-b): anticipada y pullback en 1H y 4H, contra el azar.
    btc_ia.py                     LightGBM con precio, liquidez, datos de Binance y calendario macro en BTC (E8.11): walk-forward contra el azar.
    btc_miedo.py                  Miedo y codicia como señal de entrada en BTC (E8.15): una regla, contra el azar en días parecidos.
    btc_publico.py                La señal del público en 4H (E8.12): comprar cuando la mayoría está muy corta, contra el azar.
    btc_reglas.py                 Reglas de liquidez en BTC en 1H y 4H (E8.4): walk-forward en R, contra el azar y con el criterio de DEC-039.
    btc_reserva.py                Evaluación de la señal del público en la reserva de BTC (E8.14): una sola vez y con permiso de Miguel.
    btc_tendencia.py              Control de tendencia de la señal del público (E8.13): frente a compras al azar tras subidas de 24 h.
    costes_binance.py             Costes de una operación en futuros de Binance (E8.2): comisión, deslizamiento y funding, en R.
    estadistica.py                Límite inferior de la media de R por bootstrap de días, para juzgar resultados de operaciones.
    financiacion.py               Cobrar la financiación (E10.1): contado comprado y perpetuo vendido por la misma cantidad.
    graficos.py                   Página HTML con el gráfico de velas de cada operación de ejemplo.
    informe.py                    Compara las variantes, controla contra el azar y escribe el informe.
    multiactivo.py                Seguimiento de tendencia en varios mercados (E9.1): regla publicada, con costes y contra signos al azar.
    simulador.py                  Simula las operaciones de una lista de señales y calcula sus métricas.
    temporalidades.py             Compara la tendencia de un activo en 1D, 4H, 1H, 30m, 15m y 1m, un activo cada vez.
    tramos.py                     Tramos de fechas del backtest: entrenamiento, validación y reserva final (DEC-026).
  mercado/                        Datos de mercado: descargas (Deriv, Binance, cierres diarios, calendario) y velas.
    binance.py                    Datos públicos de futuros de Binance (data.binance.vision): velas y funding, sin cuenta ni claves.
    binance_financiacion.py       Velas de 8 h de contado y perpetuo, y financiación de Binance, para E10.1: solo los meses pedidos.
    binance_metricas.py           Métricas de 5m de futuros de Binance (E8.8): interés abierto, ratios de largos y cortos y volumen comprador.
    deriv.py                      Descarga de velas por la API pública de Deriv (sin token, solo lectura).
    diarios.py                    Cierres diarios de varios mercados (E9.1): Binance, Yahoo Finance y Reserva Federal, sin cuenta ni claves.
    macro.py                      Calendario macro de EE. UU. (E8.9): decisiones de la Fed, IPC y empleo, con su hora en UTC.
    miedo.py                      Índice de miedo y codicia cripto de alternative.me (E8.15): un valor diario de 0 a 100.
    noticias.py                   Titulares recientes por mercado, de canales RSS públicos, con su fuente y su enlace (fundamental, fase 2).
    velas.py                      Velas: tipo de dato, lectura y escritura en CSV y cambio de temporalidad.
  operar/                         Nexa en automático en cuentas de práctica (etapa 11, DEC-062; docs/15-automatico.md).
    almacen.py                    Dónde guarda Nexa su registro, su estado, la parada, los informes y el turno: archivos locales o Supabase.
    binance.py                    Testnet de Binance, contado y futuros USDⓈ-M, por su API REST oficial y firmada.
    botones.py                    Botones de parada y reanudación: marcan el almacén y la copia local, y cierran las cuentas de práctica.
    bucle.py                      Un ciclo automático: leer las cuentas, pedir a la candidata lo que quiere, pasar los límites y enviar.
    candidatas.py                 Qué posiciones quiere cada candidata (ninguna está aprobada).
    cuentas.py                    Abre las cuentas de práctica configuradas, después de comprobar que ninguna es real.
    ibkr.py                       Cuenta de papel de IBKR por IB Gateway o TWS en este equipo, con ib_async.
    limites.py                    Límites de DEC-061 aplicados a cada orden antes de enviarla.
    ordenes.py                    Lo común a las órdenes de cualquier cuenta de práctica.
    parada.py                     Botón de parada: deja una marca, cancela las órdenes y cierra las posiciones de las cuentas de práctica.
    proceso.py                    El proceso que corre el bucle y el vigilante que lo reinicia si se cae, avisando al celular (ntfy).
    registro.py                   Registro de lo que hace Nexa en automático, un archivo por candidata (datos/operar/registro/).
    seguridad.py                  Bloqueo de cuentas reales: Nexa se niega a arrancar ante una dirección o una cuenta que no sea de práctica.
  riesgo/                         Reglas de riesgo y control de cuenta demo.
    ficha.py                      Ficha de riesgo de una operación que propone el usuario: cuánto arriesga y cuánto le cuesta.
    reglas.py                     Límites de riesgo de docs/03: cuánto arriesgar y si una señal se puede operar.
  servidor/                       API local con la que la app Zentora habla con Nexa.
    api.py                        API local de Nexa: entrega velas, dibujos, fichas de riesgo y respuestas del chat a la app (zentora/), solo aquí.
    conexion_deriv.py             Una sola conexión con la API pública de Deriv, en un hilo propio y compartida por toda la API de Nexa.
    cuenta_api.py                 Las rutas de cuenta de la API: iniciar sesión, guardar operaciones y ver el perfil (DEC-072).
    cupos.py                      Cupos por minuto de las peticiones a Deriv (https://developers.deriv.com/docs/limits/).
    velas_vivo.py                 Velas recientes de Deriv para el gráfico, con la vela en formación y una caché corta.
scripts/
  alta_usuario.py                 Da de alta en Supabase a una persona aceptada en Zentora, con usuario y contraseña al azar.
  contexto.py                     Mantiene al día el contexto del proyecto para los agentes de IA.
  versiones.py                    Valida los mensajes de commit (Conventional Commits) y calcula y etiqueta las versiones.
tests/                            Pruebas del servicio de Python.
  ayudas.py                       Utilidades comunes de las pruebas con velas inventadas.
  conftest.py                     Ninguna prueba puede usar el contador de cupo real del chat.
  analisis/                       Pruebas de analisis.
    test_dibujos.py               Pruebas de los dibujos automáticos, con velas inventadas.
    test_estructura.py            Pruebas de la tendencia y el reflejo de precios.
    test_filtros.py               Pruebas de los filtros de descarte.
    test_liquidez.py              Pruebas de las zonas de liquidez y las barridas.
    test_medidas.py               Pruebas de las medidas de tendencia.
    test_planes.py                Pruebas de los planes de entrada: dónde quedan, cuándo no se propone nada y la tendencia.
    test_senales.py               Pruebas de las señales: no pueden usar información posterior.
  chat/
    test_api.py                   Pruebas de POST /api/chat: seguridad, contexto que se envía, dibujos validados y errores. Sin gastar cupo.
    test_cupo.py                  Pruebas del cupo por proveedor: minuto, día según su zona horaria, ventana de 24 h y pausa.
    test_guardadas.py             Pruebas de la caché de respuestas del chat.
    test_modelo.py                Pruebas del chat con sus tres proveedores: todo simulado, sin gastar cupo ni red.
    test_respuesta.py             Pruebas de la validación de lo que contesta el modelo: solo cuenta lo que Nexa calculó.
  cuenta/
    falso.py                      Un Supabase de mentira, en memoria, con las reglas por fila: cada token solo ve lo de su usuario.
    test_api_cuenta.py            Pruebas de las rutas de cuenta: sesión por cookie, guardar chats y operaciones y aislamiento entre personas.
    test_cambios.py               Pruebas de «Tu cuenta»: nombre, usuario, contraseña y foto, con un Supabase de mentira.
    test_conversaciones.py        Pruebas del historial: agrupar, borrar, reaccionar y que cada quien solo toque lo suyo.
    test_cuenta.py                Pruebas del acceso, del registro y del perfil, con un Supabase de mentira.
    test_lista.py                 Pruebas de la lista de espera: éxito, error, correo repetido, campo trampa y límite de envíos.
  laboratorio/                    Pruebas de laboratorio.
    test_azar.py                  Pruebas de la referencia al azar.
    test_btc.py                   Pruebas de la medición base en BTC (E8.3), con velas de 5m inventadas.
    test_btc_datos.py             Pruebas de los datos que no son precio en BTC (E8.10).
    test_btc_entradas.py          Pruebas de las entradas anticipada y pullback en BTC (E8.4-b), con velas inventadas.
    test_btc_ia.py                Pruebas del modelo LightGBM de BTC (E8.11).
    test_btc_miedo.py             Pruebas de miedo y codicia en BTC (E8.15), con datos inventados.
    test_btc_publico.py           Pruebas de la señal del público en 4H (E8.12), con datos inventados.
    test_btc_reglas.py            Pruebas de las reglas de BTC en 1H y 4H (E8.4), con velas inventadas.
    test_btc_reserva.py           Pruebas de la evaluación de la reserva de BTC (E8.14), con datos inventados: nunca se abre la real.
    test_btc_tendencia.py         Pruebas del control de tendencia (E8.13), con datos inventados.
    test_costes_binance.py        Pruebas de los costes de Binance (E8.2), con cuentas a mano.
    test_estadistica.py
    test_financiacion.py          Pruebas del cobro de la financiación (E10.1), con cuentas a mano.
    test_graficos.py              Pruebas de la página de gráficos.
    test_informe.py               Pruebas del informe de backtest de principio a fin, con velas inventadas.
    test_multiactivo.py
    test_simulador.py             Pruebas del simulador de operaciones.
    test_temporalidades.py        Pruebas de la comparación de tendencia entre temporalidades.
    test_tramos.py
  mercado/                        Pruebas de mercado.
    test_binance.py               Pruebas de la descarga de velas y funding de Binance (sin red: un servidor inventado).
    test_binance_financiacion.py  Pruebas de la descarga para E10.1, sin red.
    test_binance_metricas.py      Pruebas de la descarga de métricas de Binance (sin red: un servidor inventado).
    test_datos.py                 Pruebas de la descarga y el guardado de velas.
    test_diarios.py
    test_macro.py                 Pruebas del calendario macro de EE. UU. (E8.9).
    test_miedo.py                 Pruebas de la descarga del índice de miedo y codicia, sin red.
    test_noticias.py              Pruebas de los titulares: qué se acepta de un canal, a qué mercado toca cada uno y la caché. Sin red.
  operar/
    test_almacen.py               Pruebas del almacén en Supabase (simulado), del turno y de los botones.
    test_bucle.py                 Pruebas del bucle automático y del vigilante, con cuentas simuladas.
    test_conexion.py              Pruebas de la conexión y del bloqueo de cuentas reales, sin red.
    test_limites.py               Pruebas de los límites de cada orden y del botón de parada.
    test_nube.py                  Pruebas del arranque en el servidor: /salud, turnos y lo que se despliega.
    test_ordenes.py               Pruebas del envío y la cancelación de órdenes, con cuentas simuladas.
    test_registro.py              Pruebas del registro y del informe semanal.
  proyecto/                       Pruebas de proyecto.
    test_alta_usuario.py          Pruebas del alta de usuarios de Zentora (scripts/alta_usuario.py), sin red.
    test_contexto.py              Pruebas del mecanismo de contexto (scripts/contexto.py).
    test_versiones.py             Pruebas del versionado y de la validación de commits (scripts/versiones.py).
  riesgo/                         Pruebas de riesgo.
    test_ficha.py                 Pruebas de la ficha de riesgo, con casos calculados a mano.
    test_riesgo.py                Pruebas de los límites de riesgo.
  servidor/                       Pruebas de servidor.
    test_conexion.py              Pruebas de la conexión compartida con Deriv, con un WebSocket simulado.
    test_eventos.py               Pruebas de los próximos eventos macro que ven Nexa y la app.
    test_servidor.py              Pruebas del gráfico de Zentora: velas en vivo y servidor local.
```
<!-- mapa:fin -->

Zentora es la app y Nexa su agente de IA (DEC-047). Son dos servicios (DEC-045):

| Carpeta | Qué es |
|---|---|
| `nexa/mercado/` | Datos: descarga de Deriv y velas |
| `nexa/analisis/` | Estructura, tendencia, liquidez y señales |
| `nexa/riesgo/` | Límites de riesgo |
| `nexa/laboratorio/` | Backtest, calibración y medidas de ventaja |
| `nexa/servidor/` | API local con la que habla la app |
| `zentora/src/` | La app Next.js: `app/` (páginas), `componentes/` y `lib/` (comunicación con Nexa) |
| `tests/` | Pruebas, con las mismas subcarpetas de `nexa/` más `proyecto/` |
| `scripts/` | Herramientas del repositorio: contexto, versiones y alta de usuarios |
| `datos/` | Todo lo generado (no se sube a Git): `historico/`, `resultados/`, `revision/` |

`config.yaml`, `requirements.txt`, `.env.example` y `.env` van en la raíz. Los puntos de entrada están en
`nexa/__main__.py` (`python -m nexa <orden>`).

## Flujo del gráfico
```
Navegador → Zentora (Next.js, :3000) → /api → Nexa (nexa/servidor, :8765) → Deriv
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
