"""Pruebas de la economía del activo (E1.14)."""

import pytest
from zentora.laboratorio import economia
from zentora.laboratorio.economia import Modelo, limite_inferior, resumir, simular
from zentora.mercado import velas
from zentora.mercado.velas import Vela

from tests.ayudas import serie

SIN_COSTES = Modelo(0.0, 0.0, (1,) * 7)
CON_COSTES = Modelo(0.5, 0.0, (1,) * 7)
STOPS, TIEMPOS = (2, 4), (30, 60)
N = 400  # Velas de la serie.


def operar(barras, modelo=SIN_COSTES, desde=0, hasta=10**9):
    minutos = serie(*barras)
    return simular(minutos, modelo, 10, desde, hasta, paso=30, stops=STOPS, tiempos=TIEMPOS)


def plana(precio=1000.0):
    return (precio, precio + 1, precio - 1, precio)  # Rango típico 2.


def por(ops, stop, tiempo):
    return [o for o in ops if o.stop == stop and o.tiempo == tiempo]


def test_mercado_plano_sin_costes_da_cero_y_con_costes_pierde_el_spread():
    ops = operar([plana()] * N)
    assert ops and all(o.r_bruto == 0 and o.r_neto == 0 and not o.parada for o in ops)
    # Stop a 2 rangos = 4; el spread de 0,5 cuesta 0,5 / (4 + 0,5) de R.
    con = operar([plana()] * N, CON_COSTES)
    assert all(o.r_neto == pytest.approx(-0.5 / 4.5) for o in por(con, 2, 30))
    assert all(o.r_bruto == 0 for o in con)


def test_una_caida_salta_el_stop_y_pierde_una_r():
    # Cae 1 por minuto: el stop a 2 rangos (4) salta pronto, el de 4 rangos (8) también.
    bajada = [(1000.0 - i, 1000.0 - i + 0.5, 1000.0 - i - 0.5, 1000.0 - i - 1) for i in range(N)]
    ops = operar(bajada, CON_COSTES)
    assert all(o.parada for o in ops)
    # Sale al nivel del stop, sin salto: -1 R en bruto y con el spread incluido en el denominador.
    assert all(o.r_bruto == pytest.approx(-1, abs=0.3) for o in ops)
    assert all(o.r_neto == pytest.approx(-1, abs=0.3) for o in ops)


def test_un_hueco_bajo_el_stop_sale_a_la_apertura_y_pierde_mas_de_una_r():
    huecos = [plana()] * 120 + [(900.0, 901.0, 899.0, 900.0)] * 280
    ops = [o for o in operar(huecos) if o.parada]
    assert ops
    assert all(o.r_bruto < -1 for o in ops)


def test_una_subida_se_cierra_por_tiempo_y_gana():
    subida = [(1000.0 + i, 1001.0 + i, 999.5 + i, 1000.5 + i) for i in range(N)]
    ops = por(operar(subida), 2, 30)
    assert ops and not any(o.parada for o in ops)
    assert all(o.r_bruto > 0 for o in ops)  # Cierra 30 velas más arriba.


def test_el_swap_resta_por_cada_noche_abierta():
    modelo = Modelo(0.0, 0.365, (1,) * 7)  # 0,1 % del precio por noche.
    minutos = serie(*[plana()] * 3000)
    # Tiempo máximo de 2 días (2880 min), entrando al principio del día: cruza 2 medianoches.
    ops = simular(minutos, modelo, 10, 0, 10**9, paso=30, stops=(2,), tiempos=(2880,))
    con_swap = [o for o in ops if o.r_neto < o.r_bruto]
    assert con_swap
    # 0,1 % de 1000 = 1 de precio por noche, sobre una pérdida de 4: 0,25 R por noche, 2 noches.
    assert all(o.r_neto == pytest.approx(-0.5, abs=1e-6) for o in con_swap)


def test_no_entra_si_no_caben_los_tiempos_antes_del_limite():
    minutos = serie(*[plana()] * N)
    limite = minutos[200].epoch
    ops = simular(minutos, SIN_COSTES, 10, 0, limite, paso=30, stops=STOPS, tiempos=TIEMPOS)
    assert ops
    assert max(o.epoch for o in ops) + max(TIEMPOS) * 60 <= limite


def test_el_resumen_y_el_limite_inferior():
    subida = [(1000.0 + i, 1001.0 + i, 999.5 + i, 1000.5 + i) for i in range(1500)]
    filas = {(f.stop, f.tiempo): f for f in resumir(operar(subida))}
    assert filas[(2, 30)].r_neto > 0 and filas[(2, 30)].parada_pct == 0
    # Un mercado plano nunca es «positivo»: la media vale 0 y el límite inferior no pasa de 0.
    planas = {(f.stop, f.tiempo): f for f in resumir(operar([plana()] * 1500))}
    assert not any(f.positiva for f in planas.values())
    assert limite_inferior([]) == float("-inf")


def una_operacion(velas_desde_la_entrada, previas=30):
    """La única entrada en la vela 30, con stop a 2 rangos de la vela anterior (nivel 996) y 5 minutos."""
    barras = [plana()] * previas + list(velas_desde_la_entrada)
    barras += [plana()] * (previas + 5 - len(barras) + 1)
    ops = simular(serie(*barras), SIN_COSTES, 1, 0, 10**9, paso=30, stops=(2,), tiempos=(5,))
    assert len(ops) == 1
    return ops[0]


def test_entra_a_la_apertura_y_el_rango_tipico_no_incluye_la_vela_de_entrada():
    # La vela de entrada tiene rango 100 y cierra lejos de su apertura; el stop sigue a 4.
    entrada = (1000.0, 1096.0, 998.0, 1006.0)
    cierre = (1006.0, 1009.0, 1005.0, 1008.0)
    op = una_operacion([entrada, cierre, cierre, cierre, cierre])
    assert op.r_bruto == pytest.approx((1008 - 1000) / 4)


def test_tocar_justo_el_nivel_del_stop_lo_salta():
    op = una_operacion([(1000.0, 1001.0, 996.0, 1000.0)])
    assert op.parada and op.r_bruto == pytest.approx(-1)


def test_el_stop_en_la_ultima_vela_del_plazo_cuenta():
    op = una_operacion([plana()] * 4 + [(1000.0, 1001.0, 995.0, 1000.0)])
    assert op.parada and op.r_bruto == pytest.approx(-1)


def test_la_correccion_por_variantes_baja_el_limite_inferior():
    ops = operar([(1000.0 + (i % 7), 1008.0 + (i % 11), 999.0, 1000.0 + (i % 13)) for i in range(20000)])
    grupo = por(ops, 4, 60)
    assert limite_inferior(grupo, 4) < limite_inferior(grupo, 1)
    # El resumen reparte el 5 % entre todas sus variantes (2 stops x 2 tiempos).
    fila = next(f for f in resumir(ops) if (f.stop, f.tiempo) == (4, 60))
    assert fila.r_bajo == limite_inferior(grupo, 4)


CONFIG = {
    "mt5": {"simbolos": {"BOOM500": {"swap_largo": -23.0, "swap_dias": [1] * 7, "spread_visto": 0.54}}},
    "estrategia": {"velas_rango": 10},
    "backtest": {
        "tramos": {
            "entrenamiento": ["1970-01-01", "1970-01-02"],
            "validacion": ["1970-01-02", "1970-01-03"],
            "reserva": ["1970-01-03", "1970-01-04"],
        }
    },
}


@pytest.mark.parametrize("simbolo", ["BOOM500", "CRASH500"])
def test_analizar_no_pasa_de_la_validacion_y_refleja_los_crash(tmp_path, monkeypatch, simbolo):
    ruta = velas.ruta_historico(tmp_path, simbolo, 60)
    ruta.parent.mkdir(parents=True)
    datos = [Vela(i * 60, 1000.0, 1003.0, 999.0, 1001.0) for i in range(100)]
    ruta.write_text("")
    monkeypatch.setattr(velas, "cargar", lambda _: datos)
    visto = {}

    def falso(minutos, modelo, ventana, desde, hasta):
        visto.update(primera=minutos[0], desde=desde, hasta=hasta)
        return []

    monkeypatch.setattr(economia, "simular", falso)
    economia.analizar(tmp_path, CONFIG, simbolo)
    assert (visto["desde"], visto["hasta"]) == (0, 2 * 86400)  # La reserva queda fuera.
    esperada = Vela(0, -1000.0, -999.0, -1003.0, -1001.0) if simbolo == "CRASH500" else datos[0]
    assert visto["primera"] == esperada


def test_el_spread_supuesto_es_la_misma_fraccion_del_precio():
    real, _ = economia.modelo_de(CONFIG, "BOOM500", 5000.0)
    supuesto, nota = economia.modelo_de(CONFIG, "CRASH500", -3000.0)
    assert real.spread == 0.54 and real.swap_anual == pytest.approx(0.23)
    assert supuesto.spread == pytest.approx(0.54 / 6479.6 * 3000)
    assert "supuesto" in nota
