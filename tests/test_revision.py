"""Pruebas de la revisión a ciegas."""

from src.backtest import revision
from src.estrategia.senales import Mercado
from tests.ayudas import PARAMETROS, plana, serie
from tests.test_senales import mercado_aleatorio


def crear(minutos):
    parametros = {**PARAMETROS, "velas_rango": 20}
    return Mercado(minutos, serie(plana(1000), paso=86400), parametros)


def test_los_graficos_no_cambian_con_lo_que_pasa_despues():
    minutos = mercado_aleatorio(9000)
    completo = crear(minutos)
    casos = revision.elegir({"BOOM500": completo}, 5, 1)
    assert len(casos) == 5
    # Incluye días posteriores a las entradas, que no deben dibujarse.
    diarias = serie(*[plana(1000 + i) for i in range(30)], paso=86400)
    for simbolo, senal in casos:
        cortado = crear(minutos[: senal.indice])
        pasadas = [d for d in diarias if d.epoch + 86400 <= senal.momento]
        assert revision.graficos_hasta_entrar(
            completo, simbolo, senal, diarias
        ) == revision.graficos_hasta_entrar(cortado, simbolo, senal, pasadas)


def test_el_resumen_agrupa_por_decision():
    soluciones = [{"id": "a", "r": "2.0"}, {"id": "b", "r": "-1.0"}]
    respuestas = [{"id": "a", "decision": "entraria"}, {"id": "b", "decision": "no"}]
    lineas = revision.resumir(respuestas, soluciones)
    assert lineas[0] == "Entraría: 1 casos, 1 ganadores (100 %), media +2.00 veces el riesgo"
    assert lineas[1] == "Dudo: ningún caso"
    assert "2 casos, 1 ganadores" in lineas[3]


def test_cada_caso_pide_tendencia_y_guarda_sus_medidas():
    mercado = crear(mercado_aleatorio(9000))
    diarias = serie(*[plana(1000 + i) for i in range(30)], paso=86400)
    simbolo, senal = revision.elegir({"BOOM500": mercado}, 1, 1)[0]
    html = revision.graficos_hasta_entrar(mercado, simbolo, senal, diarias)
    for campo in revision.CAMPOS:
        assert f'data-campo="{campo}"' in html
    filas = revision.medir_caso(mercado, simbolo, senal, diarias)
    assert len(filas) == 3 * 6
    assert {"id", "tf", "n", "fuerza", "eficiencia", "r2"} == set(filas[0])
