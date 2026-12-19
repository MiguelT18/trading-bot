"""Pruebas de los filtros de descarte."""

import pytest
from zentora.analisis.filtros import FILTROS, aplicar
from zentora.analisis.liquidez import Barrida

PARAMETROS_FILTROS = {"fuerza_minima": 0.6, "eficiencia_lateral": 0.08, "eficiencia_perfecta": 0.8}


def senal(**cambios):
    from zentora.analisis.senales import Senal

    datos = {
        "momento": 0, "indice": 0, "entrada": 1000.0, "stop": 998.0, "objetivo": 1004.0,
        "intravela": False, "tendencia_1h": "a_favor", "tendencia_15m": "a_favor",
        "barrida": Barrida(0, 999, 1, 998.5, 1, (), False), "cambio": None,
    }
    return Senal(**{**datos, **cambios})


def test_una_senal_buena_no_se_descarta_con_ningun_filtro():
    buena = senal(fuerza_1h=1.0, eficiencia_15m=0.3, eficiencia_retroceso=0.4)
    assert aplicar([buena], list(FILTROS), PARAMETROS_FILTROS) == [buena]


@pytest.mark.parametrize(
    ("filtro", "descartada", "buena"),
    [
        ("fuerza_debil", {"fuerza_1h": 0.59}, {"fuerza_1h": 0.6}),
        ("fuerza_debil", {"fuerza_1h": -1.5}, {"fuerza_1h": 1.5}),  # En contra también es débil.
        ("lateral", {"eficiencia_15m": 0.079}, {"eficiencia_15m": 0.08}),
        ("pullback_perfecto", {"eficiencia_retroceso": 0.8}, {"eficiencia_retroceso": 0.79}),
        ("pullback_perfecto", {"eficiencia_retroceso": 0.8}, {"eficiencia_retroceso": None}),
        ("4h_en_contra", {"tendencia_4h": "en_contra"}, {"tendencia_4h": "sin_tendencia"}),
        ("4h_en_contra", {"tendencia_4h": "en_contra"}, {"tendencia_4h": "a_favor"}),
    ],
)
def test_cada_filtro_descarta_su_caso_y_deja_pasar_el_resto(filtro, descartada, buena):
    mala, ok = senal(**descartada), senal(**buena)
    assert aplicar([mala, ok], [filtro], PARAMETROS_FILTROS) == [ok]


def test_sin_filtros_activos_no_se_descarta_nada():
    mala = senal(fuerza_1h=-5.0, eficiencia_15m=0.0, tendencia_4h="en_contra")
    assert aplicar([mala], [], PARAMETROS_FILTROS) == [mala]


def test_los_filtros_se_suman():
    solo_lateral = senal(eficiencia_15m=0.0)
    solo_4h = senal(tendencia_4h="en_contra")
    ok = senal()
    assert aplicar([solo_lateral, solo_4h, ok], ["lateral"], PARAMETROS_FILTROS) == [solo_4h, ok]
    assert aplicar([solo_lateral, solo_4h, ok], ["lateral", "4h_en_contra"], PARAMETROS_FILTROS) == [ok]


def test_un_filtro_desconocido_es_un_error():
    with pytest.raises(ValueError, match="inventado"):
        aplicar([senal()], ["inventado"], PARAMETROS_FILTROS)


def test_el_backtest_aplica_los_filtros_activos():
    from zentora.analisis.senales import Mercado
    from zentora.laboratorio.informe import evaluar
    from zentora.laboratorio.simulador import Costes

    from tests.analisis.test_senales import mercado_aleatorio
    from tests.ayudas import PARAMETROS, REGLAS

    mercado = Mercado(mercado_aleatorio(6000), {**PARAMETROS, "velas_rango": 20})
    costes = {"BOOM500": Costes(1, 0.5, 0.0, 0.0, (1,) * 7, 0.2, 0.01, 190)}
    tramos = {
        "entrenamiento": ["1970-01-01", "1970-01-03"],
        "validacion": ["1970-01-03", "1970-01-04"],
        "reserva": ["1970-01-04", "1970-01-05"],
    }

    def senales(activos):
        config = {
            "estrategia": {"filtros_activos": activos, "filtros": {**PARAMETROS_FILTROS, "fuerza_minima": 1e9}},
            "backtest": {"tramos": tramos},
            "riesgo": REGLAS,
        }
        filas, _ = evaluar({"BOOM500": mercado}, costes, config, ("entrenamiento", "validacion"))
        return sum(f["senales"] for f in filas)

    assert senales([]) > 0
    assert senales(["fuerza_debil"]) == 0  # Con ese umbral nada es suficientemente fuerte.
