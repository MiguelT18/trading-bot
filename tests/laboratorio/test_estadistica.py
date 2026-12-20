from typing import NamedTuple

import pytest

from nexa.laboratorio.estadistica import limite_inferior


class Op(NamedTuple):
    epoch: int
    r_neto: float


def test_con_menos_de_dos_dias_no_hay_limite():
    assert limite_inferior([]) == limite_inferior([Op(0, 1.0), Op(60, 2.0)]) == float("-inf")


def test_un_resultado_constante_no_tiene_incertidumbre():
    assert limite_inferior([Op(d * 86400, 0.25) for d in range(10)]) == pytest.approx(0.25)


def test_mas_variantes_bajan_el_limite():
    ops = [Op(d * 86400, (d % 5) - 2.0) for d in range(100)]
    assert limite_inferior(ops, 4) < limite_inferior(ops, 1) < 0
