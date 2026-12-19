"""Velas recientes de Deriv para el gráfico, con la vela en formación y una caché corta."""

import asyncio
import json
import threading
import time
from collections.abc import Callable

import websockets

from zentora.mercado.deriv import URL_PUBLICA, ErrorDeriv

INDICES = ("BOOM300N", "BOOM500", "BOOM1000", "CRASH300N", "CRASH500", "CRASH1000")
TEMPORALIDADES = {
    "1m": 60,
    "5m": 300,
    "15m": 900,
    "30m": 1800,
    "1H": 3600,
    "4H": 14400,
    "1D": 86400,
}
CANTIDAD = 1000
CADUCIDAD = 4.0  # Segundos que vale una respuesta: varias pestañas comparten la petición.
ESPACIADO = 2.0  # Segundos mínimos entre peticiones: como mucho 30 por minuto, el límite de Deriv.


def consultar(mensaje: dict) -> dict:
    """Una petición a la API pública (sin token, solo lectura) en una conexión propia."""

    async def pedir() -> dict:
        async with websockets.connect(URL_PUBLICA, max_size=None, open_timeout=10) as ws:
            await ws.send(json.dumps(mensaje))
            return json.loads(await asyncio.wait_for(ws.recv(), timeout=15))

    return asyncio.run(pedir())


class Velas:
    """Entrega las últimas velas de un índice en el formato que usa el gráfico."""

    def __init__(
        self,
        pedir: Callable[[dict], dict] = consultar,
        reloj: Callable[[], float] = time.monotonic,
        dormir: Callable[[float], None] = time.sleep,
    ):
        self._pedir, self._reloj, self._dormir = pedir, reloj, dormir
        self._cache: dict[tuple[str, str], tuple[float, list[dict]]] = {}
        self._ultima = float("-inf")
        self._turno = threading.Lock()

    def ultimas(self, indice: str, temporalidad: str) -> list[dict]:
        if indice not in INDICES or temporalidad not in TEMPORALIDADES:
            raise ValueError("Índice o temporalidad desconocidos.")
        clave = (indice, temporalidad)
        with self._turno:  # De una en una: así se respeta el ritmo.
            guardada = self._cache.get(clave)
            if guardada and self._reloj() - guardada[0] < CADUCIDAD:
                return guardada[1]
            self._dormir(max(0.0, self._ultima + ESPACIADO - self._reloj()))
            self._ultima = self._reloj()
            respuesta = self._pedir(
                {
                    "ticks_history": indice,
                    "style": "candles",
                    "granularity": TEMPORALIDADES[temporalidad],
                    "end": "latest",
                    "count": CANTIDAD,
                }
            )
            if "error" in respuesta:
                raise ErrorDeriv(f"{indice}: {respuesta['error'].get('message')}")
            velas = [
                {"time": int(v["epoch"]), **{c: float(v[c]) for c in ("open", "high", "low", "close")}}
                for v in respuesta.get("candles", [])
            ]
            self._cache[clave] = (self._reloj(), velas)
            return velas
