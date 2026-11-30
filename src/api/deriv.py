"""Descarga de velas por la API pública de Deriv (sin token, solo lectura)."""

import asyncio
import json
from collections.abc import Awaitable, Callable

import websockets

from src.velas import Vela

URL_PUBLICA = "wss://api.derivws.com/trading/v1/options/ws/public"
MAXIMO_POR_PETICION = 2000  # Comprobado en vivo: Deriv no devuelve más.
PAUSA = 0.5  # Segundos entre peticiones, para no superar los límites de Deriv.

Pedir = Callable[[dict], Awaitable[dict]]


class ErrorDeriv(RuntimeError):
    """Deriv ha respondido con un error."""


async def descargar_velas(
    pedir: Pedir, simbolo: str, granularidad: int, desde: int, hasta: int, pausa: float = PAUSA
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
        primera = int(pagina[0]["epoch"])
        if primera > fin:
            break
        fin = primera - 1
        await asyncio.sleep(pausa)
    return [velas[epoch] for epoch in sorted(velas)]


async def con_conexion(
    trabajo: Callable[[Pedir], Awaitable[None]], conectar=None, intentos: int = 5, espera: float = 2
) -> None:
    """Ejecuta `trabajo` con una función para pedir datos que reconecta si se corta."""
    conectar = conectar or (lambda: websockets.connect(URL_PUBLICA, max_size=None))
    ws = None

    async def pedir(mensaje: dict) -> dict:
        nonlocal ws
        for intento in range(1, intentos + 1):
            try:
                if ws is None:
                    ws = await conectar()
                await ws.send(json.dumps(mensaje))
                respuesta = json.loads(await asyncio.wait_for(ws.recv(), timeout=30))
                # Deriv también falla de forma temporal respondiendo con un error.
                if "error" not in respuesta or intento == intentos:
                    return respuesta
                await asyncio.sleep(espera * intento)
            except (OSError, TimeoutError, websockets.WebSocketException):
                # Una conexión con fallos se descarta: podría tener una respuesta atrasada.
                if ws is not None:
                    await ws.close()
                    ws = None
                if intento == intentos:
                    raise
                await asyncio.sleep(espera * intento)

    try:
        await trabajo(pedir)
    finally:
        if ws is not None:
            await ws.close()
