# 16. Despliegue de práctica en Render y Supabase (DEC-063)

> Solo Binance Demo. IBKR queda fuera. **No vale para dinero real.**

## Cómo queda
- **Render (plan gratis, Frankfurt):** un servicio web corre `python -m nexa.nube`: un servidor con `/salud` y, detrás, el
  vigilante y el bucle de [Automático](15-automatico.md). Frankfurt porque Binance bloquea las direcciones de EE. UU.
- **Supabase (proyecto `zentora`):** registro de órdenes y costes, estado (parado o activo), informes semanales y el
  turno. Tablas cerradas: solo entra la clave de servicio, desde Nexa.
- **GitHub Actions:** cada 10 minutos llama a `/salud`; si fallan dos intentos seguidos, avisa por ntfy.
- **En tu equipo** sigue valiendo el modo de archivos (`automatico.almacen: archivo`).

`/salud` devuelve solo estado, hora del último ciclo, versión y commit. `python -m nexa.nube comprobar` los compara con
la última etiqueta publicada y avisa si Render se quedó atrás (dirección: `automatico.salud_url` o `NEXA_SALUD_URL`).

## Turno: un solo Nexa a la vez
Sin redirecciones: las claves no salen hacia otro equipo. Antes de operar, y antes de cada orden, Nexa toma o renueva un turno en Supabase que caduca a los 3 minutos. Otra
instancia (un despliegue nuevo, tu equipo en modo Supabase) espera. El modo de archivos **no ve el turno**: antes de
desplegar hay que cerrar el `vigilar` de tu equipo.

Al arrancar, Nexa lee de Supabase el estado del día y de Binance las posiciones y órdenes abiertas. Como las órdenes van
hacia una posición objetivo, un reinicio no las repite. Si Supabase no responde, no abre nada.

## Límites conocidos (aceptados a cambio de coste 0)
- Render gratis se duerme tras 15 minutos sin visitas (tarda cerca de un minuto en volver), puede reiniciar el servicio en
  cualquier momento, borra el disco en cada reinicio y suspende los servicios al pasar de 750 horas al mes.
- Los cron de GitHub se retrasan y a veces se saltan. Si el servicio se duerme, Nexa no opera hasta que lo despierten.
  En un repositorio público GitHub los desactiva tras 60 días sin actividad.
- **Sin IP fija**, así que las claves no se pueden limitar por dirección. Dinero real irá a un VPS, con otro DEC.
- Supabase gratis pausa los proyectos sin uso **(supuesto: la actividad de Nexa basta para evitarlo)**.

## Puesta en marcha
1. En Supabase → SQL Editor, pega y ejecuta `supabase/migrations/0002_operar.sql`.
2. En tu `.env`, añade `NEXA_ALMACEN=supabase`, `SUPABASE_URL` y `SUPABASE_SERVICE_ROLE_KEY`, y ejecuta
   `python -m nexa.nube comprobar`.
3. Cierra el `vigilar` de tu equipo.
4. En Render → New → Blueprint, elige el repositorio y rellena las variables que pide `render.yaml`.
5. En GitHub → Settings → Secrets and variables → Actions: `NEXA_SALUD_URL` (la dirección del servicio más `/salud`) y
   `NTFY_TOPIC`.

El despliegue automático está apagado: para publicar un cambio, «Manual Deploy» en Render.

## Parar
Con `NEXA_ALMACEN=supabase` en tu `.env`, `python -m nexa parar` marca la parada en Supabase (el de Render deja de
abrir), y cancela y cierra todo; `python -m nexa reanudar` la quita.
