"""Pruebas de las señales: no pueden usar información posterior."""

import random

from zentora.analisis.estructura import SerieTendencia
from zentora.analisis.senales import (
    Mercado,
    entradas_anticipadas,
    generar,
    vela_pequena,
)

from tests.ayudas import PARAMETROS, serie


def mercado_aleatorio(cantidad, semilla=7):
    azar = random.Random(semilla)
    precio, barras = 1000.0, []
    for _ in range(cantidad):
        cierre = precio + azar.uniform(-1, 1)
        barras.append((precio, max(precio, cierre) + azar.random(),
                       min(precio, cierre) - azar.random(), cierre))
        precio = cierre
    return serie(*barras)


def test_las_senales_no_miran_el_futuro():
    """Con los datos cortados, las señales anteriores al corte son las mismas."""
    minutos = mercado_aleatorio(6000)
    parametros = {**PARAMETROS, "velas_rango": 20}
    completo = Mercado(minutos, parametros)
    cortado = Mercado(minutos[:4000], parametros)
    limite = minutos[3800].epoch
    for entrada in ("directa", "pullback", "anticipada"):
        for objetivo in ("liquidez", "2R"):
            esperadas = [s for s in generar(completo, 300, entrada, objetivo) if s.momento < limite]
            obtenidas = [s for s in generar(cortado, 300, entrada, objetivo) if s.momento < limite]
            assert esperadas, (entrada, objetivo)
            assert obtenidas == esperadas
    assert SerieTendencia(minutos[:4000], 60, 3).en(limite) == SerieTendencia(
        minutos, 60, 3
    ).en(limite)


def test_la_vela_pequena_ignora_los_spikes():
    minutos = serie((100, 101, 99, 99.8), (99.8, 110, 99, 109), (109, 109, 108, 108.6))
    assert round(vela_pequena(minutos, 3, 200), 3) == 0.3


def test_la_orden_anticipada_va_tres_velas_pequenas_antes_de_la_zona():
    minutos = mercado_aleatorio(6000)
    parametros = {**PARAMETROS, "velas_rango": 20}
    mercado = Mercado(minutos, parametros)
    halladas = entradas_anticipadas(mercado, 300)
    assert halladas
    for zona, entrada in halladas:
        inicio = mercado.epochs.index(zona.momento)
        orden = zona.nivel + 3 * vela_pequena(minutos, inicio, 200)
        assert entrada.precio <= orden
        assert minutos[entrada.indice].low <= orden < minutos[entrada.indice - 1].close
        assert zona.extremo < zona.nivel  # El stop va bajo el mínimo anterior.


def test_la_tendencia_por_fuerza_solo_usa_velas_cerradas():
    from zentora.analisis.medidas import SerieDireccion

    subida = serie(*[(i, i + 1, i, i + 1) for i in range(10)], paso=60)
    serie_ = SerieDireccion(subida, 60, 5, 0.3)
    assert serie_.en(subida[3].epoch + 60) == "sin_tendencia"  # Faltan velas para medir.
    assert serie_.en(subida[9].epoch + 60) == "a_favor"
    assert serie_.en(subida[9].epoch + 59) == serie_.en(subida[8].epoch + 60)  # La vela abierta no cuenta.


def test_la_serie_de_direccion_da_las_medidas_de_la_ultima_vela_cerrada():
    from zentora.analisis.medidas import SerieDireccion

    subida = serie(*[(i, i + 1, i, i + 1) for i in range(10)], paso=60)
    serie_ = SerieDireccion(subida, 60, 5, 0.3)
    assert serie_.medidas_en(subida[2].epoch + 60) == (0.0, 0.0, 0.0)  # Faltan velas.
    cerrada = serie_.medidas_en(subida[9].epoch + 60)
    assert cerrada.fuerza > 0 and cerrada.eficiencia == 1.0
    # Con la vela 9 aún abierta se ve lo medido en la 8.
    assert serie_.medidas_en(subida[9].epoch + 59) == serie_.medidas_en(subida[8].epoch + 60)


def test_las_senales_llevan_las_medidas_para_los_filtros():
    parametros = {**PARAMETROS, "velas_rango": 20}
    mercado = Mercado(mercado_aleatorio(6000), parametros)
    pullback = generar(mercado, 300, "pullback", "liquidez")
    assert pullback
    for s in pullback:
        assert s.eficiencia_retroceso is None or 0 <= s.eficiencia_retroceso <= 1
        assert 0 <= s.eficiencia_15m <= 1
        assert s.tendencia_4h in ("a_favor", "en_contra", "sin_tendencia")
    assert any(s.eficiencia_retroceso is not None for s in pullback)
    # Las entradas que no son pullback no tienen retroceso que medir.
    assert all(s.eficiencia_retroceso is None for s in generar(mercado, 300, "directa", "liquidez"))


def senales_con_medidas():
    parametros = {**PARAMETROS, "velas_rango": 20}
    mercado = Mercado(mercado_aleatorio(6000), parametros)
    return mercado, [
        (entrada, s)
        for entrada in ("directa", "pullback", "anticipada")
        for s in generar(mercado, 300, entrada, "liquidez")
    ]


def test_las_medidas_de_los_filtros_son_las_de_la_ultima_vela_cerrada_conocida():
    mercado, senales = senales_con_medidas()
    assert len(senales) > 10
    for entrada, s in senales:
        # La anticipada solo conoce lo ocurrido hasta que se llena la orden; las demás, hasta la barrida.
        conocido = s.momento if entrada == "anticipada" else s.barrida.momento
        assert s.fuerza_1h == mercado.hora.medidas_en(conocido).fuerza
        assert s.eficiencia_15m == mercado.quince.medidas_en(conocido).eficiencia
        assert s.tendencia_4h == mercado.cuatro_horas.en(conocido)
    # Con datos reales (no todo cero) y que cambian de una señal a otra.
    assert len({s.fuerza_1h for _, s in senales}) > 3


def test_el_retroceso_del_pullback_mide_desde_su_maximo_hasta_la_vela_anterior_a_la_entrada():
    from zentora.analisis.senales import eficiencia_de

    mercado, senales = senales_con_medidas()
    medidas = 0
    for entrada, s in (c for c in senales if c[0] == "pullback"):
        if s.eficiencia_retroceso is None:
            continue
        inicio = mercado.epochs.index(s.barrida.momento)
        # El máximo desde la barrida hasta la vela anterior a la entrada (el primero si hay empate).
        tramo = mercado.minutos[inicio : s.indice]
        j_alto = inicio + max(range(len(tramo)), key=lambda k: (tramo[k].high, -k))
        cierres = [v.close for v in mercado.minutos[j_alto : s.indice]]
        assert s.eficiencia_retroceso == eficiencia_de(cierres)
        medidas += 1
    assert medidas > 3


def test_el_cierre_de_la_vela_de_entrada_no_cambia_el_retroceso():
    """Se entra a mitad de vela: su cierre aún no existe y no puede entrar en la medida."""
    mercado, senales = senales_con_medidas()
    pullback = [s for e, s in senales if e == "pullback" and s.eficiencia_retroceso is not None]
    assert pullback
    parametros = {**PARAMETROS, "velas_rango": 20}
    for s in pullback[:5]:
        minutos = list(mercado.minutos)
        vela = minutos[s.indice]
        minutos[s.indice] = vela._replace(close=vela.low)  # Otro cierre posible de esa vela.
        otras = generar(Mercado(minutos, parametros), 300, "pullback", "liquidez")
        iguales = [o for o in otras if o.momento == s.momento and o.entrada == s.entrada]
        assert iguales
        assert iguales[0].eficiencia_retroceso == s.eficiencia_retroceso
