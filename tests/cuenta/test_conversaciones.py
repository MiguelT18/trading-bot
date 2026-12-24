"""Pruebas del historial: agrupar, borrar, reaccionar y que cada quien solo toque lo suyo."""

import pytest

from nexa.cuenta import conversaciones
from nexa.cuenta.registro import Registro
from nexa.cuenta.sesiones import Sesiones
from nexa.cuenta.supabase import ErrorCuenta, Supabase
from tests.cuenta.falso import CLAVE_PUBLICA, URL, Falso


def fila(n, mercado="EURUSD", conversacion=None, dia=23):
    return {"id": f"f{n}", "momento": f"2026-12-{dia}T00:00:0{n}", "mercado": mercado, "temporalidad": "15m",
            "pregunta": f"p{n}", "respuesta": {"pasos": []}, "conversacion": conversacion}


def test_agrupa_por_conversacion_y_lo_antiguo_por_mercado_y_dia():
    lista = conversaciones.agrupar(
        [fila(3, conversacion="c"), fila(1), fila(2), fila(4, conversacion="c"), fila(5, dia=24)]
    )
    assert [[t["pregunta"] for t in c["turnos"]] for c in lista] == [["p5"], ["p3", "p4"], ["p1", "p2"]]
    assert lista[1]["titulo"] == "p3"


@pytest.fixture
def montado():
    supabase = Supabase(URL, CLAVE_PUBLICA, Falso())
    sesiones, registro = Sesiones(supabase), Registro(supabase)
    entrar = lambda usuario, clave: sesiones.entrar(usuario, clave, False)[1]
    yo, otro = entrar("e000001", "Abcd-111"), entrar("e000002", "Efgh-222")
    uno = "11111111-1111-1111-1111-111111111111"
    registro.guardar_chat(yo, {"id": uno, "mercado": "EURUSD", "temporalidad": "15m", "pregunta": "hola",
                               "respuesta": {"pasos": []}})
    return registro, yo, otro, uno


def turnos(registro, sesion):
    return [t for c in registro.conversaciones(sesion) for t in c["turnos"]]


def test_reaccionar_y_borrar_solo_lo_propio(montado):
    registro, yo, otro, uno = montado
    registro.reaccionar(otro, uno, "respuesta", "👍")
    registro.borrar_chats(otro, [uno])
    assert turnos(registro, yo)[0]["reaccion_respuesta"] == ""
    registro.reaccionar(yo, uno, "respuesta", "👍")
    assert turnos(registro, yo)[0]["reaccion_respuesta"] == "👍"
    assert turnos(registro, otro) == []
    registro.borrar_chats(yo, [uno])
    assert turnos(registro, yo) == []


@pytest.mark.parametrize("mal", [None, [], ["no-es-un-id"], "todo"])
def test_no_borra_sin_ids_validos(montado, mal):
    registro, yo, *_ = montado
    with pytest.raises(ErrorCuenta):
        registro.borrar_chats(yo, mal)
    assert turnos(registro, yo)


def test_solo_las_reacciones_previstas(montado):
    registro, yo, _, uno = montado
    with pytest.raises(ErrorCuenta):
        registro.reaccionar(yo, uno, "respuesta", "<script>")
