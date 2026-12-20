import json
from datetime import date

import pytest

from nexa.mercado import diarios

FIN = date(2024, 12, 31)


def test_recortar_quita_lo_posterior_al_fin_y_los_cierres_no_positivos():
    serie = [(date(2025, 1, 1), 1.0), (date(2024, 1, 2), 2.0), (date(2020, 4, 20), -37.6)]
    assert diarios.recortar(serie, FIN) == [(date(2024, 1, 2), 2.0)]


def test_leer_fed_entiende_los_dos_formatos_y_salta_sin_dato():
    pagina = (
        '<thead><tr><th id="h1">Date</th><th id="h2">Rate</th></tr></thead>'
        '<tr><th id="a">&nbsp;4-<ABBR title="January">Jan-</ABBR>71&nbsp;</th>'
        '<td headers="b">&nbsp;357.7300&nbsp;</td></tr>'
        '<tr>\n<th id="r1"> 3-JAN-00 </th>\n<td headers="a2">  101.7 </td>\n</tr>'
        '<tr><th id="r2"> 17-JAN-00 </th><td>ND</td></tr>'
    )
    assert diarios.leer_fed(pagina) == [(date(1971, 1, 4), 357.73), (date(2000, 1, 3), 101.7)]


def test_yahoo_usa_la_fecha_de_la_plaza_y_salta_los_vacios():
    cuerpo = {"chart": {"result": [{
        "meta": {"gmtoffset": 32400},
        "timestamp": [-86400, 1704150000, 1704236400],
        "indicators": {"quote": [{"close": [1.0, None, 3.0]}]},
    }]}}
    serie = diarios.yahoo("^N225", FIN, lambda url: json.dumps(cuerpo).encode())
    assert serie == [(date(1969, 12, 31), 1.0), (date(2024, 1, 3), 3.0)]


def test_yahoo_no_adelanta_un_dia_los_futuros_en_verano():
    # Medianoche de Nueva York en verano (04:00 UTC) con el desfase de invierno.
    cuerpo = {"chart": {"result": [{
        "meta": {"gmtoffset": -18000},
        "timestamp": [1365998400],
        "indicators": {"quote": [{"close": [1361.0]}]},
    }]}}
    serie = diarios.yahoo("GC=F", FIN, lambda url: json.dumps(cuerpo).encode())
    assert serie == [(date(2013, 4, 15), 1361.0)]


def test_binance_pide_por_paginas_hasta_el_fin():
    pedidas = []

    def obtener(url):
        pedidas.append(url)
        return json.dumps([[1502928000000, 0, 0, 0, "10"]] if len(pedidas) == 1 else []).encode()

    assert diarios.binance("BTCUSDT", FIN, obtener) == [(date(2017, 8, 17), 10.0)]
    assert "endTime=1735689599999" in pedidas[0]
    assert "startTime=1503014400000" in pedidas[1]


def test_descargar_no_guarda_la_reserva_y_cargar_tampoco_la_lee(tmp_path):
    pagina = b"<th>31-DEC-24</th><td>1.5</td><th>2-JAN-25</th><td>9.9</td>"
    mercados = {"EURUSD": {"fuente": "fed", "codigo": "eu"}}
    assert diarios.descargar(tmp_path, mercados, FIN, lambda url: pagina) == []
    assert "2025" not in diarios.ruta(tmp_path, "EURUSD").read_text(encoding="utf-8")
    diarios.ruta(tmp_path, "EURUSD").write_text("fecha,cierre\n2024-12-31,1.5\n2025-01-02,9.9\n")
    assert diarios.cargar(tmp_path, "EURUSD", FIN) == [(FIN, 1.5)]


def test_un_mercado_sin_datos_se_informa(tmp_path):
    fallos = diarios.descargar(
        tmp_path, {"X": {"fuente": "fed", "codigo": "eu"}}, FIN, lambda url: None
    )
    assert fallos == ["X: sin datos"]


def test_cargar_sin_archivo_dice_que_hacer(tmp_path):
    with pytest.raises(SystemExit, match="descargar-multiactivo"):
        diarios.cargar(tmp_path, "X", FIN)
