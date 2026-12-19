from datetime import UTC, date, datetime

import pytest

from nexa.laboratorio.tramos import a_epoch, contiene, gastar_reserva, limites

TRAMOS = {
    "entrenamiento": [date(2026, 1, 1), date(2026, 1, 7)],
    "validacion": [date(2026, 1, 7), date(2026, 1, 9)],
    "reserva": [date(2026, 1, 9), date(2026, 1, 11)],
}


def configuracion(**cambios):
    return {"backtest": {"tramos": {**TRAMOS, **cambios}}}


def test_las_fechas_se_leen_como_utc_a_medianoche():
    assert a_epoch(date(2026, 1, 1)) == int(datetime(2026, 1, 1, tzinfo=UTC).timestamp())
    assert a_epoch("2026-01-01") == a_epoch(date(2026, 1, 1))


def test_cada_momento_cae_en_un_solo_tramo():
    fechas = limites(configuracion())
    for dia in range(1, 11):
        momento = a_epoch(date(2026, 1, dia)) + 3600
        assert sum(contiene(fechas[t], momento) for t in fechas) == 1
    # El fin de un tramo es el inicio del siguiente: no pertenece al primero.
    corte = a_epoch(date(2026, 1, 7))
    assert not contiene(fechas["entrenamiento"], corte)
    assert contiene(fechas["validacion"], corte)
    assert contiene(fechas["entrenamiento"], corte - 1)


@pytest.mark.parametrize(
    "cambios",
    [
        {"validacion": [date(2026, 1, 8), date(2026, 1, 9)]},  # Hueco tras el entrenamiento.
        {"validacion": [date(2026, 1, 6), date(2026, 1, 9)]},  # Se solapa.
        {"reserva": [date(2026, 1, 11), date(2026, 1, 9)]},  # Vacío.
    ],
)
def test_los_tramos_deben_seguirse_sin_huecos_ni_solapes(cambios):
    with pytest.raises(ValueError):
        limites(configuracion(**cambios))


def test_faltan_tramos():
    config = configuracion()
    del config["backtest"]["tramos"]["reserva"]
    with pytest.raises(ValueError):
        limites(config)


def test_la_reserva_solo_se_puede_mirar_una_vez(tmp_path):
    gastar_reserva(tmp_path, datetime(2026, 12, 20, tzinfo=UTC))
    with pytest.raises(SystemExit, match="2026-12-20"):
        gastar_reserva(tmp_path)


def test_tramos_de_otra_seccion():
    config = {"binance": {"tramos": {
        "entrenamiento": ["2020-01-01", "2024-03-01"],
        "validacion": ["2024-03-01", "2025-07-01"],
        "reserva": ["2025-07-01", "2026-12-01"],
    }}}
    fechas = limites(config, "binance")
    assert fechas["entrenamiento"][0] == a_epoch("2020-01-01")
    assert fechas["reserva"][1] == a_epoch("2026-12-01")


def test_tramos_de_binance_en_config_yaml():
    from pathlib import Path

    import yaml

    config = yaml.safe_load((Path(__file__).resolve().parents[2] / "config.yaml").read_text(encoding="utf-8"))
    fechas = limites(config, "binance")
    assert fechas["validacion"][1] == fechas["reserva"][0]
