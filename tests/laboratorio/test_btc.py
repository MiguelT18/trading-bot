"""Pruebas de la medición base en BTC (E8.3), con velas de 5m inventadas."""

import pytest

from nexa.laboratorio import btc
from nexa.laboratorio.costes_binance import CostesBinance, TablaFunding
from nexa.mercado.binance import Funding
from nexa.mercado.velas import Vela
from tests.ayudas import PARAMETROS

G = 300
SIN = CostesBinance(0.0, 0.0)
NADA = TablaFunding([])
STOPS, TIEMPOS = (2, 4), (6, 12)
PASO = 3600  # Una entrada por hora.


def plana(n, precio=1000.0, inicio=0):
    return [Vela(inicio + i * G, precio, precio + 1, precio - 1, precio) for i in range(n)]


def operar(datos, costes=SIN, funding=NADA, desde=0, hasta=10**9, lados=(1, -1)):
    return btc.simular(
        datos, costes, funding, 10, desde, hasta, G, PASO, STOPS, TIEMPOS, lados
    )


def por(ops, lado, stop, tiempo):
    return [o for o in ops if o.lado == lado and o.stop == stop and o.tiempo == tiempo]


def test_mercado_plano_sin_costes_da_cero_en_los_dos_lados():
    ops = operar(plana(200))
    assert ops and all(o.r_bruto == 0 and o.r_neto == 0 and not o.parada for o in ops)
    assert {o.lado for o in ops} == {1, -1}
    assert all(o.epoch % PASO == 0 for o in ops)


def test_con_comision_pierde_lo_justo():
    # Stop a 2 rangos (4): riesgo = 4 + 0,001 * (1000 + 996) = 5,996; resultado = -0,001 * 2000 = -2.
    ops = por(operar(plana(200), CostesBinance(0.001, 0.0)), 1, 2, 6)
    assert all(o.r_neto == pytest.approx(-2 / 5.996) for o in ops)


def test_una_subida_salta_el_stop_de_la_venta_y_no_el_de_la_compra():
    datos = plana(20) + [Vela((20 + i) * G, 1000 + i, 1001 + i, 999 + i, 1000 + i) for i in range(200)]
    ops = operar(datos, desde=PASO * 2)
    # Sube 1 por vela y el stop a 2 rangos está a 4: la venta lo salta en las primeras 6 velas.
    assert all(o.parada and o.r_bruto <= -1 for o in ops if o.lado == -1 and o.stop == 2)
    assert all(not o.parada and o.r_bruto > 0 for o in ops if o.lado == 1)


def test_salida_al_stop_con_hueco_en_contra_es_peor():
    datos = plana(14)
    datos.append(Vela(14 * G, 980.0, 981.0, 979.0, 980.0))  # Abre 20 por debajo: peor que el stop.
    datos += plana(100, 980.0, 15 * G)
    # Entrada a las 3600 s (vela 12) a 1000; stop a 2 rangos en 996; la vela 14 abre en 980.
    ops = [o for o in operar(datos, lados=(1,)) if o.epoch == PASO and o.stop == 2]
    assert ops and all(o.parada and o.r_bruto == pytest.approx(-20 / 4) for o in ops)


def test_no_mira_fuera_del_tramo_ni_entra_con_huecos():
    ops = operar(plana(200), hasta=PASO * 5)
    assert ops and all(o.epoch + max(TIEMPOS) * G <= PASO * 5 for o in ops)
    con_hueco = plana(30) + plana(100, inicio=40 * G)  # Faltan las velas 30 a 39.
    epochs = {o.epoch for o in operar(con_hueco)}
    assert PASO in epochs  # Velas 12 a 23: completas.
    assert 2 * PASO not in epochs  # Velas 24 a 35: cruzan el hueco.


def test_funding_resta_a_la_compra_y_suma_a_la_venta():
    tabla = TablaFunding([Funding(PASO + 600, 0.001)])
    ops = [o for o in operar(plana(200), funding=tabla) if o.epoch == PASO]
    compra = por(ops, 1, 2, 12)[0]
    venta = por(ops, -1, 2, 12)[0]
    assert compra.r_neto == pytest.approx(-1.0 / 4) and venta.r_neto == pytest.approx(1.0 / 4)


def test_resumir_marca_positiva_solo_con_limite_mayor_que_cero():
    ops = operar(plana(2000))
    filas = btc.resumir(ops)
    assert len(filas) == 2 * len(STOPS) * len(TIEMPOS)
    assert not any(f.positiva for f in filas)


# ----------------------------------------------------------------- movimiento


def zigzag(n, inicio=0, base=1000.0, amplitud=3.0):
    """Velas que suben y bajan de forma regular, para que haya giros, zonas y barridas."""
    resultado = []
    for i in range(n):
        fase = (i // 6) % 2
        precio = base + (i % 6 if fase == 0 else 6 - i % 6) * amplitud
        resultado.append(Vela(inicio + i * G, precio, precio + 2, precio - 2, precio + 0.5))
    return resultado


def test_observar_no_mira_el_futuro_para_describir_el_momento():
    datos = zigzag(3000)
    momentos = btc.observar(datos, PARAMETROS, SIN, 0, 10**9, G, k=2, horizonte=12)
    assert momentos
    # Cambiar las velas posteriores a un momento no cambia su descripción, solo su resultado.
    elegido = momentos[len(momentos) // 2]
    corte = next(i for i, v in enumerate(datos) if v.epoch == elegido.epoch)
    otro = datos[:corte] + [Vela(v.epoch, v.open * 2, v.high * 2, v.low * 2, v.close * 2) for v in datos[corte:]]
    nuevos = {m.epoch: m for m in btc.observar(otro, PARAMETROS, SIN, 0, 10**9, G, k=2, horizonte=12)}
    assert nuevos[elegido.epoch][:5] == elegido[:5]


def test_observar_respeta_el_tramo():
    datos = zigzag(3000)
    hasta = datos[2000].epoch
    momentos = btc.observar(datos, PARAMETROS, SIN, 0, hasta, G, k=2, horizonte=12)
    assert momentos and all(m.epoch + 12 * G <= hasta for m in momentos)
    assert all(m.epoch % btc.QUINCE == 0 for m in momentos)


def test_sube_primero_baja_primero_y_ambiguo():
    base = plana(800)  # Rango de 15m: 2; con k=2 el recorrido es 4.
    momento = 600 * G
    i = 600

    def con(vela):
        datos = list(base)
        datos[i + 1] = vela
        return {m.epoch: m for m in btc.observar(datos, PARAMETROS, SIN, 0, 10**9, G, k=2, horizonte=6)}

    assert con(Vela((i + 1) * G, 1000, 1005, 999, 1004))[momento].sube is True
    assert con(Vela((i + 1) * G, 1000, 1001, 995, 996))[momento].sube is False
    assert con(Vela((i + 1) * G, 1000, 1005, 995, 1000))[momento].sube is None
    assert con(Vela((i + 1) * G, 1000, 1001, 999, 1000))[momento].sube is None  # No llega a ninguno.


def test_coste_en_veces_el_recorrido():
    momentos = btc.observar(plana(800), PARAMETROS, CostesBinance(0.001, 0.0), 0, 10**9, G, k=2, horizonte=6)
    # 2 * 0,001 * 1000 / (2 * 2) = 0,5.
    assert all(m.coste_r == pytest.approx(0.5) for m in momentos)


def momento(epoch, tendencia, sube):
    return btc.Momento(epoch, tendencia, None, None, None, None, 0.0, sube)


def test_detecta_un_cambio_grande_y_no_uno_inexistente():
    momentos = []
    for dia in range(200):
        for h in range(10):
            momentos.append(momento(dia * 86400 + h, "alcista", h < 8))  # 80 % sube.
            momentos.append(momento(dia * 86400 + 100 + h, "bajista", h < 5))  # 50 %.
    filas = {f.tramo: f for f in btc.tablas(momentos, repeticiones=100)}
    assert filas["1H alcista"].cambia and filas["1H alcista"].sube_pct == pytest.approx(80)
    assert filas["1H alcista"].resto_pct == pytest.approx(50)

    iguales = [momento(d * 86400 + h, "alcista" if h % 2 else "bajista", h % 4 < 2)
               for d in range(200) for h in range(10)]  # 60 % en los dos.
    assert not any(f.cambia for f in btc.tablas(iguales, repeticiones=100))


def test_informe_tiene_las_dos_partes():
    ops = operar(plana(400))
    momentos = btc.observar(zigzag(3000), PARAMETROS, SIN, 0, 10**9, G, k=2, horizonte=12)
    contexto = {"desde": "2020-01-01", "hasta": "2020-01-02", "precio_inicio": 1.0, "precio_fin": 2.0,
                "comision": 0.0005, "deslizamiento": 0.0001}
    texto = btc.informe(btc.resumir(ops), momentos, btc.tablas(momentos, 50), contexto)
    assert "## 1. Economía del activo" in texto and "## 2. Liquidez, estructura y movimiento" in texto
