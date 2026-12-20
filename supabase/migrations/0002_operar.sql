-- Persistencia del automático en cuentas de práctica (DEC-063, docs/16-despliegue-practica.md).
--
-- Todo cerrado: RLS sin políticas y sin permisos para anon ni authenticated. Solo entra Nexa con la
-- clave de servicio.

create table if not exists public.operar_registro (
    id bigint generated always as identity primary key,
    candidata text not null,
    momento timestamptz not null,
    tipo text not null,
    datos jsonb not null default '{}'::jsonb
);
create index if not exists operar_registro_candidata_momento on public.operar_registro (candidata, momento);

-- Estado del día y marca de parada.
create table if not exists public.operar_estado (
    clave text primary key,
    valor jsonb not null
);

create table if not exists public.operar_informes (
    id bigint generated always as identity primary key,
    momento timestamptz not null,
    texto text not null
);

-- Turno: una sola fila, para que nunca operen dos Nexa a la vez.
create table if not exists public.operar_cerrojo (
    id int primary key default 1 check (id = 1),
    dueno text not null,
    vence timestamptz not null
);

alter table public.operar_registro enable row level security;
alter table public.operar_estado enable row level security;
alter table public.operar_informes enable row level security;
alter table public.operar_cerrojo enable row level security;

revoke all on public.operar_registro, public.operar_estado, public.operar_informes, public.operar_cerrojo
    from anon, authenticated;
grant select, insert, update, delete
    on public.operar_registro, public.operar_estado, public.operar_informes, public.operar_cerrojo
    to service_role;

-- Toma o renueva el turno de una vez, con el reloj de la base de datos.
create or replace function public.operar_tomar_cerrojo(p_dueno text, p_segundos int)
returns boolean
language plpgsql
security invoker
set search_path = ''
as $$
begin
    insert into public.operar_cerrojo as c (id, dueno, vence)
    values (1, p_dueno, now() + make_interval(secs => p_segundos))
    on conflict (id) do update
        set dueno = excluded.dueno, vence = excluded.vence
        where c.dueno = excluded.dueno or c.vence < now();
    return found;
end;
$$;

revoke all on function public.operar_tomar_cerrojo(text, int) from public, anon, authenticated;
grant execute on function public.operar_tomar_cerrojo(text, int) to service_role;
