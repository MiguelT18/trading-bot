"""Pruebas de la revisión a ciegas."""

from itertools import pairwise

from src.backtest import revision
from src.estrategia.senales import Mercado
from tests.ayudas import PARAMETROS, plana, serie
from tests.test_senales import mercado_aleatorio


def crear(minutos):
    parametros = {**PARAMETROS, "velas_rango": 20}
    return Mercado(minutos, serie(plana(1000), paso=86400), parametros)


def test_los_momentos_estan_separados_y_se_repiten_con_la_misma_semilla():
    mercado = crear(mercado_aleatorio(40000))
    casos = revision.elegir_momentos(mercado, 20, 1)
    assert casos == revision.elegir_momentos(mercado, 20, 1)
    assert len(casos) == 20
    assert all(c >= revision.HISTORIA_MINIMA for c in casos)
    assert all(b - a >= revision.SEPARACION for a, b in pairwise(casos))


def test_los_graficos_no_cambian_con_lo_que_pasa_despues():
    minutos = mercado_aleatorio(40000)
    completo = crear(minutos)
    casos = revision.elegir_momentos(completo, 4, 1)
    # Incluye días posteriores a los casos, que no deben dibujarse.
    diarias = serie(*[plana(1000 + i) for i in range(60)], paso=86400)
    for indice in casos:
        cortado = crear(minutos[:indice])
        momento = minutos[indice].epoch
        pasadas = [d for d in diarias if d.epoch + 86400 <= momento]
        assert revision.graficos_hasta_entrar(
            completo, "BOOM500", indice, diarias
        ) == revision.graficos_hasta_entrar(cortado, "BOOM500", indice, pasadas)


def test_cada_caso_pide_tendencia_y_guarda_sus_medidas():
    mercado = crear(mercado_aleatorio(40000))
    diarias = serie(*[plana(1000 + i) for i in range(60)], paso=86400)
    indice = revision.elegir_momentos(mercado, 1, 1)[0]
    html = revision.graficos_hasta_entrar(mercado, "BOOM500", indice, diarias)
    for campo in revision.CAMPOS:
        assert f'data-campo="{campo}"' in html
    assert "type=\"radio\"" not in html
    filas = revision.medir_caso(mercado, "BOOM500", indice, diarias)
    assert len(filas) == 7 * 6
    assert len(revision.CAMPOS) == 14
    for campo in revision.DESCRIPCIONES:
        assert f'data-campo="{campo}"' in html
    assert html.count("<textarea") == 7  # Una descripción por temporalidad.
    assert {"id", "tf", "n", "fuerza", "eficiencia", "r2"} == set(filas[0])
    assert filas[0]["id"].startswith("BOOM500-")


def test_la_pagina_permite_guardar_una_copia_con_las_respuestas():
    mercado = crear(mercado_aleatorio(40000))
    diarias = serie(*[plana(1000 + i) for i in range(60)], paso=86400)
    casos = revision.elegir_momentos(mercado, 1, 1)
    html = revision.pagina("BOOM500", mercado, casos, diarias, 1)
    assert 'id="copia"' in html
    # El hueco de las respuestas va antes del guion que lo lee.
    assert html.index('id="guardado"') < html.index("const SEMILLA")
    # En el navegador debe quedar la barra: sin ella, "<" no se escapa.
    assert r'.replace(/</g, "\\u003c")' in html


def test_no_se_sobrescriben_las_respuestas_guardadas(tmp_path):
    archivo = tmp_path / "revision.html"
    hueco = '<script type="application/json" id="guardado">{}</script>'
    archivo.write_text(hueco.format('{"copia": "", "datos": {}}'), encoding="utf-8")
    assert revision.apartar_respuestas(archivo) is None
    archivo.write_text(hueco.format('{"copia": 5, "datos": {"a": {}}}'), encoding="utf-8")
    apartada = revision.apartar_respuestas(archivo)
    assert apartada.name == "revision-respondida-5.html"
    assert apartada.exists() and not archivo.exists()
