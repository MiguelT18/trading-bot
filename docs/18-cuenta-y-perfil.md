# 18. Cuenta, registro y perfil del trader (E7.8 y E12.1)

> DEC-072. Pedido por Miguel el 2026-12-23. Lo marcado **(supuesto)** no está confirmado.

## Qué hace
- **Iniciar sesión** con usuario y contraseña, sin registro público (DEC-034). Las cuentas las crea
  `scripts/alta_usuario.py`.
- **Guarda** cada pregunta al chat con su respuesta y las operaciones que el trader decide apuntar.
- **Perfil:** cuenta lo guardado (mercados, temporalidades, compras y ventas, ganancia prevista por cada 1 arriesgado,
  aciertos y resultado en R). Describe, no predice ni recomienda.

Zentora **no está conectada a ningún bróker**: solo sabe lo que el trader guarda y cómo dice que cerró. El resultado en R
es antes de spread, swap y comisiones.

## Cómo se configura (una vez)
1. En Supabase, proyecto `zentora` → SQL Editor: ejecutar
   [`supabase/migrations/0003_perfil.sql`](../supabase/migrations/0003_perfil.sql).
2. En `.env`, poner `SUPABASE_URL` y `SUPABASE_ANON_KEY` (la clave **pública**: «anon» o «publishable»). Nexa se niega a
   arrancar si es la de servicio.
3. Crear la cuenta: `python scripts/alta_usuario.py <correo> "<nombre>"` (usa `SUPABASE_SERVICE_ROLE_KEY`).
4. Reiniciar `python -m nexa servir`.

Sin las dos variables del paso 2, la app funciona como antes: no pide acceso y no guarda nada. Lo mismo ocurre si la API
en marcha es anterior a las cuentas.

## Seguridad
- La app solo habla con la API de Nexa. Los tokens de Supabase se quedan en la memoria de Python; el navegador recibe una
  cookie `HttpOnly` y `SameSite=Strict` con un identificador al azar. Al reiniciar la API hay que volver a entrar.
- Nexa usa la clave pública y el token de cada persona: las reglas por fila (RLS) solo dejan ver lo propio.
- Tras 5 entradas fallidas en un minuto hay que esperar.
- Con cuentas activas, el chat, las operaciones y el perfil exigen sesión. Las velas y la ficha no.
- No se guarda el saldo ni el riesgo en % del trader.
- Desde «Perfil» se puede borrar una operación o todo lo guardado.

## Por hacer
- Registrar el resultado sin escribirlo a mano (leer el historial de MT5 o IBKR) **(supuesto)**.
- El criterio de la etapa 12 (E12.2) antes de usar estos datos para proponer nada.
