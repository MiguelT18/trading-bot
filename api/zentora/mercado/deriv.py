"""Descarga de velas por la API pública de Deriv (sin token, solo lectura)."""

import asyncio
import json
import time
from collections.abc import Awaitable, Callable

import websockets

from zentora.mercado.velas import Vela

URL_PUBLICA = "wss://api.derivws.com/trading/v1/options/ws/public"
MAXIMO_POR_PETICION = 2000  # Comprobado en vivo: Deriv no devuelve más.
# Para no ser bloqueados: unas 20 peticiones por minuto (el límite más estricto documentado es 30).
INTERVALO = 3.0
ESPERAS = (15, 60)  # Segundos antes del segundo y del tercer intento.

Pedir = Callable[[dict], Awaitable[dict]]


class ErrorDeriv(RuntimeError):
    """Deriv ha respondido con un error."""


async def descargar_velas(
    pedir: Pedir,
    simbolo: str,
    granularidad: int,
    desde: int,
    hasta: int,
    al_avanzar: Callable[[list[Vela]], None] | None = None,
) -> list[Vela]:
    """Velas cerradas entre `desde` y `hasta`, paginando hacia atrás."""
    velas: dict[int, Vela] = {}
    fin = hasta
    while fin >= desde:
        respuesta = await pedir(
            {
                "ticks_history": simbolo,
                "style": "candles",
                "granularity": granularidad,
                "end": str(fin),
                "count": MAXIMO_POR_PETICION,
            }
        )
        if "error" in respuesta:
            raise ErrorDeriv(f"{simbolo}: {respuesta['error'].get('message')}")
        pagina = respuesta.get("candles", [])
        if not pagina:
            break
        for v in pagina:
            vela = Vela(int(v["epoch"]), *(float(v[campo]) for campo in Vela._fields[1:]))
            # La vela en formación nunca se usa (ver docs/02-estrategia.md).
            if vela.epoch >= desde and vela.epoch + granularidad <= hasta:
                velas[vela.epoch] = vela
        if al_avanzar:
            al_avanzar([velas[epoch] for epoch in sorted(velas)])
        primera = int(pagina[0]["epoch"])
        if primera > fin:
            break
        fin = primera - 1
    return [velas[epoch] for epoch in sorted(velas)]


async def con_conexion(
    trabajo: Callable[[Pedir], Awaitable[None]],
    conectar=None,
    intervalo: float = INTERVALO,
    esperas: tuple[float, ...] = ESPERAS,
) -> None:
    """Ejecuta `trabajo` con una función para pedir datos, a ritmo lento y que reconecta."""
    conectar = conectar or (lambda: websockets.connect(URL_PUBLICA, max_size=None))
    ws = None
    ultima_peticion = float("-inf")

    async def pedir(mensaje: dict) -> dict:
        nonlocal ws, ultima_peticion
        intentos = len(esperas) + 1
        for intento in range(1, intentos + 1):
            # El ritmo se respeta también en los reintentos.
            await asyncio.sleep(max(0.0, ultima_peticion + intervalo - time.monotonic()))
            ultima_peticion = time.monotonic()
            try:
                if ws is None:
                    ws = await conectar()
                await ws.send(json.dumps(mensaje))
                respuesta = json.loads(await asyncio.wait_for(ws.recv(), timeout=30))
                # Deriv también falla de forma temporal respondiendo con un error.
                if "error" not in respuesta or intento == intentos:
                    return respuesta
            except (OSError, TimeoutError, websockets.WebSocketException):
                # Una conexión con fallos se descarta: podría tener una respuesta atrasada.
                if ws is not None:
                    await ws.close()
                    ws = None
                if intento == intentos:
                    raise
            await asyncio.sleep(esperas[intento - 1])

    try:
        await trabajo(pedir)
    finally:
        if ws is not None:
            await ws.close()
