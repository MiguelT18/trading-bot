"""Lo que contesta el modelo, validado: pasos con texto y dibujos que citan niveles que Nexa calculó (E7.4, E7.3-d)."""

import json
import re

from nexa.chat.contexto import ETIQUETAS

TIPOS = ("linea", "flecha", "texto")
MAXIMO_PASOS = 5
MAXIMO_DIBUJOS = 6  # Por paso.
MAXIMO_TEXTO = 600
MAXIMO_ETIQUETA = 30
MAXIMO_SIN_FORMATO = 2000
CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")
VALLA = re.compile(r"^\s*```[a-zA-Z]*\s*|\s*```\s*$")


def _limpio(valor, maximo: int) -> str:
    texto = CONTROL.sub("", valor).strip() if isinstance(valor, str) else ""
    return texto if len(texto) <= maximo else texto[: maximo - 1].rstrip() + "…"


def _objeto(texto: str):
    quitada = VALLA.sub("", texto.strip())
    for candidato in (quitada, quitada[quitada.find("{") : quitada.rfind("}") + 1]):
        try:
            return json.loads(candidato)
        except ValueError:
            continue
    return None


def _dibujo(crudo, citables: dict[str, dict], decimales: int, ultimo: float) -> dict | None:
    """Un dibujo solo existe si cita un nivel calculado: por su id o por un precio que coincide con uno."""
    if not isinstance(crudo, dict) or crudo.get("tipo") not in TIPOS:
        return None
    id_ = crudo.get("nivel")
    nivel = citables.get(id_) if isinstance(id_, str) else None
    precio = crudo.get("precio")
    if nivel is None and isinstance(precio, int | float) and not isinstance(precio, bool):
        por_precio = {round(n["precio"], decimales): k for k, n in reversed(citables.items())}
        id_ = por_precio.get(round(float(precio), decimales))
        nivel = citables.get(id_) if id_ else None
    if nivel is None:
        return None
    etiqueta = _limpio(crudo.get("etiqueta"), MAXIMO_ETIQUETA) or ETIQUETAS[nivel["tipo"]]
    lado = nivel.get("lado") or ("abajo" if nivel["precio"] < ultimo else "arriba")
    return {"tipo": crudo["tipo"], "nivel": id_, "precio": nivel["precio"], "hora": nivel["hora"], "lado": lado,
            "etiqueta": etiqueta}


def interpretar(texto: str, citables: dict[str, dict], decimales: int) -> dict:
    """Pasos válidos si el JSON lo es; si no, solo el texto, sin dibujos."""
    ultimo = citables["precio_actual"]["precio"]
    objeto = _objeto(texto)
    pasos = []
    crudos = objeto.get("pasos") if isinstance(objeto, dict) else None
    for crudo in crudos[:MAXIMO_PASOS] if isinstance(crudos, list) else []:
        escrito = _limpio(crudo.get("texto"), MAXIMO_TEXTO) if isinstance(crudo, dict) else ""
        if not escrito:
            continue
        dibujos = crudo.get("dibujos")
        validos = [_dibujo(d, citables, decimales, ultimo) for d in dibujos[:MAXIMO_DIBUJOS]] if isinstance(
            dibujos, list) else []
        pasos.append({"texto": escrito, "dibujos": [d for d in validos if d]})
    if pasos:
        return {"formato": "json", "pasos": pasos}
    escrito = _limpio(VALLA.sub("", texto), MAXIMO_SIN_FORMATO) or "No pude leer la respuesta del modelo."
    return {"formato": "texto", "pasos": [{"texto": escrito, "dibujos": []}]}
