"""Pruebas de la validación de lo que contesta el modelo: solo cuenta lo que Nexa calculó."""

import json

from nexa.chat import contexto, respuesta

ANALISIS = {
    "dibujos": [
        {"tipo": "zona", "lado": "abajo", "desde": 10, "precio": 99.5, "toques": 2},
        {"tipo": "zona", "lado": "abajo", "desde": 20, "precio": 98.0, "toques": 1},
        {"tipo": "barrida", "lado": "arriba", "hora": 30, "precio": 103.2, "nivel": 103.0, "toques": 3},
        {"tipo": "barrida", "lado": "arriba", "hora": 40, "precio": 104.2, "nivel": 104.0, "toques": 2},
    ],
    "tendencia": [{"temporalidad": "1H", "direccion": "alcista", "fuerza": 0.4}],
}
ULTIMO = {"time": 50, "open": 100, "high": 101, "low": 99, "close": 100.123456}
NIVELES = contexto.niveles(ANALISIS, {"entrada": 100.0, "stop": 99.0}, ULTIMO, 2)


def interpretar(contenido):
    texto = contenido if isinstance(contenido, str) else json.dumps(contenido)
    return respuesta.interpretar(texto, NIVELES, 2)


def test_los_niveles_llevan_ids_estables_con_lo_mas_cercano_o_reciente_primero():
    assert NIVELES["zona_abajo_1"]["precio"] == 99.5 and NIVELES["zona_abajo_2"]["precio"] == 98.0
    assert NIVELES["barrida_arriba_1"]["hora"] == 40 and NIVELES["barrida_arriba_2"]["precio"] == 103.0
    assert NIVELES["barrida_arriba_1"]["extremo"] == 104.2
    assert NIVELES["precio_actual"]["precio"] == 100.12 and set(NIVELES) >= {"entrada", "stop"}
    assert "objetivo" not in NIVELES


def test_descarta_los_dibujos_inventados_pero_conserva_los_pasos():
    paso = interpretar({"pasos": [{"texto": "Mira.", "dibujos": [
        {"tipo": "linea", "nivel": "zona_abajo_1"},
        {"tipo": "linea", "nivel": "zona_abajo_7"},
        {"tipo": "linea", "nivel": 3},
        {"tipo": "linea", "precio": 55.5},
        {"tipo": "linea", "precio": True},
        {"tipo": "circulo", "nivel": "zona_abajo_1"},
        {"nivel": "zona_abajo_1"},
        "texto suelto",
    ]}]})["pasos"][0]
    assert [d["nivel"] for d in paso["dibujos"]] == ["zona_abajo_1"] and paso["texto"] == "Mira."


def test_un_precio_que_coincide_con_un_nivel_vale_y_uno_que_no_coincide_no():
    dibujos = interpretar({"pasos": [{"texto": "a", "dibujos": [
        {"tipo": "texto", "precio": 98.0, "etiqueta": "Abajo"}, {"tipo": "texto", "precio": 98.01}]}]})["pasos"][0]["dibujos"]
    assert [(d["nivel"], d["etiqueta"]) for d in dibujos] == [("zona_abajo_2", "Abajo")]


def test_los_dibujos_salen_resueltos_con_hora_lado_y_etiqueta_por_defecto():
    dibujos = interpretar({"pasos": [{"texto": "a", "dibujos": [
        {"tipo": "flecha", "nivel": "barrida_arriba_1"}, {"tipo": "linea", "nivel": "stop"},
        {"tipo": "linea", "nivel": "precio_actual", "etiqueta": "  \x00Aquí\x07  "}]}]})["pasos"][0]["dibujos"]
    assert dibujos[0] == {"tipo": "flecha", "nivel": "barrida_arriba_1", "precio": 104.0, "hora": 40, "lado": "arriba",
                          "etiqueta": "Barrida"}
    assert (dibujos[1]["hora"], dibujos[1]["lado"], dibujos[1]["etiqueta"]) == (50, "abajo", "Stop")
    assert dibujos[2]["etiqueta"] == "Aquí"


def test_pone_limites_a_los_pasos_a_los_dibujos_y_a_los_textos():
    muchos = {"pasos": [{"texto": f"Paso {n}", "dibujos": [{"tipo": "linea", "nivel": "stop"}] * 9} for n in range(9)]}
    pasos = interpretar(muchos)["pasos"]
    assert len(pasos) == respuesta.MAXIMO_PASOS and all(len(p["dibujos"]) == respuesta.MAXIMO_DIBUJOS for p in pasos)
    largo = interpretar({"pasos": [{"texto": "x" * 5000, "dibujos": [
        {"tipo": "linea", "nivel": "stop", "etiqueta": "y" * 100}]}]})["pasos"][0]
    assert len(largo["texto"]) == respuesta.MAXIMO_TEXTO and len(largo["dibujos"][0]["etiqueta"]) == respuesta.MAXIMO_ETIQUETA


def test_salta_los_pasos_sin_texto_y_ignora_lo_que_rodea_al_json():
    resultado = interpretar('Claro:\n{"pasos": [{"texto": ""}, 5, {"texto": "Vale."}]}\nEspero que sirva.')
    assert resultado["formato"] == "json" and [p["texto"] for p in resultado["pasos"]] == ["Vale."]


def test_el_texto_nunca_se_interpreta_como_html():
    texto = '<img src=x onerror="alert(1)">'
    assert interpretar({"pasos": [{"texto": texto}]})["pasos"][0]["texto"] == texto  # Se pinta como texto en la app.
    assert interpretar("")["pasos"][0]["texto"] == "No pude leer la respuesta del modelo."
