-- Conversaciones con Nexa: cada pregunta sabe a cuál pertenece y se puede reaccionar a los mensajes (DEC-072).
-- Lo anterior a esta migración queda con una conversación por fila; la app lo agrupa por mercado y día.

alter table public.chats add column if not exists conversacion uuid;
alter table public.chats add column if not exists reaccion_pregunta text not null default '' check (length(reaccion_pregunta) <= 8);
alter table public.chats add column if not exists reaccion_respuesta text not null default '' check (length(reaccion_respuesta) <= 8);

-- De una pregunta guardada solo se cambian las reacciones; las reglas por fila de 0003 la limitan a su dueño.
grant update (reaccion_pregunta, reaccion_respuesta) on public.chats to authenticated;
