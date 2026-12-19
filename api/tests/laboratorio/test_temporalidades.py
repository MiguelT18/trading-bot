"""Pruebas de la comparación de tendencia entre temporalidades."""

from zentora.laboratorio.temporalidades import TEMPORALIDADES, analizar, mostrar
from zentora.mercado.velas import Vela, agrupar

HORA = 3600


def _datos(pendiente: float, horas: int = 240):
    """Un activo que sube (o baja) de forma recta, con velas de 1 minuto y diarias."""
    minuto = [
        Vela(i * 60, p, p + 1, p - 1, p)
        for i in range(horas * 60)
        for p in [100 + pendiente * i]
    ]
    datos = {nombre: agrupar(minuto, g) for nombre, g in TEMPORALIDADES if g not in (60, 86400)}
    datos["1m"] = minuto
    datos["1D"] = agrupar(minuto, 86400)
    return datos


def test_una_subida_recta_coincide_en_todas_las_temporalidades():
    resumen = analizar("PRUEBA", _datos(0.5), n=3, paso_horas=3)
    assert resumen.muestras > 0
    assert all(valor == 1 for valor in resumen.pares.values())
    assert all(valor == 1 for valor in resumen.con_mayoria.values())
    assert all(er > 0.99 for _, er, _ in resumen.medias.values())


def test_sin_datos_suficientes_no_hay_muestras():
    resumen = analizar("PRUEBA", _datos(0.5, horas=2), n=20)
    assert resumen.muestras == 0


def test_el_texto_nombra_el_activo_y_las_seis_temporalidades():
    texto = "\n".join(mostrar(analizar("BOOM500", _datos(0.5), n=3, paso_horas=3)))
    assert "BOOM500" in texto
    assert all(nombre in texto for nombre, _ in TEMPORALIDADES)
