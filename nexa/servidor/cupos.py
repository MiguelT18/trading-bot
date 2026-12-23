"""Cupos por minuto de las peticiones a Deriv (https://developers.deriv.com/docs/limits/)."""

from collections import deque

VENTANA = 60.0
# Deriv publica 220 peticiones por minuto, y 30 si la consulta toca datos de hace más de 60 días.
GENERAL, HISTORICO = 180, 30
MARGEN_HISTORIAL = 40 * 86400  # Por prudencia: 1.000 velas de 1H ya cubren casi 60 días con fines de semana.


def cubo_de(mensaje: dict) -> str:
    """En qué cupo cuenta un `ticks_history` pedido por número de velas."""
    cubre = mensaje.get("count", 0) * mensaje.get("granularity", 0)
    return "historico" if cubre > MARGEN_HISTORIAL else "general"


class Cupos:
    """Cuenta lo enviado en el último minuto, por cupo. No es seguro entre hilos: lo protege quien lo usa."""

    def __init__(self):
        self.topes = {"general": GENERAL, "historico": HISTORICO}
        self._enviadas: dict[str, deque[float]] = {cubo: deque() for cubo in self.topes}
        self._frenado = {cubo: float("-inf") for cubo in self.topes}  # Hasta cuándo se va a medio ritmo.

    def libres(self, cubo: str, ahora: float) -> int:
        enviadas = self._enviadas[cubo]
        while enviadas and ahora - enviadas[0] >= VENTANA:
            enviadas.popleft()
        return max(0, self._tope(cubo, ahora) - len(enviadas))

    def apartar(self, cubos: list[str], ahora: float) -> float:
        """Apunta las peticiones y da 0, o los segundos que faltan para que quepan todas."""
        espera = 0.0
        for cubo in set(cubos):
            sobran = cubos.count(cubo) - self.libres(cubo, ahora)
            if sobran > 0:
                enviadas = self._enviadas[cubo]
                sale = enviadas[min(sobran, len(enviadas)) - 1] if enviadas else ahora
                espera = max(espera, sale + VENTANA - ahora)
        if not espera:
            for cubo in cubos:
                self._enviadas[cubo].append(ahora)
        return espera

    def frenar(self, cubo: str, ahora: float) -> None:
        """Deriv ha rechazado por exceso: ese cupo va a medio ritmo durante un minuto."""
        self._frenado[cubo] = ahora + VENTANA

    def _tope(self, cubo: str, ahora: float) -> int:
        return self.topes[cubo] // 2 if ahora < self._frenado[cubo] else self.topes[cubo]
