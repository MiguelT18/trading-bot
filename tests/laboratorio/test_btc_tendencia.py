"""Pruebas del control de tendencia (E8.13), con datos inventados."""

from nexa.laboratorio import btc_tendencia as tendencia
from nexa.laboratorio.btc_datos import Hora
from nexa.laboratorio.btc_reglas import Operacion, Resultado, Ventana


def test_subida_solo_en_cierres_de_4h_con_precio_por_encima():
    def hora(epoch, ret):
        return Hora(epoch, {"ret_24h": ret}, None, 0.0)

    horas = [hora(14400, 0.1), hora(18000, 1.0), hora(28800, -0.1), hora(43200, 0.0), hora(57600, None)]
    assert tendencia.con_subida(horas) == {14400}


def test_la_base_solo_usa_cierres_con_subida():
    tabla = {(e, 1, 2): Resultado(e + 1, r, r, False) for e, r in ((100, -1.0), (200, 0.0), (300, 1.0))}
    op = Operacion(300, 301, 1, 1.0, 1.0, True, tendencia.btc_publico.VARIANTE)
    control = tendencia.comparar([op], tabla, {100}, [Ventana(0, 0, 1000)], series=20)
    assert (control.senal, control.base, control.percentil_95, control.supera) == (1.0, -1.0, -1.0, 100.0)


def test_criterio_exige_las_tres():
    bueno = tendencia.Control(10, 0.1, 0.0, 0.05, 95.0)
    assert all(ok for _, ok in tendencia.criterio(bueno))
    assert not tendencia.criterio(bueno._replace(supera=94.9))[0][1]
    assert not tendencia.criterio(bueno._replace(senal=-0.1))[1][1]
    assert not tendencia.criterio(bueno._replace(base=0.1))[2][1]
