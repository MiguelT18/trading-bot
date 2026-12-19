"""Pruebas de la revisión a ciegas."""

import re
from datetime import UTC, datetime
from itertools import pairwise

import pytest
from zentora.analisis.senales import Mercado
from zentora.laboratorio import revision

from tests.analisis.test_senales import mercado_aleatorio
from tests.ayudas import PARAMETROS


def crear(minutos):
    parametros = {**PARAMETROS, "velas_rango": 20}
    return Mercado(minutos, parametros)


def test_los_momentos_estan_separados_y_se_repiten_con_la_misma_semilla():
    mercado = crear(mercado_aleatorio(40000))
    assert len(revision.elegir_momentos(mercado, 100, 1)) < 100  # Solo los que caben.
    casos = revision.elegir_momentos(mercado, 20, 1)
    assert casos == revision.elegir_momentos(mercado, 20, 1)
    assert len(casos) == 20
    assert all(revision.HISTORIA_MINIMA <= c < len(mercado.minutos) for c in casos)
    assert all(b - a >= revision.SEPARACION for a, b in pairwise(sorted(casos)))
    assert casos != sorted(casos)


def test_los_graficos_no_cambian_con_lo_que_pasa_despues():
    minutos = mercado_aleatorio(40000)
    completo = crear(minutos)
    casos = revision.elegir_momentos(completo, 4, 1)
    for indice in casos:
        cortado = crear(minutos[:indice])
        assert revision.graficos_hasta_entrar(
            completo, "BOOM500", indice
        ) == revision.graficos_hasta_entrar(cortado, "BOOM500", indice)


def test_cada_caso_pide_tendencia_y_guarda_sus_medidas():
    mercado = crear(mercado_aleatorio(40000))
    indice = revision.elegir_momentos(mercado, 1, 1)[0]
    html = revision.graficos_hasta_entrar(mercado, "BOOM500", indice)
    for campo in revision.CAMPOS:
        assert f'data-campo="{campo}"' in html
    assert html.count('role="tab"') == 4
    assert "<select" not in html
    filas = revision.medir_caso(mercado, "BOOM500", indice)
    assert len(filas) == 4 * 6
    assert len(revision.CAMPOS) == 8
    for campo in revision.DESCRIPCIONES:
        assert f'data-campo="{campo}"' in html
    assert html.count("<textarea") == 4  # Una descripción por temporalidad.
    assert {"id", "tf", "n", "fuerza", "eficiencia", "r2"} == set(filas[0])
    assert filas[0]["id"].startswith("BOOM500-")


def test_la_pagina_permite_guardar_una_copia_con_las_respuestas():
    mercado = crear(mercado_aleatorio(40000))
    casos = revision.elegir_momentos(mercado, 1, 1)
    html = revision.pagina("BOOM500", mercado, casos, 1)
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


def test_al_abrir_solo_se_ve_el_primer_caso_y_su_primera_temporalidad():
    mercado = crear(mercado_aleatorio(40000))
    html = revision.pagina("BOOM500", mercado, revision.elegir_momentos(mercado, 3, 1), 1)
    secciones = re.findall(r"<section [^>]*>", html)
    assert [" hidden" in s for s in secciones] == [False, True, True]
    paneles = re.findall(r'<div role="tabpanel"[^>]*>', html)
    assert [" hidden" in p for p in paneles[:4]] == [False, True, True, True]
    # Cada caso tiene sus propios grupos de botones: marcar uno no desmarca otro.
    assert len(set(re.findall(r'name="(c\d+-[^"]+)"', html))) == 3 * len(revision.CAMPOS)


def test_las_respuestas_pasan_a_la_pagina_nueva_si_son_de_los_mismos_casos():
    hueco = '<script type="application/json" id="guardado">{}</script>'
    vacia = '<section data-id="a"></section>' + hueco.format('{"copia": "", "datos": {}}')
    marcada = hueco.format('{"copia": 5, "datos": {"a": {"1H_desc": "x \\u003c y"}}}')
    nueva = revision.conservar_respuestas(marcada, vacia)
    assert revision.leer_guardado(nueva) == revision.leer_guardado(marcada)
    de_otros_casos = hueco.format('{"copia": 5, "datos": {"z": {}}}')
    assert revision.conservar_respuestas(de_otros_casos, vacia) == vacia


def test_hay_una_ficha_por_caso_y_un_control_para_moverse():
    mercado = crear(mercado_aleatorio(40000))
    html = revision.pagina("BOOM500", mercado, revision.elegir_momentos(mercado, 3, 1), 1)
    assert html.count('<span class="puntos"><i></i><i></i><i></i><i></i></span>') == 3
    assert html.count("<span></span>") == 3  # Un tramo de avance por caso.
    for marca in ("anterior", "abrir", "siguiente"):
        assert f'id="{marca}"' in html
    assert 'popovertarget="casos"' in html and 'popovertarget="ayuda"' in html


def test_cada_opcion_muestra_su_atajo():
    html = revision.casillas("1H", 1)
    assert re.findall(r"<kbd>(.)</kbd>", html) == ["A", "B", "L", "1", "2", "3"]


def test_las_respuestas_se_leen_de_la_pagina_guardada(tmp_path):
    archivo = tmp_path / "revision.html"
    guardado = '{"copia": 1, "datos": {"c1": {"1H_dir": "alcista"}}}'
    archivo.write_text(f'<script id="guardado">{guardado}</script>', encoding="utf-8")
    assert revision.leer(archivo) == [{"id": "c1", "1H_dir": "alcista"}]


def config_de_tramos(mercado, cortes):
    """Tramos de config.yaml que empiezan en esas posiciones de vela (y el último sin fin)."""
    fechas = [datetime.fromtimestamp(mercado.epochs[c], UTC).isoformat() for c in cortes]
    fechas.append(datetime.fromtimestamp(mercado.epochs[-1] + 60, UTC).isoformat())
    nombres = ("entrenamiento", "validacion", "reserva")
    return {"backtest": {"tramos": {n: fechas[i : i + 2] for i, n in enumerate(nombres)}}}


def test_los_casos_salen_solo_del_tramo_pedido():
    mercado = crear(mercado_aleatorio(60000))
    config = config_de_tramos(mercado, (0, 30000, 45000))
    for tramo, (desde, hasta) in (("entrenamiento", (0, 30000)), ("validacion", (30000, 45000))):
        rango = revision.rango_del_tramo(mercado, config, tramo)
        assert rango == (desde, hasta)
        casos = revision.elegir_momentos(mercado, 40, 1, rango)
        assert casos and all(max(desde, revision.HISTORIA_MINIMA) <= c < hasta for c in casos)
        assert all(b - a >= revision.SEPARACION for a, b in pairwise(sorted(casos)))


def test_no_se_pueden_sacar_casos_de_la_reserva():
    mercado = crear(mercado_aleatorio(60000))
    config = config_de_tramos(mercado, (0, 30000, 45000))
    with pytest.raises(ValueError, match="reserva"):
        revision.rango_del_tramo(mercado, config, "reserva")
    assert "reserva" not in revision.TRAMOS_REVISABLES


def test_la_pagina_de_un_tramo_guarda_en_su_propio_hueco():
    mercado = crear(mercado_aleatorio(40000))
    casos = revision.elegir_momentos(mercado, 1, 1)
    html = revision.pagina("BOOM500", mercado, casos, 1, "entrenamiento")
    assert 'TRAMO = "entrenamiento"' in html
    assert "BOOM500 · entrenamiento" in html


def test_al_apartar_respuestas_se_conserva_el_nombre_del_tramo(tmp_path):
    archivo = tmp_path / "revision_entrenamiento.html"
    guardado = '{"copia": 7, "datos": {"a": {}}}'
    archivo.write_text(f'<script type="application/json" id="guardado">{guardado}</script>',
                       encoding="utf-8")
    assert revision.apartar_respuestas(archivo).name == "revision_entrenamiento-respondida-7.html"
