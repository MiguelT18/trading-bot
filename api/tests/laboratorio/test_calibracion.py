"""Pruebas de la calibración con las marcas de Miguel."""

from zentora.analisis.medidas import Medidas, direccion
from zentora.laboratorio.calibracion import calibrar, informe


def test_recupera_la_ventana_y_el_umbral_que_explican_las_marcas():
    etiquetas, medidas = {}, {}
    for caso in range(40):
        fuerza = (caso % 9 - 4) / 4  # De -1 a 1.
        etiquetas[str(caso)] = direccion(fuerza, 0.5)
        for n in (12, 20, 30, 48, 60, 90):
            # Solo la ventana de 20 velas tiene la información; las demás, nada.
            medidas[str(caso), n] = Medidas(fuerza if n == 20 else 0.0, 0.0, 0.0)
    resultado = calibrar(etiquetas, medidas)
    assert resultado["n"] == 20
    assert resultado["prueba"] == 1


def test_avisa_si_hay_pocas_marcas():
    lineas = informe([{"id": "a", "1H_dir": "alcista"}], [
        {"tf": "1H", "id": "a", "n": "12", "fuerza": "1", "eficiencia": "1", "r2": "1"}
    ])
    assert lineas[0].startswith("1H: 1 marcadas; hacen falta")
