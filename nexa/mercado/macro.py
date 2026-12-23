"""Calendario macro de EE. UU. (E8.9): decisiones de la Fed, IPC y empleo, con su hora en UTC."""

import csv
from bisect import bisect_left, bisect_right
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import NamedTuple

CALENDARIO = Path(__file__).with_name("calendario_macro.csv")
TIPOS = ("fomc", "ipc", "empleo")


class Evento(NamedTuple):
    epoch: int  # Publicación, en segundos UTC.
    tipo: str  # fomc, ipc o empleo.


def _domingo(anio: int, mes: int, n: int) -> date:
    """El n-ésimo domingo del mes."""
    primero = date(anio, mes, 1)
    return primero + timedelta(days=(6 - primero.weekday()) % 7 + 7 * (n - 1))


def a_utc(fecha: str, hora: str) -> int:
    """Hora de Nueva York a UTC: horario de verano del segundo domingo de marzo al primero de noviembre."""
    dia = date.fromisoformat(fecha)
    horas, minutos = (int(x) for x in hora.split(":"))
    verano = _domingo(dia.year, 3, 2) <= dia < _domingo(dia.year, 11, 1)
    local = datetime(dia.year, dia.month, dia.day, horas, minutos, tzinfo=UTC)
    return int((local + timedelta(hours=4 if verano else 5)).timestamp())


def cargar(archivo: Path = CALENDARIO) -> list[Evento]:
    with archivo.open(newline="", encoding="utf-8") as entrada:
        eventos = [Evento(a_utc(f["fecha"], f["hora_nueva_york"]), f["evento"]) for f in csv.DictReader(entrada)]
    if any(e.tipo not in TIPOS for e in eventos):
        raise ValueError("Tipo de evento desconocido en el calendario macro.")
    return sorted(eventos)


NOMBRES = {"fomc": "Tipos de la Fed", "ipc": "Inflación de EE. UU.", "empleo": "Empleo de EE. UU."}
RECIENTE = 3600  # Un dato recién publicado aún mueve el precio: sigue en la lista una hora.


def proximos(eventos: list[Evento], ahora: float, dias: int = 7) -> list[dict]:
    """Los eventos de los próximos `dias`; si no hay ninguno, el siguiente, para saber cuánto falta."""
    futuros = [e for e in eventos if e.epoch >= ahora - RECIENTE]
    cercanos = [e for e in futuros if e.epoch <= ahora + dias * 86_400] or futuros[:1]
    return [{"tipo": e.tipo, "nombre": NOMBRES[e.tipo], "hora": e.epoch} for e in cercanos]


class Calendario:
    """Horas hasta el próximo evento y desde el último, en cualquier momento."""

    def __init__(self, eventos: list[Evento]):
        self._epochs = [e.epoch for e in eventos]

    def horas_hasta(self, momento: int) -> float | None:
        """Horas hasta el próximo evento estrictamente posterior; None si no hay."""
        i = bisect_right(self._epochs, momento)
        return (self._epochs[i] - momento) / 3600 if i < len(self._epochs) else None

    def horas_desde(self, momento: int) -> float | None:
        """Horas desde el último evento ya publicado (incluido el de este mismo instante)."""
        i = bisect_right(self._epochs, momento) - 1
        return (momento - self._epochs[i]) / 3600 if i >= 0 else None

    def hay_entre(self, desde: int, hasta: int) -> bool:
        return bisect_left(self._epochs, desde) < bisect_left(self._epochs, hasta)
