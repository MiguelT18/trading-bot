"""Pruebas de la descarga y el guardado de velas."""

import asyncio

import pytest

from src import velas
from src.api import deriv


def servidor(total, por_pagina=3):
    """Imita ticks_history: devuelve las últimas velas anteriores a `end`."""

    async def pedir(mensaje):
        fin = int(mensaje["end"])
        epochs = [i * 60 for i in range(total) if i * 60 <= fin][-por_pagina:]
        return {"candles": [{"epoch": e, "open": 1, "high": 2, "low": 0, "close": 1} for e in epochs]}

    return pedir


def descargar(pedir, desde, hasta):
    return asyncio.run(deriv.descargar_velas(pedir, "BOOM500", 60, desde, hasta, pausa=0))


def test_pagina_hacia_atras_sin_duplicar():
    resultado = descargar(servidor(10), desde=120, hasta=600)
    assert [v.epoch for v in resultado] == list(range(120, 600, 60))


def test_descarta_la_vela_en_formacion():
    resultado = descargar(servidor(10), desde=0, hasta=570)
    assert resultado[-1].epoch == 480


def test_avisa_de_los_errores_de_deriv():
    async def pedir(mensaje):
        return {"error": {"message": "símbolo no válido"}}

    with pytest.raises(deriv.ErrorDeriv, match="no válido"):
        descargar(pedir, 0, 600)


def test_guardar_y_cargar(tmp_path):
    originales = [velas.Vela(60, 1.5, 2.0, 1.0, 1.75)]
    archivo = velas.ruta_historico(tmp_path, "BOOM500", 60)
    velas.guardar(archivo, originales)
    assert velas.cargar(archivo) == originales


def test_reconecta_si_se_corta_la_conexion():
    conexiones, respuestas = [], []

    class Conexion:
        def __init__(self):
            conexiones.append(self)

        async def send(self, mensaje):
            if len(conexiones) == 1:
                raise OSError("corte")

        async def recv(self):
            return '{"ok": 1}'

        async def close(self):
            pass

    async def conectar():
        return Conexion()

    async def trabajo(pedir):
        respuestas.append(await pedir({}))

    asyncio.run(deriv.con_conexion(trabajo, conectar=conectar, espera=0))
    assert respuestas == [{"ok": 1}]
    assert len(conexiones) == 2


def vela(epoch):
    return velas.Vela(epoch, 1, 2, 0, 1)


def test_solo_se_pide_lo_que_falta():
    guardadas = [vela(0), vela(60)]
    assert velas.rango_pendiente(guardadas, 60, desde=0) == 120
    assert velas.rango_pendiente([], 60, desde=0) == 0
    # Faltan velas antiguas: se vuelve a bajar el periodo completo.
    assert velas.rango_pendiente([vela(600)], 60, desde=0) == 0


def test_unir_sin_duplicados_y_recortando():
    resultado = velas.unir([vela(0), vela(60)], [vela(60), vela(120)], desde=60)
    assert [v.epoch for v in resultado] == [60, 120]
