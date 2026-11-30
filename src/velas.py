"""Velas: tipo de dato, lectura y escritura en CSV y cambio de temporalidad."""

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


def tramos_pendientes(
    guardadas: list[Vela], granularidad: int, desde: int, ahora: int
) -> list[tuple[int, int, bool]]:
    """Tramos (inicio, fin, se_puede_guardar_a_medias) que faltan por descargar.

    La descarga va hacia atrás, así que solo los tramos antiguos se pueden guardar a medias
    sin dejar huecos en el medio.
    """
    if not guardadas:
        return [(desde, ahora, True)]
    tramos = []
    primera, ultima = guardadas[0].epoch, guardadas[-1].epoch
    if primera > desde + granularidad:
        tramos.append((desde, primera - 1 + granularidad, True))
    if ultima + 2 * granularidad <= ahora:
        tramos.append((max(desde, ultima + granularidad), ahora, False))
    return tramos


def unir(guardadas: list[Vela], nuevas: list[Vela], desde: int) -> list[Vela]:
    """Une ambas listas sin duplicados y descarta lo anterior a `desde`."""
    por_epoch = {v.epoch: v for v in [*guardadas, *nuevas]}
    return [por_epoch[epoch] for epoch in sorted(por_epoch) if epoch >= desde]


def agrupar(velas: list[Vela], granularidad: int, base: int = 60) -> list[Vela]:
    """Construye velas mayores. La última solo se incluye si su periodo ya terminó."""
    if not velas:
        return []
    grupos: list[list] = []
    for v in velas:
        inicio = v.epoch - v.epoch % granularidad
        if grupos and grupos[-1][0] == inicio:
            grupo = grupos[-1]
            grupo[2] = max(grupo[2], v.high)
            grupo[3] = min(grupo[3], v.low)
            grupo[4] = v.close
        else:
            grupos.append([inicio, v.open, v.high, v.low, v.close])
    if grupos[-1][0] + granularidad > velas[-1].epoch + base:
        grupos.pop()
    return [Vela(*grupo) for grupo in grupos]
