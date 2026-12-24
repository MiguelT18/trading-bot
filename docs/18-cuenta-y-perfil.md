# 18. Cuenta, registro y perfil del trader (E7.8 y E12.1)

> DEC-072. Pedido por Miguel el 2026-12-23. Lo marcado **(supuesto)** no está confirmado.

## Qué hace
- **Iniciar sesión** con usuario y contraseña, sin registro público (DEC-034). Las cuentas las crea
  `scripts/alta_usuario.py`.
- **Pantalla de acceso:** el formulario y, aparte, cómo conseguir una cuenta (se pide a quien administra Zentora). Enlaza
  los **Términos y condiciones** (`/terminos`, `zentora/src/app/terminos/page.tsx`), que describen lo que la app guarda y
  con quién lo comparte: si eso cambia, se cambian. No los ha revisado un abogado.
- **Guarda** cada pregunta al chat con su respuesta y las operaciones que el trader decide apuntar.
- **Perfil:** cuenta lo guardado (mercados, temporalidades, compras y ventas, ganancia prevista por cada 1 arriesgado,
  aciertos y resultado en R). Describe, no predice ni recomienda.

Zentora **no está conectada a ningún bróker**: solo sabe lo que el trader guarda y cómo dice que cerró. El resultado en R
es antes de spread, swap y comisiones.
- **Página del perfil (DEC-076, `/perfil`):** resultado total y medio en R, porcentaje en ganancia, días en ganancia y en
  pérdida, mejor y peor día, peor caída, ganado por cada 1 perdido, curva acumulada, resultado por día y por mercado,
  calendario del mes, filtro de 30 días, 90 días o todo, y la lista para anotar salidas o borrar. Los dólares son
  **estimados** (R por la pérdida prevista de cada operación) y el día es el del cierre, en la hora del equipo. Las
  cuentas están en `zentora/src/lib/estadisticas.ts`.

## Cómo se configura (una vez)
1. En Supabase, proyecto `zentora` → SQL Editor: ejecutar
   [`supabase/migrations/0003_perfil.sql`](../supabase/migrations/0003_perfil.sql).
2. En `.env`, poner `SUPABASE_URL` y `SUPABASE_ANON_KEY` (la clave **pública**: «anon» o «publishable»). Nexa se niega a
   arrancar si es la de servicio.
3. Crear la cuenta: `python scripts/alta_usuario.py <correo> "<nombre>"` (usa `SUPABASE_SERVICE_ROLE_KEY`).
4. Reiniciar `python -m nexa servir`.

**Sin iniciar sesión no se puede usar Zentora** (petición de Miguel, 2026-12-23): `/app` y `/perfil` llevan a `/auth`
(DEC-082). Si faltan las dos variables del paso 2, o
la API en marcha es anterior a las cuentas, la pantalla de acceso lo dice y no deja entrar; `POST /api/chat` responde 503.

## Tu cuenta
Desde `/perfil` (el nombre, arriba) se cambian la foto, el nombre, el usuario con el que se entra y la contraseña
(DEC-081). Cambiar el usuario o la contraseña pide la contraseña actual, con el mismo freno que al entrar. La contraseña
nueva lleva de 8 a 72 caracteres y al cambiarla se cierran las demás sesiones. Si hubiera otra instalación de Nexa con la
misma cuenta, la suya duraría hasta que caduque su token (una hora **(supuesto)**). La foto se recorta y reduce en el
navegador a un JPEG de 192 px y se guarda en la tabla `perfiles`.

La foto y el usuario necesitan [`0005_cuenta.sql`](../supabase/migrations/0005_cuenta.sql), aplicada el 2026-12-24.
Sin ella se pueden cambiar el nombre y la contraseña; la foto y el usuario avisan de que falta.

No hay confirmación por correo ni forma de recuperar una contraseña olvidada: la pone de nuevo quien administra Zentora.

## Seguridad
- La app solo habla con la API de Nexa. El navegador recibe una cookie `HttpOnly` y `SameSite=Strict` con un
  identificador al azar, nunca los tokens de Supabase.
- **Sin «Recordarme»**, la cookie se borra al cerrar el navegador y al reiniciar la API hay que volver a entrar.
- **Con «Recordarme»** se dura 30 días **(supuesto)**, también tras reiniciar: Nexa guarda el token de renovación (no la
  contraseña) en `%LOCALAPPDATA%\Zentora\sesiones.json`, fuera del repositorio y de OneDrive. Quien pueda leer los
  archivos de tu usuario de Windows podría usarlo: no la marques en un equipo compartido. «Cerrar sesión» lo borra.
- Nexa usa la clave pública y el token de cada persona: las reglas por fila (RLS) solo dejan ver lo propio.
- Tras 5 entradas fallidas de un usuario en un minuto (o 20 entre todos) hay que esperar.
- El chat, las operaciones y el perfil exigen sesión en la API. Las velas y la ficha no la exigen en la API, pero la app
  no las muestra sin entrar.
- No se guarda el saldo ni el riesgo en % del trader.
- Desde «Mi perfil» se puede borrar una operación o todo lo guardado.

## Por hacer
- Registrar el resultado sin escribirlo a mano (leer el historial de MT5 o IBKR) **(supuesto)**.
- El criterio de la etapa 12 (E12.2) antes de usar estos datos para proponer nada.

## Historial del chat
Cada pregunta guardada pertenece a una conversación. La app las lista (`GET /api/chats`), borra preguntas o
conversaciones enteras (`/api/chats/borrar`) y guarda reacciones (`/api/chats/reaccion`), siempre solo lo propio. La
migración `0004_conversaciones.sql` (aplicada el 2026-12-24) añade la conversación y las reacciones; sin ella, el historial agrupa por
mercado y día, se puede borrar y las reacciones no se guardan.
