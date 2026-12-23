-- Chats y operaciones de cada trader, para su perfil (DEC-072, docs/18-cuenta-y-perfil.md).
--
-- Cada persona solo ve y cambia lo suyo: Nexa entra con la clave pública y el token de quien inició sesión,
-- y estas reglas por fila lo limitan. La clave de servicio no se usa aquí.

create table if not exists public.chats (
    id uuid primary key default gen_random_uuid(),
    usuario uuid not null default auth.uid() references auth.users (id) on delete cascade,
    momento timestamptz not null default now(),
    mercado text not null check (length(mercado) <= 60),
    temporalidad text not null check (length(temporalidad) <= 10),
    pregunta text not null check (length(pregunta) <= 500),
    respuesta jsonb not null,
    proveedor text not null default '',
    modelo text not null default ''
);
create index if not exists chats_usuario_momento on public.chats (usuario, momento desc);

create table if not exists public.operaciones (
    id uuid primary key default gen_random_uuid(),
    usuario uuid not null default auth.uid() references auth.users (id) on delete cascade,
    creada timestamptz not null default now(),
    mercado text not null check (length(mercado) <= 60),
    temporalidad text not null check (length(temporalidad) <= 10),
    direccion text not null check (direccion in ('compra', 'venta')),
    entrada double precision not null check (entrada > 0),
    stop double precision not null check (stop > 0),
    objetivo double precision check (objetivo > 0),
    lote double precision not null check (lote > 0),
    perdida_usd double precision not null,
    motivo text not null default '' check (length(motivo) <= 500),
    visto jsonb not null default '{}'::jsonb,
    salida double precision check (salida > 0),
    cerrada timestamptz,
    resultado_r double precision
);
create index if not exists operaciones_usuario_creada on public.operaciones (usuario, creada desc);

alter table public.chats enable row level security;
alter table public.operaciones enable row level security;

drop policy if exists "chats: cada quien los suyos" on public.chats;
create policy "chats: cada quien los suyos" on public.chats
    for all to authenticated using (usuario = auth.uid()) with check (usuario = auth.uid());

drop policy if exists "operaciones: cada quien las suyas" on public.operaciones;
create policy "operaciones: cada quien las suyas" on public.operaciones
    for all to authenticated using (usuario = auth.uid()) with check (usuario = auth.uid());

revoke all on public.chats, public.operaciones from anon, authenticated;
grant select, insert, delete on public.chats to authenticated;
grant select, insert, delete on public.operaciones to authenticated;
-- De una operación guardada solo se puede anotar el cierre.
grant update (salida, cerrada, resultado_r) on public.operaciones to authenticated;
