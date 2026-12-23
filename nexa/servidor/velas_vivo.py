"""Velas recientes de Deriv para el gráfico, con la vela en formación y una caché corta."""

import asyncio
import json
import threading
import time
from collections import defaultdict, deque
from collections.abc import Callable, Iterable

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
CADUCIDAD_PRECIO = 60.0  # La lista de mercados: con 12, son como mucho 12 peticiones por minuto.
VENTANA, POR_VENTANA = 60.0, 30  # El límite de Deriv: 30 peticiones por minuto, seguidas o repartidas.
RESERVA = 10  # Huecos de la ventana que la lista de precios deja siempre libres para el gráfico y el chat.
FALLOS = (ErrorDeriv, OSError, TimeoutError, websockets.WebSocketException, ValueError, KeyError)


def consultar_varias(mensajes: list[dict]) -> list[dict]:
    """Varias peticiones a la vez por una sola conexión (abrirla cuesta casi un segundo), en el orden pedido."""

    async def pedir() -> list[dict]:
        async with websockets.connect(URL_PUBLICA, max_size=None, open_timeout=10) as ws:
            for numero, mensaje in enumerate(mensajes, 1):
                await ws.send(json.dumps({**mensaje, "req_id": numero}))
            respuestas = [json.loads(await asyncio.wait_for(ws.recv(), timeout=15)) for _ in mensajes]
        return sorted(respuestas, key=lambda r: r.get("req_id", 0))

    return asyncio.run(pedir())


def consultar(mensaje: dict) -> dict:
    """Una petición a la API pública (sin token, solo lectura) en una conexión propia."""
    return consultar_varias([mensaje])[0]


def en_segundo_plano(tarea: Callable[[], None]) -> None:
    threading.Thread(target=tarea, daemon=True).start()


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
        hora: Callable[[], float] = time.time,
        lanzar: Callable[[Callable[[], None]], None] = en_segundo_plano,
    ):
        self.simbolos = simbolos
        self._pedir, self._reloj, self._dormir, self._hora, self._lanzar = pedir, reloj, dormir, hora, lanzar
        self._pedir_varias = consultar_varias if pedir is consultar else lambda m: [self._pedir(x) for x in m]
        self._cache: dict[tuple[str, str], tuple[float, list[dict]]] = {}
        self._precios: dict[str, tuple[float, dict | None]] = {}
        self._enviadas: deque[float] = deque()  # Cuándo salió cada petición de la última ventana.
        self._turno = threading.Lock()  # Solo para las cuentas: nunca se tiene cogido mientras se espera a Deriv.
        self._cerrojos: defaultdict[tuple[str, str], threading.Lock] = defaultdict(threading.Lock)
        self._renovando = False

    def ultimas(self, mercado: str, temporalidad: str, edad: float = CADUCIDAD) -> list[dict]:
        """Las velas, con la que está en formación. `edad`: segundos que puede tener lo guardado."""
        clave = self._clave(mercado, temporalidad)
        with self._cerrojo(clave):  # Dos que piden lo mismo comparten la petición.
            guardada = self._cache.get(clave)
            if guardada and self._reloj() - guardada[0] < edad:
                return guardada[1]
            respuesta = self._a_deriv([self._mensaje(mercado, temporalidad, CANTIDAD)])[0]
            return self._guardar(clave, self._velas(mercado, respuesta))

    def al_dia(self, mercado: str, temporalidad: str) -> list[dict]:
        """Las velas para el análisis, que solo mira las cerradas: valen hasta que cierre la que se estaba formando."""
        clave = self._clave(mercado, temporalidad)
        if self._sin_cierre_nuevo(clave):
            return self._cache[clave][1]
        return self.ultimas(mercado, temporalidad)

    def preparar(self, mercado: str, temporalidades: Iterable[str], actual: str | None = None) -> None:
        """Pide de una vez lo que falte, para no abrir una conexión por temporalidad.

        De `actual` se quiere además el precio de ahora: vale lo que tenga menos de 10 s.
        """
        faltan = []
        for temporalidad in dict.fromkeys(temporalidades):
            clave = self._clave(mercado, temporalidad)
            if temporalidad == actual:
                guardada = self._cache.get(clave)
                sirve = guardada is not None and self._reloj() - guardada[0] < 10
            else:
                sirve = self._sin_cierre_nuevo(clave)
            if not sirve:
                faltan.append(temporalidad)
        if not faltan:
            return
        respuestas = self._a_deriv([self._mensaje(mercado, t, CANTIDAD) for t in faltan])
        for temporalidad, respuesta in zip(faltan, respuestas, strict=True):
            self._guardar((mercado, temporalidad), self._velas(mercado, respuesta))

    def precios(self, pedidos: Iterable[str] | None = None) -> list[dict]:
        """El último precio y el cierre del día anterior de cada mercado, sin esperar a Deriv.

        Solo se piden y se entregan los de `pedidos` (todos si no se dice): con 57 mercados no caben en el límite.

        Contesta con lo que tiene y renueva por detrás lo caducado, todo junto. `pendiente`: todavía no se ha pedido.
        """
        mirados = list(self.simbolos) if pedidos is None else [m for m in dict.fromkeys(pedidos) if m in self.simbolos]
        lote: list[str] = []
        with self._turno:
            ahora = self._reloj()
            self._olvidar(ahora)
            if not self._renovando:
                caducados = [
                    m for m in mirados
                    if m not in self._precios or ahora - self._precios[m][0] >= CADUCIDAD_PRECIO
                ]
                caducados.sort(key=lambda m: self._precios.get(m, (float("-inf"),))[0])
                lote = caducados[: max(0, POR_VENTANA - RESERVA - len(self._enviadas))]
                self._renovando = bool(lote)
        if lote:
            self._lanzar(lambda: self._renovar(lote))
        return [
            {
                "mercado": m,
                **(self._precios.get(m, (0, None))[1] or {"precio": None, "anterior": None}),
                "pendiente": m not in self._precios,
            }
            for m in mirados
        ]

    def _renovar(self, lote: list[str]) -> None:
        respuestas: list[dict] = []
        try:
            respuestas = self._a_deriv([self._mensaje(m, "1D", 2) for m in lote])
        except FALLOS:
            pass  # Se reintenta cuando caduque.
        finally:
            for i, mercado in enumerate(lote):
                dato = self._precios.get(mercado, (0, None))[1]  # Si falla, se queda el que había.
                try:
                    dias = self._velas(mercado, respuestas[i])
                    if len(dias) == 2:
                        dato = {"precio": dias[1]["close"], "anterior": dias[0]["close"]}
                except (IndexError, *FALLOS):
                    pass
                self._precios[mercado] = (self._reloj(), dato)
            self._renovando = False

    def _clave(self, mercado: str, temporalidad: str) -> tuple[str, str]:
        if mercado not in self.simbolos or temporalidad not in TEMPORALIDADES:
            raise ValueError("Mercado o temporalidad desconocidos.")
        return mercado, temporalidad

    def _cerrojo(self, clave: tuple[str, str]) -> threading.Lock:
        with self._turno:
            return self._cerrojos[clave]

    def _sin_cierre_nuevo(self, clave: tuple[str, str]) -> bool:
        guardada = self._cache.get(clave)
        return bool(guardada and guardada[1]) and self._hora() < guardada[1][-1]["time"] + TEMPORALIDADES[clave[1]]

    def _guardar(self, clave: tuple[str, str], velas: list[dict]) -> list[dict]:
        self._cache[clave] = (self._reloj(), velas)
        return velas

    def _mensaje(self, mercado: str, temporalidad: str, cantidad: int) -> dict:
        return {
            "ticks_history": self.simbolos[mercado],
            "style": "candles",
            "granularity": TEMPORALIDADES[temporalidad],
            "end": "latest",
            "count": cantidad,
        }

    def _olvidar(self, ahora: float) -> None:
        while self._enviadas and ahora - self._enviadas[0] >= VENTANA:
            self._enviadas.popleft()

    def _a_deriv(self, mensajes: list[dict]) -> list[dict]:
        """Envía respetando el límite: si no caben en la ventana, espera a que salgan las más antiguas."""
        while True:
            with self._turno:
                ahora = self._reloj()
                self._olvidar(ahora)
                sobran = len(self._enviadas) + len(mensajes) - POR_VENTANA
                if sobran <= 0:
                    self._enviadas.extend([ahora] * len(mensajes))
                    break
                espera = self._enviadas[sobran - 1] + VENTANA - ahora
            self._dormir(espera)
        return [self._pedir(mensajes[0])] if len(mensajes) == 1 else self._pedir_varias(mensajes)

    @staticmethod
    def _velas(mercado: str, respuesta: dict) -> list[dict]:
        if "error" in respuesta:
            raise ErrorDeriv(f"{mercado}: {respuesta['error'].get('message')}")
        return [
            {"time": int(v["epoch"]), **{c: float(v[c]) for c in ("open", "high", "low", "close")}}
            for v in respuesta.get("candles", [])
        ]
