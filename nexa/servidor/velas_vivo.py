"""Velas recientes de Deriv para el gráfico, con la vela en formación y una caché corta."""

import asyncio
import json
import threading
import time
from collections.abc import Callable

import websockets

from nexa.mercado.deriv import URL_PUBLICA, ErrorDeriv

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
CADUCIDAD_PRECIO = 60.0  # La lista de mercados: con 12, son como mucho 12 peticiones por minuto.
FALLOS = (ErrorDeriv, OSError, TimeoutError, websockets.WebSocketException, ValueError, KeyError)


def consultar(mensaje: dict) -> dict:
    """Una petición a la API pública (sin token, solo lectura) en una conexión propia."""

    async def pedir() -> dict:
        async with websockets.connect(URL_PUBLICA, max_size=None, open_timeout=10) as ws:
            await ws.send(json.dumps(mensaje))
            return json.loads(await asyncio.wait_for(ws.recv(), timeout=15))

    return asyncio.run(pedir())


class Velas:
    """Entrega las últimas velas de un mercado en el formato que usa el gráfico.

    `simbolos`: nombre del mercado → código en la API pública de Deriv.
    """

    def __init__(
        self,
        simbolos: dict[str, str],
        pedir: Callable[[dict], dict] = consultar,
        reloj: Callable[[], float] = time.monotonic,
        dormir: Callable[[float], None] = time.sleep,
    ):
        self.simbolos = simbolos
        self._pedir, self._reloj, self._dormir = pedir, reloj, dormir
        self._cache: dict[tuple[str, str], tuple[float, list[dict]]] = {}
        self._precios: dict[str, tuple[float, dict | None]] = {}
        self._ultima = float("-inf")
        self._turno = threading.Lock()

    def ultimas(self, mercado: str, temporalidad: str) -> list[dict]:
        if mercado not in self.simbolos or temporalidad not in TEMPORALIDADES:
            raise ValueError("Mercado o temporalidad desconocidos.")
        clave = (mercado, temporalidad)
        with self._turno:  # De una en una: así se respeta el ritmo.
            guardada = self._cache.get(clave)
            if guardada and self._reloj() - guardada[0] < CADUCIDAD:
                return guardada[1]
            velas = self._descargar(mercado, TEMPORALIDADES[temporalidad], CANTIDAD)
            self._cache[clave] = (self._reloj(), velas)
            return velas

    def precios(self) -> list[dict]:
        """El último precio y el cierre del día anterior de cada mercado.

        Cada llamada renueva como mucho uno, el que más lo necesita: así la lista se llena poco a poco sin pasar del
        ritmo ni hacer esperar al gráfico. `pendiente` dice que ese mercado todavía no se ha pedido.
        """
        with self._turno:
            ahora = self._reloj()
            caducados = [
                m for m in self.simbolos
                if m not in self._precios or ahora - self._precios[m][0] >= CADUCIDAD_PRECIO
            ]
            if caducados:
                mercado = min(caducados, key=lambda m: self._precios.get(m, (float("-inf"),))[0])
                dato = self._precios.get(mercado, (0, None))[1]  # Si falla, se queda el que había.
                try:
                    dias = self._descargar(mercado, TEMPORALIDADES["1D"], 2)
                    if len(dias) == 2:
                        dato = {"precio": dias[1]["close"], "anterior": dias[0]["close"]}
                except FALLOS:
                    pass  # Se reintenta cuando caduque, para no dejar sin turno a los demás.
                self._precios[mercado] = (self._reloj(), dato)
            return [
                {
                    "mercado": m,
                    **(self._precios.get(m, (0, None))[1] or {"precio": None, "anterior": None}),
                    "pendiente": m not in self._precios,
                }
                for m in self.simbolos
            ]

    def _descargar(self, mercado: str, segundos: int, cantidad: int) -> list[dict]:
        """Una petición a Deriv, respetando el ritmo. Solo se llama con el turno cogido."""
        self._dormir(max(0.0, self._ultima + ESPACIADO - self._reloj()))
        self._ultima = self._reloj()
        respuesta = self._pedir(
            {
                "ticks_history": self.simbolos[mercado],
                "style": "candles",
                "granularity": segundos,
                "end": "latest",
                "count": cantidad,
            }
        )
        if "error" in respuesta:
            raise ErrorDeriv(f"{mercado}: {respuesta['error'].get('message')}")
        return [
            {"time": int(v["epoch"]), **{c: float(v[c]) for c in ("open", "high", "low", "close")}}
            for v in respuesta.get("candles", [])
        ]
