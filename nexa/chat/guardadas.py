"""Respuestas recientes del chat: repetir una pregunta en la misma vela contesta al instante y sin gastar cupo."""

import threading
import time
from collections.abc import Callable

VIGENCIA = 300.0  # Segundos; y nunca más allá de la vela, que va en la clave.
MAXIMAS = 100


class Guardadas:
    """En memoria y por usuario. La clave lleva todo lo que se preguntó, salvo el precio del momento."""

    def __init__(self, reloj: Callable[[], float] = time.monotonic):
        self._reloj = reloj
        self._datos: dict[tuple, tuple[float, dict]] = {}
        self._cerrojo = threading.Lock()

    def leer(self, clave: tuple) -> dict | None:
        with self._cerrojo:
            guardada = self._datos.get(clave)
            if guardada and self._reloj() - guardada[0] < VIGENCIA:
                return guardada[1]
            return None

    def olvidar(self, persona: str) -> None:
        """Tras borrar del historial: repetir la pregunta debe volver a guardarla."""
        with self._cerrojo:
            for clave in [c for c in self._datos if c[0] == persona]:
                del self._datos[clave]

    def poner(self, clave: tuple, respuesta: dict) -> None:
        with self._cerrojo:
            self._datos.pop(clave, None)
            self._datos[clave] = (self._reloj(), respuesta)
            while len(self._datos) > MAXIMAS:
                del self._datos[next(iter(self._datos))]  # La más antigua.
