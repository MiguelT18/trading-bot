"""Ninguna prueba puede usar el contador de cupo real del chat."""

from pathlib import Path

import pytest

from nexa.chat.cupo import Cupo

CUPO_REAL = (Path(__file__).parents[1] / "datos" / "chat" / "cupo.json").resolve()


@pytest.fixture(autouse=True)
def sesiones_temporales(tmp_path, monkeypatch):
    """Ninguna prueba toca las sesiones recordadas del equipo."""
    monkeypatch.setenv("NEXA_SESIONES", str(tmp_path / "sesiones_de_prueba.json"))


@pytest.fixture(autouse=True)
def cupo_temporal(tmp_path, monkeypatch):
    """Desvía el cupo y falla si algo de la prueba intenta escribir el real.

    Se vigila la escritura, no el contenido: la app abierta en este equipo puede cambiarlo mientras se prueba.
    """
    monkeypatch.setenv("NEXA_CUPO", str(tmp_path / "cupo_de_prueba.json"))
    guardar, intentos = Cupo._guardar, []

    def vigilado(cupo, datos):
        if cupo.archivo.resolve() == CUPO_REAL:
            intentos.append(datos)
            raise AssertionError("Una prueba intenta escribir en datos/chat/cupo.json")
        guardar(cupo, datos)

    monkeypatch.setattr(Cupo, "_guardar", vigilado)
    yield tmp_path / "cupo_de_prueba.json"
    assert not intentos, "Una prueba intentó escribir en datos/chat/cupo.json"
