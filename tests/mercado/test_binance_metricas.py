"""Pruebas de la descarga de métricas de Binance (sin red: un servidor inventado)."""

from datetime import date

from nexa.mercado import binance_metricas as metricas
from tests.mercado.test_binance import servidor

CABECERA = ("create_time,symbol,sum_open_interest,sum_open_interest_value,count_toptrader_long_short_ratio,"
            "sum_toptrader_long_short_ratio,count_long_short_ratio,sum_taker_long_short_vol_ratio")


def archivo(dia: str, n: int = 2, repetir: bool = False) -> str:
    filas = [CABECERA]
    for i in range(n):
        filas.append(f"{dia} 00:{5 * i:02d}:00,BTCUSDT,{100 + i},{1000 + i},1.1,1.2,1.3,0.9")
    if repetir:
        filas.append(filas[1])
    return "\n".join(filas) + "\n"


def test_url_y_dias():
    assert metricas.url_metricas("BTCUSDT", date(2021, 12, 1)) == (
        "https://data.binance.vision/data/futures/um/daily/metrics/BTCUSDT/BTCUSDT-metrics-2021-12-01.zip"
    )
    assert metricas.dias("2024-02-28", date(2024, 3, 2)) == [date(2024, 2, 28), date(2024, 2, 29), date(2024, 3, 1)]


def test_lee_metricas_con_medidas_vacias(tmp_path):
    texto = (archivo("2021-12-01") + '2021-12-01 00:10:00,BTCUSDT,102,1002,"","",1.3,""\n'
             + "2021-12-01 00:15:00,BTCUSDT,,,,,,\n")
    lista = metricas.leer_metricas(texto)
    assert lista == [
        metricas.Metrica(1638316800, 100.0, 1000.0, 1.1, 1.2, 1.3, 0.9),
        metricas.Metrica(1638317100, 101.0, 1001.0, 1.1, 1.2, 1.3, 0.9),
        metricas.Metrica(1638317400, 102.0, 1002.0, None, None, 1.3, None),
    ]
    ruta = tmp_path / "m.csv"
    metricas.guardar(ruta, lista)
    assert metricas.cargar(ruta) == lista


def test_descarga_quita_duplicados_y_no_repite(tmp_path):
    archivos = {
        metricas.url_metricas("BTCUSDT", date(2021, 12, 1)): archivo("2021-12-01", repetir=True),
        metricas.url_metricas("BTCUSDT", date(2021, 12, 2)): archivo("2021-12-02", 3),
    }
    obtener = servidor(archivos)
    fallos = metricas.descargar(tmp_path, "BTCUSDT", "2021-12-01", date(2021, 12, 3), obtener, 2, lambda _: None, 1)
    assert fallos == []
    guardadas = metricas.cargar(metricas.ruta_metricas(tmp_path, "BTCUSDT"))
    assert len(guardadas) == 5 and [m.epoch for m in guardadas] == sorted(m.epoch for m in guardadas)
    otra = servidor(archivos)
    metricas.descargar(tmp_path, "BTCUSDT", "2021-12-01", date(2021, 12, 3), otra, 2, lambda _: None)
    assert otra.pedidas == []


def test_un_dia_que_falta_no_para_la_descarga_pero_varios_si(tmp_path):
    archivos = {metricas.url_metricas("BTCUSDT", date(2021, 12, 2)): archivo("2021-12-02")}
    fallos = metricas.descargar(tmp_path, "BTCUSDT", "2021-12-01", date(2021, 12, 3), servidor(archivos), 2,
                                lambda _: None)
    assert len(fallos) == 1 and fallos[0].startswith("2021-12-01")
    fallos = metricas.descargar(tmp_path / "otro", "BTCUSDT", "2021-12-01", date(2021, 12, 10), servidor({}), 2,
                                lambda _: None)
    assert fallos[-1].startswith("Detenido") and len(fallos) == 4
