"""Pruebas del cupo por proveedor: minuto, día según su zona horaria, ventana de 24 h y pausa."""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from nexa.chat.cupo import Cupo

PACIFICO = "America/Los_Angeles"


def hora(texto, zona="UTC"):
    return datetime.fromisoformat(texto).replace(tzinfo=ZoneInfo(zona)).timestamp()


@pytest.fixture
def reloj():
    return [hora("2026-12-22 12:00")]


@pytest.fixture
def cupo(tmp_path, reloj):
    return Cupo(tmp_path / "chat" / "cupo.json", lambda: reloj[0])


def test_cada_proveedor_tiene_su_cupo_y_se_recuerda_tras_reiniciar(cupo, reloj):
    assert [cupo.reservar("a", 10, 2, "UTC") for _ in range(3)] == [None, None, "cupo_dia"]
    assert cupo.reservar("b", 10, 2, "UTC") is None
    reiniciado = Cupo(cupo.archivo, lambda: reloj[0])
    assert reiniciado.reservar("a", 10, 2, "UTC") == "cupo_dia"


def test_el_cupo_por_minuto_se_renueva(cupo, reloj):
    assert [cupo.reservar("a", 2, 100, "UTC") for _ in range(3)] == [None, None, "cupo_minuto"]
    reloj[0] += 60
    assert cupo.reservar("a", 2, 100, "UTC") is None


@pytest.mark.parametrize("zona, antes, despues", [
    ("UTC", "2026-12-22 23:59", "2026-12-23 00:01"),
    (PACIFICO, "2026-12-22 23:59", "2026-12-23 00:01"),
    (PACIFICO, "2027-06-22 23:59", "2027-06-23 00:01"),  # En horario de verano también.
])
def test_el_dia_se_renueva_a_la_medianoche_de_su_zona(cupo, reloj, zona, antes, despues):
    reloj[0] = hora(antes, zona)
    assert cupo.reservar("a", 10, 1, zona) is None and cupo.reservar("a", 10, 1, zona) == "cupo_dia"
    reloj[0] = hora(despues, zona)
    assert cupo.reservar("a", 10, 1, zona) is None


def test_la_medianoche_utc_no_renueva_el_dia_del_pacifico(cupo, reloj):
    reloj[0] = hora("2026-12-22 23:59")
    assert cupo.reservar("a", 10, 1, PACIFICO) is None
    reloj[0] = hora("2026-12-23 00:01")
    assert cupo.reservar("a", 10, 1, PACIFICO) == "cupo_dia"


def test_con_ventana_de_24_horas_no_hay_medianoche(cupo, reloj):
    reloj[0] = hora("2026-12-22 23:59")
    assert cupo.reservar("a", 10, 1, "24h") is None
    reloj[0] += 86_399
    assert cupo.reservar("a", 10, 1, "24h") == "cupo_dia"
    reloj[0] += 1
    assert cupo.reservar("a", 10, 1, "24h") is None


def test_un_reloj_que_retrocede_no_regala_cupo(cupo, reloj):
    assert cupo.reservar("a", 10, 1, "UTC") is None
    reloj[0] -= 86_400
    assert cupo.reservar("a", 10, 1, "UTC") == "cupo_dia"


def test_la_pausa_no_gasta_y_termina(cupo, reloj):
    cupo.pausar("a", 300)
    assert cupo.reservar("a", 10, 1, "UTC") == "pausa" and cupo.reservar("b", 10, 1, "UTC") is None
    reloj[0] += 300
    assert cupo.reservar("a", 10, 1, "UTC") is None


def test_guarda_quien_contesto_y_aguanta_un_archivo_estropeado(cupo):
    assert cupo.ultimo() is None
    cupo.archivo.parent.mkdir(parents=True)
    cupo.archivo.write_text('{"proveedores": "roto"}', encoding="utf-8")
    assert cupo.reservar("a", 10, 1, "UTC") is None
    cupo.anotar("a", "modelo")
    assert cupo.ultimo() == {"proveedor": "a", "modelo": "modelo"}
    assert cupo.reservar("a", 10, 1, "UTC") == "cupo_dia"  # Anotar no borra la cuenta.
