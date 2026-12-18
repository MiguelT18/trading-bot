-- Acceso privado a Zentora (DEC-034, tareas E7.8 y E7.9 del plan de trabajo).
--
-- Nota: el registro público se desactiva en el panel de Supabase, no aquí:
-- Authentication → Sign In / Providers → desactivar «Allow new users to sign up».
-- Las cuentas solo las crea scripts/alta_usuario.py con la clave de servicio.

-- Solicitudes de acceso: cualquiera puede enviar la suya, solo Miguel las lee y las resuelve.
create table if not exists public.solicitudes (
    id uuid primary key default gen_random_uuid(),
    nombre_completo text not null
        check (length(btrim(nombre_completo)) between 1 and 120),
    correo text not null
        check (length(correo) <= 254 and correo ~* '^[^@\s]+@[^@\s]+\.[^@\s]+$'),
    estado text not null default 'pendiente'
        check (estado in ('pendiente', 'aceptada', 'rechazada')),
    creada timestamptz not null default now(),
    revisada timestamptz
);

comment on table public.solicitudes is
    'Solicitudes de acceso a Zentora. El público solo inserta; se revisan con la clave de servicio.';

-- Una sola solicitud pendiente por correo, sin distinguir mayúsculas.
create unique index if not exists solicitudes_correo_pendiente
    on public.solicitudes (lower(correo))
    where estado = 'pendiente';

-- Seguridad por filas: sin políticas, nadie (salvo la clave de servicio) puede leer ni cambiar nada.
alter table public.solicitudes enable row level security;

-- Los visitantes sin sesión solo pueden crear solicitudes nuevas y pendientes.
create policy "solicitudes: el público solo inserta pendientes"
    on public.solicitudes
    for insert
    to anon
    with check (estado = 'pendiente' and revisada is null);

-- Permisos de tabla acordes: anon solo inserta; authenticated no toca la tabla.
revoke all on public.solicitudes from anon, authenticated;
grant insert (nombre_completo, correo) on public.solicitudes to anon;
