// Solo atiende a quien pide la app por este equipo: evita que otra web llegue con un nombre que apunte aquí.
import { NextResponse, type NextRequest } from "next/server";

const PERMITIDOS = new Set(["127.0.0.1", "localhost"]);

export function proxy(peticion: NextRequest) {
  const anfitrion = (peticion.headers.get("host") ?? "").split(":")[0];
  if (!PERMITIDOS.has(anfitrion)) {
    return NextResponse.json({ error: "Anfitrión no permitido." }, { status: 403 });
  }
  return NextResponse.next();
}
