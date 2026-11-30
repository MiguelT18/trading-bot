"""Velas: tipo de dato y lectura y escritura en CSV."""

import csv
from pathlib import Path
from typing import NamedTuple


class Vela(NamedTuple):
    epoch: int  # Inicio de la vela, en segundos UTC.
    open: float
    high: float
    low: float
    close: float


def ruta_historico(raiz: Path, simbolo: str, granularidad: int) -> Path:
    return raiz / "datos" / "historico" / f"{simbolo}_{granularidad}.csv"


def guardar(archivo: Path, velas: list[Vela]) -> None:
    archivo.parent.mkdir(parents=True, exist_ok=True)
    with archivo.open("w", newline="", encoding="utf-8") as salida:
        escritor = csv.writer(salida)
        escritor.writerow(Vela._fields)
        escritor.writerows(velas)


def cargar(archivo: Path) -> list[Vela]:
    with archivo.open(newline="", encoding="utf-8") as entrada:
        return [
            Vela(int(f["epoch"]), *(float(f[campo]) for campo in Vela._fields[1:]))
            for f in csv.DictReader(entrada)
        ]


def rango_pendiente(guardadas: list[Vela], granularidad: int, desde: int) -> int:
    """Desde cuándo hay que descargar para completar lo ya guardado."""
    # Si lo guardado no llega hasta `desde` (se han pedido más días), se baja todo de nuevo.
    if not guardadas or guardadas[0].epoch > desde + granularidad:
        return desde
    return max(desde, guardadas[-1].epoch + granularidad)


def unir(guardadas: list[Vela], nuevas: list[Vela], desde: int) -> list[Vela]:
    """Une ambas listas sin duplicados y descarta lo anterior a `desde`."""
    por_epoch = {v.epoch: v for v in [*guardadas, *nuevas]}
    return [por_epoch[epoch] for epoch in sorted(por_epoch) if epoch >= desde]
