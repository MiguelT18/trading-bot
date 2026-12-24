"""Planes de entrada a partir de las zonas, del más prudente al más agresivo. Son alternativas, no predicciones."""

import re
import unicodedata
from statistics import median

VELAS_TIPICAS = 50  # Para medir cuánto se mueve una vela normal.
RELACION_MINIMA = 1.0  # Con menos, se arriesga más de lo que se puede ganar: no se propone.
# Cuánto del saldo se sugiere arriesgar en cada uno, dentro de los límites de DEC-060 y DEC-061.
RIESGO_PCT = {"conservador": 0.5, "prudente": 0.75, "agresivo": 1.0}

_ESPERA = {
    "compra": {
        "conservador": "Espera a que el precio perfore la zona de abajo y una vela de {marco} cierre otra vez por encima. "
                    "Entonces compra.",
        "prudente": "Espera a que el precio baje hasta la entrada y compra ahí.",
        "agresivo": "Compra ahora, al precio actual, sin esperar confirmación.",
    },
    "venta": {
        "conservador": "Espera a que el precio perfore la zona de arriba y una vela de {marco} cierre otra vez por debajo. "
                    "Entonces vende.",
        "prudente": "Espera a que el precio suba hasta la entrada y vende ahí.",
        "agresivo": "Vende ahora, al precio actual, sin esperar confirmación.",
    },
}


# Con qué palabras se pide una entrada. «mi stop» o «mi operación» preguntan por algo ya colocado, no piden una.
_PROPIO = re.compile(r"\b(mi|mis) (stop|objetivo|entrada|operacion|compra|venta|plan)\w*")
_PIDE = re.compile(
    r"\b(entrar\w*|entro|entre|entradas?|comprar\w*|compro|compra|vender\w*|vendo|venta|operar\w*|opero|operativa|"
    r"planes|plan|stop|objetivo)\b|\babrir (una )?(operacion|posicion)|\bque (hago|hacer|haria)",
)


def pide_entrada(pregunta: str) -> bool:
    """Si la pregunta busca dónde o cómo entrar; solo entonces se proponen planes."""
    sin_tildes = unicodedata.normalize("NFKD", pregunta.lower()).encode("ascii", "ignore").decode()
    return bool(_PIDE.search(_PROPIO.sub(" ", sin_tildes)))


def proponer(
    dibujos: list[dict], velas: list[dict], tendencia: list[dict], marco: str, spread: float, decimales: int,
) -> list[dict]:
    """`velas`: las últimas, con la actual al final. Devuelve solo los planes que compensan."""
    if len(velas) < 2:
        return []
    precio = velas[-1]["close"]
    tipica = median(v["high"] - v["low"] for v in velas[-VELAS_TIPICAS - 1 : -1])
    mayor = next((t["direccion"] for t in tendencia if t["temporalidad"] == "1H"), None)
    planes = []
    for direccion, lado, otro, signo in (("compra", "abajo", "arriba", 1), ("venta", "arriba", "abajo", -1)):
        # Las zonas vienen de la más cercana a la más lejana; `signo` refleja los precios para la venta.
        propias = [z for z in dibujos if z["tipo"] == "zona" and z["lado"] == lado
                   and (precio - z["precio"]) * signo > 0]
        metas = [z["precio"] for z in dibujos if z["tipo"] == "zona" and z["lado"] == otro]
        if not propias:
            continue
        nivel = propias[0]["precio"]
        holgura = max(propias[0].get("margen", 0), tipica)
        if holgura <= 0:
            continue
        for perfil, entrada, stop in (
            ("conservador", nivel, nivel - signo * 2 * holgura),
            ("prudente", nivel, nivel - signo * holgura),
            ("agresivo", precio, nivel - signo * holgura),
        ):
            entrada, stop = round(entrada, decimales), round(stop, decimales)
            perdida = (entrada - stop) * signo + spread
            if stop <= 0 or (entrada - stop) * signo <= 0:
                continue
            for meta in metas:
                objetivo = round(meta, decimales)
                ganancia = (objetivo - entrada) * signo - spread
                if ganancia < RELACION_MINIMA * perdida:
                    continue
                a_favor = {"alcista": "compra", "bajista": "venta"}.get(mayor)
                planes.append({
                    "perfil": perfil, "direccion": direccion, "entrada": entrada, "stop": stop, "objetivo": objetivo,
                    "relacion": round(ganancia / perdida, 1),
                    "acierto_minimo_pct": round(100 * perdida / (perdida + ganancia)),
                    "riesgo_pct": RIESGO_PCT[perfil],
                    "tendencia": "sin tendencia clara" if a_favor is None
                                 else "a favor" if a_favor == direccion else "en contra",
                    "espera": _ESPERA[direccion][perfil].format(marco=marco),
                    "anula": f"Descártalo si, antes de entrar, una vela de {marco} cierra más allá del stop o el "
                             "precio llega al objetivo sin ti.",
                })
                break
    orden = list(RIESGO_PCT)
    return sorted(planes, key=lambda p: (orden.index(p["perfil"]), p["direccion"]))
