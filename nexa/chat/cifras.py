"""Los precios que un texto puede estar nombrando."""

import re

CIFRA = re.compile(r"\d+(?:[.,]\d+)*")
MILES = re.compile(r"(?<=\d)[ \u00a0\u2009\u202f](?=\d{3}(?!\d))")  # «45 019,85».


def _lecturas(cifra: str) -> list[float]:
    """Lo que puede valer: «46.920,15», «46920.15» o «150.250», que es un precio en yenes o un millar. Una fecha, nada."""
    posibles = [cifra.replace(".", "").replace(",", ".")]
    if "," not in cifra:
        posibles.append(cifra)
    numeros = []
    for posible in posibles:
        try:
            numeros.append(float(posible))
        except ValueError:
            pass
    return numeros


def nombrados(texto: str, decimales: int) -> set[float]:
    """Los precios que un texto puede estar nombrando."""
    return {round(n, decimales) for cifra in CIFRA.findall(MILES.sub("", texto)) for n in _lecturas(cifra)}
