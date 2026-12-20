"""Pruebas de la descarga y el guardado de velas."""

import asyncio

import pytest

from nexa import __main__ as programa
from nexa.mercado import deriv, velas


def servidor(total, por_pagina=3):
    """Imita ticks_history: devuelve las últimas velas anteriores a `end`."""

    async def pedir(mensaje):
        fin = int(mensaje["end"])
        epochs = [i * 60 for i in range(total) if i * 60 <= fin][-por_pagina:]
        return {"candles": [{"epoch": e, "open": 1, "high": 2, "low": 0, "close": 1} for e in epochs]}

    return pedir


def descargar(pedir, desde, hasta, **opciones):
    return asyncio.run(deriv.descargar_velas(pedir, "EURUSD", 60, desde, hasta, **opciones))


def vela(epoch):
    return velas.Vela(epoch, 1, 2, 0, 1)


def test_pagina_hacia_atras_sin_duplicar():
    resultado = descargar(servidor(10), desde=120, hasta=600)
    assert [v.epoch for v in resultado] == list(range(120, 600, 60))


def test_descarta_la_vela_en_formacion():
    assert descargar(servidor(10), desde=0, hasta=570)[-1].epoch == 480


def test_avisa_de_los_errores_de_deriv():
    async def pedir(mensaje):
        return {"error": {"message": "símbolo no válido"}}

    with pytest.raises(deriv.ErrorDeriv, match="no válido"):
        descargar(pedir, 0, 600)


def test_guarda_el_avance_por_paginas():
    avances = []
    descargar(servidor(10), 0, 600, al_avanzar=lambda v: avances.append(len(v)))
    assert avances[:3] == [3, 6, 9]


def test_guardar_y_cargar(tmp_path):
    originales = [velas.Vela(60, 1.5, 2.0, 1.0, 1.75)]
    archivo = velas.ruta_historico(tmp_path, "EURUSD", 60)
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

    asyncio.run(deriv.con_conexion(trabajo, conectar=conectar, intervalo=0, esperas=(0,)))
    assert respuestas == [{"ok": 1}]
    assert len(conexiones) == 2


def test_solo_se_pide_lo_que_falta():
    assert velas.tramos_pendientes([], 60, 0, 600) == [(0, 600, True)]
    assert velas.tramos_pendientes([vela(0), vela(60)], 60, 0, 600) == [(120, 600, False)]
    # Faltan velas antiguas (descarga interrumpida): se pide solo ese hueco.
    assert velas.tramos_pendientes([vela(300), vela(540)], 60, 0, 600) == [(0, 359, True)]


def test_se_detiene_tras_dos_fallos_seguidos(tmp_path, monkeypatch):
    monkeypatch.setattr(programa, "RAIZ", tmp_path)
    pedidos = []

    async def pedir(mensaje):
        pedidos.append(mensaje)
        return {"error": {"message": "caído"}}

    async def conectar(trabajo):
        await trabajo(pedir)

    config = {"mercados": {"EURUSD": {"deriv": "frxEURUSD"}, "XAUUSD": {"deriv": "frxXAUUSD"}}, "historico": {"dias_1m": 1, "dias_1d": 1}}
    fallos = asyncio.run(programa.descargar(config, conectar=conectar))
    assert len(pedidos) == 2 and pedidos[0]["ticks_history"].startswith("frx")
    assert "Detenido" in fallos[-1]


def test_unir_sin_duplicados_y_recortando():
    resultado = velas.unir([vela(0), vela(60)], [vela(60), vela(120)], desde=60)
    assert [v.epoch for v in resultado] == [60, 120]


def test_agrupar_solo_cierra_velas_completas():
    minutos = [velas.Vela(i * 60, i, i + 1, i - 1, i) for i in range(12)]
    assert velas.agrupar(minutos, 300) == [
        velas.Vela(0, 0, 5, -1, 4),
        velas.Vela(300, 5, 10, 4, 9),
    ]
