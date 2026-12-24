-- Editar la cuenta desde «Mi perfil»: la foto y el usuario con el que se entra (docs/18-cuenta-y-perfil.md).

create table if not exists public.perfiles (
    usuario uuid primary key default auth.uid() references auth.users (id) on delete cascade,
    foto text not null check (length(foto) <= 30000 and foto like 'data:image/jpeg;base64,%')
);

alter table public.perfiles enable row level security;

drop policy if exists "perfiles: cada quien el suyo" on public.perfiles;
create policy "perfiles: cada quien el suyo" on public.perfiles
    for all to authenticated using (usuario = auth.uid()) with check (usuario = auth.uid());

revoke all on public.perfiles from anon, authenticated;
grant select, insert, update, delete on public.perfiles to authenticated;

-- El usuario de entrada es un correo interno (<usuario>@usuarios.zentora) que la API pública no deja cambiar sin
-- mandar un correo a esa dirección, que no existe. Esta función lo cambia, y solo el de quien la llama.
create or replace function public.cambiar_usuario(nuevo text) returns void
language plpgsql security definer set search_path = '' as $$
declare
    yo uuid := auth.uid();
    correo text := nuevo || '@usuarios.zentora';
begin
    if yo is null then
        raise exception 'sin sesión' using errcode = '42501';
    end if;
    if nuevo is null or nuevo !~ '^[a-z0-9._-]{3,30}$' then
        raise exception 'usuario no válido' using errcode = '22023';
    end if;
    if exists (select 1 from auth.users where email = correo and id <> yo) then
        raise exception 'usuario cogido' using errcode = '23505';
    end if;
    update auth.users
        set email = correo,
            raw_user_meta_data = coalesce(raw_user_meta_data, '{}'::jsonb) || jsonb_build_object('usuario', nuevo)
        where id = yo;
    update auth.identities
        set identity_data = identity_data || jsonb_build_object('email', correo)
        where user_id = yo and provider = 'email';
end $$;

revoke all on function public.cambiar_usuario(text) from public, anon;
grant execute on function public.cambiar_usuario(text) to authenticated;
