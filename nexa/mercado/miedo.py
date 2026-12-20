"""Índice de miedo y codicia cripto de alternative.me (E8.15): un valor diario de 0 a 100."""

import csv
import json
from pathlib import Path
from typing import NamedTuple

from nexa.mercado.binance import Obtener, obtener_http

URL = "https://api.alternative.me/fng/?limit=0&format=json"


class Indice(NamedTuple):
    epoch: int  # 00:00 UTC del día que etiqueta.
    valor: int  # 0 = miedo extremo, 100 = codicia extrema.


def leer(contenido: bytes) -> list[Indice]:
    datos = json.loads(contenido)["data"]
    return sorted({int(d["timestamp"]): Indice(int(d["timestamp"]), int(d["value"])) for d in datos}.values())


def ruta(raiz: Path) -> Path:
    return raiz / "datos" / "historico" / "miedo_codicia.csv"


def guardar(archivo: Path, lista: list[Indice]) -> None:
    archivo.parent.mkdir(parents=True, exist_ok=True)
    with archivo.open("w", newline="", encoding="utf-8") as salida:
        escritor = csv.writer(salida)
        escritor.writerow(Indice._fields)
        escritor.writerows(lista)


def cargar(archivo: Path) -> list[Indice]:
    with archivo.open(newline="", encoding="utf-8") as entrada:
        return [Indice(int(f["epoch"]), int(f["valor"])) for f in csv.DictReader(entrada)]


def descargar(raiz: Path, obtener: Obtener = obtener_http) -> list[Indice]:
    """Baja el histórico entero (una petición) y lo guarda."""
    contenido = obtener(URL)
    if contenido is None:
        raise SystemExit("alternative.me no devolvió el índice.")
    lista = leer(contenido)
    guardar(ruta(raiz), lista)
    return lista
