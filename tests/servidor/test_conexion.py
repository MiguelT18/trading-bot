"""Pruebas de la conexión compartida con Deriv, con un WebSocket simulado."""

import asyncio
import json

import pytest

from nexa.servidor.conexion_deriv import Conexion

FIN = object()


class Ws:
    """`responder(ws, mensaje)` decide qué llega tras cada envío."""

    def __init__(self, responder):
        self.responder, self.enviados, self.cola = responder, [], asyncio.Queue()

    async def send(self, texto):
        mensaje = json.loads(texto)
        self.enviados.append(mensaje)
        self.responder(self, mensaje)

    def llega(self, datos):
        self.cola.put_nowait(json.dumps(datos) if datos is not FIN else FIN)

    async def close(self):
        self.cola.put_nowait(FIN)

    def __aiter__(self):
        return self

    async def __anext__(self):
        dato = await self.cola.get()
        if dato is FIN:
            raise StopAsyncIteration
        return dato


@pytest.fixture
def abrir():
    abiertas = []

    def con(*responder, ping=30.0, plazo=2.0):
        sockets, turnos = [], list(responder)

        async def conectar(url, **_):
            turno = turnos.pop(0) if len(turnos) > 1 else turnos[0]
            if isinstance(turno, Exception):
                raise turno
            sockets.append(Ws(turno))
            return sockets[-1]

        conexion = Conexion("wss://simulado", conectar, ping=ping, plazo=plazo)
        abiertas.append(conexion)
        return conexion, sockets

    yield con
    for conexion in abiertas:
        conexion.cerrar()


def eco(ws, mensaje):
    ws.llega({"req_id": mensaje["req_id"], "eco": mensaje.get("n")})


def test_empareja_las_respuestas_desordenadas(abrir):
    def al_reves(ws, mensaje):
        if len(ws.enviados) == 3:
            for otro in reversed(ws.enviados):
                eco(ws, otro)

    conexion, sockets = abrir(al_reves)
    assert [r["eco"] for r in conexion.pedir_varias([{"n": 1}, {"n": 2}, {"n": 3}])] == [1, 2, 3]
    assert conexion.pedir_varias([]) == [] and len(sockets) == 1


def test_reutiliza_la_conexion(abrir):
    conexion, sockets = abrir(eco)
    conexion.pedir_varias([{"n": 1}])
    conexion.pedir_varias([{"n": 2}])
    assert len(sockets) == 1


def test_un_corte_a_mitad_reconecta_y_repite(abrir):
    def corta(ws, mensaje):
        if len(ws.enviados) == 1:
            eco(ws, mensaje)
        else:
            ws.llega(FIN)

    conexion, sockets = abrir(corta, eco)
    assert [r["eco"] for r in conexion.pedir_varias([{"n": 1}, {"n": 2}])] == [1, 2]
    assert len(sockets) == 2 and [m["n"] for m in sockets[1].enviados] == [2]


def test_una_sin_respuesta_no_afecta_a_las_demas(abrir):
    def calla_la_2(ws, mensaje):
        if mensaje["n"] != 2:
            eco(ws, mensaje)

    conexion, _ = abrir(calla_la_2, plazo=0.2)
    una, otra = conexion.pedir_varias([{"n": 1}, {"n": 2}])
    assert una["eco"] == 1 and otra["error"]["code"] == "SinRespuesta"
    assert conexion.pedir_varias([{"n": 3}])[0]["eco"] == 3


def test_si_no_conecta_falla_sin_insistir_y_luego_vuelve(abrir):
    conexion, _ = abrir(OSError("sin red"), eco)
    assert conexion.pedir_varias([{"n": 1}])[0]["error"]["message"] == "sin red"
    assert "se reintenta" in conexion.pedir_varias([{"n": 2}])[0]["error"]["message"]
    conexion._no_antes = 0  # Pasa la pausa.
    assert conexion.pedir_varias([{"n": 3}])[0]["eco"] == 3


def test_manda_un_ping_periodico(abrir):
    conexion, sockets = abrir(eco, ping=0.05)
    conexion.pedir_varias([{"n": 1}])

    async def esperar():
        await asyncio.sleep(0.2)

    asyncio.run(esperar())
    assert any(m.get("ping") == 1 for m in sockets[0].enviados)
