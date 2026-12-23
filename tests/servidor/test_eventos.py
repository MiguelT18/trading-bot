"""Pruebas de los próximos eventos macro que ven Nexa y la app."""

from nexa.mercado.macro import Evento, a_utc, cargar, proximos

DIA = 86_400


def test_da_los_de_la_semana_y_el_recien_publicado():
    eventos = [Evento(0, "ipc"), Evento(10 * DIA, "empleo"), Evento(12 * DIA, "fomc"), Evento(30 * DIA, "ipc")]
    assert [e["tipo"] for e in proximos(eventos, 10 * DIA + 1800)] == ["empleo", "fomc"]
    assert [e["tipo"] for e in proximos(eventos, 10 * DIA + 3601)] == ["fomc"]


def test_sin_nada_cerca_da_el_siguiente():
    assert [e["hora"] for e in proximos([Evento(30 * DIA, "ipc")], 0)] == [30 * DIA]
    assert proximos([Evento(0, "ipc")], 2 * DIA) == []


def test_el_calendario_tiene_inflacion_y_empleo_de_todo_2027():
    de_2027 = [e for e in cargar() if a_utc("2027-01-01", "00:00") <= e.epoch < a_utc("2028-01-01", "00:00")]
    assert sum(e.tipo == "ipc" for e in de_2027) == 12 and sum(e.tipo == "empleo" for e in de_2027) == 12
