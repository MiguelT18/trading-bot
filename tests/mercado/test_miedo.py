"""Pruebas de la descarga del índice de miedo y codicia, sin red."""

from nexa.mercado import miedo

RESPUESTA = b'{"data": [{"value": "80", "timestamp": "172800"}, {"value": "12", "timestamp": "86400"}]}'


def test_descarga_ordena_y_guarda(tmp_path):
    lista = miedo.descargar(tmp_path, obtener=lambda url: RESPUESTA)
    assert lista == [miedo.Indice(86400, 12), miedo.Indice(172800, 80)]
    assert miedo.cargar(miedo.ruta(tmp_path)) == lista
