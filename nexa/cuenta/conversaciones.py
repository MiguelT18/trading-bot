"""El historial del chat: agrupa las preguntas guardadas en conversaciones (E12.1)."""

TITULO_MAXIMO = 80


def _turno(fila: dict) -> dict:
    respuesta = fila.get("respuesta") or {}
    return {
        "id": fila["id"], "momento": fila.get("momento", ""), "temporalidad": fila.get("temporalidad", ""),
        "pregunta": fila.get("pregunta", ""), "cita": respuesta.get("cita", ""), "pasos": respuesta.get("pasos", []),
        "proveedor": fila.get("proveedor", ""), "modelo": fila.get("modelo", ""),
        "reaccion_pregunta": fila.get("reaccion_pregunta") or "",
        "reaccion_respuesta": fila.get("reaccion_respuesta") or "",
    }


def agrupar(filas: list[dict]) -> list[dict]:
    """La más reciente primero; dentro de cada una, en el orden en que se habló."""
    grupos: dict[str, list[dict]] = {}
    for fila in sorted(filas, key=lambda f: f.get("momento", "")):
        # Sin conversación anotada (lo anterior a la migración 0004), las del mismo mercado y día van juntas.
        clave = fila.get("conversacion") or f"{fila.get('mercado')}|{fila.get('momento', '')[:10]}"
        grupos.setdefault(clave, []).append(fila)
    conversaciones = [{
        "id": clave, "mercado": filas[0].get("mercado", ""), "titulo": filas[0].get("pregunta", "")[:TITULO_MAXIMO],
        "momento": filas[-1].get("momento", ""), "turnos": [_turno(f) for f in filas],
    } for clave, filas in grupos.items()]
    return sorted(conversaciones, key=lambda c: c["momento"], reverse=True)
