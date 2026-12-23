"""Una sola conexión con la API pública de Deriv, en un hilo propio y compartida por toda la API de Nexa."""

import asyncio
import itertools
import json
import threading
from collections.abc import Callable

import websockets

from nexa.mercado.deriv import URL_PUBLICA

PING, PLAZO, PAUSA_MAXIMA = 30.0, 15.0, 30.0  # Segundos.
CORTES = (OSError, websockets.WebSocketException)


def sin_respuesta(motivo: str) -> dict:
    """Un fallo propio con la forma de un error de Deriv: cada petición carga solo con el suyo."""
    return {"error": {"code": "SinRespuesta", "message": motivo}}


class Conexion:
    """Peticiones emparejadas por `req_id`. Se abre al usarla y vuelve a abrirse si se corta."""

    def __init__(
        self, url: str = URL_PUBLICA, conectar: Callable = websockets.connect,
        ping: float = PING, plazo: float = PLAZO,
    ):
        self._url, self._conectar, self._ping, self._plazo = url, conectar, ping, plazo
        self._bucle: asyncio.AbstractEventLoop | None = None
        self._arranque = threading.Lock()
        self._numeros = itertools.count(1)
        self._ws = None
        self._pendientes: dict[int, tuple[object, asyncio.Future]] = {}
        self._tareas: set[asyncio.Task] = set()
        self._fallos, self._no_antes, self._ultima = 0, 0.0, 0.0
        # Los precios en vivo: lo que se quiere seguir y, de lo pedido, en qué conexión está y con qué identificador.
        self._quiero: set[str] = set()
        self._en: dict[str, object] = {}
        self._ids: dict[str, str] = {}
        self.al_tick: Callable[[str, int, float], None] = lambda simbolo, hora, precio: None
        self.al_perder: Callable[[str], None] = lambda simbolo: None  # Ese precio ha dejado de llegar.

    def seguir(self, simbolo: str) -> None:
        """Pide el precio en vivo de `simbolo`, sin esperar. Tras un corte se vuelve a pedir solo."""
        self._hilo().call_soon_threadsafe(self._marcar, simbolo)

    def dejar(self, simbolo: str) -> None:
        self._hilo().call_soon_threadsafe(self._quitar, simbolo)

    def activo(self, simbolo: str) -> bool:
        return self._ws is not None and self._en.get(simbolo) is self._ws

    def _marcar(self, simbolo: str) -> None:
        if simbolo not in self._quiero:
            self._quiero.add(simbolo)
            self._lanzar(self._suscribir(simbolo))

    def _quitar(self, simbolo: str) -> None:
        self._quiero.discard(simbolo)
        self._en.pop(simbolo, None)
        if identificador := self._ids.pop(simbolo, None):
            self._lanzar(self._una({"forget": identificador}))

    async def _suscribir(self, simbolo: str) -> None:
        if simbolo in self._en:
            return
        self._en[simbolo] = pendiente = object()
        respuesta = await self._una({"ticks": simbolo, "subscribe": 1})
        identificador = respuesta.get("subscription", {}).get("id")
        if simbolo not in self._quiero:  # Se dejó mientras se pedía.
            if identificador:
                await self._una({"forget": identificador})
        elif identificador:
            self._en[simbolo], self._ids[simbolo] = self._ws, identificador
        elif self._en.get(simbolo) is pendiente:  # Mercado cerrado u otro rechazo: no se insiste.
            self._quiero.discard(simbolo)
            del self._en[simbolo]
            self.al_perder(simbolo)

    async def _recuperar(self) -> None:
        while faltan := self._quiero - self._en.keys():
            try:
                await self._abrir()
            except CORTES:
                await asyncio.sleep(max(1.0, self._no_antes - asyncio.get_running_loop().time()))
                continue
            for simbolo in faltan:
                self._lanzar(self._suscribir(simbolo))
            return

    def pedir_varias(self, mensajes: list[dict]) -> list[dict]:
        """Las respuestas, en el orden pedido. Una que falle trae `error` y no afecta a las demás."""

        async def todas() -> list[dict]:
            return await asyncio.gather(*(self._una(m) for m in mensajes))

        return asyncio.run_coroutine_threadsafe(todas(), self._hilo()).result()

    def cerrar(self) -> None:
        bucle = self._bucle
        if bucle is None:
            return

        async def fin() -> None:
            self._quiero.clear()  # Que el cierre no intente recuperar los precios.
            self._quiero.clear()  # Que el cierre no intente recuperar los precios.
            for tarea in list(self._tareas):
                tarea.cancel()
            if self._ws is not None:
                await self._ws.close()
                self._ws = None

        asyncio.run_coroutine_threadsafe(fin(), bucle).result(timeout=10)
        bucle.call_soon_threadsafe(bucle.stop)
        self._bucle = None

    def _hilo(self) -> asyncio.AbstractEventLoop:
        with self._arranque:
            if self._bucle is None:
                self._bucle = asyncio.new_event_loop()
                self._abriendo = asyncio.Lock()
                threading.Thread(target=self._bucle.run_forever, daemon=True).start()
            return self._bucle

    async def _abrir(self):
        async with self._abriendo:
            if self._ws is not None:
                return self._ws
            reloj = asyncio.get_running_loop().time
            if reloj() < self._no_antes:  # Tras varios fallos no se insiste en cada petición.
                raise ConnectionError("Sin conexión con Deriv; se reintenta enseguida.")
            try:
                ws = await self._conectar(self._url, max_size=None, open_timeout=10)
            except CORTES:
                self._fallos += 1
                self._no_antes = reloj() + min(2.0 ** (self._fallos - 1), PAUSA_MAXIMA)
                raise
            self._fallos, self._ws, self._ultima = 0, ws, reloj()
            self._lanzar(self._leer(ws))
            self._lanzar(self._latir(ws))
            return ws

    def _lanzar(self, corrutina) -> None:
        tarea = asyncio.get_running_loop().create_task(corrutina)
        self._tareas.add(tarea)
        tarea.add_done_callback(self._tareas.discard)

    async def _una(self, mensaje: dict) -> dict:
        reloj = asyncio.get_running_loop().time
        for intento in (1, 2):  # Son lecturas: tras un corte se pueden repetir sin peligro.
            numero, ws = next(self._numeros), None
            try:
                ws = await self._abrir()
                espera = asyncio.get_running_loop().create_future()
                self._pendientes[numero] = (ws, espera)
                enviada = reloj()
                await ws.send(json.dumps({**mensaje, "req_id": numero}))
                return await asyncio.wait_for(espera, self._plazo)
            except TimeoutError:  # Antes que CORTES: TimeoutError es un OSError.
                if ws is not None and self._ultima <= enviada:  # No llegó nada: la conexión está muerta.
                    await self._soltar(ws)
                return sin_respuesta("Deriv no contestó a tiempo.")
            except CORTES as error:
                if ws is None or intento == 2:
                    return sin_respuesta(str(error) or "Se cortó la conexión con Deriv.")
                await self._soltar(ws)
            finally:
                self._pendientes.pop(numero, None)
        return sin_respuesta("Se cortó la conexión con Deriv.")

    async def _soltar(self, ws) -> None:
        if self._ws is ws:
            self._ws = None
        try:
            await ws.close()
        except CORTES:
            pass

    async def _leer(self, ws) -> None:
        try:
            async for crudo in ws:
                self._ultima = asyncio.get_running_loop().time()
                try:
                    datos = json.loads(crudo)
                except ValueError:
                    continue
                self._recibir(datos)
        except CORTES:
            pass
        finally:
            if self._ws is ws:
                self._ws = None
            for suya, espera in list(self._pendientes.values()):
                if suya is ws and not espera.done():
                    espera.set_exception(ConnectionError("Se cortó la conexión con Deriv."))
            perdidos = [s for s, suya in self._en.items() if suya is ws]
            for simbolo in perdidos:
                del self._en[simbolo]
                self._ids.pop(simbolo, None)
                self.al_perder(simbolo)
            if perdidos:
                self._lanzar(self._recuperar())

    def _recibir(self, datos: dict) -> None:
        if datos.get("msg_type") == "tick" and (tick := datos.get("tick")):
            try:
                self.al_tick(tick["symbol"], int(tick["epoch"]), float(tick["quote"]))
            except (KeyError, TypeError, ValueError) as error:  # Un precio raro no tumba la lectura de todo lo demás.
                print(f"Precio sin aplicar. {error!r}", flush=True)
        pendiente = self._pendientes.get(datos.get("req_id"))
        if pendiente and not pendiente[1].done():
            pendiente[1].set_result(datos)

    async def _latir(self, ws) -> None:
        while self._ws is ws:
            await asyncio.sleep(self._ping)
            if self._ws is ws and "error" in await self._una({"ping": 1}):
                await self._soltar(ws)
