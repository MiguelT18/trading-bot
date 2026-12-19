"""Pruebas de la señal del público en 4H (E8.12), con datos inventados."""

from nexa.laboratorio import btc_publico as publico
from nexa.laboratorio.btc_datos import Hora
from nexa.laboratorio.btc_reglas import Operacion
from nexa.mercado.velas import Vela


def hora(epoch, percentil):
    return Hora(epoch, {"pct_cuentas": percentil}, None, 0.0)


def test_compra_solo_al_cierre_de_4h_y_con_el_publico_muy_corto():
    horas = [hora(14400, 0.19), hora(18000, 0.0), hora(28800, 0.2), hora(43200, None), hora(57600, 0.0)]
    assert publico.senales(horas) == [(14400, 1), (57600, 1)]


def test_rango_de_4h_al_cierre():
    datos = [Vela(i * 300, 100, 100 + i // 48 + 1, 100, 100) for i in range(48 * 3)]
    puntos = publico.puntos(datos, ventana=2)
    assert [p.momento for p in puntos] == [14400, 28800, 43200]
    assert puntos[2].rango == 2.5  # Mediana de las dos últimas velas de 4H cerradas, incluida la actual.


def test_resumen_por_anio():
    def op(epoch, r):
        return Operacion(epoch, epoch + 1, 1, r, r, r > 0, publico.VARIANTE)

    assert publico.por_anio([op(0, 1.0), op(100, -0.5), op(40_000_000, 2.0)]) == [("1970", 2, 0.5), ("1971", 1, 2.0)]


def test_una_sola_variante_con_umbral_del_99():
    assert publico.VARIANTES_PREVIAS + 1 == 63 and publico.STOP == 2
