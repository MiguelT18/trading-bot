"""Pruebas del calendario macro de EE. UU. (E8.9)."""

from datetime import UTC, datetime

import pytest

from nexa.mercado import macro


def utc(texto: str) -> int:
    return int(datetime.fromisoformat(texto).replace(tzinfo=UTC).timestamp())


def test_horario_de_verano_de_nueva_york():
    assert macro.a_utc("2024-01-11", "08:30") == utc("2024-01-11 13:30")  # Invierno: UTC-5.
    assert macro.a_utc("2024-07-31", "14:00") == utc("2024-07-31 18:00")  # Verano: UTC-4.
    assert macro.a_utc("2024-03-10", "08:30") == utc("2024-03-10 12:30")  # Empieza el 2.º domingo de marzo.
    assert macro.a_utc("2024-03-09", "08:30") == utc("2024-03-09 13:30")
    assert macro.a_utc("2024-11-03", "08:30") == utc("2024-11-03 13:30")  # Termina el 1.er domingo de noviembre.
    assert macro.a_utc("2024-11-02", "08:30") == utc("2024-11-02 12:30")


def test_calendario_del_repositorio():
    eventos = macro.cargar()
    tipos = {t: [e for e in eventos if e.tipo == t] for t in macro.TIPOS}
    assert all(len(lista) > 60 for lista in tipos.values())
    assert eventos == sorted(eventos)
    # Fechas conocidas: IPC del 2024-01-11, empleo del 2024-08-02 y Fed del 2024-09-18.
    assert macro.Evento(utc("2024-01-11 13:30"), "ipc") in eventos
    assert macro.Evento(utc("2024-08-02 12:30"), "empleo") in eventos
    assert macro.Evento(utc("2024-09-18 18:00"), "fomc") in eventos
    # Cada año entre 2020 y 2025 tiene al menos 8 decisiones de la Fed y 11 datos de IPC y de empleo.
    for anio in range(2020, 2026):
        del_anio = [e for e in eventos if datetime.fromtimestamp(e.epoch, UTC).year == anio]
        assert sum(e.tipo == "fomc" for e in del_anio) >= 8
        assert sum(e.tipo == "ipc" for e in del_anio) >= 11 and sum(e.tipo == "empleo" for e in del_anio) >= 11


def test_horas_hasta_y_desde():
    cal = macro.Calendario([macro.Evento(3600, "ipc"), macro.Evento(7200, "fomc")])
    assert cal.horas_hasta(0) == 1.0 and cal.horas_desde(0) is None
    assert cal.horas_hasta(3600) == 1.0 and cal.horas_desde(3600) == 0.0  # Recién publicado.
    assert cal.horas_hasta(7200) is None and cal.horas_desde(9000) == pytest.approx(0.5)
    assert cal.hay_entre(3600, 3601) and not cal.hay_entre(3601, 7200)


def test_tipo_desconocido(tmp_path):
    archivo = tmp_path / "c.csv"
    archivo.write_text("fecha,evento,hora_nueva_york,fuente\n2024-01-01,otro,08:30,x\n", encoding="utf-8")
    with pytest.raises(ValueError):
        macro.cargar(archivo)
