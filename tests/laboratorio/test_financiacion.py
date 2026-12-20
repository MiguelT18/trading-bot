"""Pruebas del cobro de la financiación (E10.1), con cuentas a mano."""

import json
from datetime import UTC, datetime

import pytest

from nexa.laboratorio import financiacion as f
from nexa.mercado import binance, velas
from nexa.mercado import binance_financiacion as datos_binance
from nexa.mercado.binance import Funding
from nexa.mercado.velas import Vela

H8 = f.VELA
GRATIS = f.Costes(0, 0, 0)


def serie(*cierres, apertura=100.0):
    anteriores = (apertura, *cierres)
    return [Vela(i * H8, a, max(a, c), min(a, c), c) for i, (a, c) in enumerate(zip(anteriores, cierres, strict=False))]


def test_cubierto_solo_cobra_la_financiacion():
    precios = serie(101.0, 102.0)
    cobros = [Funding(0, 0.5), Funding(H8, 0.001), Funding(2 * H8, -0.0005)]
    r = f.simular(precios, precios, cobros, GRATIS, 0.05)
    # El cobro de la apertura no cuenta; 0,005 monedas × (101×0,001 − 102×0,0005).
    assert r.financiacion == pytest.approx(0.005 * (0.101 - 0.051))
    assert r.curva[-1][1] == pytest.approx(1 + r.financiacion)
    assert r.base == pytest.approx(0) and r.reequilibrios == 0


def test_los_costes_de_entrar_y_salir():
    plano = serie(100.0)
    r = f.simular(plano, plano, [], f.Costes(0.001, 0.0005, 0.0001), 0.05)
    # Nominal 0,5 por pata, dos veces: comisiones 0,0015 y deslizamiento 0,0002.
    assert r.comisiones == pytest.approx(0.0015)
    assert r.deslizamiento == pytest.approx(0.0002)
    assert r.curva[-1][1] == pytest.approx(1 - 0.0017)


def test_la_diferencia_entre_contado_y_futuros_cuenta():
    contado = serie(100.0)
    perpetuo = serie(99.0, apertura=101.0)  # Se vende con prima y se recompra con descuento.
    r = f.simular(contado, perpetuo, [], GRATIS, 0.05)
    assert r.base == pytest.approx(0.005 * 2)


def test_reequilibra_al_pasar_del_cinco_por_ciento():
    poco = serie(102.0, 102.0)  # 0,51 frente a 0,49: 4 %.
    assert f.simular(poco, poco, [], GRATIS, 0.05).reequilibrios == 0
    mucho = serie(110.0, 110.0)
    r = f.simular(mucho, mucho, [], f.Costes(0.001, 0.0005, 0), 0.05)
    assert r.reequilibrios == 1
    # Entrada 0,00075; reequilibrio de 0,005 − 1/220 monedas a 110.
    cambio = 0.005 - (1 - 0.00075) / 220
    assert r.comisiones == pytest.approx(0.00075 + cambio * 110 * 0.0015 + (0.005 - cambio) * 110 * 0.0015)


def test_un_hueco_se_salta_y_su_cobro_pasa_a_la_siguiente_vela():
    contado = serie(100.0, 100.0, 100.0)
    perpetuo = [contado[0], contado[2]]
    r = f.simular(contado, perpetuo, [Funding(2 * H8, 0.01)], GRATIS, 0.05)
    assert len(r.curva) == 3 and r.financiacion == pytest.approx(0.005)


def test_combinar_reparte_a_partes_iguales():
    assert f.combinar([[(0, 1.0), (1, 1.2)], [(0, 1.0), (2, 0.9)]]) == [
        (0, 1.0), (1, pytest.approx(1.1)), (2, pytest.approx(1.05))
    ]


def test_medidas_con_cuentas_a_mano():
    def dia(anio, mes, d):
        return int(datetime(anio, mes, d, tzinfo=UTC).timestamp())

    curva = [(dia(2020, 1, 1), 1.0), (dia(2020, 4, 1), 1.1), (dia(2020, 7, 1), 0.99), (dia(2021, 1, 1), 1.089)]
    m = f.medidas(curva)
    # Las 00:00 del 1 de abril cierran el primer trimestre.
    assert (m["positivos"], m["numero"]) == (2, 3)
    assert m["caida"] == pytest.approx(0.1)
    assert m["anual"] == pytest.approx(1.089 ** (365.25 / 366) - 1)
    assert m["por_anio"] == [(2020, pytest.approx(0.089))]


def test_aprueba_solo_si_cumple_todo():
    criterio = {"minimo_anual": 0.04, "minimo_sharpe": 1.0, "maxima_caida": 0.1, "minimo_trimestres": 0.7}
    justo = {"anual": 0.04, "sharpe": 1.0, "caida": 0.1, "trimestres": 0.7, "positivos": 14, "numero": 20}
    assert all(fila[3] for fila in f.veredicto(justo, criterio))
    for clave, mal in (("anual", 0.039), ("sharpe", 0.99), ("caida", 0.101), ("trimestres", 0.65)):
        assert sum(not fila[3] for fila in f.veredicto(justo | {clave: mal}, criterio)) == 1


CONFIG = {
    "financiacion": {
        "mercados": ["BTCUSDT"], "desde": "2024-12", "hasta": "2024-12", "comision_contado": 0.001,
        "comision_futuros": 0.0005, "deslizamiento": 0.0001, "desbalance": 0.05, "minimo_anual": 0.04,
        "minimo_sharpe": 1.0, "maxima_caida": 0.1, "minimo_trimestres": 0.7,
    }
}


def guardar(raiz, desde, hasta, prefijo, saltar=0):
    """Series planas de 8 h con un cobro positivo en cada vela."""
    inicio, fin = f._limites(desde, hasta)
    momentos = list(range(inicio, fin, H8))[saltar:]
    for tipo in ("contado", "perpetuo"):
        velas.guardar(
            datos_binance.ruta(raiz, "BTCUSDT", tipo, prefijo), [Vela(t, 100, 100, 100, 100) for t in momentos]
        )
    binance.guardar_funding(
        datos_binance.ruta(raiz, "BTCUSDT", "cobros", prefijo), [Funding(t, 0.0003) for t in momentos]
    )


def descarga_falsa(pedidas, saltar=0, fallos=()):
    def descargar(raiz, mercados, desde, hasta, prefijo):
        pedidas.append((desde, hasta))
        if not fallos:
            guardar(raiz, desde, hasta, prefijo, saltar)
        return list(fallos)

    return descargar


def marca(raiz):
    return raiz / "datos" / "resultados" / f.MARCA


def test_el_ensayo_no_descarga_ni_gasta_la_confirmacion(tmp_path):
    guardar(tmp_path, "2024-12", "2024-12", "financiacion")
    pedidas = []
    texto = f.confirmar(tmp_path, CONFIG, descargar=descarga_falsa(pedidas))
    assert "no decide nada" in texto and pedidas == [] and not marca(tmp_path).exists()


def test_la_confirmacion_se_abre_una_sola_vez(tmp_path):
    pedidas = []
    texto = f.confirmar(tmp_path, CONFIG, True, descarga_falsa(pedidas))
    assert pedidas == [("2025-01", "2026-11")]
    assert "Del 2025-01 al 2026-11" in texto and "CONFIRMADA" in texto
    assert json.loads(marca(tmp_path).read_text(encoding="utf-8"))["informe"] == texto
    with pytest.raises(SystemExit, match="ya se miró"):
        f.confirmar(tmp_path, CONFIG, True, descarga_falsa(pedidas))
    assert len(pedidas) == 1


def test_sin_datos_completos_no_se_gasta(tmp_path):
    for mala in (descarga_falsa([], saltar=10), descarga_falsa([], fallos=["BTCUSDT contado: lento"])):
        with pytest.raises(SystemExit, match="No se abre"):
            f.confirmar(tmp_path, CONFIG, True, mala)
        assert not marca(tmp_path).exists()


def test_cambiar_la_configuracion_no_abre_la_confirmacion(tmp_path):
    largo = {"financiacion": CONFIG["financiacion"] | {"hasta": "2025-01"}}
    guardar(tmp_path, "2024-12", "2025-01", "financiacion")
    for orden in (f.ejecutar, f.confirmar):
        with pytest.raises(SystemExit, match="confirmación"):
            orden(tmp_path, largo)


def test_ejecutar_no_mira_lo_posterior_a_su_periodo(tmp_path):
    guardar(tmp_path, "2024-12", "2024-12", "financiacion")
    antes = f.ejecutar(tmp_path, CONFIG)
    guardar(tmp_path, "2024-12", "2025-01", "financiacion")  # El archivo trae un mes de más.
    assert f.ejecutar(tmp_path, CONFIG) == antes
