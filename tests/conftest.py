"""Ninguna prueba puede usar ni cambiar el contador de cupo real del chat."""

from pathlib import Path

import pytest

CUPO_REAL = Path(__file__).parents[1] / "datos" / "chat" / "cupo.json"


def _contenido() -> bytes | None:
    return CUPO_REAL.read_bytes() if CUPO_REAL.is_file() else None


@pytest.fixture(autouse=True)
def cupo_temporal(tmp_path, monkeypatch):
    monkeypatch.setenv("NEXA_CUPO", str(tmp_path / "cupo_de_prueba.json"))
    antes = _contenido()
    yield tmp_path / "cupo_de_prueba.json"
    assert _contenido() == antes, "Una prueba ha escrito en datos/chat/cupo.json"
