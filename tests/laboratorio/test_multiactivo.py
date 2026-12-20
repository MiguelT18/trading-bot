from datetime import date, timedelta

import numpy as np
import pytest

from nexa.laboratorio import multiactivo as m

PARAMETROS = {
    "volatilidad_objetivo": 0.10, "apalancamiento_maximo": 4.0,
    "sharpe_minimo": 0.3, "caida_maxima": 0.25,
}


def serie(dias, inicial=100.0, deriva=0.001, amplitud=0.01, desde=date(2020, 1, 1), semilla=None):
    """Sube o baja `deriva` al día, con un vaivén (o ruido con `semilla`) para que haya volatilidad."""
    ruido = None if semilla is None else np.random.default_rng(semilla).choice((-1, 1), dias)
    fechas = [d for i in range(dias) if (d := desde + timedelta(i)).weekday() < 5]
    precio, resultado = inicial, []
    for i, fecha in enumerate(fechas):
        signo = (1 if i % 2 else -1) if ruido is None else ruido[i]
        precio *= 1 + deriva + signo * amplitud
        resultado.append((fecha, precio))
    return resultado


def sin_costes(n):
    return m.Costes(np.zeros(n), np.zeros(n), np.zeros(n))


def test_alinear_usa_el_ultimo_cierre_y_el_fin_de_semana_cuenta_el_lunes():
    cripto = [(date(2024, 1, 5), 10.0), (date(2024, 1, 6), 11.0), (date(2024, 1, 8), 12.0)]
    otro = [(date(2024, 1, 8), 5.0)]
    mercados = m.alinear({"a": cripto, "b": otro}, date(2024, 1, 9))
    assert mercados.dias == [date(2024, 1, 5), date(2024, 1, 8), date(2024, 1, 9)]
    assert mercados.precios[:, 0].tolist() == [10.0, 12.0, 12.0]
    assert np.isnan(mercados.precios[0, 1])


def test_fines_de_mes_no_toma_un_mes_a_medias():
    dias = [date(2024, 1, 30), date(2024, 1, 31), date(2024, 2, 1)]
    assert m.fines_de_mes(dias) == [1]
    assert m.fines_de_mes([date(2024, 3, 28), date(2024, 3, 29)]) == [1]  # viernes 29


def test_compra_lo_que_sube_y_vende_lo_que_baja_con_la_volatilidad_pedida():
    mercados = m.alinear(
        {"sube": serie(800, deriva=0.004, semilla=1), "baja": serie(800, deriva=-0.008, amplitud=0.02, semilla=2)},
        date(2022, 3, 1),
    )
    meses = m.decidir(mercados, 0.10, 100.0)
    pesos, i = meses[0].pesos, meses[0].inicio
    assert pesos[0] > 0 > pesos[1]
    ventana = mercados.precios[i - 60 : i + 1]
    cambios = ventana[1:] / ventana[:-1] - 1
    assert np.sqrt(pesos @ (np.cov(cambios, rowvar=False) * 252) @ pesos) == pytest.approx(0.10)
    volatilidad = cambios.std(axis=0, ddof=1)
    assert abs(pesos[0]) * volatilidad[0] == pytest.approx(abs(pesos[1]) * volatilidad[1])


def test_el_apalancamiento_no_pasa_del_maximo():
    mercados = m.alinear({"a": serie(800, amplitud=0.0001)}, date(2022, 3, 1))
    assert np.abs(m.decidir(mercados, 0.10, 4.0)[0].pesos).sum() == pytest.approx(4.0)


def test_la_decision_no_mira_el_futuro():
    completa = serie(800)
    alterada = [(d, c if d <= date(2021, 6, 30) else c * 3) for d, c in completa]
    antes = [
        [(x.inicio, x.pesos.tolist()) for x in m.decidir(m.alinear({"a": s}, date(2022, 3, 1)), 0.1, 4)
         if m.alinear({"a": s}, date(2022, 3, 1)).dias[x.inicio] <= date(2021, 6, 30)]
        for s in (completa, alterada)
    ]
    assert antes[0] == antes[1] and antes[0]


def test_un_mercado_sin_precio_reciente_sale():
    muerto = serie(500)
    mercados = m.alinear({"a": serie(800), "b": muerto}, date(2022, 3, 1))
    assert m.decidir(mercados, 0.1, 4)[-1].pesos[1] == 0


def test_simular_cobra_spread_y_swap_a_mano():
    dias = [date(2024, 1, 5), date(2024, 1, 8), date(2024, 1, 9)]  # viernes, lunes, martes
    precios = np.array([[100.0], [110.0], [99.0]])
    ultimo = np.array([[d.toordinal()] for d in dias])
    mercados = m.Mercados(["a"], dias, precios, ultimo)
    meses = [m.Mes(0, 2, np.array([2.0]))]
    gastos = m.Costes(np.array([0.01]), np.array([-0.001]), np.array([0.0]))
    curva = m.simular(mercados, meses, np.array([[[2.0]], [[-2.0]]]), gastos)
    # Spread: 2 × 0,01 / 2 = 0,01. Swap: 3 noches sobre 100 y 1 sobre 110.
    assert curva.capital[0] == pytest.approx(
        [1, 0.99, 0.99 + 0.2 - 2 * 0.003, 0.99 - 0.02 - 2 * (0.003 + 0.0011)]
    )
    assert curva.capital[1] == pytest.approx([1, 0.99, 0.79, 1.01])
    assert curva.aportacion[0] == pytest.approx(-0.02 - 0.0082 - 0.01)


def test_el_spread_de_un_cambio_de_mes_se_paga_solo_sobre_la_diferencia():
    dias = [date(2024, 1, 2) + timedelta(i) for i in range(3)]
    precios = np.full((3, 1), 50.0)
    mercados = m.Mercados(["a"], dias, precios, np.array([[d.toordinal()] for d in dias]))
    meses = [m.Mes(0, 1, np.array([1.0])), m.Mes(1, 2, np.array([-1.0]))]
    gastos = m.Costes(np.array([0.02]), np.zeros(1), np.zeros(1))
    curva = m.simular(mercados, meses, np.array([[[1.0], [-1.0]]]), gastos)
    primero = 1 - 0.01
    assert curva.capital[0, -1] == pytest.approx(primero - abs(-primero - 1) * 0.01)


def test_costes_en_puntos_y_en_porcentaje():
    mercados = m.alinear({"p": [(date(2024, 1, 2), 2.0)], "q": [(date(2024, 1, 2), 50.0)]},
                         date(2024, 1, 2))
    gastos = m.costes(mercados, {
        "p": {"spread": 0.002, "punto": 0.001, "swap_largo": -4, "swap_corto": 2},
        "q": {"spread": 0.5, "swap_largo": -3.6, "swap_corto": 0},
    })
    assert gastos.spread.tolist() == [0.001, 0.01]
    assert gastos.swap_largo == pytest.approx([-0.002, -0.0001])


def test_medidas_a_mano():
    dias = [date(2020, 1, 1), date(2021, 1, 1), date(2022, 1, 1)]
    curva = m.Curva(dias, np.array([[1.0, 2.0, 1.5]]), np.zeros(1))
    r = m.medidas(curva)
    assert r["caida"] == pytest.approx(0.25)
    assert r["anual"] == pytest.approx(1.5 ** (365.25 / 731) - 1)


def test_el_azar_conserva_el_tamano_y_cambia_el_signo():
    meses = [m.Mes(0, 1, np.array([0.5, -0.2])), m.Mes(1, 2, np.array([0.0, 0.3]))]
    carteras = m.azar(meses, 200, 1)
    assert carteras.shape == (200, 2, 2)
    assert (np.abs(carteras) == np.abs([x.pesos for x in meses])).all()
    assert (carteras[:, 0, 0] > 0).any() and (carteras[:, 0, 0] < 0).any()
    assert (carteras == m.azar(meses, 200, 1)).all()


@pytest.mark.parametrize("deriva, aprueba", [(0.002, True), (0.0, False)])
def test_evaluar_exige_los_cuatro_criterios(deriva, aprueba):
    series = {n: serie(1500, deriva=deriva) for n in ("a", "b", "c")}
    mercados = m.alinear(series, date(2024, 1, 1))
    espec = {n: {"spread": 0.0, "swap_largo": 0.0, "swap_corto": 0.0} for n in series}
    r = m.evaluar(mercados, espec, PARAMETROS, series=100)
    assert r["aprueba"] is aprueba
    assert "Solo para informar" in m.informe(mercados, espec, PARAMETROS, r)
